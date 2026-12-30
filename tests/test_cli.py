import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from unopened.cli import main


def call(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_demo(self):
        code, out, _ = call("--demo")
        self.assertEqual(code, 0)
        self.assertIn("15 of 20", out)
        self.assertIn("4 times", out)

    def test_json(self):
        _, out, _ = call("--demo", "--json", "--older-than", "1000")
        self.assertEqual(len(json.loads(out)), 5)

    def test_page_never_replaces_a_file(self):
        page = self.folder / "report.html"
        self.assertEqual(call("--demo", "--page", str(page))[0], 0)
        page.write_text("mine")
        self.assertEqual(call("--demo", "--page", str(page))[0], 2)
        self.assertEqual(page.read_text(), "mine")

    def test_bad_numbers_are_refused(self):
        for args in (("--limit", "0"), ("--older-than", "-1"), ("--older-than", "x")):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                main(["--demo", *args])

    @unittest.skipUnless(shutil.which("mdls"), "needs macOS")
    def test_real_spotlight(self):
        (self.folder / "-odd name.txt").write_text("hello")
        before = sorted(os.listdir(self.folder))
        code, out, _ = call(str(self.folder))
        self.assertEqual(code, 0)
        self.assertIn("Can't tell for 1", out)  # temporary folders are not indexed
        self.assertEqual(sorted(os.listdir(self.folder)), before)

    @unittest.skipUnless(shutil.which("mdls"), "needs macOS")
    def test_missing_folder(self):
        code, _, err = call(str(self.folder / "nope"))
        self.assertEqual(code, 2)
        self.assertIn("Not a folder", err)
