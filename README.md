# aviary

asciiquarium, but birds. A little nature scene for your terminal: trees, a
power line, a pond, hills, drifting clouds. Birds fly in, perch, call out,
and leave. They also react to each other:

- a **harrier** overhead sends every timid bird scrambling, away from it
- a **tui** landing in a tree chases off smaller birds of other species there
  (any bird with higher `bossiness` does this, on trees and on the wire)
- **flocks** (starlings, ducks, sparrows) arrive together and leave together
- **space** claps: everyone scatters

Calls float up from the birds as text (`~chirp~`, `*click*`, `quack`).

```
uv run aviary            # plain ASCII
uv run aviary --utf8     # Unicode scenery and birds (♪ calls, ♣ trees, ▁▂▃ hills)
uv run aviary --help     # --seed, --fps, --max-birds, --no-spawn, --mute
```

Press `?` or `F1` in the app for the keys. Pure stdlib (`curses`); no runtime dependencies.

## Keys

| key            | does                                                                    |
| -------------- | ----------------------------------------------------------------------- |
| `s f t k d w h` | sparrow, fantail, tui, kererū, duck, starlings, harrier                  |
| `r`            | a random bird                                                           |
| `space`        | clap: everyone scatters                                                 |
| `c`            | chorus: every perched bird sings                                        |
| `x`            | clear the sky                                                           |
| `m`            | hide/show calls                                                         |
| `u`            | switch ASCII/UTF-8 live                                                 |
| `+` `-`        | faster/slower                                                           |
| `p`            | pause                                                                   |
| `?` `F1`       | help (`Esc` closes)                                                     |
| `q`            | quit                                                                    |

## Hacking on it

Everything lives in `src/aviary/`. The parts you're most likely to touch:

| file          | what's in it                                                                 |
| ------------- | ---------------------------------------------------------------------------- |
| `species.py`  | **the bird catalogue.** Add a `Species` to `CATALOGUE` and it gets a key, shows in help, and turns up at random. |
| `events.py`   | **how birds react to each other.** Plain functions in `LANDING_RULES` / `TICK_RULES`. |
| `scene.py`    | the backdrop. `ASCII` / `UTF8` `Glyphs` restyle it; `_build()` lays it out.     |
| `palette.py`  | named colours.                                                               |
| `world.py`    | bird state machine (arriving → perched → leaving), spawning, calls.          |
| `app.py`      | keys, help box, status line, the curses loop.                                |

### A new bird

Sprites face **right** (they're mirrored automatically), spaces are
transparent, and every frame of an animation must be the same size:

```python
Species(
    name="pukeko",
    key="o",  # anything not in app.RESERVED_KEYS or already used
    color="blue",  # a palette.PALETTE name
    fly=[[" \\\\ ", "=(o>"], [" __ ", "=(o>"]],
    perch=[["(o>", "/ \\"]],  # extra frames show up now and then (blinks, head turns)
    calls=("~skraark~",),  # "~" becomes ♪ in UTF-8 mode
    perches_on=frozenset({GROUND, WATER}),
    bossiness=2,
)
```

See the `Species` dataclass for the rest (`speed`, `stay`, `flock`,
`hop_chance`, `timid`, `predator`, `weight`, UTF-8 sprite overrides).

### A new reaction

```python
def kereru_whoosh_startles_neighbours(world, lander):
    if lander.species.name == "kereru":
        for bird in world.perched():
            if bird.perch.group == lander.perch.group and world.rng.random() < 0.3:
                bird.leave(away_from=lander.x)


LANDING_RULES.append(kereru_whoosh_startles_neighbours)
```

## Development

```
uv sync
uv run pytest        # unit + behaviour + end-to-end (drives the real app in a pty via pyte)
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

Drawing goes to an in-memory `Canvas`, so nearly everything is testable
without a terminal. `tests/test_e2e.py` runs the real program under a
pseudo-terminal, with a memory cap and timeouts.
