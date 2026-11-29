from aviary.app import RESERVED_KEYS
from aviary.palette import PALETTE
from aviary.species import CATALOGUE, by_key
from aviary.sprites import size


def test_keys_are_unique_and_do_not_clash_with_controls() -> None:
    keys = [s.key for s in CATALOGUE]
    assert len(keys) == len(set(keys))
    assert not set(keys) & RESERVED_KEYS


def test_lookup_by_key() -> None:
    for s in CATALOGUE:
        assert by_key(s.key) is s
    assert by_key("?") is None


def test_sprites_are_sane_in_both_charsets() -> None:
    for s in CATALOGUE:
        assert s.color in PALETTE, s.name
        for utf8 in (False, True):
            fly, perch = s.sprites(utf8)
            assert fly and perch, s.name
            for frame in fly + perch:
                w, h = size(frame)
                assert 1 <= w <= 12 and 1 <= h <= 3, (s.name, frame)
            # Every frame of an animation is the same size, so birds don't wobble.
            assert len({size(f) for f in fly}) == 1, s.name
            assert len({size(f) for f in perch}) == 1, s.name


def test_there_is_a_predator_and_a_flocking_bird() -> None:
    assert any(s.predator for s in CATALOGUE)
    assert any(s.flock[1] > 1 for s in CATALOGUE)
