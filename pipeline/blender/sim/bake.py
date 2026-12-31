"""Run on the render machine, from blender/. ../../README.md has the commands."""
import os, sys, time
from pathlib import Path
os.environ['CUPY_GPU_MEMORY_LIMIT']='9000000000'
import numpy as np
import cupy as cp
from waves import Basin, smooth, sample
from tank import Tank, extract

def publish(path, **fields):
    tmp = path.with_suffix('.tmp')
    with tmp.open('wb') as stream:
        np.savez(stream,**fields)
    tmp.replace(path)

def bake(out,side,last):
    t0=time.monotonic()
    if side % 2 or not 128<=side<=512:
        raise ValueError('Use even reconstruction sizes in [128,512] within GPU memory budget')
    out.mkdir(exist_ok=True,parents=True)
    data=np.load(out.with_name(out.name+'-set.npz'))
    B=Basin(data, side)
    # Gather wetness back onto the unmodified production terrain lattice.
    uv = cp.stack(cp.meshgrid(*[cp.interp(cp.asarray(data[key]-offset),cp.asarray(B.x),
                               cp.arange(len(B.x))).astype('f') for key,offset in
                               zip(('y','x'),B.origin[::-1])],indexing='ij'))
    wet = cp.zeros_like(B.z)
    t=0
    for f in range(-35,last+1):
        h,bed,foam=B.solve(f)
        if f<-4: continue
        if f==40:
            water=Tank(B,h,bed)
        patch={}
        # Relief stays wet for longer close to the water. A residual coat
        # is still visible when the tile belt arrives.
        wet = cp.maximum(wet*(.939+.046*smooth(.245,0,B.z)),smooth(.038,-.006,bed-getattr(B,"open_height",h)))
        if f>=40:
            wet = cp.maximum(wet,smooth(.002,.023,B.runoff))
        if 41<=f<=58:
            water.advance(f,bed)
            patch,wash,froth=extract(water,B,f,h,bed)
            wet[B.core] = cp.maximum(wet[B.core],wash)
            foam[B.core] = cp.maximum(foam[B.core],froth)
            print(f,'top %.3f'%patch['vertices'][:,2].max(), 'verts',len(patch['vertices']),'drops',len(patch['drops']))
        if f==59:
            del water
        # Cache 16-bit displacement (sub-micron precision at the waterline).
        # Fields are absolute, so a seek has no dependence on the last frame.
        if not bool(cp.isfinite(h).all()) or float(abs(h).max())>1.2:
            raise ValueError('bad wave field at %d'%f)
        publish(out/f'{f:04d}.npz', h=h.astype('f2').get(),
                foam=(foam.clip(0,1)*255).astype('u1').get(),
                wet=(sample(wet,uv)*255).astype('u1').get(),**patch)
        if f%10==0 or 41<=f<=58:
            t=time.monotonic()-t0
            print(f,'%.2fs'%t,'%.3f..%.3f'%(float(h.min()),float(h.max())),'GPU pool MB',cp.get_default_memory_pool().total_bytes()//1000000)
    publish(out/'layout.npz', x=B.x, side=side, origin=B.origin,right=B.right,
            bob=np.asarray(B.bob[31:]), first=-4, last=last, tiles=data['tiles'],
            clock=data['clock'],shore=B.shore.astype('f2').get())
    print('DONE',round(time.monotonic()-t0,2),'seconds',out)

if __name__=='__main__':
    bake(Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'sea6'))/sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
