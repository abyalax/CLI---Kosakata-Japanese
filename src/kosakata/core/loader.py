"""Membaca file markdown kosakata (Indonesia & Jepang) menjadi Deck."""

from __future__ import annotations

import re
from pathlib import Path

from .models import Card, Deck, Problem
from .text import id_variants, ja_variants, squash

_LESSON = re.compile(r"^#\s*Pelajaran\s+(\d+)", re.IGNORECASE)
_RULE = set("-_=* ")


class DataError(Exception):
    """File data tidak ditemukan / tidak bisa dibaca."""


def parse_sections(text: str) -> dict[int, list[str]]:
    """Ambil baris kata per '# Pelajaran N'. Header '>' , '----' dan baris kosong diabaikan."""
    lessons: dict[int, list[str]] = {}
    current: int | None = None
    for raw in text.lstrip("\ufeff").splitlines():
        line = raw.strip()
        match = _LESSON.match(line)
        if match:
            current = int(match.group(1))
            lessons.setdefault(current, [])
            continue
        if current is None or not line or line.startswith((">", "#")) or set(line) <= _RULE:
            continue
        lessons[current].append(line)
    return lessons


def find_files(folder: Path) -> tuple[Path, Path]:
    """Cari '*Japanese*.md' dan '*Indonesian*.md' di dalam folder."""
    files = sorted(folder.glob("*.md"))
    ja = [p for p in files if re.search(r"japan|jepang|nihon", p.stem, re.IGNORECASE)]
    idn = [p for p in files if re.search(r"indonesia", p.stem, re.IGNORECASE)]
    if not ja or not idn:
        raise DataError(
            f"Tidak menemukan file '*Japanese*.md' dan '*Indonesian*.md' di: {folder}\n"
            "Pastikan nama file mengandung 'Japanese' dan 'Indonesian'."
        )
    return ja[0], idn[0]


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise DataError(f"Gagal membaca {path.name}: {exc}") from exc


def make_card(lesson: int, index: int, ja_raw: str, id_raw: str) -> Card:
    return Card(
        lesson=lesson,
        index=index,
        ja=squash(ja_raw),
        idn=squash(id_raw),
        ja_variants=ja_variants(ja_raw),
        id_variants=id_variants(id_raw),
    )


def load_deck(path: str | Path, *, strict: bool = True) -> Deck:
    """Muat Deck dari folder berisi dua file markdown.

    strict=True : pelajaran yang jumlah barisnya beda antara JP dan ID dilewati (dicatat di deck.problems).
    strict=False: dipasangkan berdasarkan urutan sampai baris terpendek (bisa salah pasang!).
    """
    root = Path(path).expanduser()
    if root.is_file():
        root = root.parent
    if not root.is_dir():
        raise DataError(f"Folder data tidak ditemukan: {root}")
    ja_file, id_file = find_files(root)
    raw_ja = parse_sections(_read(ja_file))
    raw_id = parse_sections(_read(id_file))

    deck = Deck(root=root, ja_file=ja_file, id_file=id_file, raw_ja=raw_ja, raw_id=raw_id)
    for number in sorted(set(raw_ja) | set(raw_id)):
        ja_lines, id_lines = raw_ja.get(number, []), raw_id.get(number, [])
        if not ja_lines and not id_lines:
            continue
        if len(ja_lines) != len(id_lines):
            note = "dilewati" if strict else "dipasangkan sebisanya"
            deck.problems.append(
                Problem(
                    lesson=number,
                    ja_count=len(ja_lines),
                    id_count=len(id_lines),
                    message=(
                        f"Pelajaran {number}: {len(ja_lines)} baris Jepang ≠ "
                        f"{len(id_lines)} baris Indonesia ({note})"
                    ),
                )
            )
            if strict or not ja_lines or not id_lines:
                continue
        deck.lessons[number] = [
            make_card(number, i, ja, idn)
            for i, (ja, idn) in enumerate(zip(ja_lines, id_lines, strict=False), 1)
        ]
    return deck
