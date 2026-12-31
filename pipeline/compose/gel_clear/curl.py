"""Quadratic MLS-MPM in mouth coordinates, pouch widths / film frame.
Weakly compressible bulk response and regularised Herschel-Bulkley shear.
Inlet particles are driven until they leave the slit, then free."""
import numpy as np, torch as t, math, os
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes
os.makedirs('cache',exist_ok=True)
t.set_default_device('cuda')
t.manual_seed(528)
h=.027
dt=1/288
N=96
origin=t.tensor([1.27,1.57,.44])
I=t.eye(3)
offset=t.cartesian_prod(*[t.arange(3)]*3)
stride=t.tensor([N*N,N,1])
d=h/2
X,Y,Z=t.cartesian_prod(t.arange(-.32,.32,d),t.arange(-.18,.18,d),t.arange(-1.75,.02,d)).T
r=(X/.284)**2+((Y-.019*t.sin(14*X)) / (.148+.016*t.cos(23*X)+.007*t.sin(62*X)))**2
# Narrowing slit as pressure releases. The main ribbon catches a fine
# side streak at the torn corner, left behind as the head curls over.
pinch=((-Z-.54)/.32).clamp(0,1)
pinch=pinch**2*(3-2*pinch)
tail=((X+.06*pinch)/(.284-.122*pinch))**2+((Y-.019*t.sin(14*X))/(.145-.058*pinch+.011*t.cos(23*X)))**2
filament=((X-.196)/.046)**2+((Y+.044)/.043)**2
r=t.minimum(tail,filament)
keep=(r<1)&(Z<.02-.096*r+.018*t.sin(25*X))
p=t.stack([X,Y,Z],1)[keep]+d*.18*(t.rand((int(keep.sum()),3))-.5)
# Carry persistent particle ids and local shape tensors for entrained air
ids=t.multinomial(((1-r[keep]).clamp(min=0)**.8)*(.62+.38*t.cos(22*p[:,2]+8*p[:,0])),660)
radius=.00165+.011*t.rand(len(ids))**5
radius[::32]=t.linspace(.013,.026,len(radius[::32]))
A=I.repeat(len(ids),1,1)
v=t.zeros_like(p)
C=t.zeros(len(p),3,3)
J=t.ones(len(p))
grid=t.zeros(N**3,4)
one=t.ones(len(p),1)
def dump(k):
    xyz=p.cpu().numpy()
    xyz=xyz[xyz[:,2]>-.196]
    dx=.009
    lo=xyz.min(0)-.10
    q=(xyz-lo)/dx
    shape=np.ceil(q.max(0)+12).astype(int)
    rho=np.zeros(shape,'f')
    i=q.astype(int)
    for off in np.ndindex(2,2,2):
        j=i+off
        np.add.at(rho,tuple(j.T),np.prod(1-abs(q-j),axis=1))
    rho=gaussian_filter(rho,2.45)*(d/dx)**3
    # choose the isosurface by displaced volume
    iso=np.partition(rho.ravel(),-round(len(q)*(d/dx)**3))[-round(len(q)*(d/dx)**3)]
    verts,faces,_,_=marching_cubes(rho,iso,gradient_direction='ascent')
    verts=verts*dx+lo
    b=p[ids].cpu().numpy()
    # clearance for air/gel boundaries
    from scipy.spatial import cKDTree
    clear=cKDTree(verts).query(b)[0]
    rad=radius.cpu().numpy()*np.clip((clear-.006)/.027,0,1)*(b[:,2]>-.15)
    np.savez_compressed('cache/%03d.npz'%k,v=verts,f=faces.astype('i'),b=b,a=A.cpu().numpy(),r=rad.astype('f'))
    print(k, len(verts),np.round(xyz.min(0),2),np.round(xyz.max(0),2),round(float(iso),3),float(J.min()),float(J.max()),flush=True)
for step in range(20*288+1):
    u=step*dt
    if step%144==0: dump(18+step//144)
    speed=np.interp(u,[0,1,3,5.5,7,9,12,16,20],[.038,.085,.157,.142,.098,.067,.02,.006,0])
    wet=p[:,2]>-.25
    x=p[wet]
    a=x[:,2]
    feed=((.035-a)/.074).clamp(0,1)
    w=v[wet]
    w=w*(1-feed[:,None])
    w[:,2]+=feed*speed
    # slit slews as fingers roll the pouch
    w[:,0]+=feed*speed*(.36*math.cos(.77*u)+.08)
    w[:,0]-=feed*speed*.12*(x[:,0]>.16)*(u>5)
    w[:,1]-=feed*speed*(.065+.105*math.sin(u))
    L=C[wet]*(1-feed[:,None,None])
    j=J[wet]*(1-feed)+feed
    D=.5*(L+L.mT)
    tr=D.diagonal(dim1=1,dim2=2).sum(1)
    D=D-tr[:,None,None]*I/3
    rate=(2*D.square().sum((1,2))+.0001).sqrt()
    mu=(.00065/rate+.00125*rate**(-.46)).clamp(max=.0032)
    stress=.64*(j-1)[:,None,None]*I+2*mu[:,None,None]*D
    affine=L-4*dt/h**2*stress
    g=(x+origin)/h
    base=(g-.5).floor().long()
    s=g-base
    wt=t.stack((.5*(1.5-s)**2,.75-(s-1)**2,.5*(s-.5)**2),1)
    W=wt[:,offset[:,0],0]*wt[:,offset[:,1],1]*wt[:,offset[:,2],2]
    ix=((base*stride).sum(1)[:,None]+(offset*stride).sum(1)).flatten()
    delta=(offset[None]-s[:,None])*h
    grid.zero_()
    mom=w[:,None]+delta@affine.mT
    grid.index_add_(0,ix,t.cat([(W[:,:,None]*mom).view(-1,3),W.view(-1,1)],1))
    G=grid[ix]
    gw=(G[:,:3]/G[:,3:].clamp(min=1e-10)).view(-1,27,3)*W[:,:,None]
    vel=gw.sum(1).clamp(-.23,.23)
    vel[:,2]-=dt*.018
    vel[:,1]-=dt*.0035
    # Yield and relax when squeeze pressure falls away.
    vel *= math.exp(-dt*.28*min(1,max(0,(u-12)/3)))
    v[wet]=vel
    C[wet]=4/h**2*(gw.mT@delta)
    J[wet]=(j*(1+dt*tr)).clamp(.92,1.08)
    A=A+dt*(C[ids]@A-.62*(A-I))
    A=A/t.linalg.det(A).clamp(min=.1)[:,None,None]**(1/3)
    p[wet]+=dt*vel
    p[~wet,2]+=dt*speed
