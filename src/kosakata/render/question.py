"""Panel soal dan umpan balik jawaban."""

from __future__ import annotations

from rich.console import Group, RenderableType
from rich.panel import Panel
from rich.text import Text

from kosakata.core.config import DIRECTION_LABEL
from kosakata.core.quiz import CLOSE, CORRECT, SKIPPED, Question, Result


def question_panel(q: Question, number: int, total: int) -> Panel:
    style = "idn" if q.direction == "id-ja" else "ja"
    return Panel(
        Text(q.prompt, style=style, justify="center"),
        title=Text(f"Soal {number}/{total}", style="accent"),
        subtitle=Text(DIRECTION_LABEL[q.direction], style="muted"),
        border_style="accent",
        padding=(1, 4),
        width=58,
    )


def choices_view(q: Question) -> Text:
    text = Text()
    for i, option in enumerate(q.choices, 1):
        style = "ja" if q.direction == "id-ja" else "idn"
        text.append(f"  {i}", style="key")
        text.append("  ")
        text.append(option, style=style)
        text.append("\n")
    return text


def reveal_view(q: Question) -> Text:
    style = "ja" if q.direction == "id-ja" else "idn"
    text = Text("  jawaban: ", style="muted")
    text.append(" / ".join(q.shown), style=style)
    return text


def feedback(res: Result, streak: int = 0) -> RenderableType:
    q = res.question
    shown = " / ".join(q.shown)
    line = Text("  ")
    if res.verdict == CORRECT:
        line.append("✓ Benar", style="ok")
        line.append(f"  {shown}")
        if res.hints:
            line.append(f"  (hint ×{res.hints}, +{res.points:g})", style="muted")
        if streak >= 3:
            line.append(f"  streak ×{streak}", style="warn")
    elif res.verdict == CLOSE:
        line.append("≈ Hampir benar", style="warn")
        line.append(f"  jawabanmu “{res.given}”, tulisan yang benar: {shown}")
    elif res.verdict == SKIPPED:
        line.append("→ Dilewati", style="warn")
        line.append(f"  jawaban: {shown}")
    else:
        line.append("✗ Salah", style="err")
        if res.given:
            given = res.given
            if res.interpreted and res.interpreted != res.given:
                given = f"{res.given} → {res.interpreted}"
            line.append(f"  jawabanmu: {given}", style="muted")
            line.append("  ·  ")
        else:
            line.append("  ")
        line.append(f"benar: {shown}")
    return Group(line, Text())
