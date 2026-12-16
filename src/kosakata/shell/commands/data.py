"""Perintah data: /words /search /check /reload /data."""

from __future__ import annotations

import os
from pathlib import Path

from kosakata import render
from kosakata.core.kana import canon_ja
from kosakata.core.loader import DataError, load_deck
from kosakata.core.selection import parse_lessons
from kosakata.core.text import canon_id

from ..completer import lesson_options
from ..errors import ShellError, UsageError
from ..registry import registry
from ..session import Session


def _deck_summary(session: Session) -> None:
    deck = session.deck
    if deck is None:
        return
    session.ui.ok(f"{len(deck.lessons)} pelajaran, {len(deck)} kata  ·  {deck.root}")
    for problem in deck.problems:
        session.ui.warn(problem.message)
    if deck.problems:
        session.ui.info("  jalankan /check untuk melihat baris yang bergeser")


@registry.command(
    "words",
    aliases=("kata", "list"),
    summary="Lihat daftar kata (pelajaran terpilih, atau yang disebut)",
    usage="/words [pelajaran]",
    group="Data",
    complete=lambda s, done, cur: lesson_options(s),
)
def words_cmd(session: Session, args: list[str]) -> None:
    deck = session.require_deck()
    try:
        selection = parse_lessons(" ".join(args) or session.settings.lessons, deck.lesson_numbers)
    except ValueError as exc:
        raise UsageError(str(exc)) from exc
    session.ui.print(render.words_table(deck.cards(selection), "Daftar kata"))


@registry.command(
    "search",
    aliases=("cari", "find"),
    summary="Cari kata (Indonesia, Jepang, atau romaji)",
    usage="/search <kata>",
    group="Data",
)
def search_cmd(session: Session, args: list[str]) -> None:
    query = " ".join(args).strip()
    if not query:
        raise UsageError("Tulis kata yang dicari.", hint="/search guru   atau   /search sensei")
    deck = session.require_deck()
    q_id, q_ja = canon_id(query), canon_ja(query, romaji=True)
    hits = [
        c
        for c in deck.cards(None)
        if (q_id and q_id in canon_id(c.idn)) or (q_ja and q_ja in canon_ja(c.ja)) or query in c.ja
    ]
    if not hits:
        session.ui.info(f"Tidak ada hasil untuk “{query}”.")
        return
    session.ui.print(render.search_table(hits, query))


@registry.command(
    "check",
    aliases=("validate", "cek"),
    summary="Periksa sinkronisasi data Jepang ↔ Indonesia",
    group="Data",
)
def check_cmd(session: Session, args: list[str]) -> None:
    deck = session.require_deck() if session.deck is None else session.deck
    session.ui.print(render.check_report(deck))


@registry.command("reload", aliases=("muat",), summary="Muat ulang file data dari disk", group="Data")
def reload_cmd(session: Session, args: list[str]) -> None:
    if session.load_deck() is None:
        raise ShellError(session.deck_error or "Gagal memuat data.")
    _deck_summary(session)


@registry.command(
    "data",
    summary="Lihat / atur folder data",
    usage='/data ["C:\\path\\ke\\Kosakata"]',
    group="Data",
    details=(
        "Folder harus berisi dua file markdown yang namanya mengandung 'Japanese' dan 'Indonesian',\n"
        "mis. 'Kosakata - Japanese.md' dan 'Kosakata - Indonesian.md'. Folder diingat untuk sesi berikutnya."
    ),
)
def data_cmd(session: Session, args: list[str]) -> None:
    ui = session.ui
    if not args:
        deck = session.deck
        if deck is None:
            raise ShellError(
                session.deck_error or "Folder data belum diatur.", hint='/data "C:\\path\\ke\\Kosakata"'
            )
        ui.info(f"Folder : {deck.root}")
        ui.info(f"Jepang : {deck.ja_file.name if deck.ja_file else '-'}")
        ui.info(f"Indo   : {deck.id_file.name if deck.id_file else '-'}")
        _deck_summary(session)
        return
    path = Path(os.path.expandvars(" ".join(args))).expanduser()
    try:
        deck = load_deck(path, strict=session.settings.strict)
    except DataError as exc:
        raise ShellError(str(exc)) from exc
    session.data_override = None
    session.settings.data_dir = str(deck.root)
    session.save_settings()
    session.deck, session.deck_error = deck, None
    _deck_summary(session)
