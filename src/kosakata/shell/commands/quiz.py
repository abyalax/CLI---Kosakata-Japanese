"""Perintah /quiz dan /retry + loop interaktif quiz."""

from __future__ import annotations

import argparse
import random

from rich.text import Text

from kosakata import render
from kosakata.core.config import DIRECTION_LABEL, MODE_LABEL, normalize_direction, normalize_mode
from kosakata.core.quiz import Question, QuizConfig, QuizError, QuizRun, Result, build_questions
from kosakata.core.selection import format_lessons, parse_lessons

from ..args import ShellArgumentParser
from ..completer import DIRECTION_OPTIONS, MODE_OPTIONS, QuizCompleter, lesson_options
from ..errors import ShellError, UsageError
from ..registry import registry
from ..session import Session

STOP_WORDS = {"/stop", "/quit", "/exit", "/q"}
SKIP_WORDS = {"/skip", "/s", "skip"}
HINT_WORDS = {"?", "/hint", "/h"}


class _Stop(Exception):
    """Pengguna menghentikan quiz."""


# --------------------------------------------------------------------------------------
# Argumen /quiz
# --------------------------------------------------------------------------------------
def _parser() -> ShellArgumentParser:
    p = ShellArgumentParser(prog="/quiz", add_help=False)
    p.add_argument("spec", nargs="?", help="pelajaran, mis. 1-3")
    p.add_argument("-d", "--direction")
    p.add_argument("-l", "--lessons")
    p.add_argument("-m", "--mode")
    p.add_argument("-n", "--count", type=int)
    p.add_argument("--weak", action="store_true")
    p.add_argument("--shuffle", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--typo", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--hints", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--timer", action=argparse.BooleanOptionalAction, default=None)
    return p


def _config_from(session: Session, args: list[str]) -> QuizConfig:
    ns = _parser().parse_args(args)
    deck = session.require_deck()
    s = session.settings
    try:
        direction = normalize_direction(ns.direction) if ns.direction else s.direction
        mode = normalize_mode(ns.mode) if ns.mode else s.mode
        lessons = parse_lessons(ns.lessons or ns.spec or s.lessons, deck.lesson_numbers)
    except ValueError as exc:
        raise UsageError(str(exc)) from exc
    if ns.count is not None and ns.count < 0:
        raise UsageError("Jumlah soal tidak boleh negatif.")
    pick = lambda value, default: default if value is None else value  # noqa: E731
    return QuizConfig(
        direction=direction,
        lessons=lessons,
        mode=mode,
        count=pick(ns.count, s.count),
        shuffle=pick(ns.shuffle, s.shuffle),
        weak=ns.weak,
        typo=pick(ns.typo, s.typo),
        hints=pick(ns.hints, s.hints),
        choices=s.choices,
        timer=pick(ns.timer, s.timer),
    )


def _complete_quiz(session: Session, done: list[str], current: str) -> list[tuple[str, str]]:
    prev = done[-1] if done else ""
    if prev in ("-d", "--direction"):
        return list(DIRECTION_OPTIONS.items())
    if prev in ("-m", "--mode"):
        return list(MODE_OPTIONS.items())
    if prev in ("-l", "--lessons"):
        return lesson_options(session)
    if prev in ("-n", "--count"):
        return [("5", "5 soal"), ("10", "10 soal"), ("20", "20 soal")]
    if current.startswith("-") or not current:
        return [
            ("-d", "arah: id-ja / ja-id / mixed"),
            ("-l", "pelajaran, mis. 1-3"),
            ("-m", "mode: type / choice / flash"),
            ("-n", "jumlah soal"),
            ("--weak", "hanya kata yang sering salah"),
            ("--no-shuffle", "urutan sesuai buku"),
            ("--no-typo", "tanpa toleransi typo"),
            ("--no-hints", "matikan hint"),
            ("--no-timer", "matikan timer per soal"),
        ]
    return []


@registry.command(
    "quiz",
    aliases=("start", "mulai"),
    summary="Mulai quiz dengan pengaturan aktif (bisa di-override)",
    usage="/quiz [pelajaran] [-d arah] [-l pelajaran] [-m mode] [-n jumlah] [--weak]",
    group="Quiz",
    details="""
Contoh:
  /quiz                      pakai pengaturan aktif
  /quiz 1-2 -d ja-id         pelajaran 1-2, Jepang → Indonesia
  /quiz -m choice -n 10      10 soal pilihan ganda
  /quiz --weak               hanya kata yang sering salah
  /quiz -d mixed --no-shuffle  arah campur, urutan sesuai buku

Mode: type (ketik), choice (pilihan ganda), flash (flashcard).
Override hanya berlaku untuk satu quiz; gunakan /set untuk mengubah default.
Jawaban Jepang boleh ditulis hiragana/katakana atau romaji.
""",
    complete=_complete_quiz,
)
def quiz_cmd(session: Session, args: list[str]) -> None:
    run_quiz(session, _config_from(session, args))


@registry.command(
    "retry",
    aliases=("ulang",),
    summary="Ulangi kata yang salah dari quiz terakhir",
    group="Quiz",
)
def retry_cmd(session: Session, args: list[str]) -> None:
    if not session.last_wrong or session.last_config is None:
        raise UsageError("Belum ada kata salah dari quiz terakhir.", hint="Jalankan /quiz dulu.")
    run_quiz(session, session.last_config, list(session.last_wrong))


# --------------------------------------------------------------------------------------
# Loop quiz
# --------------------------------------------------------------------------------------
def run_quiz(session: Session, config: QuizConfig, questions: list[Question] | None = None) -> None:
    ui = session.ui
    session.require_deck()
    if questions is None:
        try:
            questions = _build(session, config)
        except QuizError as exc:
            raise ShellError(str(exc)) from exc
    else:
        questions = random.Random().sample(questions, len(questions)) if config.shuffle else list(questions)

    run = QuizRun(questions, config, stats=session.stats)
    ui.print(render.quiz_intro(run.total, config, DIRECTION_LABEL[config.direction], MODE_LABEL[config.mode]))
    stopped = False
    try:
        while not run.finished:
            _ask(session, run)
    except _Stop:
        stopped = True
    except (KeyboardInterrupt, EOFError):
        stopped = True
        ui.print()
    _finish(session, run, config, stopped)


def _build(session: Session, config: QuizConfig) -> list[Question]:
    return build_questions(session.require_deck(), config, session.stats, session.rng)


def _toolbar(run: QuizRun):
    return lambda: (
        f" soal {run.position}/{run.total}  │  skor {run.points:g}  │  streak {run.streak}  │  "
        "? hint · /skip · /stop "
    )


def _read(session: Session, run: QuizRun, label: str) -> str:
    return session.ui.read(label, kind="quiz", completer=QuizCompleter(), toolbar=_toolbar(run)).strip()


def _ask(session: Session, run: QuizRun) -> None:
    ui = session.ui
    q = run.current
    ui.print(render.question_panel(q, run.position, run.total))
    mode = run.config.mode
    if mode == "choice" and not q.choices:
        mode = "type"  # tidak cukup pengecoh -> ketik
    if mode == "choice":
        result = _ask_choice(session, run)
    elif mode == "flash":
        result = _ask_flash(session, run)
    else:
        result = _ask_typed(session, run)
    ui.print(render.feedback(result, run.streak))


def _answer_label(q: Question) -> str:
    return "jawab (Jepang)" if q.direction == "id-ja" else "jawab (Indonesia)"


def _ask_typed(session: Session, run: QuizRun) -> Result:
    ui = session.ui
    q = run.current
    while True:
        raw = _read(session, run, _answer_label(q))
        low = raw.lower()
        if not raw:
            continue
        if low in HINT_WORDS:
            hint = run.hint()
            ui.print(
                Text(f"  hint: {hint}", style="warn") if hint else Text("  hint dimatikan.", style="muted")
            )
        elif low in SKIP_WORDS:
            return run.skip()
        elif low in STOP_WORDS:
            raise _Stop
        elif low in ("/help", "/?"):
            ui.print(render.quiz_help())
        elif raw.startswith("/"):
            ui.warn("Perintah quiz: /hint /skip /stop /help")
        else:
            return run.submit(raw)


def _parse_choice(raw: str, n: int) -> int | None:
    if raw.isdigit() and 1 <= int(raw) <= n:
        return int(raw) - 1
    if len(raw) == 1 and "a" <= raw < chr(ord("a") + n):
        return ord(raw) - ord("a")
    return None


def _ask_choice(session: Session, run: QuizRun) -> Result:
    ui = session.ui
    q = run.current
    ui.print(render.choices_view(q))
    n = len(q.choices)
    while True:
        raw = _read(session, run, "pilih").lower()
        if not raw:
            continue
        if raw in SKIP_WORDS:
            return run.skip()
        if raw in STOP_WORDS:
            raise _Stop
        index = _parse_choice(raw, n)
        if index is None:
            ui.warn(f"Ketik angka 1-{n} (atau huruf a-{chr(ord('a') + n - 1)}); /skip atau /stop.")
            continue
        return run.submit_choice(index)


def _ask_flash(session: Session, run: QuizRun) -> Result:
    ui = session.ui
    q = run.current
    raw = _read(session, run, "Enter = lihat jawaban").lower()
    if raw in STOP_WORDS:
        raise _Stop
    if raw in SKIP_WORDS:
        return run.skip()
    ui.print(render.reveal_view(q))
    while True:
        raw = _read(session, run, "ingat? (y/n)").lower()
        if raw in ("y", "ya", "1"):
            return run.grade(True)
        if raw in ("n", "t", "tidak", "0"):
            return run.grade(False)
        if raw in STOP_WORDS:
            raise _Stop
        if raw in SKIP_WORDS:
            return run.skip()
        ui.warn("Ketik y (ingat) atau n (belum).")


def _finish(session: Session, run: QuizRun, config: QuizConfig, stopped: bool) -> None:
    ui = session.ui
    if not run.results:
        ui.warn("Quiz dihentikan sebelum ada jawaban.")
        return
    summary = run.summary()
    ui.print(render.summary_panel(summary, stopped=stopped, planned=run.total, timer=config.timer))
    wrong = run.wrong_questions()
    session.last_wrong, session.last_config = wrong, config
    if wrong:
        ui.print(render.wrong_table(run.results))
    session.stats.add_session(
        direction=config.direction,
        mode=config.mode,
        lessons=format_lessons(config.lessons),
        total=summary.total,
        points=summary.points,
        accuracy=round(summary.accuracy, 1),
        seconds=round(summary.seconds, 1),
    )
    session.save_stats()
    if wrong and ui.confirm(f"Ulangi {len(wrong)} kata yang salah sekarang?"):
        run_quiz(session, config, wrong)
