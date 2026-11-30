"""Tests de persistencia: partidas y opciones."""

from helpers import Pilot

from game import save
from game.core.world import World


def test_settings_roundtrip():
    s = save.Settings.load()
    s.display_mode = "mono"
    s.volume = 3
    s.control_mode = "screen"
    s.save()
    loaded = save.Settings.load()
    assert loaded.display_mode == "mono"
    assert loaded.volume == 3
    assert loaded.control_mode == "screen"


def test_corrupt_settings_fall_back_to_defaults():
    (save.data_dir() / "settings.json").write_text("{no es json", encoding="utf-8")
    assert save.Settings.load() == save.Settings()


def test_savegame_roundtrip_after_progress():
    w = World.new_game()
    p = Pilot(w)
    p.goto(3.5, 3.5)
    p.hop(1, 0, frames=30)
    w.collected.add("r03:shard:4")
    save.write_save(w.to_save())
    assert save.has_save()
    loaded = World.from_save(save.read_save())
    assert loaded.shards == 1
    assert loaded.controlled.room_id == "r01"
    assert loaded.chars["tread"].room_id == "r02"
    assert loaded.lives == w.lives
    # La entidad recogida no reaparece en su sala.
    r03 = loaded.get_room("r03")
    assert all(e.uid != "r03:shard:4" for e in r03.entities)


def test_savegame_keeps_combined_state_and_carried_crate():
    w = World.new_game()
    tread, orbit = w.chars["tread"], w.chars["orbit"]
    # Se simula que ambos están unidos en r02 y llevan una caja.
    w.get_room("r01").actors.remove(orbit)
    orbit.room_id = "r02"
    orbit.place_center(2.3, 1.5, 0.0)
    w.get_room("r02").actors.append(orbit)
    w.toggle_combine()
    assert w.combined
    tread.take_snapshot(True)
    orbit.snapshot = dict(tread.snapshot)
    from game.core.entities import Crate

    tread.carrying = Crate(0, 0, 0, "r02:crate:0")
    data = w.to_save()
    loaded = World.from_save(data)
    assert loaded.combined
    assert loaded.chars["tread"].carrying is not None
    r02 = loaded.get_room("r02")
    assert all(e.uid != "r02:crate:0" for e in r02.entities), "la caja no se duplica"


def test_delete_save():
    save.write_save({"version": 1})
    save.delete_save()
    assert not save.has_save()
