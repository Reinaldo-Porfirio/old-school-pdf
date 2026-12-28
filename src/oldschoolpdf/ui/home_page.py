"""Tela inicial: o que você quer fazer, e os últimos arquivos abertos."""

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from oldschoolpdf.ui.icons import command_icon
from oldschoolpdf.ui.mascot import MascotLabel
from oldschoolpdf.ui.pages import section_label

# Comando da janela, texto do botão, ícone e explicação, na linguagem de quem usa.
TASKS = (
    ("open", "Abrir um PDF", "open", "Ler, marcar, preencher ou imprimir um PDF do computador"),
    ("merge", "Juntar PDFs", "merge", "Transformar vários PDFs em um só, na ordem que você quiser"),
    ("split", "Dividir um PDF", "split", "Separar um PDF em vários arquivos, por páginas"),
    ("to_word", "Passar para Word", "word", "Criar um documento do Word a partir do PDF"),
    ("edit_text", "Mudar um texto", "edit_text", "Corrigir palavras e valores direto no PDF"),
    ("visual_sign", "Assinar", "signature", "Desenhar sua assinatura ou usar uma imagem dela"),
    ("header_footer", "Numerar páginas", "header_footer", "Colocar Página 1 de 10, data e textos"),
    ("watermark", "Marca d'água", "watermark", "Escrever CÓPIA ou CONFIDENCIAL nas páginas"),
    ("compress", "Diminuir o tamanho", "compress", "Deixar o arquivo mais leve para enviar"),
    ("images_pdf", "Fotos para PDF", "image", "Reunir fotos e imagens em um PDF"),
    ("password", "Colocar senha", "lock", "Gravar uma cópia que só abre com senha"),
    ("ocr", "Ler um scan", "ocr", "Reconhecer o texto de um documento digitalizado"),
)
COLUMNS = 4


class HomePage(QScrollArea):
    task_requested = Signal(str)
    recent_requested = Signal(object)
    clear_requested = Signal()
    guide_requested = Signal()
    tip_requested = Signal()
    preferences_requested = Signal()

    def __init__(self, recent: list[Path], remember: bool = True) -> None:
        super().__init__()
        self.setObjectName("home_page")
        self.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 12, 12, 10)
        layout.setSpacing(8)
        layout.addWidget(self._banner())
        layout.addWidget(self._tasks())
        layout.addWidget(self._recent_box(), 1)
        layout.addLayout(self._links())
        self.setWidget(content)
        self.show_recent(recent, remember)

    def _banner(self) -> QFrame:
        banner = QFrame()
        banner.setProperty("role", "workspaceHeader")
        row = QHBoxLayout(banner)
        # A margem direita mantém o texto branco na parte escura do degradê.
        row.setContentsMargins(12, 8, 120, 8)
        row.setSpacing(16)
        self.mascot = MascotLabel("normal", "acenando", 2)
        self.mascot.setToolTip(self.tr("Oi! Eu sou o Tubinho."))
        row.addWidget(self.mascot)
        texts = QVBoxLayout()
        texts.addStretch()
        texts.addWidget(section_label(self.tr("O que você quer fazer?"), 18))
        subtitle = QLabel(
            self.tr("Escolha uma tarefa que eu te levo até lá. Seu arquivo original fica intacto.")
        )
        subtitle.setWordWrap(True)
        texts.addWidget(subtitle)
        texts.addStretch()
        row.addLayout(texts, 1)
        return banner

    def _tasks(self) -> QWidget:
        box = QWidget()
        grid = QGridLayout(box)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(6)
        self.task_buttons: dict[str, QToolButton] = {}
        for index, (key, label, icon, tip) in enumerate(TASKS):
            button = QToolButton()
            button.setObjectName(f"task_{key}")
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setIcon(command_icon(icon))
            button.setIconSize(QSize(32, 32))
            button.setText(self.tr(label))
            button.setToolTip(self.tr(tip))
            button.setAccessibleDescription(self.tr(tip))
            button.setMinimumSize(112, 62)
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            button.clicked.connect(lambda _=False, name=key: self.task_requested.emit(name))
            self.task_buttons[key] = button
            grid.addWidget(button, index // COLUMNS, index % COLUMNS)
        return box

    def _recent_box(self) -> QGroupBox:
        box = QGroupBox(self.tr("Abertos recentemente"))
        layout = QVBoxLayout(box)
        self.recent = QTreeWidget()
        self.recent.setObjectName("recent_files")
        self.recent.setAccessibleName(self.tr("Arquivos abertos recentemente"))
        self.recent.setRootIsDecorated(False)
        self.recent.setAlternatingRowColors(True)
        self.recent.setHeaderLabels([self.tr("Arquivo"), self.tr("Pasta")])
        self.recent.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.recent.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.recent.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        # A lista usa o espaço que sobrar, sem empurrar os botões para fora da tela.
        self.recent.setMinimumHeight(84)
        self.recent.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        self.recent.itemActivated.connect(self._activated)
        layout.addWidget(self.recent, 1)
        row = QHBoxLayout()
        self.recent_note = QLabel()
        self.recent_note.setProperty("role", "muted")
        self.recent_note.setWordWrap(True)
        row.addWidget(self.recent_note, 1)
        self.clear_button = QPushButton(self.tr("Limpar lista"))
        self.clear_button.clicked.connect(self.clear_requested)
        row.addWidget(self.clear_button)
        layout.addLayout(row)
        return box

    def _links(self) -> QHBoxLayout:
        row = QHBoxLayout()
        for text, icon, signal in (
            (self.tr("Dica do dia"), "tip", self.tip_requested),
            (self.tr("Guia do aplicativo"), "info", self.guide_requested),
            (self.tr("Preferências"), "settings", self.preferences_requested),
        ):
            button = QPushButton(command_icon(icon), text)
            button.clicked.connect(lambda _=False, target=signal: target.emit())
            row.addWidget(button)
        row.addStretch()
        return row

    def show_recent(self, paths: list[Path], remember: bool = True) -> None:
        self.recent.clear()
        for path in paths:
            item = QTreeWidgetItem([path.name, str(path.parent)])
            item.setIcon(0, command_icon("document"))
            item.setToolTip(0, str(path))
            item.setToolTip(1, str(path))
            item.setData(0, Qt.ItemDataRole.UserRole, str(path))
            self.recent.addTopLevelItem(item)
        self.recent.setEnabled(bool(paths))
        self.clear_button.setEnabled(bool(paths))
        if not remember:
            note = self.tr("A lista está desligada em Preferências.")
        elif paths:
            note = self.tr("Clique duas vezes para abrir. A lista fica só neste computador.")
        else:
            note = self.tr("Os PDFs que você abrir aparecem aqui.")
        self.recent_note.setText(note)

    def _activated(self, item: QTreeWidgetItem, _column: int = 0) -> None:
        self.recent_requested.emit(Path(item.data(0, Qt.ItemDataRole.UserRole)))
