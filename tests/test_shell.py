from prompt_toolkit.completion import CompleteEvent
from prompt_toolkit.document import Document

from kosakata.core.config import Store
from kosakata.shell.completer import SlashCompleter
from kosakata.shell.registry import registry


def run(repl, line):
    repl.execute(line)


def test_switch_and_direction_persist(make_session, tmp_path):
    session, repl, _, _ = make_session()
    assert session.settings.direction == "id-ja"
    run(repl, "/switch")
    assert session.settings.direction == "ja-id"
    run(repl, "/direction mixed")
    assert session.settings.direction == "mixed"
    run(repl, "/direction indo-jepang")
    assert session.settings.direction == "id-ja"
    assert Store(tmp_path / "home").load_settings().direction == "id-ja"


def test_lessons_selection_and_validation(make_session):
    session, repl, out, _ = make_session()
    run(repl, "/lessons 2")
    assert session.settings.lessons == "2"
    run(repl, "/lessons 9")
    assert "tidak tersedia" in out.getvalue()
    assert session.settings.lessons == "2"
    run(repl, "/lessons all")
    assert session.settings.lessons == "all"


def test_unknown_command_suggests(make_session):
    _, repl, out, _ = make_session()
    run(repl, "/quizz")
    assert "Maksud kamu /quiz" in out.getvalue()


def test_check_reports_mismatch(make_session):
    _, repl, out, _ = make_session()
    run(repl, "/check")
    text = out.getvalue()
    assert "Pelajaran 3" in text and "—" in text


def test_typed_quiz_full_flow(make_session):
    # pelajaran 2 saja, arah id-ja, tanpa acak: ini, itu, buku  (itu/itu digabung)
    session, repl, out, _ = make_session(
        ["kore", "?", "sore", "/skip", "n"]  # soal1 benar; soal2 hint+benar; soal3 skip; tidak ulangi
    )
    session.settings.shuffle = False
    run(repl, "/quiz 2")
    text = out.getvalue()
    assert "Quiz selesai" in text
    assert "✓ Benar" in text and "→ Dilewati" in text
    assert session.stats.sessions[-1]["total"] == 3
    assert session.last_wrong  # kata yang dilewati tersimpan untuk /retry


def test_choice_mode_and_stop(make_session):
    session, repl, out, _ = make_session(["x", "1", "/stop", "n"])
    session.settings.shuffle = False
    run(repl, "/quiz 1 -m choice -n 5")
    text = out.getvalue()
    assert "Ketik angka 1-" in text
    assert "Quiz dihentikan" in text


def test_flash_mode(make_session):
    session, repl, out, _ = make_session(["", "y", "", "n", "/stop", "n"])
    session.settings.shuffle = False
    run(repl, "/quiz 2 -m flash")
    assert "jawaban:" in out.getvalue()
    assert session.stats.sessions[-1]["total"] == 2


def test_retry_without_history(make_session):
    _, repl, out, _ = make_session()
    run(repl, "/retry")
    assert "Belum ada kata salah" in out.getvalue()


def test_search_romaji_and_indonesian(make_session):
    _, repl, out, _ = make_session()
    run(repl, "/search sensei")
    run(repl, "/search komputer")
    text = out.getvalue()
    assert "せんせい" in text and "コンピューター" in text


def test_data_command_remembers_folder(make_session, data_dir, tmp_path):
    _, repl, out, _ = make_session()
    run(repl, f'/data "{data_dir}"')
    assert Store(tmp_path / "home").load_settings().data_dir == str(data_dir)
    run(repl, "/data /does/not/exist")
    assert "tidak ditemukan" in out.getvalue()


def test_strict_off_includes_unbalanced_lesson(make_session):
    session, repl, _, _ = make_session()
    run(repl, "/set strict off")
    assert session.deck and 3 in session.deck.lessons


def test_exit(make_session):
    _, repl, _, _ = make_session()
    assert repl.execute("/exit") is False
    assert repl.execute("exit") is False


def test_completer(make_session):
    session, *_ = make_session()
    completer = SlashCompleter(registry, session)

    def complete(text):
        return [c.text for c in completer.get_completions(Document(text), CompleteEvent())]

    assert "/quiz" in complete("/qu")
    assert "/switch" in complete("/sw")
    assert {"id-ja", "ja-id", "mixed"} <= set(complete("/direction "))
    assert "choice" in complete("/quiz -m ")
    assert "2" in complete("/lessons ")
    assert complete("") == []
