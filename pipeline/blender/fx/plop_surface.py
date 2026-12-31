"""Extract the entry cavity, the ejected film and its airborne fraction.
Run by plop_bake.py surface with $SIM_PYTHON. Lengths are now in box units.
"""
import os
import time
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from skimage.measure import marching_cubes
from plop_bake import RAW, STORE, DX, LINE, FIRST, LAST, G

D = DX/2
HALF = 128
t = np.arange(-HALF,HALF+1,dtype='f')*D
X,Y = np.meshgrid(t,t)
R = np.hypot(X,Y)


def smooth(a,b,x):
    v = np.clip((x-a)/(b-a),0.,1.)
    return v*v*(3.-2.*v)


def spray(seeds):
    """Follow families of unresolved droplets peeled off the fastest
    rising markers. Their horizontal momentum sets the secondary ripples."""
    rng = np.random.default_rng(2401)
    droplets = []
    for f,markers in seeds.items():
        rise = markers[:,5]
        r = np.hypot(*markers[:,:2].T)
        use = (markers[:,2]>.04)&(rise>.013)&(r<.82)
        if f<=11: use &= r>.22
        m = markers[use]
        if not len(m): continue
        w = m[:,5]**2
        count = {9:29,10:24,11:14,15:6,16:3}[f]
        for source in m[rng.choice(len(m),count,p=w/w.sum())]:
            point,vel = source[:3],source[3:6]
            out = point[:2]/max(.01,np.linalg.norm(point[:2]))
            sideways = np.array([-out[1],out[0]])
            vz = rng.uniform(.042,.165) if f<14 else rng.uniform(.016,.087)
            vx = rng.uniform(.011,.124) if f<14 else rng.uniform(.022,.091)
            path = np.r_[out*vx+sideways*rng.normal(0,.022),vz]+vel*rng.uniform(.51,.94)
            radius = .005+.022*rng.random()**2.35
            for k in range(rng.integers(2,6)):
                size = radius if not k else rng.uniform(.0025,.0098)
                v = path+rng.normal(0.,.011,(3,))*k**.58
                # Smaller beads have a shorter ballistic range.
                v *= .72+.28*min(1.,size/.011)
                start = f+rng.uniform(-.33,.28)
                p = point+vel*(start-f)
                hit = (v[2]+np.sqrt(max(0.,v[2]**2+2*G*p[2])))/G
                droplets.append([start,*p,*v,size,start+hit])
    return np.asarray(droplets,'f')


def bubbles(seeds):
    """A roll of air is trapped by the plunging rind and another by
    the collapsing cavity. Track them up through the outgoing current."""
    rng = np.random.default_rng(4617)
    cloud = []
    for f in (9,10,13,14):
        m = seeds[f]
        m = m[(m[:,2]<-.015)&(np.hypot(*m[:,:2].T)<.58)]
        if not len(m): continue
        w = .06+m[:,6]
        for seed in m[rng.choice(len(m),27,p=w/w.sum())]:
            centre = seed[:3]+seed[3:6]*.45
            centre[2] -= rng.uniform(.10,.39)
            spread = rng.uniform(.024,.082)
            flow = seed[3:5]*.14+rng.normal(0,.011,2)
            for k in range(rng.integers(5,13)):
                p = centre+rng.normal(0,spread,3)
                size = .0023+.0127*rng.random()**3.8
                birth = f+rng.uniform(-.6,1.2)
                speed = rng.uniform(.022,.054)+size*1.65
                age = min(-p[2]/speed,rng.uniform(4,13))
                if age>1: cloud.append([birth,*p,*flow,speed,size,age])
    return np.asarray(cloud,'f')


def sample(f,spray,cloud):
    start,x,y,z,u,v,w,r,end = spray.T
    t = f-start
    size = r*smooth(-.25,.47,t)*(1-smooth(end-.54,end,f))
    drops = np.stack((x+u*t,y+v*t,z+w*t-.5*G*t*t,size,u,v,w-G*t),1)
    hits = np.stack((x+u*(end-start),y+v*(end-start),f-end,r),1)
    hits = hits[(f>end)&(f-end<6.5)&(r>.0085)]
    start,x,y,z,u,v,w,r,life = cloud.T
    t = f-start
    drift = 3.2*(1-np.exp(-np.maximum(0,t)/3.2))
    size = r*smooth(-.2,.8,t)*(1-smooth(life-1.6,life,t))*(1-smooth(21.,28.,f))
    air = np.stack((x+u*drift+.013*np.sin(.52*t+21.*y),
                    y+v*drift+.017*np.cos(.56*t+25.*x),z+w*t,size,u,v,w),1)
    return drops[size_valid(drops)],air[size_valid(air)],hits


def size_valid(p):
    return p[:,3]>.0015


def reconstruct(f,src):
    rho = src['rho'].astype('f')/221.
    z = (np.arange(len(rho),dtype='f')+int(src['low'])-2*LINE)*D
    # The active band slowly loses height into the sponge. Measure it on
    # the calm outer shore, preserving relative pressure and wave heights.
    level = np.median(z[len(z)-1-np.argmax(rho[::-1]>.365,axis=0)][R>1.06])
    z -= level
    # A thinner isosurface through the ascending sheet than in the pool.
    iso = .37-.184*smooth(.008,.138,z)
    field = (rho-iso[:,None,None])*3.5
    # Anisotropic smoothing bridges the last gaps in a film thinner than
    # one cell. Erode only these thin patches. Carry the weak spots with
    # the expanding front, leaving thick fingers on either side of a tear.
    if f <= 14:
        angle = np.arctan2(Y,X)
        phase = R-.087*(f-10)
        vein = (np.sin(8*angle+3.1*phase+.1)+.93*np.sin(17*angle-5.5*phase+.8)
                +.63*np.cos(31*angle+phase*11.)+.45*np.cos(52*angle-4*phase))
        hole = smooth(-1.,1.34,vein)*smooth(.265,.435,R)
        stretch = smooth(9.05,11.35,f)*smooth(.055,.154,z)
        field -= 2.10*stretch[:,None,None]*hole[None,:,:]
    # Terminate only the deep submerged trail below the diving fruit.
    depth = min(.54, -z[0]-.021)
    field = np.maximum(field,np.clip((-depth-z[:,None,None])/D,-1.,1.))
    field[-1] = -1.
    # An exact shared rim with the outer wave grid. Clear stray markers at
    # its edge before tapering height, to keep the cut single-valued.
    taper = 1-smooth(.985,1.126,R)
    flat = np.clip(.002-z/D,-1.,1.)[:,None,None]
    field = taper*np.clip(field,-1.,1.)+(1-taper)*flat
    verts,faces,_,_ = marching_cubes(field,0,allow_degenerate=False)
    verts = verts[:,::-1].copy()*D+np.array([-HALF*D,-HALF*D,z[0]],'f')
    area = np.cross(verts[faces[:,1]]-verts[faces[:,0]],verts[faces[:,2]]-verts[faces[:,0]])
    if area[:,2].sum()<0: faces = faces[:,::-1].copy()
    border = np.max(np.abs(verts[:,:2]),axis=1)>HALF*D-.0001
    i,j = faces.ravel(),faces[:,[1,2,0]].ravel()
    count = np.bincount(i,minlength=len(verts)).clip(1)
    for amount in (.54,.49,.45,.38):
        midpoint = np.stack([np.bincount(i,axis[j],minlength=len(verts))/count for axis in verts.T],1)
        verts[~border] += amount*(midpoint[~border]-verts[~border])
    # Advect a froth tracer from folding contact and high vertical flux.
    m = src['markers']
    ix = np.rint(m[:,:2]/D+HALF).astype('i')
    ok = (ix.min(1)>=0)&(ix.max(1)<=2*HALF)
    signal = m[:,6]*.69+np.clip(np.abs(m[:,5])*4.8,0,1)*.47
    foam = np.zeros(R.shape,'f')
    np.maximum.at(foam,(ix[ok,1],ix[ok,0]),signal[ok])
    foam = gaussian_filter(foam,1.48)
    x,y,h = verts.T
    air = map_coordinates(foam,[y/D+HALF,x/D+HALF],order=1)
    radius = np.hypot(x,y)
    # Fade the last capillary ripples before the duck arrives.
    mask = (1-smooth(.74,1.105,radius))*(1-smooth(17.,25.,f))
    if f <= 14:
        # Continue the surviving tips outward over the final substep.
        # Local height follows the actual unbroken marker sheet.
        stretch = smooth(.087,.327,h)*smooth(.26,.49,radius)*smooth(9.,11.6,f)
        outward = .122*stretch/np.maximum(.1,radius)
        x += x*outward
        y += y*outward
    h *= mask
    h[border] = 0.
    air = mask*(air+.51*smooth(.036,.235,h))
    return verts,faces,air


def main():
    t0=time.monotonic()
    STORE.mkdir(parents=True,exist_ok=True)
    seeds = {f:np.load(RAW/f'{f:03d}.npz')['markers'] for f in (9,10,11,13,14,15,16)}
    spray_data = spray({f:seeds[f] for f in (9,10,11,15,16)})
    captured = bubbles(seeds)
    for f in range(FIRST+1,LAST):
        with np.load(RAW/f'{f:03d}.npz') as src:
            p,tri,foam = reconstruct(f,src)
        drops,air,hits = sample(f,spray_data,captured)
        target = STORE/f'{f:03d}.npz'
        with target.with_suffix('.tmp').open('wb') as out:
            np.savez(out,p=p,tri=tri,foam=foam.astype('f'),drops=drops,air=air,hits=hits)
        os.replace(target.with_suffix('.tmp'),target)
        print(f,len(p),np.round([p[:,2].min(),p[:,2].max()],3),len(drops),len(air),len(hits),
              round(time.monotonic()-t0,1),flush=True)


if __name__=='__main__': main()
