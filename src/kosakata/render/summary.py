"""Ringkasan akhir quiz."""

from __future__ import annotations

from collections.abc import Sequence

from rich import box
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from kosakata.core.quiz import Result, Summary


def fmt_seconds(seconds: float) -> str:
    minutes, secs = divmod(round(seconds), 60)
    return f"{minutes}m {secs:02d}s" if minutes else f"{secs}s"


def _verdict_line(accuracy: float) -> str:
    if accuracy >= 90:
        return "Luar biasa!"
    if accuracy >= 70:
        return "Bagus — tinggal sedikit lagi."
    if accuracy >= 50:
        return "Lumayan. Ulangi kata yang salah supaya menempel."
    return "Tetap semangat — ulangi lagi, pasti naik."


def summary_panel(s: Summary, *, stopped: bool = False, planned: int = 0, timer: bool = True) -> Panel:
    grid = Table.grid(padding=(0, 3))
    grid.add_column(style="muted")
    grid.add_column()
    grid.add_row("Skor", Text(f"{s.points:g} / {s.total}", style="accent"))
    grid.add_row("Akurasi", Text(f"{s.accuracy:.0f}%", style="ok" if s.accuracy >= 70 else "warn"))
    detail = Text()
    detail.append(f"{s.correct} benar", style="ok")
    detail.append("  ·  ")
    detail.append(f"{s.close} hampir", style="warn")
    detail.append("  ·  ")
    detail.append(f"{s.wrong} salah", style="err")
    detail.append("  ·  ")
    detail.append(f"{s.skipped} lewat", style="muted")
    grid.add_row("Rincian", detail)
    if timer:
        grid.add_row("Waktu", f"{fmt_seconds(s.seconds)}  (rata-rata {s.average:.1f}s / soal)")
    grid.add_row("Streak terbaik", str(s.best_streak))
    title = "Quiz dihentikan" if stopped and planned and s.total < planned else "Quiz selesai"
    return Panel(
        grid,
        title=Text(title, style="accent"),
        subtitle=Text(_verdict_line(s.accuracy), style="muted"),
        border_style="accent",
        padding=(1, 3),
        expand=False,
    )


def wrong_table(results: Sequence[Result]) -> Table:
    table = Table(
        title="Kata yang perlu diulang", title_style="title", box=box.SIMPLE_HEAD, header_style="muted"
    )
    table.add_column("Soal")
    table.add_column("Jawaban")
    for r in results:
        if r.ok:
            continue
        q = r.question
        prompt_style = "idn" if q.direction == "id-ja" else "ja"
        answer_style = "ja" if q.direction == "id-ja" else "idn"
        table.add_row(Text(q.prompt, style=prompt_style), Text(" / ".join(q.shown), style=answer_style))
    return table
