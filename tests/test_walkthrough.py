"""Recorrido completo automático: demuestra que el juego se puede terminar.

Un "piloto" juega la partida desde el inicio hasta la victoria usando solo las
mismas acciones que un jugador (mover, saltar, interactuar, pulso, combinar,
cambiar de personaje). Si un cambio de diseño rompe algún puzle, este test falla
indicando en qué sala y posición se atascó el piloto.
"""

from helpers import Pilot

from game.core.entities import Enemy, Platform
from game.core.world import World


def enemies(world):
    return [e for e in world.room.entities if isinstance(e, Enemy)]


def platforms(world):
    return [e for e in world.room.entities if isinstance(e, Platform)]


def orbit_path(p: Pilot) -> None:
    w = p.w
    # R01: saltar el muro de 1.0 y el foso de una casilla.
    p.goto(3.5, 3.5)
    p.hop(1, 0, frames=30)
    assert w.controlled.z == 1.0
    p.goto(5.5, 3.5)
    p.hop(1, 0, frames=40)
    p.walk_until_room(1, 0, "r03")

    # R03: palanca sobre el bloque y receptor que levanta el escalón del fragmento.
    p.goto(2.6, 0.8)
    p.hop(1, 0, frames=25)
    p.goto(3.6, 1.5)
    p.press("interact")
    assert w.room.signals.get("l1") or any(
        getattr(e, "on", False) for e in w.room.entities if e.kind == "lever"
    )
    p.goto(6.5, 2.6)
    p.face(0, -1)
    p.press("pulse")
    p.wait(0.6)
    p.goto(4.6, 6.5)
    p.hop(1, 0, frames=20)
    p.hop(1, 0, frames=20)
    assert w.shards == 1, "fragmento de r03"
    p.goto(7.5, 6.5)
    p.goto(7.5, 3.5)
    p.walk_until_room(1, 0, "r05")

    # R05: congelar al centinela junto al saliente y usarlo de escalón.
    p.goto(1.0, 2.5)
    p.goto(7.0, 2.5)
    p.face(0, 1)
    for _ in range(5):
        e = enemies(w)[0]
        p.wait_until(lambda e=e: abs(e.cx - 7.0) < 0.15, what="centinela en posición")
        p.press("pulse")
        p.wait(0.3)
        if e.frozen > 0:
            break
    assert enemies(w)[0].frozen > 0
    p.goto(7.0, 3.6)
    p.hop(0, 1, frames=30)
    assert w.controlled.ground is enemies(w)[0]
    p.hop(0, 1, frames=30)
    assert w.controlled.z == 2.0
    p.goto(7.5, 6.5)
    p.walk_until_room(0, 1, "r06")

    # R06: Orbit espera sobre la placa 2.
    p.goto(7.5, 1.5)
    p.goto(6.5, 6.5)


def tread_path(p: Pilot) -> None:
    w = p.w
    # R02: llevar la caja a la placa y cruzar las baldosas eléctricas.
    p.goto(4.5, 1.5)
    p.press("interact")
    assert w.controlled.carrying is not None
    p.goto(2.5, 1.5)
    p.press("interact")
    p.goto(6.5, 2.5)
    p.goto(6.5, 4.4)
    room = w.room
    p.wait_until(lambda: 0.9 <= room.time % 1.6 <= 0.95, what="baldosas apagadas")
    p.goto(6.5, 6.5)
    p.walk_until_room(1, 0, "r04")

    # R04: escalera de dos cajas para subir al saliente de 1.5.
    p.goto(2.5, 5.5)
    p.press("interact")
    p.goto(4.5, 3.5)
    p.press("interact")
    p.goto(3.5, 3.5)
    p.goto(2.5, 1.5)
    p.press("interact")
    assert w.controlled.carrying is not None
    p.goto(3.5, 3.5)
    p.hop(1, 0, frames=20)
    assert w.controlled.z == 0.5
    p.press("interact")
    assert w.controlled.z == 1.0
    p.hop(1, 0, frames=30)
    assert w.controlled.z == 1.5
    p.goto(6.5, 4.5)
    assert w.shards == 2, "fragmento de r04"
    p.goto(7.5, 3.5)
    p.walk_until_room(1, 0, "r06")

    # R06: Tread pisa la placa 1; con Orbit en la 2 se abre la compuerta.
    p.goto(3.5, 3.5)
    p.goto(3.5, 6.5)
    p.wait(0.6)
    assert w.met


def combined_path(p: Pilot) -> None:
    w = p.w
    # R06: combinarse y salir por la compuerta (queda abierta para siempre).
    p.goto(5.6, 6.5)
    p.press("combine")
    assert w.combined
    p.goto(7.5, 4.5)
    p.walk_until_room(1, 0, "r07")

    # R07: unidos saltan alto y cargan: bajar la caja del saliente a la placa.
    p.goto(2.6, 2.6)
    p.hop(0, -1, frames=25)
    assert w.controlled.z == 1.5
    p.goto(2.5, 0.5)
    assert w.shards == 3, "fragmento de r07"
    p.goto(2.5, 1.5)
    p.press("interact")
    assert w.controlled.carrying is not None
    p.goto(2.5, 3.0)
    p.goto(4.5, 5.5)
    p.press("interact")
    p.goto(6.5, 5.5)
    p.goto(6.5, 6.9)
    p.walk_until_room(0, 1, "r08")

    # R08: caja A como escalón hacia el fragmento alto; luego dos cajas, dos placas.
    p.goto(6.5, 2.5)
    p.press("interact")
    p.goto(6.5, 7.5)
    p.press("interact")
    assert w.controlled.z == 0.5
    p.hop(1, 0, frames=25)
    assert w.shards == 4, "fragmento de r08"
    p.goto(6.5, 7.5)
    p.press("interact")
    assert w.controlled.carrying is not None
    p.goto(5.5, 5.5)
    p.press("interact")
    p.goto(4.4, 4.4)
    p.goto(1.5, 2.6)
    p.hop(0, -1, frames=25)
    p.press("interact")
    assert w.controlled.carrying is not None
    p.goto(1.5, 2.6)
    p.goto(2.5, 4.5)
    p.press("interact")
    p.goto(1.5, 6.5)
    p.goto(0.6, 6.5)
    p.walk_until_room(-1, 0, "r09")

    # R09: separarse; Tread sujeta la placa y Orbit cruza el conducto bajo.
    p.goto(5.5, 6.5)
    p.press("combine")
    assert not w.combined and w.active == "orbit"
    p.goto(3.5, 5.5)
    p.goto(2.5, 5.0)
    p.goto(2.5, 3.5)
    p.goto(5.5, 3.5)
    p.goto(5.5, 1.5)
    p.goto(2.4, 0.5)
    p.press("interact")
    p.press("switch")
    assert w.active == "tread"
    p.goto(8.5, 5.5)
    p.goto(8.5, 1.5)
    p.goto(3.3, 0.5)
    p.press("combine")
    assert w.combined
    p.goto(0.6, 1.5)
    p.walk_until_room(-1, 0, "r10")

    # R10: plataformas móviles sobre el abismo.
    m1, m2 = sorted(platforms(w), key=lambda pl: -pl.x)
    p.goto(8.5, 2.5)
    p.wait_until(lambda: abs(m1.y - 3.0) < 0.01 and m1.wait_t > 0.4, what="M1 en el muelle")
    p.goto(8.5, 3.5, tol=0.1)
    p.wait_until(lambda: abs(m1.y - 6.0) < 0.01, what="M1 al otro lado")
    p.goto(8.5, 7.5, tol=0.1)
    p.wait_until(lambda: abs(m2.x - 6.0) < 0.01 and m2.wait_t > 0.4, what="M2 en el muelle")
    p.goto(6.5, 7.5, tol=0.1)
    p.wait_until(lambda: abs(m2.x - 3.0) < 0.01, what="M2 al otro lado")
    p.goto(2.0, 7.5, tol=0.1)
    p.goto(1.5, 7.5)
    p.walk_until_room(0, 1, "r11")

    # R11: palanca, receptor con temporizador (puente) y receptor tras el centinela.
    p.goto(3.4, 0.6)
    p.press("interact")
    p.goto(6.5, 1.5)
    p.face(1, 0)
    p.press("pulse")
    p.wait(0.4)
    p.goto(2.5, 2.5)
    p.goto(2.5, 7.5)
    p.face(0, 1)
    sentry = enemies(w)[0]
    for _ in range(5):
        p.wait_until(lambda: abs(sentry.cx - 2.5) < 0.15, what="centinela frente a nosotros")
        p.press("pulse")
        p.wait(0.3)
        if sentry.frozen > 0:
            break
    assert sentry.frozen > 0
    p.goto(3.6, 9.5)
    p.face(-1, 0)
    p.press("pulse")
    p.wait(0.6)
    p.goto(7.5, 9.5)
    p.goto(7.5, 8.5)
    p.walk_until_room(1, 0, "r12")

    # R12: esquivar a los guardianes y subir unidos al núcleo.
    p.goto(4.5, 7.5)

    def clear():
        return all(not (e.y > 5.5 and 2.0 < e.cx < 7.0) for e in enemies(w))

    p.wait_until(clear, what="hueco entre guardianes")
    p.hop(0, -1, frames=20)
    assert w.controlled.z == 1.0
    for _ in range(240):
        if w.state == "victory":
            break
        ch = w.controlled
        dx, dy = 4.5 - ch.cx, 4.5 - ch.cy
        p.tick((max(-1.0, min(1.0, dx * 3)), max(-1.0, min(1.0, dy * 3))))
    assert w.state == "victory"


def test_full_walkthrough_reaches_victory():
    world = World.new_game()
    p = Pilot(world)
    assert world.active == "orbit"
    orbit_path(p)
    p.press("switch")
    assert world.active == "tread" and world.controlled.room_id == "r02"
    tread_path(p)
    combined_path(p)
    assert world.state == "victory"
    assert world.deaths == 0
    assert world.shards >= world.shards_required
    assert len(world.visited) >= 12
