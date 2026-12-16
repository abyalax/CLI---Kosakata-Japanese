"""REPL interaktif ala terminal agent: prompt, toolbar status, dispatch perintah."""

from __future__ import annotations

import os
import traceback

from kosakata import render
from kosakata.core.config import describe_setting
from kosakata.core.loader import DataError

from .completer import SlashCompleter
from .errors import ExitShell, ShellError
from .registry import Registry
from .session import Session


class Repl:
    def __init__(self, session: Session, registry: Registry) -> None:
        self.session = session
        self.registry = registry
        self._completer = SlashCompleter(registry, session)

    # --- toolbar ----------------------------------------------------------------
    def toolbar(self) -> str:
        s = self.session.settings
        words = len(self.session.deck) if self.session.deck else 0
        return (
            f" {describe_setting('direction', s.direction)}  │  {describe_setting('lessons', s.lessons)}  │  "
            f"{describe_setting('mode', s.mode)}  │  {words} kata  │  / perintah "
        )

    # --- eksekusi ---------------------------------------------------------------
    def execute(self, line: str) -> bool:
        """Jalankan satu baris. Return False bila pengguna minta keluar."""
        ui = self.session.ui
        try:
            self.registry.dispatch(self.session, line)
        except ExitShell:
            return False
        except ShellError as exc:
            ui.error(exc.message, exc.hint)
        except DataError as exc:
            ui.error(str(exc))
        except KeyboardInterrupt:
            ui.warn("Dibatalkan.")
        except Exception as exc:  # jaring pengaman: jangan matikan REPL
            ui.error(f"Terjadi kesalahan tak terduga: {exc}", "Set KOSAKATA_DEBUG=1 untuk melihat traceback.")
            if os.environ.get("KOSAKATA_DEBUG"):
                ui.print(traceback.format_exc())
        return True

    def run_once(self, line: str) -> int:
        self.execute(line)
        self.session.save()
        return 0

    def run(self) -> None:
        session = self.session
        ui = session.ui
        ui.print(render.banner(session))
        interrupts = 0
        while True:
            try:
                line = ui.read(
                    completer=self._completer,
                    toolbar=self.toolbar,
                    placeholder="ketik / untuk melihat perintah — mulai dengan /quiz",
                )
            except KeyboardInterrupt:
                interrupts += 1
                if interrupts >= 2:
                    break
                ui.info("Tekan Ctrl+C sekali lagi, atau ketik /exit untuk keluar.")
                continue
            except EOFError:
                break
            interrupts = 0
            if not line.strip():
                continue
            if not self.execute(line):
                break
        session.save()
        ui.info("Sampai jumpa — またね！")
