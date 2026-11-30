"""Dibujo de una habitación en perspectiva isométrica.

Capas, de atrás hacia delante:

1. Fondo precalculado: paredes del fondo, baldosas del suelo, pinchos y
   suelos de las puertas (no cambia, se genera una vez por habitación y modo).
2. Decorados planos: placas, baldosas eléctricas y plataforma del núcleo.
3. Objetos con volumen (bloques, cajas, puertas, enemigos, personajes...),
   ordenados por profundidad con una ordenación topológica.
4. Primer plano precalculado: el reborde delantero de la habitación.
5. "Rayos X": silueta tramada del personaje controlado por si queda tapado.
"""

from __future__ import annotations

import heapq
import math

import pygame

from game.config import DOOR_CLEARANCE, LOGICAL_W, PLAY_H
from game.core.entities import (
    Core,
    Crate,
    Enemy,
    Gate,
    Lever,
    Pickup,
    Plate,
    Platform,
    Pulse,
    Receptor,
    Zapper,
)
from game.core.physics import support_height
from game.rendering.assets import Assets
from game.rendering.iso import box_blit_pos, box_screen_rect, project, room_origin
from game.rendering.palette import Look, background_color

GATE_MATERIAL = {"bars": "metal", "block": "metal", "bridge": "platform"}


class Drawable:
    """Objeto con volumen para ordenar por profundidad."""

    __slots__ = ("x0", "y0", "z0", "x1", "y1", "z1", "rect", "blits")

    def __init__(self, x0, y0, z0, x1, y1, z1, rect: pygame.Rect) -> None:
        self.x0, self.y0, self.z0 = x0, y0, z0
        self.x1, self.y1, self.z1 = x1, y1, z1
        self.rect = rect
        self.blits: list[tuple[pygame.Surface, tuple[int, int]]] = []

    def key(self) -> float:
        return (self.x0 + self.x1 + self.y0 + self.y1) / 2 + self.z0 * 0.5


def is_behind(a: Drawable, b: Drawable, eps: float = 1e-3) -> bool:
    """True si ``a`` debe dibujarse antes que ``b``.

    Dos cajas que no se interpenetran siempre están separadas en algún eje;
    la que queda en el lado menor de ese eje está más lejos del espectador.
    """
    if a.x1 <= b.x0 + eps:
        return True
    if b.x1 <= a.x0 + eps:
        return False
    if a.y1 <= b.y0 + eps:
        return True
    if b.y1 <= a.y0 + eps:
        return False
    if a.z1 <= b.z0 + eps:
        return True
    if b.z1 <= a.z0 + eps:
        return False
    return a.key() < b.key()


def depth_sort(items: list[Drawable]) -> list[Drawable]:
    """Ordenación topológica (algoritmo de Kahn) de los objetos que se tapan entre sí."""
    n = len(items)
    after: list[list[int]] = [[] for _ in range(n)]
    indeg = [0] * n
    for i in range(n):
        a = items[i]
        for j in range(i + 1, n):
            b = items[j]
            if not a.rect.colliderect(b.rect):
                continue
            if is_behind(a, b):
                after[i].append(j)
                indeg[j] += 1
            else:
                after[j].append(i)
                indeg[i] += 1
    heap = [(items[i].key(), i) for i in range(n) if indeg[i] == 0]
    heapq.heapify(heap)
    out: list[Drawable] = []
    done = [False] * n
    while len(out) < n:
        if not heap:
            # Ciclo (caso raro): se rompe tomando el más lejano pendiente.
            rest = min((items[i].key(), i) for i in range(n) if not done[i])
            heap.append(rest)
            indeg[rest[1]] = 0
        _, i = heapq.heappop(heap)
        if done[i]:
            continue
        done[i] = True
        out.append(items[i])
        for j in after[i]:
            indeg[j] -= 1
            if indeg[j] <= 0 and not done[j]:
                heapq.heappush(heap, (items[j].key(), j))
    return out


class RoomRenderer:
    """Dibuja la habitación activa con el modo gráfico elegido."""

    def __init__(self, assets: Assets) -> None:
        self.assets = assets
        self._layers: dict[tuple[str, Look], tuple[pygame.Surface, pygame.Surface]] = {}

    def invalidate(self) -> None:
        self._layers.clear()

    # ------------------------------------------------------------------
    # Capas fijas
    # ------------------------------------------------------------------
    def _build_layers(self, room, look: Look, ox: int, oy: int):
        A = self.assets
        bg = pygame.Surface((LOGICAL_W, PLAY_H))
        bg.fill(background_color(look.mode))
        fg = pygame.Surface((LOGICAL_W, PLAY_H), pygame.SRCALPHA)

        def put(surface, x, y, z, w, d, h, style, material):
            img = A.box(w, d, h, style, material, look)
            surface.blit(img, box_blit_pos(ox, oy, x, y, z, d, h))

        wall_top = room.wall_h
        doors = {(ex.side, ex.at): ex for ex in room.exits}
        # Paredes del fondo: esquina, pared oeste (x=0) y pared norte (y=0).
        put(bg, -0.5, -0.5, -0.25, 0.5, 0.5, wall_top + 0.25, "wall", "wall")
        for y in range(room.d):
            ex = doors.get(("W", y))
            if ex is None:
                put(bg, -0.5, y, -0.25, 0.5, 1, wall_top + 0.25, "wall", "wall")
                continue
            if ex.z > 0:
                put(bg, -0.5, y, -0.25, 0.5, 1, ex.z + 0.25, "wall", "wall")
            put(bg, -0.5, y, ex.z - 0.25, 0.5, 1, 0.25, "door", "floor")
            top = ex.z + DOOR_CLEARANCE
            if top < wall_top:
                put(bg, -0.5, y, top, 0.5, 1, wall_top - top, "door", "wall")
        for x in range(room.w):
            ex = doors.get(("N", x))
            if ex is None:
                put(bg, x, -0.5, -0.25, 1, 0.5, wall_top + 0.25, "wall", "wall")
                continue
            if ex.z > 0:
                put(bg, x, -0.5, -0.25, 1, 0.5, ex.z + 0.25, "wall", "wall")
            put(bg, x, -0.5, ex.z - 0.25, 1, 0.5, 0.25, "door", "floor")
            top = ex.z + DOOR_CLEARANCE
            if top < wall_top:
                put(bg, x, -0.5, top, 1, 0.5, wall_top - top, "door", "wall")
        # Suelo, de atrás hacia delante.
        cells = sorted(
            ((x, y) for y in range(room.d) for x in range(room.w)), key=lambda c: c[0] + c[1]
        )
        for x, y in cells:
            ft = room.floor[y][x]
            if ft == "_":
                continue
            style = "floor0" if (x + y) % 2 == 0 else "floor1"
            put(bg, x, y, -0.25, 1, 1, 0.25, style, "floor")
            if ft == "^":
                img = A.spikes(look)
                px, py = project(ox, oy, x, y, 0)
                bg.blit(img, (round(px) - 16, round(py) - 6))
        # Suelos de las puertas delanteras.
        for ex in room.exits:
            if ex.side == "E":
                put(bg, room.w, ex.at, ex.z - 0.25, 0.5, 1, 0.25, "door", "floor")
            elif ex.side == "S":
                put(bg, ex.at, room.d, ex.z - 0.25, 1, 0.5, 0.25, "door", "floor")
        # Reborde delantero (primer plano): bordes sur y este salvo en las puertas.
        rim = 0.25
        for x in range(room.w):
            if ("S", x) not in doors:
                put(fg, x, room.d, -0.25, 1, rim, 0.5, "metal", "wall")
        for y in range(room.d):
            if ("E", y) not in doors:
                put(fg, room.w, y, -0.25, rim, 1, 0.5, "metal", "wall")
        put(fg, room.w, room.d, -0.25, rim, rim, 0.5, "metal", "wall")
        return bg, fg

    def layers(self, room, look: Look):
        key = (room.id, look)
        if key not in self._layers:
            ox, oy = room_origin(room.w, room.d, room.wall_h)
            self._layers[key] = self._build_layers(room, look, ox, oy)
        return self._layers[key]

    # ------------------------------------------------------------------
    # Fotograma
    # ------------------------------------------------------------------
    def draw(self, surf: pygame.Surface, world, room, mode: str, t: float) -> None:
        look = Look(mode, room.theme)
        ox, oy = room_origin(room.w, room.d, room.wall_h)
        bg, fg = self.layers(room, look)
        surf.blit(bg, (0, 0))
        A = self.assets

        # Decorados planos.
        for e in room.entities:
            if isinstance(e, Plate):
                img = A.plate(e.pressed, look)
            elif isinstance(e, Zapper):
                state = "on" if e.on else ("warn" if e.warning and int(t * 12) % 2 else "off")
                img = A.zapper(state, look)
            elif isinstance(e, Core):
                img = A.core_pad(world.shards >= world.shards_required, look)
            else:
                continue
            surf.blit(img, box_blit_pos(ox, oy, e.x, e.y, e.z + 0.01, e.d, 0))

        items: list[Drawable] = []

        def add_box(x, y, z, w, d, h, style, material):
            img = A.box(w, d, h, style, material, look)
            pos = box_blit_pos(ox, oy, x, y, z, d, h)
            it = Drawable(x, y, z, x + w, y + d, z + h, pygame.Rect(pos, img.get_size()))
            it.blits.append((img, pos))
            items.append(it)
            return it

        for b in room.blocks:
            bx = b.box
            add_box(bx.x, bx.y, bx.z, bx.w, bx.d, bx.h, b.style, "block")

        for e in room.entities:
            if isinstance(e, Crate):
                add_box(e.x, e.y, e.z, e.w, e.d, e.h, "crate", "crate")
            elif isinstance(e, Gate):
                if e.h > 0.02:
                    add_box(e.x, e.y, e.z, 1, 1, e.h, e.style, GATE_MATERIAL.get(e.style, "metal"))
            elif isinstance(e, Platform):
                add_box(e.x, e.y, e.z, e.w, e.d, e.h, "platform", "platform")
            elif isinstance(e, Receptor):
                add_box(e.x, e.y, e.z, 1, 1, 1, "receptor1" if e.on else "receptor0", "metal")
            elif isinstance(e, Lever):
                it = add_box(e.x, e.y, e.z, e.w, e.d, 0.25, "metal", "metal")
                handle = A.sprite("lever", "metal", look, flipped=e.on)
                px, py = project(ox, oy, e.cx, e.cy, e.z + 0.25)
                pos = (round(px) - handle.get_width() // 2, round(py) - handle.get_height() + 2)
                it.blits.append((handle, pos))
                it.rect.union_ip(pygame.Rect(pos, handle.get_size()))
                it.z1 = e.z + e.h
            elif isinstance(e, Enemy):
                items.append(self._enemy_item(e, room, look, ox, oy, t))
            elif isinstance(e, Pickup):
                name = "shard" if e.item == "shard" else "battery"
                bob = round(math.sin(t * 3 + e.x) * 2) - 2
                items.append(self._sprite_item(e, A.sprite(name, name, look), ox, oy, bob))
            elif isinstance(e, Pulse):
                items.append(self._sprite_item(e, A.sprite("pulse", "pulse", look), ox, oy, 0))
            elif isinstance(e, Core):
                active = world.shards >= world.shards_required
                crystal = A.sprite("crystal", "core" if active else "frozen", look)
                bob = round(math.sin(t * 2) * 2) - 14
                it = self._sprite_item(e, crystal, ox, oy, bob)
                it.z1 = e.z + 1.4
                items.append(it)

        ctrl = world.controlled
        ghost_src = None
        for ch in room.actors:
            it, main = self._character_item(ch, world, room, look, ox, oy, t)
            items.append(it)
            if ch is ctrl:
                ghost_src = it

        for it in depth_sort(items):
            for img, pos in it.blits:
                surf.blit(img, pos)
        surf.blit(fg, (0, 0))

        # Silueta tramada del personaje controlado (visible aunque algo lo tape).
        if ghost_src is not None:
            for img, pos in ghost_src.blits[1:]:
                surf.blit(A.ghost(img), pos)

    # ------------------------------------------------------------------
    # Ayudantes de objetos con sprite
    # ------------------------------------------------------------------
    @staticmethod
    def _sprite_item(e, img: pygame.Surface, ox, oy, dy: int) -> Drawable:
        """Sprite con la base centrada en la huella de la entidad."""
        px, py = project(ox, oy, e.cx, e.cy, e.z)
        pos = (round(px) - img.get_width() // 2, round(py + e.w * 8) - img.get_height() + dy)
        rect = pygame.Rect(box_screen_rect(ox, oy, e.x, e.y, e.z, e.max_x, e.max_y, e.max_z))
        rect.union_ip(pygame.Rect(pos, img.get_size()))
        it = Drawable(e.x, e.y, e.z, e.max_x, e.max_y, e.max_z, rect)
        it.blits.append((img, pos))
        return it

    def _shadow_blit(self, e, room, look, ox, oy):
        top = support_height(room, e)
        if top is None:
            return None
        img = self.assets.shadow(max(8, round(e.w * 26)), look)
        px, py = project(ox, oy, e.cx, e.cy, top)
        return img, (round(px) - img.get_width() // 2, round(py) - img.get_height() // 2)

    def _enemy_item(self, e: Enemy, room, look, ox, oy, t) -> Drawable:
        frozen = e.frozen > 0 and not (e.frozen < 2.0 and int(t * 8) % 2)
        material = "frozen" if frozen else "enemy"
        if e.ai == "chaser":
            name = "mite2" if (int(t * 8) % 2 and not frozen) else "mite"
        else:
            name = "sentry"
        img = self.assets.sprite(name, material, look, flipped=bool(int(t * 2) % 2) and not frozen)
        it = self._sprite_item(e, img, ox, oy, 0)
        shadow = self._shadow_blit(e, room, look, ox, oy)
        if shadow:
            it.blits.insert(0, shadow)
        return it

    def _character_item(self, ch, world, room, look, ox, oy, t):
        A = self.assets
        frame = int(ch.walk_time * 10) % 2 if ch.moving else 0
        px, py = project(ox, oy, ch.cx, ch.cy, ch.z)
        base_y = round(py + ch.w * 8) - 1
        rect = pygame.Rect(box_screen_rect(ox, oy, ch.x, ch.y, ch.z, ch.max_x, ch.max_y, ch.max_z))
        it = Drawable(ch.x, ch.y, ch.z, ch.max_x, ch.max_y, ch.max_z, rect)
        shadow = self._shadow_blit(ch, room, look, ox, oy)
        it.blits.append(shadow if shadow else (pygame.Surface((1, 1), pygame.SRCALPHA), (0, 0)))
        hidden = (ch.invulnerable > 0 or world.state == "dying") and int(t * 12) % 2 == 0
        top_y = base_y
        if not hidden:
            if world.combined and ch.name == "tread":
                tread = A.character("tread", ch.facing, frame, look)
                pos = (round(px) - tread.get_width() // 2, base_y - tread.get_height())
                it.blits.append((tread, pos))
                orbit = A.character("orbit", ch.facing, 0, look)
                oy2 = pos[1] - orbit.get_height() + 6
                it.blits.append((orbit, (round(px) - orbit.get_width() // 2, oy2)))
                top_y = oy2
            else:
                img = A.character(ch.name, ch.facing, frame, look)
                bob = round(math.sin(t * 5)) if ch.name == "orbit" else 0
                pos = (round(px) - img.get_width() // 2, base_y - img.get_height() + bob)
                it.blits.append((img, pos))
                top_y = pos[1]
        if ch.carrying is not None:
            crate = A.box(0.8, 0.8, 0.5, "crate", "crate", look)
            pos = (round(px) - crate.get_width() // 2, top_y - crate.get_height() + 3)
            it.blits.append((crate, pos))
            it.z1 += 0.5
        for img, pos in it.blits:
            it.rect.union_ip(pygame.Rect(pos, img.get_size()))
        return it, it.blits
