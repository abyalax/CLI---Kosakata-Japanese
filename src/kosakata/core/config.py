"""Pengaturan pengguna + lokasi penyimpanan (JSON di ~/.kosakata atau $KOSAKATA_HOME)."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

from .selection import ALL_WORDS, format_lessons, parse_lessons
from .stats import Stats

DIRECTIONS = ("id-ja", "ja-id", "mixed")
MODES = ("type", "choice", "flash")
DIRECTION_LABEL = {"id-ja": "Indonesia → Jepang", "ja-id": "Jepang → Indonesia", "mixed": "Campur"}
MODE_LABEL = {"type": "ketik", "choice": "pilihan ganda", "flash": "flashcard"}


class SettingError(ValueError):
    """Nilai pengaturan tidak valid."""


@dataclass
class Settings:
    data_dir: str = ""
    direction: str = "id-ja"
    lessons: str = "all"
    mode: str = "type"
    count: int = 0  # 0 = semua kata
    shuffle: bool = True
    typo: bool = True
    hints: bool = True
    strict: bool = True
    choices: int = 4
    timer: bool = True


SETTING_HELP: dict[str, str] = {
    "direction": "arah soal: id-ja (Indonesia→Jepang), ja-id (Jepang→Indonesia), mixed (campur)",
    "lessons": "pelajaran yang diuji: all, 1, 1,3, 2-4, 1-3,5",
    "mode": "mode jawaban: type (ketik), choice (pilihan ganda), flash (flashcard)",
    "count": "jumlah soal per quiz (0 / all = semua kata)",
    "shuffle": "acak urutan soal (on/off)",
    "typo": "toleransi typo 1-2 huruf untuk jawaban Indonesia (on/off)",
    "hints": "izinkan hint ? saat quiz (on/off)",
    "strict": "lewati pelajaran yang jumlah baris JP ≠ ID (on/off); off = pasangkan sebisanya",
    "choices": "jumlah pilihan pada mode pilihan ganda (2-6)",
    "timer": "timer per soal (on/off)",
}
SETTING_KEYS = tuple(SETTING_HELP)
BOOL_KEYS = ("shuffle", "typo", "hints", "strict", "timer")

_TRUE = {"on", "true", "yes", "y", "ya", "1", "aktif", "hidup"}
_FALSE = {"off", "false", "no", "n", "tidak", "t", "0", "mati", "nonaktif"}

_LANG = {
    **dict.fromkeys(("id", "in", "idn", "indo", "indonesia", "indonesian"), "id"),
    **dict.fromkeys(("ja", "jp", "jpn", "jepang", "japan", "japanese", "nihon"), "ja"),
}
_MODE_ALIAS = {
    **dict.fromkeys(("type", "ketik", "typing", "tulis"), "type"),
    **dict.fromkeys(("choice", "pilihan", "pg", "mc", "multiple", "pilgan"), "choice"),
    **dict.fromkeys(("flash", "flashcard", "kartu", "card"), "flash"),
}


def normalize_direction(value: str) -> str:
    v = value.strip().lower()
    if v in {"mixed", "campur", "acak", "random", "both", "dua"}:
        return "mixed"
    parts = [p for p in re.split(r"[-_>→\s]+", v) if p]
    if len(parts) == 2 and parts[0] in _LANG and parts[1] in _LANG and _LANG[parts[0]] != _LANG[parts[1]]:
        return f"{_LANG[parts[0]]}-{_LANG[parts[1]]}"
    raise SettingError(f"Arah tidak valid: '{value}'. Pilih: id-ja, ja-id, mixed")


def normalize_mode(value: str) -> str:
    mode = _MODE_ALIAS.get(value.strip().lower())
    if mode is None:
        raise SettingError(f"Mode tidak valid: '{value}'. Pilih: type, choice, flash")
    return mode


def parse_bool(value: str) -> bool:
    v = value.strip().lower()
    if v in _TRUE:
        return True
    if v in _FALSE:
        return False
    raise SettingError(f"Nilai harus on/off (atau ya/tidak), bukan '{value}'")


def _int(value: str) -> int:
    try:
        return int(value.strip())
    except ValueError:
        raise SettingError(f"Harus berupa angka, bukan '{value}'") from None


def coerce_setting(key: str, raw: str) -> Any:
    raw = raw.strip()
    if key == "direction":
        return normalize_direction(raw)
    if key == "mode":
        return normalize_mode(raw)
    if key == "lessons":
        return format_lessons(parse_lessons(raw))
    if key == "count":
        if raw.lower() in ALL_WORDS | {"unlimited"}:
            return 0
        n = _int(raw)
        if n < 0:
            raise SettingError("count tidak boleh negatif")
        return n
    if key == "choices":
        n = _int(raw)
        if not 2 <= n <= 6:
            raise SettingError("choices harus antara 2 dan 6")
        return n
    if key in BOOL_KEYS:
        return parse_bool(raw)
    raise SettingError(f"Pengaturan tidak dikenal: {key}")


def describe_setting(key: str, value: Any) -> str:
    if key == "direction":
        return DIRECTION_LABEL.get(value, str(value))
    if key == "mode":
        return MODE_LABEL.get(value, str(value))
    if key == "lessons":
        return "semua" if value in ALL_WORDS else f"pelajaran {value}"
    if key == "count":
        return "semua kata" if not value else f"{value} soal"
    if isinstance(value, bool):
        return "aktif" if value else "nonaktif"
    return str(value)


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


@dataclass
class Store:
    """Lokasi & I/O file penyimpanan."""

    home: Path

    @classmethod
    def default(cls, home: str | os.PathLike[str] | None = None) -> Store:
        chosen = home or os.environ.get("KOSAKATA_HOME") or (Path.home() / ".kosakata")
        return cls(Path(chosen).expanduser())

    @property
    def settings_path(self) -> Path:
        return self.home / "config.json"

    @property
    def stats_path(self) -> Path:
        return self.home / "stats.json"

    @property
    def history_path(self) -> Path:
        return self.home / "history.txt"

    def load_settings(self) -> Settings:
        settings = Settings()
        data = _read_json(self.settings_path)
        if isinstance(data, dict):
            for f in fields(Settings):
                if f.name in data and type(data[f.name]) is type(getattr(settings, f.name)):
                    setattr(settings, f.name, data[f.name])
        return settings

    def save_settings(self, settings: Settings) -> None:
        _write_json(self.settings_path, asdict(settings))

    def load_stats(self) -> Stats:
        return Stats.from_dict(_read_json(self.stats_path))

    def save_stats(self, stats: Stats) -> None:
        _write_json(self.stats_path, stats.to_dict())
