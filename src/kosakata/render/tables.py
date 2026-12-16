"""Tabel: pelajaran, kata, pengaturan, statistik, riwayat, pemeriksaan data."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from itertools import zip_longest
from typing import Any

from rich import box
from rich.console import Group, RenderableType
from rich.table import Table
from rich.text import Text

from kosakata.core.config import SETTING_HELP, describe_setting
from kosakata.core.models import Card, Deck
from kosakata.core.stats import Stats


def _table(title: str | None = None) -> Table:
    return Table(
        title=title, title_style="title", title_justify="left", box=box.SIMPLE_HEAD, header_style="muted"
    )


def lessons_table(deck: Deck, selected: Sequence[int] | None, stats: Stats | None = None) -> Table:
    table = _table("Pelajaran")
    table.add_column("", width=1)
    table.add_column("No", justify="right")
    table.add_column("Kata", justify="right")
    if stats is not None:
        table.add_column("Akurasi", justify="right")
    table.add_column("Status")
    problems = {p.lesson: p for p in deck.problems}
    numbers = sorted(set(deck.lessons) | set(problems))
    for n in numbers:
        mark = (
            Text("●", style="ok") if n in deck.lessons and (selected is None or n in selected) else Text("")
        )
        cards = deck.lessons.get(n, [])
        row: list[Any] = [mark, str(n), str(len(cards))]
        if stats is not None:
            seen = sum(stats.cards[c.key].seen for c in cards if c.key in stats.cards)
            right = sum(stats.cards[c.key].right for c in cards if c.key in stats.cards)
            row.append(f"{right / seen * 100:.0f}%" if seen else "-")
        if n in problems:
            p = problems[n]
            label = f"JP {p.ja_count} ≠ ID {p.id_count}" + ("" if n in deck.lessons else " — dilewati")
            row.append(Text(f"⚠ {label}", style="warn"))
        else:
            row.append(Text("ok", style="ok"))
        table.add_row(*row)
    return table


def words_table(cards: Iterable[Card], title: str | None = None) -> Table:
    table = _table(title)
    table.add_column("P", justify="right", style="muted")
    table.add_column("#", justify="right", style="muted")
    table.add_column("Jepang", style="ja")
    table.add_column("Indonesia", style="idn")
    for c in cards:
        table.add_row(str(c.lesson), str(c.index), c.ja, c.idn)
    return table


def search_table(cards: Iterable[Card], query: str) -> Table:
    return words_table(cards, f"Hasil untuk “{query}”")


def settings_table(settings: Any) -> Table:
    table = _table("Pengaturan")
    table.add_column("Kunci", style="key")
    table.add_column("Nilai")
    table.add_column("Keterangan", style="muted")
    for key, help_text in SETTING_HELP.items():
        table.add_row(key, describe_setting(key, getattr(settings, key)), help_text)
    data_dir = settings.data_dir or "(belum diatur)"
    table.add_row("data", data_dir, "ubah dengan /data <folder>")
    return table


def weak_table(cards: Sequence[Card], stats: Stats) -> Table:
    table = _table("Kata paling lemah")
    table.add_column("P", justify="right", style="muted")
    table.add_column("Jepang", style="ja")
    table.add_column("Indonesia", style="idn")
    table.add_column("Salah", justify="right", style="err")
    table.add_column("Benar", justify="right", style="ok")
    for c in cards:
        s = stats.cards[c.key]
        table.add_row(str(c.lesson), c.ja, c.idn, str(s.wrong), str(s.right))
    return table


def stats_overview(stats: Stats, deck: Deck | None) -> RenderableType:
    total = stats.total_answers
    head = Text()
    head.append(f"{len(stats.sessions)} sesi", style="accent")
    head.append(f"  ·  {total} jawaban  ·  ")
    if total:
        head.append(f"akurasi {stats.total_right / total * 100:.0f}%", style="ok")
    else:
        head.append("belum ada data", style="muted")
    parts: list[RenderableType] = [head]
    if deck is not None and total:
        parts.append(lessons_table(deck, None, stats))
        weak = stats.weak_cards(deck.cards(None), limit=5)
        if weak:
            parts.append(weak_table(weak, stats))
    return Group(*parts)


def history_table(sessions: Sequence[dict[str, Any]]) -> Table:
    table = _table("Riwayat quiz")
    for col in ("Waktu", "Arah", "Mode", "Pelajaran", "Soal", "Skor", "Akurasi", "Durasi"):
        table.add_column(col, justify="right" if col in {"Soal", "Skor", "Akurasi", "Durasi"} else "left")
    for s in sessions:
        table.add_row(
            str(s.get("at", ""))[:16].replace("T", " "),
            describe_setting("direction", s.get("direction", "")),
            describe_setting("mode", s.get("mode", "")),
            str(s.get("lessons", "")).replace("all", "semua"),
            str(s.get("total", "")),
            f"{s.get('points', 0):g}",
            f"{s.get('accuracy', 0):.0f}%",
            f"{s.get('seconds', 0):.0f}s",
        )
    return table


def check_report(deck: Deck) -> RenderableType:
    if not deck.problems:
        return Text(
            f"✓ Data sinkron: {len(deck.lessons)} pelajaran, {len(deck)} kata, semua baris berpasangan.",
            style="ok",
        )
    parts: list[RenderableType] = [
        Text(
            "Jumlah baris Jepang dan Indonesia harus sama per pelajaran (dipasangkan berdasarkan urutan).",
            style="muted",
        ),
        Text(
            "Cari baris pertama yang artinya mulai tidak cocok — di situ ada baris yang hilang/lebih.\n",
            style="muted",
        ),
    ]
    for p in deck.problems:
        parts.append(Text(f"⚠ {p.message}", style="warn"))
        table = _table()
        table.add_column("#", justify="right", style="muted")
        table.add_column("Jepang", style="ja")
        table.add_column("Indonesia", style="idn")
        ja_rows, id_rows = deck.raw_ja.get(p.lesson, []), deck.raw_id.get(p.lesson, [])
        for i, (ja, idn) in enumerate(zip_longest(ja_rows, id_rows, fillvalue="—"), 1):
            table.add_row(str(i), ja, idn)
        parts.append(table)
    return Group(*parts)
