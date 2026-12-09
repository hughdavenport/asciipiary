import curses

import pytest

from asciipiary.app import Apiary
from asciipiary.habitats import HABITATS
from asciipiary.palette import color
from asciipiary.world import PERCHED

from .conftest import make_species, run


def make(**kw: object) -> Apiary:
    opts: dict[str, object] = dict(width=100, height=31, seed=42, autospawn=False, weather="clear", time="day")
    opts.update(kw)
    return Apiary(**opts)  # type: ignore[arg-type]


def screen_text(app: Apiary) -> str:
    canvas, status = app.render()
    return "\n".join(canvas.row(y) for y in range(canvas.height)) + "\n" + status


def digit(i: int) -> int:
    """The key for the i-th bee of a habitat: 1-9, then 0."""
    return ord(str((i + 1) % 10))


def test_digit_keys_spawn_the_listed_bees_in_order() -> None:
    for habitat in HABITATS:
        for time in ("dawn", "day", "dusk", "night"):
            for i, species in enumerate(make(habitat=habitat.name, time=time).available()):
                app = make(habitat=habitat.name, time=time)
                assert app.handle_key(digit(i))
                assert {b.species.name for b in app.world.bees} == {species.name}, (habitat.name, time, i)


def test_digit_with_no_bee_does_nothing() -> None:
    app = make(habitat="alpine")  # fewer than ten bees
    app.handle_key(ord("0"))
    assert not app.world.bees


def test_s_cycles_through_the_scenes_and_keeps_going_round() -> None:
    app = make()
    seen = [app.world.scene.habitat.name]
    for _ in range(len(HABITATS)):
        app.handle_key(ord("s"))
        seen.append(app.world.scene.habitat.name)
    assert seen[:-1] == [h.name for h in HABITATS]
    assert seen[-1] == seen[0]


def test_changing_scene_sends_the_old_bees_away() -> None:
    app = make()
    app.handle_key(ord("1"))
    for _ in range(300):  # until one's settled: honeybees flit about
        app.world.update(0.1)
        if app.world.perched():
            break
    assert app.world.perched()
    app.handle_key(ord("s"))
    assert not app.world.perched()


def test_start_in_a_chosen_scene() -> None:
    assert make(habitat="coast").world.scene.habitat.name == "coast"


def test_random_key_spawns_something() -> None:
    app = make()
    app.handle_key(ord("r"))
    assert app.world.bees


def test_q_quits() -> None:
    assert make().handle_key(ord("q")) is False


def test_help_toggles_and_lists_the_bees_about_now_with_their_keys() -> None:
    app = make(habitat="bush")
    assert "masked bee" not in screen_text(app)
    app.handle_key(ord("?"))
    text = screen_text(app)
    assert "bush" in text
    for i, species in enumerate(app.available()):
        assert f"[{chr(digit(i))}] {species.label(utf8=False)}" in text
    app.handle_key(ord("?"))
    assert "masked bee" not in screen_text(app)
    app.handle_key(curses.KEY_F1)
    assert "masked bee" in screen_text(app)
    app.handle_key(27)  # Esc closes it too
    assert "masked bee" not in screen_text(app)


def test_pause_freezes_bees() -> None:
    app = make()
    app.handle_key(ord("1"))
    bee = app.world.bees[0]
    app.handle_key(ord("p"))
    x = bee.x
    app.tick(1.0)
    assert bee.x == x
    assert "PAUSED" in app.render()[1]
    app.handle_key(ord("p"))
    app.tick(1.0)
    assert bee.x != x


def test_speed_keys_change_and_clamp_speed() -> None:
    app = make()
    app.handle_key(ord("+"))
    assert app.speed > 1.0
    for _ in range(50):
        app.handle_key(ord("-"))
    assert app.speed > 0


def test_space_scares_everyone_and_c_starts_a_chorus() -> None:
    app = make()
    app.handle_key(ord("1"))
    app.handle_key(ord("3"))
    run(app.world, 15)
    perched = app.world.perched()
    assert perched
    app.handle_key(ord("c"))
    assert len(app.world.calls) >= len(perched)
    app.handle_key(ord(" "))
    assert not app.world.perched()


def test_x_clears_the_sky() -> None:
    app = make()
    app.handle_key(ord("6"))
    app.handle_key(ord("x"))
    assert not app.world.bees


def test_m_hides_calls() -> None:
    app = make()
    app.world.calls.clear()
    app.handle_key(ord("1"))
    app.world.bees[0].x, app.world.bees[0].y = 50, 15
    app.world.say(app.world.bees[0], "UNIQUECALL")
    assert "UNIQUECALL" in screen_text(app)
    app.handle_key(ord("m"))
    assert "UNIQUECALL" not in screen_text(app)


def test_u_switches_charset_and_keeps_perched_bees() -> None:
    app = make()
    for _ in range(3):
        app.handle_key(ord("1"))
    run(app.world, 15)
    before = app.world.perched()
    assert before
    assert all(ord(ch) < 128 for ch in screen_text(app))
    app.handle_key(ord("u"))
    assert app.utf8
    assert all(b.state == PERCHED for b in before)
    assert any(ord(ch) > 127 for ch in screen_text(app))


def test_status_line_shows_scene_bee_count_and_help_hint() -> None:
    app = make(habitat="wetland")
    app.handle_key(ord("1"))
    assert "0 bees" in app.render()[1]  # still on the way in
    run(app.world, 12)
    status = app.render()[1]
    assert "wetland" in status
    assert f"{len(app.world.about())} bee" in status and app.world.about()
    assert "?" in status


def test_resize_rebuilds_the_scene() -> None:
    app = make()
    app.resize(60, 20)
    canvas, status = app.render()
    assert (canvas.width, canvas.height) == (60, 19)
    assert len(status) <= 60


def test_tiny_terminal_still_renders() -> None:
    for habitat in HABITATS:
        app = make(width=10, height=4, habitat=habitat.name)
        app.handle_key(ord("?"))
        app.handle_key(ord("1"))
        app.tick(0.5)
        app.render()


def test_w_cycles_and_fixes_the_weather_and_a_sets_it_free() -> None:
    app = make(weather="clear")
    app.handle_key(ord("w"))
    assert app.world.weather.current.name != "clear"
    assert app.world.weather.fixed
    assert app.world.weather.current.name in app.render()[1]
    app.handle_key(ord("a"))
    assert not app.world.weather.fixed


def test_t_skips_to_the_next_part_of_the_day() -> None:
    app = make(time="day")
    app.handle_key(ord("t"))
    assert app.world.clock.phase == "dusk"
    assert "dusk" in app.render()[1]


def test_start_with_chosen_weather_and_time() -> None:
    app = make(weather="snow", time="night", day_length=60.0)
    assert app.world.weather.current.name == "snow" and app.world.weather.fixed
    assert app.world.clock.phase == "night"
    app = make(time="cycle", day_length=60.0)
    assert app.world.clock.day_length == 60.0


def test_help_lists_the_weather_and_time_keys() -> None:
    app = make()
    app.handle_key(ord("?"))
    text = screen_text(app)
    for words in ("next weather", "random weather", "time of day"):
        assert words in text


def test_screensaver_shuffles_scene_time_and_weather_every_minute() -> None:
    app = make(screensaver=60.0, time="cycle")
    seen_scenes, seen_phases, seen_weather = set(), set(), set()
    for _ in range(40):
        before = app.habitat.name
        app.tick(59.0)
        assert app.habitat.name == before  # not yet
        app.tick(1.5)
        assert app.habitat.name != before  # never the same scene twice running
        weather = app.world.weather
        assert weather.fixed and weather.current.name in app.habitat.weather
        assert app.world.clock.mode == "cycle"  # the day carries on from its new time
        seen_scenes.add(app.habitat.name)
        seen_phases.add(app.world.clock.phase)
        seen_weather.add(weather.current.name)
    assert seen_scenes == {h.name for h in HABITATS}
    assert seen_phases == {"dawn", "day", "dusk", "night"}
    assert len(seen_weather) >= 4


def test_screensaver_interval_can_be_set() -> None:
    app = make(screensaver=10.0)
    start = app.habitat.name
    app.tick(10.5)
    assert app.habitat.name != start


def test_screensaver_keeps_live_time_when_asked_for() -> None:
    app = make(screensaver=60.0, time="clock")
    app.tick(61.0)
    assert app.world.clock.mode == "clock"


def test_without_screensaver_the_scene_stays_put() -> None:
    app = make(time="cycle", day_length=24.0)
    start = app.habitat.name
    for _ in range(300):
        app.tick(0.25)
    assert app.habitat.name == start


@pytest.mark.parametrize("screensaver", [False, True])
def test_the_bar_shows_by_default_and_b_toggles_it(screensaver: bool) -> None:
    app = make(screensaver=60.0 if screensaver else None)
    assert "help" in app.render()[1]
    app.handle_key(ord("1"))
    run(app.world, 15)
    perched = app.world.perched()
    assert perched
    app.handle_key(ord("b"))
    canvas, status = app.render()
    assert status == ""
    assert canvas.height == 30  # the scene doesn't move...
    assert all(b.state == PERCHED for b in perched)  # ...so nobody loses their perch
    app.handle_key(ord("B"))
    assert "help" in app.render()[1]


def test_help_lists_the_bar_key() -> None:
    app = make()
    app.handle_key(ord("?"))
    assert "status bar" in screen_text(app)


def test_the_bar_says_when_its_a_screensaver_and_when_it_changes() -> None:
    app = make(screensaver=60.0)
    app.tick(18.0)
    assert "screensaver, next in 42s" in app.render()[1]
    assert "screensaver" not in make().render()[1]


def test_glow_worms_shine_at_night_only() -> None:
    from asciipiary.palette import color

    def glowing(time: str) -> int:
        app = make(habitat="bush", time=time)
        canvas, _ = app.render()
        return sum(canvas.color_at(x, y) == color("glow") for x, y in app.world.scene.glows)

    assert glowing("night") >= 3
    assert glowing("day") == 0


def menu(habitat: str, time: str) -> set[str]:
    return {s.name for s in make(habitat=habitat, time=time).available()}


NIGHT_ONLY = {"tree weta", "huhu", "puriri moth", "moth"}


def test_the_daytime_menu_has_no_night_creatures() -> None:
    day = menu("bush", "day")
    assert "honeybee" in day and not day & NIGHT_ONLY


def test_the_night_menu_has_only_night_creatures() -> None:
    night = menu("bush", "night")
    assert NIGHT_ONLY <= night
    assert "honeybee" not in night and "masked bee" not in night


def test_dawn_and_dusk_menus_have_both() -> None:
    for time in ("dawn", "dusk"):
        both = menu("bush", time)
        assert "honeybee" in both and "tree weta" in both, time


def test_keys_follow_the_menu() -> None:
    app = make(habitat="bush", time="night")
    first = app.available()[0]
    app.handle_key(ord("1"))
    assert {b.species.name for b in app.world.bees} == {first.name}
    assert "night" in first.active


def test_help_says_whats_about_now() -> None:
    app = make(habitat="bush", time="night")
    app.handle_key(ord("?"))
    assert "about at night" in screen_text(app)


def test_help_shows_names_with_macrons_only_in_utf8() -> None:
    app = make(habitat="bush")
    app.handle_key(ord("?"))
    assert "pi (honeybee)" in screen_text(app)
    app.handle_key(ord("u"))
    assert "pī (honeybee)" in screen_text(app)


def test_l_lists_the_bees_here_now() -> None:
    app = make(habitat="bush")
    app.handle_key(ord("l"))
    assert "nobody about" in screen_text(app)
    app.handle_key(ord("6"))  # cicada
    app.handle_key(ord("6"))
    run(app.world, 14)  # let them fly in
    text = screen_text(app)
    assert "2 kihikihi (cicada)" in text
    app.handle_key(ord("l"))
    assert "kihikihi (cicada)" not in screen_text(app)


def test_the_bees_list_sits_in_the_top_left_corner() -> None:
    app = make(habitat="bush")
    app.handle_key(ord("6"))  # cicada
    app.handle_key(ord("l"))
    run(app.world, 8)
    canvas, _ = app.render()
    assert canvas.row(0).startswith("+-")  # the box's corner, top left
    assert "1 kihikihi (cicada)" in canvas.row(1)[:30]


def test_k_turns_the_sky_colours_off_and_on() -> None:
    app = make(time="day")
    assert app.render()[0].bg_at(50, 0) != 0
    app.handle_key(ord("k"))
    canvas, _ = app.render()
    assert all(canvas.bg_at(x, y) == 0 for y in range(canvas.height) for x in range(canvas.width))
    app.handle_key(ord("K"))
    assert app.render()[0].bg_at(50, 0) != 0
    app.handle_key(ord("?"))
    assert "sky colours" in screen_text(app)


def test_start_with_sky_colours_off() -> None:
    app = make(time="day", sky_colours=False)
    canvas, _ = app.render()
    assert all(canvas.bg_at(x, 0) == 0 for x in range(canvas.width))
    app.handle_key(ord("k"))
    assert app.render()[0].bg_at(50, 0) != 0


def test_screensaver_shows_whos_about_by_default() -> None:
    app = make(screensaver=300.0)
    assert app.show_here
    assert "about in the" in screen_text(app)
    app.tick(301.0)  # after a shuffle it's still there
    assert "about in the" in screen_text(app)
    app.handle_key(ord("l"))
    assert "about in the" not in screen_text(app)
    assert not make().show_here


def test_the_bees_list_counts_down_as_bees_leave() -> None:
    from asciipiary.app import here_lines

    app = make(habitat="bush", time="day")
    for _ in range(3):
        app.world.spawn(make_species(name="bumblebee", stay=(100.0, 100.0)))
    assert here_lines(app.world, utf8=False) == ["nobody about just now"]  # still off screen
    run(app.world, 15)
    assert here_lines(app.world, utf8=False) == ["3 bumblebee"]
    app.world.perched()[0].leave()
    assert here_lines(app.world, utf8=False) == ["3 bumblebee"]  # still in sight as it takes off
    run(app.world, 10)
    assert here_lines(app.world, utf8=False) == ["2 bumblebee"]  # flown off
    app.world.startle()
    run(app.world, 10)
    assert here_lines(app.world, utf8=False) == ["nobody about just now"]


def test_a_weta_walking_off_still_counts_while_you_can_see_it() -> None:
    from asciipiary.app import here_lines

    app = make(habitat="alpine", time="day")
    weta = app.world.spawn(
        make_species(
            name="stone weta",
            flightless=True,
            perches_on=frozenset({"ground"}),
            speed=3.5,
            stay=(100.0, 100.0),
        )
    )[0]
    run(app.world, 40)
    weta.leave()
    run(app.world, 0.5)
    assert weta in app.world.bees and weta.is_leaving
    assert here_lines(app.world, utf8=False) == ["1 stone weta"]
    assert "1 bee" in app.render()[1]


def test_bees_passing_through_count_while_in_view() -> None:
    from asciipiary.app import here_lines

    app = make(habitat="wetland", time="night")
    mozzies = [s for s in app.available() if s.name == "mosquito"]
    app.world.spawn(mozzies[0])
    seen = set()
    for _ in range(400):
        app.world.update(0.1)
        seen.add(tuple(here_lines(app.world, utf8=False)))
    assert any(line and "mosquito" in line[0] for line in seen)


def test_brackets_change_the_pace_of_the_day_but_not_the_bees() -> None:
    app = make(time="cycle")
    app.handle_key(ord("1"))
    bee = app.world.bees[0]
    rate = app.world.clock.rate
    x0 = bee.x
    app.tick(0.5)
    step = bee.x - x0
    app.handle_key(ord("["))
    assert app.world.clock.rate < rate
    x1 = bee.x
    app.tick(0.5)
    assert bee.x - x1 == pytest.approx(step, rel=0.2)  # bees fly just as fast
    app.handle_key(ord("]"))
    app.handle_key(ord("]"))
    assert app.world.clock.rate > rate


def test_plus_and_minus_only_change_the_bees() -> None:
    app = make(time="cycle")
    hour = app.world.clock.hour
    app.handle_key(ord("+"))
    for _ in range(100):
        app.tick(0.1)
    # Ten real seconds of a ten-minute day is 24 minutes, however fast the bees are.
    assert app.world.clock.hour - hour == pytest.approx(0.4, abs=0.01)


def test_status_shows_how_fast_time_runs() -> None:
    app = make(time="cycle", time_speed=3.0)
    assert "x3" in app.render()[1]
    app.handle_key(ord("u"))
    assert "×3" in app.render()[1]
    assert "x" not in make(time="clock").world.clock.label()


def test_o_steps_through_the_moons_phases_then_back_to_the_real_one() -> None:
    from asciipiary.moon import PHASES

    app = make(time="night")
    names = []
    for _ in range(len(PHASES) + 2):
        app.handle_key(ord("o"))
        names.append(app.moon().name)
    assert names[0] == "new moon"
    assert "full moon" in names and "supermoon" in names and "blue moon" in names
    app.handle_key(ord("o"))
    assert app.moon_override is None  # back to the real moon


def test_the_status_bar_names_the_moon_at_night_only() -> None:
    night = make(time="night")
    for _ in range(5):
        night.handle_key(ord("o"))
    assert "full moon" in night.render()[1]
    day = make(time="day")
    day.handle_key(ord("o"))
    assert "moon" not in day.render()[1]


def test_the_moon_faces_the_right_way_for_the_hemisphere() -> None:
    assert make().south  # no location: an NZ sky
    assert make(location=(-41.3, 174.8)).south
    assert not make(location=(51.48, 0.0)).south


def test_the_bees_list_can_start_on() -> None:
    assert make(show_list=True).show_here
    assert not make(show_list=False, screensaver=300.0).show_here  # said so explicitly


def test_colour_pairs_share_when_the_terminal_only_has_eight_colours() -> None:
    from asciipiary.app import pair_numbers
    from asciipiary.palette import NAMES

    ids = range(len(NAMES))
    backgrounds = [0] + [i for i, name in enumerate(NAMES) if name.startswith("sky")]  # all that's ever used
    poor = {pair_numbers(fg, bg, rich=False, default_fg=-1, default_bg=-1) for fg in ids for bg in backgrounds}
    assert len(poor) <= 63  # fits the 64 pairs of an 8-colour terminal, with pair 0 spare
    rich = {pair_numbers(fg, bg, rich=True, default_fg=-1, default_bg=-1) for fg in ids for bg in backgrounds}
    assert len(rich) > len(poor)
    assert pair_numbers(0, 0, rich=True, default_fg=-1, default_bg=-1) == (-1, -1)


def test_a_terminal_that_cant_hide_the_cursor_is_fine(monkeypatch: pytest.MonkeyPatch) -> None:
    from asciipiary.app import hide_cursor

    def refuse(visibility: int) -> int:
        raise curses.error("no civis")

    monkeypatch.setattr(curses, "curs_set", refuse)
    hide_cursor()  # doesn't raise


def test_screensaver_keeps_the_pace_of_the_day() -> None:
    app = make(screensaver=60.0, time="cycle", time_speed=3.0)
    app.tick(61.0)
    clock = app.world.clock
    assert clock.mode == "cycle" and clock.rate == pytest.approx(3.0)
    assert "x3" in app.render()[1]


def test_screensaver_with_a_fixed_time_holds_each_new_time() -> None:
    app = make(screensaver=60.0, time="night")
    app.tick(61.0)
    assert app.world.clock.mode == "fixed"


def test_time_speed_with_a_fixed_time_starts_then_and_runs() -> None:
    app = make(time="night", time_speed=3.0)
    clock = app.world.clock
    assert clock.mode == "cycle" and clock.phase == "night" and clock.rate == pytest.approx(3.0)


def test_the_sky_doesnt_paint_over_the_moons_dark_side() -> None:
    from asciipiary.palette import color

    app = make(time="night")
    app.handle_key(ord("o"))
    app.handle_key(ord("o"))  # a waxing crescent
    canvas, _ = app.render()
    assert any(
        canvas.bg_at(x, y) == color("moon dark") for y in range(canvas.height) for x in range(canvas.width)
    )
    app.handle_key(ord("k"))  # sky colours off: the moon is still a disc
    canvas, _ = app.render()
    assert any(
        canvas.bg_at(x, y) == color("moon dark") for y in range(canvas.height) for x in range(canvas.width)
    )


def test_a_new_scene_starts_with_none_of_the_old_scenes_bees() -> None:
    for change in ("next scene", "screensaver"):
        app = make(habitat="bush", time="night", screensaver=60.0 if change == "screensaver" else None)
        app.world.spawn(
            make_species(name="tree weta", flightless=True, perches_on=frozenset({"ground"}), speed=3.5)
        )
        app.world.spawn(make_species(name="moth", stay=(100.0, 100.0)))
        run(app.world, 15)
        assert app.world.bees
        if change == "next scene":
            app.handle_key(ord("s"))
        else:
            app.tick(61.0)
        assert not app.world.bees, change  # no wētā wandering through the next scene


def test_snow_only_glows_pink_at_dusk_when_the_sun_is_out() -> None:
    def pink(weather: str) -> int:
        app = Apiary(
            100, 30, seed=3, utf8=True, autospawn=False, habitat="alpine", weather=weather, time="dusk"
        )
        canvas, _ = app.render()
        return sum(row.count(color("pink")) for row in canvas.colors)

    assert pink("clear") > 0
    assert pink("storm") == 0


def test_a_chosen_moon_shows_and_o_steps_on_from_it() -> None:
    from asciipiary.app import MOON_SHOWS

    app = make(time="night", moon="full")
    assert app.moon().name == "full moon"
    assert "full moon" in app.render()[1]
    app.handle_key(ord("o"))
    assert app.moon().name == "waning gibbous moon"
    for _ in range(len(MOON_SHOWS) - MOON_SHOWS.index("waning gibbous")):
        app.handle_key(ord("o"))
    assert app.moon_override is None  # and round to the real moon in the end
    assert make(time="night", moon="blue moon").moon().name == "blue moon"
