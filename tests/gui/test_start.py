"""Tela inicial, recentes, Dica do dia, mascote, abertura e recuperação após uma queda."""

import json
import os
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import pymupdf
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QDialog, QMessageBox

from oldschoolpdf.app import create_window
from oldschoolpdf.application.preferences import MAX_RECENT
from oldschoolpdf.infrastructure.recovery import MANIFEST, RecoveryStore
from oldschoolpdf.ui.dialogs import PreferencesDialog
from oldschoolpdf.ui.home_page import TASKS, HomePage
from oldschoolpdf.ui.mascot import MOODS, POSES, MascotLabel, mascot_image, mascot_pixmap
from oldschoolpdf.ui.welcome import TIPS, RecoveryDialog, TipDialog, create_splash

pytestmark = pytest.mark.qt_log_ignore("does not support propagateSizeHints")


@pytest.fixture
def make_window(qtbot, tmp_path):
    def discard(window):
        for tab in tuple(window._pdf_tabs()):
            tab.viewer.session.dirty = False
            tab.viewer.busy = ""
        window.pdf_workspace.close()

    def make():
        window = create_window(tmp_path / "config" / "settings.ini")
        qtbot.addWidget(window, before_close_func=discard)
        window.show()
        qtbot.waitUntil(window.isVisible)
        return window

    return make


def make_pdf(path, pages=3, **options):
    with pymupdf.open() as pdf:
        for number in range(pages):
            pdf.new_page(width=420, height=600).insert_text((40, 80), f"Página {number + 1}")
        pdf.save(path, **options)
    return path


def ready(qtbot, tab, revision=0):
    qtbot.waitUntil(
        lambda: (
            tab.viewer.state == "ready"
            and tab.viewer.revision == revision
            and not tab.viewer.busy
            and tab.canvas.has_page
        ),
        timeout=20000,
    )


def home(window) -> HomePage:
    return window.open_page("home")


# Mascote e abertura
def test_mascot_has_every_mood_and_stays_sharp(qtbot):
    size = mascot_image().size()
    images = {(mood, pose): mascot_image(mood, pose) for mood in MOODS for pose in POSES}
    assert all(image.size() == size for image in images.values())
    assert len({bytes(image.constBits()) for image in images.values()}) == len(images)
    # Nada do desenho encosta na borda: nenhuma pose sai cortada.
    for key, image in images.items():
        assert all(image.pixelColor(x, size.height() - 1).alpha() == 0 for x in range(3)), key
    for ratio in (1.0, 1.25, 1.5, 2.0):
        pixmap = mascot_pixmap("feliz", "pdf", 3, ratio)
        assert pixmap.deviceIndependentSize().toSize() == size * 3
    with pytest.raises(ValueError):
        mascot_image("bravo")
    label = MascotLabel("normal", scale=2)
    qtbot.addWidget(label)
    label.show()
    assert label._blink.isActive()
    before = label.pixmap().toImage()
    qtbot.mouseClick(label, Qt.MouseButton.LeftButton)
    assert label.pixmap().toImage() != before
    label.hide()
    assert not label._blink.isActive()


def test_splash_and_tips_dialog(qtbot):
    splash = create_splash()
    qtbot.addWidget(splash)
    splash.show()
    assert splash.pixmap().width() == 500
    dialog = TipDialog(len(TIPS) - 1, True)
    qtbot.addWidget(dialog)
    assert dialog.text.text() == TIPS[-1]
    dialog.next_button.click()
    assert dialog.index == 0 and dialog.text.text() == TIPS[0]


def test_tip_choice_and_position_are_remembered(make_window):
    window = make_window()
    seen = []

    def run(dialog):
        seen.append(dialog.index)
        dialog.at_start.setChecked(False)
        return QDialog.DialogCode.Accepted

    window.start_tools.run_dialog = run
    window.start_tools.welcome([])
    assert seen == [0] and not window.preferences.show_tips
    # Desligada, não aparece ao abrir, mas continua no menu Ajuda.
    window.start_tools.welcome([])
    assert seen == [0]
    window.actions["tip"].trigger()
    assert seen == [0, 1]
    assert window.settings.load_tip() == 2
    assert not window.settings.load_preferences().show_tips


# Tarefas do Início
def test_every_home_task_points_to_a_real_command(make_window):
    window = make_window()
    page = home(window)
    assert set(page.task_buttons) == {key for key, *_ in TASKS}
    for key, button in page.task_buttons.items():
        assert key in window.actions and button.toolTip() and button.text()


def test_task_opens_the_chosen_pdf_and_runs_the_command(make_window, qtbot, tmp_path, monkeypatch):
    window = make_window()
    source = make_pdf(tmp_path / "Contrato ç.pdf")
    monkeypatch.setattr(window.start_tools, "choose_pdf", lambda title: None)
    home(window).task_buttons["header_footer"].click()
    assert not list(window._pdf_tabs())
    monkeypatch.setattr(window.start_tools, "choose_pdf", lambda title: source)
    shown = []
    monkeypatch.setattr(
        window.stamp_tools, "run_dialog", lambda dialog: shown.append(type(dialog).__name__) or 0
    )
    home(window).task_buttons["header_footer"].click()
    qtbot.waitUntil(lambda: bool(shown), timeout=15000)
    assert shown == ["HeaderFooterDialog"]


def test_task_is_dropped_when_the_user_changes_tab_or_lacks_permission(
    make_window, qtbot, tmp_path, monkeypatch
):
    window = make_window()
    source = make_pdf(tmp_path / "a.pdf")
    monkeypatch.setattr(window.start_tools, "choose_pdf", lambda title: source)
    ran = []
    monkeypatch.setattr(window.stamp_tools, "run_dialog", lambda dialog: ran.append(1) or 0)
    home(window).task_buttons["watermark"].click()
    home(window)
    assert window.start_tools._waiting is None
    qtbot.wait(600)
    assert not ran
    locked = make_pdf(
        tmp_path / "restrito.pdf",
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="dono",
        user_pw="",
        permissions=pymupdf.PDF_PERM_PRINT,
    )
    monkeypatch.setattr(window.start_tools, "choose_pdf", lambda title: locked)
    home(window).task_buttons["watermark"].click()
    qtbot.waitUntil(lambda: "permissões" in window.statusBar().currentMessage(), timeout=15000)
    assert not ran


def test_ocr_task_leads_to_setup_when_languages_are_missing(make_window, monkeypatch):
    window = make_window()
    called = []
    window.actions["ocr_setup"].triggered.disconnect()
    window.actions["ocr_setup"].triggered.connect(lambda: called.append("setup"))
    home(window).task_buttons["ocr"].click()
    assert called == ["setup"]


# Recentes
def test_recent_files_are_listed_opened_cleared_and_optional(
    make_window, qtbot, tmp_path, monkeypatch
):
    window = make_window()
    first, second = make_pdf(tmp_path / "Um ç.pdf"), make_pdf(tmp_path / "Dois.pdf")
    for path in (first, second, first):
        ready(qtbot, window.open_pdfs([path])[0])
    page = home(window)
    names = [page.recent.topLevelItem(i).text(0) for i in range(page.recent.topLevelItemCount())]
    assert names == ["Dois.pdf", "Um ç.pdf"]
    # Continua na próxima abertura do programa.
    assert window.settings.load_recent() == [second, first]
    window.start_tools.fill_menu(window.recent_menu)
    assert "Dois.pdf" in window.recent_menu.actions()[0].text()
    page.recent.itemActivated.emit(page.recent.topLevelItem(1), 0)
    assert window._active_pdf.viewer.session.source_path == first

    missing = tmp_path / "sumiu.pdf"
    window.start_tools.remember(missing)
    monkeypatch.setattr(window.start_tools, "ask_missing", lambda path: True)
    window.start_tools.open_recent(missing)
    assert missing not in window.start_tools.recent
    for number in range(MAX_RECENT + 5):
        window.start_tools.remember(tmp_path / f"{number}.pdf")
    assert len(window.settings.load_recent()) == MAX_RECENT
    page.clear_button.click()
    assert window.settings.load_recent() == [] and not page.recent.isEnabled()

    window.start_tools.remember(first)
    window.apply_preferences(replace(window.preferences, remember_recent=False))
    window.start_tools.remember(second)
    assert window.settings.load_recent() == [] and "desligada" in page.recent_note.text()


def test_start_settings_survive_garbage_and_foreign_files(tmp_path):
    from oldschoolpdf.infrastructure.settings_repository import SettingsRepository

    foreign = tmp_path / "outro.ini"
    foreign.write_text("[geral]\nnome=valor\n", encoding="utf-8")
    before = foreign.read_bytes()
    repository = SettingsRepository(foreign)
    repository.save_recent([tmp_path / "a.pdf"])
    repository.save_tip(3)
    assert foreign.read_bytes() == before
    assert repository.load_recent() == [] and repository.load_tip() == 0
    own = SettingsRepository(tmp_path / "meu.ini")
    for raw in ("{", '{"a": 1}', '[1, "relativo.pdf"]'):
        own._store("start/recent", raw)
        assert own.load_recent() == []
    own._store("start/tip", "abc")
    assert own.load_tip() == 0


def test_preferences_dialog_controls_the_start_options(make_window):
    window = make_window()
    dialog = PreferencesDialog(window.preferences, "x.ini", window)
    for box in (dialog.splash, dialog.tips, dialog.recent, dialog.recovery):
        assert isinstance(box, QCheckBox) and box.isChecked()
        box.setChecked(False)
    chosen = dialog.preferences()
    assert not (chosen.show_splash or chosen.show_tips)
    assert not (chosen.remember_recent or chosen.keep_recovery)
    window.apply_preferences(chosen)
    window.save_settings()
    assert window.settings.load_preferences() == chosen


# Recuperação
CRASH = """
import sys
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from oldschoolpdf.app import configure_application, create_window

app = QApplication([])
configure_application(app)
window = create_window(Path(sys.argv[1]))
window.show()
tab = window.open_pdfs([Path(sys.argv[2])])[0]
step = {"edited": False}

def tick():
    viewer = tab.viewer
    if viewer.state != "ready" or viewer.busy or not tab.canvas.has_page:
        return
    if not step["edited"]:
        step["edited"] = True
        viewer.change("rotate_pages", {"ranges": [(1, 1)], "angle": 90})
    elif viewer.revision == 1:
        print("editado", flush=True)
        timer.stop()

timer = QTimer()
timer.timeout.connect(tick)
timer.start(50)
app.exec()
"""


def test_work_survives_a_killed_program(make_window, qtbot, tmp_path):
    source = make_pdf(tmp_path / "Relatório ç.pdf")
    original = source.read_bytes()
    settings = tmp_path / "config" / "settings.ini"
    script = tmp_path / "queda.py"
    script.write_text(CRASH, encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, str(script), str(settings), str(source)],
        stdout=subprocess.PIPE,
        text=True,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONUTF8": "1"},
    )
    store = RecoveryStore(settings.parent / "recuperacao")
    try:
        assert process.stdout.readline().strip() == "editado"
        # Com o outro programa vivo, o trabalho é dele e não pode ser oferecido.
        assert store.pending() == []
    finally:
        process.kill()
        process.wait(timeout=20)
        process.stdout.close()

    window = make_window()
    offered = []

    def later(dialog):
        assert isinstance(dialog, RecoveryDialog)
        offered.append(dialog.list.topLevelItem(0).text(0))
        return QDialog.DialogCode.Rejected

    window.start_tools.run_dialog = later
    window.start_tools.welcome([], tips=False)
    assert offered == ["Relatório ç.pdf"] and not list(window._pdf_tabs())

    def recover(dialog):
        assert dialog.recover_button.isEnabled()
        dialog.list.topLevelItem(0).setCheckState(0, Qt.CheckState.Unchecked)
        assert not dialog.recover_button.isEnabled()
        dialog.list.topLevelItem(0).setCheckState(0, Qt.CheckState.Checked)
        return QDialog.DialogCode.Accepted

    window.start_tools.run_dialog = recover
    window.start_tools.welcome([source], tips=False)
    tabs = list(window._pdf_tabs())
    assert len(tabs) == 1
    tab = tabs[0]
    ready(qtbot, tab)
    viewer = tab.viewer
    assert viewer.session.dirty and viewer.session.source_path == source
    with pymupdf.open(viewer.session.working_copy) as work:
        assert work[1].rotation == 90
    assert source.read_bytes() == original
    # Continua editável, e o registro acompanha a revisão nova.
    viewer.change("rotate_pages", {"ranges": [(0, 0)], "angle": 180})
    ready(qtbot, tab, 1)
    folder = viewer.session.working_copy.parent
    data = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
    assert data["working"] == viewer.session.working_copy.name
    # Fechar descartando apaga tudo: nada volta na próxima abertura.
    viewer.session.dirty = False
    window.close_tab(window.tabs.indexOf(tab))
    assert not (folder / MANIFEST).exists()
    qtbot.waitUntil(lambda: not folder.exists(), timeout=8000)
    assert store.pending() == []


def test_record_exists_only_while_there_is_work_to_save(make_window, qtbot, tmp_path):
    window = make_window()
    tab = window.open_pdfs([make_pdf(tmp_path / "a.pdf")])[0]
    ready(qtbot, tab)
    root = window.pdf_workspace.recovery.root
    assert not root.exists()
    tab.viewer.change("rotate_pages", {"ranges": [(0, 0)], "angle": 90})
    ready(qtbot, tab, 1)
    manifest = tab.viewer.session.working_copy.parent / MANIFEST
    assert manifest.is_file()
    window.actions["undo"].trigger()
    ready(qtbot, tab, 0)
    assert not manifest.exists()
    window.actions["redo"].trigger()
    ready(qtbot, tab, 1)
    assert manifest.is_file()

    window.apply_preferences(replace(window.preferences, keep_recovery=False))
    other = window.open_pdfs([make_pdf(tmp_path / "b.pdf")])[0]
    ready(qtbot, other)
    other.viewer.change("rotate_pages", {"ranges": [(0, 0)], "angle": 90})
    ready(qtbot, other, 1)
    assert root not in other.viewer.session.working_copy.parents


def abandoned(root, name, manifest, *, age=0, working=b"%PDF-1.7\n"):
    folder = root / f"sessao-{name}"
    folder.mkdir(parents=True)
    (folder / "revision-abc.pdf").write_bytes(working)
    if manifest is not None:
        (folder / MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
    if age:
        moment = time.time() - age
        os.utime(folder, (moment, moment))
    return folder


def test_store_ignores_bad_records_and_cleans_only_old_leftovers(tmp_path):
    root = tmp_path / "recuperacao"
    store = RecoveryStore(root)
    assert store.pending() == []
    good = {
        "version": 1,
        "source": str(tmp_path / "x.pdf"),
        "working": "revision-abc.pdf",
        "page": 0,
        "time": time.time(),
    }
    secret = tmp_path / "revision-fora.pdf"
    secret.write_bytes(b"%PDF-1.7\n")
    abandoned(root, "boa", good)
    for number, change in enumerate(
        (
            {"working": "..\\..\\revision-fora.pdf"},
            {"working": str(secret)},
            {"working": "revision-outra.pdf"},
            {"source": "relativo.pdf"},
            {"version": 99},
            {"page": -1},
            {"time": "ontem"},
        )
    ):
        abandoned(root, f"ruim{number}", {**good, **change})
    abandoned(root, "vazia", good, working=b"")
    recent = abandoned(root, "nova", None)
    old = abandoned(root, "velha", None, age=7200)
    stranger = root / "outra-pasta"
    stranger.mkdir()
    sessions = store.pending()
    assert [Path(item.folder.name).name for item in sessions] == ["sessao-boa"]
    assert secret.is_file() and stranger.is_dir() and recent.is_dir() and not old.exists()
    # Já reservada para esta janela; liberada, volta a ser oferecida.
    assert store.pending() == []
    sessions[0].folder.release()
    again = store.pending()
    assert len(again) == 1
    again[0].folder.cleanup()
    assert store.pending() == []


def test_discard_needs_confirmation(make_window, tmp_path, monkeypatch):
    window = make_window()
    root = window.pdf_workspace.recovery.root
    record = {
        "version": 1,
        "source": str(tmp_path / "x.pdf"),
        "working": "revision-abc.pdf",
        "page": 0,
        "time": time.time(),
    }
    folder = abandoned(root, "uma", record)
    answers = [QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Discard]
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: answers.pop(0))

    def run(dialog):
        dialog.discard_button.click()
        assert not dialog.discard and folder.is_dir()
        dialog.discard_button.click()
        return dialog.result()

    window.start_tools.run_dialog = run
    window.start_tools.welcome([], tips=False)
    assert not folder.exists() and not list(window._pdf_tabs())
