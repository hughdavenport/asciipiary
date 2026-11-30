import pytest

from asciiviary.__main__ import options_from


def test_defaults_go_nowhere_near_the_network() -> None:
    opts = options_from([])
    assert opts["weather"] == "random" and opts["time"] == "cycle"
    assert opts["location"] is None and not opts["live_weather"]


def test_live_means_real_time_daylight_and_weather() -> None:
    opts = options_from(["--live", "--location", "51.48,0"])
    assert (opts["time"], opts["weather"], opts["location"]) == ("clock", "live", (51.48, 0.0))
    assert opts["live_weather"]


def test_location_alone_gives_real_daylight_but_no_network() -> None:
    opts = options_from(["--time", "clock", "--location", "-33.87,151.21"])
    assert opts["location"] == (-33.87, 151.21)
    assert not opts["live_weather"]


@pytest.mark.parametrize(
    "argv",
    [["--live"], ["--weather", "live"], ["--location", "91,0"], ["--location", "nowhere"]],
)
def test_live_needs_a_sensible_location(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_:
        options_from(argv)
    assert exit_.value.code == 2
    assert "location" in capsys.readouterr().err


def test_screensaver_defaults_to_five_minutes_or_takes_seconds() -> None:
    assert options_from([])["screensaver"] is None
    assert options_from(["--screensaver"])["screensaver"] == 300.0
    assert options_from(["--screensaver", "45"])["screensaver"] == 45.0


def test_no_sky_starts_with_sky_colours_off() -> None:
    assert options_from([])["sky_colours"] is True
    assert options_from(["--no-sky"])["sky_colours"] is False


def test_time_speed() -> None:
    assert options_from([])["time_speed"] is None
    assert options_from(["--time-speed", "3"])["time_speed"] == 3.0
    opts = options_from(["--live", "--location", "51.48,0", "--time-speed", "3"])
    assert (opts["time"], opts["time_speed"]) == ("clock", 3.0)


def test_the_birds_list_starts_on_in_live_and_screensaver_modes() -> None:
    assert options_from([])["show_list"] is False
    assert options_from(["--live", "--location", "51.48,0"])["show_list"] is True
    assert options_from(["--screensaver"])["show_list"] is True
