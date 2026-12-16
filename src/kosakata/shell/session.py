"""State sesi: pengaturan, statistik, deck yang termuat, dan hasil quiz terakhir."""

from __future__ import annotations

import os
import random
from dataclasses import dataclass, field
from pathlib import Path

from kosakata.core.config import Settings, Store
from kosakata.core.loader import DataError, load_deck
from kosakata.core.models import Deck
from kosakata.core.quiz import Question, QuizConfig
from kosakata.core.stats import Stats

from .errors import ShellError
from .ui import UI


@dataclass
class Session:
    ui: UI
    store: Store
    settings: Settings
    stats: Stats
    data_override: str | None = None
    deck: Deck | None = None
    deck_error: str | None = None
    last_wrong: list[Question] = field(default_factory=list)
    last_config: QuizConfig | None = None
    rng: random.Random = field(default_factory=random.Random)

    @classmethod
    def bootstrap(cls, ui: UI, store: Store, data: str | None = None) -> Session:
        session = cls(
            ui=ui, store=store, settings=store.load_settings(), stats=store.load_stats(), data_override=data
        )
        session.load_deck()
        if data and session.deck is not None:  # ingat folder yang berhasil dimuat
            session.settings.data_dir = str(session.deck.root)
            session.save_settings()
        return session

    # --- data ---------------------------------------------------------------
    def data_path(self) -> Path | None:
        for candidate in (self.data_override, os.environ.get("KOSAKATA_DATA"), self.settings.data_dir):
            if candidate:
                return Path(os.path.expandvars(candidate)).expanduser()
        local = Path.cwd() / "data"
        return local if local.is_dir() else None

    def load_deck(self) -> Deck | None:
        path = self.data_path()
        self.deck, self.deck_error = None, None
        if path is None:
            self.deck_error = "Folder data belum diatur."
            return None
        try:
            self.deck = load_deck(path, strict=self.settings.strict)
        except DataError as exc:
            self.deck_error = str(exc)
        return self.deck

    def require_deck(self) -> Deck:
        if self.deck is None:
            raise ShellError(
                self.deck_error or "Data belum dimuat.",
                hint='Atur folder data dengan: /data "C:\\path\\ke\\Kosakata"',
            )
        if not len(self.deck):
            raise ShellError(
                "Tidak ada kata yang valid di data.", hint="Jalankan /check untuk melihat masalahnya."
            )
        return self.deck

    # --- simpan -------------------------------------------------------------
    def save_settings(self) -> None:
        self.store.save_settings(self.settings)

    def save_stats(self) -> None:
        self.store.save_stats(self.stats)

    def save(self) -> None:
        self.save_settings()
        self.save_stats()
