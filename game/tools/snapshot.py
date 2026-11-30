"""Genera capturas PNG de las habitaciones sin abrir ventana.

Uso::

    python -m game.tools.snapshot [carpeta_salida] [--scale N]

Crea ``<sala>_mono.png`` y ``<sala>_color.png`` para cada habitación. Muy útil
para revisar el diseño de niveles y los dos modos gráficos.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def render_room_images(out_dir: Path, scale: int = 2) -> list[Path]:
    """Renderiza todas las habitaciones en ambos modos y devuelve las rutas creadas."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame

    from game.config import LOGICAL_H, LOGICAL_W
    from game.core.characters import Character
    from game.core.loader import all_room_ids, game_data
    from game.core.world import World
    from game.rendering.assets import Assets
    from game.rendering.hud import Hud
    from game.rendering.palette import COLOR, MONO
    from game.rendering.renderer import RoomRenderer

    pygame.init()
    pygame.display.set_mode((1, 1))
    assets = Assets()
    renderer = RoomRenderer(assets)
    hud = Hud(assets)
    out_dir.mkdir(parents=True, exist_ok=True)
    created = []
    for rid in all_room_ids():
        world = World.new_game()
        room = world.get_room(rid)
        # Se coloca a los personajes dentro de la sala para ver su aspecto.
        start = game_data()["start"]
        for name, ch in world.chars.items():
            if ch.room_id != rid:
                old = world.get_room(ch.room_id)
                if ch in old.actors:
                    old.actors.remove(ch)
                ch.room_id = rid
                ex = room.exits[0] if room.exits else None
                if ex is not None:
                    ax, ay, az, facing = room.arrival(ex.to, ex.side)
                    off = 0.0 if name == "orbit" else 1.0
                    ch.place_center(ax, min(ay + off, room.d - 0.5), az)
                    ch.facing = facing
                room.actors.append(ch)
            assert isinstance(ch, Character)
        world.active = "orbit"
        _ = start
        for _i in range(5):
            room.update_devices(1 / 60, world.shards, [])
        for mode in (MONO, COLOR):
            surf = pygame.Surface((LOGICAL_W, LOGICAL_H))
            renderer.draw(surf, world, room, mode, 0.0)
            hud.draw(surf, world, mode, 0.0)
            path = out_dir / f"{rid}_{mode}.png"
            big = pygame.transform.scale(surf, (LOGICAL_W * scale, LOGICAL_H * scale))
            pygame.image.save(big, str(path))
            created.append(path)
    return created


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    scale = 2
    if "--scale" in sys.argv:
        scale = int(sys.argv[sys.argv.index("--scale") + 1])
        args = [a for a in args if a != str(scale)]
    out = Path(args[0]) if args else Path("snapshots")
    for p in render_room_images(out, scale):
        print(p)


if __name__ == "__main__":
    main()
