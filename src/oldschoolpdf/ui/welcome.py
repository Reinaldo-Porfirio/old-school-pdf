"""Tela de abertura, Dica do dia e recuperação das alterações não gravadas."""

from datetime import datetime

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSplashScreen,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)

from oldschoolpdf import __version__
from oldschoolpdf.ui.mascot import AREA, MascotLabel, mascot_pixmap
from oldschoolpdf.ui.pages import section_label

SPLASH_SIZE = (500, 290)
# Tempo mínimo na tela. A janela já funciona por trás e um clique fecha a abertura.
SPLASH_MS = 1500

TIPS = (
    "<b>Ctrl+H</b> troca uma palavra no PDF inteiro de uma vez. Se não gostar do resultado, "
    "<b>Ctrl+Z</b> desfaz tudo num clique só.",
    "Seu arquivo original <b>nunca é alterado</b>. Tudo acontece numa cópia, e você escolhe onde "
    "gravar com <b>Ctrl+Shift+S</b>.",
    "Para mudar a ordem das páginas, <b>arraste as miniaturas</b> no painel da esquerda.",
    "Errou um valor no documento? <b>Ctrl+E</b> edita o texto original do PDF e mostra uma prévia "
    "antes de aplicar.",
    "Quer numerar tudo menos a capa? Em <b>Numeração, cabeçalho e rodapé</b>, escolha as páginas "
    "2 em diante e comece em 1.",
    "Com a <b>Caneta</b>, faça quantos traços quiser e aperte <b>Enter</b> para gravar todos "
    "juntos. <b>Esc</b> cancela.",
    "Sua marca d'água sumiu numa página digitalizada? Escolha <b>Na frente do conteúdo</b>: o scan "
    "é uma imagem que cobre a página.",
    "Segure <b>Ctrl</b> e gire a roda do mouse para aproximar ou afastar a página.",
    "<b>Cortar margens</b> só esconde o que ficou de fora. Para apagar informação de verdade, use "
    "a <b>redação</b>, no menu Segurança.",
    "Vai mandar um documento sensível? <b>Segurança → Proteger cópia com senha</b> grava uma cópia "
    "que só abre com a senha.",
    "Dá para <b>criar um formulário</b>: em Documento → Criar campo de formulário, arraste o "
    "retângulo onde a pessoa vai escrever.",
    "A aba <b>Índice</b> leva você direto ao capítulo. Se o PDF não tiver índice, o programa "
    "sugere um pelos títulos do texto.",
    "Se faltar luz no meio do trabalho, calma: na próxima vez que abrir, eu ofereço as "
    "<b>alterações que não foram gravadas</b>.",
    "O texto do scan não dá para copiar? Use <b>OCR → Reconhecer texto</b> para transformar a "
    "imagem em texto pesquisável.",
    "Nada do que você abre sai do computador: o programa <b>não usa a internet</b>, não pede conta "
    "e não tem mensalidade.",
    "Eu sou o <b>Tubinho</b>! Pode me cutucar na tela inicial que eu não quebro.",
)


def splash_pixmap(ratio: float = 1.0) -> QPixmap:
    width, height = SPLASH_SIZE
    pixmap = QPixmap(round(width * ratio), round(height * ratio))
    pixmap.setDevicePixelRatio(ratio)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    gradient = QLinearGradient(0, 0, width, height)
    gradient.setColorAt(0, QColor("#0a246a"))
    gradient.setColorAt(0.55, QColor("#3a6ea5"))
    gradient.setColorAt(1, QColor("#a6caf0"))
    painter.fillRect(QRectF(0, 0, width, height), gradient)
    # Linhas de varredura, como num monitor de tubo.
    for y in range(0, height, 4):
        painter.fillRect(QRectF(0, y, width, 1), QColor(0, 0, 0, 22))

    def text(rect: QRectF, value: str, size: int, bold: bool, color: str = "#ffffff") -> None:
        font = QFont("Tahoma")
        font.setPixelSize(size)
        font.setBold(bold)
        painter.setFont(font)
        flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        if bold:
            painter.setPen(QColor(0, 0, 0, 130))
            painter.drawText(rect.translated(2, 2), int(flags), value)
        painter.setPen(QColor(color))
        painter.drawText(rect, int(flags), value)

    scale = 4
    painter.drawPixmap(20, 62, mascot_pixmap("feliz", "acenando", scale, ratio))
    left = 20 + AREA.width() * scale + 24
    room = width - left - 12
    text(QRectF(left, 58, room, 84), "Old School\nPDF", 34, True)
    text(QRectF(left, 150, room, 20), f"Versão {__version__}", 14, False)
    text(QRectF(left, 176, room, 44), "Grátis, sem internet\ne sem assinatura.", 14, False)
    painter.fillRect(QRectF(0, height - 34, width, 34), QColor("#d4d0c8"))
    painter.fillRect(QRectF(0, height - 34, width, 1), QColor("#ffffff"))
    text(
        QRectF(12, height - 25, width - 24, 20),
        "Software livre · AGPL-3.0-or-later",
        12,
        False,
        "#404040",
    )
    # Moldura em relevo dos programas da época.
    for inset, light, dark in ((0, "#ffffff", "#404040"), (1, "#d4d0c8", "#808080")):
        far_x, far_y = width - 1 - inset, height - 1 - inset
        painter.fillRect(QRectF(inset, inset, width - 2 * inset, 1), QColor(light))
        painter.fillRect(QRectF(inset, inset, 1, height - 2 * inset), QColor(light))
        painter.fillRect(QRectF(inset, far_y, width - 2 * inset, 1), QColor(dark))
        painter.fillRect(QRectF(far_x, inset, 1, height - 2 * inset), QColor(dark))
    painter.end()
    return pixmap


def create_splash(ratio: float = 1.0) -> QSplashScreen:
    splash = QSplashScreen(splash_pixmap(ratio))
    splash.setObjectName("splash_screen")
    return splash


class TipDialog(QDialog):
    """Dica do dia, com o Tubinho e a opção de não aparecer mais ao abrir."""

    def __init__(self, index: int, show_at_start: bool, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("tip_dialog")
        self.setWindowTitle("Dica do dia")
        self.setFixedWidth(520)
        self.index = index % len(TIPS)
        root = QVBoxLayout(self)
        frame = QFrame()
        frame.setObjectName("tip_frame")
        frame.setFrameShape(QFrame.Shape.StyledPanel)
        frame.setFrameShadow(QFrame.Shadow.Sunken)
        frame.setStyleSheet("QFrame#tip_frame { background: #ffffe1; }")
        row = QHBoxLayout(frame)
        row.setContentsMargins(14, 14, 18, 14)
        row.setSpacing(18)
        self.mascot = MascotLabel("feliz", "acenando", 3)
        row.addWidget(self.mascot, 0, Qt.AlignmentFlag.AlignTop)
        column = QVBoxLayout()
        title = section_label("Você sabia?", 15)
        title.setStyleSheet("color: #0a246a;")
        column.addWidget(title)
        self.text = QLabel()
        self.text.setObjectName("tip_text")
        self.text.setTextFormat(Qt.TextFormat.RichText)
        self.text.setWordWrap(True)
        self.text.setMinimumHeight(92)
        self.text.setAlignment(Qt.AlignmentFlag.AlignTop)
        font = self.text.font()
        font.setPointSize(10)
        self.text.setFont(font)
        column.addWidget(self.text, 1)
        row.addLayout(column, 1)
        root.addWidget(frame)
        bottom = QHBoxLayout()
        self.at_start = QCheckBox("&Mostrar dicas ao abrir")
        self.at_start.setChecked(show_at_start)
        bottom.addWidget(self.at_start)
        bottom.addStretch()
        self.next_button = QPushButton("&Próxima dica")
        self.next_button.clicked.connect(self.next_tip)
        close = QPushButton("&Fechar")
        close.setDefault(True)
        close.clicked.connect(self.accept)
        bottom.addWidget(self.next_button)
        bottom.addWidget(close)
        root.addLayout(bottom)
        self._refresh()

    def _refresh(self) -> None:
        self.text.setText(TIPS[self.index])

    def next_tip(self) -> None:
        self.index = (self.index + 1) % len(TIPS)
        self._refresh()


class RecoveryDialog(QDialog):
    """Lista o que ficou por gravar. Nada é apagado sem o usuário pedir e confirmar."""

    def __init__(self, sessions: list, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("recovery_dialog")
        self.setWindowTitle("Recuperar alterações")
        self.setMinimumWidth(600)
        self.sessions = sessions
        self.discard = False
        root = QVBoxLayout(self)
        row = QHBoxLayout()
        row.setSpacing(16)
        self.mascot = MascotLabel("erro", "parado", 2)
        row.addWidget(self.mascot, 0, Qt.AlignmentFlag.AlignTop)
        column = QVBoxLayout()
        column.addWidget(section_label("O programa fechou antes de você gravar", 12))
        text = QLabel(
            "Eu guardei as alterações destes documentos. Os arquivos originais continuam como "
            "estavam. Marque o que quer recuperar; depois, use Salvar como para gravar."
        )
        text.setWordWrap(True)
        column.addWidget(text)
        row.addLayout(column, 1)
        root.addLayout(row)
        self.list = QTreeWidget()
        self.list.setObjectName("recovery_list")
        self.list.setRootIsDecorated(False)
        self.list.setHeaderLabels(["Documento", "Última alteração", "Pasta do original"])
        header = self.list.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        for session in sessions:
            item = QTreeWidgetItem(
                [session.source.name, self._when(session.saved_at), str(session.source.parent)]
            )
            item.setToolTip(2, str(session.source))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(0, Qt.CheckState.Checked)
            self.list.addTopLevelItem(item)
        self.list.itemChanged.connect(self._refresh)
        root.addWidget(self.list)
        buttons = QHBoxLayout()
        self.discard_button = QPushButton("&Descartar tudo…")
        self.discard_button.clicked.connect(self._discard)
        buttons.addWidget(self.discard_button)
        buttons.addStretch()
        self.recover_button = QPushButton("&Recuperar marcados")
        self.recover_button.setDefault(True)
        self.recover_button.clicked.connect(self.accept)
        later = QPushButton("Decidir &depois")
        later.clicked.connect(self.reject)
        buttons.addWidget(self.recover_button)
        buttons.addWidget(later)
        root.addLayout(buttons)

    @staticmethod
    def _when(moment: float) -> str:
        try:
            return datetime.fromtimestamp(moment).strftime("%d/%m/%Y %H:%M")
        except (OSError, OverflowError, ValueError):
            return "—"

    def _refresh(self) -> None:
        self.recover_button.setEnabled(bool(self.chosen()))

    def chosen(self) -> list:
        return [
            session
            for index, session in enumerate(self.sessions)
            if self.list.topLevelItem(index).checkState(0) == Qt.CheckState.Checked
        ]

    def confirm_discard(self) -> bool:
        choice = QMessageBox.warning(
            self,
            "Descartar alterações",
            f"Apagar as alterações não gravadas de {len(self.sessions)} documento(s)? "
            "Isso não pode ser desfeito. Os arquivos originais não são afetados.",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return choice == QMessageBox.StandardButton.Discard

    def _discard(self) -> None:
        if self.confirm_discard():
            self.discard = True
            self.reject()
