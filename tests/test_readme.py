"""The README's table of who lives where must match the code."""

from pathlib import Path

from asciipiary.habitats import HABITATS
from asciipiary.species import by_name

README = Path(__file__).parent.parent / "README.md"


def species_table() -> str:
    rows = ["| scene | by day | at night |", "| --- | --- | --- |"]
    for habitat in HABITATS:
        bees = [s for s in (by_name(name) for name, _ in habitat.bees) if s is not None]
        day = ", ".join(s.label(utf8=True) for s in bees if "day" in s.active)
        night = ", ".join(s.label(utf8=True) for s in bees if "night" in s.active)
        rows.append(f"| {habitat.name} | {day} | {night} |")
    return "\n".join(rows) + "\n"


def test_the_readme_lists_who_lives_where() -> None:
    table = species_table()
    assert table in README.read_text(), "README's species table is out of date; it should be:\n\n" + table
