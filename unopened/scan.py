"""Read a folder and find out, through Spotlight, what was ever opened."""
from __future__ import annotations

import os
import plistlib
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

OPENED, NEVER, UNKNOWN = "opened", "never", "unknown"
KEYS = ("kMDItemLastUsedDate", "kMDItemUseCount", "kMDItemDateAdded")
UNFINISHED = {".crdownload", ".download", ".part", ".partial"}
BATCH = 200

@dataclass
class Item:
    name: str
    size: int
    added: datetime
    status: str
    is_dir: bool = False


def read_metadata(paths: list[str]) -> list[dict | None]:
    """Ask Spotlight about each path. None means it could not answer."""
    if not paths:
        return []
    command = ["mdls", "-plist", "-"]
    for key in KEYS:
        command += ["-name", key]
    result = subprocess.run(command + paths, capture_output=True)
    if result.returncode == 0:
        try:
            found = plistlib.loads(result.stdout)
            found = found if isinstance(found, list) else [found]
            if len(found) == len(paths):
                return found
        except (plistlib.InvalidFileException, ValueError, OverflowError):
            pass
        except Exception as error:  # expat's error type is not public
            if type(error).__name__ != "ExpatError":
                raise
    # One missing file makes mdls fail for the whole batch, so split and retry.
    if len(paths) == 1:
        return [None]
    middle = len(paths) // 2
    return read_metadata(paths[:middle]) + read_metadata(paths[middle:])


def opened_inside(folder: str) -> bool | None:
    """Has anything inside this folder been opened? None means can't tell."""
    result = subprocess.run(
        ["mdfind", "-count", "-onlyin", folder,
         'kMDItemLastUsedDate == "*" || kMDItemLastUsedDate > 0'],
        capture_output=True, text=True)
    count = result.stdout.strip()
    if result.returncode != 0 or not count.isdigit():
        return None
    return int(count) > 0


def folder_size(folder: str) -> int:
    total = 0
    for root, _, files in os.walk(folder):
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                pass
    return total


def scan(folder: Path) -> list[Item]:
    entries = [
        entry for entry in os.scandir(folder)
        if not entry.name.startswith(".")
        and os.path.splitext(entry.name)[1].lower() not in UNFINISHED
    ]
    batches = [entries[i:i + BATCH] for i in range(0, len(entries), BATCH)]

    def build(entry: os.DirEntry, meta: dict | None) -> Item | None:
        try:
            info = entry.stat(follow_symlinks=False)
        except OSError:
            return None  # moved or deleted while we were looking
        meta = meta or {}
        is_dir = entry.is_dir(follow_symlinks=False)
        # For files Spotlight has not indexed, macOS fills in a made-up last-used
        # date. A real one always comes with a use count.
        if "kMDItemLastUsedDate" in meta and "kMDItemUseCount" in meta:
            status = OPENED
        elif "kMDItemLastUsedDate" in meta or "kMDItemDateAdded" not in meta:
            status = UNKNOWN
        elif is_dir:
            status = {True: OPENED, False: NEVER, None: UNKNOWN}[opened_inside(entry.path)]
        else:
            status = NEVER
        added = meta.get("kMDItemDateAdded")
        if added is None:
            added = datetime.fromtimestamp(
                getattr(info, "st_birthtime", info.st_mtime), timezone.utc)
        elif added.tzinfo is None:
            added = added.replace(tzinfo=timezone.utc)
        size = folder_size(entry.path) if is_dir else info.st_size
        return Item(entry.name, size, added, status, is_dir)

    with ThreadPoolExecutor(max_workers=4) as pool:
        metas = pool.map(lambda batch: read_metadata([e.path for e in batch]), batches)
        flat = [meta for batch in metas for meta in batch]
        return [item for item in pool.map(build, entries, flat) if item]
