"""Palet warna: satu sumber untuk rich (output) dan prompt_toolkit (input)."""

from __future__ import annotations

from prompt_toolkit.styles import Style as PTStyle
from rich.theme import Theme

PALETTE = {
    "accent": "#7aa2f7",
    "ok": "#9ece6a",
    "err": "#f7768e",
    "warn": "#e0af68",
    "muted": "#7f86a8",
    "ja": "#bb9af7",
    "idn": "#7dcfff",
    "bar": "#1f2335",
    "menu": "#24283b",
    "menu_sel": "#3d59a1",
}

THEME = Theme(
    {
        "accent": f"bold {PALETTE['accent']}",
        "ok": f"bold {PALETTE['ok']}",
        "err": f"bold {PALETTE['err']}",
        "warn": PALETTE["warn"],
        "muted": PALETTE["muted"],
        "ja": f"bold {PALETTE['ja']}",
        "idn": f"bold {PALETTE['idn']}",
        "key": f"bold {PALETTE['warn']}",
        "title": f"bold {PALETTE['accent']}",
    }
)

PT_STYLE = PTStyle.from_dict(
    {
        "prompt": f"bold {PALETTE['accent']}",
        "prompt.label": PALETTE["muted"],
        "placeholder": f"{PALETTE['muted']} italic",
        "bottom-toolbar": f"bg:{PALETTE['bar']} {PALETTE['muted']} noreverse",
        "bottom-toolbar.text": f"bg:{PALETTE['bar']} {PALETTE['muted']} noreverse",
        "completion-menu.completion": f"bg:{PALETTE['menu']} #c0caf5",
        "completion-menu.completion.current": f"bg:{PALETTE['menu_sel']} #ffffff",
        "completion-menu.meta.completion": f"bg:{PALETTE['menu']} {PALETTE['accent']}",
        "completion-menu.meta.completion.current": f"bg:{PALETTE['menu_sel']} #ffffff",
        "auto-suggestion": PALETTE["muted"],
    }
)
