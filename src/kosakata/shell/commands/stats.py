"""Perintah statistik: /stats /weak /history /reset-stats."""

from __future__ import annotations

from kosakata import render

from ..errors import UsageError
from ..registry import registry
from ..session import Session


@registry.command("stats", aliases=("statistik",), summary="Ringkasan progres belajar", group="Statistik")
def stats_cmd(session: Session, args: list[str]) -> None:
    session.ui.print(render.stats_overview(session.stats, session.deck))


@registry.command(
    "weak",
    aliases=("lemah",),
    summary="Daftar kata yang paling sering salah",
    usage="/weak [jumlah]",
    group="Statistik",
)
def weak_cmd(session: Session, args: list[str]) -> None:
    deck = session.require_deck()
    try:
        limit = int(args[0]) if args else 15
    except ValueError as exc:
        raise UsageError("Jumlah harus angka.", hint="/weak 20") from exc
    cards = session.stats.weak_cards(deck.cards(None), limit=limit)
    if not cards:
        session.ui.info("Belum ada kata lemah — kerjakan quiz dulu.")
        return
    session.ui.print(render.weak_table(cards, session.stats))
    session.ui.info("Latih khusus kata ini dengan /quiz --weak")


@registry.command(
    "history",
    aliases=("riwayat",),
    summary="Riwayat quiz terakhir",
    usage="/history [jumlah]",
    group="Statistik",
)
def history_cmd(session: Session, args: list[str]) -> None:
    try:
        limit = int(args[0]) if args else 10
    except ValueError as exc:
        raise UsageError("Jumlah harus angka.", hint="/history 20") from exc
    sessions = session.stats.sessions[-limit:]
    if not sessions:
        session.ui.info("Belum ada riwayat quiz.")
        return
    session.ui.print(render.history_table(sessions))


@registry.command("reset-stats", summary="Hapus semua statistik & riwayat", group="Statistik")
def reset_stats_cmd(session: Session, args: list[str]) -> None:
    if session.ui.confirm("Hapus semua statistik dan riwayat quiz?"):
        session.stats.reset()
        session.save_stats()
        session.ui.ok("Statistik dihapus.")
    else:
        session.ui.info("Dibatalkan.")
