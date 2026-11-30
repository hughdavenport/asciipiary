from asciiviary.canvas import Canvas


def test_new_canvas_is_blank() -> None:
    c = Canvas(4, 2)
    assert c.row(0) == "    "
    assert c.row(1) == "    "


def test_put_and_clip() -> None:
    c = Canvas(3, 2)
    c.put(1, 1, "x", color=5)
    c.put(-1, 0, "a")
    c.put(3, 0, "a")
    c.put(0, 2, "a")
    assert c.row(0) == "   "
    assert c.row(1) == " x "
    assert c.color_at(1, 1) == 5


def test_text_is_opaque() -> None:
    c = Canvas(5, 1)
    c.text(0, 0, "abcde")
    c.text(1, 0, "x y")
    assert c.row(0) == "ax ye"


def test_sprite_spaces_are_transparent_and_clipped() -> None:
    c = Canvas(5, 2)
    c.text(0, 0, ".....")
    c.text(0, 1, ".....")
    c.sprite(3, 0, ["a b", "cde"], color=2)
    assert c.row(0) == "...a."
    assert c.row(1) == "...cd"
    assert c.color_at(3, 0) == 2
    assert c.color_at(4, 0) == 0


def test_runs_group_by_color() -> None:
    c = Canvas(5, 1)
    c.text(0, 0, "aa", color=1)
    c.text(2, 0, "bbb", color=2)
    assert c.runs(0) == [(0, "aa", 1, 0), (2, "bbb", 2, 0)]


def test_blit_copies_another_canvas() -> None:
    bg = Canvas(3, 1)
    bg.text(0, 0, "xyz", color=3)
    c = Canvas(3, 1)
    c.blit(bg)
    assert c.row(0) == "xyz"
    assert c.color_at(2, 0) == 3
    c.put(0, 0, "q")
    assert bg.row(0) == "xyz"


def test_sprite_can_colour_each_cell() -> None:
    c = Canvas(3, 1)
    c.sprite(0, 0, ["a b"], colors=[[1, 2, 3]])
    assert c.row(0) == "a b"
    assert [c.color_at(x, 0) for x in range(3)] == [1, 0, 3]


def test_cells_have_a_background_colour_too() -> None:
    c = Canvas(3, 1)
    assert c.bg_at(0, 0) == 0
    c.put_bg(1, 0, 7)
    c.put_bg(5, 5, 7)  # off the edge: ignored
    assert [c.bg_at(x, 0) for x in range(3)] == [0, 7, 0]
    c.text(0, 0, "abc", color=2)
    assert c.bg_at(1, 0) == 7  # drawing text keeps the background
    assert c.runs(0) == [(0, "a", 2, 0), (1, "b", 2, 7), (2, "c", 2, 0)]
    copy = Canvas(3, 1)
    copy.blit(c)
    assert copy.bg_at(1, 0) == 7


def test_drawing_over_a_solid_block_keeps_its_colour_behind() -> None:
    # A snowflake or bird in front of a mountain shows the rock round it, not a hole to the terminal.
    c = Canvas(3, 1)
    c.put(0, 0, "█", color=7)
    c.put(1, 0, "█", color=7)
    c.put_bg(1, 0, 3)
    c.put(0, 0, "*", color=2)
    c.put(1, 0, "*", color=2)
    c.put(2, 0, "*", color=2)
    assert c.row(0) == "***"
    assert c.bg_at(0, 0) == 7
    assert c.bg_at(1, 0) == 3  # a background already set is left alone
    assert c.bg_at(2, 0) == 0
