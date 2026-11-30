# asciiviary

asciiquarium, but birds. A little New Zealand nature scene for your
terminal. Birds fly in, perch, call out, and leave; the weather changes;
the day turns to night and the night creatures come out.

Quick start:

```
uv tool install git+https://github.com/hughdavenport/asciiviary && asciiviary
```

It's all animated: wings flap, birds hop between perches and call to each
other, clouds drift, water ripples, stars twinkle, and the sun and moon arc
across the sky.

It comes in two looks: plain ASCII, which works anywhere, and `--utf8`,
with Unicode scenery and Māori names spelt with their macrons. Below, each
has a day in the meadow, sped up, and the same four moments as stills.

### ASCII

![A day in the meadow, sped up, in ASCII: pink dawn, birds flying in to perch and call, a cloudy day, a black night with the moon, bats and ruru, and dawn again](docs/demo.gif)

| | |
| --- | --- |
| ![Dawn in the meadow under pink clouds: starlings, sparrows, kererū, pīwakawaka, a pūkeko and a tūī, and a ruru heading home](docs/meadow-dawn.png) | ![Midday on the coast: sparrows and tarāpunga in a flowering pōhutukawa, a karoro and a tākapu overhead, a kawau at sea, a tōrea on the shore](docs/coast-day.png) |
| *Dawn in the meadow* | *Midday on the coast* |
| ![Night in the bush: stars and a last-quarter moon, pekapeka flying, ruru in the trees, kiwi and kākāpō on the forest floor, glow-worms under the ferns](docs/bush-night.png) | ![Snow in the alpine: snow falling on the peaks, kea, pīwauwau, a pīhoihoi and a karoro by the tarn](docs/alpine-snow.png) |
| *Night in the bush* | *Snow in the alpine* |

### UTF-8 (`--utf8`)

![A day in the meadow, sped up, in UTF-8: pink dawn, birds flying in to perch and call, a cloudy day, a black night with the moon, bats and ruru, and dawn again](docs/demo-utf8.gif)

| | |
| --- | --- |
| ![Dawn in the meadow under pink clouds: starlings, sparrows, kererū, pīwakawaka, a pūkeko and a tūī, and a ruru heading home](docs/meadow-dawn-utf8.png) | ![Midday on the coast: sparrows and tarāpunga in a flowering pōhutukawa, a karoro and a tākapu overhead, a kawau at sea, a tōrea on the shore](docs/coast-day-utf8.png) |
| *Dawn in the meadow* | *Midday on the coast* |
| ![Night in the bush: stars and a last-quarter moon, pekapeka flying, ruru in the trees, kiwi and kākāpō on the forest floor, glow-worms under the ferns](docs/bush-night-utf8.png) | ![Snow in the alpine: snow falling on the peaks, kea, pīwauwau, a pīhoihoi and a karoro by the tarn](docs/alpine-snow-utf8.png) |
| *Night in the bush* | *Snow in the alpine* |

## Install

```
uv tool install git+https://github.com/hughdavenport/asciiviary
# or: pipx install git+https://github.com/hughdavenport/asciiviary
```

Needs Python 3.11 or newer and a terminal with curses (Linux, macOS, or WSL
on Windows). Pure standard library: no other dependencies. 256-colour
terminals get richer colours; 8-colour ones still work.

```
asciiviary                           # plain ASCII
asciiviary --utf8                    # Unicode scenery and birds (♪ calls, ♣ trees, ▁▂▃ hills), names with macrons
asciiviary --scene coast --weather storm --time night
asciiviary --screensaver             # leave it running
asciiviary --help                    # all the options
```

From a clone, `uv run asciiviary` does the same.

## What's going on

- **Five scenes**: meadow, coast, bush, wetland, alpine, each with its own
  birds (35 species in all, by their Māori and English names; macrons, as in
  tūī and kererū, need `--utf8`, and plain ASCII writes tui and kereru) and its own likely weather. Small terminals get a
  compact version of each scene.
- **Weather**: clear, cloudy, windy, rain, storm, snow, fog. By default it
  wanders between neighbouring kinds every few minutes; `--weather rain`
  (or the `w` key) fixes it. Wind blows birds about, bad weather brings fewer
  visitors, and thunder scatters everyone.
- **Day and night**: a whole day passes in 10 minutes (`--day-length`, or
  `--time-speed 3` for three times real time; `[` and `]` change it as it runs,
  without hurrying the birds), or follows your real clock (`--time clock`), or
  stays put (`--time dusk`). The
  sky is blue by day, glows at dawn and dusk, and goes dark at night, when the
  sun gives way to the moon and stars. Day birds head home at dusk and the
  night creatures come out: ruru, kiwi, kākāpō, kororā, tītī, matuku-hūrepo,
  pekapeka (bats), and glow-worms under the ferns. Night creatures won't come
  out in daylight, nor day birds at night. Dawn brings a chorus.
- **The moon** waxes and wanes through its phases, worked out from the date
  (`moon.py`, no network): tonight's real moon with `--time clock` or
  `--live`, and a day's worth further on with each day of the fast cycle. Full
  moons near perigee are drawn bigger (supermoons); the second full moon in a
  month is a blue moon. The lit side is the right way round for the
  hemisphere (from `--location`; southern if none). `o` steps through them.
- **Birds react to each other**: a harrier or falcon overhead sends timid
  birds scrambling; a bossy bird (tui, kākā, kea, black-backed gull...) landing
  in a tree chases smaller species off it; flocks arrive and leave together.

Calls float up from the birds as text (`~chirp~`, `*click*`, `*BOOM*`).

## Who lives where

Each scene's birds by day and at night. At dawn and dusk you'll see both.
Press `?` to see which are about right now, with their keys. Names are
spelt here as `--utf8` shows them; in ASCII they lose their macrons.

| scene | by day | at night |
| --- | --- | --- |
| meadow | sparrow, pīwakawaka (fantail), tūī, kererū (NZ pigeon), mallard, starling, pūkeko, kāhu (harrier) | ruru (morepork), pekapeka (long-tailed bat), little owl |
| coast | tarāpunga (red-billed gull), karoro (black-backed gull), tōrea (oystercatcher), kawau (shag), tākapu (gannet), kōtare (kingfisher), sparrow, kāhu (harrier) | kororā (little penguin), tītī (sooty shearwater), ōi (grey-faced petrel) |
| bush | tūī, korimako (bellbird), kererū (NZ pigeon), pīwakawaka (fantail), miromiro (tomtit), kākā | ruru (morepork), kiwi, kākāpō, pekapeka (long-tailed bat) |
| wetland | mallard, kakīānau (black swan), pūkeko, matuku moana (white-faced heron), kōtare (kingfisher), pīwakawaka (fantail), kāhu (harrier) | matuku-hūrepo (bittern), pekapeka (long-tailed bat), pāteke (brown teal), pūweto (spotless crake) |
| alpine | kea, pīwauwau (rock wren), pīhoihoi (pipit), karoro (black-backed gull), kārearea (falcon), kāhu (harrier) | kākāpō, roroa (great spotted kiwi) |

## Following real life

```
uv run asciiviary --live --location -41.29,174.78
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

| key           | does                                         |
| ------------- | -------------------------------------------- |
| `1`-`9`, `0`  | call in one of this scene's birds (see `?`)  |
| `r`           | a random bird                                |
| `s`           | next scene                                   |
| `w`           | next weather (and keep it)                   |
| `a`           | weather goes back to changing by itself      |
| `t`           | skip to dawn / day / dusk / night            |
| `o`           | step through the moon's phases               |
| `space`       | clap: everyone scatters                      |
| `c`           | chorus: every perched bird sings             |
| `x`           | clear the sky                                |
| `m`           | hide/show calls                              |
| `l`           | list the birds here now                      |
| `b`           | hide/show the status bar                     |
| `k`           | sky colours on/off                           |
| `u`           | switch ASCII/UTF-8 live                      |
| `+` `-`       | birds faster/slower                          |
| `[` `]`       | time of day slower/faster (birds unhurried)  |
| `p`           | pause                                        |
| `?` `F1`      | help (`Esc` closes)                          |
| `q`           | quit                                         |

`--screensaver` is for leaving it running: every 5 minutes (or `--screensaver 60`
for every minute) it moves to a random scene, at a random time of day, in
random weather. With `--live` it keeps your real time and weather and just
changes scene. It and `--live` start with the list of who's about showing (`l` hides it). `b` hides the status
bar (in any mode) so it's all scenery, and `--no-sky` starts with the sky
colours off (`k` toggles them).

## Hacking on it

Everything lives in `src/asciiviary/`. The parts you're most likely to touch:

| file          | what's in it                                                                 |
| ------------- | ---------------------------------------------------------------------------- |
| `species.py`  | **the bird catalogue**: sprites, paint masks, calls, behaviour.             |
| `habitats.py` | **the scenes**: a build recipe, which birds visit, what weather is likely.  |
| `weather.py`  | **kinds of weather** and how they change, fall and blow.                    |
| `events.py`   | **how birds react to each other**: plain functions in two lists.            |
| `scene.py`    | landscape pieces (hills, trees, sea, rocks...) and the glyphs they use.     |
| `sky.py`      | sun, moon, stars, and how colours shade through the day.                    |
| `daylight.py` | the clock: a fast cycle, real time, or a fixed time of day.                  |
| `solar.py`    | sunrise and sunset for a location, worked out locally.                       |
| `moon.py`     | the moon's phase, supermoons and blue moons, worked out locally.             |
| `live.py`     | live weather from Open-Meteo (only with `--weather live` / `--live`).        |
| `palette.py`  | named colours (8- and 256-colour) and the paint-mask letters.               |
| `world.py`    | bird state machine (arriving → perched → leaving), spawning, calls.          |
| `app.py`      | keys, help box, status line, the curses loop.                                |
| `canvas.py`   | the character grid everything draws into (no curses, so it's testable).      |
| `sprites.py`  | mirroring sprites to face left.                                              |

### A new bird

Add a `Species` to `CATALOGUE`, then list it in a habitat's `birds` so it
turns up. Sprites face **right** (they're mirrored automatically), spaces are
transparent, and every frame of an animation must be the same size. A paint
mask colours the sprite cell by cell, using the letters in `palette.PAINT`:

```python
Species(
    name="takahe",
    color="blue",
    fly=[["  (o>", "<(##)", " / \\ "], ["  (o>", "<(##)", "  |  "]],  # walking frames
    perch=[["  (o>", "<(##)", " / \\ "]],
    perch_paint=["  Brr", "GBBBB", " r r "],  # blue head, red beak, green back, red legs
    calls=("*oomf*", "~coo-eet~"),
    perches_on=frozenset({GROUND}),
    flightless=True,
    speed=3.0,
)
```

See the `Species` dataclass for the rest (`stay`, `flock`, `hop_chance`,
`timid`, `predator`, `bossiness`, `active`, `landing_call`, UTF-8 sprites).

### A new scene

```python
def river(s):
    s.hills(height=0.15)
    s.ground()
    s.lake(int(s.width * 0.3), int(s.width * 0.7), rows=2)
    s.trees(0, int(s.width * 0.25), count=1 if s.compact else 2)


HABITATS.append(
    Habitat("river", river, birds=(("duck", 2.0), ("heron", 1.0)), weather={"clear": 2, "rain": 1})
)
```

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
pseudo-terminal, with a clean environment, a memory cap and timeouts. The
tests never touch the network.

## Licence

MIT. See [LICENSE](LICENSE).
