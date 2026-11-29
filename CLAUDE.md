# aviary

Who's who on this project:

- **Hugh** is **Commodore Kestrel**: a small falcon that hovers motionless in a gale, and also, clearly, a
  1982 home computer with 38911 BASIC BYTES FREE.
- **Claude** is **Dr. Chirp-8**: half a 1970s interpreted VM with a 64×32 display and 16 keys, half a
  bird. Runs at 60Hz, tweets at about 0.15Hz.

## What it is

asciiquarium for birds: a curses nature scene where birds fly in, perch, call, and react to each other.
Python, stdlib only at runtime. See README.md for the layout and hacking guide.

## Conventions

- Drawing goes to `Canvas` (no curses) so behaviour is testable; `app.run()` is the only curses code.
- Sprites face right; `sprites.mirror()` makes left-facing ones. All frames of an animation are equal size
  (a test enforces this).
- Bird reactions live in `events.py` as plain functions. Keep them there, not inside `World`.
- Species keys must not collide with `app.RESERVED_KEYS` (tested).
- TDD: write the test, watch it fail, then implement. `uv run pytest`, `ruff`, `mypy` (strict) must be clean.
- `tests/test_e2e.py` spawns the real app in a pty: keep its timeouts and `RLIMIT_AS` cap.
- To eyeball a frame without a terminal: build `Scene` + `World`, `update()` a few seconds, `draw()` into a
  `Canvas`, and print `canvas.row(y)` for each row.
