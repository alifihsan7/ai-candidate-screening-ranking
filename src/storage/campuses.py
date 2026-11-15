"""
Master daftar kampus beserta singkatannya (Rule Screening Bagian 4).

Daftar ini tidak memuat tier dan hanya dipakai untuk saran isian formulir
(dan saran saat admin mengisi daftar tier). Pencocokan kampus kandidat dengan
daftar tier tetap dilakukan model AI saat penilaian.
"""

from __future__ import annotations

import csv
import io
import re
import threading
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel, Field, field_validator

SEARCH_LIMIT = 10


class Campus(BaseModel):
    id: int = 0
    name: str = Field(..., min_length=3, max_length=200)
    aliases: List[str] = Field(default_factory=list)
    kode_pt: Optional[str] = Field(default=None, max_length=20)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def _clean_name(cls, v: str) -> str:
        return re.sub(r"\s+", " ", v).strip()

    @field_validator("aliases")
    @classmethod
    def _clean_aliases(cls, v: List[str]) -> List[str]:
        seen, out = set(), []
        for alias in v:
            a = re.sub(r"\s+", " ", alias).strip()
            if a and a.lower() not in seen:
                seen.add(a.lower())
                out.append(a)
        return out

    @field_validator("kode_pt")
    @classmethod
    def _clean_code(cls, v: Optional[str]) -> Optional[str]:
        v = (v or "").strip()
        return v or None


def _title(name: str) -> str:
    small = {"dan", "of", "and"}
    upper = {"ipb", "upn", "uin", "iain", "stie", "stmik", "itb", "its"}
    words = []
    for i, w in enumerate(name.split()):
        if w in upper:
            words.append(w.upper())
        elif i > 0 and w in small:
            words.append(w)
        else:
            words.append(w.capitalize())
    return " ".join(words)


def seed_campuses() -> List[Campus]:
    """Kampus awal dari kamus singkatan yang sudah ada di campus_matcher."""
    from src.domain.campus_matcher import ACRONYM_DICTIONARY

    groups: Dict[str, List[str]] = defaultdict(list)
    for alias, full in ACRONYM_DICTIONARY.items():
        if alias != full:
            groups[full].append(alias.upper() if len(alias) <= 6 else _title(alias))
    return [Campus(name=_title(full), aliases=aliases) for full, aliases in groups.items()]


def _rank(campus: Campus, q: str) -> Optional[Tuple[int, int, str]]:
    name = campus.name.lower()
    aliases = [a.lower() for a in campus.aliases]
    if q in aliases:
        return (0, 0, name)
    if name.startswith(q):
        return (1, 0, name)
    if any(a.startswith(q) for a in aliases):
        return (2, 0, name)
    pos = name.find(q)
    if pos >= 0:
        return (3, pos, name)
    return None


def parse_campus_csv(text: str) -> List[Campus]:
    """CSV berkolom: kode_pt, nama, singkatan (singkatan dipisah ';'). Baris judul opsional."""
    rows = list(csv.reader(io.StringIO(text.strip())))
    if rows and rows[0] and rows[0][0].strip().lower() in {"kode_pt", "kode", "kode pt"}:
        rows = rows[1:]
    campuses = []
    for i, row in enumerate(rows, start=1):
        if not row or not any(cell.strip() for cell in row):
            continue
        if len(row) < 2:
            raise ValueError(f"Baris {i}: butuh minimal kolom kode_pt dan nama.")
        aliases = [a for a in (row[2].split(";") if len(row) > 2 else []) if a.strip()]
        campuses.append(Campus(kode_pt=row[0], name=row[1], aliases=aliases))
    return campuses


class MemoryCampusStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: Dict[int, Campus] = {}
        for campus in seed_campuses():
            self.add(campus)

    def search(self, q: str, limit: int = SEARCH_LIMIT) -> List[Campus]:
        q = q.strip().lower()
        if len(q) < 2:
            return []
        with self._lock:
            ranked = [(r, c) for c in self._items.values() if c.is_active and (r := _rank(c, q))]
        return [c for _, c in sorted(ranked, key=lambda x: x[0])[:limit]]

    def list_all(self) -> List[Campus]:
        with self._lock:
            return sorted(self._items.values(), key=lambda c: c.name.lower())

    def get(self, campus_id: int) -> Optional[Campus]:
        with self._lock:
            return self._items.get(campus_id)

    def _conflict(self, campus: Campus, exclude_id: int = 0) -> Optional[str]:
        for c in self._items.values():
            if c.id == exclude_id:
                continue
            if c.name.lower() == campus.name.lower():
                return f"Kampus '{campus.name}' sudah ada."
            if campus.kode_pt and c.kode_pt == campus.kode_pt:
                return f"Kode PT {campus.kode_pt} sudah dipakai {c.name}."
        return None

    def add(self, campus: Campus) -> Campus:
        with self._lock:
            conflict = self._conflict(campus)
            if conflict:
                raise ValueError(conflict)
            new = campus.model_copy(update={"id": max(self._items, default=0) + 1})
            self._items[new.id] = new
            return new

    def update(self, campus_id: int, campus: Campus) -> Optional[Campus]:
        with self._lock:
            if campus_id not in self._items:
                return None
            conflict = self._conflict(campus, exclude_id=campus_id)
            if conflict:
                raise ValueError(conflict)
            new = campus.model_copy(update={"id": campus_id})
            self._items[campus_id] = new
            return new

    def import_many(self, campuses: List[Campus]) -> Dict[str, int]:
        added = updated = 0
        for campus in campuses:
            with self._lock:
                existing = next(
                    (
                        c for c in self._items.values()
                        if (campus.kode_pt and c.kode_pt == campus.kode_pt) or c.name.lower() == campus.name.lower()
                    ),
                    None,
                )
            if existing:
                merged = existing.aliases + [a for a in campus.aliases if a.lower() not in {x.lower() for x in existing.aliases}]
                self.update(existing.id, campus.model_copy(update={"aliases": merged, "is_active": existing.is_active}))
                updated += 1
            else:
                self.add(campus)
                added += 1
        return {"added": added, "updated": updated}


class PostgresCampusStore:
    _COLS = "id, name, aliases, kode_pt, is_active"

    def __init__(self, pool) -> None:
        self._pool = pool
        with pool.connection() as conn:
            empty = conn.execute("SELECT count(*) FROM campuses").fetchone()[0] == 0
        if empty:
            for campus in seed_campuses():
                self.add(campus)

    @staticmethod
    def _row(r) -> Campus:
        return Campus(id=r[0], name=r[1], aliases=list(r[2] or []), kode_pt=r[3], is_active=r[4])

    def search(self, q: str, limit: int = SEARCH_LIMIT) -> List[Campus]:
        q = q.strip().lower()
        if len(q) < 2:
            return []
        with self._pool.connection() as conn:
            rows = conn.execute(
                f"""
                SELECT {self._COLS} FROM campuses
                WHERE is_active AND (
                    lower(name) LIKE %(like)s
                    OR EXISTS (SELECT 1 FROM unnest(aliases) a WHERE lower(a) LIKE %(prefix)s)
                )
                ORDER BY
                    CASE
                        WHEN EXISTS (SELECT 1 FROM unnest(aliases) a WHERE lower(a) = %(q)s) THEN 0
                        WHEN lower(name) LIKE %(prefix)s THEN 1
                        WHEN EXISTS (SELECT 1 FROM unnest(aliases) a WHERE lower(a) LIKE %(prefix)s) THEN 2
                        ELSE 3
                    END,
                    position(%(q)s IN lower(name)),
                    lower(name)
                LIMIT %(limit)s
                """,
                {"q": q, "like": f"%{q}%", "prefix": f"{q}%", "limit": limit},
            ).fetchall()
        return [self._row(r) for r in rows]

    def list_all(self) -> List[Campus]:
        with self._pool.connection() as conn:
            rows = conn.execute(f"SELECT {self._COLS} FROM campuses ORDER BY lower(name)").fetchall()
        return [self._row(r) for r in rows]

    def get(self, campus_id: int) -> Optional[Campus]:
        with self._pool.connection() as conn:
            r = conn.execute(f"SELECT {self._COLS} FROM campuses WHERE id = %s", (campus_id,)).fetchone()
        return self._row(r) if r else None

    def _conflict(self, conn, campus: Campus, exclude_id: int = 0) -> Optional[str]:
        r = conn.execute(
            "SELECT name FROM campuses WHERE lower(name) = lower(%s) AND id <> %s", (campus.name, exclude_id)
        ).fetchone()
        if r:
            return f"Kampus '{campus.name}' sudah ada."
        if campus.kode_pt:
            r = conn.execute(
                "SELECT name FROM campuses WHERE kode_pt = %s AND id <> %s", (campus.kode_pt, exclude_id)
            ).fetchone()
            if r:
                return f"Kode PT {campus.kode_pt} sudah dipakai {r[0]}."
        return None

    def add(self, campus: Campus) -> Campus:
        with self._pool.connection() as conn:
            conflict = self._conflict(conn, campus)
            if conflict:
                raise ValueError(conflict)
            r = conn.execute(
                f"INSERT INTO campuses (name, aliases, kode_pt, is_active) VALUES (%s, %s, %s, %s) RETURNING {self._COLS}",
                (campus.name, campus.aliases, campus.kode_pt, campus.is_active),
            ).fetchone()
        return self._row(r)

    def update(self, campus_id: int, campus: Campus) -> Optional[Campus]:
        with self._pool.connection() as conn:
            conflict = self._conflict(conn, campus, exclude_id=campus_id)
            if conflict:
                raise ValueError(conflict)
            r = conn.execute(
                f"""UPDATE campuses SET name = %s, aliases = %s, kode_pt = %s, is_active = %s, updated_at = now()
                WHERE id = %s RETURNING {self._COLS}""",
                (campus.name, campus.aliases, campus.kode_pt, campus.is_active, campus_id),
            ).fetchone()
        return self._row(r) if r else None

    def import_many(self, campuses: List[Campus]) -> Dict[str, int]:
        added = updated = 0
        with self._pool.connection() as conn:
            for campus in campuses:
                existing = conn.execute(
                    f"SELECT {self._COLS} FROM campuses WHERE (kode_pt IS NOT NULL AND kode_pt = %s) "
                    "OR lower(name) = lower(%s) LIMIT 1",
                    (campus.kode_pt, campus.name),
                ).fetchone()
                if existing:
                    old = self._row(existing)
                    aliases = old.aliases + [a for a in campus.aliases if a.lower() not in {x.lower() for x in old.aliases}]
                    conn.execute(
                        "UPDATE campuses SET name = %s, aliases = %s, kode_pt = coalesce(%s, kode_pt), updated_at = now() WHERE id = %s",
                        (campus.name, aliases, campus.kode_pt, old.id),
                    )
                    updated += 1
                else:
                    conn.execute(
                        "INSERT INTO campuses (name, aliases, kode_pt) VALUES (%s, %s, %s)",
                        (campus.name, campus.aliases, campus.kode_pt),
                    )
                    added += 1
        return {"added": added, "updated": updated}


def build_campus_store():
    from src.storage.repository import db_pool

    return PostgresCampusStore(db_pool) if db_pool is not None else MemoryCampusStore()


campus_store = build_campus_store()
