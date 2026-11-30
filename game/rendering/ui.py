"""Elementos de interfaz con la estética de cada modo gráfico.

* PCW MONO: fondo negro, texto de fósforo verde, marcos tramados y la opción
  elegida en vídeo inverso, como un procesador de textos de los 80.
* ENHANCED COLOUR: barras de color tipo "raster", título con sombra y degradado
  por letras y la opción elegida resaltada en magenta.
"""

from __future__ import annotations

import math

import pygame

from game.config import LOGICAL_H, LOGICAL_W, SUBTITLE, TITLE
from game.rendering.font import FONT
from game.rendering.palette import MONO, MONO_BG, MONO_FG, PAL, mono_on, ui_colors

RASTER = ["navy", "purple", "blue", "teal", "blue", "purple"]
TITLE_COLORS = ["yellow", "orange", "red", "magenta", "purple", "blue", "sky", "cyan"]


def draw_backdrop(surf: pygame.Surface, mode: str, t: float) -> None:
    """Fondo de las pantallas de menú."""
    if mode == MONO:
        surf.fill(MONO_BG)
        # Marco tramado alrededor de la pantalla.
        for y in range(LOGICAL_H):
            for x in (*range(0, 6), *range(LOGICAL_W - 6, LOGICAL_W)):
                if mono_on(0.25, x, y):
                    surf.set_at((x, y), MONO_FG)
        for x in range(LOGICAL_W):
            for y in (*range(0, 4), *range(LOGICAL_H - 4, LOGICAL_H)):
                if mono_on(0.25, x, y):
                    surf.set_at((x, y), MONO_FG)
        return
    surf.fill(PAL["black"])
    # Barras raster que se desplazan lentamente.
    band = 6
    shift = int(t * 12)
    for i, y in enumerate(range(0, LOGICAL_H, band)):
        if 40 <= y <= LOGICAL_H - 40:
            continue
        col = PAL[RASTER[(i + shift) % len(RASTER)]]
        surf.fill(col, (0, y, LOGICAL_W, band - 1))


def draw_title(surf: pygame.Surface, mode: str, t: float, y: int = 46) -> None:
    """Título grande del juego."""
    ui = ui_colors(mode)
    scale = 2
    width = FONT.width(TITLE, scale)
    x = (LOGICAL_W - width) // 2
    if mode == MONO:
        FONT.draw(surf, TITLE, (x, y), ui["title"], scale=scale)
        for xx in range(x, x + width, 2):
            surf.set_at((xx, y + 17), MONO_FG)
        FONT.draw(surf, SUBTITLE, (LOGICAL_W // 2, y + 22), ui["text"], align="center")
        return
    for i, ch in enumerate(TITLE):
        col = PAL[TITLE_COLORS[(i + int(t * 6)) % len(TITLE_COLORS)]]
        cx = x + i * 6 * scale
        wave = round(math.sin(t * 3 + i * 0.5) * 2)
        surf.blit(FONT.render(ch, PAL["black"], scale), (cx + 2, y + 2 + wave))
        surf.blit(FONT.render(ch, col, scale), (cx, y + wave))
    FONT.draw(
        surf, SUBTITLE, (LOGICAL_W // 2, y + 22), PAL["sky"], align="center", shadow=PAL["black"]
    )


def draw_menu(
    surf: pygame.Surface,
    items: list[str],
    index: int,
    mode: str,
    y: int,
    disabled: set[int] | None = None,
    spacing: int = 13,
) -> None:
    """Lista de opciones con cursor ``>`` en la elegida."""
    ui = ui_colors(mode)
    disabled = disabled or set()
    width = max(FONT.width(s) for s in items) + 24
    left = (LOGICAL_W - width) // 2
    for i, text in enumerate(items):
        yy = y + i * spacing
        selected = i == index
        if selected:
            surf.fill(ui["hi_bg"], (left - 2, yy - 2, width + 4, 11))
            col = ui["hi_text"]
            FONT.draw(surf, ">", (left + 2, yy), col)
        else:
            col = ui["dim"] if i in disabled else ui["text"]
        if i in disabled and not selected and mode == MONO:
            # En mono, una opción deshabilitada se muestra tramada.
            img = FONT.render(text, col).copy()  # copia: no se toca la caché de la fuente
            for py in range(img.get_height()):
                for px in range(py % 2, img.get_width(), 2):
                    img.set_at((px, py), (0, 0, 0, 0))
            surf.blit(img, (left + 14, yy))
        else:
            FONT.draw(surf, text, (left + 14, yy), col)


def draw_panel(surf: pygame.Surface, rect: pygame.Rect, mode: str) -> None:
    """Recuadro con marco para menús superpuestos y mensajes."""
    ui = ui_colors(mode)
    surf.fill(ui["panel"], rect)
    if mode == MONO:
        for x in range(rect.left, rect.right):
            if x % 2 == 0:
                surf.set_at((x, rect.top), MONO_FG)
                surf.set_at((x, rect.bottom - 1), MONO_FG)
        for y in range(rect.top, rect.bottom):
            if y % 2 == 0:
                surf.set_at((rect.left, y), MONO_FG)
                surf.set_at((rect.right - 1, y), MONO_FG)
        pygame.draw.rect(surf, MONO_FG, rect.inflate(-4, -4), 1)
    else:
        pygame.draw.rect(surf, ui["frame"], rect, 1)
        pygame.draw.rect(surf, PAL["blue"], rect.inflate(-4, -4), 1)


def draw_text_block(
    surf: pygame.Surface, lines: list[str], mode: str, y: int, color_key: str = "text"
) -> int:
    """Varias líneas centradas. Devuelve la ``y`` siguiente."""
    ui = ui_colors(mode)
    for line in lines:
        FONT.draw(surf, line, (LOGICAL_W // 2, y), ui[color_key], align="center")
        y += 10
    return y


def draw_footer(surf: pygame.Surface, text: str, mode: str) -> None:
    """Texto de ayuda al pie, con una franja de fondo para que se lea sobre las barras."""
    ui = ui_colors(mode)
    width = FONT.width(text) + 10
    surf.fill(ui["bg"], ((LOGICAL_W - width) // 2, LOGICAL_H - 19, width, 13))
    FONT.draw(surf, text, (LOGICAL_W // 2, LOGICAL_H - 16), ui["text"], align="center")
