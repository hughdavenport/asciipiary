# asciipiary

Who's who on this project:

- **Hugh** is **Commodore Kestrel**: a small falcon that hovers motionless in a gale, and also, clearly, a
  1982 home computer with 38911 BASIC BYTES FREE.
- **Claude** is **Dr. Chirp-8**: half a 1970s interpreted VM with a 64×32 display and 16 keys, half a
  bee. Runs at 60Hz, buzzes at about 0.15Hz.

## What it is

asciiquarium for bees: a curses NZ nature scene where bees (and moths, wētā, wasps...) fly in, work the
flowers, dance at the hive, and react to each other,
with five scenes, changing weather and a day/night cycle. Python, stdlib only at runtime. See README.md for
the layout and hacking guide.

## Conventions

- Drawing goes to `Canvas` (no curses) so behaviour is testable; `app.run()` is the only curses code.
- Render order (see `Apiary.render`): landscape, clouds, water, shade for time of day, sky (sun/moon/stars
  into empty cells only), fog/rain/snow/lightning, bees, calls.
- Sprites face right; `sprites.mirror()` makes left-facing ones. All frames of an animation are equal size,
  UTF-8 sprites match ASCII sizes, and paint masks match sprite sizes (all tested).
- Bee reactions live in `events.py` as plain functions. Keep them there, not inside `World`.
- Species are data in `species.py`; scenes are data in `habitats.py`; weather kinds are data in
  `weather.py`. Prefer adding data over adding special cases.
- ASCII and UTF-8 layouts of a scene must be identical (tested), so `u` keeps bees on their perches: don't
  draw from `scene.rng` in ways that depend on the charset.
- Things drawn over water must be in `scene.solid` or be non-water glyphs, or animated water repaints them.
- Flowers (`Scene.flowers`) and hives (`Scene.hive`) are perch kinds `FLOWER` and `HIVE`. Hives are solid,
  footprint and all. A forager landing at a hive may waggle-dance (`events.py`, `Species.recruits`), sending
  hivemates out from it via `World.emerge`.
- A fork of asciiviary (the birds): the code says "bee" throughout, even for moths and wētā.
- Bee keys are 1-9,0 for the current habitat's `bees`, in order. Letters are controls.
- `World` defaults to clear weather and daytime so tests are predictable; the app defaults to random
  weather and the fast cycle.
- Released as a tool, so `requires-python = ">=3.11"` (not an exact pin); keep it working on 3.11-3.13:
  `for v in 3.11 3.12 3.13; do uv run --isolated --python $v pytest -q; done`.
- Nothing touches the network except `live.py`, and only when asked (`--weather live` / `--live`). It talks
  to one fixed HTTPS host, refuses redirects, caps responses, and trusts only two type-checked fields.
  Tests never touch the network.
- Sunsets can be past 24 (`solar.sun_times`): compare times of day round the clock, never as plain numbers.
- Counts of bees ("N bees", the `l` list) are of bees on screen (`World.about`).
- TDD: write the test, watch it fail for the right reason, then implement. `uv run pytest`, `ruff`, `mypy`
  (strict) must be clean.
- `tests/test_e2e.py` spawns the real app in a pty: keep its clean environment, `RLIMIT_AS` cap (set
  inside the child, never via `preexec_fn`), and condition-based waits rather than fixed sleeps.
- To eyeball a frame without a terminal: build `Scene` + `World`, `update()` a few seconds, `draw()` into a
  `Canvas`, and print `canvas.row(y)` for each row. Or drive the real app with the e2e `Terminal` helper
  (`PYTHONPATH=.` so `tests` imports).
