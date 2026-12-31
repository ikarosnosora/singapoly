"""From pipeline/, use the project audio Python with -B. Run make then check."""
import argparse
import json
import shutil

from clock7 import SOURCE, DEST, WORK, Layers, pcm, print24
import garden
import bay
import ribbon
import peaks


def make():
    WORK.mkdir(parents=True,exist_ok=True)
    for k in ('music','field','album'):
        shutil.copyfile(SOURCE/(k+'.wav'),WORK/(k+'.wav'))
    m=Layers()
    garden.die(m)
    garden.flock(m)
    bay.bay(m)
    bay.steps(m)
    bay.kitchen(m)
    protection=peaks.guard(m)
    probes=ribbon.ribbon(m)
    print24(WORK/'sfx.wav',m.track)
    tests=ribbon.alignment(WORK,probes)
    (WORK/'edits.json').write_text(json.dumps([m.events,tests,protection],ensure_ascii=False))
    # Local audition only. This extra file is never used in the mix.
    print24(WORK/'delta.wav',m.track-pcm('sfx'))


def check():
    import verify7
    events,tests,protection=json.loads((WORK/'edits.json').read_text())
    verify7.check(events,tests,protection)
    for name in ('music.wav','field.wav','album.wav','sfx.wav','contacts.csv','cues.csv','REPORT.md'):
        (WORK/name).replace(DEST/name)
    for name in ('delta.wav','edits.json','mix.wav'):
        (WORK/name).unlink(missing_ok=True)
    WORK.rmdir()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase',choices=('make','check'))
    {'make':make,'check':check}[p.parse_args().phase]()
