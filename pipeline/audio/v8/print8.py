"""Run 'make' and 'check' successively in the existing project audio venv."""
import argparse
from garden import (SRC,OUT,WORK,CUT,END,SHIFT,R,NAMES,N,SCALE,
                    np,sf,inserts)


def make():
    WORK.mkdir(parents=True,exist_ok=True)
    pieces,_ = inserts()
    for k in NAMES:
        fname = k+'.wav'
        with sf.SoundFile(SRC/fname) as src:
            assert (src.frames,src.samplerate,src.channels,src.subtype)==(N,R,2,'PCM_24')
            # Full-precision integer transport. Only the new sound gets
            # rounded to PCM, once, at the very last step.
            with sf.SoundFile(WORK/fname,'w',R,2,subtype='PCM_24') as dst:
                dst.write(src.read(CUT,dtype='int32'))
                if k in pieces:
                    x = pieces[k]
                    assert abs(x).max()<1
                    dst.write(np.rint(x*SCALE).astype('int32')<<8)
                else:
                    dst.write(np.zeros((SHIFT,2),dtype='int32'))
                for chunk in src.blocks(blocksize=R,dtype='int32'):
                    dst.write(chunk)
                assert dst.tell()==END
                print(k,dst.tell(),flush=True)


def publish():
    import verify8
    verify8.check()
    for f in [*(k+'.wav' for k in NAMES),'takes.csv','cues.csv','contacts.csv','REPORT.md']:
        (WORK/f).replace(OUT/f)
    (WORK/'mix.wav').unlink()
    WORK.rmdir()


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step',choices=('make','check'))
    (make if parser.parse_args().step=='make' else publish)()
