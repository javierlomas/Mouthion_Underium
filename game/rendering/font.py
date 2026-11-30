"""Fuente bitmap propia de 5x7 píxeles (sin archivos externos).

Cada glifo son 7 filas; cada fila es un entero de 5 bits (bit 4 = columna
izquierda). Se incluyen mayúsculas, números, signos y letras españolas.
"""

from __future__ import annotations

import pygame

GLYPH_W = 5
GLYPH_H = 7
ADVANCE = 6  # ancho del glifo + 1 píxel de separación
LINE_H = 9

GLYPHS: dict[str, tuple[int, ...]] = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 17, 25, 21, 19, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31),
    "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 4, 8),
    ":": (0, 12, 12, 0, 12, 12, 0),
    ";": (0, 12, 12, 0, 12, 4, 8),
    "!": (4, 4, 4, 4, 4, 0, 4),
    "?": (14, 17, 1, 2, 4, 0, 4),
    "'": (4, 4, 8, 0, 0, 0, 0),
    '"': (10, 10, 0, 0, 0, 0, 0),
    "-": (0, 0, 0, 31, 0, 0, 0),
    "+": (0, 4, 4, 31, 4, 4, 0),
    "/": (1, 1, 2, 4, 8, 16, 16),
    "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),
    ">": (8, 4, 2, 1, 2, 4, 8),
    "<": (2, 4, 8, 16, 8, 4, 2),
    "=": (0, 0, 31, 0, 31, 0, 0),
    "%": (24, 25, 2, 4, 8, 19, 3),
    "*": (0, 4, 21, 14, 21, 4, 0),
    "#": (10, 10, 31, 10, 31, 10, 10),
    "_": (0, 0, 0, 0, 0, 0, 31),
    "¡": (4, 0, 4, 4, 4, 4, 4),
    "¿": (4, 0, 4, 8, 16, 17, 14),
    "Á": (2, 4, 14, 17, 31, 17, 17),
    "É": (2, 4, 31, 16, 30, 16, 31),
    "Í": (2, 4, 14, 4, 4, 4, 14),
    "Ó": (2, 4, 14, 17, 17, 17, 14),
    "Ú": (2, 4, 17, 17, 17, 17, 14),
    "Ñ": (14, 0, 17, 25, 21, 19, 17),
    "Ü": (10, 0, 17, 17, 17, 17, 14),
    "↑": (4, 14, 21, 4, 4, 4, 4),
    "↓": (4, 4, 4, 4, 21, 14, 4),
    "←": (0, 4, 8, 31, 8, 4, 0),
    "→": (0, 4, 2, 31, 2, 4, 0),
    "♥": (0, 10, 31, 31, 14, 4, 0),
    "◆": (0, 4, 14, 31, 14, 4, 0),
}


class BitmapFont:
    """Dibuja texto con la fuente bitmap y cachea las superficies generadas."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, tuple[int, int, int], int], pygame.Surface] = {}

    @staticmethod
    def _glyph(ch: str) -> tuple[int, ...]:
        ch = ch.upper()
        return GLYPHS.get(ch, GLYPHS["?"])

    @staticmethod
    def width(text: str, scale: int = 1) -> int:
        """Ancho en píxeles de una línea de texto."""
        if not text:
            return 0
        return (len(text) * ADVANCE - 1) * scale

    def render(self, text: str, color: tuple[int, int, int], scale: int = 1) -> pygame.Surface:
        """Superficie con el texto dibujado en ``color`` (fondo transparente)."""
        key = (text, tuple(color), scale)
        surf = self._cache.get(key)
        if surf is not None:
            return surf
        w = max(1, len(text) * ADVANCE - 1)
        base = pygame.Surface((w, GLYPH_H), pygame.SRCALPHA)
        for i, ch in enumerate(text):
            rows = self._glyph(ch)
            ox = i * ADVANCE
            for y, bits in enumerate(rows):
                for x in range(GLYPH_W):
                    if bits & (1 << (GLYPH_W - 1 - x)):
                        base.set_at((ox + x, y), (*color, 255))
        if scale != 1:
            base = pygame.transform.scale(base, (w * scale, GLYPH_H * scale))
        if len(self._cache) > 600:
            self._cache.clear()
        self._cache[key] = base
        return base

    def draw(
        self,
        surf: pygame.Surface,
        text: str,
        pos: tuple[int, int],
        color: tuple[int, int, int],
        scale: int = 1,
        align: str = "left",
        shadow: tuple[int, int, int] | None = None,
    ) -> None:
        """Dibuja ``text`` en ``surf``. ``align`` puede ser left, center o right."""
        x, y = pos
        w = self.width(text, scale)
        if align == "center":
            x -= w // 2
        elif align == "right":
            x -= w
        if shadow is not None:
            surf.blit(self.render(text, shadow, scale), (x + scale, y + scale))
        surf.blit(self.render(text, color, scale), (x, y))

    def wrap(self, text: str, max_width: int) -> list[str]:
        """Parte un texto en líneas que caben en ``max_width`` píxeles."""
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            trial = f"{current} {word}".strip()
            if self.width(trial) <= max_width:
                current = trial
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines


FONT = BitmapFont()
