"""Ventana y escalado pixel-perfect.

    superficie lógica (360x256)  ->  escalado nearest-neighbour  ->  ventana

``pygame.transform.scale`` usa vecino más próximo (nunca se usa ``smoothscale``),
así que todos los píxeles permanecen nítidos. En pantalla completa se busca la
mayor escala entera que cabe y se centra la imagen con bandas negras.
"""

from __future__ import annotations

import os

import pygame

from game.config import LOGICAL_H, LOGICAL_W, TITLE


def _enable_dpi_awareness() -> None:
    """En Windows evita que el sistema reescale (y emborrone) la ventana."""
    if os.name != "nt":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


class Display:
    """Gestiona la ventana real y la superficie lógica donde se dibuja todo."""

    def __init__(self, scale: int = 0, fullscreen: bool = False, scanlines: bool = True) -> None:
        _enable_dpi_awareness()
        self.logical = pygame.Surface((LOGICAL_W, LOGICAL_H))
        self.scanlines = scanlines
        self.fullscreen = fullscreen
        self.requested_scale = scale
        self.window: pygame.Surface | None = None
        self._overlay: pygame.Surface | None = None
        self._dest = pygame.Rect(0, 0, LOGICAL_W, LOGICAL_H)
        self.apply()

    def auto_scale(self) -> int:
        """Mayor escala entera que cabe holgadamente en el escritorio."""
        try:
            sizes = pygame.display.get_desktop_sizes()
            dw, dh = sizes[0]
        except (pygame.error, IndexError):
            return 3
        return max(1, min((dw - 80) // LOGICAL_W, (dh - 120) // LOGICAL_H))

    def apply(self) -> None:
        """(Re)crea la ventana con el modo y escala actuales."""
        pygame.display.set_caption(TITLE)
        if self.fullscreen:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            s = self.requested_scale or self.auto_scale()
            self.window = pygame.display.set_mode((LOGICAL_W * s, LOGICAL_H * s))
        ww, wh = self.window.get_size()
        scale = min(ww // LOGICAL_W, wh // LOGICAL_H)
        if scale >= 1:
            w, h = LOGICAL_W * scale, LOGICAL_H * scale
        else:  # pantalla diminuta: escala no entera, pero sigue siendo nearest-neighbour
            ratio = min(ww / LOGICAL_W, wh / LOGICAL_H)
            w, h = int(LOGICAL_W * ratio), int(LOGICAL_H * ratio)
        self._dest = pygame.Rect((ww - w) // 2, (wh - h) // 2, w, h)
        self._overlay = self._make_scanlines(w, h, max(1, scale))

    @staticmethod
    def _make_scanlines(w: int, h: int, scale: int) -> pygame.Surface | None:
        """Capa semitransparente que oscurece la última fila de cada píxel lógico."""
        if scale < 3:
            return None
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(scale - 1, h, scale):
            overlay.fill((0, 0, 0, 70), (0, y, w, 1))
        return overlay

    @property
    def scale(self) -> int:
        return max(1, self._dest.w // LOGICAL_W)

    def toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self.apply()

    def set_scale(self, scale: int) -> None:
        self.requested_scale = scale
        if not self.fullscreen:
            self.apply()

    def present(self) -> None:
        """Escala la superficie lógica a la ventana y la muestra."""
        assert self.window is not None
        self.window.fill((0, 0, 0))
        scaled = pygame.transform.scale(self.logical, self._dest.size)
        self.window.blit(scaled, self._dest.topleft)
        if self.scanlines and self._overlay is not None:
            self.window.blit(self._overlay, self._dest.topleft)
        pygame.display.flip()
