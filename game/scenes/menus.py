"""Menú principal, selección de modo gráfico, opciones, controles e historia."""

from __future__ import annotations

import math

import pygame

from game import save
from game.config import LOGICAL_H, LOGICAL_W, VERSION
from game.core.world import World
from game.rendering.font import FONT
from game.rendering.palette import COLOR, MODE_NAMES, MONO, Look, ui_colors
from game.rendering.ui import (
    draw_backdrop,
    draw_footer,
    draw_menu,
    draw_panel,
    draw_text_block,
    draw_title,
)
from game.scenes.base import MenuScene, Scene


class TitleScene(MenuScene):
    """Menú principal."""

    ITEMS = ["NEW GAME", "CONTINUE", "DISPLAY MODE", "OPTIONS", "CONTROLS", "QUIT"]

    def items(self) -> list[str]:
        return self.ITEMS

    def disabled(self) -> set[int]:
        return set() if save.has_save() else {1}

    def activate(self, index: int) -> None:
        from game.scenes.play import PlayScene

        if index == 0:
            self.app.push(StoryScene(self.app))
        elif index == 1:
            data = save.read_save()
            try:
                world = World.from_save(data) if data else None
            except (KeyError, ValueError, TypeError):
                world = None
            if world is None:
                self.app.audio.play("error")
                return
            self.app.push(PlayScene(self.app, world))
        elif index == 2:
            self.app.push(DisplayModeScene(self.app))
        elif index == 3:
            self.app.push(OptionsScene(self.app))
        elif index == 4:
            self.app.push(ControlsScene(self.app))
        elif index == 5:
            self.app.quit()

    def cancel(self) -> None:
        """ESC en el menú principal no hace nada (se sale con QUIT)."""

    def draw(self, surf: pygame.Surface) -> None:
        draw_backdrop(surf, self.mode, self.t)
        draw_title(surf, self.mode, self.t)
        # Los dos protagonistas a los lados del menú.
        look = Look(self.mode, "teal")
        bob = round(math.sin(self.t * 4) * 2)
        orbit = self.app.assets.character("orbit", (1, 0), 0, look)
        tread = self.app.assets.character("tread", (0, 1), int(self.t * 6) % 2, look)
        surf.blit(orbit, (78, 122 + bob))
        surf.blit(tread, (LOGICAL_W - 100, 128))
        draw_menu(surf, self.items(), self.index, self.mode, 104, self.disabled())
        draw_footer(surf, f"{MODE_NAMES[self.mode]}   V{VERSION}", self.mode)


class DisplayModeScene(MenuScene):
    """Elección de modo gráfico. Se previsualiza al mover el cursor."""

    MODES = [MONO, COLOR]

    def __init__(self, app) -> None:
        super().__init__(app)
        self.original = app.settings.display_mode
        self.index = self.MODES.index(self.original)

    def items(self) -> list[str]:
        return [MODE_NAMES[m] for m in self.MODES]

    def handle_event(self, event: pygame.event.Event) -> None:
        super().handle_event(event)
        # Vista previa inmediata: el propio menú adopta la estética elegida.
        if event.type == pygame.KEYDOWN and self.app.scenes and self.app.scenes[-1] is self:
            self.app.set_display_mode(self.MODES[self.index], persist=False)

    def activate(self, index: int) -> None:
        self.app.set_display_mode(self.MODES[index], persist=True)
        self.app.pop()

    def cancel(self) -> None:
        self.app.set_display_mode(self.original, persist=False)
        self.app.pop()

    def draw(self, surf: pygame.Surface) -> None:
        draw_backdrop(surf, self.mode, self.t)
        draw_title(surf, self.mode, self.t)
        ui = ui_colors(self.mode)
        FONT.draw(surf, "DISPLAY MODE", (LOGICAL_W // 2, 92), ui["accent"], align="center")
        draw_menu(surf, self.items(), self.index, self.mode, 112)
        desc = (
            "MONITOR DE FÓSFORO VERDE DE 1 BIT CON TRAMAS"
            if self.MODES[self.index] == MONO
            else "PALETA DE 16 COLORES CON TEMA POR SALA"
        )
        FONT.draw(surf, desc, (LOGICAL_W // 2, 150), ui["dim"], align="center")
        draw_footer(surf, "ENTER: ACEPTAR   ESC: VOLVER", self.mode)


class OptionsScene(MenuScene):
    """Opciones: sonido, volumen, escala, pantalla completa, scanlines y controles."""

    def items(self) -> list[str]:
        s = self.app.settings
        scale = "AUTO" if s.scale == 0 else f"{s.scale}X"
        controls = "ROOM AXES" if s.control_mode == "room" else "SCREEN"
        return [
            f"SOUND: {'ON' if s.sound else 'OFF'}",
            f"VOLUME: {s.volume}",
            f"WINDOW SCALE: {scale}",
            f"FULLSCREEN: {'ON' if s.fullscreen else 'OFF'}",
            f"SCANLINES: {'ON' if s.scanlines else 'OFF'}",
            f"CONTROLS: {controls}",
            "BACK",
        ]

    def activate(self, index: int) -> None:
        if index == 6:
            self.app.pop()
        else:
            self.adjust(index, 1)

    def adjust(self, index: int, delta: int) -> None:
        s = self.app.settings
        if index == 0:
            s.sound = not s.sound
            self.app.audio.enabled = s.sound
        elif index == 1:
            s.volume = max(0, min(10, s.volume + delta))
            self.app.audio.set_volume(s.volume)
        elif index == 2:
            options = [0, 2, 3, 4, 5]
            i = options.index(s.scale) if s.scale in options else 0
            s.scale = options[(i + delta) % len(options)]
            self.app.display.set_scale(s.scale)
        elif index == 3:
            s.fullscreen = not s.fullscreen
            if self.app.display.fullscreen != s.fullscreen:
                self.app.display.toggle_fullscreen()
        elif index == 4:
            s.scanlines = not s.scanlines
            self.app.display.scanlines = s.scanlines
        elif index == 5:
            s.control_mode = "screen" if s.control_mode == "room" else "room"
        else:
            return
        self.app.audio.play("menu_move")
        s.save()

    def draw(self, surf: pygame.Surface) -> None:
        draw_backdrop(surf, self.mode, self.t)
        draw_title(surf, self.mode, self.t)
        ui = ui_colors(self.mode)
        FONT.draw(surf, "OPTIONS", (LOGICAL_W // 2, 88), ui["accent"], align="center")
        draw_menu(surf, self.items(), self.index, self.mode, 104)
        draw_footer(surf, "←→: CAMBIAR   ENTER: ACEPTAR   ESC: VOLVER", self.mode)


CONTROL_LINES = [
    ("CURSORES / WASD", "MOVER"),
    ("ESPACIO", "SALTAR"),
    ("TAB", "CAMBIAR DE PERSONAJE"),
    ("E", "INTERACTUAR / COGER / DEJAR"),
    ("F", "PULSO DE ORBIT"),
    ("C", "COMBINAR / SEPARAR"),
    ("R", "REINICIAR HABITACIÓN"),
    ("ESC", "PAUSA"),
    ("F11", "PANTALLA COMPLETA"),
]


class ControlsScene(Scene):
    """Pantalla de controles."""

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_ESCAPE,
            pygame.K_RETURN,
            pygame.K_SPACE,
            pygame.K_KP_ENTER,
        ):
            self.app.audio.play("menu_select")
            self.app.pop()

    def draw(self, surf: pygame.Surface) -> None:
        draw_backdrop(surf, self.mode, self.t)
        ui = ui_colors(self.mode)
        rect = pygame.Rect(24, 16, LOGICAL_W - 48, LOGICAL_H - 40)
        draw_panel(surf, rect, self.mode)
        FONT.draw(surf, "CONTROLES", (LOGICAL_W // 2, 26), ui["title"], align="center", scale=2)
        y = 52
        for key, action in CONTROL_LINES:
            FONT.draw(surf, key, (150, y), ui["accent"], align="right")
            FONT.draw(surf, action, (162, y), ui["text"])
            y += 12
        mode = self.app.settings.control_mode
        y += 6
        if mode == "room":
            lines = [
                "MODO EJES DE SALA: ↑ ALEJA (ARRIBA-DCHA)",
                "→ ACERCA (ABAJO-DCHA)  ↓ ABAJO-IZDA  ← ARRIBA-IZDA",
            ]
        else:
            lines = ["MODO PANTALLA: CADA TECLA MUEVE EN SU", "DIRECCIÓN DE LA PANTALLA"]
        draw_text_block(surf, lines, self.mode, y, "dim")
        draw_footer(surf, "ESC: VOLVER", self.mode)


STORY = [
    "LA CIUDADELA GEMELA FUNCIONABA GRACIAS A UN",
    "NÚCLEO DE CRISTAL QUE NADIE RECORDABA HABER",
    "CONSTRUIDO. UNA NOCHE SE PARTIÓ EN FRAGMENTOS",
    "Y LAS COMPUERTAS SE CERRARON.",
    "",
    "ORBIT, UN DROIDE QUE FLOTA Y SALTA, Y TREAD,",
    "UN DROIDE DE ORUGAS QUE CARGA CON TODO,",
    "QUEDARON ATRAPADOS EN ALAS DISTINTAS.",
    "",
    "REÚNELOS, RECUPERA AL MENOS 4 FRAGMENTOS",
    "Y LLEVADLOS JUNTOS AL NÚCLEO GEMELO.",
]


class StoryScene(Scene):
    """Breve introducción antes de empezar una partida nueva."""

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key != pygame.K_F11:
            from game.scenes.play import PlayScene

            self.app.audio.play("menu_select")
            save.delete_save()
            self.app.replace(PlayScene(self.app, World.new_game()))

    def draw(self, surf: pygame.Surface) -> None:
        draw_backdrop(surf, self.mode, self.t)
        ui = ui_colors(self.mode)
        shown = min(len(STORY), int(self.t * 3) + 1)
        y = 34
        for line in STORY[:shown]:
            FONT.draw(surf, line, (LOGICAL_W // 2, y), ui["text"], align="center")
            y += 12
        if int(self.t * 2) % 2 == 0:
            draw_footer(surf, "PULSA UNA TECLA PARA EMPEZAR", self.mode)
