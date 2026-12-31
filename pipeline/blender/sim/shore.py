"""Daylight water patches. Run in Blender's existing Python on the render machine.
island and sentosa supply the actual coastline functions. No scene is built.
"""
import os
from pathlib import Path
import sys
import time
import numpy as np
from numpy import exp, sqrt, sin, cos, pi
B = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B),str(B/'models')]
import layout as L
import island
from island import ss

OUT = Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'jet/shore'))
# One patch across the 38/39 cut. 77 has no foreground islet.
# keys: centre, cell count, last exposure, wind heading
PATCHES = {'cable':((-4.6,-10.6),(400,480),31,1.33),
           'bend':((-13.5,-4.),(480,512),31,1.04),
           'south':((4.,-5.),(400,320),73,1.28),
           'sands':((6.,-6.),(256,256),0,1.28)}
D = .040
G = 5.8


def spectrum(x,y,wind,seed):
    # Same directional k^-4 envelope as the dawn solver. A shorter
    # capillary length and slower clock suit the long view from the shore.
    rng = np.random.default_rng(seed)
    a,b = np.meshgrid(*(np.fft.fftfreq(len(v),D)*2*pi for v in (x,y)))
    k = np.maximum(np.hypot(a,b),.001)
    omega = sqrt(G*k*(1+(.006*k)**2)*np.tanh(.48*k))
    coeff = np.zeros_like(k,dtype='complex64')
    for theta,peak,rms in ((wind,4.9,.0073),(wind+.78,12.,.0020),(wind-.35,24.,.00075)):
        aligned = np.maximum((a*cos(theta)+b*sin(theta))/k,0)
        power = ((.095+.905*aligned**4)*exp(-(peak/k)**2-(k/(3.7*peak))**2)/k**4)
        z = (rng.standard_normal(k.shape)+1j*rng.standard_normal(k.shape))*sqrt(power)
        coeff += z*(rms/np.fft.ifft2(z).real.std())
    return lambda f: np.fft.ifft2(coeff*exp((-1j*f/30)*omega)).real.astype('f')


def beach(key,x,y):
    keep = L.ISLETS
    if key=='sands':
        L.ISLETS = [q for q in keep if q[0]!=(5.6,-7.)]
    try:
        land,bay = island.fields(x,y)
    finally:
        L.ISLETS = keep
    if key=='cable':
        import sentosa as s
        cx,cy,_,scale = L.PLACE['sentosa']
        ix = (abs(x-cx)<2.9)&(abs(y-cy)<2.1)
        a,b = (x[ix]-cx)/scale,(y[ix]-cy)/scale
        edge = np.maximum(s.sdist(s.MAIN,a,b),s.sdist(s.ISLE,a,b))
        edge += .022*s._noise(a,b,3.1,2.)+.010*s._noise(a,b,8.,5.)
        land[ix] = np.minimum(land[ix],-scale*edge)
    return np.where(bay<0,9.,land).astype('f'),bay<0


def bake(key,center,size,last,wind):
    t0 = time.monotonic()
    folder = OUT/key
    folder.mkdir(exist_ok=True,parents=True)
    x,y = [(c+D*(np.arange(n)-n//2)).astype('f') for c,n in zip(center,size)]
    X,Y = np.meshgrid(x,y)
    sea = spectrum(x,y,wind,405)
    d,harbour = beach(key,X,Y)
    fade = ss(0,1.3,np.minimum.reduce([X-x[0],x[-1]-X,Y-y[0],y[-1]-Y]))
    mask = (d<.67)&(d>-.15)
    s = d[mask]
    a,b = X[mask],Y[mask]
    # Integrate travel time in the shoaling zone. The leading crest
    # bends to the local shore normal and slows over the shallow bank.
    dist = np.arange(0,.8,.001)
    depth = .030+.121*dist+.12*dist**2
    travel = np.cumsum(.001/sqrt(G*depth))
    phase = (np.interp(s,dist,travel)+.104*sin(a*1.9+b*1.2)
             +.054*cos(4.7*a-3.4*b)+.025*sin(8.7*a+7.3*b))
    def front(f):
        t = f/30+phase
        wave = (.72*sin(4.6*t+.66)+.34*sin(6.3*t+1.46*a-.38*b)
                +.20*sin(3.1*t-.72*a+.37*b))
        return .019*wave+.0035*(wave**2-.32)
    np.savez_compressed(folder/'grid.npz', x=x,y=y,d=d.astype('f2'),near=np.flatnonzero(mask).astype('i'))
    # Receding water leaves a glossy band with a finite drying time.
    damp = np.zeros_like(s)
    for f in range(-62,last+1):
        run = front(f)
        damp = np.maximum(damp*.964,ss(-.009,.001,run+.32*s))
        if f<(-4 if last else 0): continue
        h = sea(f)
        h[harbour] *= .32
        h[mask] += (run-h[mask])*(1-ss(.07,.61,s))*.89
        h *= fade
        # Keep the fine froth moving with the last crest. The contact
        # itself is evaluated by Cycles after interpolation, not per vertex.
        roll = ss(.007,.020,run)*ss(.11,.24,s)*ss(.6,.31,s)
        temp = folder/'part.npz'
        np.savez_compressed(temp,h=np.round(h*1e5).astype('i2'),roll=(roll*255).astype('u1'),
                            damp=(damp*255).astype('u1'))
        temp.replace(folder/f'{f:04}.npz')
    print(key,'through',last,'in',round(time.monotonic()-t0,2),'s',flush=True)


if __name__=='__main__':
    for name in sys.argv[1:] or PATCHES:
        bake(name,*PATCHES[name])
