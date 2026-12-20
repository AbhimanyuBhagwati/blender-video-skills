#!/usr/bin/env python3
"""Starts a lesson folder: copies the engine and a demo lesson that already works into a folder of its own.

    python3 start.py "~/Lessons/Search"

Then, inside it: python3 make.py clips, python3 make.py voice L01.py, python3 make.py film L01.py
"""
import pathlib
import shutil
import sys

KIT = pathlib.Path(__file__).resolve().parent.parent / 'assets' / 'kit'
if len(sys.argv) != 2:
    sys.exit(__doc__)
dest = pathlib.Path(sys.argv[1]).expanduser().resolve()
if dest.exists() and any(dest.iterdir()):
    sys.exit('%s already has files in it. Choose a new or empty folder.' % dest)
shutil.copytree(KIT, dest, dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('build', 'out', 'voice', '__pycache__', '*.pyc', 'still.png', 'sheet.png'))
print('%s is ready. Next, inside it:\n  python3 filmtools.py where        what is installed\n  python3 make.py clips             the robot and the demo clip'
      '\n  python3 make.py voice L01.py      the demo\'s voice\n  python3 make.py film L01.py       the demo film' % dest)
