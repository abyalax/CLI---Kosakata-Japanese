import pytest

from kosakata.core.kana import canon_ja, romaji_to_kana


@pytest.mark.parametrize(
    ("romaji", "kana"),
    [
        ("sensei", "せんせい"),
        ("kenkyuusha", "けんきゅうしゃ"),
        ("ginkouin", "ぎんこういん"),
        ("konnichiwa", "こんにちわ"),
        ("konna", "こんな"),
        ("gakkou", "がっこう"),
        ("matcha", "まっちゃ"),
        ("tsukue", "つくえ"),
        ("nihon go", "にほん ご"),
    ],
)
def test_romaji_to_kana(romaji, kana):
    assert romaji_to_kana(romaji) == kana


def test_katakana_and_long_vowel_equivalence():
    assert canon_ja("コンピューター") == canon_ja("konpyuutaa", romaji=True)
    assert canon_ja("コンピューター") == canon_ja("こんぴゅうたあ")


def test_placeholder_and_spaces_ignored():
    assert canon_ja("～　から　きました") == canon_ja("karakimashita", romaji=True)
    assert canon_ja("どうぞ　よろしく") == canon_ja("douzo yoroshiku", romaji=True)


def test_wrong_answer_differs():
    assert canon_ja("せんせい") != canon_ja("sensee", romaji=True)
