import os
import plistlib
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from unopened import scan

DAY = datetime(2024, 5, 1, 12)
KNOWN = {"kMDItemDateAdded": DAY}
USED = {**KNOWN, "kMDItemLastUsedDate": DAY, "kMDItemUseCount": 3}


class FakeSpotlight:
    """Stands in for mdls and mdfind, including mdls failing a whole batch."""

    def __init__(self, metadata, inside=None):
        self.metadata, self.inside, self.calls = metadata, inside or {}, 0

    def __call__(self, command, **_):
        if command[0] == "mdfind":
            name = os.path.basename(command[command.index("-onlyin") + 1])
            answer = self.inside.get(name, "0")
            return subprocess.CompletedProcess(command, 0 if answer else 1, stdout=answer or "")
        self.calls += 1
        names = [os.path.basename(p) for p in command[3 + 2 * len(scan.KEYS):]]
        if any(n not in self.metadata for n in names):
            return subprocess.CompletedProcess(command, 1, stdout=b"could not find it")
        return subprocess.CompletedProcess(
            command, 0, stdout=plistlib.dumps([self.metadata[n] for n in names]))


class ScanTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def scan(self, metadata, inside=None):
        self.spotlight = FakeSpotlight(metadata, inside)
        with mock.patch.object(scan.subprocess, "run", self.spotlight):
            return {i.name: i for i in scan.scan(self.folder)}

    def add(self, *names):
        for name in names:
            (self.folder / name).write_bytes(b"12345")

    def test_opened_never_and_unknown(self):
        self.add("used.pdf", "new.pdf", "blank.pdf")
        items = self.scan({"used.pdf": USED, "new.pdf": KNOWN, "blank.pdf": {}})
        self.assertEqual({n: i.status for n, i in items.items()},
                         {"used.pdf": "opened", "new.pdf": "never", "blank.pdf": "unknown"})
        self.assertEqual(items["new.pdf"].size, 5)
        self.assertEqual(items["new.pdf"].added, DAY.replace(tzinfo=timezone.utc))

    def test_made_up_date_on_unindexed_files_is_not_an_open(self):
        self.add("fresh.pdf")
        self.assertEqual(self.scan({"fresh.pdf": {"kMDItemLastUsedDate": DAY}})["fresh.pdf"].status,
                         "unknown")

    def test_one_bad_file_does_not_spoil_the_batch(self):
        names = [f"{n}.txt" for n in range(20)]
        self.add(*names, "gone.txt")
        items = self.scan({n: KNOWN for n in names})
        self.assertEqual(items.pop("gone.txt").status, "unknown")
        self.assertEqual({i.status for i in items.values()}, {"never"})

    def test_folders_look_inside(self):
        for name in ("touched", "untouched", "blocked"):
            (self.folder / name).mkdir()
            (self.folder / name / "file").write_bytes(b"123")
        items = self.scan(dict.fromkeys(("touched", "untouched", "blocked"), KNOWN),
                          {"touched": "2", "blocked": None})
        self.assertEqual(items["touched"].status, "opened")
        self.assertEqual(items["untouched"].status, "never")
        self.assertEqual(items["blocked"].status, "unknown")
        self.assertEqual(items["untouched"].size, 3)

    def test_skips_hidden_and_unfinished(self):
        self.add(".DS_Store", "movie.mp4.crdownload", "half.part")
        self.assertEqual(self.scan({}), {})
        self.assertEqual(self.spotlight.calls, 0)

    def test_links_are_not_followed(self):
        with tempfile.TemporaryDirectory() as other:
            (Path(other) / "big").write_bytes(b"x" * 9999)
            (self.folder / "link").symlink_to(other)
            items = self.scan({"link": KNOWN})
        self.assertFalse(items["link"].is_dir)
        self.assertLess(items["link"].size, 9999)
