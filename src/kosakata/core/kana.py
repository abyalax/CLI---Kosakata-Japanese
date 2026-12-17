"""Romaji -> hiragana dan normalisasi kana, agar jawaban Jepang bisa diketik dengan romaji."""

from __future__ import annotations

import re
import unicodedata

_ROMAJI: dict[str, str] = {}


def _build_table() -> None:
    rows = {
        "": "あいうえお", "k": "かきくけこ", "s": "さしすせそ", "t": "たちつてと", "n": "なにぬねの",
        "h": "はひふへほ", "m": "まみむめも", "r": "らりるれろ", "g": "がぎぐげご", "z": "ざじずぜぞ",
        "d": "だぢづでど", "b": "ばびぶべぼ", "p": "ぱぴぷぺぽ",
    }  # fmt: skip
    for cons, kana in rows.items():
        for vowel, ch in zip("aiueo", kana, strict=True):
            _ROMAJI[cons + vowel] = ch
    _ROMAJI.update({"ya": "や", "yu": "ゆ", "yo": "よ", "wa": "わ", "wo": "を"})
    _ROMAJI.update({"shi": "し", "chi": "ち", "tsu": "つ", "fu": "ふ", "ji": "じ"})
    small = {"a": "ゃ", "u": "ゅ", "o": "ょ"}
    youon = {"k": "き", "s": "し", "t": "ち", "n": "に", "h": "ひ", "m": "み", "r": "り",
             "g": "ぎ", "z": "じ", "d": "ぢ", "b": "び", "p": "ぴ"}  # fmt: skip
    for cons, ch in youon.items():
        for v, s in small.items():
            _ROMAJI[f"{cons}y{v}"] = ch + s
    for pref, ch in {"sh": "し", "ch": "ち", "j": "じ", "jy": "じ", "cy": "ち"}.items():
        for v, s in small.items():
            _ROMAJI[pref + v] = ch + s
    _ROMAJI.update({
        "she": "しぇ", "che": "ちぇ", "je": "じぇ", "fa": "ふぁ", "fi": "ふぃ", "fe": "ふぇ", "fo": "ふぉ",
        "thi": "てぃ", "dhi": "でぃ", "wi": "うぃ", "we": "うぇ", "va": "ゔぁ", "vu": "ゔ",
        "xtu": "っ", "ltu": "っ", "xtsu": "っ", "ltsu": "っ",
    })  # fmt: skip


_build_table()

_MACRON = str.maketrans({"ā": "aa", "ī": "ii", "ū": "uu", "ē": "ee", "ō": "ou"})
_VOWELS = "aiueo"

_VOWEL_OF: dict[str, str] = {}
for _vowel, _chars in {
    "あ": "ぁあかがさざただなはばぱまゃやらゎわ",
    "い": "ぃいきぎしじちぢにひびぴみり",
    "う": "ぅうくぐすずつづぬふぶぷむゅゆるゔ",
    "え": "ぇえけげせぜてでねへべぺめれ",
    "お": "ぉおこごそぞとどのほぼぽもょよろを",
}.items():
    for _c in _chars:
        _VOWEL_OF[_c] = _vowel

_STRIP = re.compile(r"[\s~〜～・、。，．,.!?！？「」『』()（）\[\]［］\-]")


def _convert(seg: str) -> str:
    out: list[str] = []
    i, n = 0, len(seg)
    while i < n:
        c = seg[i]
        if c == "n":
            nxt = seg[i + 1 : i + 2]
            if nxt == "'":
                out.append("ん")
                i += 2
                continue
            if nxt == "n":
                after = seg[i + 2 : i + 3]
                out.append("ん")
                i += 1 if after and after in "aiueoy" else 2
                continue
            if not nxt or nxt not in "aiueoy":
                out.append("ん")
                i += 1
                continue
        elif (
            c.isalpha()
            and c not in _VOWELS
            and i + 1 < n
            and (seg[i + 1] == c or (c == "t" and seg[i + 1 : i + 3] == "ch"))
        ):
            out.append("っ")
            i += 1
            continue
        for size in (3, 2, 1):
            tok = seg[i : i + size]
            if len(tok) == size and tok in _ROMAJI:
                out.append(_ROMAJI[tok])
                i += size
                break
        else:
            out.append("ー" if c == "-" else c)
            i += 1
    return "".join(out)


def romaji_to_kana(text: str) -> str:
    """'kenkyuusha' -> 'けんきゅうしゃ'. Spasi dianggap batas kata."""
    t = text.lower().translate(_MACRON)
    return " ".join(_convert(seg) for seg in t.split())


def to_hiragana(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def _expand_long_vowels(text: str) -> str:
    out: list[str] = []
    for c in text:
        if c == "ー":
            if out and out[-1] in _VOWEL_OF:
                out.append(_VOWEL_OF[out[-1]])
            # Skip leading ー (no preceding character to expand)
        else:
            out.append(c)
    return "".join(out)


def canon_ja(text: str, *, romaji: bool = False) -> str:
    """Bentuk kanonik jawaban Jepang: hiragana polos tanpa spasi/tanda baca/placeholder ～.

    Dengan romaji=True, teks ASCII dianggap romaji dan dikonversi ke kana dulu.
    """
    t = text.strip()
    if romaji and t and t.isascii():
        t = romaji_to_kana(t)
    t = unicodedata.normalize("NFKC", t)
    t = _STRIP.sub("", t)
    return _expand_long_vowels(to_hiragana(t))
