"""Tests de la capa visual: sprites, fuente, modos gráficos y escenas."""

import pygame
import pytest

from game.config import LOGICAL_H, LOGICAL_W
from game.core.loader import all_room_ids
from game.core.world import World
from game.rendering import sprites as sp
from game.rendering.assets import NAMED, Assets
from game.rendering.font import FONT, GLYPHS
from game.rendering.hud import Hud
from game.rendering.palette import COLOR, MONO, MONO_BG, MONO_FG, Look, colorize
from game.rendering.renderer import Drawable, RoomRenderer, depth_sort, is_behind


@pytest.mark.parametrize("name", sorted(NAMED))
def test_sprite_grids_are_rectangular_and_use_known_roles(name):
    grid = NAMED[name]
    assert len({len(row) for row in grid}) == 1, name
    assert set("".join(grid)) <= set(".KDMLWAB"), name


def test_font_glyphs_have_seven_rows():
    for ch, rows in GLYPHS.items():
        assert len(rows) == 7, ch
        assert all(0 <= r < 32 for r in rows), ch
    assert FONT.width("HOLA") == 23


def test_box_grid_shape():
    grid = sp.box_grid(1, 1, 1)
    assert len(grid) == 32 and len(grid[0]) == 32
    assert grid[0][0] == "." and "K" in grid[0]


def test_depth_sort_orders_by_separating_axis():
    def d(x0, y0, z0, x1, y1, z1):
        return Drawable(x0, y0, z0, x1, y1, z1, pygame.Rect(0, 0, 50, 50))

    back = d(0, 0, 0, 1, 1, 1)
    front = d(1, 0, 0, 2, 1, 1)
    top = d(0, 0, 1, 1, 1, 2)
    assert is_behind(back, front)
    assert is_behind(back, top)
    order = depth_sort([top, front, back])
    assert order.index(back) < order.index(front)
    assert order.index(back) < order.index(top)


def test_mono_mode_uses_only_two_colours(pygame_display):
    """PCW MONO es de verdad de 1 bit: solo fósforo verde y negro."""
    assets = Assets()
    renderer = RoomRenderer(assets)
    hud = Hud(assets)
    world = World.new_game()
    surf = pygame.Surface((LOGICAL_W, LOGICAL_H))
    renderer.draw(surf, world, world.room, MONO, 0.0)
    hud.draw(surf, world, MONO, 0.0)
    colours = {tuple(surf.get_at((x, y)))[:3] for x in range(LOGICAL_W) for y in range(LOGICAL_H)}
    assert colours <= {MONO_BG, MONO_FG}


@pytest.mark.parametrize("rid", all_room_ids())
def test_every_room_renders_in_both_modes(pygame_display, rid):
    assets = Assets()
    renderer = RoomRenderer(assets)
    world = World.new_game()
    room = world.get_room(rid)
    for mode in (MONO, COLOR):
        surf = pygame.Surface((LOGICAL_W, LOGICAL_H))
        renderer.draw(surf, world, room, mode, 1.0)


def test_same_sprite_differs_only_in_colour_between_modes(pygame_display):
    """Los dos modos son capas visuales: la silueta del sprite es idéntica."""
    grid = sp.ORBIT_FRONT
    mono = colorize(grid, "orbit", Look(MONO))
    color = colorize(grid, "orbit", Look(COLOR))
    assert mono.get_size() == color.get_size()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            assert (mono.get_at((x, y)).a == 0) == (ch == "."), (x, y)
            assert (color.get_at((x, y)).a == 0) == (ch == "."), (x, y)


def test_app_runs_menu_and_game_headless(pygame_display):
    """Arranca la aplicación, entra en partida, pausa y cambia de modo sin errores."""
    from game.app import App

    app = App()
    app.run(max_frames=5)

    def key(k):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=""))
        app.run(max_frames=3)

    key(pygame.K_RETURN)  # NEW GAME -> historia
    key(pygame.K_RETURN)  # empieza la partida
    from game.scenes.play import PlayScene

    assert isinstance(app.scenes[-1], PlayScene)
    key(pygame.K_SPACE)
    key(pygame.K_ESCAPE)  # pausa
    key(pygame.K_DOWN)
    key(pygame.K_DOWN)
    key(pygame.K_DOWN)
    key(pygame.K_RETURN)  # cambia el modo gráfico
    key(pygame.K_ESCAPE)
    assert isinstance(app.scenes[-1], PlayScene)
    from game import save

    assert save.has_save(), "la entrada en la primera sala guarda la partida"
