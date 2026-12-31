"""sim/bake.py with a longer calm swim in front: frames FIRST...last. See sim/open_set.py"""
import os, sys, types
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); FIRST = -134; WARM = FIRST - 31
def swap(text, *P):
    for a, b in P: assert a in text, a; text = text.replace(a, b)
    return text
os.environ['CUPY_GPU_MEMORY_LIMIT'] = '9000000000'
w = types.ModuleType('waves'); w.__file__ = str(H / 'waves.py'); sys.modules['waves'] = w
exec(compile(swap((H / 'waves.py').read_text(), ('B.motion[min(99,f+50)]', 'B.motion[min(299,f+200)]'), ('B.motion[max(0,min(99,f+49))]', 'B.motion[max(0,min(299,f+199))]')), 'waves.py', 'exec'), w.__dict__)
b = types.ModuleType('bake'); b.__file__ = str(H / 'bake.py')
exec(compile(swap((H / 'bake.py').read_text(), ('range(-35,last+1)', f'range({WARM},last+1)'), ('if f<-4: continue', f'if f<{FIRST}: continue'), ('first=-4', f'first={FIRST}')), 'bake.py', 'exec'), b.__dict__)
b.bake(Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'sea6')) / sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
