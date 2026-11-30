"""Estado global de la partida y reglas que relacionan personajes y habitaciones.

``World`` es el "modelo" del juego: no sabe nada de pantallas ni teclados.
Cada paso de simulación recibe un ``InputState`` y produce eventos
(``self.events``) que la escena de juego convierte en sonidos y mensajes.
"""

from __future__ import annotations

import math

from game.config import (
    ACCEL,
    COYOTE_TIME,
    DEATH_DELAY,
    DEATH_Z,
    DOOR_ASSIST,
    INTERACT_REACH,
    INVULNERABLE_TIME,
    JUMP_BUFFER,
    PULSE_COOLDOWN,
    SHARDS_REQUIRED,
    START_LIVES,
)
from game.core import physics
from game.core.characters import COMBINED_STATS, STATS, Character, Stats
from game.core.entities import Body, Core, Crate, Enemy, Lever, Pickup, Pulse, Zapper
from game.core.geometry import Box
from game.core.input_state import InputState
from game.core.loader import all_room_ids, build_room, game_data, room_data
from game.core.room import OPPOSITE, Room

SAVE_VERSION = 1


class World:
    """Partida en curso."""

    def __init__(self) -> None:
        gd = game_data()
        self.shards_required: int = int(gd.get("shards_required", SHARDS_REQUIRED))
        self.final_room: str = gd.get("final_room", "r12")
        self.lives: int = int(gd.get("lives", START_LIVES))
        self.chars: dict[str, Character] = {
            "orbit": Character("orbit"),
            "tread": Character("tread"),
        }
        self.rooms: dict[str, Room] = {}
        self.active = "orbit"
        self.combined = False
        self.collected: set[str] = set()
        self.visited: set[str] = set()
        self.met = False
        self.play_time = 0.0
        self.deaths = 0
        self.state = "play"  # play | dying | gameover | victory
        self.state_timer = 0.0
        self.events: list[tuple] = []
        self._core_msg_cd = 0.0
        self.total_shards = sum(
            1
            for rid in all_room_ids()
            for e in room_data(rid).get("entities", [])
            if e["type"] == "shard"
        )

    # ------------------------------------------------------------------
    # Creación
    # ------------------------------------------------------------------
    @classmethod
    def new_game(cls) -> World:
        """Partida nueva: cada personaje empieza en su propia habitación."""
        world = cls()
        for name, spec in game_data()["start"].items():
            ch = world.chars[name]
            ch.room_id = spec["room"]
            ch.place_center(float(spec["x"]), float(spec["y"]), float(spec.get("z", 0.0)))
            ch.facing = tuple(spec.get("facing", (1, 0)))
            world.get_room(ch.room_id).actors.append(ch)
            ch.take_snapshot(False)
            world.visited.add(ch.room_id)
        world.active = game_data().get("active", "orbit")
        room = world.room
        world.emit("room_enter", room.id, True)
        return world

    def emit(self, *event) -> None:
        self.events.append(tuple(event))

    def message(self, text: str, seconds: float = 2.5) -> None:
        self.emit("message", text, seconds)

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def get_room(self, room_id: str) -> Room:
        """Devuelve la habitación, cargándola la primera vez que se visita."""
        if room_id not in self.rooms:
            self.rooms[room_id] = build_room(room_id, self.collected | self.carried_uids())
        return self.rooms[room_id]

    def carried_uids(self) -> set[str]:
        return {c.carrying.uid for c in self.chars.values() if c.carrying is not None}

    @property
    def controlled(self) -> Character:
        """Cuerpo que responde al teclado (Tread lleva el conjunto cuando van unidos)."""
        if self.combined:
            return self.chars["tread"]
        return self.chars[self.active]

    @property
    def room(self) -> Room:
        return self.get_room(self.controlled.room_id)

    @property
    def shards(self) -> int:
        return sum(1 for uid in self.collected if ":shard:" in uid)

    def stats_for(self, ch: Character) -> Stats:
        if self.combined and ch.name == "tread":
            return COMBINED_STATS
        return STATS[ch.name]

    # ------------------------------------------------------------------
    # Bucle principal
    # ------------------------------------------------------------------
    def step(self, dt: float, inp: InputState) -> None:
        """Avanza la simulación un paso fijo de ``dt`` segundos."""
        if self.state == "dying":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self._finish_death()
            return
        if self.state != "play":
            return
        self.play_time += dt
        self._core_msg_cd = max(0.0, self._core_msg_cd - dt)

        # Acciones de un solo pulso.
        if inp.has("switch"):
            self.switch_character()
        if inp.has("combine"):
            self.toggle_combine()
        if inp.has("reset"):
            self.reset_room(self.controlled.room_id)
            self.emit("sound", "reset")
            self.message("HABITACIÓN REINICIADA", 1.5)
            return
        if inp.has("interact"):
            self.interact()
        if inp.has("pulse"):
            self.fire_pulse()

        room = self.room
        room.update_platforms(dt)
        ctrl = self.controlled
        for ch in list(room.actors):
            ch.pulse_cd = max(0.0, ch.pulse_cd - dt)
            ch.invulnerable = max(0.0, ch.invulnerable - dt)
            if ch is ctrl:
                self._control(ch, inp, dt, room)
            else:
                self._idle(ch, dt, room)
        room.update_devices(dt, self.shards, self.events)
        self._check_pickups(room)
        self._check_hazards(room)
        if self.state == "play":
            self._check_core(room)
            self._check_transition(ctrl)

    def _control(self, ch: Character, inp: InputState, dt: float, room: Room) -> None:
        """Movimiento del personaje controlado: aceleración, salto y puertas."""
        st = self.stats_for(ch)
        mx, my = inp.move
        mag = math.hypot(mx, my)
        if mag > 1.0:
            mx, my = mx / mag, my / mag
        k = min(1.0, ACCEL * dt)
        ch.vx += (mx * st.speed - ch.vx) * k
        ch.vy += (my * st.speed - ch.vy) * k
        if abs(ch.vx) < 0.01:
            ch.vx = 0.0
        if abs(ch.vy) < 0.01:
            ch.vy = 0.0
        ch.moving = mag > 0.1
        if ch.moving:
            ch.walk_time += dt
            if abs(mx) > abs(my) + 0.01:
                ch.facing = (1 if mx > 0 else -1, 0)
            elif abs(my) > abs(mx) + 0.01:
                ch.facing = (0, 1 if my > 0 else -1)
            elif ch.facing not in ((int(math.copysign(1, mx)), 0), (0, int(math.copysign(1, my)))):
                ch.facing = (int(math.copysign(1, mx)), 0)
            self._door_assist(ch, room, mx, my, st.speed * dt)

        # Salto con "coyote time" y "buffer" para que el control sea agradable.
        if ch.on_ground:
            ch.coyote = COYOTE_TIME
        else:
            ch.coyote -= dt
        if inp.has("jump"):
            ch.jump_buffer = JUMP_BUFFER
        else:
            ch.jump_buffer -= dt
        if ch.jump_buffer > 0 and ch.coyote > 0:
            ch.vz = st.jump_velocity
            ch.coyote = 0.0
            ch.jump_buffer = 0.0
            ch.on_ground = False
            ch.ground = None
            self.emit("sound", "jump")
        physics.step_body(room, ch, dt)

    def _idle(self, ch: Character, dt: float, room: Room) -> None:
        """Un personaje no controlado solo sufre la física (gravedad, plataformas)."""
        ch.vx *= 0.5
        ch.vy *= 0.5
        ch.moving = False
        physics.step_body(room, ch, dt)

    def _door_assist(self, ch: Character, room: Room, mx: float, my: float, maxstep: float) -> None:
        """Si el jugador empuja contra una pared junto a una puerta, lo alinea con el hueco."""
        checks = []
        if mx < -0.3 and ch.x <= 0.2:
            checks.append(("W", "y", ch.cy))
        if mx > 0.3 and room.w - ch.max_x <= 0.2:
            checks.append(("E", "y", ch.cy))
        if my < -0.3 and ch.y <= 0.2:
            checks.append(("N", "x", ch.cx))
        if my > 0.3 and room.d - ch.max_y <= 0.2:
            checks.append(("S", "x", ch.cx))
        for side, axis, along in checks:
            for ex in room.exits:
                if ex.side != side or not (ex.z - 0.3 <= ch.z <= ex.z + 0.6):
                    continue
                diff = ex.at + 0.5 - along
                half = ch.w / 2
                inside = ex.at <= along - half and along + half <= ex.at + 1
                if not inside and abs(diff) < 0.5 + DOOR_ASSIST:
                    delta = math.copysign(min(abs(diff), maxstep), diff)
                    physics.move_horizontal(room, ch, axis, delta)
                    return

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------
    def switch_character(self) -> None:
        """TAB: pasa el control al otro personaje (aunque esté en otra habitación)."""
        if self.combined:
            self.message("ESTÁIS UNIDOS: PULSA C PARA SEPARAROS", 2.0)
            self.emit("sound", "error")
            return
        self.active = "tread" if self.active == "orbit" else "orbit"
        self.emit("sound", "switch_char")
        self.emit("view_change", self.controlled.room_id)

    def toggle_combine(self) -> None:
        """C: combina o separa a los dos personajes."""
        if self.combined:
            self._separate()
        else:
            self._combine()

    def _combine(self) -> None:
        orbit, tread = self.chars["orbit"], self.chars["tread"]
        if orbit.room_id != tread.room_id:
            self.message("ORBIT Y TREAD ESTÁN EN SALAS DISTINTAS", 2.0)
            self.emit("sound", "error")
            return
        room = self.get_room(tread.room_id)
        if orbit.ground is tread:
            base = tread
        elif tread.ground is orbit:
            base = orbit
        elif (
            math.hypot(orbit.cx - tread.cx, orbit.cy - tread.cy) <= 1.0
            and abs(orbit.z - tread.z) <= 0.35
        ):
            base = tread
        else:
            self.message("ACERCAOS MÁS PARA COMBINAROS", 1.8)
            self.emit("sound", "error")
            return
        bx, by, bz = base.cx, base.cy, min(orbit.z, tread.z) if base is tread else base.z
        probe = Box(bx - tread.w / 2, by - tread.d / 2, bz, tread.w, tread.d, COMBINED_STATS.height)
        if not physics.is_free(room, probe, ignore=(orbit, tread)):
            self.message("NO HAY ESPACIO PARA COMBINAROS", 1.8)
            self.emit("sound", "error")
            return
        tread.place_center(bx, by, bz)
        tread.h = COMBINED_STATS.height
        tread.facing = self.controlled.facing
        orbit.attached = True
        if orbit in room.actors:
            room.actors.remove(orbit)
        self.combined = True
        self.emit("sound", "combine")
        self.message("¡UNIDOS!", 1.2)

    def _separate(self) -> None:
        orbit, tread = self.chars["orbit"], self.chars["tread"]
        room = self.get_room(tread.room_id)
        tread.h = STATS["tread"].height
        orbit.room_id = tread.room_id
        orbit.place_center(tread.cx, tread.cy, tread.z + tread.h)
        orbit.facing = tread.facing
        orbit.attached = False
        orbit.on_ground = True
        orbit.ground = tread
        room.actors.append(orbit)
        self.combined = False
        self.active = "orbit"
        # Las instantáneas de entrada pasan a ser individuales.
        if tread.snapshot.get("combined"):
            tread.snapshot["combined"] = False
            orbit.snapshot = dict(tread.snapshot)
            orbit.snapshot["z"] = tread.snapshot["z"] + tread.h
        self.emit("sound", "separate")

    def interact(self) -> None:
        """E: dejar caja, accionar palanca o coger caja (por este orden)."""
        ch = self.controlled
        st = self.stats_for(ch)
        room = self.room
        if st.can_carry and ch.carrying is not None:
            self._drop(ch, room)
            return
        lever = self._nearest(ch, room, Lever, INTERACT_REACH + 0.1)
        if lever is not None:
            lever.on = not lever.on
            self.emit("sound", "switch")
            return
        crate = self._carry_target(ch, room)
        if crate is None:
            self.emit("sound", "error")
            return
        if not st.can_carry:
            self.message("ORBIT NO PUEDE CARGAR: ES COSA DE TREAD", 2.0)
            self.emit("sound", "error")
            return
        if any(b.ground is crate and b is not ch for b in list(room.entities) + room.actors):
            self.message("HAY ALGO ENCIMA DE LA CAJA", 1.5)
            self.emit("sound", "error")
            return
        room.entities.remove(crate)
        ch.carrying = crate
        if ch.ground is crate:
            ch.ground = None
            ch.on_ground = False
        self.emit("sound", "pick")

    def _nearest(self, ch: Character, room: Room, cls: type, reach: float) -> Body | None:
        best, best_d = None, reach
        for e in room.entities:
            if not isinstance(e, cls):
                continue
            dist = math.hypot(e.cx - ch.cx, e.cy - ch.cy)
            if dist <= best_d and e.z - 0.4 <= ch.z + 0.1 and ch.z <= e.max_z + 0.4:
                best, best_d = e, dist
        return best

    def _carry_target(self, ch: Character, room: Room) -> Body | None:
        if ch.ground is not None and getattr(ch.ground, "carryable", False):
            return ch.ground
        best, best_d = None, ch.w / 2 + Crate.SIZE / 2 + 0.35
        for e in room.entities:
            if not e.carryable:
                continue
            dist = math.hypot(e.cx - ch.cx, e.cy - ch.cy)
            if dist <= best_d and abs(e.z - ch.z) <= 0.35:
                best, best_d = e, dist
        return best

    def _drop(self, ch: Character, room: Room) -> None:
        """Deja la caja bajo los pies (el personaje queda encima) o, si no cabe, delante."""
        crate = ch.carrying
        assert crate is not None
        options = [
            (math.floor(ch.cx) + 0.5, math.floor(ch.cy) + 0.5),
            (ch.cx, ch.cy),
        ]
        for px, py in options:
            crate.x, crate.y, crate.z = px - crate.w / 2, py - crate.d / 2, ch.z
            if not physics.is_free(room, crate, ignore=(ch,)):
                continue
            if not crate.overlaps_xy(ch):
                continue
            raised = Box(ch.x, ch.y, ch.z + crate.h, ch.w, ch.d, ch.h)
            if physics.is_free(room, raised, ignore=(ch,)) and not raised.overlaps(crate):
                ch.z += crate.h
                ch.vz = 0.0
                ch.ground = crate
                ch.on_ground = True
                self._place_crate(ch, room, crate)
                return
        fx, fy = ch.facing
        dist = ch.w / 2 + crate.w / 2 + 0.05
        crate.x = ch.cx + fx * dist - crate.w / 2
        crate.y = ch.cy + fy * dist - crate.d / 2
        crate.z = ch.z
        if physics.is_free(room, crate, ignore=()):
            self._place_crate(ch, room, crate)
            return
        self.message("NO HAY SITIO PARA DEJAR LA CAJA", 1.5)
        self.emit("sound", "error")

    def _place_crate(self, ch: Character, room: Room, crate: Body) -> None:
        crate.vx = crate.vy = crate.vz = 0.0
        crate.removed = False
        room.entities.append(crate)
        ch.carrying = None
        self.emit("sound", "drop")

    def fire_pulse(self) -> None:
        """F: dispara el pulso (Orbit, o el conjunto cuando van unidos)."""
        ch = self.controlled
        st = self.stats_for(ch)
        if not st.can_pulse:
            self.message("TREAD NO TIENE PULSO: ES COSA DE ORBIT", 1.8)
            self.emit("sound", "error")
            return
        if ch.pulse_cd > 0:
            return
        fx, fy = ch.facing
        off = ch.w / 2 + 0.2
        z = ch.z + 0.3  # el pulso viaja bajo para alcanzar a cualquier enemigo
        self.room.entities.append(Pulse(ch.cx + fx * off, ch.cy + fy * off, z, (fx, fy)))
        ch.pulse_cd = PULSE_COOLDOWN
        self.emit("sound", "pulse")

    # ------------------------------------------------------------------
    # Comprobaciones tras mover
    # ------------------------------------------------------------------
    def _check_pickups(self, room: Room) -> None:
        for ch in room.actors:
            for e in room.entities:
                if isinstance(e, Pickup) and not e.removed and ch.overlaps(e):
                    e.removed = True
                    self.collected.add(e.uid)
                    if e.item == "shard":
                        self.emit("sound", "shard")
                        self.message(
                            f"FRAGMENTO DEL NÚCLEO {self.shards}/{self.shards_required}", 2.5
                        )
                    else:
                        self.lives += 1
                        self.emit("sound", "life")
                        self.message("¡BATERÍA EXTRA! +1 VIDA", 2.0)
        room.entities = [e for e in room.entities if not e.removed]

    def _check_hazards(self, room: Room) -> None:
        for ch in list(room.actors):
            if ch.z < DEATH_Z:
                self.kill("CAÍDA AL VACÍO")
                return
            if ch.invulnerable > 0:
                continue
            on_floor = ch.on_ground and ch.ground is None and ch.z < 0.05
            if on_floor and room.floor_type(math.floor(ch.cx), math.floor(ch.cy)) == "^":
                self.kill("PINCHOS")
                return
            for e in room.entities:
                if isinstance(e, Zapper):
                    if e.on and on_floor and e.x <= ch.cx < e.max_x and e.y <= ch.cy < e.max_y:
                        self.kill("DESCARGA ELÉCTRICA")
                        return
                elif (
                    isinstance(e, Enemy)
                    and e.frozen <= 0
                    and ch.overlaps_xy(e, margin=0.04)
                    and ch.z < e.max_z - 0.05
                    and e.z < ch.max_z
                ):
                    self.kill("ENEMIGO")
                    return

    def _check_core(self, room: Room) -> None:
        for e in room.entities:
            if not isinstance(e, Core):
                continue
            for ch in room.actors:
                # El centro del personaje debe estar sobre la plataforma del núcleo.
                centered = e.x <= ch.cx <= e.max_x and e.y <= ch.cy <= e.max_y
                if not (ch.on_ground and abs(ch.z - e.z) < 0.1 and centered):
                    continue
                if self.combined and self.shards >= self.shards_required:
                    self.state = "victory"
                    self.emit("sound", "victory")
                    self.emit("victory")
                    return
                if self._core_msg_cd <= 0:
                    self._core_msg_cd = 3.0
                    if self.shards < self.shards_required:
                        self.message(
                            f"EL NÚCLEO NECESITA {self.shards_required} FRAGMENTOS "
                            f"({self.shards}/{self.shards_required})",
                            3.0,
                        )
                    else:
                        self.message("EL NÚCLEO EXIGE A ORBIT Y TREAD UNIDOS", 3.0)
                    self.emit("sound", "error")

    def _check_transition(self, ch: Character) -> None:
        """Si el centro del personaje cruza el borde por una puerta, cambia de sala."""
        room = self.get_room(ch.room_id)
        cx, cy = ch.cx, ch.cy
        if cx < 0:
            side, along = "W", cy
        elif cx > room.w:
            side, along = "E", cy
        elif cy < 0:
            side, along = "N", cx
        elif cy > room.d:
            side, along = "S", cx
        else:
            return
        ex = room.exit_for(side, along)
        if ex is None:
            return
        target = self.get_room(ex.to)
        ax, ay, az, facing = target.arrival(room.id, OPPOSITE[side])
        probe = Box(ax - ch.w / 2, ay - ch.d / 2, az, ch.w, ch.d, ch.h)
        if not physics.is_free(target, probe, ignore=(ch,)):
            # La llegada está bloqueada: la puerta se comporta como una pared.
            if side == "W":
                ch.x = -ch.w / 2 + 0.01
            elif side == "E":
                ch.x = room.w - ch.w / 2 - 0.01
            elif side == "N":
                ch.y = -ch.d / 2 + 0.01
            else:
                ch.y = room.d - ch.d / 2 - 0.01
            self.message("ALGO BLOQUEA EL OTRO LADO DE LA PUERTA", 1.5)
            return
        room.actors.remove(ch)
        target.actors.append(ch)
        ch.room_id = target.id
        ch.place_center(ax, ay, az)
        ch.facing = facing
        ch.on_ground = True
        ch.ground = None
        ch.take_snapshot(self.combined)
        if self.combined:
            orbit = self.chars["orbit"]
            orbit.room_id = target.id
            orbit.snapshot = dict(ch.snapshot)
        first = target.id not in self.visited
        self.visited.add(target.id)
        self.emit("room_enter", target.id, first)
        other = self.chars["tread" if ch.name == "orbit" else "orbit"]
        if not self.combined and not self.met and other.room_id == target.id:
            self.met = True
            self.emit("sound", "reunion")
            self.message("¡ORBIT Y TREAD SE REENCUENTRAN!", 3.0)

    # ------------------------------------------------------------------
    # Muerte y reinicio
    # ------------------------------------------------------------------
    def kill(self, reason: str) -> None:
        if self.state != "play":
            return
        self.state = "dying"
        self.state_timer = DEATH_DELAY
        self.deaths += 1
        self.emit("sound", "death")
        self.emit("death", reason)
        self.message(reason, DEATH_DELAY)

    def _finish_death(self) -> None:
        self.lives -= 1
        if self.lives <= 0:
            self.state = "gameover"
            self.emit("gameover")
            return
        self.state = "play"
        self.reset_room(self.controlled.room_id)
        for ch in self.room.actors:
            ch.invulnerable = INVULNERABLE_TIME

    def reset_room(self, room_id: str) -> None:
        """Vuelve a cargar la habitación y devuelve a sus personajes al punto de entrada."""
        present = [c for c in self.chars.values() if c.room_id == room_id]
        for c in present:
            if c.carrying is not None and c.carrying.uid.startswith(room_id + ":"):
                c.carrying = None
        fresh = build_room(room_id, self.collected | self.carried_uids())
        self.rooms[room_id] = fresh
        restore_combined = len(present) == 2 and all(
            c.snapshot.get("combined") and c.snapshot.get("room") == room_id for c in present
        )
        orbit, tread = self.chars["orbit"], self.chars["tread"]
        if self.combined and not restore_combined and orbit in present:
            self.combined = False
        for c in present:
            snap = c.snapshot
            c.h = STATS[c.name].height
            c.attached = False
            c.place_center(snap["x"], snap["y"], snap["z"])
            c.facing = tuple(snap["facing"])
            c.on_ground = False
            c.ground = None
            c.coyote = c.jump_buffer = 0.0
        if restore_combined:
            self.combined = True
            orbit.attached = True
            tread.h = COMBINED_STATS.height
            fresh.actors = [tread]
        else:
            fresh.actors = list(present)

    # ------------------------------------------------------------------
    # Guardado
    # ------------------------------------------------------------------
    def to_save(self) -> dict:
        """Serializa la partida. Las habitaciones se guardan "frescas": se guardan
        los puntos de entrada de los personajes, los objetos recogidos y el progreso."""
        chars = {}
        for name, c in self.chars.items():
            snap = dict(c.snapshot)
            snap["carry"] = c.carrying.uid if c.carrying is not None else None
            chars[name] = snap
        return {
            "version": SAVE_VERSION,
            "active": self.active,
            "combined": self.combined,
            "lives": self.lives,
            "collected": sorted(self.collected),
            "visited": sorted(self.visited),
            "met": self.met,
            "play_time": round(self.play_time, 2),
            "deaths": self.deaths,
            "chars": chars,
        }

    @classmethod
    def from_save(cls, data: dict) -> World:
        if data.get("version") != SAVE_VERSION:
            raise ValueError("Versión de partida guardada incompatible")
        world = cls()
        world.active = data["active"]
        world.lives = int(data["lives"])
        world.collected = set(data["collected"])
        world.visited = set(data.get("visited", []))
        world.met = bool(data.get("met", False))
        world.play_time = float(data.get("play_time", 0.0))
        world.deaths = int(data.get("deaths", 0))
        for name, snap in data["chars"].items():
            c = world.chars[name]
            carry = snap.get("carry")
            if carry:
                c.carrying = Crate(0.0, 0.0, 0.0, carry)
            c.snapshot = {k: v for k, v in snap.items() if k != "carry"}
            c.room_id = snap["room"]
        combined = bool(data.get("combined"))
        orbit, tread = world.chars["orbit"], world.chars["tread"]
        for c in world.chars.values():
            c.place_center(c.snapshot["x"], c.snapshot["y"], c.snapshot["z"])
            c.facing = tuple(c.snapshot["facing"])
        if combined:
            world.combined = True
            orbit.attached = True
            orbit.room_id = tread.room_id
            tread.h = COMBINED_STATS.height
            world.get_room(tread.room_id).actors.append(tread)
        else:
            for c in world.chars.values():
                world.get_room(c.room_id).actors.append(c)
        world.emit("room_enter", world.controlled.room_id, False)
        return world
