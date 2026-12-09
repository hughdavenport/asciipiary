import pytest

from asciipiary.__main__ import options_from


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


def test_the_bees_list_starts_on_in_live_and_screensaver_modes() -> None:
    assert options_from([])["show_list"] is False
    assert options_from(["--live", "--location", "51.48,0"])["show_list"] is True
    assert options_from(["--screensaver"])["show_list"] is True


@pytest.mark.parametrize("flag", ["--screensaver", "--day-length", "--time-speed", "--fps"])
@pytest.mark.parametrize("value", ["inf", "-inf", "nan"])
def test_numbers_must_be_real_numbers(flag: str, value: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_:
        options_from([flag, value])
    assert exit_.value.code == 2
    if not value.startswith("-"):  # argparse turns "-inf" away itself, as an unknown option
        assert "number" in capsys.readouterr().err


def test_flags_must_be_spelled_out(capsys: pytest.CaptureFixture[str]) -> None:
    # Abbreviations would slip past the southern-latitude handling of --location.
    with pytest.raises(SystemExit):
        options_from(["--loc", "-41.29,174.78"])


def test_you_call_this_a_moon(capsys: pytest.CaptureFixture[str]) -> None:
    assert options_from([])["star_in_moon"] is False
    assert options_from(["you call this a moon?"])["star_in_moon"] is True
    assert options_from(["--utf8", "You call this a moon?"])["star_in_moon"] is True
    with pytest.raises(SystemExit):
        options_from(["you call this a sun?"])
    capsys.readouterr()
    with pytest.raises(SystemExit):
        options_from(["--help"])
    assert "moon?" not in capsys.readouterr().out  # a secret


@pytest.mark.parametrize(
    ("argv", "screensaver"),
    [
        (["--screensaver", "you call this a moon?"], 300.0),
        (["you call this a moon?", "--screensaver"], 300.0),
        (["--screensaver", "30", "you call this a moon?"], 30.0),
        (["--screensaver", "YOU CALL THIS A MOON?", "--utf8"], 300.0),
    ],
)
def test_the_secret_works_alongside_the_screensaver(argv: list[str], screensaver: float) -> None:
    opts = options_from(argv)
    assert opts["star_in_moon"] is True
    assert opts["screensaver"] == screensaver


@pytest.mark.parametrize(
    "phrase",
    [
        "you call that a moon?",
        "You call this a moon",
        "  you  call   THAT a moon ?  ",
        "you call this a moon??",
    ],
)
def test_the_secret_forgives_a_little(phrase: str) -> None:
    assert options_from(["--screensaver", phrase])["star_in_moon"] is True


@pytest.mark.parametrize("phrase", ["you call this a sun?", "call this a moon?", "you call this a moonbeam?"])
def test_but_not_too_much(phrase: str) -> None:
    with pytest.raises(SystemExit):
        options_from([phrase])


def test_moon_starts_with_a_chosen_moon_showing() -> None:
    assert options_from([])["moon"] is None  # the real moon, from the date
    assert options_from(["--moon", "full"])["moon"] == "full"
    assert options_from(["--moon", "waxing-crescent"])["moon"] == "waxing crescent"
    assert options_from(["--moon", "blue-moon"])["moon"] == "blue moon"
    assert options_from(["--moon", "supermoon"])["moon"] == "supermoon"


def test_moon_refuses_moons_that_dont_exist(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        options_from(["--moon", "cheese"])
    assert "waxing-gibbous" in capsys.readouterr().err  # the error lists the real choices


def test_moon_with_no_phase_shows_the_choices(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        options_from(["--moon"])
    usage = capsys.readouterr().err
    assert "--moon {new,waxing-crescent,first-quarter," in usage  # in the usage line, like --scene
