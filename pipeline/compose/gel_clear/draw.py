"""Use film's exact camera bake, dressing and Cycles render, isolated outputs."""
import sys, os, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"blender"))
import film as M
n, folder, width, spp, *frames=sys.argv[1:]
out=Path(folder)
out.mkdir(parents=True,exist_ok=True)
width=int(width)
if n == 'F':
    from fx import jet
    if not (jet.H_CACHE/'040.npz').is_file():
        print('Missing Merlion cache. Clean reveal plate only, retain master after F20.', flush=True)
        jet.board = lambda *args: None
S,cfg,_=M.make(n)
M.setup(cfg,(width,round(width*8/9)*2),int(spp))
with M.gpu():
    for f in map(int,frames):
        M.draw(S,f,str(out/f'{n}{f:03}.png'))
