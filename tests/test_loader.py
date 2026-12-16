import pytest

from kosakata.core.loader import DataError, load_deck, parse_sections
from kosakata.core.selection import format_lessons, parse_lessons


def test_parse_sections_ignores_headers_and_rules():
    text = "> x\n----\n# Pelajaran 1\n\na\nb\n# Pelajaran 2\nc\n"
    assert parse_sections(text) == {1: ["a", "b"], 2: ["c"]}


def test_load_deck_strict_skips_unbalanced(data_dir):
    deck = load_deck(data_dir)
    assert deck.lesson_numbers == [1, 2]
    assert deck.skipped == [3]
    assert [(p.lesson, p.ja_count, p.id_count) for p in deck.problems] == [(3, 2, 1)]
    assert len(deck) == 11


def test_load_deck_non_strict_pairs_what_it_can(data_dir):
    deck = load_deck(data_dir, strict=False)
    assert deck.lesson_numbers == [1, 2, 3]
    assert len(deck.lessons[3]) == 1


def test_polite_variants(data_dir):
    card = load_deck(data_dir).lessons[1][2]
    assert card.ja_variants == ("あの ひと", "あの かた")
    assert load_deck(data_dir).lessons[1][3].id_variants == ("guru, dosen", "guru", "dosen")


def test_missing_files(tmp_path):
    with pytest.raises(DataError):
        load_deck(tmp_path)
    with pytest.raises(DataError):
        load_deck(tmp_path / "nope")


def test_parse_lessons():
    assert parse_lessons("all") is None
    assert parse_lessons("") is None
    assert parse_lessons("1,3") == (1, 3)
    assert parse_lessons("2-4") == (2, 3, 4)
    assert parse_lessons("1-3, 5") == (1, 2, 3, 5)
    with pytest.raises(ValueError):
        parse_lessons("x")
    with pytest.raises(ValueError):
        parse_lessons("9", available=[1, 2])
    assert format_lessons((1, 2, 3, 5)) == "1-3,5"
    assert format_lessons(None) == "all"
