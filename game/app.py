"""Aplicación: inicializa pygame, gestiona la pila de escenas y el bucle principal."""

from __future__ import annotations

import os

import pygame

from game.audio import Audio
from game.config import FPS
from game.display import Display
from game.rendering.assets import Assets
from game.rendering.hud import Hud
from game.rendering.palette import MODE_NAMES
from game.rendering.renderer import RoomRenderer
from game.save import Settings
from game.scenes.base import Scene


class App:
    """Contenedor de los servicios compartidos (pantalla, sonido, gráficos, opciones)."""

    def __init__(self) -> None:
        pygame.init()
        self.settings = Settings.load()
        if self.settings.display_mode not in MODE_NAMES:
            self.settings.display_mode = "color"
        s = self.settings
        self.display = Display(s.scale, s.fullscreen, s.scanlines)
        self.audio = Audio(self.settings.sound, self.settings.volume)
        self.assets = Assets()
        self.renderer = RoomRenderer(self.assets)
        self.hud = Hud(self.assets)
        self.clock = pygame.time.Clock()
        self.running = True
        pygame.key.set_repeat(0)
        from game.scenes.menus import TitleScene

        self.scenes: list[Scene] = [TitleScene(self)]

    # --- Pila de escenas ---
    def push(self, scene: Scene) -> None:
        self.scenes.append(scene)

    def pop(self) -> None:
        if len(self.scenes) > 1:
            self.scenes.pop()

    def replace(self, scene: Scene) -> None:
        self.scenes[-1] = scene

    def reset_to_title(self) -> None:
        from game.scenes.menus import TitleScene

        self.scenes = [TitleScene(self)]

    def quit(self) -> None:
        self.running = False

    # --- Opciones ---
    def set_display_mode(self, mode: str, persist: bool = True) -> None:
        """Cambia entre PCW MONO y ENHANCED COLOUR (solo afecta al dibujo)."""
        self.settings.display_mode = mode
        if persist:
            self.settings.save()

    # --- Bucle ---
    def run(self, max_frames: int | None = None) -> None:
        """Bucle principal. ``max_frames`` permite ejecuciones cortas en pruebas."""
        frames = 0
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self.display.toggle_fullscreen()
                    self.settings.fullscreen = self.display.fullscreen
                    self.settings.save()
                else:
                    self.scenes[-1].handle_event(event)
            if not self.running:
                break
            scene = self.scenes[-1]
            scene.update(dt)
            scene.draw(self.display.logical)
            self.display.present()
            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
        self.settings.save()


def main() -> None:
    """Punto de entrada de ``python -m game``."""
    frames = os.environ.get("MOUTHION_MAX_FRAMES")
    app = App()
    try:
        app.run(int(frames) if frames else None)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
