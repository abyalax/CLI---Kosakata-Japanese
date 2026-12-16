"""Auto-complete: nama perintah (dengan keterangan) dan argumen per perintah."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from typing import TYPE_CHECKING, ClassVar

from prompt_toolkit.completion import CompleteEvent, Completer, Completion
from prompt_toolkit.document import Document

from kosakata.core.config import DIRECTION_LABEL, MODE_LABEL

from .registry import ArgCompleter, Registry

if TYPE_CHECKING:
    from .session import Session


def choices(options: dict[str, str]) -> ArgCompleter:
    """Completer argumen sederhana: daftar tetap (nilai -> keterangan)."""
    return lambda _session, _done, _current: list(options.items())


def lesson_options(session: Session) -> list[tuple[str, str]]:
    out = [("all", "semua pelajaran")]
    if session.deck is not None:
        out += [(str(n), f"{len(session.deck.lessons[n])} kata") for n in session.deck.lesson_numbers]
    return out


DIRECTION_OPTIONS = {k: v for k, v in DIRECTION_LABEL.items()}
MODE_OPTIONS = {k: v for k, v in MODE_LABEL.items()}


class SlashCompleter(Completer):
    """Melengkapi '/perintah' lalu argumennya."""

    def __init__(self, registry: Registry, session: Session) -> None:
        self.registry = registry
        self.session = session

    def get_completions(self, document: Document, complete_event: CompleteEvent) -> Iterator[Completion]:
        token_text = document.text_before_cursor.lstrip()
        if not token_text:
            return
        slash = token_text.startswith("/")
        body = token_text[1:] if slash else token_text

        if " " not in body:  # masih mengetik nama perintah
            prefix = body.lower()
            for command in self.registry.commands():
                if command.name.startswith(prefix):
                    yield Completion(
                        ("/" if slash else "") + command.name,
                        start_position=-len(token_text),
                        display=f"/{command.name}",
                        display_meta=command.summary,
                    )
                elif prefix:
                    for alias in command.aliases:
                        if alias.startswith(prefix):
                            yield Completion(
                                ("/" if slash else "") + alias,
                                start_position=-len(token_text),
                                display=f"/{alias}",
                                display_meta=f"alias /{command.name}",
                            )
            return

        parts = body.split(" ")
        command = self.registry.get(parts[0])
        if command is None or command.complete is None:
            return
        done = [p for p in parts[1:-1] if p]
        current = parts[-1]
        for value, meta in command.complete(self.session, done, current):
            if value.lower().startswith(current.lower()):
                yield Completion(value, start_position=-len(current), display_meta=meta)


class QuizCompleter(Completer):
    """Saran perintah di dalam quiz (hanya muncul setelah mengetik '/')."""

    COMMANDS: ClassVar[dict[str, str]] = {
        "/hint": "tampilkan petunjuk",
        "/skip": "lewati soal",
        "/stop": "hentikan quiz",
        "/help": "bantuan",
    }

    def get_completions(self, document: Document, complete_event: CompleteEvent) -> Iterator[Completion]:
        text = document.text_before_cursor
        if not text.startswith("/") or " " in text:
            return
        for name, meta in self.COMMANDS.items():
            if name.startswith(text.lower()):
                yield Completion(name, start_position=-len(text), display_meta=meta)


def prefixed(options: Iterable[str]) -> list[tuple[str, str]]:
    return [(o, "") for o in options]
