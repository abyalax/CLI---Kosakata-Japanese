from __future__ import annotations

import io
from collections.abc import Callable, Iterable
from pathlib import Path

import pytest
from rich.console import Console

from kosakata.core.config import Store
from kosakata.shell.colors import THEME
from kosakata.shell.commands import load_builtin
from kosakata.shell.registry import registry
from kosakata.shell.repl import Repl
from kosakata.shell.session import Session
from kosakata.shell.ui import UI

load_builtin()

JA = """> header
----
# Pelajaran 1

わたし
あなた
あの　ひと　（かた）
せんせい
きょうし
コンピューター
ここ

# Pelajaran 2

これ
それ
あれ
ほん

# Pelajaran 3

どこ
いす
"""

ID = """> header
----
# Pelajaran 1

saya
anda
orang itu
guru, dosen
guru, dosen
komputer
sini

# Pelajaran 2

ini
itu
itu
buku

# Pelajaran 3

dimana
"""  # pelajaran 3 sengaja kurang satu baris


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    folder = tmp_path / "data"
    folder.mkdir()
    (folder / "Kosakata - Japanese.md").write_text(JA, encoding="utf-8")
    (folder / "Kosakata - Indonesian.md").write_text(ID, encoding="utf-8")
    return folder


class Scripted:
    """Reader palsu: mengembalikan input berurutan; EOFError bila habis."""

    def __init__(self, lines: Iterable[str]) -> None:
        self.lines = list(lines)
        self.labels: list[str] = []

    def __call__(self, label: str) -> str:
        self.labels.append(label)
        if not self.lines:
            raise EOFError
        return self.lines.pop(0)


@pytest.fixture
def make_session(
    tmp_path: Path, data_dir: Path
) -> Callable[..., tuple[Session, Repl, io.StringIO, Scripted]]:
    def factory(inputs: Iterable[str] = ()) -> tuple[Session, Repl, io.StringIO, Scripted]:
        out = io.StringIO()
        console = Console(file=out, theme=THEME, width=110, force_terminal=False, highlight=False)
        reader = Scripted(inputs)
        ui = UI(console, reader=reader)
        session = Session.bootstrap(ui, Store(tmp_path / "home"), data=str(data_dir))
        return session, Repl(session, registry), out, reader

    return factory
