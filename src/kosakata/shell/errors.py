"""Exception khusus shell. Pesan ditampilkan apa adanya ke pengguna."""

from __future__ import annotations


class ShellError(Exception):
    """Kesalahan yang aman ditampilkan ke pengguna (tanpa traceback)."""

    def __init__(self, message: str, hint: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint


class UsageError(ShellError):
    """Argumen perintah salah."""


class UnknownCommand(ShellError):
    """Perintah tidak ditemukan."""


class ExitShell(Exception):
    """Sinyal untuk keluar dari REPL."""
