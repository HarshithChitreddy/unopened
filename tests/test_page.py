import json
import re
import unittest
from datetime import datetime, timezone

from unopened.page import to_page
from unopened.scan import NEVER, Item

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


class PageTest(unittest.TestCase):
    def test_file_names_cannot_break_out_of_the_script(self):
        name = "</script><script>alert(1)</script>.html"
        items = [Item(name, 1, NOW, NEVER)]
        page = to_page(items, items, NOW)
        self.assertEqual(page.count("</script>"), 1)
        data = json.loads(re.search(r"const data=(.*?);let year", page).group(1))
        self.assertEqual(data[0]["name"], name)

    def test_nothing_is_loaded_from_the_internet(self):
        self.assertNotRegex(to_page([], [], NOW), r"https?://")

    def test_empty(self):
        self.assertIn("Nothing unopened here", to_page([], [], NOW))
