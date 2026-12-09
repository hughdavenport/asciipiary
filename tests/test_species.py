import pytest

from asciipiary.palette import PAINT, PALETTE
from asciipiary.species import CATALOGUE, Species, by_name
from asciipiary.sprites import size


def test_names_are_unique_and_looked_up() -> None:
    names = [s.name for s in CATALOGUE]
    assert len(names) == len(set(names))
    for s in CATALOGUE:
        assert by_name(s.name) is s
    assert by_name("dodo") is None


@pytest.mark.parametrize("s", CATALOGUE, ids=lambda s: s.name)
def test_sprites_are_sane_in_both_charsets(s: Species) -> None:
    assert s.color in PALETTE
    sizes = {}
    for utf8 in (False, True):
        fly, perch = s.sprites(utf8)
        assert fly and perch
        for frame in fly + perch:
            w, h = size(frame)
            assert 1 <= w <= 12 and 1 <= h <= 4, frame
        # Every frame of an animation is the same size, so bees don't wobble.
        assert len({size(f) for f in fly}) == 1
        assert len({size(f) for f in perch}) == 1
        sizes[utf8] = (size(fly[0]), size(perch[0]))
    # UTF-8 sprites match the ASCII ones, so one paint mask fits both.
    assert sizes[True] == sizes[False]


@pytest.mark.parametrize("s", CATALOGUE, ids=lambda s: s.name)
def test_paint_masks_fit_their_sprites_and_use_known_colours(s: Species) -> None:
    for mask, frames in ((s.fly_paint, s.fly), (s.perch_paint, s.perch)):
        if mask is None:
            continue
        assert size(mask) == size(frames[0])
        assert set("".join(mask)) <= set(PAINT) | {" ", "."}, mask


def test_the_catalogue_has_the_behaviours_the_world_relies_on() -> None:
    assert any(s.predator for s in CATALOGUE)
    assert any(s.flock[1] > 1 for s in CATALOGUE)
    assert any(s.flightless for s in CATALOGUE)
    assert any("night" in s.active and "day" not in s.active for s in CATALOGUE)


def test_honeybees_are_gold_with_dark_stripes() -> None:
    bee = by_name("honeybee")
    assert bee is not None and bee.perch_paint is not None and bee.color == "gold"
    body = bee.perch[0][1]  # "<##o"
    paint = bee.perch_paint[1]
    stripes = [paint[i] for i, ch in enumerate(body) if ch == "#"]
    assert {PAINT[c] for c in stripes} == {"gold", "dark"}


def test_honeybees_go_where_bees_go() -> None:
    bee = by_name("honeybee")
    assert bee is not None
    assert {"flower", "hive"} <= bee.perches_on
    assert bee.recruits > 0  # they dance at the hive
    assert all(s.recruits == 0 for s in CATALOGUE if not s.perches_on & {"hive"})


def test_wasps_are_what_bees_are_afraid_of() -> None:
    wasp = by_name("german wasp")
    assert wasp is not None and wasp.predator and not wasp.timid
    honeybee = by_name("honeybee")
    assert honeybee is not None and honeybee.timid


def test_maori_names_with_macrons_and_english_alongside() -> None:
    def label(name: str, utf8: bool) -> str:
        s = by_name(name)
        assert s is not None
        return s.label(utf8)

    assert label("honeybee", utf8=True) == "pī (honeybee)"
    assert label("honeybee", utf8=False) == "pi (honeybee)"
    assert label("cicada", utf8=True) == "kihikihi (cicada)"
    assert label("huhu", utf8=True) == "huhu (huhu beetle)"
    assert label("tree weta", utf8=True) == "tree wētā"
    assert label("tree weta", utf8=False) == "tree weta"
    assert label("bumblebee", utf8=True) == "bumblebee"


@pytest.mark.parametrize("s", CATALOGUE, ids=lambda s: s.name)
def test_every_label_is_plain_ascii_in_ascii_mode(s: Species) -> None:
    assert s.label(utf8=False).isascii()
    assert s.label(utf8=True)


# Characters checked against DejaVu Sans Mono (Ubuntu's default terminal font). If a test
# below fails, check the new character is in that font before adding it here.
KNOWN_GOOD = set("⌄⌃≈•●‐╲╱✻▓█▒│┼ʌ═─▮░·∙♪☼♣♠✿┃━◢◣▄▁▂▃▅▆▇∼∽ʷ˙→×")


@pytest.mark.parametrize("s", CATALOGUE, ids=lambda s: s.name)
def test_sprites_only_use_characters_common_fonts_have(s: Species) -> None:
    frames = (s.fly_utf8 or []) + (s.perch_utf8 or []) + s.fly + s.perch
    used = {ch for frame in frames for row in frame for ch in row if ord(ch) > 127}
    assert used <= KNOWN_GOOD, used - KNOWN_GOOD


def test_scenery_only_uses_characters_common_fonts_have() -> None:
    from dataclasses import astuple

    from asciipiary.scene import HILL_BLOCKS, UTF8
    from asciipiary.sky import STARS_UTF8

    text = "".join(str(v) for v in astuple(UTF8)) + HILL_BLOCKS + STARS_UTF8
    used = {ch for ch in text if ord(ch) > 127}
    assert used <= KNOWN_GOOD, used - KNOWN_GOOD
