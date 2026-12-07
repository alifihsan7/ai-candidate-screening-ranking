"""Tautan profil dan portofolio pelamar dari teks CV (LinkedIn, GitHub, situs portofolio).

Tautan ini termasuk data pribadi (Rule Bagian 5): disimpan bersama kontak yang
dienkripsi, tampil untuk Recruiter, dan tidak pernah dikirim ke Jev atau Gemini.

Yang diambil hanya tautan yang benar-benar tertulis di CV (G-02); nama pengguna
tanpa alamat ("Github: budi") tidak diubah menjadi tautan. Diambil bila:
- alamat profil yang dikenal: linkedin.com/in/..., github.com/<nama>, gitlab.com/<nama>,
  behance.net/<nama>, dribbble.com/<nama>, medium.com/@<nama>;
- situs pribadi di layanan hosting: *.github.io, *.gitlab.io, *.netlify.app, *.vercel.app, *.pages.dev;
- tautan lain yang diberi label Portfolio, Portofolio, atau Website (di baris yang sama,
  di baris tepat di atasnya, atau sebagai teks tautan Markdown dari Docling).
Halaman perusahaan di LinkedIn, media sosial umum (Facebook, X, Instagram, YouTube,
TikTok), dan tautan proyek klien tanpa label tidak diambil.
"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple
from urllib.parse import urlsplit

MAX_LINKS = 5
MAX_LINK_LENGTH = 300

_MD_LINK = re.compile(r"\[([^\]\n]*)\]\((https?://[^)\s]+)\)")
_TLD = r"(?:com|net|org|io|dev|me|app|site|xyz|tech|co|id|my\.id|web\.id|co\.id|ac\.id|page|online|digital|works|link)"
# Alamat lengkap (berskema) atau domain tanpa skema
_URL = re.compile(
    r"(?i)\b(?:https?://\s?)?(?:www\.)?[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*\." + _TLD
    + r"\b(?:/[^\s<>()\[\]|,\"']*)?"
)
_LABEL = re.compile(r"(?i)\b(?:portfolio|portofolio|portfolios|website|situs|personal web)\b")
_LABEL_ONLY = re.compile(
    r"(?i)^\s*[-*]?\s*(?:my\s+|personal\s+|situs\s+)?(?:portfolio|portofolio|portfolios|website|web|situs)\s*[:：\-–]?\s*$"
)
_PROFILE_HOSTS = {"linkedin.com", "github.com", "gitlab.com", "behance.net", "dribbble.com", "medium.com"}
_SITE_SUFFIXES = (".github.io", ".gitlab.io", ".netlify.app", ".vercel.app", ".pages.dev")
_BLOCKED_HOSTS = {
    "facebook.com", "fb.com", "x.com", "twitter.com", "instagram.com", "youtube.com", "youtu.be",
    "tiktok.com", "wa.me", "whatsapp.com", "t.me", "camscanner.com", "gmail.com", "yahoo.com",
}
# Bagian pertama alamat GitHub/GitLab yang bukan nama pengguna
_NOT_USERNAMES = {"features", "about", "pricing", "login", "join", "explore", "topics", "orgs", "settings", "marketplace"}


def _host_of(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _normalize(url: str) -> Optional[str]:
    url = re.sub(r"\s+", "", url).rstrip(".,;:)/")
    if not re.match(r"(?i)https?://", url):
        url = "https://" + url
    url = re.sub(r"(?i)^https?://", lambda m: m.group(0).lower(), url)
    host = _host_of(url)
    if not host or "." not in host:
        return None
    parts = urlsplit(url)
    path = parts.path
    if host in _PROFILE_HOSTS or host.endswith(_SITE_SUFFIXES):
        # Alamat profil tidak peka huruf besar ("GITHUB.COM/MAULUDYR" sama dengan github.com/mauludyr)
        path = path.lower()
    clean = f"{parts.scheme}://{(parts.hostname or '').lower()}{path}"
    if parts.query:
        clean += f"?{parts.query}"
    return clean if len(clean) <= MAX_LINK_LENGTH else None


def _is_profile(url: str) -> bool:
    host = _host_of(url)
    segments = [s for s in urlsplit(url).path.split("/") if s]
    if host == "linkedin.com":
        return len(segments) >= 2 and segments[0] == "in"
    if host in ("github.com", "gitlab.com"):
        return bool(segments) and segments[0] not in _NOT_USERNAMES
    if host in ("behance.net", "dribbble.com"):
        return bool(segments)
    if host == "medium.com":
        return bool(segments) and segments[0].startswith("@")
    return host.endswith(_SITE_SUFFIXES)


def _is_blocked(url: str) -> bool:
    host = _host_of(url)
    return any(host == b or host.endswith("." + b) for b in _BLOCKED_HOSTS)


def _join_broken(text: str, start: int, end: int) -> Tuple[str, int]:
    """Menyambung alamat profil yang terpotong ganti baris atau spasi.

    Contoh: "linkedin.com/in/ahmad-\\n\\nhabibul-ulum/" dan "https://github.com/ ilhamrafi44".
    """
    url = text[start:end]
    if re.search(r"(?i)(?:github|gitlab)\.com/$", url) or url.endswith("-"):
        nxt = re.match(r"[ \t]*(?:\n\s*)?([A-Za-z0-9][A-Za-z0-9_-]*/?)", text[end:])
        if nxt and (url.endswith("-") or " " in text[end:end + nxt.start(1) + 1]):
            return url + nxt.group(1), end + nxt.end()
    return url, end


def _labelled(text: str, start: int) -> bool:
    """Tautan diberi label Portfolio/Website yang berdiri sendiri.

    "Website: budi.my.id" dan "| Portfolio: ..." dihitung; "Company Profile Website : klien.co.id"
    (situs proyek klien) tidak.
    """
    line_start = text.rfind("\n", 0, start) + 1
    segment = re.split(r"[|·•]", text[line_start:start])[-1]
    if _LABEL_ONLY.match(segment):
        return True
    after = text[start:text.find("\n", start) if text.find("\n", start) != -1 else len(text)]
    if re.search(r"(?i)\(\s*(?:portfolio|portofolio|website)\s*\)", after[:120]):
        return True
    prev_lines = [ln.strip("#-*: \t") for ln in text[:line_start].split("\n") if ln.strip()]
    return bool(prev_lines) and len(prev_lines[-1].split()) <= 3 and bool(_LABEL.search(prev_lines[-1]))


def extract_profile_links(cv_text: str) -> List[str]:
    """Daftar tautan profil/portofolio dari teks CV, paling banyak lima, tanpa duplikat."""
    found: List[str] = []

    def add(raw: str) -> None:
        url = _normalize(raw)
        if url and not _is_blocked(url) and url.lower().rstrip("/") not in {u.lower().rstrip("/") for u in found}:
            found.append(url)

    # Tautan Markdown dari Docling: alamat sering tersembunyi di balik teks "Portfolio" atau "LinkedIn"
    for m in _MD_LINK.finditer(cv_text):
        label, target = m.group(1), m.group(2)
        url = _normalize(target)
        if url and (_is_profile(url) or _LABEL.search(label) or _labelled(cv_text, m.start())):
            add(target)
    text = _MD_LINK.sub(lambda m: " " * len(m.group(0)), cv_text)

    pos = 0
    while True:
        m = _URL.search(text, pos)
        if not m:
            break
        if "@" in text[max(0, m.start() - 1):m.start()]:
            pos = m.end()  # bagian domain alamat email
            continue
        raw, end = _join_broken(text, m.start(), m.end())
        pos = end
        url = _normalize(raw)
        if not url:
            continue
        if _is_profile(url) or _labelled(text, m.start()):
            add(raw)
    return found[:MAX_LINKS]
