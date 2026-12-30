import unittest
from datetime import datetime, timezone

from unopened.scan import NEVER, UNKNOWN, Item
from unopened.terminal import cell_width, fit, render

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


class TerminalTest(unittest.TestCase):
    def test_fit_is_always_the_right_width(self):
        for name in ("a.pdf", "x" * 90 + ".pdf", "写真" * 30 + ".zip", "🎉" * 40, "é" * 50, ""):
            for width in (16, 17, 40):
                self.assertEqual(cell_width(fit(name, width)), width, (name, width))

    def test_long_names_keep_their_extension(self):
        self.assertTrue(fit("x" * 90 + ".pdf", 20).endswith(".pdf"))

    def test_control_codes_never_reach_the_terminal(self):
        items = [Item("bad\x1b[2J\n.pdf", 1, NOW, NEVER)] * 2
        self.assertNotIn("\x1b", render(items, items, NOW, None, False, 80))

    def test_limit_and_unknown_note(self):
        items = [Item(f"{n}.pdf", n, NOW, NEVER) for n in range(5)]
        text = render(items + [Item("q", 1, NOW, UNKNOWN)], items, NOW, 2, False, 80)
        self.assertIn("5 of 6", text)
        self.assertIn("and 3 more", text)
        self.assertIn("Can't tell for 1", text)

    def test_empty(self):
        self.assertIn("Nothing unopened", render([], [], NOW, 5, False, 80))
