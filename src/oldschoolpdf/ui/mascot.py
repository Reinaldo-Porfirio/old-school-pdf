"""Tubinho, o mascote do Old School PDF: um monitor de tubo em pixel art original.

O desenho é código, como os outros ícones: nenhuma imagem externa. Cada expressão é
montada numa grade pequena e ampliada sem suavização, para os quadradinhos ficarem nítidos.
"""

from functools import lru_cache

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget

GRID = 48
OFFSET = 2
# Área da grade que o Tubinho ocupa em todas as poses, para ele não pular ao mudar.
AREA = QRect(0, 4, 46, 37)
LINE = "#3b3224"
LIGHT, BASE, SHADE, DARK = "#fbf4df", "#e9ddbd", "#cbbb93", "#a08f68"
VENT, SHOE, WHITE = "#7d6e4d", "#4c5a70", "#ffffff"
SCREEN = ("#2f74dc", "#2766cd", "#1f58bb", "#184aa6", "#123c90", "#0e317c")
CHEEK, TONGUE, POWER, SLEEP = "#ff9db0", "#ff6b7d", "#4fd24a", "#1f58bb"
MOODS = {
    "normal": "Tubinho, o monitor de tubo do Old School PDF",
    "feliz": "Tubinho sorrindo",
    "pensando": "Tubinho pensando",
    "erro": "Tubinho com cara de susto",
    "dormindo": "Tubinho dormindo",
    "piscando": "Tubinho piscando",
}
POSES = ("parado", "acenando", "pdf")
BLINK_EVERY_MS = 4200
BLINK_MS = 160
POKE_MS = 1300


class _Sprite:
    def __init__(self) -> None:
        self.pixels: dict[tuple[int, int], str] = {}

    def rect(self, x: int, y: int, width: int, height: int, color: str) -> None:
        for row in range(y, y + height):
            for column in range(x, x + width):
                self.pixels[column, row] = color

    def dots(self, color: str, *points: tuple[int, int]) -> None:
        self.pixels.update(dict.fromkeys(points, color))

    def cut(self, *points: tuple[int, int]) -> None:
        for point in points:
            self.pixels.pop(point, None)

    def outline(self) -> None:
        body = set(self.pixels)
        for x, y in body:
            for point in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if point not in body:
                    self.pixels[point] = LINE


def _arms_and_feet(s: _Sprite, pose: str) -> None:
    for x in (12, 25):
        s.rect(x, 32, 4, 4, SHADE)
        s.rect(x - 1, 35, 6, 2, SHOE)
    if pose == "pdf":
        # Folha com a dobra e a etiqueta vermelha, na mão da frente.
        s.rect(-1, 9, 8, 10, WHITE)
        s.cut((6, 9), (5, 9), (6, 10))
        s.dots("#c5ccd6", (4, 9), (5, 10), (4, 10), (6, 11))
        s.rect(0, 12, 5, 1, "#9aa8ba")
        s.rect(0, 14, 6, 1, "#9aa8ba")
        s.rect(0, 16, 5, 2, "#e0392c")
        s.rect(4, 20, 4, 3, BASE)
        s.rect(1, 18, 4, 4, LIGHT)
    elif pose == "acenando":
        s.rect(3, 13, 3, 8, BASE)
        s.rect(5, 19, 3, 3, BASE)
        s.rect(2, 11, 4, 3, LIGHT)
    else:
        s.rect(3, 21, 5, 3, BASE)
        s.rect(2, 23, 3, 3, LIGHT)
    s.rect(37, 21, 4, 3, SHADE)
    s.rect(39, 23, 3, 3, BASE)


def _tube(s: _Sprite) -> None:
    """Moldura na frente e o fundo do tubo afinando para trás."""
    for step in range(6):
        inset = 1 + step * 3 // 4
        s.rect(33 + step, 8 + inset, 1, 25 - 2 * inset, SHADE if step < 2 else DARK)
    for y in range(13, 27, 3):
        s.rect(35, y, 2, 1, VENT)
    s.rect(8, 8, 25, 25, BASE)
    s.cut((8, 8), (32, 8), (8, 32), (32, 32))
    s.rect(9, 8, 23, 1, LIGHT)
    s.rect(8, 9, 1, 23, LIGHT)
    s.rect(9, 32, 23, 1, SHADE)
    s.rect(32, 9, 1, 23, SHADE)
    s.rect(10, 11, 21, 17, LINE)
    s.rect(11, 10, 19, 19, LINE)
    for row in range(17):
        s.rect(11, 11 + row, 19, 1, SCREEN[min(5, row * 6 // 17)])
    s.dots("#7fb0f2", (12, 12), (13, 12), (12, 13))


def _face(s: _Sprite, mood: str) -> None:
    left, right, top, middle, ink = 14, 25, 16, 20, WHITE
    if mood in {"normal", "piscando"}:
        for eye in (left, right):
            if mood == "normal":
                s.rect(eye, top, 2, 4, ink)
            else:
                s.rect(eye - 1, top + 2, 4, 1, ink)
        s.dots(ink, (middle - 2, top + 5), (middle + 1, top + 5))
        s.rect(middle - 1, top + 6, 2, 1, ink)
    elif mood == "feliz":
        for e in (left, right):
            s.dots(ink, (e - 1, top + 2), (e, top + 1), (e + 1, top + 1), (e + 2, top + 2))
        s.rect(middle - 2, top + 4, 4, 1, ink)
        s.rect(middle - 1, top + 5, 2, 2, TONGUE)
        s.dots(ink, (middle - 2, top + 5), (middle + 1, top + 5))
    elif mood == "pensando":
        s.rect(left, top, 2, 2, ink)
        s.rect(right, top, 2, 2, ink)
        s.rect(middle - 1, top + 5, 3, 1, ink)
        s.dots(ink, (right, top - 2), (right + 1, top - 2), (right + 2, top - 3))
    elif mood == "erro":
        for e in (left, right):
            s.dots(
                ink, (e - 1, top), (e + 1, top), (e, top + 1), (e - 1, top + 2), (e + 1, top + 2)
            )
        s.dots(ink, (middle - 2, top + 6), (middle + 1, top + 6))
        s.rect(middle - 1, top + 5, 2, 1, ink)
    else:
        s.rect(left - 1, top + 2, 3, 1, ink)
        s.rect(right, top + 2, 3, 1, ink)
        s.rect(middle - 1, top + 5, 2, 1, ink)
        s.rect(33, 3, 4, 1, SLEEP)
        s.dots(SLEEP, (35, 4), (34, 5))
        s.rect(33, 6, 4, 1, SLEEP)
    if mood in {"normal", "feliz", "piscando"}:
        s.rect(left - 1, top + 5, 2, 1, CHEEK)
        s.rect(right + 1, top + 5, 2, 1, CHEEK)


@lru_cache(maxsize=32)
def mascot_image(mood: str = "normal", pose: str = "parado") -> QImage:
    if mood not in MOODS or pose not in POSES:
        raise ValueError("Expressão ou pose desconhecida.")
    sprite = _Sprite()
    _arms_and_feet(sprite, pose)
    _tube(sprite)
    sprite.outline()
    _face(sprite, mood)
    sprite.rect(27, 30, 2, 1, POWER)
    sprite.rect(12, 30, 5, 1, DARK)
    sprite.dots(DARK, (23, 30), (25, 30))
    image = QImage(GRID, GRID, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    for (x, y), color in sprite.pixels.items():
        image.setPixelColor(x + OFFSET, y + OFFSET, QColor(color))
    return image.copy(AREA)


@lru_cache(maxsize=64)
def mascot_pixmap(
    mood: str = "normal", pose: str = "parado", scale: int = 3, ratio: float = 1.0
) -> QPixmap:
    """Desenho ampliado. `ratio` é a densidade da tela, para não borrar em 125% ou 150%."""
    image = mascot_image(mood, pose)
    factor = max(1, round(scale * ratio))
    pixmap = QPixmap.fromImage(image.scaled(image.width() * factor, image.height() * factor))
    pixmap.setDevicePixelRatio(factor / scale)
    return pixmap


class MascotLabel(QLabel):
    """Tubinho vivo: pisca de vez em quando e sorri quando é cutucado."""

    def __init__(
        self,
        mood: str = "normal",
        pose: str = "parado",
        scale: int = 3,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("mascot")
        self.mood, self.pose, self.scale = mood, pose, scale
        self.setFixedSize(AREA.width() * scale, AREA.height() * scale)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._blink = QTimer(self)
        self._blink.setInterval(BLINK_EVERY_MS)
        self._blink.timeout.connect(lambda: self._show("piscando", BLINK_MS))
        self._back = QTimer(self)
        self._back.setSingleShot(True)
        self._back.timeout.connect(self._rest)
        self._rest()

    def set_mood(self, mood: str, pose: str = "parado") -> None:
        self.mood, self.pose = mood, pose
        self._back.stop()
        self._rest()
        if self.isVisible():
            self._start()

    def _draw(self, mood: str) -> None:
        ratio = round(self.devicePixelRatioF(), 2)
        self.setPixmap(mascot_pixmap(mood, self.pose, self.scale, ratio))
        self.setAccessibleName(MOODS[mood])

    def _rest(self) -> None:
        self._draw(self.mood)

    def _show(self, mood: str, duration: int) -> None:
        self._draw(mood)
        self._back.start(duration)

    def _start(self) -> None:
        # Só o rosto de olhos abertos pisca.
        if self.mood == "normal":
            self._blink.start()
        else:
            self._blink.stop()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._rest()
        self._start()

    def hideEvent(self, event) -> None:
        self._blink.stop()
        self._back.stop()
        super().hideEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._show("feliz", POKE_MS)
        super().mousePressEvent(event)
