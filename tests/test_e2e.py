"""Run the real program in a pseudo-terminal and read the screen with pyte."""

import fcntl
import os
import pty
import resource
import select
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
            [sys.executable, "-m", "aviary", *args],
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
        assert "0 birds" in term.text()

        term.send(b"w")  # a flock of starlings
        term.pump(1.0)
        assert "0 birds" not in term.text()

        term.send(b"?")
        term.pump(0.5)
        assert "[s] sparrow" in term.text()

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
