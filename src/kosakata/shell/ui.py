"""UI terminal: output rich + input prompt_toolkit (dengan reader yang bisa diganti untuk tes)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from prompt_toolkit import PromptSession
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.completion import Completer
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.history import FileHistory, History, InMemoryHistory
from rich.console import Console, RenderableType
from rich.text import Text

from .colors import PT_STYLE, THEME

Reader = Callable[[str], str]


class UI:
    def __init__(
        self,
        console: Console | None = None,
        reader: Reader | None = None,
        history_path: Path | None = None,
    ) -> None:
        self.console = console or Console(theme=THEME, highlight=False)
        self._reader = reader  # dipakai tes: reader(label) -> str
        self._history_path = history_path
        self._sessions: dict[str, PromptSession[str]] = {}

    # --- output ---------------------------------------------------------------
    def print(self, *renderables: RenderableType) -> None:
        self.console.print(*renderables)

    def _line(self, symbol: str, style: str, message: str) -> None:
        self.console.print(Text.assemble((f"{symbol} ", style), message))

    def ok(self, message: str) -> None:
        self._line("✓", "ok", message)

    def warn(self, message: str) -> None:
        self._line("!", "warn", message)

    def info(self, message: str) -> None:
        self.console.print(Text(message, style="muted"))

    def error(self, message: str, hint: str | None = None) -> None:
        self._line("✗", "err", message)
        if hint:
            self.console.print(Text(f"  {hint}", style="muted"))

    def clear(self) -> None:
        self.console.clear()

    # --- input ----------------------------------------------------------------
    def _prompt_session(self, kind: str) -> PromptSession[str]:
        if kind not in self._sessions:
            history: History
            if kind == "repl" and self._history_path is not None:
                self._history_path.parent.mkdir(parents=True, exist_ok=True)
                history = FileHistory(str(self._history_path))
            else:
                history = InMemoryHistory()
            self._sessions[kind] = PromptSession(history=history, style=PT_STYLE)
        return self._sessions[kind]

    def read(
        self,
        label: str = "",
        *,
        kind: str = "repl",
        completer: Completer | None = None,
        toolbar: Callable[[], str] | None = None,
        placeholder: str | None = None,
    ) -> str:
        """Baca satu baris. Raise EOFError (Ctrl+D) / KeyboardInterrupt (Ctrl+C)."""
        if self._reader is not None:
            return self._reader(label)
        message = FormattedText(
            [("class:prompt.label", f"{label} " if label else ""), ("class:prompt", "❯ ")]
        )
        return self._prompt_session(kind).prompt(
            message,
            completer=completer,
            bottom_toolbar=toolbar,
            placeholder=FormattedText([("class:placeholder", placeholder)]) if placeholder else None,
            complete_while_typing=True,
            auto_suggest=AutoSuggestFromHistory() if kind == "repl" else None,
        )

    def confirm(self, question: str, *, default: bool = False) -> bool:
        suffix = "[Y/n]" if default else "[y/N]"
        try:
            answer = self.read(f"{question} {suffix}", kind="confirm").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return False
        if not answer:
            return default
        return answer in {"y", "ya", "yes", "iya"}
