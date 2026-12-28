"""Tarefas da tela inicial, arquivos recentes, Dica do dia e recuperação."""

from dataclasses import replace
from os.path import normcase
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWidgets import QDialog, QFileDialog, QMenu, QMessageBox

from oldschoolpdf.application.preferences import MAX_RECENT
from oldschoolpdf.ui.home_page import TASKS, HomePage
from oldschoolpdf.ui.icons import command_icon
from oldschoolpdf.ui.welcome import TIPS, RecoveryDialog, TipDialog

if TYPE_CHECKING:
    from oldschoolpdf.ui.main_window import MainWindow
    from oldschoolpdf.ui.pdf_tab import PdfTab

# Tarefas que escolhem os próprios arquivos e não dependem de uma aba aberta.
DIRECT_TASKS = {"open", "merge", "to_word", "compress", "images_pdf"}
LABELS = {key: label for key, label, *_ in TASKS}


class StartTools(QObject):
    def __init__(self, window: "MainWindow") -> None:
        super().__init__(window)
        self.window = window
        self.recent: list[Path] = window.settings.load_recent()
        # Tarefa escolhida no Início que espera o PDF terminar de abrir.
        self._waiting: tuple[PdfTab, str] | None = None

    # Hooks substituídos nos testes.
    def run_dialog(self, dialog: QDialog) -> int:
        return dialog.exec()

    def choose_pdf(self, title: str) -> Path | None:
        filename, _ = QFileDialog.getOpenFileName(self.window, title, "", "Arquivos PDF (*.pdf)")
        return Path(filename) if filename else None

    def ask_missing(self, path: Path) -> bool:
        choice = QMessageBox.question(
            self.window,
            "Arquivo não encontrado",
            f"Não encontrei {path.name} em {path.parent}. Ele pode ter sido movido ou apagado. "
            "Tirar da lista de recentes?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        return choice == QMessageBox.StandardButton.Yes

    # Tarefas
    def run_task(self, key: str) -> None:
        window = self.window
        action = window.actions[key]
        if key == "ocr" or key in DIRECT_TASKS:
            if key == "ocr" and not window.capabilities.ocr_languages:
                # Sem os modelos de idioma, o primeiro passo é configurá-los.
                action = window.actions["ocr_setup"]
            if action.isEnabled():
                action.trigger()
            else:
                window.statusBar().showMessage(
                    "Há uma tarefa em andamento. Espere terminar ou cancele pela fila.", 8000
                )
            return
        path = self.choose_pdf(f"{LABELS[key]}: escolha o PDF")
        if path is None:
            return
        opened = window.open_pdfs([path])
        if opened:
            self._waiting = (opened[0], key)
            self.continue_task()

    def continue_task(self) -> None:
        """Dispara a tarefa quando a página aparece; desiste se o usuário mudou de ideia."""
        if self._waiting is None:
            return
        tab, key = self._waiting
        viewer = tab.viewer
        if tab is not self.window._active_pdf or viewer.state in {"error", "closed"}:
            self._waiting = None
        elif viewer.state == "ready" and not viewer.busy and tab.canvas.has_page:
            self._waiting = None
            action = self.window.actions[key]
            if action.isEnabled():
                QTimer.singleShot(0, action.trigger)
            else:
                self.window.statusBar().showMessage(
                    f"{LABELS[key]}: as permissões deste PDF não permitem essa alteração.", 12000
                )

    # Recentes
    def remember(self, path: Path) -> None:
        if not self.window.preferences.remember_recent:
            return
        others = [item for item in self.recent if normcase(item) != normcase(path)]
        updated = [path, *others][:MAX_RECENT]
        if updated != self.recent:
            self._set_recent(updated)

    def remember_tab(self, tab: "PdfTab") -> None:
        """Uma vez por aba, quando o documento abre de verdade."""
        viewer = tab.viewer
        if viewer.state == "ready" and not tab.property("remembered"):
            tab.setProperty("remembered", True)
            self.remember(viewer.session.source_path)

    def _set_recent(self, paths: list[Path]) -> None:
        self.recent = paths
        self.window.settings.save_recent(paths)
        self.refresh_home()

    def clear_recent(self) -> None:
        self._set_recent([])
        self.window.statusBar().showMessage("Lista de arquivos recentes apagada.", 6000)

    def open_recent(self, path: Path) -> None:
        try:
            exists = path.is_file()
        except OSError:
            exists = False
        if exists:
            self.window.open_pdfs([path])
        elif self.ask_missing(path):
            self._set_recent([item for item in self.recent if item != path])

    def refresh_home(self) -> None:
        window = self.window
        for index in range(window.tabs.count()):
            page = window.tabs.widget(index)
            if isinstance(page, HomePage):
                page.show_recent(self.recent, window.preferences.remember_recent)

    def fill_menu(self, menu: QMenu) -> None:
        menu.clear()
        for number, path in enumerate(self.recent, 1):
            prefix = f"&{number} " if number < 10 else ""
            action = menu.addAction(command_icon("document"), prefix + path.name.replace("&", "&&"))
            action.setToolTip(str(path))
            action.triggered.connect(lambda _=False, target=path: self.open_recent(target))
        if not self.recent:
            menu.addAction("Nenhum arquivo recente").setEnabled(False)
        menu.addSeparator()
        menu.addAction("Limpar lista", self.clear_recent).setEnabled(bool(self.recent))

    def apply_preferences(self) -> None:
        window = self.window
        window.pdf_workspace.keep_recovery = window.preferences.keep_recovery
        if not window.preferences.remember_recent and self.recent:
            self._set_recent([])
        self.refresh_home()

    # Abertura
    def show_tip(self) -> None:
        window = self.window
        index = window.settings.load_tip() % len(TIPS)
        dialog = TipDialog(index, window.preferences.show_tips, window)
        self.run_dialog(dialog)
        window.settings.save_tip((dialog.index + 1) % len(TIPS))
        wanted = dialog.at_start.isChecked()
        dialog.deleteLater()
        if wanted != window.preferences.show_tips:
            window.apply_preferences(replace(window.preferences, show_tips=wanted))
            window._save_or_warn()

    def offer_recovery(self, sessions: list) -> int:
        """Oferece as sessões interrompidas; o que não for escolhido fica para depois."""
        if not sessions:
            return 0
        dialog = RecoveryDialog(sessions, self.window)
        accepted = self.run_dialog(dialog) == QDialog.DialogCode.Accepted
        chosen = dialog.chosen() if accepted else []
        discard = dialog.discard
        dialog.deleteLater()
        for session in sessions:
            if any(session is item for item in chosen):
                self.window.open_recovered(session)
            elif discard:
                session.folder.cleanup()
            else:
                session.folder.release()
        return len(chosen)

    def welcome(self, paths: list[Path], *, tips: bool = True) -> None:
        """Passos depois da tela de abertura: recuperar, abrir o que foi pedido e dar a dica."""
        store = self.window.pdf_workspace.recovery
        recovered = self.offer_recovery(store.pending() if store else [])
        if paths:
            self.window.open_pdfs(paths)
        if tips and not paths and not recovered and self.window.preferences.show_tips:
            self.show_tip()
