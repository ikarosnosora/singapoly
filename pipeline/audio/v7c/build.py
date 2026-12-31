"""From pipeline/, python -B audio/v7c/build.py make | check"""
import argparse
import shutil
import json
from layers import SRC, OUT, TEMP, NAMES, effects, print24
from sound import make


def prepare():
    TEMP.mkdir(parents=True,exist_ok=True)
    effects()
    for k in ('music','album','field'):
        shutil.copyfile(SRC/(k+'.wav'),TEMP/(k+'.wav'))


def listen():
    fx,metrics=make()
    print24(TEMP/'sfx.wav',fx)
    (TEMP/'stats.json').write_text(json.dumps(metrics))


def publish():
    import check
    check.verify(json.loads((TEMP/'stats.json').read_text()))
    for name in [*(k+'.wav' for k in NAMES),'REPORT.md','cues.csv','contacts.csv']:
        (TEMP/name).replace(OUT/name)
    for name in ('0.npy','1.npy','2.npy','stats.json','mix.wav'):
        (TEMP/name).unlink()
    TEMP.rmdir()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase',choices=('make','tune','check'))
    phase=p.parse_args().phase
    if phase=='make':prepare()
    if phase in ('make','tune'):listen()
    else:publish()
