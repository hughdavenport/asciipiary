"""Run the real program in a pseudo-terminal and read the screen with pyte."""

import fcntl
import os
import pty
import re
import select
import signal
import struct
import subprocess
import sys
import termios
import time
from collections.abc import Callable

import pyte

COLS, ROWS = 100, 30


# Starts the app under a hard memory ceiling, in case anything ever runs away. The limit is
# set inside the child rather than with preexec_fn, which can deadlock when the test process
# has threads (as pytest-xdist workers do).
LAUNCH = (
    "import resource, runpy, sys; "
    "resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30)); "
    "sys.argv[0] = 'asciiviary'; "
    "runpy.run_module('asciiviary', run_name='__main__', alter_sys=True)"
)


class Terminal:
    def __init__(self, *args: str) -> None:
        self.screen = pyte.Screen(COLS, ROWS)
        self.stream = pyte.ByteStream(self.screen)
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
        # A clean environment, so nothing from the test run (pytest-xdist adds its own variables)
        # can change how curses behaves.
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "TERM": "xterm-256color",
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
        }
        self.proc = subprocess.Popen(
            [sys.executable, "-c", LAUNCH, *args],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            env=env,
            start_new_session=True,
        )
        os.close(slave)
        self.master = master

    def pump(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            ready, _, _ = select.select([self.master], [], [], left)
            if ready:
                try:
                    data = os.read(self.master, 65536)
                except OSError:
                    return
                if not data:
                    return
                self.stream.feed(data)

    def wait_for(self, check: Callable[[], bool], timeout: float = 15.0) -> bool:
        """Keep reading the screen until `check()` is true (or time runs out). True if it came true."""
        end = time.monotonic() + timeout
        while not check():
            if time.monotonic() > end or self.proc.poll() is not None:
                return check()
            self.pump(0.1)
        return True

    def status(self) -> str:
        return self.screen.display[self.screen.lines - 1]

    def resize(self, cols: int, rows: int) -> None:
        """Resize the pty and tell the app, as a terminal emulator would."""
        fcntl.ioctl(self.master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        self.screen.resize(rows, cols)
        self.proc.send_signal(signal.SIGWINCH)

    def send(self, keys: bytes) -> None:
        os.write(self.master, keys)

    def text(self) -> str:
        return "\n".join(self.screen.display)

    def quit(self) -> None:
        self.send(b"q")
        self.wait_for(lambda: self.proc.poll() is not None)

    def close(self) -> int:
        try:
            return self.proc.wait(timeout=10)
        finally:
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait(timeout=5)
            os.close(self.master)


# Each test waits for what it expects to see, rather than sleeping a fixed time,
# so a slow machine (or a busy parallel test run) only makes them slower, not fail.


def test_runs_shows_help_spawns_birds_and_quits_cleanly() -> None:
    term = Terminal("--seed", "3", "--no-spawn")
    try:
        assert term.wait_for(lambda: "? help" in term.status()), (term.proc.poll(), term.text())
        assert re.search(r"\b0 birds", term.status())

        term.send(b"6")  # a flock of starlings
        assert term.wait_for(lambda: not re.search(r"\b0 birds", term.status())), term.status()

        term.send(b"?")
        assert term.wait_for(lambda: "[1] sparrow" in term.text())
        term.quit()
    finally:
        code = term.close()
    assert code == 0


def test_utf8_flag_draws_unicode_scenery() -> None:
    term = Terminal("--seed", "3", "--utf8")
    try:
        assert term.wait_for(lambda: any(ord(ch) > 127 for ch in term.text()))
        term.quit()
    finally:
        code = term.close()
    assert code == 0


def test_resizing_the_terminal_redraws_to_fit() -> None:
    term = Terminal("--seed", "3", "--no-spawn")
    try:
        assert term.wait_for(lambda: "asciiviary" in term.status())
        term.send(b"6")
        for cols, rows in [(60, 18), (140, 40), (20, 6), (100, 30)]:
            term.resize(cols, rows)

            def redrawn(cols: int = cols, rows: int = rows) -> bool:
                lines = term.screen.display
                # The status bar is on the new last row, and the ground spans the full new width.
                return "asciiviary" in lines[rows - 1] and len(lines[rows - 2].rstrip()) == cols

            assert term.wait_for(redrawn), (cols, rows, term.screen.display[rows - 2 :])
            assert term.proc.poll() is None, f"crashed at {cols}x{rows}"
        term.quit()
    finally:
        code = term.close()
    assert code == 0


def test_scene_weather_and_time_flags() -> None:
    term = Terminal("--seed", "3", "--scene", "coast", "--weather", "rain", "--time", "night")
    try:
        assert term.wait_for(lambda: all(w in term.status() for w in ("coast", "night", "rain"))), (
            term.status()
        )
        assert term.wait_for(lambda: sum(term.text().count(ch) for ch in "|\\/") > 10)  # it's raining
        term.send(b"w")
        assert term.wait_for(lambda: "storm" in term.status())  # rain -> storm is next in the list
        term.quit()
    finally:
        code = term.close()
    assert code == 0


def test_b_hides_the_status_bar_and_the_ground_fills_its_place() -> None:
    term = Terminal("--seed", "3", "--screensaver")
    try:
        assert term.wait_for(lambda: "help" in term.status())
        term.send(b"b")
        assert term.wait_for(lambda: "help" not in term.status())
        assert term.status().strip()  # the grass reaches the bottom row
        term.quit()
    finally:
        code = term.close()
    assert code == 0


def test_real_clock_and_daylight_at_a_location_without_any_network() -> None:
    term = Terminal("--seed", "3", "--time", "clock", "--location", "-33.87,151.21")
    try:
        assert term.wait_for(lambda: any(p in term.status() for p in ("dawn", "day", "dusk", "night")))
        assert "live" not in term.status() and "fetching" not in term.status()
        term.quit()
    finally:
        code = term.close()
    assert code == 0
