"""Forty metres of annular free fall on the render machine.
The shutter vectors and the particle convention match fx.jet.particles.
Cache cross sections rather than six vertices per ring and only one
frame at a time. No Cycles or Blender dependencies in the simulator.
"""
import os
from pathlib import Path
import time
import cupy as cp
import numpy as np

CACHE = Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'jewel'))
N = 214
M = 289
G = 9.81
V0 = 2.25
R = 4.68
# Extend through the pool into the glass bell.
END = (np.sqrt(V0*V0 + 2*G*46) - V0)/G
PI = np.pi


def smooth(a, b, x):
    s = cp.clip((x-a)/(b-a), 0., 1.)
    return s*s*(3.-2.*s)


def flow(j, age, t):
    """Label a fluid element by a material angle and a launch time.
    Correlated pressure waves at the lip stretch on the way down.
    The inward component decays in the air moving with the fall.
    """
    a = j * (2.*PI/N)
    u = age / END
    l = t-age
    broad = .58*cp.sin(9*a+13*l)+.36*cp.cos(16*a-17*l)+.30*cp.sin(21*a+21*l)
    jet = (.5*cp.sin(2.417*j+34*l) + .32*cp.sin(3.715*j-56*l)
           + .25*cp.cos(1.887*j+21*l))
    pulse = .5*cp.cos(4.77*j+69*l)+.4*cp.sin(1.85*j-107*l)+.3*cp.cos(.55*j+133*l)
    fade = smooth(0,.25,u)
    spread = .062 + .44*u
    bend = .36*cp.sin(8*a-14*l) + .33*cp.sin(39*a+18*l) + .44*jet
    r = R - 1.83*(1-cp.exp(-.81*age)) + fade*spread*(broad+jet+.25*pulse)
    a = a + .023*age + fade*spread*.32*bend/r
    speed = V0+G*age
    z = 40.008-age*(V0+.5*G*age)
    # Start as one continuous weir, then gather the sheet into rims.
    # Local thickness*width*velocity stays constant up to breakup.
    mass = cp.maximum(.09, 1.+.47*broad+.42*jet+.35*pulse)
    neck = smooth(.14,.84,u)*smooth(.64,-.25,jet+.55*pulse-.16)
    width = PI*r/N * (1.04 - fade*(.19+.46*u)) * (1.+.54*fade*jet)
    depth = .013*PI*R/N * V0/speed/width*mass
    # At phone scale keep a subpixel rim along each luminous strand.
    depth = cp.maximum(depth, .008*(1.+.60*pulse))
    return cp.stack(cp.broadcast_arrays(r, a, z, width*(1.-.995*neck),
                    depth*(1.-.96*neck), fade*(.28*broad+1.2*jet+.6*pulse)), -1)


def shower(t, rng, n, mist):
    """Drops leave moving crests with their parent's velocity. Integrate
    the linear air drag analytically; the fine mist is carried outwards.
    """
    j = rng.randint(0,N,n)
    detach = rng.uniform(.24,2.62,n)
    age = (rng.uniform(0.,1.,n)*2.8+t)%2.8
    pos = flow(j, detach, t-age)
    r, a, z = pos[:,0],pos[:,1],pos[:,2]
    radius = (.006+.011*rng.uniform(0.,1.,n)**2 if mist else .010+.027*rng.uniform(0.,1.,n)**2)
    spread = rng.normal(0., .63 if mist else .32,n)
    ur = -.81*1.83*cp.exp(-.81*detach) + spread
    ut = rng.normal(.11,.32,n)
    vz = -V0-G*detach + rng.normal(0,.24,n)
    drag = (.025 if mist else .010)/radius
    vel = cp.stack([ur,ut,vz],-1)
    # The mist expands as the air entrained in the fall turns above the pool.
    wind = cp.stack([.25+1.95*smooth(9.,1.,z),.06+0*a,-G/drag-3.6],-1)
    q = cp.exp(-drag*age)[:,None]
    d = wind*age[:,None] + (vel-wind)*(1.-q)/drag[:,None]
    vel = wind + (vel-wind)*q
    ca, sa = cp.cos(a), cp.sin(a)
    def cart(rad,tan):
        return ca*rad-sa*tan, sa*rad+ca*tan
    x,y = cart(r+d[:,0],d[:,1])
    vx,vy = cart(vel[:,0],vel[:,1])
    z = z+d[:,2]
    radius *= smooth(0.,.08,age)*smooth(-4.,.2,z)*smooth(2.8,2.6,age)
    axis = (.003 if mist else .0045)
    return cp.stack([x,y,z,vx*axis,vy*axis,vel[:,2]*axis,radius],-1)


def bake(frames=range(-4,46), CACHE=CACHE, name=lambda f: f'{f:04d}'):
    start = time.monotonic()
    CACHE.mkdir(parents=True, exist_ok=True)
    pool = cp.get_default_memory_pool()
    pool.set_limit(size=512*1024**2)
    j = cp.arange(N)[:,None]
    # Uniform time spacing, slightly denser where the sheets are fastest.
    a = cp.linspace(0.,1.,M)[None,:]
    age = END * a*(1.24-.24*a)
    for f in frames:
        t = f/30
        rng = cp.random.RandomState(1291)
        data = dict(rings=flow(j,age,t), beads=shower(t,rng,41000,False),
                    mist=shower(t,rng,56000,True))
        cpu = {k:v.astype('f').get() for k,v in data.items()}
        assert all(np.isfinite(q).all() for q in cpu.values())
        start_r = cpu['rings'][:,0,0]
        assert np.max(np.abs(start_r-R)) < .001
        assert (cpu['rings'][:,-1,2] < -5.9).all()
        assert (cpu['beads'][:,-1]>.001).sum()>7500
        # Store droplets as halves; preserve full angular precision on the lip.
        tmp = CACHE / f'.{os.getpid()}.npz'
        np.savez(tmp, rings=cpu['rings'], beads=cpu['beads'].astype('f2'),
                 mist=cpu['mist'].astype('f2'))
        tmp.replace(CACHE/f'{name(f)}.npz')
        print(f, round(time.monotonic()-start,2), 's', pool.total_bytes()//2**20, 'MiB',flush=True)
    print('READY',flush=True)


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['between']:      # only the pictures between two frames, for 60 fps: -3.5 ... 44.5, numbered 2f
        bake([f+.5 for f in range(-4,45)], CACHE.with_name('jewel-60'), lambda f: f'{round(2*f):04d}')
    else: bake()
