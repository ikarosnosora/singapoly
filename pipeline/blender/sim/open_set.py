"""Take A2 (shots/take_open.py): the same tank as shot 6 for the new place of the launch, the west end of the island, and with a long calm swim in front.
Remote only, from blender/:   python sim/open_set.py $SIM_CACHE/sea6/openA-set.npz, then $SIM_PYTHON sim/open_bake.py openA 448 87"""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
import film, take_open, changi, colliders
from fx import duck
if __name__ == '__main__':
    film.REG.setdefault('6', dict(n='6', beats=14, light=None, res=film.RES, alpha=False, blur=.5, samples=26, still=False, sky=None))
    take_open.west(); path = sys.argv[1]; colliders.export(path, 'city')
    d = dict(np.load(path)); d['motion'] = np.array([[*duck.course(f), np.radians(duck.float_yaw(f)), duck.float_height(f)] for f in range(-200, 101)], 'f4'); np.savez(path, **d); print('OPEN SET', d['origin'], d['right'], flush=True)
