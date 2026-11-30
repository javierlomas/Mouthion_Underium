"""Gestor centralizado de gráficos.

Genera bajo demanda cada sprite para el modo gráfico y tema de habitación
solicitados y lo guarda en caché. El resto del juego nunca llama a
``pygame.draw``: pide superficies ya hechas a este módulo.
"""

from __future__ import annotations

import pygame

from game.rendering import sprites as sp
from game.rendering.palette import MONO, MONO_BG, Look, colorize

# Rejillas con nombre (los personajes eligen vista frontal/trasera por orientación).
NAMED = {
    "orbit_front": sp.ORBIT_FRONT,
    "orbit_back": sp.ORBIT_BACK,
    "tread_front": sp.TREAD_FRONT,
    "tread_back": sp.TREAD_BACK,
    "sentry": sp.SENTRY,
    "mite": sp.MITE,
    "mite2": sp.MITE_2,
    "shard": sp.SHARD,
    "battery": sp.BATTERY,
    "lever": sp.LEVER_HANDLE,
    "pulse": sp.PULSE,
    "crystal": sp.CORE_CRYSTAL,
}


class Assets:
    """Caché de superficies coloreadas."""

    def __init__(self) -> None:
        self._cache: dict[tuple, pygame.Surface] = {}

    def clear(self) -> None:
        self._cache.clear()

    def _get(self, key: tuple, build) -> pygame.Surface:
        surf = self._cache.get(key)
        if surf is None:
            surf = build()
            self._cache[key] = surf
        return surf

    # --- Cajas isométricas ---
    def box(self, w: float, d: float, h: float, style: str, material: str, look: Look):
        h = round(h * 16) / 16  # 1 píxel de resolución para cajas que cambian de altura
        key = ("box", w, d, h, style, material, look)
        return self._get(key, lambda: colorize(sp.box_grid(w, d, h, style), material, look))

    # --- Sprites dibujados a mano ---
    def sprite(self, name: str, material: str, look: Look, flipped: bool = False, frame: int = 0):
        key = ("spr", name, material, look, flipped, frame)

        def build():
            grid = NAMED[name]
            if name.startswith("tread"):
                grid = sp.tread_frame(grid, frame)
            if flipped:
                grid = sp.flip(grid)
            return colorize(grid, material, look)

        return self._get(key, build)

    def character(self, name: str, facing: tuple[int, int], frame: int, look: Look):
        """Vista del personaje según su orientación en el mundo.

        +y (abajo-izquierda) = vista frontal; +x = frontal en espejo;
        -x = vista trasera; -y = trasera en espejo.
        """
        fx, fy = facing
        if fy > 0:
            view, flipped = "front", False
        elif fx > 0:
            view, flipped = "front", True
        elif fx < 0:
            view, flipped = "back", False
        else:
            view, flipped = "back", True
        return self.sprite(f"{name}_{view}", name, look, flipped, frame)

    def ghost(self, surf: pygame.Surface) -> pygame.Surface:
        """Versión "rayos X" (píxeles alternos) para ver al personaje tras los muros."""
        key = ("ghost", id(surf))

        def build():
            g = surf.copy()
            w, h = g.get_size()
            for y in range(h):
                for x in range((y + 1) % 2, w, 2):
                    g.set_at((x, y), (0, 0, 0, 0))
            return g

        return self._get(key, build)

    # --- Decorados planos ---
    def plate(self, pressed: bool, look: Look):
        key = ("plate", pressed, look)
        return self._get(key, lambda: colorize(sp.plate_grid(pressed), "metal", look))

    def zapper(self, state: str, look: Look):
        key = ("zap", state, look)
        return self._get(key, lambda: colorize(sp.zapper_grid(state), "hazard", look))

    def spikes(self, look: Look):
        return self._get(("spikes", look), lambda: colorize(sp.spikes_grid(), "hazard", look))

    def core_pad(self, active: bool, look: Look):
        key = ("corepad", active, look)

        def build():
            def paint(x, y):
                e = min(x, 0.8 - x, y, 0.8 - y)
                if e < 0.06:
                    return "K"
                ring = abs(((x - 0.4) ** 2 + (y - 0.4) ** 2) ** 0.5 - 0.22) < 0.05
                if ring:
                    return "W" if active else "L"
                return "A" if active else "M"

            return colorize(sp.diamond_grid(0.8, 0.8, paint), "core", look)

        return self._get(key, build)

    def shadow(self, width_px: int, look: Look):
        key = ("shadow", width_px, look.mode)

        def build():
            grid = sp.shadow_grid(width_px)
            surf = pygame.Surface((len(grid[0]), len(grid)), pygame.SRCALPHA)
            for y, row in enumerate(grid):
                for x, ch in enumerate(row):
                    if ch == ".":
                        continue
                    if look.mode == MONO:
                        if (x + y) % 2 == 0:
                            surf.set_at((x, y), (*MONO_BG, 255))
                    else:
                        surf.set_at((x, y), (0, 0, 0, 110))
            return surf

        return self._get(key, build)
