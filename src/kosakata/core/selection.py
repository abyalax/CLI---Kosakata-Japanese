"""Parsing pilihan pelajaran: 'all', '1', '1,3', '2-4', '1-3,5'."""

from __future__ import annotations

import re
from collections.abc import Iterable

ALL_WORDS = frozenset({"", "all", "semua", "*"})


def format_lessons(selection: Iterable[int] | None) -> str:
    """(1,2,3,5) -> '1-3,5'; None -> 'all'."""
    if selection is None:
        return "all"
    nums = sorted(set(selection))
    if not nums:
        return "all"
    runs: list[list[int]] = [[nums[0], nums[0]]]
    for n in nums[1:]:
        if n == runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in runs)


def parse_lessons(spec: str, available: Iterable[int] | None = None) -> tuple[int, ...] | None:
    """Kembalikan tuple nomor pelajaran, atau None bila artinya 'semua'.

    Raise ValueError (pesan Indonesia) bila format salah / pelajaran tidak ada.
    """
    text = spec.strip().lower()
    if text in ALL_WORDS:
        return None
    text = re.sub(r"\s*[-–~]\s*", "-", text)
    numbers: set[int] = set()
    for token in re.split(r"[,\s;]+", text):
        if not token:
            continue
        match = re.fullmatch(r"(\d+)(?:-(\d+))?", token)
        if not match:
            raise ValueError(f"Format pelajaran tidak valid: '{token}' (contoh: all, 1, 1,3, 2-4)")
        a = int(match[1])
        b = int(match[2] or a)
        if b < a:
            a, b = b, a
        if b - a > 999:
            raise ValueError("Rentang pelajaran terlalu besar.")
        numbers.update(range(a, b + 1))
    if not numbers:
        return None
    if available is not None:
        avail = set(available)
        missing = sorted(numbers - avail)
        if missing:
            raise ValueError(
                f"Pelajaran {format_lessons(missing)} tidak tersedia. "
                f"Tersedia: {format_lessons(avail) if avail else '-'} (lihat /lessons, /check)"
            )
    return tuple(sorted(numbers))
