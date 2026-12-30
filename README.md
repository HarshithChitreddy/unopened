# unopened

Find the files you downloaded and never opened.

![The web page report, with a bar for each year and a searchable list of files](docs/page.jpg)

*The files shown here are made up.*

Your Mac remembers when each file was last opened. `unopened` reads that for your
Downloads folder and shows what you never touched, how long it has waited and how
much space it takes. It also points out files you downloaded again and again
without opening any copy.

It only lists files. It never deletes, moves or uploads anything.

## Run it

You need a Mac with Python 3.9 or newer. There is nothing else to install.

```bash
git clone https://github.com/HarshithChitreddy/unopened.git
cd unopened
python3 -m unopened
```

```
  15 of 20 downloads never opened  ·  9.1 GB

  ubuntu-22.04-desktop.iso                           3.6 GB  ██████████     3 years
  wedding-photos-all.zip                             2.8 GB  ████████        1 year
  Learn Blender in a Weekend.mp4                     1.3 GB  ███            3 years
  … and 12 more (--all to see them)

  Downloaded more than once, still never opened
  Lease Agreement.pdf                               4 times
  budget-template.xlsx                              2 times
```

If macOS blocks access, allow your terminal under System Settings > Privacy &
Security > Files and Folders.

## Options

| Command | What it does |
| --- | --- |
| `python3 -m unopened ~/Desktop` | Check another folder |
| `--page report.html` | Save the full list as a web page |
| `--older-than 365` | Only files at least this many days old |
| `--sort size` | Order by `size`, `age` or `name` |
| `--limit 30` | Show this many files |
| `--all` | Show every file |
| `--json` | Print the full list as JSON |
| `--demo` | Try it with made-up files |

## Before you delete anything

"Never opened" means macOS has no record of the file being opened in an app.
Some uses may leave no record:

- previewing a file with the space bar
- opening it from the terminal
- attaching it to an email or uploading it

A folder counts as opened if anything inside it was opened. When macOS has no
information on a file, the tool says it can't tell.

## Tests

```bash
python3 -m unittest
```
