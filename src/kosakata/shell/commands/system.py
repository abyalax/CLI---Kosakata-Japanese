"""Perintah sistem: /help, /clear, /version, /exit."""

from __future__ import annotations

from kosakata import __version__, render

from ..errors import ExitShell
from ..registry import registry
from ..session import Session


def _complete_help(_session: Session, done: list[str], _current: str) -> list[tuple[str, str]]:
    if done:
        return []
    return [(c.name, c.summary) for c in registry.commands()]


@registry.command(
    "help",
    aliases=("h", "?"),
    summary="Daftar perintah, atau detail satu perintah",
    usage="/help [perintah]",
    group="Sistem",
    complete=_complete_help,
)
def help_cmd(session: Session, args: list[str]) -> None:
    ui = session.ui
    if args:
        ui.print(render.help_detail(registry.resolve(args[0].lstrip("/"))))
        return
    ui.print(render.help_table(registry.commands()))
    ui.info("Tab melengkapi perintah · ↑/↓ riwayat · Ctrl+C dua kali atau /exit untuk keluar")


@registry.command("clear", aliases=("cls",), summary="Bersihkan layar", group="Sistem")
def clear_cmd(session: Session, args: list[str]) -> None:
    session.ui.clear()


@registry.command("version", aliases=("v",), summary="Tampilkan versi", group="Sistem")
def version_cmd(session: Session, args: list[str]) -> None:
    session.ui.info(f"kosakata {__version__}")


@registry.command("exit", aliases=("quit", "q", "keluar"), summary="Keluar dari kosakata", group="Sistem")
def exit_cmd(session: Session, args: list[str]) -> None:
    raise ExitShell
