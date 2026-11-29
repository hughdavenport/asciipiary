# asciiviary

Who's who on this project:

- **Hugh** is **Commodore Kestrel**: a small falcon that hovers motionless in a gale, and also, clearly, a
  1982 home computer with 38911 BASIC BYTES FREE.
- **Claude** is **Dr. Chirp-8**: half a 1970s interpreted VM with a 64×32 display and 16 keys, half a
  bird. Runs at 60Hz, tweets at about 0.15Hz.

## What it is

asciiquarium for birds: a curses NZ nature scene where birds fly in, perch, call, and react to each other,
with five scenes, changing weather and a day/night cycle. Python, stdlib only at runtime. See README.md for
the layout and hacking guide.

## Conventions

- Drawing goes to `Canvas` (no curses) so behaviour is testable; `app.run()` is the only curses code.
- Render order (see `Aviary.render`): landscape, clouds, water, shade for time of day, sky (sun/moon/stars
  into empty cells only), fog/rain/snow/lightning, birds, calls.
- Sprites face right; `sprites.mirror()` makes left-facing ones. All frames of an animation are equal size,
  UTF-8 sprites match ASCII sizes, and paint masks match sprite sizes (all tested).
- Bird reactions live in `events.py` as plain functions. Keep them there, not inside `World`.
- Species are data in `species.py`; scenes are data in `habitats.py`; weather kinds are data in
  `weather.py`. Prefer adding data over adding special cases.
- ASCII and UTF-8 layouts of a scene must be identical (tested), so `u` keeps birds on their perches: don't
  draw from `scene.rng` in ways that depend on the charset.
- Things drawn over water must be in `scene.solid` or be non-water glyphs, or animated water repaints them.
- Bird keys are 1-9,0 for the current habitat's `birds`, in order. Letters are controls.
- `World` defaults to clear weather and daytime so tests are predictable; the app defaults to random
  weather and the fast cycle.
- TDD: write the test, watch it fail for the right reason, then implement. `uv run pytest`, `ruff`, `mypy`
  (strict) must be clean.
- `tests/test_e2e.py` spawns the real app in a pty: keep its timeouts and `RLIMIT_AS` cap.
- To eyeball a frame without a terminal: build `Scene` + `World`, `update()` a few seconds, `draw()` into a
  `Canvas`, and print `canvas.row(y)` for each row. Or drive the real app with the e2e `Terminal` helper
  (`PYTHONPATH=.` so `tests` imports).
