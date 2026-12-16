"""Model data kosakata."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Card:
    """Satu pasang kata: Jepang <-> Indonesia."""

    lesson: int
    index: int  # nomor urut (1-based) di dalam pelajaran
    ja: str  # teks Jepang (spasi sudah dirapikan, placeholder ～ dipertahankan)
    idn: str  # teks Indonesia
    ja_variants: tuple[str, ...]  # bentuk jawaban Jepang yang diterima
    id_variants: tuple[str, ...]  # bentuk jawaban Indonesia yang diterima

    @property
    def key(self) -> str:
        """Kunci stabil untuk statistik (tidak bergantung nomor urut)."""
        return f"{self.lesson}|{self.ja.replace(' ', '')}"


@dataclass(frozen=True)
class Problem:
    """Masalah sinkronisasi antara file Jepang dan Indonesia."""

    lesson: int
    ja_count: int
    id_count: int
    message: str


@dataclass
class Deck:
    root: Path | None = None
    ja_file: Path | None = None
    id_file: Path | None = None
    lessons: dict[int, list[Card]] = field(default_factory=dict)
    raw_ja: dict[int, list[str]] = field(default_factory=dict)
    raw_id: dict[int, list[str]] = field(default_factory=dict)
    problems: list[Problem] = field(default_factory=list)

    @property
    def lesson_numbers(self) -> list[int]:
        return sorted(self.lessons)

    @property
    def skipped(self) -> list[int]:
        return sorted({p.lesson for p in self.problems} - set(self.lessons))

    def cards(self, selection: Iterable[int] | None = None) -> list[Card]:
        numbers = self.lesson_numbers if selection is None else sorted(set(selection) & set(self.lessons))
        return [card for n in numbers for card in self.lessons[n]]

    def __len__(self) -> int:
        return sum(len(v) for v in self.lessons.values())
