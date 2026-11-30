"""Los dos protagonistas, Orbit y Tread, y sus capacidades.

* Orbit: droide esférico. Salta muy alto y dispara el pulso, pero es lento y
  no puede cargar objetos.
* Tread: droide de orugas. Es rápido y transporta cajas, pero salta poco.
* Combinados (Orbit montado sobre Tread): suman capacidades, pero el conjunto
  es más alto y no cabe por los conductos bajos.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from game.config import DT, GRAVITY
from game.core.entities import Body


@dataclass(frozen=True)
class Stats:
    """Parámetros de movimiento y habilidades de un personaje."""

    speed: float  # casillas por segundo
    jump_height: float  # altura máxima del salto en casillas
    can_carry: bool
    can_pulse: bool
    width: float
    height: float

    @property
    def jump_velocity(self) -> float:
        """Velocidad vertical inicial que consigue ``jump_height``.

        Se añade medio paso de gravedad para compensar la integración discreta
        a 60 Hz y que la altura real alcanzada coincida con la teórica.
        """
        return math.sqrt(2 * GRAVITY * self.jump_height) + 0.5 * GRAVITY * DT


ORBIT_STATS = Stats(
    speed=3.2, jump_height=1.7, can_carry=False, can_pulse=True, width=0.6, height=0.85
)
TREAD_STATS = Stats(
    speed=5.0, jump_height=0.7, can_carry=True, can_pulse=False, width=0.7, height=0.6
)
COMBINED_STATS = Stats(
    speed=3.6,
    jump_height=1.7,
    can_carry=True,
    can_pulse=True,
    width=0.7,
    height=TREAD_STATS.height + ORBIT_STATS.height,
)

STATS = {"orbit": ORBIT_STATS, "tread": TREAD_STATS}

# Direcciones a las que puede mirar un personaje (ejes del mundo).
FACINGS = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Character(Body):
    """Un protagonista controlable."""

    kind = "character"
    dynamic = True
    weighty = True

    def __init__(self, name: str) -> None:
        st = STATS[name]
        super().__init__(0.0, 0.0, 0.0, st.width, st.width, st.height, uid=name)
        self.name = name
        self.room_id = ""
        self.facing: tuple[int, int] = (1, 0)
        self.carrying: Body | None = None  # caja transportada (solo Tread)
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.pulse_cd = 0.0
        self.invulnerable = 0.0
        self.attached = False  # True cuando Orbit va montado sobre Tread
        self.walk_time = 0.0  # acumulador para animaciones
        self.moving = False
        # Instantánea de la entrada a la habitación actual (para reiniciar/guardar).
        self.snapshot: dict = {}

    def place_center(self, cx: float, cy: float, z: float) -> None:
        """Coloca el personaje con su centro en planta en (cx, cy) y su base en z."""
        self.x = cx - self.w / 2
        self.y = cy - self.d / 2
        self.z = z
        self.vx = self.vy = self.vz = 0.0

    def take_snapshot(self, combined: bool) -> None:
        """Guarda la posición de entrada en la habitación (punto seguro)."""
        self.snapshot = {
            "room": self.room_id,
            "x": self.cx,
            "y": self.cy,
            "z": self.z,
            "facing": list(self.facing),
            "combined": combined,
        }
