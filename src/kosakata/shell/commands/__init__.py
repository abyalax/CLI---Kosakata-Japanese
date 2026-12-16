"""Perintah bawaan. Mengimpor modul-modul ini mendaftarkan perintahnya ke `registry`."""

from __future__ import annotations


def load_builtin() -> None:
    """Daftarkan semua perintah bawaan (aman dipanggil berulang)."""
    from . import data, quiz, settings, stats, system  # noqa: F401
