"""Bake only in the rental lane with python fx/jet_bake.py.
Reuses the A2 CUDA FLIP pressure solve. Coordinates are metres in the
board's nozzle frame (right, out, up), time in film frames.
"""
import sys,os,time,math,subprocess
from pathlib import Path
import numpy as np
sys.path[:0]=[os.getcwd(),os.path.abspath('sim')]
STORE=Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'merlion-h/v2'))
RAW=Path(__import__('tempfile').gettempdir())/'merlion-h-jet-v1'
N,Z=128,74
DX=.00375
ORIGIN=np.array([-N/2*DX,-.168,-.212],dtype='f')
V=.0945
G=.60*V*V
STEPS=50

def colliders():
    import bpy
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    import assemble
    from scipy.ndimage import gaussian_filter
    from film import reset
    reset()
    parts=assemble.bring('merlion')
    trees=[]
    for o in parts.objects:
        if not o.name.startswith(('Merlion • canines','Merlion • palate','Merlion • leonine','Merlion • almond')): continue
        me=o.data
        P=np.empty((len(me.vertices),3),'f')
        me.vertices.foreach_get('co',P.ravel())
        M=np.array(o.matrix_world)
        v=P@M[:3,:3].T+M[:3,3]
        p=(v-[0.,-.362,2.-226*.00162])*[-1.78,-1.78,1.78]
        me.calc_loop_triangles()
        idx=np.empty((len(me.loop_triangles),3),'i')
        me.loop_triangles.foreach_get('vertices',idx.ravel())
        a=p[idx]
        use=(a[:,:,1].max(1)>-.18)&(a[:,:,2].min(1)<.006)&(a[:,:,2].max(1)>-.25)&(np.abs(a[:,:,0]).min(1)<.18)
        trees.append(BVHTree.FromPolygons(p,idx[use],all_triangles=True))
        print(o.name,use.sum(),flush=True)
    assert len(trees)>=3
    raw=np.full((N,N),-.225,'f')
    for j,s in enumerate(np.arange(N)*DX+ORIGIN[1]):
        if s>.029: break
        for i,x in enumerate(np.arange(N)*DX+ORIGIN[0]):
            for tree in trees:
                q,_,_,_=tree.ray_cast(Vector((x,s,-.005)),Vector((0,0,-1)),.24)
                if q is not None: raw[j,i]=max(raw[j,i],q.z)
    bed=gaussian_filter(raw,.45)
    print('tooth centre / shoulder',np.round(bed[3:53:3,[64,72,82]],4),flush=True)
    np.save(RAW/'floor.npy',bed)
    # Front-facing lip and chin trace for the slowing splash fraction.
    relief=np.full((120,121),-.24,'f')
    for j in range(len(relief)):
        for i in range(121):
            origin=Vector(((i-60)*.0018,.061,-.054-j*.002))
            for tree in trees:
                q,_,_,_=tree.ray_cast(origin,Vector((0,-1,0)),.305)
                if q is not None: relief[j,i]=max(q.y,relief[j,i])
    np.save(RAW/'lip.npy',gaussian_filter(relief,.75))

    assert -.09<bed[40:46,65].max()<-.025

MOVE=r"""
extern "C" __global__ void emit(int n,float4 *P,float4 *V,const float4 *grid,const float3 *vel,
        const float2 *floor,float dt,float limit,float timeleft,float gravity) {
    ID; if(i>=n)return;
    float4 p=P[i],q=V[i];
    if(p.w<=0)return;
    int x=int(p.x),y=int(p.y),z=int(p.z);
    float u=p.x-x,v=p.y-y,w=p.z-z;
    float3 now=make_float3(0,0,0),old=now;
    float rho=0;
    LOOP {
        WEIGHT;
        old=old+vec(grid[j])*s;
        now=now+vel[j]*s;
        rho+=grid[j].w*s;
    }
    float3 a=vec(p),vv=now+(vec(q)-old)*.955f;
    float air=q.w*.9975f;
    float2 bed=bed_at(a.x,a.y,floor);
    float gap=a.z-bed.x;
    if(gap<.95f){
        float gx=.5f*(bed_at(a.x+1,a.y,floor).x-bed_at(a.x-1,a.y,floor).x);
        float gy=.5f*(bed_at(a.x,a.y+1,floor).x-bed_at(a.x,a.y-1,floor).x);
        float3 normal=unit(make_float3(-gx,-gy,1));
        float hit=fminf(0.f,dot3(vv,normal));
        air=fminf(1.f,air-.13f*hit);
        vv=vv-normal*(1.08f*hit);
        // Slip at polished stone, tack in the thin layer over the lip.
        vv=vv*(1.f-.052f*sat(1.f-gap));
        a.z=fmaxf(a.z,bed.x+.19f);
    }
    if(a.z>Z-16.f && a.y<60.f && vv.z>0) vv.z*=.70f;
    vv=vv*fminf(1.f,31.f*rsqrtf(dot3(vv,vv)+1.e-8f));
    a=a+vv*dt;
    // Store the exact B.C. flux, advanced to this shutter centre.
    if(a.y>=limit){
        a=a+vv*timeleft;
        a.z-=.5f*gravity*timeleft*timeleft;
        vv.z-=gravity*timeleft;
        p.w=-1;
    }else if(a.x<2||a.y<2||a.z<2||a.x>N-3||a.y>N-3||a.z>Z-3){P[i].w=0;return;}
    P[i]=make_float4(a.x,a.y,a.z,p.w);
    V[i]=make_float4(vv.x,vv.y,vv.z,air);
}
"""
def solve():
    import cupy as cp
    import tank
    from cupyx.scipy.ndimage import gaussian_filter
    F=np.float32
    src=('#define N %d\n#define Z %d\n#define DX %.10ff\n'%(N,Z,DX)+
         tank.CUDA.partition('extern "C" __global__ void gather')[0]+MOVE)
    module=cp.RawModule(code=src,options=('--use_fast_math',))
    kernels={k:module.get_function(k) for k in ('scatter','normalize_cells','forces','divg','redblack','project','emit')}
    def run(k,count,*args):
        kernels[k](((count+255)//256,),(256,),args)
    cells=N*N*Z
    grid=cp.empty((Z,N,N,4),'f')
    vel,post=(cp.empty((Z,N,N,3),'f') for i in range(2))
    rhs=cp.empty((Z,N,N,2),'f')
    T=cp.zeros((Z,N,N),'i')
    rho,pr=(cp.zeros((Z,N,N),'f') for i in range(2))
    bed=np.load(RAW/'floor.npy')
    floor=cp.asarray(np.stack(((bed-ORIGIN[2])/DX,np.zeros_like(bed)),2).astype('f'))
    dt=F(1./STEPS)
    rng=np.random.default_rng(179)
    # A staggered stack of elliptic nozzle sections. Weak swirl and a
    # rough boundary layer inject vorticity into the pressure projection.
    x,z=np.meshgrid(np.arange(-.045,.046,.5*DX),np.arange(-.032,.033,.5*DX))
    rad=np.hypot(x/.042,z/.029)
    x,z,rad=(a[rad<1] for a in (x,z,rad))
    a=np.arctan2(z,x)
    count=len(x)
    P=cp.empty((0,4),'f')
    U=cp.empty_like(P)
    capacity=400000
    ticks=time.monotonic()
    for f in range(10,63):
        p=np.empty((STEPS,count,4),'f')
        v=np.empty_like(p)
        t=f-1+(np.arange(STEPS)[:,None]+.5)/STEPS
        pulse=1+.048*np.sin(1.54*t)+.022*np.cos(.84*t)
        roll=.028*np.sin(1.26*t-2*a)+.032*np.cos(3.57*t+4*a)+.017*np.sin(9.7*t-7*a)
        p[...,0]=(x*(pulse+roll)+.0016*np.sin(.97*t)-ORIGIN[0])/DX
        p[...,1]=10.3
        p[...,2]=(-.0454+z*(pulse+roll)+.0014*np.cos(2.1*t)-ORIGIN[2])/DX
        p[...,:3]+=rng.uniform(-.103,.103,p[...,:3].shape)
        p[...,3]=1.
        v[...,0]=.54*np.cos(.97*t)+.44*np.sin(a*2+2.68*t)*rad-.48*np.sin(a)*rad
        v[...,1]=V/DX*(1+.023*np.sin(1.57*t)-.085*rad**7+.037*np.cos(3*a-3.41*t)*rad)
        v[...,2]=V/DX*(.083+.012*np.sin(1.1*t))+.43*np.cos(3*a+2.01*t)*rad+.48*np.cos(a)*rad
        v[...,:3]+=rng.normal(0,.19,v[...,:3].shape)
        v[...,3]=0
        old=len(P)
        P=cp.concatenate((P,cp.asarray(p.reshape(-1,4))))
        U=cp.concatenate((U,cp.asarray(v.reshape(-1,4))))
        for j in range(STEPS):
            n=old+count*(j+1)
            grid.fill(0)
            run('scatter',n,np.int32(n),P,U,grid)
            run('normalize_cells',cells,grid,floor,T,pr,rho)
            sm=gaussian_filter(rho,.72,truncate=2.)
            run('forces',cells,grid,sm,vel,dt,F(G/DX),F(.46))
            run('divg',cells,vel,T,floor,grid,rhs,dt)
            for k in range(15):
                for parity in (0,1):run('redblack',cells,np.int32(parity),T,pr,rhs)
            run('project',cells,post,vel,pr,T,floor)
            run('emit',n,np.int32(n),P,U,grid,post,floor,dt,F(N-7),F(1-(j+1)/STEPS),F(G/DX))
        take=P[:,3]!=0
        r=cp.concatenate((P[take],U[take]),axis=1).get()
        r[:,:3]=r[:,:3]*DX+ORIGIN
        r[:,4:7]*=DX
        with (RAW/'tmp.npy').open('wb') as out: np.save(out,r)
        os.replace(RAW/'tmp.npy',RAW/f'{f:03}.npy')
        keep=P[:,3]>0
        P,U=P[keep],U[keep]
        print(f,len(P),len(r)-len(P),round(time.monotonic()-ticks,1),flush=True)
        assert len(P)<capacity

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='solver':solve()
    else:
        assert sys.platform=='linux'
        STORE.mkdir(exist_ok=True,parents=True)
        RAW.mkdir(exist_ok=True,parents=True)
        colliders()
        python=os.environ.get('SIM_PYTHON', sys.executable)
        subprocess.run([python,'-u',__file__,'solver'],check=True)
        subprocess.run([python,'-u',str(Path(__file__).with_name('jet_surface.py')),
                        *map(str,range(16,63))],check=True)
