"""Bake on the render machine, from blender/. Uses just NumPy and layout.
No Blender imports, no GPU context. The loader is fx/jet.py.
"""
import os
from pathlib import Path
import sys
import time
import numpy as np
from numpy import sin, cos, exp, sqrt, pi
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import layout

CACHE = Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'jet'))
FPS = 30
START, END = -4, 17
DT = 1/FPS
D = .009
Y, X = np.mgrid[-4.0:-.68:D, .10:4.26:D].astype('f')
BASE = np.array(layout.PLACE['merlion'][:2])
FACE, AIM = np.radians([134.,119.])
FORWARD = np.array([sin(AIM), -cos(AIM)])
SIDE = np.array([cos(AIM), sin(AIM)])
MOUTH = BASE + .281*np.array([sin(FACE),-cos(FACE)])
REACH, H = 1.06, 2.-226*.00162+layout.GROUND+.01
IMPACT = MOUTH + REACH*FORWARD
G = 5.8                         # time scale between park and tabletop
FALL = sqrt(2*(H-.042)/G)
SPEED = REACH/FALL
DOWN = .042/FALL


def ss(a, b, x):
    q = np.clip((x-a)/(b-a), 0, 1)
    return q*q*(3.-2.*q)


def stack(*q):
    return np.stack(np.broadcast_arrays(*q), axis=-1)


def eddy(t, key, frequency):
    """Band limited nozzle noise, indexed by emission time."""
    v = t*(2*pi*frequency)
    return (.54*sin(.71*v+2.53*key) + .36*sin(1.08*v+5.77*key)
            + .28*sin(1.68*v+1.39*key) + .21*sin(2.15*v+4.41*key))


def pump(t):
    return (.009*eddy(t, 8, 2.3) + .006*eddy(t, 11, 6.4),
            .010*eddy(t, 16, 3.5) + .005*eddy(t, 13, 8.4))


def wet_cells():
    poly = np.array(layout.spline(layout.BAY,12))
    inside = np.zeros(X.shape, bool)
    for a,b in zip(poly,np.roll(poly,-1,0)):
        if a[1] != b[1]:
            inside ^= ((Y>a[1]) != (Y>b[1])) & (X<a[0]+(Y-a[1])*(b[0]-a[0])/(b[1]-a[1]))
    for i,(x,y) in enumerate(layout.spline(layout.RIVER,10,False)[:12]):
        inside |= (X-x)**2+(Y-y)**2 < (.21-.0018*i)**2
    inside &= (X-BASE[0])**2 + (Y-BASE[1])**2 > .53**2
    inside[:,0] = False
    return inside


def propagator(wet):
    """Apply 2(cos(omega*dt)-1) to h, omega² = g k tanh(k depth).
    k² is the Neumann graph Laplacian. A Chebyshev series keeps the
    time step independent of the highest resolvable frequency. The
    shift at the origin preserves volume exactly in the closed basin.
    """
    i = np.flatnonzero(wet)
    neighbors = i[:,None] + np.array([-1,1,-X.shape[1],X.shape[1]])
    neighbors = np.where(wet.ravel()[neighbors],neighbors,i[:,None])
    centers = np.zeros(X.size, 'f')
    centers[i] = (neighbors == i[:,None]).sum(axis=1)
    centers = centers.reshape(X.shape)
    def twice(v):
        # 2*(L*D²/4-I). Dry cells stay at zero throughout the recurrence.
        r = centers*v
        r[1:] += v[:-1]
        r[:-1] += v[1:]
        r[:,1:] += v[:,:-1]
        r[:,:-1] += v[:,1:]
        r *= -.5
        r[~wet] = 0.
        return r
    q = np.pi*(np.arange(256)+.5)/256
    k = sqrt((cos(q)+1)*4)/D
    response = -4*sin(.5*DT*sqrt(G*k*np.tanh(.45*k)))**2
    n = np.arange(31)
    c = (2*cos(n[:,None]*q)@response/len(q)).astype('f')
    c[0] = -(c[1:]@(-1.)**n[1:])
    def step(z):
        a = c[-1]*z
        b = 0
        for v in c[-2:0:-1]:
            a,b = twice(a)-b+v*z,a
        return .5*twice(a)-b+c[0]*z
    return step


def basin():
    wet = wet_cells()
    advance = propagator(wet)
    x, y = X-IMPACT[0], Y-IMPACT[1]
    area = (abs(x)<.33)&(abs(y)<.33)
    u,v = x[area]*SIDE[0]+y[area]*SIDE[1], x[area]*FORWARD[0]+y[area]*FORWARD[1]
    # Let the river carry energy out of the picture.
    decay = (.991-.22*ss(.51,.12,X)).astype('f')
    h = np.zeros_like(X)
    dh = np.zeros_like(X)
    rng = np.random.default_rng(75)
    d = np.hypot(x,y)
    for f in range(-285,END+1):
        t = f*DT
        dx,dy = pump(t-FALL)
        r2 = ((u-dx)/.040)**2+((v-dy)/.056)**2
        force = (.5*r2-1.)*exp(-.5*r2)*(.006+.0038*eddy(t-FALL,1,2.7))
        # The packets in the impinging stream collapse off axis.
        for j in range(4):
            a,b = rng.normal(0,.052,2)
            r2 = ((u-a-dx)**2 + (v-b-dy)**2)/.019**2
            force += (.5*r2-1.)*exp(-.5*r2)*rng.uniform(.002,.009)
        dh *= decay
        dh += advance(h)
        dh[area] += .82*(force-force.mean())
        h += dh
        if f >= START:
            # Downflow and ascending foam at its rim. Suppress only the
            # unresolved steep tips where a single height ceases to exist.
            z = h.copy()
            z[area] = .040*np.tanh(z[area]/.040)
            z[area] += .016*exp(-((np.hypot(u-dx,v-dy)-.087)/.047)**2)
            print(f'{f:3}  rms at 0.5, 1.0  ', *(round(1000*z[abs(d-s)<.05].std(),3)
                                               for s in (.5,1.)), ' peak ', z.max(), flush=True)
            yield f,z,wet


def focus(z, wet):
    """Trace the studio sun reflected off wave facets into the quay.
    Project onto a vertical atlas viewed along the horizontal sun vector.
    Blur over a small angular aperture to avoid sampling individual facets.
    """
    nx,ny = 640,68
    gy,gx = np.gradient(z,D)
    canvas = np.zeros((ny,nx))
    ix = wet & (X<1.55) & (Y<-1.1)
    for a in (.15,.4,.65,.9):
        for b in (.15,.4,.65,.9):
            i,j = np.nonzero(ix)
            def sample(arr):
                return ((1-a)*((1-b)*arr[i,j]+b*arr[i,j+1])+
                        a*((1-b)*arr[i+1,j]+b*arr[i+1,j+1]))
            x,y = X[ix]+D*b, Y[ix]+D*a
            s,t = sample(gx),sample(gy)
            h = sample(z)
            r = 2*(.87-.72*s-.694*t)/(1+s*s+t*t)
            vx,vy,vz = -.72-r*s,-.694-r*t,r-.87
            to = np.zeros_like(x)
            live = vz>.1
            for _ in range(46):
                to[live] += .009
                k = np.rint(i+a+vy*to/D).astype(int)
                l = np.rint(j+b+vx*to/D).astype(int)
                live &= wet[k.clip(0,len(z)-1),l.clip(0,len(z[0])-1)] & (to*vz<.26)
            u = np.floor(((y+vy*to)*.72-(x+vx*to)*.694+3.4)/2.8*nx).astype(int)
            v = np.floor((h+vz*to)/.26*ny).astype(int)
            ok = (u>=0)&(u<nx)&(v>=0)&(v<ny-1)&(to>0)&(to<.41)
            np.add.at(canvas,(v[ok],u[ok]),1.)
    for _ in range(4):
        for axis in [0,1]:
            canvas = (np.roll(canvas,1,axis)+2*canvas+np.roll(canvas,-1,axis))*.25
    return np.clip((canvas-2.3)*.24,0,1)*ss(0,.04,np.arange(ny)[:,None]/ny)*ss(.9,.32,np.arange(ny)[:,None]/ny)


if __name__ == '__main__':
    from jet_spray import spray
    CACHE.mkdir(exist_ok=True,parents=True)
    start = time.monotonic()
    np.savez(CACHE/'grid.npz', x=X[0], y=Y[:,0])
    for frame,z,wet in basin():
        assert np.isfinite(z).all() and abs(z).max()<.10
        data = spray(frame*DT,z)
        data['lit'] = (255*focus(z,wet)).astype('u1')
        tmp = CACHE/'temp.npz'
        np.savez_compressed(tmp, z=z.astype('f2'), **data)
        tmp.replace(CACHE/f'{frame:04}.npz')
        print('baked',frame,'in',round(time.monotonic()-start,2),'s total',flush=True)
