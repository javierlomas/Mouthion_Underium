"""Escena de juego: une teclado, simulación (World), dibujo, sonido y guardado."""

from __future__ import annotations

import math

import pygame

from game import save
from game.config import DT, LOGICAL_W, PLAY_H
from game.core.input_state import InputState
from game.core.world import World
from game.rendering.font import FONT
from game.rendering.palette import MONO, background_color, ui_colors
from game.rendering.ui import draw_panel
from game.scenes.base import Scene

# Teclas de acción de un solo pulso.
ACTION_KEYS = {
    pygame.K_SPACE: "jump",
    pygame.K_TAB: "switch",
    pygame.K_e: "interact",
    pygame.K_f: "pulse",
    pygame.K_c: "combine",
    pygame.K_r: "reset",
}

# Dirección de cada tecla en los dos esquemas de control.
ROOM_DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
SCREEN_DIRS = {"up": (-1, -1), "down": (1, 1), "left": (-1, 1), "right": (1, -1)}
KEYS = {
    "up": (pygame.K_UP, pygame.K_w),
    "down": (pygame.K_DOWN, pygame.K_s),
    "left": (pygame.K_LEFT, pygame.K_a),
    "right": (pygame.K_RIGHT, pygame.K_d),
}


def move_vector(held: dict[str, bool], control_mode: str) -> tuple[float, float]:
    """Convierte las direcciones pulsadas en un vector de movimiento del mundo."""
    dirs = ROOM_DIRS if control_mode == "room" else SCREEN_DIRS
    mx = my = 0.0
    for name, on in held.items():
        if on:
            dx, dy = dirs[name]
            mx += dx
            my += dy
    mag = math.hypot(mx, my)
    if mag > 0:
        mx, my = mx / mag, my / mag
    return mx, my


class PlayScene(Scene):
    """La partida en marcha."""

    def __init__(self, app, world: World) -> None:
        super().__init__(app)
        self.world = world
        self.acc = 0.0
        self.pending: set[str] = set()
        self.message: tuple[str, float] | None = None
        self.banner: tuple[str, str, float] | None = None
        self.wipe = 0.0
        self.saved_flash = 0.0
        self.end_timer = -1.0
        self.end_kind = ""
        self._consume_events()

    # ------------------------------------------------------------------
    # Entrada
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE and self.world.state in ("play", "dying"):
            from game.scenes.screens import PauseScene

            self.app.audio.play("menu_select")
            self.app.push(PauseScene(self.app, self))
            return
        action = ACTION_KEYS.get(event.key)
        if action:
            self.pending.add(action)

    def _held(self) -> dict[str, bool]:
        pressed = pygame.key.get_pressed()
        return {name: any(pressed[k] for k in keys) for name, keys in KEYS.items()}

    # ------------------------------------------------------------------
    # Simulación
    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        super().update(dt)
        self.acc += min(dt, 0.1)
        move = move_vector(self._held(), self.app.settings.control_mode)
        while self.acc >= DT:
            inp = InputState(move, self.pending)
            self.pending = set()
            self.world.step(DT, inp)
            self.acc -= DT
            self._consume_events()
        if self.message:
            text, left = self.message
            self.message = (text, left - dt) if left - dt > 0 else None
        if self.banner:
            name, hint, left = self.banner
            self.banner = (name, hint, left - dt) if left - dt > 0 else None
        self.wipe = max(0.0, self.wipe - dt)
        self.saved_flash = max(0.0, self.saved_flash - dt)
        if self.end_timer > 0:
            self.end_timer -= dt
            if self.end_timer <= 0:
                self._finish()

    def _consume_events(self) -> None:
        w = self.world
        for ev in w.events:
            kind = ev[0]
            if kind == "sound":
                self.app.audio.play(ev[1])
            elif kind == "message":
                self.message = (ev[1], ev[2])
            elif kind == "room_enter":
                room = w.get_room(ev[1])
                self.banner = (room.name, room.hint if ev[2] else "", 3.5 if ev[2] else 1.8)
                self.wipe = 0.25
                self.app.audio.play("room")
                if w.state == "play":
                    save.write_save(w.to_save())
                    self.saved_flash = 1.2
            elif kind == "view_change":
                self.wipe = 0.25
                room = w.get_room(ev[1])
                self.banner = (room.name, "", 1.5)
            elif kind == "gameover":
                self.end_timer, self.end_kind = 1.0, "gameover"
            elif kind == "victory":
                self.end_timer, self.end_kind = 2.5, "victory"
        w.events.clear()

    def _finish(self) -> None:
        from game.scenes.screens import GameOverScene, VictoryScene

        if self.end_kind == "victory":
            save.delete_save()
            self.app.replace(VictoryScene(self.app, self.world))
        else:
            self.app.replace(GameOverScene(self.app))

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        mode = self.mode
        ui = ui_colors(mode)
        surf.fill(background_color(mode))
        world = self.world
        self.app.renderer.draw(surf, world, world.room, mode, self.t)
        self.app.hud.draw(surf, world, mode, self.t)

        if self.banner:
            name, hint, _ = self.banner
            lines = [name] + ([hint] if hint else [])
            width = max(FONT.width(s) for s in lines) + 16
            rect = pygame.Rect((LOGICAL_W - width) // 2, 4, width, 8 + 10 * len(lines))
            draw_panel(surf, rect, mode)
            FONT.draw(surf, name, (LOGICAL_W // 2, 8), ui["title"], align="center")
            if hint:
                FONT.draw(surf, hint, (LOGICAL_W // 2, 18), ui["text"], align="center")
        if self.message:
            text = self.message[0]
            width = FONT.width(text) + 12
            rect = pygame.Rect((LOGICAL_W - width) // 2, PLAY_H - 20, width, 14)
            draw_panel(surf, rect, mode)
            FONT.draw(surf, text, (LOGICAL_W // 2, PLAY_H - 16), ui["accent"], align="center")
        if self.saved_flash > 0 and int(self.saved_flash * 6) % 2:
            FONT.draw(surf, "GUARDADO", (LOGICAL_W - 6, 6), ui["dim"], align="right")
        if world.state == "dying":
            self._draw_static(surf, mode)
        if self.end_kind == "victory" and self.end_timer > 0:
            self._draw_flash(surf, mode)
        if self.wipe > 0:
            # Persianas que se abren al cambiar de sala.
            k = self.wipe / 0.25
            band = 8
            for y in range(0, PLAY_H, band):
                surf.fill(background_color(mode), (0, y, LOGICAL_W, int(band * k)))

    def _draw_static(self, surf: pygame.Surface, mode: str) -> None:
        """Interferencias en pantalla durante la muerte."""
        col = ui_colors(mode)["text"] if mode == MONO else (255, 255, 255)
        seed = int(self.t * 30)
        for i in range(10):
            y = (seed * 37 + i * 53) % PLAY_H
            surf.fill(col, (0, y, LOGICAL_W, 1))

    def _draw_flash(self, surf: pygame.Surface, mode: str) -> None:
        if int(self.t * 10) % 2:
            col = ui_colors(mode)["accent"]
            pygame.draw.rect(surf, col, (0, 0, LOGICAL_W, PLAY_H), 3)
