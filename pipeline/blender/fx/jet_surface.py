"""Turn the 3D contact simulation and its flux through the exit plane
into coherent optical surfaces. Run with $SIM_PYTHON after jet_bake.py."""
import sys, os, time
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes
from jet_bake import RAW, STORE, G, V, DX


def peel(src,j,age):
    """Secondary splashes originate in contact and in the top meniscus.
    Advect the cohorts continuously even when the parent sheet tears."""
    rng=np.random.default_rng(472+j)
    birth=src[(src[:,1]>-.012)&(src[:,1]<.055)&(src[:,5]>.056)]
    dist=np.hypot(birth[:,0],1.32*(birth[:,2]+.039))
    outer=birth[(dist>.035)&(dist<.064)]
    if not len(outer):return np.empty((0,7))
    vel=outer[:,[4,6]]
    away=outer[:,[0,2]]+[0,.039]
    radial=away/np.maximum(np.linalg.norm(away,axis=1,keepdims=True),1e-6)
    shear=np.maximum(.0002,(radial*vel).sum(1))
    w=shear+.001+.003*outer[:,7]
    n=47
    ids=rng.choice(len(outer),n,p=w/w.sum())
    p=outer[ids].copy()
    # Inherit eddy direction and release the radial fraction of the
    # pressure at the free-air interface into a punctuated sheet of spray.
    lift=rng.uniform(.005,.026,n)*(1.+p[:,7]*.2)
    p[:,[4,6]]+=radial[ids]*lift[:,None]
    p[:,6]+=.0085
    p[:,5]*=rng.uniform(.61,1.03,n)
    u=age+rng.random(n)
    p[:,:3]+=u[:,None]*p[:,4:7]
    p[:,2]-=.5*G*u*u
    p[:,6]-=G*u
    radius=(.00072+.00375*rng.random(n)**2.9)*np.clip(u*2,.2,1.)
    return np.column_stack((p[:,:3],p[:,4:7],radius))

def surface(f):
    t=time.monotonic()
    shape=(120,354,128)
    scale=np.array([.00275,.0051,.0028],'f')
    left=np.array([-.165,-.15,-.204],'f')
    STORE.mkdir(exist_ok=True,parents=True)
    water=[]
    spray=[]
    for j in range(f,max(9,f-21),-1):
        src=np.load(RAW/f'{j:03d}.npy',mmap_mode='r')
        age=f-j
        if age<13:spray.append(peel(src,j,age))
        q=src[src[:,3]<0] if age else np.array(src)
        rng=np.random.default_rng(j+1803)
        if len(q):
            # Peel filaments from the fastest outward moving markers.
            jet=q[(q[:,3]<0)&(q[:,5]>.064)&(q[:,2]>-.085)]
            if len(jet):
                r=jet[:,[0,2]]+[0,.06]
                r=r/np.maximum(np.linalg.norm(r,axis=1,keepdims=True),.0001)
                shear=(r*(jet[:,[4,6]]+[0,.018])).sum(1)
                use=np.flatnonzero(shear>np.percentile(shear,88))
                ii=rng.choice(use,min(34,len(use)),replace=False)
                w=jet[ii].copy()
                w[:,[4,6]]+=r[ii]*rng.uniform(.001,.009,(len(ii),1))
                w[:,:3]+=w[:,4:7]*age
                w[:,2]-=.5*G*age*age
                w[:,6]-=G*age
                sizes=.00068+.0041*rng.random(len(w))**3
                spray.append(np.column_stack((w[:,:3],w[:,4:7],sizes)))
        if age:
            q[:,:3]+=q[:,4:7]*age
            q[:,2]-=.5*G*age**2
            q[:,6]-=G*age
        water.append(q)
    a=np.concatenate(water)
    p=a[:,:3].copy()
    p[:,2]+=.3*p[:,1]**2
    indices=((p-left)/scale+.5).astype('i')
    valid=((indices>1)&(indices<np.asarray(shape)-2)).all(1)
    flat=np.ravel_multi_index(indices[valid].T,shape)
    density=np.bincount(flat,minlength=np.prod(shape)).reshape(shape).astype('f')
    occ=8*np.prod(scale)/DX**3
    density/=occ
    # Smooth along the fast direction over the length of one shutter.
    density=gaussian_filter(density,(.93,1.42,.95),truncate=2.6)
    radius=np.arange(shape[1])*scale[1]+left[1]
    field=density/np.interp(radius,[-.1,.08,.30,.55,1.4],[.38,.37,.32,.24,.152]).astype('f')[None,:,None]
    # Thin overflow over the two canines. Slow films escape on either
    # side of the core. Perforate below one marker thickness, retaining
    # the faster ridges as streamwise ligaments.
    xx=(np.arange(shape[0])*scale[0]+left[0])[:,None,None]
    ss=radius[None,:,None]
    zz=(np.arange(shape[2])*scale[2]+left[2])[None,None,:]
    fringe=np.clip((np.abs(xx)-.042-.019*np.maximum(0.,ss))/.04,0,1)
    perforation=.5+.5*np.sin(394*xx+81*zz+19*(ss-f*V)+np.sin(292*zz+48*(ss-f*V)))
    field/=1.+fringe*(.63+1.86*perforation**2)*np.clip((ss-.017)*8,0,1)
    field[[0,-1]]=0
    field[:,[0,-1]]=0
    field[:,:,[0,-1]]=0
    verts,faces,_,_=marching_cubes(field,1,allow_degenerate=False)
    i,j=faces.ravel(),faces[:,[1,2,0]].ravel()
    counts=np.bincount(i,minlength=len(verts)).clip(1)
    for k in [.53,.49,.33]:
        mean=np.stack([np.bincount(i,v[j],minlength=len(verts))/counts for v in verts.T],1)
        verts+=k*(mean-verts)
    trapped=np.bincount(flat,weights=a[valid,7],minlength=np.prod(shape)).reshape(shape).astype('f')
    trapped=gaussian_filter(trapped/occ,(1.2,1.9,1.23),truncate=2.2)
    core=map_coordinates(trapped,verts.T,order=1)/np.maximum(map_coordinates(density,verts.T,order=1),.04)
    verts=left+scale*verts
    x,s,z=verts.T
    phase=s-f*V
    fold=np.sin(223*x+31*phase+np.sin(129*z+57*phase))+np.cos(282*z+29*phase+np.sin(111*x+66*phase))
    slow=np.sin(132*x+53*z+19*phase+.48*np.sin(59*phase-71*z))
    air=np.clip(.004+.065*core+np.clip((s-.064)*.93,0,.39)*np.maximum(.015,.53+.49*fold+.51*slow)**1.65,.004,.64)
    z-=.3*s**2
    wet=np.clip((np.abs(x)-.035)/.029,0.,1.)*np.exp(-((s+.008)/.038)**2)
    z-=wet*np.maximum(z+.066,0)*.75
    air*=1.-.89*wet
    # Orient the optical surface consistently, including overhangs.
    tri=verts[faces]
    if np.einsum('ij,ij->',tri[:,0],np.cross(tri[:,1],tri[:,2]))<0: faces=faces[:,::-1]
    # Isolated markers are resolved as refracting spray, preserving velocities.
    ids=np.flatnonzero(valid)[::167]
    ids=ids[field[tuple(indices[ids].T)]<.66]
    b=a[ids]
    spray.append(np.column_stack((b[:,:3],b[:,4:7],.00065+.0025*np.clip(b[:,7]+.28,0,1))))
    drops=np.concatenate(spray).astype('f')
    drops=drops[(drops[:,1]<1.65)&(drops[:,2]>-.72)&(np.abs(drops[:,0])<.26)]
    # A slower film falls along the chin from the wet lips. The relief
    # was ray-cast from this very head in jet_bake.colliders.
    relief=np.load(RAW/'lip.npy')
    near=a[(a[:,1]>-.012)&(a[:,1]<.026)&(a[:,2]<-.063)&(a[:,7]>.01)]
    x0=np.array([-.080,-.053,-.032,.021,.044,.068,.079])
    mass=np.histogram(near[:,0],bins=[-.092,-.068,-.04,-.004,.03,.057,.073,.091])[0]
    x0=x0[mass>5]
    d=np.arange(85)[None,:]
    cx=x0[:,None]+.0019*np.sin(134*x0[:,None]+.082*d)+.0013*np.sin(2.82*x0[:,None]-.124*d)
    cz=-.072-.00158*d+np.zeros_like(cx)
    cs=map_coordinates(relief,[(-cz-.054)/.002,60+cx/.0018],order=1,mode='nearest')
    strand=.5+.5*np.sin(134*x0[:,None]-.21*d+f*.98)
    radius=.0017*(1.-.51*d/85)+.0016*strand**5
    radius*=np.clip(14.-.17*d+3.*np.sin(251*x0[:,None]),0.,1.)
    angle=2*np.pi*np.arange(9)/9
    drip=np.stack((cx[:,:,None]+radius[:,:,None]*np.cos(angle),
                   cs[:,:,None]+radius[:,:,None]*np.sin(angle),cz[:,:,None]+np.zeros_like(angle)),-1)
    winding=np.arange(drip.size//3).reshape(drip.shape[:3])
    ix=winding[:,:-1]
    jx=np.roll(ix,-1,axis=2)
    inds=np.stack((ix,ix+9,jx,jx,ix+9,jx+9),-1).reshape(-1,3)
    faces=np.vstack((faces,inds+len(verts)))
    verts=np.vstack((verts,drip.reshape(-1,3)))
    air=np.r_[air,np.full(drip.size//3,.012)]
    path=STORE/f'{f:03d}.npz'
    with path.with_suffix('.tmp').open('wb') as out:
        np.savez(out,p=verts.astype('f'),tri=faces.astype('i'),air=air.astype('f'),drops=drops)
    os.replace(path.with_suffix('.tmp'),path)
    print('FLIP surface',f,len(verts),len(drops),round(time.monotonic()-t,2),flush=True)
if __name__=='__main__':
    for f in map(int,sys.argv[1:]): surface(f)
