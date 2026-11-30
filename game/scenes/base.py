"""Clase base de las escenas y un menú genérico reutilizable."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from game.app import App

UP_KEYS = (pygame.K_UP, pygame.K_w)
DOWN_KEYS = (pygame.K_DOWN, pygame.K_s)
LEFT_KEYS = (pygame.K_LEFT, pygame.K_a)
RIGHT_KEYS = (pygame.K_RIGHT, pygame.K_d)
OK_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)


class Scene:
    """Una pantalla. La aplicación mantiene una pila de escenas."""

    overlay = False  # True si se dibuja encima de la escena anterior (pausa)

    def __init__(self, app: App) -> None:
        self.app = app
        self.t = 0.0

    def handle_event(self, event: pygame.event.Event) -> None:
        """Procesa un evento de pygame."""

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, surf: pygame.Surface) -> None:
        """Dibuja la escena en la superficie lógica."""

    @property
    def mode(self) -> str:
        return self.app.settings.display_mode


class MenuScene(Scene):
    """Escena con una lista de opciones navegable con cursores y ENTER."""

    def __init__(self, app: App) -> None:
        super().__init__(app)
        self.index = 0

    def items(self) -> list[str]:
        return []

    def disabled(self) -> set[int]:
        return set()

    def activate(self, index: int) -> None:
        """Se llama al pulsar ENTER sobre una opción habilitada."""

    def adjust(self, index: int, delta: int) -> None:
        """Se llama al pulsar izquierda/derecha sobre una opción."""

    def cancel(self) -> None:
        """Se llama al pulsar ESC."""
        self.app.pop()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        n = len(self.items())
        if event.key in UP_KEYS:
            self.index = (self.index - 1) % n
            self.app.audio.play("menu_move")
        elif event.key in DOWN_KEYS:
            self.index = (self.index + 1) % n
            self.app.audio.play("menu_move")
        elif event.key in LEFT_KEYS:
            self.adjust(self.index, -1)
        elif event.key in RIGHT_KEYS:
            self.adjust(self.index, 1)
        elif event.key in OK_KEYS:
            if self.index in self.disabled():
                self.app.audio.play("error")
            else:
                self.app.audio.play("menu_select")
                self.activate(self.index)
        elif event.key == pygame.K_ESCAPE:
            self.cancel()
