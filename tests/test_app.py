import curses

from aviary.app import Aviary
from aviary.species import CATALOGUE
from aviary.world import PERCHED

from .conftest import run


def make(**kw: object) -> Aviary:
    opts: dict[str, object] = dict(width=100, height=31, seed=42, autospawn=False)
    opts.update(kw)
    return Aviary(**opts)  # type: ignore[arg-type]


def screen_text(app: Aviary) -> str:
    canvas, status = app.render()
    return "\n".join(canvas.row(y) for y in range(canvas.height)) + "\n" + status


def test_species_keys_spawn_that_species() -> None:
    for species in CATALOGUE:
        app = make()
        assert app.handle_key(ord(species.key))
        assert app.world.birds
        assert {b.species.name for b in app.world.birds} == {species.name}


def test_random_key_spawns_something() -> None:
    app = make()
    app.handle_key(ord("r"))
    assert app.world.birds


def test_q_quits() -> None:
    assert make().handle_key(ord("q")) is False


def test_help_toggles_with_question_mark_and_f1_and_lists_every_bird() -> None:
    app = make()
    assert "sparrow" not in screen_text(app)
    app.handle_key(ord("?"))
    text = screen_text(app)
    for species in CATALOGUE:
        assert species.name in text
        assert f"[{species.key}]" in text
    app.handle_key(ord("?"))
    assert "sparrow" not in screen_text(app)
    app.handle_key(curses.KEY_F1)
    assert "sparrow" in screen_text(app)
    app.handle_key(27)  # Esc closes it too
    assert "sparrow" not in screen_text(app)


def test_pause_freezes_birds() -> None:
    app = make()
    app.handle_key(ord("s"))
    bird = app.world.birds[0]
    app.handle_key(ord("p"))
    x = bird.x
    app.tick(1.0)
    assert bird.x == x
    assert "PAUSED" in app.render()[1]
    app.handle_key(ord("p"))
    app.tick(1.0)
    assert bird.x != x


def test_speed_keys_change_and_clamp_speed() -> None:
    app = make()
    app.handle_key(ord("+"))
    assert app.speed > 1.0
    for _ in range(50):
        app.handle_key(ord("-"))
    assert app.speed > 0


def test_space_scares_everyone_and_c_starts_a_chorus() -> None:
    app = make()
    app.handle_key(ord("s"))
    app.handle_key(ord("t"))
    run(app.world, 15)
    perched = app.world.perched()
    assert perched
    app.handle_key(ord("c"))
    assert len(app.world.calls) >= len(perched)
    app.handle_key(ord(" "))
    assert not app.world.perched()


def test_x_clears_the_sky() -> None:
    app = make()
    app.handle_key(ord("w"))
    app.handle_key(ord("x"))
    assert not app.world.birds


def test_m_hides_calls() -> None:
    app = make()
    app.world.calls.clear()
    app.handle_key(ord("s"))
    app.world.birds[0].x, app.world.birds[0].y = 50, 15
    app.world.say(app.world.birds[0], "UNIQUECALL")
    assert "UNIQUECALL" in screen_text(app)
    app.handle_key(ord("m"))
    assert "UNIQUECALL" not in screen_text(app)


def test_u_switches_charset_and_keeps_perched_birds() -> None:
    app = make()
    for _ in range(3):
        app.handle_key(ord("s"))
    run(app.world, 15)
    before = app.world.perched()
    assert before
    assert all(ord(ch) < 128 for ch in screen_text(app))
    app.handle_key(ord("u"))
    assert app.utf8
    assert all(b.state == PERCHED for b in before)
    assert any(ord(ch) > 127 for ch in screen_text(app))


def test_status_line_shows_bird_count_and_help_hint() -> None:
    app = make()
    app.handle_key(ord("s"))
    status = app.render()[1]
    assert f"{len(app.world.birds)} bird" in status
    assert "?" in status


def test_resize_rebuilds_the_scene() -> None:
    app = make()
    app.resize(60, 20)
    canvas, status = app.render()
    assert (canvas.width, canvas.height) == (60, 19)
    assert len(status) <= 60


def test_tiny_terminal_still_renders() -> None:
    app = make(width=10, height=4)
    app.handle_key(ord("?"))
    app.handle_key(ord("w"))
    app.tick(0.5)
    app.render()
