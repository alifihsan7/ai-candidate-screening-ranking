"""Jev tiruan untuk uji: tidak pernah memanggil TypeSafe sungguhan.

Dipasang otomatis untuk semua uji lewat tests/conftest.py, dan untuk server e2e lewat
tests/e2e_app.py. Penilaian selalu memakai Jev, jadi uji butuh jawaban tiruan ini.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

import httpx2
from typesafe_sdk import AsyncTypeSafeClient, RetryPolicy

from src.screening.jev_client import JevClient, JevSettings


class FakeJev:
    """Transport tiruan: mencatat setiap permintaan dan menjawab semua pertanyaan."""

    def __init__(
        self,
        status_code: int = 200,
        model: str = "jev-2026-09-30",
        fail_when_contains: str = "",
        level_fraction: float = 0.75,
        tier_choice: str = "",
    ) -> None:
        self.requests: List[httpx2.Request] = []
        self.status_code = status_code
        self.model = model
        self.fail_when_contains = fail_when_contains
        self.level_fraction = level_fraction
        self.tier_choice = tier_choice

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        raw = request.content.decode("utf-8")
        if self.status_code != 200:
            return httpx2.Response(self.status_code, json={"detail": "unavailable"})
        if self.fail_when_contains and self.fail_when_contains in raw:
            return httpx2.Response(503, json={"detail": "unavailable"})
        body = json.loads(raw)
        answers: Dict[str, Any] = {}
        for name, question in body["questions"].items():
            if question["type"] == "score":
                levels = len(question["criteria"])
                answers[name] = {
                    "type": "score",
                    "score": (levels - 1) * self.level_fraction,
                    "confidence": 0.8,
                    "legend": {str(i): c for i, c in enumerate(question["criteria"])},
                    "probabilities": {str(i): 1 / levels for i in range(levels)},
                }
            elif question["type"] == "noul":
                # _1 = belum terbukti, lainnya terbukti
                answers[name] = {"type": "noul", "noul": 0.2 if name.endswith("_1") else 0.9}
            elif question["type"] == "choice":
                labels = list(question["criteria"])
                pick = self.tier_choice if name == "tier_kampus" and self.tier_choice else labels[0]
                answers[name] = {
                    "type": "choice",
                    "choice": pick,
                    "confidence": 0.9,
                    "probabilities": {label: 1 / len(labels) for label in labels},
                }
        return httpx2.Response(
            200,
            json={"model": self.model, "usage": {"input_tokens": 321, "output_tokens": 9}, "answers": answers},
        )

    def client(self) -> JevClient:
        sdk = AsyncTypeSafeClient(
            api_key="test-key-not-real",
            transport=httpx2.MockTransport(self.handler),
            compression=False,
            retry=RetryPolicy(max_retries=0),
        )
        return JevClient(sdk, JevSettings(model="jev-test-pinned", max_retries=0))
