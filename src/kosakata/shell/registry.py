"""Registry perintah: daftar, alias, dispatch, dan saran 'maksud kamu...?'."""

from __future__ import annotations

import difflib
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .args import tokenize
from .errors import UnknownCommand

if TYPE_CHECKING:
    from .session import Session

Handler = Callable[["Session", list[str]], None]
Completion = tuple[str, str]  # (nilai, keterangan)
ArgCompleter = Callable[["Session", list[str], str], Sequence[Completion]]

GROUP_ORDER = ("Quiz", "Pengaturan", "Data", "Statistik", "Sistem")


@dataclass(frozen=True)
class Command:
    name: str
    handler: Handler
    summary: str
    usage: str = ""
    aliases: tuple[str, ...] = ()
    group: str = "Sistem"
    details: str = ""
    complete: ArgCompleter | None = None


class Registry:
    def __init__(self) -> None:
        self._primary: dict[str, Command] = {}
        self._lookup: dict[str, Command] = {}

    def register(self, command: Command) -> None:
        for name in (command.name, *command.aliases):
            if name in self._lookup:
                raise ValueError(f"Perintah ganda: {name}")
            self._lookup[name] = command
        self._primary[command.name] = command

    def command(
        self,
        name: str,
        *,
        summary: str,
        usage: str = "",
        aliases: tuple[str, ...] = (),
        group: str = "Sistem",
        details: str = "",
        complete: ArgCompleter | None = None,
    ) -> Callable[[Handler], Handler]:
        def decorator(fn: Handler) -> Handler:
            self.register(Command(name, fn, summary, usage or f"/{name}", aliases, group, details, complete))
            return fn

        return decorator

    def get(self, name: str) -> Command | None:
        return self._lookup.get(name.lower())

    def resolve(self, name: str) -> Command:
        command = self.get(name)
        if command is not None:
            return command
        close = difflib.get_close_matches(name.lower(), list(self._lookup), n=1, cutoff=0.6)
        hint = f"Maksud kamu /{close[0]}?" if close else "Ketik /help untuk daftar perintah."
        raise UnknownCommand(f"Perintah tidak dikenal: {name}", hint)

    def commands(self) -> list[Command]:
        order = {g: i for i, g in enumerate(GROUP_ORDER)}
        return sorted(self._primary.values(), key=lambda c: (order.get(c.group, 99), c.name))

    def dispatch(self, session: Session, line: str) -> None:
        line = line.strip()
        if not line:
            return
        tokens = tokenize(line[1:] if line.startswith("/") else line)
        if not tokens:
            return
        self.resolve(tokens[0]).handler(session, tokens[1:])


registry = Registry()
