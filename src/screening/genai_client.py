"""
Klien model AI generatif dengan format OpenAI chat completions.

Dipakai penulis ringkasan dan pengekstrak CV. Penyedia diatur lewat environment
supaya bisa berpindah tanpa ubah kode:

    LLM_BASE_URL   contoh http://127.0.0.1:20128/v1 (9router) atau
                   https://generativelanguage.googleapis.com/v1beta/openai
    LLM_MODEL      contoh ag/gemini-3.8-flash atau gemini-3.8-flash
    LLM_API_KEY    kosong bila penyedia tidak memerlukan kunci
    LLM_TIMEOUT    detik, bawaan 60

Nama lama `NARRATOR_*` masih dibaca bila nama baru kosong, supaya `.env` lama tetap jalan.
Fitur mati bila LLM_BASE_URL atau LLM_MODEL kosong.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from dataclasses import dataclass, replace
from typing import Any, Dict, List, Optional, Tuple

import httpx


logger = logging.getLogger(__name__)


def usage_from_response(response: httpx.Response) -> Optional[Tuple[int, int]]:
    """(token masuk, token keluar) dari respons biasa atau aliran SSE, bila penyedia mengirimnya."""
    text = response.text
    usage: Any = None
    if text.lstrip().startswith("data:"):
        for line in text.splitlines():
            payload = line.strip()[5:].strip() if line.strip().startswith("data:") else ""
            if payload and payload != "[DONE]":
                chunk = json.loads(payload)
                usage = chunk.get("usage") or usage
    else:
        usage = response.json().get("usage")
    if not isinstance(usage, dict):
        return None
    return int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0)


def _env(name: str, default: str = "") -> str:
    """`LLM_<name>`, atau `NARRATOR_<name>` (nama lama) bila yang baru kosong."""
    value = os.environ.get(f"LLM_{name}", "").strip()
    return value or os.environ.get(f"NARRATOR_{name}", default).strip()


class GenAiError(RuntimeError):
    """Model tidak menghasilkan jawaban yang dapat dipakai."""


@dataclass(frozen=True)
class GenAiSettings:
    base_url: str
    model: str
    api_key: str = ""
    timeout: float = 60.0

    @classmethod
    def from_env(cls) -> Optional["GenAiSettings"]:
        base_url = _env("BASE_URL").rstrip("/")
        model = _env("MODEL")
        if not base_url or not model:
            return None
        return cls(
            base_url=base_url,
            model=model,
            api_key=_env("API_KEY"),
            timeout=float(_env("TIMEOUT", "60") or 60),
        )

    def with_timeout(self, timeout: float) -> "GenAiSettings":
        return replace(self, timeout=min(self.timeout, timeout))


def content_from_response(response: httpx.Response) -> str:
    """Isi jawaban dari respons biasa atau dari aliran SSE (sebagian router selalu mengalirkan)."""
    text = response.text
    if text.lstrip().startswith("data:"):
        parts: List[str] = []
        for line in text.splitlines():
            line = line.strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if not payload or payload == "[DONE]":
                continue
            chunk = json.loads(payload)
            for choice in chunk.get("choices", []):
                parts.append((choice.get("delta") or {}).get("content") or "")
        return "".join(parts)
    body = response.json()
    return body["choices"][0]["message"]["content"] or ""


def parse_json_object(content: str) -> Dict[str, Any]:
    cleaned = content.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end < start:
        raise GenAiError("Jawaban bukan JSON")
    try:
        value = json.loads(cleaned[start : end + 1])
    except ValueError as exc:
        raise GenAiError("JSON tidak valid") from exc
    if not isinstance(value, dict):
        raise GenAiError("Jawaban bukan objek JSON")
    return value


class CircuitBreaker:
    """Setelah penyedia terbukti tidak tersedia, lewati panggilan selama `cooldown` detik.

    Dipakai untuk ekstraksi CV: kandidat menunggu, jadi lebih baik langsung memakai
    pembaca kode daripada menunggu batas waktu berulang kali saat penyedia sedang mati.

    Gagal koneksi dan galat 5xx langsung memicu jeda. Batas waktu membaca (CV panjang
    yang lambat dijawab) baru memicu jeda setelah `timeout_threshold` kali berturut-turut,
    supaya satu CV lambat tidak membuat pelamar lain ikut dibaca tanpa AI.
    """

    def __init__(self, cooldown: float = 120.0, timeout_threshold: int = 2) -> None:
        self.cooldown = cooldown
        self.timeout_threshold = max(1, timeout_threshold)
        self._open_until = 0.0
        self._timeouts = 0

    def is_open(self) -> bool:
        return time.monotonic() < self._open_until

    def trip(self) -> None:
        self._open_until = time.monotonic() + self.cooldown
        self._timeouts = 0

    def record_timeout(self) -> None:
        self._timeouts += 1
        if self._timeouts >= self.timeout_threshold:
            self.trip()

    def reset(self) -> None:
        self._open_until = 0.0
        self._timeouts = 0


def _failure_kind(cause: Optional[BaseException]) -> Optional[str]:
    """"timeout" untuk batas waktu membaca, "unavailable" untuk penyedia mati, selain itu None."""
    if isinstance(cause, httpx.ConnectTimeout):
        return "unavailable"
    if isinstance(cause, httpx.TimeoutException):
        return "timeout"
    if isinstance(cause, httpx.TransportError):
        return "unavailable"
    if isinstance(cause, httpx.HTTPStatusError) and cause.response.status_code >= 500:
        return "unavailable"
    return None


class GenAiClient:
    def __init__(
        self,
        settings: GenAiSettings,
        transport: Optional[httpx.AsyncBaseTransport] = None,
        breaker: Optional[CircuitBreaker] = None,
    ) -> None:
        self.settings = settings
        self._transport = transport
        self._breaker = breaker

    async def chat_json(self, system: str, user: str, *, temperature: float = 0.2, label: str = "") -> Dict[str, Any]:
        if self._breaker is not None and self._breaker.is_open():
            raise GenAiError("Penyedia baru saja gagal; dilewati sementara")
        try:
            result = await self._chat_json(system, user, temperature=temperature, label=label)
        except GenAiError as exc:
            kind = _failure_kind(exc.__cause__)
            if self._breaker is not None and kind == "unavailable":
                self._breaker.trip()
            elif self._breaker is not None and kind == "timeout":
                self._breaker.record_timeout()
            raise
        if self._breaker is not None:
            self._breaker.reset()
        return result

    async def _chat_json(self, system: str, user: str, *, temperature: float, label: str = "") -> Dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if self.settings.api_key:
            headers["Authorization"] = f"Bearer {self.settings.api_key}"
        body = {
            "model": self.settings.model,
            "stream": False,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=self.settings.timeout, transport=self._transport) as client:
                response = await client.post(f"{self.settings.base_url}/chat/completions", json=body, headers=headers)
            response.raise_for_status()
            content = content_from_response(response)
        except (httpx.HTTPError, ValueError, KeyError, IndexError) as exc:
            raise GenAiError(type(exc).__name__) from exc
        try:
            tokens = usage_from_response(response)
        except (ValueError, KeyError, TypeError):
            tokens = None
        if tokens is not None:
            # Hanya angka; isi permintaan dan jawaban tidak dicatat
            logger.info("Token AI generatif %s (%s): masuk %d, keluar %d", label or "-", self.settings.model, *tokens)
        return parse_json_object(content)
