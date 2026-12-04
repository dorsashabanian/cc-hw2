"""Queue stored as one name per line, safe for concurrent processes.

Every call takes an exclusive flock on a separate, permanent lock file
(queue.lock, next to the queue file) around the whole read-modify-write
cycle. The new queue content is written to a unique temp file in the same
directory and moved over queue.txt with os.replace, so readers never see
a half-written file. The lock is NOT taken on queue.txt itself because
os.replace swaps the inode and the lock would stay on the old file.
"""

from __future__ import annotations

import fcntl
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

MAX_NAME_LENGTH = 40
LOCK_NAME = "queue.lock"


@contextmanager
def _locked(path: Path):
    # A new file descriptor on every call, so threads do not share a lock fd.
    with open(path.with_name(LOCK_NAME), "a") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def _read_names(path: Path) -> list[str]:
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            content = handle.read()
    except FileNotFoundError:
        return []
    names = content.split("\n")
    if names and names[-1] == "":
        names.pop()
    return names


def _write_names(path: Path, names: list[str]) -> None:
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".queue-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as tmp:
            tmp.write("".join(name + "\n" for name in names))
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def join(path: str | Path, name: str) -> int:
    """Append one person and return the ticket number (queue length after join).

    Raises ValueError (file untouched, nothing created) if the stripped name
    is empty, longer than 40 characters, or the original name has a newline.
    """
    if "\n" in name or "\r" in name:
        raise ValueError("name must not contain a newline")
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("name must not be empty")
    if len(cleaned) > MAX_NAME_LENGTH:
        raise ValueError("name is too long")
    path = Path(path)
    with _locked(path):
        names = _read_names(path)
        names.append(cleaned)
        _write_names(path, names)
        return len(names)


def take(path: str | Path) -> str:
    """Remove and return the first name; LookupError if missing or empty."""
    path = Path(path)
    if not path.parent.exists():
        raise LookupError("queue is empty")
    with _locked(path):
        names = _read_names(path)
        if not names:
            raise LookupError("queue is empty")
        first = names.pop(0)
        _write_names(path, names)
        return first
