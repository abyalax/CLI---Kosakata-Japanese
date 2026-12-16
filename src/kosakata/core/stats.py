"""Statistik belajar per kata + riwayat sesi quiz."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .models import Card

MAX_SESSIONS = 200


@dataclass
class CardStat:
    right: int = 0
    wrong: int = 0
    last: str = ""

    @property
    def seen(self) -> int:
        return self.right + self.wrong


class Stats:
    def __init__(self) -> None:
        self.cards: dict[str, CardStat] = {}
        self.sessions: list[dict[str, Any]] = []

    # --- pencatatan -----------------------------------------------------
    def record(self, key: str, ok: bool) -> None:
        stat = self.cards.setdefault(key, CardStat())
        if ok:
            stat.right += 1
        else:
            stat.wrong += 1
        stat.last = datetime.now().isoformat(timespec="seconds")

    def add_session(self, **data: Any) -> None:
        self.sessions.append({"at": datetime.now().isoformat(timespec="seconds"), **data})
        del self.sessions[:-MAX_SESSIONS]

    def reset(self) -> None:
        self.cards.clear()
        self.sessions.clear()

    # --- kueri ------------------------------------------------------------
    def weakness(self, key: str) -> float:
        """0 = belum pernah salah; makin besar makin lemah."""
        stat = self.cards.get(key)
        if stat is None or stat.wrong == 0:
            return 0.0
        return (stat.wrong + 0.5) / (stat.seen + 1)

    def weak_cards(self, cards: Iterable[Card], limit: int = 10) -> list[Card]:
        ranked = sorted((c for c in cards if self.weakness(c.key) > 0), key=lambda c: -self.weakness(c.key))
        return ranked[:limit]

    @property
    def total_answers(self) -> int:
        return sum(s.seen for s in self.cards.values())

    @property
    def total_right(self) -> int:
        return sum(s.right for s in self.cards.values())

    # --- serialisasi ------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "cards": {k: {"right": s.right, "wrong": s.wrong, "last": s.last} for k, s in self.cards.items()},
            "sessions": self.sessions,
        }

    @classmethod
    def from_dict(cls, data: Any) -> Stats:
        stats = cls()
        if not isinstance(data, dict):
            return stats
        for key, raw in (data.get("cards") or {}).items():
            if isinstance(raw, dict):
                stats.cards[key] = CardStat(
                    right=int(raw.get("right", 0)),
                    wrong=int(raw.get("wrong", 0)),
                    last=str(raw.get("last", "")),
                )
        sessions = data.get("sessions")
        if isinstance(sessions, list):
            stats.sessions = [s for s in sessions if isinstance(s, dict)][-MAX_SESSIONS:]
        return stats
