"""Chapter marks and subtitles from the captions.   python3 chapters.py CHAPTERS.txt SUBTITLES.srt"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import filmtools

d = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/events.json'))
clean = lambda s: re.sub(r'([=;#\\])', r'\\\1', s)
marks = [(0., d['name'])] + [(a - .15, title) for a, b, title, sub in d['captions']]
with open(sys.argv[1], 'w') as f:
    f.write(';FFMETADATA1\ntitle=%s\n' % clean(d['name']))
    for (a, title), b in zip(marks, [m[0] for m in marks[1:]] + [d['end']]):
        f.write('[CHAPTER]\nTIMEBASE=1/1000\nSTART=%d\nEND=%d\ntitle=%s\n' % (max(a, 0) * 1000, b * 1000, clean(title)))
if len(sys.argv) > 2:
    said = d['said']
    if said:
        lengths = json.load(open('voice/lines.json'))
        cues = [(t, t + lengths[w]['seconds'], w) for t, w in said]
    else:
        cues = [(a, b, title + ('\n' + sub if sub else '')) for a, b, title, sub in d['captions']]
    filmtools.srt(cues, sys.argv[2])
