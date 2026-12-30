"""The unopened command."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from .demo import demo_items
from .page import to_page
from .scan import Item, scan
from .summary import select
from .terminal import render

def to_json(chosen: list[Item]) -> str:
    return json.dumps([
        {"name": i.name, "bytes": i.size, "added": i.added.isoformat(), "folder": i.is_dir}
        for i in chosen], indent=2, ensure_ascii=False)


def count_from(minimum: int):
    def parse(text: str) -> int:
        try:
            value = int(text)
        except ValueError:
            value = minimum - 1
        if not minimum <= value <= 100_000:
            raise argparse.ArgumentTypeError(f"must be a whole number from {minimum} to 100000")
        return value
    return parse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="unopened", description="List the downloads you never opened. Never deletes anything.")
    parser.add_argument("folder", nargs="?", default="~/Downloads", help="folder to check (default: ~/Downloads)")
    parser.add_argument("--older-than", type=count_from(0), default=0, metavar="DAYS", help="only files at least this old")
    parser.add_argument("--sort", choices=("size", "age", "name"), default="size", help="order of the list (default: size)")
    parser.add_argument("--limit", type=count_from(1), default=15, metavar="N", help="how many to show (default: 15)")
    parser.add_argument("--all", action="store_true", help="show every file")
    parser.add_argument("--json", action="store_true", help="print the full list as JSON")
    parser.add_argument("--page", metavar="FILE", help="save the full list as a web page")
    parser.add_argument("--demo", action="store_true", help="use made-up files instead of yours")
    args = parser.parse_args(argv)

    now = datetime.now(timezone.utc)
    if args.demo:
        items = demo_items(now)
    else:
        if not shutil.which("mdls") or not shutil.which("mdfind"):
            print("unopened needs macOS. Try --demo to see what it does.", file=sys.stderr)
            return 2
        folder = Path(args.folder).expanduser().absolute()
        try:
            items = scan(folder)
        except PermissionError:
            print(f"macOS blocked access to {folder}.\nAllow your terminal in System Settings > "
                  "Privacy & Security > Files and Folders.", file=sys.stderr)
            return 2
        except (FileNotFoundError, NotADirectoryError):
            print(f"Not a folder: {folder}", file=sys.stderr)
            return 2

    chosen = select(items, now, args.older_than, args.sort)
    if args.page:
        page = Path(args.page).expanduser()
        try:
            # "x" refuses to replace a file that is already there.
            with open(page, "x", encoding="utf-8") as file:
                file.write(to_page(items, chosen, now))
        except FileExistsError:
            print(f"{page} already exists. Pick another name.", file=sys.stderr)
            return 2
        except OSError as error:
            print(f"Could not save {page}: {error.strerror}", file=sys.stderr)
            return 2
        print(f"Saved {page}", file=sys.stderr if args.json else sys.stdout)
        if not args.json:
            return 0
    if args.json:
        print(to_json(chosen))
    else:
        color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
        print(render(items, chosen, now, None if args.all else args.limit, color,
                     shutil.get_terminal_size((90, 24)).columns))
    return 0


def run() -> None:
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except BrokenPipeError:  # for example: unopened | head
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(0)
