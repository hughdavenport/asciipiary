from asciiviary.sprites import mirror, size


def test_mirror_reverses_and_swaps_directional_chars() -> None:
    assert mirror(["(o>"]) == ["<o)"]
    assert mirror(["/\\", "{]"]) == ["/\\", "[}"]


def test_mirror_pads_ragged_rows() -> None:
    assert mirror(["ab", "c"]) == ["ba", " c"]


def test_size_is_widest_row_by_row_count() -> None:
    assert size(["ab", "cde"]) == (3, 2)
