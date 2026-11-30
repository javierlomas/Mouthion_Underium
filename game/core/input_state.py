"""Estado de entrada abstracto, independiente del teclado.

La escena de juego traduce las teclas a un ``InputState``; los tests y el
recorrido automático construyen ``InputState`` a mano. Así la lógica del
mundo nunca depende de pygame.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Acciones de un solo pulso (se activan al pulsar, no al mantener).
ACTIONS = ("jump", "switch", "interact", "pulse", "combine", "reset")


@dataclass
class InputState:
    """Movimiento deseado en ejes del mundo y acciones pulsadas en este paso."""

    move: tuple[float, float] = (0.0, 0.0)
    pressed: set[str] = field(default_factory=set)

    def has(self, action: str) -> bool:
        return action in self.pressed
