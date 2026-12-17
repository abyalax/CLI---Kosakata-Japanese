"""Perintah pengaturan: /direction /switch /lessons /mode /count /set /settings."""

from __future__ import annotations

from kosakata import render
from kosakata.core.config import SETTING_KEYS, coerce_setting, describe_setting
from kosakata.core.selection import parse_lessons

from ..completer import DIRECTION_OPTIONS, MODE_OPTIONS, choices, lesson_options
from ..errors import UsageError
from ..registry import registry
from ..session import Session

_ON_OFF = {"on": "aktif", "off": "nonaktif"}


def apply_setting(session: Session, key: str, raw: str) -> None:
    """Validasi, simpan, dan umumkan perubahan satu pengaturan."""
    try:
        value = coerce_setting(key, raw)
        if key == "lessons" and session.deck is not None:
            parse_lessons(value, session.deck.lesson_numbers)  # pastikan pelajarannya ada
    except ValueError as exc:
        raise UsageError(str(exc)) from exc
    setattr(session.settings, key, value)
    session.save_settings()
    if key == "strict":
        session.load_deck()
    session.ui.ok(f"{key} → {describe_setting(key, value)}")


@registry.command(
    "direction",
    aliases=("dir", "arah"),
    summary="Atur arah soal: id-ja, ja-id, mixed",
    usage="/direction [id-ja|ja-id|mixed]",
    group="Pengaturan",
    complete=choices(DIRECTION_OPTIONS),
)
def direction_cmd(session: Session, args: list[str]) -> None:
    if not args:
        session.ui.info(f"Arah saat ini: {describe_setting('direction', session.settings.direction)}")
        session.ui.info("Ubah dengan /direction id-ja | ja-id | mixed  (atau /switch untuk membalik)")
        return
    apply_setting(session, "direction", " ".join(args))


@registry.command(
    "switch",
    aliases=("swap", "flip", "balik"),
    summary="Balik arah: Indonesia→Jepang ⇄ Jepang→Indonesia",
    group="Pengaturan",
)
def switch_cmd(session: Session, args: list[str]) -> None:
    new = {"id-ja": "ja-id", "ja-id": "id-ja"}.get(session.settings.direction, "id-ja")
    apply_setting(session, "direction", new)


@registry.command(
    "lessons",
    aliases=("lesson", "pelajaran"),
    summary="Lihat / pilih pelajaran yang diuji",
    usage="/lessons [all|1|1,3|2-4]",
    group="Pengaturan",
    details="Tanpa argumen: tampilkan daftar pelajaran. Contoh: /lessons 1-3,5   /lessons all",
    complete=lambda s, done, cur: lesson_options(s),
)
def lessons_cmd(session: Session, args: list[str]) -> None:
    if args:
        apply_setting(session, "lessons", " ".join(args))
        return
    deck = session.require_deck()
    selected = parse_lessons(session.settings.lessons, deck.lesson_numbers)
    session.ui.print(render.lessons_table(deck, selected, session.stats))
    session.ui.info("● = ikut quiz. Ubah dengan /lessons 1-3 atau /lessons all")


@registry.command(
    "mode",
    summary="Atur mode: type (ketik), choice (pilihan ganda), flash (flashcard)",
    usage="/mode [type|choice|flash]",
    group="Pengaturan",
    complete=choices(MODE_OPTIONS),
)
def mode_cmd(session: Session, args: list[str]) -> None:
    if not args:
        session.ui.info(f"Mode saat ini: {describe_setting('mode', session.settings.mode)}")
        return
    apply_setting(session, "mode", " ".join(args))


@registry.command(
    "count",
    aliases=("jumlah",),
    summary="Jumlah soal per quiz (all = semua kata)",
    usage="/count [angka|all]",
    group="Pengaturan",
    complete=choices({"all": "semua kata", "10": "10 soal", "20": "20 soal"}),
)
def count_cmd(session: Session, args: list[str]) -> None:
    if not args:
        session.ui.info(f"Jumlah soal: {describe_setting('count', session.settings.count)}")
        return
    apply_setting(session, "count", " ".join(args))


def _complete_set(session: Session, done: list[str], current: str):
    if not done:
        return [(k, "") for k in SETTING_KEYS]
    key = done[0]
    if key == "direction":
        return list(DIRECTION_OPTIONS.items())
    if key == "mode":
        return list(MODE_OPTIONS.items())
    if key == "lessons":
        return lesson_options(session)
    if key in ("shuffle", "typo", "hints", "strict", "timer"):
        return list(_ON_OFF.items())
    return []


@registry.command(
    "set",
    summary="Ubah pengaturan: /set <kunci> <nilai>",
    usage="/set <kunci> <nilai>",
    group="Pengaturan",
    details="Kunci: " + ", ".join(SETTING_KEYS) + "\nTanpa argumen: tampilkan semua pengaturan.",
    complete=_complete_set,
)
def set_cmd(session: Session, args: list[str]) -> None:
    if not args:
        session.ui.print(render.settings_table(session.settings))
        return
    key = args[0].lower()
    if key not in SETTING_KEYS:
        raise UsageError(f"Kunci tidak dikenal: {key}", hint="Kunci: " + ", ".join(SETTING_KEYS))
    if len(args) < 2:
        raise UsageError(f"Nilai untuk '{key}' belum diisi.", hint=f"/set {key} <nilai>")
    apply_setting(session, key, " ".join(args[1:]))


@registry.command("settings", aliases=("config",), summary="Tampilkan semua pengaturan", group="Pengaturan")
def settings_cmd(session: Session, args: list[str]) -> None:
    session.ui.print(render.settings_table(session.settings))
