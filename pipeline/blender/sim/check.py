"""Remote, read-only cache checks. Also exercises a non-sequential Blender seek."""
from pathlib import Path
import sys
import numpy as np

def inspect(cache):
    with np.load(cache/'layout.npz') as m:
        n,side = len(m['x']),int(m['side'])
        first,last = map(int,(m['first'],m['last']))
        bob = m['bob']
        assert np.isfinite(bob).all() and not bob[34-first:].any()
        print('heave',bob.min(),bob.max())
    for f in range(first,last+1):
        with np.load(cache/f'{f:04d}.npz') as frame:
            h = frame['h']
            assert np.isfinite(h).all() and h.shape==(n,n) and abs(h).max()<1.2
            assert frame['foam'].shape==h.shape and frame['wet'].shape==(680,1120)
            assert ('vertices' in frame)==(41<=f<=58)
            if 'vertices' not in frame: continue
            v,tri,d = frame['vertices'],frame['faces'],frame['drops']
            assert np.isfinite(v).all() and np.isfinite(d).all() and tri.min()>=0 and tri.max()<len(v)
            ix = np.rint((v[:,:2]+2.4)*(side/4.8)).astype('i')
            mask = np.any((ix==0)|(ix==side),axis=1)
            assert len(np.unique(ix[mask],axis=0))==4*side==mask.sum()
            # Compare both coordinates and level at the shared rim. The
            # adjoining ocean is quantised to half precision in the cache.
            j,i = (ix[mask]+(n-side-1)//2).T
            assert np.allclose(v[mask,:2],ix[mask]*(4.8/side)-2.4,atol=1.e-5)
            assert np.allclose(v[mask,2],h[i,j],rtol=.0006,atol=.00001)
            assert (d[:,3]>0).all()
            # Each boundary edge occurs once. All internal edges are paired.
            edge = np.stack((tri,np.roll(tri,1,axis=1)),axis=-1).reshape(-1,2)
            lo,hi = np.sort(edge,axis=1).astype('i8').T
            ids,count = np.unique(lo*len(v)+hi,return_counts=True)
            assert (count==1).sum()==4*side and count.max()==2,(f,count.max())
            print(f, 'liquid top %.3f'%v[:,2].max(),'spray',len(d),'foam %.3f'%(frame['foam'].max()/255))
    print('Verified',last-first+1,'frames, manifolds and all joins.')

def seek(cache):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import os
    os.environ['SEA6_CACHE']=str(cache)
    import film,bpy
    from fx import duck
    scene,cfg,F=film.make('sea-6')
    root = bpy.data.objects['duck • root']
    def pose(f):
        bpy.context.scene.frame_set(100+f)
        return np.asarray(root.matrix_world).copy()
    hold=pose(34)
    assert all(np.array_equal(pose(f),hold) for f in range(35,42))
    assert not np.array_equal(pose(42),hold)
    tiles = [o.name for o in bpy.context.scene.objects if o.name.startswith('tile.') and len(o.name)==7]
    print('Verified hold and bump. Board tiles:',len(tiles))
    ref={}
    for f in (0,34,41,42,43,44,45,46,50,54,58,59,68,58,46,45,44,43,42,41,34,0):
        bpy.context.scene.frame_set(100+f)
        for fn in scene.lives: fn(f/film.BEAT)
        water=bpy.data.objects['water']
        g=bpy.data.objects['beach']
        v=duck.coords(water)
        a=np.empty(len(g.data.vertices),'f4')
        g.data.attributes['last_wash'].data.foreach_get('value',a)
        value=hash(v.tobytes()),hash(a.tobytes())
        if f in ref: assert value==ref[f],f
        ref[f]=value
        if f in (0,44,46,58,59):
            assert not water.data.validate(verbose=False), f
    print('Verified seek, mesh indices and reverse playback.')

if __name__=='__main__':
    cache=Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'sea6'))/sys.argv[1]
    (seek if 'seek' in sys.argv else inspect)(cache)
