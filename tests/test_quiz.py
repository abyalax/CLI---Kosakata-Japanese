import random

import pytest

from kosakata.core.loader import load_deck
from kosakata.core.quiz import (
    CLOSE,
    CORRECT,
    SKIPPED,
    WRONG,
    QuizConfig,
    QuizError,
    QuizRun,
    build_questions,
    judge,
)
from kosakata.core.stats import Stats


@pytest.fixture
def deck(data_dir):
    return load_deck(data_dir)


def by_prompt(questions, prompt):
    return next(q for q in questions if q.prompt == prompt)


def test_duplicate_prompts_merge(deck):
    qs = build_questions(deck, QuizConfig(direction="id-ja", shuffle=False), rng=random.Random(1))
    itu = by_prompt(qs, "itu")
    assert {"それ", "あれ"} <= set(itu.answers)
    assert len([q for q in qs if q.prompt == "guru, dosen"]) == 1
    assert len(qs) == 9  # 11 kata - 2 duplikat (guru/dosen, itu)


def test_id_ja_accepts_kana_katakana_and_romaji(deck):
    qs = build_questions(deck, QuizConfig(direction="id-ja", shuffle=False))
    guru = by_prompt(qs, "guru, dosen")
    assert judge(guru, "せんせい").kind == CORRECT
    assert judge(guru, "kyoushi").kind == CORRECT
    assert judge(guru, "gakusei").kind == WRONG
    komputer = by_prompt(qs, "komputer")
    assert judge(komputer, "konpyuutaa").kind == CORRECT
    polite = by_prompt(qs, "orang itu")
    assert judge(polite, "anohito").kind == CORRECT
    assert judge(polite, "anokata").kind == CORRECT


def test_ja_id_parts_and_typo(deck):
    qs = build_questions(deck, QuizConfig(direction="ja-id", shuffle=False))
    q = by_prompt(qs, "せんせい")
    assert judge(q, "Guru").kind == CORRECT
    assert judge(q, "dosen").kind == CORRECT
    assert judge(q, "guru, dosen").kind == CORRECT
    assert judge(q, "dosn").kind == CLOSE
    assert judge(q, "dosn", typo=False).kind == WRONG
    assert judge(q, "mobil").kind == WRONG
    assert judge(q, "   ").kind == WRONG


def test_lesson_selection_count_and_errors(deck):
    cfg = QuizConfig(lessons=(2,), count=2, shuffle=False)
    qs = build_questions(deck, cfg)
    assert len(qs) == 2 and all(q.lessons == (2,) for q in qs)
    with pytest.raises(QuizError):
        build_questions(deck, QuizConfig(lessons=(9,)))
    with pytest.raises(QuizError):
        build_questions(deck, QuizConfig(weak=True), Stats())


def test_mixed_uses_both_directions(deck):
    qs = build_questions(deck, QuizConfig(direction="mixed"), rng=random.Random(3))
    assert {q.direction for q in qs} == {"id-ja", "ja-id"}


def test_choices_contain_answer_and_unique_options(deck):
    cfg = QuizConfig(mode="choice", choices=4, shuffle=False)
    for q in build_questions(deck, cfg, rng=random.Random(5)):
        assert 2 <= len(q.choices) <= 4
        assert len(set(q.choices)) == len(q.choices)
        assert q.shown[0] in q.choices


def test_run_scoring_streak_hints_and_stats(deck):
    stats = Stats()
    qs = build_questions(deck, QuizConfig(lessons=(1,), shuffle=False), stats)[:4]
    clock = iter(range(0, 1000, 2)).__next__
    run = QuizRun(qs, QuizConfig(), stats=stats, clock=clock)
    assert run.hint() is not None
    assert run.submit(run.current.answers[0]).points == 0.75  # 1 hint
    assert run.submit(run.current.answers[0]).points == 1.0
    run.skip()
    run.grade(False)
    assert run.finished
    s = run.summary()
    assert (s.correct, s.wrong, s.skipped) == (2, 1, 1)
    assert s.best_streak == 2 and s.points == 1.75
    assert len(run.wrong_questions()) == 2
    assert stats.total_answers == sum(len(q.cards) for q in qs) == 5
    assert stats.weak_cards(deck.cards(None))
    assert run.results[2].verdict == SKIPPED


def test_hints_can_be_disabled(deck):
    qs = build_questions(deck, QuizConfig(), None)
    assert QuizRun(qs, QuizConfig(hints=False)).hint() is None
