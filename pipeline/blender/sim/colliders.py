"""Remote only. Sample the actual animated terrain used by the shot, in Blender."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import film
import bpy, changi, island
from fx import duck
from mathutils import Vector

def export(path, cut='proof'):
    film.reset()
    S = film.Stage(dict(film.REG['6'], beats=6 if cut=='city' else 10))
    city_time = duck.city_time if cut=='city' else lambda t: t-duck.PRELUDE
    def beach(skip=()):
        S.objs = [island.ground(), island.water()] + island.tiles()
        return S.objs
    S.city = beach
    rise = getattr(changi, 'city_rise', changi.rise)(S)
    g = bpy.data.objects['ground']
    v = duck.coords(g)
    shore = np.empty(len(v), 'f4')
    g.data.attributes['shore'].data.foreach_get('value', shore)
    eye, target, lens = changi.LOW
    forward = (Vector(target)-Vector(eye)).xy.to_3d().normalized()
    right = Vector((forward.y, -forward.x, 0.))
    rel = v[:,:2] - np.asarray(eye[:2], 'f4')
    d = rel @ np.asarray(forward[:2], 'f4')
    pick = (abs(rel @ np.asarray(right[:2], 'f4'))<.035) & (d>0) & (shore>.71) & (v[:,2]>.19)
    origin = Vector(eye).xy.to_3d() + forward*float(d[pick].min())
    from shots.sea import interlude
    from types import SimpleNamespace
    assets = {}
    def capture(ground, water, toy, centre, right):
        assets['toy'] = toy
        assert (centre-origin).length<.001
        return SimpleNamespace(heave=lambda f:0.)
    swim = interlude(S,0.,changi.LOW,water_fx=capture)
    toy = assets['toy']
    hull = duck.coords(toy.hull)
    give = np.empty_like(hull)
    toy.hull.data.shape_keys.key_blocks['Give'].data.foreach_get('co',give.ravel())
    give -= hull
    hull_samples = []
    for f in np.arange(40.,46.26,.25):
        # Use the exact poses that film.make keys. Subframes are interpolated
        # by Blender between successive 30 fps exposures.
        swim(float(f)/film.BEAT)
        matrix = np.asarray(toy.root.matrix_basis,'f')
        deform = hull+give*toy.hull.data.shape_keys.key_blocks['Give'].value
        hull_samples.append(deform@matrix[:3,:3].T+matrix[:3,3]-np.asarray(origin,'f'))
    hull_samples = np.asarray(hull_samples,'f')
    print('Hull bottom',hull_samples[::4,:,2].min(1))
    keys = g.data.shape_keys.key_blocks
    dz = []
    for key in list(keys)[1:]:
        a = np.empty_like(v)
        key.data.foreach_get('co', a.ravel())
        dz.append((a[:,2]-v[:,2]).reshape(-1,1120))
    anim, tiles = [], []
    for f in range(34, 96):
        rise(city_time(f/film.BEAT))
        swim(f/film.BEAT)
        anim.append([k.value for k in list(keys)[1:]])
        tiles.append([o.location.z for o in S.objs if o.name.startswith('tile.')])
    motion = []
    for f in range(-50, 50):
        motion.append([*duck.course(f), np.radians(duck.float_yaw(f)), duck.float_height(f)])
    print('Origin', origin, 'right',right,'keys', [k.name for k in keys])
    np.savez(path, origin=origin[:2], right=right[:2], x=v[:1120,0], y=v[::1120,1],
             z=v[:,2].reshape(-1,1120), shore=shore.reshape(-1,1120),
             dz=np.asarray(dz), anim=np.array(anim,'f4'), tiles=np.asarray(tiles,'f4'),
             hull=hull_samples,motion=np.array(motion,'f4'),
             clock=np.array([city_time(f/film.BEAT) for f in range(34,96)]))
    print('COLLIDERS',path)

if __name__ == '__main__':
    export(*sys.argv[1:])
