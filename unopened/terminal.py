"""Draw the report in the terminal."""
from __future__ import annotations

import unicodedata
from datetime import datetime

from .scan import UNKNOWN, Item
from .summary import human_age, human_size, repeats

def clean(text: str) -> str:
    """Stop odd file names from sending control codes to the terminal."""
    return "".join("?" if unicodedata.category(c) in ("Cc", "Cf", "Cs") else c for c in text)


def cell_width(text: str) -> int:
    return sum(0 if unicodedata.combining(c)
               else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def fit(text: str, width: int) -> str:
    """Pad or shorten to exactly `width` columns, keeping the file extension."""
    text = unicodedata.normalize("NFC", clean(text))
    if cell_width(text) > width:
        tail = text[-8:]
        while cell_width(tail) > width // 2:
            tail = tail[1:]
        head = text[:-8]
        while head and cell_width(head) + 1 + cell_width(tail) > width:
            head = head[:-1]
        text = head + "…" + tail
    return text + " " * (width - cell_width(text))


def render(items: list[Item], chosen: list[Item], now: datetime,
           limit: int | None, color: bool, width: int) -> str:
    def paint(code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if color else text

    unknown = sum(i.status == UNKNOWN for i in items)
    lines = [""]
    if not chosen:
        lines.append("  " + paint("1;32", "Nothing unopened here."))
    else:
        total = sum(i.size for i in chosen)
        lines.append("  " + paint("1", f"{len(chosen):,} of {len(items):,} downloads never opened")
                     + paint("2", f"  ·  {human_size(total)}"))
        lines.append("")
        name_width = max(16, min(width, 100) - 42)
        biggest = max(i.size for i in chosen) or 1
        shown = chosen if limit is None else chosen[:limit]
        for item in shown:
            bar = "█" * max(1, round(10 * item.size / biggest))
            name = item.name + ("/" if item.is_dir else "")
            lines.append(f"  {fit(name, name_width)}  {human_size(item.size):>7}  "
                         + paint("33", f"{bar:<10}") + "  "
                         + paint("2", f"{human_age(item.added, now):>10}"))
        if len(shown) < len(chosen):
            lines.append(paint("2", f"  … and {len(chosen) - len(shown):,} more (--all to see them)"))
        again = repeats(items)
        if again:
            lines += ["", "  " + paint("1", "Downloaded more than once, still never opened")]
            for name, count in again[:5]:
                lines.append(f"  {fit(name, name_width)}  {paint('33', f'{count} times')}")
    if unknown:
        lines += ["", paint("2", f"  Can't tell for {unknown:,}: macOS has no information on them.")]
    return "\n".join(lines) + "\n"
