from __future__ import annotations

import os
import pty
import select
import subprocess
import fcntl
import struct
import termios
from dataclasses import dataclass


@dataclass(frozen=True)
class CaptureResult:
    output: str
    returncode: int


def capture_command(
    command: list[str],
    cwd: str | None = None,
    columns: int = 120,
    rows: int = 40,
) -> CaptureResult:
    if not command:
        raise ValueError("command cannot be empty")

    master_fd, slave_fd = pty.openpty()
    _set_pty_size(slave_fd, columns=columns, rows=rows)
    env = os.environ.copy()
    env.setdefault("TERM", "xterm-256color")
    env.setdefault("COLORTERM", "truecolor")
    env.pop("NO_COLOR", None)
    env.setdefault("FORCE_COLOR", "1")
    env.setdefault("CLICOLOR_FORCE", "1")

    process = subprocess.Popen(
        command,
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=slave_fd,
        stderr=slave_fd,
        close_fds=True,
    )
    os.close(slave_fd)

    chunks: list[bytes] = []
    try:
        while True:
            ready, _, _ = select.select([master_fd], [], [], 0.1)
            if master_fd in ready:
                try:
                    chunk = os.read(master_fd, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                chunks.append(chunk)
            if process.poll() is not None and not ready:
                break
    finally:
        os.close(master_fd)

    return CaptureResult(
        output=b"".join(chunks).decode("utf-8", errors="replace"),
        returncode=process.wait(),
    )


def _set_pty_size(fd: int, columns: int, rows: int) -> None:
    size = struct.pack("HHHH", rows, columns, 0, 0)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, size)
