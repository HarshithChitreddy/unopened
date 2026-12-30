"""Made-up files, for trying the tool or taking screenshots."""
from __future__ import annotations

from datetime import datetime, timedelta

from .scan import NEVER, OPENED, Item

def demo_items(now: datetime) -> list[Item]:
    rows = [
        ("wedding-photos-all.zip", 2_840_000_000, 640, NEVER), ("Learn Blender in a Weekend.mp4", 1_260_000_000, 1130, NEVER),
        ("ubuntu-22.04-desktop.iso", 3_650_000_000, 1290, NEVER), ("sourdough-masterclass.pdf", 48_200_000, 1720, NEVER),
        ("Lease Agreement.pdf", 1_900_000, 410, NEVER), ("Lease Agreement (1).pdf", 1_900_000, 402, NEVER),
        ("Lease Agreement (2).pdf", 1_900_000, 388, NEVER), ("Lease Agreement (3).pdf", 1_900_000, 97, NEVER),
        ("52 Pasta Recipes.epub", 22_600_000, 930, NEVER), ("fonts-to-try", 184_000_000, 760, NEVER),
        ("moon-landing-poster.tiff", 312_000_000, 505, NEVER), ("budget-template.xlsx", 88_000, 1015, NEVER),
        ("budget-template (1).xlsx", 88_000, 283, NEVER), ("guitar-tabs-beginner.pdf", 6_400_000, 1460, NEVER),
        ("boarding-pass.pdf", 210_000, 33, OPENED), ("headshot.jpg", 3_100_000, 120, OPENED),
        ("tax-return.pdf", 940_000, 250, OPENED), ("invoice-march.pdf", 120_000, 290, OPENED),
        ("Zoom.pkg", 91_000_000, 800, OPENED), ("house-tour.mov", 730_000_000, 60, NEVER),
    ]
    return [Item(name, size, now - timedelta(days=days), status, "." not in name)
            for name, size, days, status in rows]
