# asciipiary

asciiquarium, but bees. A little New Zealand nature scene for your
terminal. Bees fly in, work the flowers, dance at the hive, and buzz off;
the weather changes; the day turns to night and the moths and wētā come
out.

Quick start:

```
uv tool install git+https://github.com/hughdavenport/asciipiary && asciipiary
```

It's all animated: wings buzz, bees flit from flower to flower, foragers
home at the hive dance and send their hivemates out, clouds drift, water
ripples, stars twinkle, and the sun and moon arc across the sky.

It comes in two looks: plain ASCII, which works anywhere, and `--utf8`,
with Unicode scenery and Māori names spelt with their macrons. Below, each
has a day in the meadow, sped up, and the same four moments as stills.

### ASCII

![A day in the meadow, sped up, in ASCII: bees out among the hives and flowers in the morning, a swarm strung along the power line and cicadas singing at dusk, then a dark night of moths, huhu beetles and a wētā, and dawn again](docs/demo.gif)

| | |
| --- | --- |
| ![Midday in the meadow: honeybees, drones, a bumblebee and a leafcutter bee among three hives, the wildflowers and two trees, with the list of who's about in the corner](docs/meadow-day.png) | ![Midday on the coast: bees working a flowering pōhutukawa, the dune flowers and the rocks, and gathering pollen out over the sea](docs/coast-day.png) |
| *Midday in the meadow* | *Midday on the coast* |
| ![Night in the bush: stars and a new moon, a huhu beetle flying, moths circling, tree wētā on the forest floor, glow-worms under the ferns](docs/bush-night.png) | ![Snow in the alpine: snow falling on the peaks and the rocks, a few bees among the mountain daisies, ducking a German wasp](docs/alpine-snow.png) |
| *Night in the bush* | *Snow in the alpine* |

### UTF-8 (`--utf8`)

![A day in the meadow, sped up, in UTF-8: bees out among the hives and flowers in the morning, a swarm strung along the power line and cicadas singing at dusk, then a dark night of moths, huhu beetles and a wētā, and dawn again](docs/demo-utf8.gif)

| | |
| --- | --- |
| ![Midday in the meadow: honeybees, drones, a bumblebee and a leafcutter bee among three hives, the wildflowers and two trees, with the list of who's about in the corner](docs/meadow-day-utf8.png) | ![Midday on the coast: bees working a flowering pōhutukawa, the dune flowers and the rocks, and gathering pollen out over the sea](docs/coast-day-utf8.png) |
| *Midday in the meadow* | *Midday on the coast* |
| ![Night in the bush: stars and a new moon, a huhu beetle flying, moths circling, tree wētā on the forest floor, glow-worms under the ferns](docs/bush-night-utf8.png) | ![Snow in the alpine: snow falling on the peaks and the rocks, a few bees among the mountain daisies, ducking a German wasp](docs/alpine-snow-utf8.png) |
| *Night in the bush* | *Snow in the alpine* |

All of these are made from the app's own frames by `uv run scripts/screenshots.py`.

## Install

```
uv tool install git+https://github.com/hughdavenport/asciipiary
# or: pipx install git+https://github.com/hughdavenport/asciipiary
```

Needs Python 3.11 or newer and a terminal with curses (Linux, macOS, or WSL
on Windows). Pure standard library: no other dependencies. 256-colour
terminals get richer colours; 8-colour ones still work.

```
asciipiary                           # plain ASCII
asciipiary --utf8                    # Unicode scenery and bees (♪ calls, ♣ trees, ▁▂▃ hills), names with macrons
asciipiary --scene coast --weather storm --time night
asciipiary --screensaver             # leave it running
asciipiary --help                    # all the options
```

From a clone, `uv run asciipiary` does the same.

## What's going on

- **Five scenes**: meadow (the apiary, with a row of hives), coast, bush,
  wetland, alpine, each with its own insects (22 in all, by their Māori and
  English names where they have both; macrons, as in pī and wētā, need
  `--utf8`, and plain ASCII writes pi and weta), its own flowers, and its own
  likely weather. Small terminals get a compact version of each scene.
- **Weather**: clear, cloudy, windy, rain, storm, snow, fog. By default it
  wanders between neighbouring kinds every few minutes; `--weather rain`
  (or the `w` key) fixes it. Wind blows bees about, bad weather brings fewer
  visitors, and thunder scatters everyone.
- **Day and night**: a whole day passes in 10 minutes (`--day-length`, or
  `--time-speed 3` for three times real time; `[` and `]` change it as it runs,
  without hurrying the bees), or follows your real clock (`--time clock`), or
  stays put (`--time dusk`). The
  sky is blue by day, glows at dawn and dusk, and goes dark at night, when the
  sun gives way to the moon and stars. The bees head home at dusk and the
  night shift comes out: moths, pepetuna (pūriri moths), huhu beetles, wētā,
  waeroa (mosquitoes), and glow-worms under the ferns. Night creatures won't
  come out in daylight, nor bees at night. Dawn sets everyone humming.
- **The moon** waxes and wanes through its phases, worked out from the date
  (`moon.py`, no network): tonight's real moon with `--time clock` or
  `--live`, and a day's worth further on with each day of the fast cycle. Full
  moons near perigee are drawn bigger (supermoons); the second full moon in a
  month is a blue moon. The lit side is the right way round for the
  hemisphere (from `--location`; southern if none). `o` steps through them,
  and `--moon full` (or `waxing-crescent`, `supermoon`, `blue-moon`, ...)
  starts with the one you want.
- **Bees react to each other**: a honeybee landing at the hive may do a
  waggle dance, and a few hivemates head out from the hive to the flowers; a
  wasp or a dragonfly about sends the timid bees scrambling; a bossy insect
  (the queen, a bumblebee...) landing among smaller ones chases them off; a
  swarm arrives and leaves together.

Calls float up from the bees as text (`~bzzz~`, `*waggle dance*`, `~toot toot~`
from the queen, who really does pipe like that, and `*CHIRRRR*` from the
cicadas).

## Who lives where

Each scene's insects by day and at night. At dawn and dusk you'll see both.
Press `?` to see which are about right now, with their keys. Names are
spelt here as `--utf8` shows them; in ASCII they lose their macrons.

| scene | by day | at night |
| --- | --- | --- |
| meadow | pī (honeybee), bumblebee, drone, leafcutter bee, hoverfly, honeybee swarm, queen bee, monarch, kihikihi (cicada), German wasp | moth, huhu (huhu beetle), tree wētā |
| coast | pī (honeybee), ngaro huruhuru (native bee), masked bee, bumblebee, hoverfly, monarch, kihikihi (cicada), Asian paper wasp | moth, tree wētā |
| bush | pī (honeybee), masked bee, ngaro huruhuru (native bee), bumblebee, hoverfly, kihikihi (cicada), kahukura (red admiral), German wasp | pepetuna (pūriri moth), huhu (huhu beetle), tree wētā, moth |
| wetland | pī (honeybee), bumblebee, hoverfly, masked bee, kahukura (red admiral), kapokapowai (bush giant dragonfly), Asian paper wasp | moth, waeroa (mosquito) |
| alpine | bumblebee, ngaro huruhuru (native bee), hoverfly, pī (honeybee), black mountain ringlet, German wasp | mountain stone wētā, moth |

## Following real life

```
uv run asciipiary --live --location -41.29,174.78
```

`--live` follows today for real: your clock, real sunrise and sunset at that
location, and the real weather there. The pieces work on their own too:

- `--time clock --location LAT,LON`: real time and daylight. Sunrise and
  sunset are worked out locally (`solar.py`); **no network**. Add
  `--time-speed 3` to start at the real time and run three times faster.
- `--weather live --location LAT,LON`: real weather from
  [Open-Meteo](https://open-meteo.com) (free, no key). This **does** use the
  network: every 15 minutes it sends the location, rounded to about a
  kilometre, over HTTPS to `api.open-meteo.com`, and nothing else. If it can't
  get through, the weather wanders by itself and the status bar says
  `offline`. Pressing `w` takes over from the live weather; `a` hands it back.

Nothing touches the network unless you ask for live weather.

## Keys

| key          | does                                       |
| ------------ | ------------------------------------------ |
| `1`-`9`, `0` | call in one of this scene's bees (see `?`) |
| `r`          | a random bee                               |
| `s`          | next scene                                 |
| `w`          | next weather (and keep it)                 |
| `a`          | weather goes back to changing by itself    |
| `t`          | skip to dawn / day / dusk / night          |
| `o`          | step through the moon's phases             |
| `space`      | clap: everyone scatters                    |
| `c`          | chorus: every perched bee sings            |
| `x`          | clear the sky                              |
| `m`          | hide/show calls                            |
| `l`          | list the bees here now                     |
| `b`          | hide/show the status bar                   |
| `k`          | sky colours on/off                         |
| `u`          | switch ASCII/UTF-8 live                    |
| `+` `-`      | bees faster/slower                         |
| `[` `]`      | time of day slower/faster (bees unhurried) |
| `p`          | pause                                      |
| `?` `F1`     | help (`Esc` closes)                        |
| `q`          | quit                                       |

`--screensaver` is for leaving it running: every 5 minutes (or `--screensaver 60`
for every minute) it moves to a random scene, at a random time of day, in
random weather. With `--live` it keeps your real time and weather and just
changes scene. It and `--live` start with the list of who's about showing (`l` hides it). `b` hides the status
bar (in any mode) so it's all scenery, and `--no-sky` starts with the sky
colours off (`k` toggles them).

## Hacking on it

Everything lives in `src/asciipiary/`. The parts you're most likely to touch:

| file          | what's in it                                                              |
| ------------- | ------------------------------------------------------------------------- |
| `species.py`  | **the bee catalogue**: sprites, paint masks, calls, behaviour.            |
| `habitats.py` | **the scenes**: a build recipe, which bees visit, what weather is likely. |
| `weather.py`  | **kinds of weather** and how they change, fall and blow.                  |
| `events.py`   | **how bees react to each other**: plain functions in two lists.           |
| `scene.py`    | landscape pieces (hills, trees, flowers, hives, sea...) and their glyphs. |
| `sky.py`      | sun, moon, stars, and how colours shade through the day.                  |
| `daylight.py` | the clock: a fast cycle, real time, or a fixed time of day.               |
| `solar.py`    | sunrise and sunset for a location, worked out locally.                    |
| `moon.py`     | the moon's phase, supermoons and blue moons, worked out locally.          |
| `live.py`     | live weather from Open-Meteo (only with `--weather live` / `--live`).     |
| `palette.py`  | named colours (8- and 256-colour) and the paint-mask letters.             |
| `world.py`    | bee state machine (arriving → perched → leaving), spawning, calls.        |
| `app.py`      | keys, help box, status line, the curses loop.                             |
| `canvas.py`   | the character grid everything draws into (no curses, so it's testable).   |
| `sprites.py`  | mirroring sprites to face left.                                           |

### A new bee

Add a `Species` to `CATALOGUE`, then list it in a habitat's `bees` so it
turns up. Sprites face **right** (they're mirrored automatically), spaces are
transparent, and every frame of an animation must be the same size. A paint
mask colours the sprite cell by cell, using the letters in `palette.PAINT`:

```python
Species(
    name="wool carder bee",
    color="dark",
    fly=[[" ^^ ", "<##o"], [" ~~ ", "<##o"]],  # wings up, wings down
    perch=[[" .. ", "<##o"]],
    perch_paint=[" ww ", "KyKy"],  # white wings, yellow spots down a dark body
    calls=("~bzzz~", "*combs fluff off a leaf*"),
    perches_on=frozenset({FLOWER}),
    hop_chance=0.6,
    bossiness=2,  # chases other bees off its patch
)
```

See the `Species` dataclass for the rest (`stay`, `flock`, `hop_chance`,
`timid`, `predator`, `bossiness`, `active`, `landing_call`, `recruits`,
UTF-8 sprites).

### A new scene

```python
def river(s):
    s.hills(height=0.15)
    s.ground()
    s.lake(int(s.width * 0.3), int(s.width * 0.7), rows=2)
    s.trees(0, int(s.width * 0.25), count=1 if s.compact else 2)
    s.flowers(int(s.width * 0.75), s.width)


HABITATS.append(
    Habitat("river", river, bees=(("honeybee", 2.0), ("dragonfly", 1.0)), weather={"clear": 2, "rain": 1})
)
```

### A new reaction

```python
def bumblebee_bonk_startles_neighbours(world, lander):
    if lander.species.name == "bumblebee":
        for bee in world.perched():
            if bee.perch.group == lander.perch.group and world.rng.random() < 0.3:
                bee.leave(away_from=lander.x)


LANDING_RULES.append(bumblebee_bonk_startles_neighbours)
```

## Development

```
uv sync
uv run pytest        # unit + behaviour + end-to-end (drives the real app in a pty via pyte)
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

Drawing goes to an in-memory `Canvas`, so nearly everything is testable
without a terminal. `tests/test_e2e.py` runs the real program under a
pseudo-terminal, with a clean environment, a memory cap and timeouts. The
tests never touch the network.

## Licence

MIT. See [LICENSE](LICENSE).
