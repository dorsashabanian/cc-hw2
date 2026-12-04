"""UNLOCKED version used only to demonstrate the race condition.

To reproduce: copy over app/queue.py, rebuild, run tools/concurrent_join.py --drain.
Commit this version separately BEFORE committing the locked one.
The sleep widens the window between reading and writing (remove in final code).
"""
from __future__ import annotations

import time
from pathlib import Path


def join(path, name):
    if "\n" in name or "\r" in name:
        raise ValueError
    name = name.strip()
    if not name or len(name) > 40:
        raise ValueError
    path = Path(path)
    names = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    time.sleep(0.01)
    names.append(name)
    path.write_text("".join(n + "\n" for n in names), encoding="utf-8")
    return len(names)


def take(path):
    path = Path(path)
    names = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    if not names:
        raise LookupError
    time.sleep(0.01)
    first = names.pop(0)
    path.write_text("".join(n + "\n" for n in names), encoding="utf-8")
    return first
