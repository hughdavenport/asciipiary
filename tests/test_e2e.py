"""Run the real program in a pseudo-terminal and read the screen with pyte."""

import fcntl
import os
import pty
import re
import resource
import select
import signal
import struct
import subprocess
import sys
import termios
import time

import pyte

COLS, ROWS = 100, 30


def _limit_resources() -> None:
    # A hard ceiling, in case anything ever runs away.
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))


class Terminal:
    def __init__(self, *args: str) -> None:
        self.screen = pyte.Screen(COLS, ROWS)
        self.stream = pyte.ByteStream(self.screen)
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
        env = dict(os.environ, TERM="xterm-256color", LANG="C.UTF-8", LC_ALL="C.UTF-8")
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "asciiviary", *args],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            env=env,
            preexec_fn=_limit_resources,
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

    def resize(self, cols: int, rows: int) -> None:
        """Resize the pty and tell the app, as a terminal emulator would."""
        fcntl.ioctl(self.master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        self.screen.resize(rows, cols)
        self.proc.send_signal(signal.SIGWINCH)

    def send(self, keys: bytes) -> None:
        os.write(self.master, keys)

    def text(self) -> str:
        return "\n".join(self.screen.display)

    def close(self) -> int:
        try:
            return self.proc.wait(timeout=5)
        finally:
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait(timeout=5)
            os.close(self.master)


def test_runs_shows_help_spawns_birds_and_quits_cleanly() -> None:
    term = Terminal("--seed", "3", "--no-spawn")
    try:
        term.pump(1.0)
        assert "? help" in term.text()
        assert re.search(r"\b0 birds", term.text())

        term.send(b"6")  # a flock of starlings
        term.pump(1.0)
        assert not re.search(r"\b0 birds", term.text())

        term.send(b"?")
        term.pump(0.5)
        assert "[1] sparrow" in term.text()

        term.send(b"q")
        term.pump(1.0)
    finally:
        code = term.close()
    assert code == 0


def test_utf8_flag_draws_unicode_scenery() -> None:
    term = Terminal("--seed", "3", "--utf8")
    try:
        term.pump(1.0)
        assert any(ord(ch) > 127 for ch in term.text())
        term.send(b"q")
        term.pump(1.0)
    finally:
        code = term.close()
    assert code == 0


def test_resizing_the_terminal_redraws_to_fit() -> None:
    term = Terminal("--seed", "3", "--no-spawn")
    try:
        term.pump(1.0)
        term.send(b"6")
        term.pump(0.5)
        for cols, rows in [(60, 18), (140, 40), (20, 6), (100, 30)]:
            term.resize(cols, rows)
            term.pump(1.0)
            assert term.proc.poll() is None, f"crashed at {cols}x{rows}"
            lines = term.screen.display
            assert "asciiviary" in lines[rows - 1], f"status line not on the last row at {cols}x{rows}"
            # The ground spans the full new width.
            assert len(lines[rows - 2].rstrip()) == cols, (cols, rows, lines[rows - 2])
        term.send(b"q")
        term.pump(1.0)
    finally:
        code = term.close()
    assert code == 0


def test_scene_weather_and_time_flags() -> None:
    term = Terminal("--seed", "3", "--scene", "coast", "--weather", "rain", "--time", "night")
    try:
        term.pump(1.5)
        text = term.text()
        status = term.screen.display[ROWS - 1]
        for word in ("coast", "night", "rain"):
            assert word in status, status
        assert sum(text.count(ch) for ch in "|\\/") > 10  # it's raining
        term.send(b"w")
        term.pump(0.5)
        assert "storm" in term.screen.display[ROWS - 1]  # rain -> storm is next in the list
        term.send(b"q")
        term.pump(1.0)
    finally:
        code = term.close()
    assert code == 0


def test_b_hides_the_status_bar_and_the_ground_fills_its_place() -> None:
    term = Terminal("--seed", "3", "--screensaver")
    try:
        term.pump(1.5)
        assert "help" in term.screen.display[ROWS - 1]
        term.send(b"b")
        term.pump(0.5)
        assert "help" not in term.screen.display[ROWS - 1]
        assert term.screen.display[ROWS - 1].strip()  # the grass reaches the bottom row
        term.send(b"q")
        term.pump(1.0)
    finally:
        code = term.close()
    assert code == 0


def test_real_clock_and_daylight_at_a_location_without_any_network() -> None:
    term = Terminal("--seed", "3", "--time", "clock", "--location", "-33.87,151.21")
    try:
        term.pump(1.5)
        status = term.screen.display[ROWS - 1]
        assert any(p in status for p in ("dawn", "day", "dusk", "night")), status
        assert "live" not in status and "fetching" not in status
        term.send(b"q")
        term.pump(1.0)
    finally:
        code = term.close()
    assert code == 0
