"""Normalisasi & utilitas teks (tanpa dependensi eksternal)."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

_WS = re.compile(r"[\s\u3000]+")
_NON_WORD = re.compile(r"[^\w\s]|_")
_PAREN = re.compile(r"[（(]\s*([^）)]*?)\s*[）)]")


def squash(text: str) -> str:
    """Rapikan spasi (termasuk spasi lebar Jepang U+3000) menjadi satu spasi."""
    return _WS.sub(" ", text).strip()


def canon_id(text: str) -> str:
    """Bentuk kanonik teks Indonesia: huruf kecil, tanpa tanda baca, spasi rapi."""
    folded = unicodedata.normalize("NFKC", text).casefold()
    return squash(_NON_WORD.sub(" ", folded))


def _unique(items: Iterable[str]) -> tuple[str, ...]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return tuple(out)


def id_variants(raw: str) -> tuple[str, ...]:
    """'guru, dosen' -> ('guru, dosen', 'guru', 'dosen'): semua bentuk jawaban yang diterima."""
    full = squash(raw)
    parts = (squash(p) for p in raw.split(","))
    return _unique(v for v in (full, *parts) if canon_id(v))


def ja_variants(raw: str) -> tuple[str, ...]:
    """Bentuk jawaban Jepang yang diterima.

    'あの ひと （かた）' -> ('あの ひと', 'あの かた')   (bentuk sopan menggantikan kata terakhir)
    'だれ （どなた）'     -> ('だれ', 'どなた')
    """
    clean = squash(raw)
    match = _PAREN.search(clean)
    if not match:
        return (clean,)
    alt = squash(match.group(1))
    base = squash(_PAREN.sub(" ", clean))
    words = base.split(" ")
    replaced = " ".join([*words[:-1], alt]) if alt else base
    return _unique([base, replaced])


def edit_distance(a: str, b: str) -> int:
    """Jarak Levenshtein."""
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def mask(answer: str, level: int) -> str:
    """Petunjuk: tampilkan `level` huruf pertama, sisanya '_' (selalu menyisakan minimal satu)."""
    letters = sum(ch.isalnum() for ch in answer)
    reveal = min(max(level, 1), max(letters - 1, 0))
    out: list[str] = []
    seen = 0
    for ch in answer:
        if ch.isalnum():
            out.append(ch if seen < reveal else "_")
            seen += 1
        else:
            out.append(ch)
    return " ".join(out)
