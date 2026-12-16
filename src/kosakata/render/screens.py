"""Layar: banner awal, bantuan, intro quiz."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from rich import box
from rich.console import Group, RenderableType
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from kosakata import __version__
from kosakata.core.config import describe_setting
from kosakata.core.quiz import QuizConfig
from kosakata.core.selection import format_lessons

if TYPE_CHECKING:
    from kosakata.shell.registry import Command
    from kosakata.shell.session import Session


def banner(session: Session) -> RenderableType:
    s = session.settings
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="muted", no_wrap=True)
    grid.add_column()
    title = Text()
    title.append("語彙  kosakata", style="title")
    title.append(f"   v{__version__}", style="muted")
    grid.add_row("", title)
    if session.deck is not None:
        deck = session.deck
        grid.add_row("Data", Text(f"{deck.root}  ·  {len(deck.lessons)} pelajaran, {len(deck)} kata"))
    else:
        grid.add_row("Data", Text(session.deck_error or "belum dimuat", style="err"))
    grid.add_row(
        "Aktif",
        Text(
            f"{describe_setting('direction', s.direction)}  ·  {describe_setting('lessons', s.lessons)}  ·  "
            f"{describe_setting('mode', s.mode)}"
        ),
    )
    tips = Text()
    for key, label in (
        ("/quiz", "mulai"),
        ("/switch", "balik arah"),
        ("/lessons", "pilih pelajaran"),
        ("/help", "bantuan"),
    ):
        tips.append(key, style="key")
        tips.append(f" {label}   ", style="muted")
    grid.add_row("", tips)

    parts: list[RenderableType] = [grid]
    if session.deck is not None:
        for problem in session.deck.problems:
            parts.append(Text(f"! {problem.message}", style="warn"))
        if session.deck.problems:
            parts.append(Text("  jalankan /check untuk melihat baris yang bergeser", style="muted"))
    elif session.deck_error:
        parts.append(Text('  atur dengan: /data "C:\\path\\ke\\folder\\Kosakata"', style="muted"))
    return Panel(Group(*parts), border_style="accent", box=box.ROUNDED, padding=(0, 2), expand=False)


def help_table(commands: Iterable[Command]) -> Table:
    table = Table(box=box.SIMPLE_HEAD, header_style="muted", pad_edge=False)
    table.add_column("Perintah", style="key", no_wrap=True)
    table.add_column("Fungsi")
    group = None
    for cmd in commands:
        if cmd.group != group:
            group = cmd.group
            table.add_row(Text(group.upper(), style="accent"), "")
        table.add_row(f"  {cmd.usage}", cmd.summary)
    return table


def help_detail(cmd: Command) -> RenderableType:
    text = Text()
    text.append(f"{cmd.usage}\n", style="key")
    text.append(f"{cmd.summary}\n", style="")
    if cmd.aliases:
        text.append("alias: " + ", ".join(f"/{a}" for a in cmd.aliases) + "\n", style="muted")
    if cmd.details:
        text.append("\n" + cmd.details.strip() + "\n")
    return text


def quiz_intro(total: int, config: QuizConfig, direction_label: str, mode_label: str) -> RenderableType:
    lines = Text()
    lines.append(f"{total} soal", style="accent")
    lines.append(
        f"  ·  {direction_label}  ·  pelajaran {format_lessons(config.lessons).replace('all', 'semua')}"
    )
    lines.append(f"  ·  {mode_label}", style="muted")
    if config.weak:
        lines.append("  ·  kata lemah", style="warn")
    tip = Text()
    if config.mode == "type" and config.direction in ("id-ja", "mixed"):
        tip.append("Jawaban Jepang boleh hiragana/katakana atau romaji (mis. sensei).  ", style="muted")
    if config.mode == "type" and config.hints:
        tip.append("?", style="key")
        tip.append(" hint  ", style="muted")
    tip.append("/skip", style="key")
    tip.append(" lewati  ", style="muted")
    tip.append("/stop", style="key")
    tip.append(" selesai", style="muted")
    return Group(Text(), lines, tip, Text())


def quiz_help() -> RenderableType:
    table = Table.grid(padding=(0, 3))
    table.add_column(style="key")
    table.add_column()
    table.add_row("?  atau  /hint", "tampilkan petunjuk (mengurangi skor)")
    table.add_row("/skip", "lewati soal (dihitung salah)")
    table.add_row("/stop", "hentikan quiz dan lihat hasil")
    table.add_row("1-4 / a-d", "memilih jawaban (mode pilihan ganda)")
    table.add_row("Enter, y/n", "flashcard: lihat jawaban, lalu nilai dirimu")
    return table
