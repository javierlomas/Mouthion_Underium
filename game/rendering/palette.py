"""Modos gráficos y coloreado de sprites.

Todos los gráficos se definen con "roles" en lugar de colores:

    .  transparente      K  contorno        D  oscuro
    M  medio             L  claro           W  brillo
    A  acento 1          B  acento 2

Cada sprite tiene además un "material" (orbit, tread, wall, floor...). Al
colorear, el par (material, rol) se traduce a:

* ENHANCED COLOUR: un color RGB de una paleta propia de 16 colores; suelo,
  paredes y bloques cambian según el tema de cada habitación.
* PCW MONO: un nivel de intensidad 0..1 que se convierte en un patrón de
  tramado ordenado (Bayer 4x4) con solo dos colores: fósforo verde y negro.
"""

from __future__ import annotations

from dataclasses import dataclass

import pygame

MONO = "mono"
COLOR = "color"
MODE_NAMES = {MONO: "PCW MONO", COLOR: "ENHANCED COLOUR"}

# --- PCW MONO: monitor de fósforo verde de 1 bit ---
MONO_BG = (8, 18, 10)
MONO_FG = (110, 255, 130)

# Matriz de Bayer 4x4 para el tramado ordenado.
BAYER4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))

# --- ENHANCED COLOUR: paleta original de 16 colores ---
PAL = {
    "black": (14, 10, 24),
    "navy": (30, 34, 86),
    "blue": (54, 86, 204),
    "sky": (114, 172, 255),
    "purple": (98, 46, 142),
    "magenta": (206, 64, 176),
    "red": (192, 42, 52),
    "orange": (238, 124, 42),
    "yellow": (250, 212, 76),
    "brown": (122, 74, 42),
    "green": (42, 152, 74),
    "lime": (146, 232, 92),
    "teal": (30, 116, 128),
    "cyan": (86, 222, 222),
    "grey": (132, 132, 154),
    "white": (242, 242, 236),
}


def _ramp(k, d, m, li, w, a=None, b=None) -> dict[str, tuple[int, int, int]]:
    """Crea la tabla rol -> color de un material a partir de nombres de PAL."""
    out = {"K": PAL[k], "D": PAL[d], "M": PAL[m], "L": PAL[li], "W": PAL[w]}
    out["A"] = PAL[a] if a else PAL[w]
    out["B"] = PAL[b] if b else PAL[d]
    return out


# Materiales que no dependen del tema de la habitación.
COLOR_MATERIALS = {
    "orbit": _ramp("black", "teal", "cyan", "sky", "white", "yellow", "grey"),
    "tread": _ramp("black", "brown", "orange", "yellow", "white", "red", "grey"),
    "enemy": _ramp("black", "purple", "magenta", "red", "white", "yellow", "black"),
    "frozen": _ramp("black", "navy", "blue", "sky", "white", "white", "navy"),
    "crate": _ramp("black", "brown", "orange", "yellow", "white"),
    "shard": _ramp("black", "teal", "cyan", "sky", "white", "magenta"),
    "battery": _ramp("black", "green", "lime", "yellow", "white", "red"),
    "metal": _ramp("black", "navy", "grey", "sky", "white", "red", "lime"),
    "core": _ramp("black", "purple", "magenta", "yellow", "white", "cyan"),
    "hazard": _ramp("black", "red", "orange", "yellow", "white", "sky"),
    "platform": _ramp("black", "navy", "grey", "white", "white", "yellow", "black"),
    "pulse": _ramp("black", "sky", "cyan", "white", "white"),
    "shadow": _ramp("black", "black", "black", "black", "black"),
    "ui": _ramp("black", "navy", "blue", "sky", "white", "yellow", "magenta"),
}

# Temas de habitación: colores de suelo, pared y bloques.
THEMES = {
    "teal": {
        "floor": _ramp("black", "navy", "teal", "teal", "cyan"),
        "wall": _ramp("black", "navy", "teal", "cyan", "white"),
        "block": _ramp("black", "navy", "teal", "cyan", "white"),
    },
    "violet": {
        "floor": _ramp("black", "black", "purple", "purple", "magenta"),
        "wall": _ramp("black", "navy", "purple", "magenta", "white"),
        "block": _ramp("black", "navy", "purple", "magenta", "white"),
    },
    "amber": {
        "floor": _ramp("black", "black", "brown", "brown", "orange"),
        "wall": _ramp("black", "brown", "orange", "yellow", "white"),
        "block": _ramp("black", "brown", "orange", "yellow", "white"),
    },
    "red": {
        "floor": _ramp("black", "black", "purple", "purple", "red"),
        "wall": _ramp("black", "purple", "red", "orange", "white"),
        "block": _ramp("black", "purple", "red", "orange", "white"),
    },
    "steel": {
        "floor": _ramp("black", "black", "navy", "navy", "grey"),
        "wall": _ramp("black", "navy", "grey", "sky", "white"),
        "block": _ramp("black", "navy", "grey", "white", "white"),
    },
    "green": {
        "floor": _ramp("black", "black", "teal", "green", "lime"),
        "wall": _ramp("black", "teal", "green", "lime", "white"),
        "block": _ramp("black", "teal", "green", "lime", "white"),
    },
    "blue": {
        "floor": _ramp("black", "black", "navy", "blue", "sky"),
        "wall": _ramp("black", "navy", "blue", "sky", "white"),
        "block": _ramp("black", "navy", "blue", "sky", "white"),
    },
}

# Niveles de intensidad en PCW MONO. Los decorados usan tramas suaves y bordes
# sólidos; los personajes y objetos son casi sólidos con detalles en negro para
# que destaquen siempre sobre el fondo tramado.
_SOLID = {"K": 0.0, "D": 0.5, "M": 0.75, "L": 1.0, "W": 1.0, "A": 0.0, "B": 0.25}
MONO_LEVELS = {
    "floor": {"K": 0.5, "D": 0.0, "M": 0.0625, "L": 0.125, "W": 1.0, "A": 1.0, "B": 0.0},
    "wall": {"K": 1.0, "D": 0.125, "M": 0.25, "L": 0.375, "W": 1.0, "A": 1.0, "B": 0.0},
    "block": {"K": 1.0, "D": 0.1875, "M": 0.375, "L": 0.5, "W": 1.0, "A": 1.0, "B": 0.0},
    "shadow": {"K": 0.0, "D": 0.0, "M": 0.0, "L": 0.0, "W": 0.0, "A": 0.0, "B": 0.0},
    "frozen": {"K": 0.0, "D": 0.25, "M": 0.375, "L": 0.5, "W": 1.0, "A": 1.0, "B": 0.0},
    "platform": {"K": 1.0, "D": 0.25, "M": 0.5, "L": 0.75, "W": 1.0, "A": 1.0, "B": 0.0},
    "hazard": {"K": 0.0, "D": 0.25, "M": 0.5, "L": 1.0, "W": 1.0, "A": 1.0, "B": 0.0},
    "metal": {"K": 1.0, "D": 0.1875, "M": 0.375, "L": 0.625, "W": 1.0, "A": 0.0, "B": 1.0},
    "crate": {"K": 1.0, "D": 0.375, "M": 0.5, "L": 0.75, "W": 1.0, "A": 1.0, "B": 0.0},
}
WALL_MATERIALS = ("floor", "wall", "block")


@dataclass(frozen=True)
class Look:
    """Combinación de modo gráfico y tema de habitación que define el coloreado."""

    mode: str
    theme: str = "teal"


def mono_on(level: float, x: int, y: int) -> bool:
    """Decide si un píxel con intensidad ``level`` se enciende en (x, y)."""
    if level <= 0.0:
        return False
    if level >= 1.0:
        return True
    return level * 16 > BAYER4[y & 3][x & 3] + 0.5


def role_rgb(look: Look, material: str, role: str) -> tuple[int, int, int]:
    """Color RGB en modo color de un rol de un material."""
    if material in WALL_MATERIALS:
        return THEMES.get(look.theme, THEMES["teal"])[material][role]
    return COLOR_MATERIALS[material][role]


def colorize(grid: list[str], material: str, look: Look, alpha: int = 255) -> pygame.Surface:
    """Convierte una matriz de roles en una ``Surface`` con transparencia."""
    h = len(grid)
    w = len(grid[0]) if h else 0
    surf = pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)
    if look.mode == MONO:
        levels = MONO_LEVELS.get(material, _SOLID)
        fg = (*MONO_FG, alpha)
        bg = (*MONO_BG, alpha)
        for y, row in enumerate(grid):
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                surf.set_at((x, y), fg if mono_on(levels[ch], x, y) else bg)
    else:
        cache: dict[str, tuple[int, int, int, int]] = {}
        for y, row in enumerate(grid):
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                col = cache.get(ch)
                if col is None:
                    col = (*role_rgb(look, material, ch), alpha)
                    cache[ch] = col
                surf.set_at((x, y), col)
    return surf


def ui_colors(mode: str) -> dict[str, tuple[int, int, int]]:
    """Colores de interfaz (menús, HUD, textos) para cada modo."""
    if mode == MONO:
        return {
            "bg": MONO_BG,
            "text": MONO_FG,
            "dim": MONO_FG,
            "title": MONO_FG,
            "hi_bg": MONO_FG,
            "hi_text": MONO_BG,
            "accent": MONO_FG,
            "panel": MONO_BG,
            "frame": MONO_FG,
        }
    return {
        "bg": PAL["black"],
        "text": PAL["white"],
        "dim": PAL["grey"],
        "title": PAL["yellow"],
        "hi_bg": PAL["magenta"],
        "hi_text": PAL["white"],
        "accent": PAL["cyan"],
        "panel": PAL["navy"],
        "frame": PAL["sky"],
    }


def background_color(mode: str) -> tuple[int, int, int]:
    return MONO_BG if mode == MONO else PAL["black"]
