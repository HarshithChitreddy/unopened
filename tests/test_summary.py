import unittest
from datetime import datetime, timedelta, timezone

from unopened.scan import NEVER, OPENED, UNKNOWN, Item
from unopened.summary import human_age, human_size, original_name, repeats, select

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def item(name, size=1, days=0, status=NEVER):
    return Item(name, size, NOW - timedelta(days=days), status)


class SummaryTest(unittest.TestCase):
    def test_select_only_takes_never_opened(self):
        items = [item("a"), item("b", status=OPENED), item("c", status=UNKNOWN)]
        self.assertEqual([i.name for i in select(items, NOW, 0, "name")], ["a"])

    def test_select_sorts_and_filters_by_age(self):
        items = [item("b", 5, 10), item("a", 9, 30), item("c", 7, 1)]
        def names(days, sort):
            return "".join(i.name for i in select(items, NOW, days, sort))
        self.assertEqual(names(0, "size"), "acb")
        self.assertEqual(names(0, "age"), "abc")
        self.assertEqual(names(0, "name"), "abc")
        self.assertEqual(names(10, "size"), "ab")

    def test_original_name(self):
        self.assertEqual(original_name("Report (2).pdf"), "Report.pdf")
        self.assertEqual(original_name("Report(12).pdf"), "Report.pdf")
        self.assertEqual(original_name("Plan (draft).pdf"), "Plan (draft).pdf")

    def test_repeats_need_every_copy_unopened(self):
        items = [item("a.pdf"), item("a (1).pdf"), item("b.pdf"),
                 item("b (1).pdf", status=OPENED), item("c.pdf")]
        self.assertEqual(repeats(items), [("a.pdf", 2)])

    def test_human_size(self):
        for size, text in ((0, "0 B"), (999, "999 B"), (1500, "1.5 KB"),
                           (48_200_000, "48 MB"), (999_999, "1.0 MB"), (2_840_000_000, "2.8 GB")):
            self.assertEqual(human_size(size), text)

    def test_human_age(self):
        for days, text in ((0, "today"), (1, "1 day"), (29, "29 days"), (30, "1 month"),
                           (364, "12 months"), (365, "1 year"), (800, "2 years"), (-3, "today")):
            self.assertEqual(human_age(NOW - timedelta(days=days), NOW), text)
