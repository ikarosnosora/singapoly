"""The clock of the first cutting: 89 shots, 60 pictures a second, 28 pictures a beat. library.py counts by it, because the bank of single sounds
(v2/build.py) was laid out for that film. In the project these numbers were read from the storyboard; here they are a table, shots.csv."""
import csv
from pathlib import Path
TITLE_AT, TITLE, TAIL = 504, 224, 56      # the title came in later: everything from picture 504 on lies 224 pictures later. TAIL = black after the last beat
def shots(): return [{k: int(v) for k, v in r.items()} for r in csv.DictReader(open(Path(__file__).with_name('shots.csv')))]
def shown(s): return s['end'] + (TAIL if s['n'] == 89 else 0)
