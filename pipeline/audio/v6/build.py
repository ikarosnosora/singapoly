"""Mix v6. On a busy machine run sources, ride, print, verify serially."""
import argparse
import time

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    phases=('sources','ride','print','verify')
    args.add_argument('phase',choices=(*phases,'all'),default='all',nargs='?')
    phase=args.parse_args().phase
    from remix import run
    for step in (phases if phase=='all' else [phase]):
        t=time.monotonic()
        run(step)
        print(step,f'{time.monotonic()-t:.1f} seconds',flush=True)
