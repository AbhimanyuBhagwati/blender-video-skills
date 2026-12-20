#!/usr/bin/env python3
"""Starts a new film: copies the kit (the scripts and a demo that already works) into a folder of its own.

    python3 start.py "~/Movies/My product film"

Then run the commands from make.py inside that folder.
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
                ignore=shutil.ignore_patterns('build', '__pycache__', '*.pyc', 'stills', '*.png', '*.mp4', '*.srt', '*.blend', 'voice'))
print('%s is ready. Next, inside it:\n  python3 filmtools.py where      what is installed\n  python3 make.py sheet            the demo shots, to see that it works'
      % dest)
