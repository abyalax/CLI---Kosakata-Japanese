"""Tampilan (rich): panel soal, umpan balik, ringkasan, tabel. Memakai nama style dari shell/colors.py."""

from .question import choices_view, feedback, question_panel, reveal_view
from .screens import banner, help_detail, help_table, quiz_help, quiz_intro
from .summary import summary_panel, wrong_table
from .tables import (
    check_report,
    history_table,
    lessons_table,
    search_table,
    settings_table,
    stats_overview,
    weak_table,
    words_table,
)

__all__ = [
    "banner",
    "check_report",
    "choices_view",
    "feedback",
    "help_detail",
    "help_table",
    "history_table",
    "lessons_table",
    "question_panel",
    "quiz_help",
    "quiz_intro",
    "reveal_view",
    "search_table",
    "settings_table",
    "stats_overview",
    "summary_panel",
    "weak_table",
    "words_table",
    "wrong_table",
]
