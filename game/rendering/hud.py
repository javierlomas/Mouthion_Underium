"""Marcador inferior (HUD): personajes, vidas, fragmentos y sala actual."""

from __future__ import annotations

import pygame

from game.config import LOGICAL_H, LOGICAL_W, PLAY_H
from game.rendering.assets import Assets
from game.rendering.font import FONT
from game.rendering.palette import MONO, Look, ui_colors


class Hud:
    """Dibuja la franja inferior de 32 píxeles."""

    def __init__(self, assets: Assets) -> None:
        self.assets = assets

    def draw(self, surf: pygame.Surface, world, mode: str, t: float) -> None:
        ui = ui_colors(mode)
        look = Look(mode, "teal")
        area = pygame.Rect(0, PLAY_H, LOGICAL_W, LOGICAL_H - PLAY_H)
        surf.fill(ui["panel"], area)
        # Línea superior: continua en color, punteada en mono.
        if mode == MONO:
            for x in range(0, LOGICAL_W, 2):
                surf.set_at((x, PLAY_H), ui["frame"])
        else:
            surf.fill(ui["frame"], (0, PLAY_H, LOGICAL_W, 1))

        combined = world.combined
        orbit, tread = world.chars["orbit"], world.chars["tread"]
        active_o = combined or world.active == "orbit"
        active_t = combined or world.active == "tread"

        # Retratos.
        o_img = self.assets.character("orbit", (0, 1), 0, look)
        t_img = self.assets.character("tread", (1, 0), 0, look)
        surf.blit(o_img, (6, PLAY_H + 7))
        surf.blit(t_img, (LOGICAL_W - 26, PLAY_H + 12))
        self._label(surf, "ORBIT", 26, PLAY_H + 6, active_o, ui, "left")
        self._label(surf, "TREAD", LOGICAL_W - 30, PLAY_H + 6, active_t, ui, "right")
        # Sala en la que está cada uno (útil cuando están separados).
        o_room = world.get_room(orbit.room_id).id.upper()
        t_room = world.get_room(tread.room_id).id.upper()
        FONT.draw(surf, o_room, (26, PLAY_H + 18), ui["dim"])
        FONT.draw(surf, t_room, (LOGICAL_W - 30, PLAY_H + 18), ui["dim"], align="right")
        if tread.carrying is not None:
            crate = self.assets.box(0.8, 0.8, 0.5, "crate", "crate", look)
            surf.blit(crate, (LOGICAL_W - 76, PLAY_H + 9))

        # Centro: nombre de la sala controlada, vidas y fragmentos.
        room = world.room
        FONT.draw(surf, room.name, (LOGICAL_W // 2, PLAY_H + 6), ui["text"], align="center")
        stats = f"♥{world.lives:>2}   ◆{world.shards}/{world.shards_required}"
        if combined:
            stats += "   UNIDOS"
        FONT.draw(surf, stats, (LOGICAL_W // 2, PLAY_H + 18), ui["accent"], align="center")

    @staticmethod
    def _label(surf, text, x, y, active, ui, align):
        if active:
            w = FONT.width(text)
            rx = x - 1 if align == "left" else x - w - 1
            surf.fill(ui["hi_bg"], (rx, y - 1, w + 2, 9))
            FONT.draw(surf, text, (x, y), ui["hi_text"], align=align)
        else:
            FONT.draw(surf, text, (x, y), ui["dim"], align=align)
