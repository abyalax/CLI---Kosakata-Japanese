"""Engine quiz (tanpa UI): membangun soal, menilai jawaban, mencatat skor."""

from __future__ import annotations

import random
import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from .kana import canon_ja, romaji_to_kana
from .models import Card, Deck
from .stats import Stats
from .text import canon_id, edit_distance, mask, squash

CORRECT = "correct"
CLOSE = "close"  # benar dengan typo kecil
WRONG = "wrong"
SKIPPED = "skipped"
OK_KINDS = (CORRECT, CLOSE)


class QuizError(Exception):
    """Quiz tidak bisa dibuat (mis. tidak ada kata)."""


@dataclass(frozen=True)
class QuizConfig:
    direction: str = "id-ja"  # id-ja | ja-id | mixed
    lessons: tuple[int, ...] | None = None  # None = semua
    mode: str = "type"  # type | choice | flash
    count: int = 0  # 0 = semua
    shuffle: bool = True
    weak: bool = False
    typo: bool = True
    hints: bool = True
    choices: int = 4
    timer: bool = True  # timer per soal


@dataclass(frozen=True)
class Question:
    cards: tuple[Card, ...]  # kata yang digabung (prompt sama -> jawaban gabungan)
    direction: str  # id-ja | ja-id  (sudah pasti, tidak 'mixed')
    prompt: str
    answers: tuple[str, ...]  # semua bentuk yang diterima (untuk penilaian)
    shown: tuple[str, ...]  # jawaban untuk ditampilkan ke pengguna
    choices: tuple[str, ...] = ()

    @property
    def lessons(self) -> tuple[int, ...]:
        return tuple(sorted({c.lesson for c in self.cards}))


@dataclass(frozen=True)
class Verdict:
    kind: str
    interpreted: str = ""  # hasil konversi romaji -> kana (bila ada)


def _unique(items: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(x for x in items if x))


def _canon_for(direction: str) -> Callable[[str], str]:
    return canon_ja if direction == "id-ja" else canon_id


# --------------------------------------------------------------------------------------
# Membangun soal
# --------------------------------------------------------------------------------------
def _make_question(direction: str, cards: Sequence[Card]) -> Question:
    if direction == "id-ja":
        prompt = cards[0].idn
        answers = _unique(v for c in cards for v in c.ja_variants)
        shown = answers
    else:
        prompt = cards[0].ja
        answers = _unique(v for c in cards for v in c.id_variants)
        shown = _unique(squash(c.idn) for c in cards)
    return Question(tuple(cards), direction, prompt, answers, shown)


def _with_choices(q: Question, deck: Deck, n: int, rng: random.Random) -> Question:
    canon = _canon_for(q.direction)
    forbidden = {canon(a) for a in q.answers}
    lessons = set(q.lessons)
    same: list[str] = []
    other: list[str] = []
    seen = set(forbidden)
    for card in deck.cards(None):
        text = card.ja_variants[0] if q.direction == "id-ja" else squash(card.idn)
        key = canon(text)
        if not key or key in seen:
            continue
        seen.add(key)
        (same if card.lesson in lessons else other).append(text)
    rng.shuffle(same)
    rng.shuffle(other)
    distractors = (same + other)[: max(n - 1, 1)]
    if not distractors:
        return q
    options = [q.shown[0], *distractors]
    rng.shuffle(options)
    return Question(q.cards, q.direction, q.prompt, q.answers, q.shown, tuple(options))


def build_questions(
    deck: Deck, config: QuizConfig, stats: Stats | None = None, rng: random.Random | None = None
) -> list[Question]:
    rng = rng or random.Random()
    pool = deck.cards(config.lessons)
    if not pool:
        raise QuizError("Tidak ada kata pada pelajaran yang dipilih. Cek /lessons atau /check.")
    if config.weak:
        if stats is None:
            raise QuizError("Statistik tidak tersedia.")
        pool = stats.weak_cards(pool, limit=len(pool))
        if not pool:
            raise QuizError("Belum ada kata lemah pada pilihan ini — kerjakan quiz biasa dulu.")

    groups: dict[tuple[str, str], list[Card]] = {}
    for card in pool:
        direction = rng.choice(("id-ja", "ja-id")) if config.direction == "mixed" else config.direction
        prompt_key = canon_id(card.idn) if direction == "id-ja" else canon_ja(card.ja)
        groups.setdefault((direction, prompt_key), []).append(card)
    questions = [_make_question(d, cards) for (d, _), cards in groups.items()]

    if config.shuffle and not config.weak:
        rng.shuffle(questions)
    if config.count > 0:
        questions = questions[: config.count]
    if config.shuffle and config.weak:
        rng.shuffle(questions)

    if config.mode == "choice":
        questions = [_with_choices(q, deck, config.choices, rng) for q in questions]
    return questions


# --------------------------------------------------------------------------------------
# Menilai jawaban
# --------------------------------------------------------------------------------------
def judge(q: Question, text: str, *, typo: bool = True) -> Verdict:
    text = text.strip()
    if not text:
        return Verdict(WRONG)
    if q.direction == "id-ja":
        accepted = {canon_ja(a) for a in q.answers}
        interpreted = romaji_to_kana(text) if text.isascii() else ""
        kind = CORRECT if canon_ja(text, romaji=True) in accepted else WRONG
        return Verdict(kind, interpreted)

    got = canon_id(text)
    accepted_id = [canon_id(a) for a in q.answers]
    if got in accepted_id:
        return Verdict(CORRECT)
    if typo and got:
        for a in accepted_id:
            limit = 1 if len(a) < 9 else 2
            if len(a) >= 4 and edit_distance(got, a) <= limit:
                return Verdict(CLOSE)
    return Verdict(WRONG)


def judge_choice(q: Question, position: int) -> Verdict:
    canon = _canon_for(q.direction)
    ok = canon(q.choices[position]) in {canon(a) for a in q.answers}
    return Verdict(CORRECT if ok else WRONG)


# --------------------------------------------------------------------------------------
# Sesi quiz berjalan
# --------------------------------------------------------------------------------------
@dataclass
class Result:
    question: Question
    verdict: str
    given: str = ""
    interpreted: str = ""
    seconds: float = 0.0
    hints: int = 0
    points: float = 0.0

    @property
    def ok(self) -> bool:
        return self.verdict in OK_KINDS


@dataclass(frozen=True)
class Summary:
    total: int
    correct: int
    close: int
    wrong: int
    skipped: int
    points: float
    accuracy: float  # 0..100
    seconds: float
    average: float
    best_streak: int


def _points(kind: str, hints: int) -> float:
    if kind == CORRECT:
        return 1.0 - 0.25 * min(hints, 2)
    if kind == CLOSE:
        return 0.5
    return 0.0


class QuizRun:
    def __init__(
        self,
        questions: Sequence[Question],
        config: QuizConfig,
        stats: Stats | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.questions = list(questions)
        self.config = config
        self.stats = stats
        self.results: list[Result] = []
        self.streak = 0
        self.best_streak = 0
        self._clock = clock
        self._started = clock()
        self._q_started = self._started
        self._hints = 0

    # --- status -----------------------------------------------------------
    @property
    def total(self) -> int:
        return len(self.questions)

    @property
    def position(self) -> int:
        return min(len(self.results) + 1, self.total)

    @property
    def finished(self) -> bool:
        return len(self.results) >= self.total

    @property
    def current(self) -> Question:
        if self.finished:
            raise QuizError("Quiz sudah selesai.")
        return self.questions[len(self.results)]

    @property
    def points(self) -> float:
        return sum(r.points for r in self.results)

    # --- aksi -------------------------------------------------------------
    def hint(self) -> str | None:
        if not self.config.hints or self.finished:
            return None
        self._hints += 1
        return mask(self.current.shown[0], self._hints)

    def submit(self, text: str) -> Result:
        verdict = judge(self.current, text, typo=self.config.typo)
        return self._finish(verdict.kind, given=text, interpreted=verdict.interpreted)

    def submit_choice(self, position: int) -> Result:
        q = self.current
        verdict = judge_choice(q, position)
        return self._finish(verdict.kind, given=q.choices[position])

    def grade(self, ok: bool) -> Result:
        """Untuk mode flashcard: pengguna menilai dirinya sendiri."""
        return self._finish(CORRECT if ok else WRONG)

    def skip(self) -> Result:
        return self._finish(SKIPPED)

    def _finish(self, kind: str, *, given: str = "", interpreted: str = "") -> Result:
        q = self.current
        now = self._clock()
        elapsed = (now - self._q_started) if self.config.timer else 0.0
        result = Result(
            q, kind, given, interpreted, elapsed, self._hints, _points(kind, self._hints)
        )
        self.results.append(result)
        if result.ok:
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
        else:
            self.streak = 0
        if self.stats is not None:
            for card in q.cards:
                self.stats.record(card.key, result.ok)
        self._hints = 0
        self._q_started = now
        return result

    # --- hasil ------------------------------------------------------------
    def wrong_questions(self) -> list[Question]:
        return [r.question for r in self.results if not r.ok]

    def summary(self) -> Summary:
        results = self.results
        total = len(results)
        count = lambda kind: sum(r.verdict == kind for r in results)  # noqa: E731
        ok = sum(r.ok for r in results)
        seconds = (self._clock() - self._started) if self.config.timer else 0.0
        return Summary(
            total=total,
            correct=count(CORRECT),
            close=count(CLOSE),
            wrong=count(WRONG),
            skipped=count(SKIPPED),
            points=self.points,
            accuracy=(ok / total * 100) if total else 0.0,
            seconds=seconds,
            average=(seconds / total) if total and self.config.timer else 0.0,
            best_streak=self.best_streak,
        )
