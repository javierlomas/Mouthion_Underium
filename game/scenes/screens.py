"""Pausa, fin de partida y victoria."""

from __future__ import annotations

import pygame

from game import save
from game.config import LOGICAL_H, LOGICAL_W
from game.core.world import World
from game.rendering.font import FONT
from game.rendering.palette import COLOR, MODE_NAMES, MONO, ui_colors
from game.rendering.ui import draw_backdrop, draw_footer, draw_menu, draw_panel, draw_title
from game.scenes.base import MenuScene, Scene


class PauseScene(MenuScene):
    """Menú de pausa superpuesto a la partida."""

    overlay = True

    def __init__(self, app, play) -> None:
        super().__init__(app)
        self.play = play

    def items(self) -> list[str]:
        return [
            "RESUME",
            "RESTART ROOM",
            "CONTROLS",
            f"DISPLAY: {MODE_NAMES[self.mode]}",
            "SAVE & QUIT TO MENU",
        ]

    def activate(self, index: int) -> None:
        from game.scenes.menus import ControlsScene

        if index == 0:
            self.app.pop()
        elif index == 1:
            self.play.pending.add("reset")
            self.app.pop()
        elif index == 2:
            self.app.push(ControlsScene(self.app))
        elif index == 3:
            self.adjust(index, 1)
        elif index == 4:
            if self.play.world.state == "play":
                save.write_save(self.play.world.to_save())
            self.app.reset_to_title()

    def adjust(self, index: int, delta: int) -> None:
        if index == 3:
            new = COLOR if self.mode == MONO else MONO
            self.app.set_display_mode(new, persist=True)
            self.app.audio.play("menu_move")

    def draw(self, surf: pygame.Surface) -> None:
        self.play.draw(surf)
        ui = ui_colors(self.mode)
        rect = pygame.Rect(LOGICAL_W // 2 - 90, 50, 180, 104)
        draw_panel(surf, rect, self.mode)
        FONT.draw(surf, "PAUSA", (LOGICAL_W // 2, 58), ui["title"], align="center")
        draw_menu(surf, self.items(), self.index, self.mode, 76)


class GameOverScene(MenuScene):
    """Sin vidas: continuar desde el último guardado o volver al menú."""

    def items(self) -> list[str]:
        return ["CONTINUE", "MAIN MENU"]

    def disabled(self) -> set[int]:
        return set() if save.has_save() else {0}

    def activate(self, index: int) -> None:
        from game.scenes.play import PlayScene

        if index == 0:
            data = save.read_save()
            if data:
                world = World.from_save(data)
                world.lives = max(world.lives, 3)
                self.app.replace(PlayScene(self.app, world))
                return
        self.app.reset_to_title()

    def cancel(self) -> None:
        self.app.reset_to_title()

    def draw(self, surf: pygame.Surface) -> None:
        draw_backdrop(surf, self.mode, self.t)
        ui = ui_colors(self.mode)
        FONT.draw(surf, "GAME OVER", (LOGICAL_W // 2, 70), ui["title"], align="center", scale=3)
        FONT.draw(
            surf,
            "LOS DROIDES SE HAN QUEDADO SIN BATERÍA",
            (LOGICAL_W // 2, 104),
            ui["text"],
            align="center",
        )
        draw_menu(surf, self.items(), self.index, self.mode, 130, self.disabled())


class VictoryScene(Scene):
    """Pantalla final con estadísticas de la partida."""

    def __init__(self, app, world: World) -> None:
        super().__init__(app)
        self.world = world

    def handle_event(self, event: pygame.event.Event) -> None:
        if (
            event.type == pygame.KEYDOWN
            and event.key
            in (
                pygame.K_RETURN,
                pygame.K_ESCAPE,
                pygame.K_SPACE,
                pygame.K_KP_ENTER,
            )
            and self.t > 1.0
        ):
            self.app.reset_to_title()

    def draw(self, surf: pygame.Surface) -> None:
        draw_backdrop(surf, self.mode, self.t)
        draw_title(surf, self.mode, self.t, y=24)
        ui = ui_colors(self.mode)
        w = self.world
        minutes, seconds = divmod(int(w.play_time), 60)
        lines = [
            "¡NÚCLEO GEMELO REACTIVADO!",
            "",
            "ORBIT Y TREAD HAN DEVUELTO LA LUZ A LA CIUDADELA.",
            "",
            f"TIEMPO: {minutes:02d}:{seconds:02d}",
            f"FRAGMENTOS: {w.shards}/{w.total_shards}",
            f"SALAS VISITADAS: {len(w.visited)}",
            f"VIDAS PERDIDAS: {w.deaths}",
        ]
        rect = pygame.Rect(30, 64, LOGICAL_W - 60, 120)
        draw_panel(surf, rect, self.mode)
        y = 74
        for i, line in enumerate(lines):
            col = ui["title"] if i == 0 else ui["text"]
            FONT.draw(surf, line, (LOGICAL_W // 2, y), col, align="center")
            y += 12
        if self.t > 1.0 and int(self.t * 2) % 2 == 0:
            draw_footer(surf, "PULSA ENTER PARA VOLVER AL MENÚ", self.mode)
        _ = LOGICAL_H
