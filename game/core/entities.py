"""Entidades del mundo: cajas, puertas, interruptores, enemigos, objetos...

Cada entidad es un ``Body`` (una caja con velocidad). Las clases solo guardan
estado y reglas sencillas; el movimiento con colisiones vive en ``physics.py``
y la lógica que las relaciona entre sí vive en ``room.py`` y ``world.py``.
"""

from __future__ import annotations

from collections.abc import Callable

from game.config import FREEZE_TIME
from game.core.geometry import Box


class Body(Box):
    """Cuerpo físico genérico."""

    kind = "body"
    solid = True  # bloquea el movimiento de los demás
    dynamic = False  # le afecta la gravedad
    carryable = False  # Tread puede cogerlo
    weighty = False  # pulsa placas de presión

    def __init__(self, x: float, y: float, z: float, w: float, d: float, h: float, uid: str = ""):
        super().__init__(x, y, z, w, d, h)
        self.uid = uid
        self.vx = 0.0
        self.vy = 0.0
        self.vz = 0.0
        self.on_ground = False
        self.ground: Body | None = None  # cuerpo sobre el que se apoya (None = suelo fijo)
        self.removed = False

    def is_solid(self) -> bool:
        return self.solid and not self.removed


class Crate(Body):
    """Caja transportable. Sirve de escalón y de peso para las placas."""

    kind = "crate"
    dynamic = True
    carryable = True
    weighty = True
    SIZE = 0.8
    HEIGHT = 0.5

    def __init__(self, x: float, y: float, z: float, uid: str = ""):
        super().__init__(x, y, z, self.SIZE, self.SIZE, self.HEIGHT, uid)


class Gate(Body):
    """Barrera que sube o baja según unas condiciones (señales de interruptores).

    ``mode == "open"``: se abre (baja) cuando se cumplen las condiciones.
    ``mode == "close"``: aparece (es sólida) cuando se cumplen; sirve para puentes.
    ``latch``: una vez abierta ya no vuelve a cerrarse.
    """

    kind = "gate"

    def __init__(self, x, y, z, full_h, requires, mode="open", latch=False, style="bars", uid=""):
        super().__init__(x, y, z, 1.0, 1.0, full_h, uid)
        self.full_h = full_h
        self.requires: list[str] = list(requires)
        self.mode = mode
        self.latch = latch
        self.style = style
        self.opened_once = False
        self.moving = False
        # Una barrera "close" empieza bajada (no existe hasta que se activa).
        if mode == "close":
            self.h = 0.0

    def is_solid(self) -> bool:
        return self.h > 0.02 and not self.removed


class Plate(Body):
    """Placa de presión: emite su señal mientras algo pesado está encima."""

    kind = "plate"
    solid = False

    def __init__(self, x, y, z, signal: str, uid=""):
        super().__init__(x + 0.1, y + 0.1, z, 0.8, 0.8, 0.1, uid)
        self.signal = signal
        self.pressed = False


class Lever(Body):
    """Palanca: se acciona con la tecla de interactuar y alterna su señal."""

    kind = "lever"

    def __init__(self, x, y, z, signal: str, uid=""):
        super().__init__(x + 0.25, y + 0.25, z, 0.5, 0.5, 0.6, uid)
        self.signal = signal
        self.on = False


class Receptor(Body):
    """Receptor de pulso: se activa cuando le alcanza el pulso de Orbit.

    Con ``timer == 0`` alterna encendido/apagado en cada impacto; con ``timer > 0``
    queda encendido solo durante esos segundos.
    """

    kind = "receptor"

    def __init__(self, x, y, z, signal: str, timer: float = 0.0, uid=""):
        super().__init__(x, y, z, 1.0, 1.0, 1.0, uid)
        self.signal = signal
        self.timer = timer
        self.remaining = 0.0
        self.on = False

    def hit(self) -> None:
        if self.timer > 0:
            self.on = True
            self.remaining = self.timer
        else:
            self.on = not self.on


class Enemy(Body):
    """Enemigo. ``ai`` puede ser ``patrol`` (sigue una ruta) o ``chaser`` (persigue)."""

    kind = "enemy"
    dynamic = True
    weighty = True

    def __init__(self, x, y, z, ai: str, path, speed: float, loop: bool, size: float, uid=""):
        super().__init__(x, y, z, size, size, size, uid)
        self.ai = ai
        self.path: list[tuple[float, float]] = list(path)
        self.speed = speed
        self.loop = loop
        self.target = 1 if len(self.path) > 1 else 0
        self.step = 1
        self.frozen = 0.0
        self.home = (x, y)

    def freeze(self) -> None:
        self.frozen = FREEZE_TIME
        self.vx = 0.0
        self.vy = 0.0


class Platform(Body):
    """Plataforma móvil que recorre una ruta y transporta lo que tiene encima."""

    kind = "platform"
    THICK = 0.25

    def __init__(self, path, speed: float, wait: float, uid=""):
        x, y, top = path[0]
        super().__init__(x, y, top - self.THICK, 1.0, 1.0, self.THICK, uid)
        # La ruta guarda posiciones de la esquina mínima de la caja.
        self.path = [(px, py, pz - self.THICK) for px, py, pz in path]
        self.speed = speed
        self.wait = wait
        self.wait_t = wait
        self.index = 0
        self.step = 1


class Pickup(Body):
    """Objeto que se recoge al tocarlo: ``shard`` (fragmento) o ``battery`` (vida)."""

    kind = "pickup"
    solid = False

    def __init__(self, x, y, z, item: str, uid=""):
        super().__init__(x + 0.25, y + 0.25, z, 0.5, 0.5, 0.6, uid)
        self.item = item


class Zapper(Body):
    """Baldosa eléctrica que se enciende y apaga cíclicamente. Mata al pisarla encendida."""

    kind = "zapper"
    solid = False

    def __init__(self, x, y, z, period: float, on_time: float, phase: float, uid=""):
        super().__init__(x, y, z, 1.0, 1.0, 0.05, uid)
        self.period = period
        self.on_time = on_time
        self.phase = phase
        self.on = False
        self.warning = False

    def update_state(self, t: float) -> None:
        local = (t + self.phase) % self.period
        self.on = local < self.on_time
        self.warning = (not self.on) and local > self.period - 0.45


class Core(Body):
    """Núcleo final: plataforma de victoria."""

    kind = "core"
    solid = False

    def __init__(self, x, y, z, uid=""):
        super().__init__(x + 0.1, y + 0.1, z, 0.8, 0.8, 0.1, uid)


class Pulse(Body):
    """Proyectil del pulso de Orbit: congela enemigos y activa receptores."""

    kind = "pulse"
    solid = False
    SIZE = 0.25

    def __init__(self, x, y, z, direction: tuple[int, int]):
        s = self.SIZE
        super().__init__(x - s / 2, y - s / 2, z, s, s, s, "pulse")
        self.direction = direction
        self.traveled = 0.0


def _centered(cell: float, size: float) -> float:
    """Coordenada mínima para centrar un objeto de tamaño ``size`` en una casilla."""
    return cell + (1.0 - size) / 2


def make_entity(spec: dict, uid: str, cell_top: Callable[[int, int], float]) -> Body:
    """Crea una entidad a partir de su descripción JSON.

    ``x`` e ``y`` son casillas enteras. Si no se indica ``z``, el objeto se
    coloca sobre la columna de esa casilla (``cell_top``).
    """
    kind = spec["type"]
    cx, cy = int(spec["x"]), int(spec["y"])
    z = float(spec.get("z", cell_top(cx, cy)))
    if kind == "crate":
        return Crate(_centered(cx, Crate.SIZE), _centered(cy, Crate.SIZE), z, uid)
    if kind == "gate":
        return Gate(
            cx,
            cy,
            z,
            float(spec.get("h", 1.5)),
            spec.get("requires", []),
            spec.get("mode", "open"),
            bool(spec.get("latch", False)),
            spec.get("style", "bars"),
            uid,
        )
    if kind == "plate":
        return Plate(cx, cy, z, spec["id"], uid)
    if kind == "lever":
        return Lever(cx, cy, z, spec["id"], uid)
    if kind == "receptor":
        return Receptor(cx, cy, z, spec["id"], float(spec.get("timer", 0.0)), uid)
    if kind == "enemy":
        ai = spec.get("ai", "patrol")
        size = 0.8 if ai == "patrol" else 0.6
        path = [(_centered(p[0], size), _centered(p[1], size)) for p in spec.get("path", [])]
        if not path:
            path = [(_centered(cx, size), _centered(cy, size))]
        start = path[0]
        return Enemy(
            start[0],
            start[1],
            z,
            ai,
            path,
            float(spec.get("speed", 1.5)),
            bool(spec.get("loop", False)),
            size,
            uid,
        )
    if kind == "platform":
        pts = []
        for p in spec["path"]:
            pz = float(p[2]) if len(p) > 2 else 0.0
            pts.append((float(p[0]), float(p[1]), pz))
        return Platform(pts, float(spec.get("speed", 1.2)), float(spec.get("wait", 0.6)), uid)
    if kind in ("shard", "battery"):
        return Pickup(cx, cy, z, kind, uid)
    if kind == "zapper":
        return Zapper(
            cx,
            cy,
            z,
            float(spec.get("period", 2.0)),
            float(spec.get("on", 1.0)),
            float(spec.get("phase", 0.0)),
            uid,
        )
    if kind == "core":
        return Core(cx, cy, z, uid)
    raise ValueError(f"Tipo de entidad desconocido: {kind}")
