"""Pick, sort and describe the unopened files."""
from __future__ import annotations

import os
import re
from collections import defaultdict
from datetime import datetime, timedelta

from .scan import NEVER, Item

def original_name(name: str) -> str:
    """'Report (2).pdf' and 'Report.pdf' are the same download."""
    stem, ext = os.path.splitext(name)
    return re.sub(r" ?\(\d+\)$", "", stem) + ext


def repeats(items: list[Item]) -> list[tuple[str, int]]:
    """Files downloaded more than once where no copy was ever opened."""
    groups: dict[str, list[Item]] = defaultdict(list)
    for item in items:
        if not item.is_dir:
            groups[original_name(item.name).lower()].append(item)
    found = [
        (original_name(group[0].name), len(group)) for group in groups.values()
        if len(group) > 1 and all(item.status == NEVER for item in group)
    ]
    return sorted(found, key=lambda pair: (-pair[1], pair[0].lower()))


def select(items: list[Item], now: datetime, older_than: int, sort: str) -> list[Item]:
    cutoff = now - timedelta(days=older_than)
    chosen = [i for i in items if i.status == NEVER and i.added <= cutoff]
    order = {
        "size": lambda i: (-i.size, i.name.lower()),
        "age": lambda i: (i.added, i.name.lower()),
        "name": lambda i: i.name.lower(),
    }
    return sorted(chosen, key=order[sort])


def human_size(size: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 999.5:
            return f"{size:.0f} {unit}" if unit == "B" or size >= 10 else f"{size:.1f} {unit}"
        size /= 1000
    return f"{size:.1f} TB"


def human_age(added: datetime, now: datetime) -> str:
    days = max(0, (now - added).days)
    for length, unit in ((365, "year"), (30, "month"), (1, "day")):
        if days >= length:
            count = days // length
            return f"{count} {unit}{'s' if count != 1 else ''}"
    return "today"
