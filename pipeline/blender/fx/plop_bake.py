"""J • durian entry. Run python fx/plop_bake.py on the rental host,
then python fx/plop_bake.py surface. Only the compact surface cache in
out/j-water/lip is read by Blender. Particle units are cells / film frame.
"""
from pathlib import Path
import os
import subprocess
import sys
import time
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'sim')]
RAW = Path(__import__('tempfile').gettempdir())/'j-water-entry'
STORE = ROOT/'out'/'j-water'/'lip'
N, Z, LINE = 160, 106, 40
DX = .018
G = .061
FIRST, LAST = 8, 25


def collider():
    # Evaluate the shutter poses from the same track that drives the piece.
    import film
    import take_end as take
    camera = take.DIRECTION.to_track_quat('-Z','Y').to_matrix()
    centre = camera @ take.flight(take.HIT)[0]
    def body(f):
        p, R = take.flight(f)
        return [*(camera @ p-centre), *(camera @ R).col[2]]
    np.save(RAW/'path.npy', [body(7+i/128) for i in range(8*128+1)])


# The duck and fountain share the projection. For a plunging solid the
# contact normal must be allowed to go through horizontal and turn back up.
# Two unequal radii approximate the porous envelope of the turning thorns.
MOVE = r"""
extern "C" __global__ void plunge(int n,float4 *P,float4 *V,const float4 *grid,
                const float3 *vel,const float *body,float dt,float phase) {
    ID; if(i>=n)return;
    float4 p=P[i],q=V[i]; if(p.w<=0)return;
    int x=int(p.x),y=int(p.y),z=int(p.z);
    float u=p.x-x,v=p.y-y,w=p.z-z;
    float3 now=make_float3(0,0,0),old=now;
    float density=0;
    LOOP {
        WEIGHT;
        old=old+vec(grid[j])*s;
        now=now+vel[j]*s;
        density+=grid[j].w*s;
    }
    float3 a=vec(p);
    float3 vv=now+(vec(q)-old)*(.975f-.050f*sat((density-5.f)*.36f));
    float3 centre=make_float3(body[0],body[1],body[2]);
    float3 axis=make_float3(body[3],body[4],body[5]);
    float3 r=a-centre;
    float air=q.w*(1.f-.19f*dt);
    if(phase<14 && dot3(r,r)<420.f){
        float h=dot3(r,axis);
        float3 d=r-axis*(.31f*h);
        float radius=sqrtf(dot3(r,d));
        float3 norm=unit(d);
        // Fluted contact patch and irregular slip at the spiked shoulders.
        float vein=sinf(.84f*r.x+.17f*h)*cosf(.93f*r.y-.52f*r.z)
                  +.49f*cosf(1.11f*h+.73f*r.z+.8f*r.x);
        float gap=radius-(.252f/DX-.042f*h+.66f*vein)*sat((11.25f-phase)*.91f);
        if(gap<1.1f){
            float3 wall=make_float3(body[6]+.121f*r.y,body[7]-.121f*r.x,fmaxf(-.378f/DX,body[8]));
            float rel=dot3(vv-wall,norm);
            if(rel<0){
                vv=vv-norm*(rel*sat(1.1f-gap));
                air=fmaxf(air,sat(-rel*.067f)*sat((a.z-LINE+12.f)/10.f));
            }
            if(gap<0.f) a=a+norm*(-gap);
            // Deflect the film up the wetted rind at the waterline. Scatter
            // the slip by groups of thorns so the lip separates at its tips.
            float climb=sat((a.z-LINE+4.f)*.25f)*sat((9.23f-phase)*2.6f);
            float lift=climb*sat((1.f-gap)*.8f)*sat(1.f-fabsf(norm.z)*1.2f);
            vv.z+=dt*lift*(.94f+.32f*vein)/DX;
            air=fmaxf(air,lift);
        }
    }
    // Damp the pool perimeter to absorb outgoing waves.
    float edge=fmaxf(fabsf(a.x-N/2),fabsf(a.y-N/2));
    vv=vv*(1.f-sat((edge-58.f)/16.f)*sat(8.f*dt));
    // Dissipate below the active surface. This little well is open
    // below, so a pressure pulse must not bounce off the shallow floor.
    float deep=sat((LINE-a.z-7.f)/19.f);
    vv=vv*(1.f-sat(dt*deep*.84f));
    if(phase>11.3f && vv.z>0){
        float limit=.192f/DX;
        vv.z=fminf(limit,vv.z)*(1.f-dt*.155f);
    }
    if(a.z<2.7f){
        vv.z=fmaxf(vv.z,0.f);a.z=fmaxf(a.z,2.25f);
    }
    vv=vv*fminf(1.f,.434f/DX*rsqrtf(dot3(vv,vv)+1.e-7f));
    a=a+vv*dt;
    if(a.x<2||a.y<2||a.z<1||a.x>N-3||a.y>N-3||a.z>Z-3){P[i].w=0;return;}
    P[i]=make_float4(a.x,a.y,a.z,1);
    V[i]=make_float4(vv.x,vv.y,vv.z,air);
}
"""


def solve():
    import cupy as cp
    from cupyx.scipy import ndimage as ndi
    import tank
    F = np.float32
    src = ('#define N %d\n#define Z %d\n#define LINE %d\n#define DX %.10ff\n'%(N,Z,LINE,DX)
           +tank.CUDA.partition('extern "C" __global__ void gather')[0]+MOVE+tank.KERNEL)
    module = cp.RawModule(code=src,options=('--use_fast_math',))
    def run(name,n,*args):
        module.get_function(name)(((n+255)//256,), (256,),args)
    shape=(Z,N,N)
    cells=N*N*Z
    grid=cp.empty(shape+(4,),F)
    vel,post=(cp.empty(shape+(3,),F) for _ in range(2))
    rhs=cp.empty(shape+(2,),F)
    T=cp.empty(shape,'i')
    rho,p=(cp.zeros(shape,F) for _ in range(2))
    floor=cp.zeros((N,N,2),F)
    floor[:,:,0]=2.
    rng=cp.random.RandomState(652)
    side=cp.arange(2.25,N-3,.5,dtype=F)
    x,y=cp.meshgrid(side,side)
    wave=ndi.gaussian_filter(rng.standard_normal(x.shape,dtype=F),5.)
    wave=wave/wave.std()*.19
    plane=cp.stack((x,y,LINE+wave,cp.ones_like(x)),-1).reshape(-1,4)
    P=cp.tile(plane,(2*(LINE-2),1))
    P[:,2]-=cp.repeat(cp.arange(.25,LINE-2,.5,dtype=F),len(plane))
    P[:,:3]+=rng.uniform(-.106,.106,P[:,:3].shape).astype(F)
    V=cp.zeros_like(P)
    n=len(P)
    print('J FLIP',n,'markers',flush=True)
    poses=np.load(RAW/'path.npy')
    def pose(f):
        i=(min(15.,f)-7)*128
        return poses[int(i)]*(1-i%1)+poses[min(len(poses)-1,int(i)+1)]*(i%1)
    def splat():
        grid.fill(0)
        run('scatter',n,np.int32(n),P,V,grid)
    t0=time.monotonic()
    for f in range(FIRST,LAST+1):
        steps=42 if f<=10 else 25 if f<=16 else 16
        dt=F(1./steps)
        for sub in range(steps):
            a=f-1+sub/steps
            start,end=pose(a),pose(a+1/steps)
            body=cp.asarray(np.r_[end[:3]/DX+[N/2,N/2,LINE],end[3:],
                                  (end[:3]-start[:3])*steps/DX].astype(F))
            splat()
            run('normalize_cells',cells,grid,floor,T,p,rho)
            smooth=ndi.gaussian_filter(rho,.72,truncate=2.)
            run('forces',cells,grid,smooth,vel,dt,F(G/DX),F(2.05))
            run('divg',cells,vel,T,floor,grid,rhs,dt)
            for _ in range(20):
                for parity in (0,1):run('redblack',cells,np.int32(parity),T,p,rhs)
            run('project',cells,post,vel,p,T,floor)
            run('plunge',n,np.int32(n),P,V,grid,post,body,dt,F(a))
        splat()
        mass=ndi.gaussian_filter(grid[...,3],.84)
        # The same anisotropic surface reconstruction as the duck. Keep a
        # half-cell lattice only within reach of a plausible air interface.
        low=8 if f<=18 else 18
        nz=max(2*LINE+14,int(P[:,2].max()*2)+8)-low
        field=cp.zeros((nz,2*N-1,2*N-1),F)
        run('reconstruct',n,np.int32(n),P,V,mass,field,np.int32(low),np.int32(nz))
        field=ndi.gaussian_filter(field,.74,truncate=2.6)
        # Sample coherent cohorts from the fast sheet for fine spray and
        # entrained bubbles. Marker indices persist throughout the solve.
        ids=cp.flatnonzero((P[:,3]>0)&(P[:,2]>LINE-12)&
                           ((V[:,2]>1.8)|(P[:,2]>LINE+3)|(V[:,3]>.055)))
        xyz=(P[ids,:3]-cp.asarray([N/2,N/2,LINE],F))*DX
        markers=cp.column_stack((xyz,V[ids,:3]*DX,V[ids,3],ids.astype(F))).get()
        # Restrict the contact solve to a square sharing its rim with the
        # shot's .018 grid. Preserve the deep cavity below the waterline.
        tile=field[:,32:289,32:289]
        data=cp.clip(tile*221,0,255).astype('u1').get()
        np.savez(RAW/f'{f:03d}.npz',rho=data,low=low,markers=markers)
        print(f,len(ids),np.round(np.percentile(markers[:,2],[50,98,100]),3) if len(ids) else [],
              round(time.monotonic()-t0,2),'s',flush=True)


if __name__=='__main__':
    assert sys.platform=='linux'
    if sys.argv[1:]==['solver']:
        solve()
    elif sys.argv[1:]==['surface']:
        subprocess.run([os.environ.get('SIM_PYTHON', sys.executable),'-u',str(ROOT/'fx/plop_surface.py')],check=True)
    else:
        RAW.mkdir(exist_ok=True,parents=True)
        collider()
        subprocess.run([os.environ.get('SIM_PYTHON', sys.executable),'-u',__file__,'solver'],check=True)
