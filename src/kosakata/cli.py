"""Entry point: `kosakata` (REPL) atau `kosakata <perintah>` (sekali jalan)."""

from __future__ import annotations

import argparse
import contextlib
import sys

from rich.console import Console

from kosakata import __version__
from kosakata.core.config import Store
from kosakata.shell.colors import THEME
from kosakata.shell.commands import load_builtin
from kosakata.shell.registry import registry
from kosakata.shell.repl import Repl
from kosakata.shell.session import Session
from kosakata.shell.ui import UI


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kosakata",
        description="CLI interaktif untuk latihan kosakata Jepang <-> Indonesia.",
        epilog=(
            r'Contoh: kosakata --data "C:\Users\abya\OneDrive\Documents\Jepang\Kosakata"  |  '
            "kosakata quiz -d ja-id -l 1-2"
        ),
    )
    parser.add_argument("-V", "--version", action="version", version=f"kosakata {__version__}")
    parser.add_argument(
        "-D", "--data", metavar="FOLDER", help="folder berisi file *Japanese*.md & *Indonesian*.md"
    )
    parser.add_argument("--home", metavar="FOLDER", help="folder config & statistik (default: ~/.kosakata)")
    parser.add_argument("--no-color", action="store_true", help="matikan warna")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="perintah langsung, mis. quiz -d ja-id")
    return parser


def _ensure_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            with contextlib.suppress(OSError, ValueError):
                reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _ensure_utf8()
    load_builtin()

    store = Store.default(args.home)
    ui = UI(
        Console(theme=THEME, highlight=False, no_color=args.no_color),
        history_path=store.history_path,
    )
    session = Session.bootstrap(ui, store, data=args.data)
    repl = Repl(session, registry)
    try:
        if args.command:
            line = " ".join(f'"{t}"' if " " in t else t for t in args.command)
            return repl.run_once(line)
        repl.run()
    except KeyboardInterrupt:
        session.save()
        return 130
    return 0
