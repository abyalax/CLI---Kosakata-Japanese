"""Tokenizer baris perintah + argparse yang tidak memanggil sys.exit()."""

from __future__ import annotations

import argparse
import shlex
from typing import NoReturn

from .errors import UsageError


def _unquote(token: str) -> str:
    if len(token) >= 2 and token[0] == token[-1] and token[0] in "\"'":
        return token[1:-1]
    return token


def tokenize(line: str) -> list[str]:
    """Pecah baris jadi token. Backslash dibiarkan (path Windows), kutip dilepas."""
    try:
        parts = shlex.split(line, posix=False)
    except ValueError as exc:
        raise UsageError(f"Tanda kutip tidak seimbang: {exc}") from exc
    return [_unquote(p) for p in parts]


class ShellArgumentParser(argparse.ArgumentParser):
    """ArgumentParser yang melempar UsageError (bukan keluar dari program)."""

    def error(self, message: str) -> NoReturn:
        raise UsageError(message, hint=self.format_usage().strip())

    def exit(self, status: int = 0, message: str | None = None) -> NoReturn:
        raise UsageError(message or "")
