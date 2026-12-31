"""GPU gravity–capillary waves. Coordinates in scene units, time in exposures."""
import numpy as np
import cupy as cp
from cupyx.scipy import ndimage as ndi

G = 9.81 / .08 / 900
CAP = .072 / 1000 / .08**3 / 900
F = cp.float32

def smooth(a,b,v):
    t = ((v-a)/(b-a)).clip(0.,1.) if hasattr(v,'clip') else min(1.,max(0.,(v-a)/(b-a)))
    return t*t*(3-2*t)

def lattice(n, width):
    x = cp.arange(n,dtype=F)*(width/n)-width/2
    return cp.meshgrid(x,x)

def dispersion(n, width, depth):
    k = (cp.fft.fftfreq(n)*n*(2*np.pi/width)).astype(F)
    x,y = cp.meshgrid(k,k)
    K = cp.hypot(x,y)
    return x,y,K,cp.sqrt((G*K+CAP*K**3)*cp.tanh(depth*K))

def sample(grid, coords):
    return ndi.map_coordinates(grid,coords,order=1,mode='nearest')

class Spectrum:
    """Two wind directions, independent Gaussian phases. Real part supplies conjugates."""
    def __init__(self,n,width,peak,rms,seed,theta):
        x,y,k,omega = dispersion(n,width,.54)
        k = cp.maximum(k,.0001)
        d = (x*np.cos(theta).item()+y*np.sin(theta).item())/k
        power = ((.12+.88*cp.maximum(d,0)**3) * cp.exp(-(peak/k)**2)
                 * cp.exp(-(k/(4.9*peak))**2) / (k**4))
        # Suppress sub-shutter wavelengths which would strobe at 30 fps.
        power *= 1-smooth(2.1,3.1,omega)
        rng = cp.random.RandomState(seed)
        self.a = (rng.standard_normal(k.shape,dtype=F)+1j*rng.standard_normal(k.shape,dtype=F))*cp.sqrt(power)
        self.a *= rms / cp.std(cp.fft.ifft2(self.a).real)
        self.omega = omega
        self.n, self.width = n,width

    def surface(self,f):
        return cp.fft.ifft2(self.a*cp.exp(-1j*self.omega*f)).real.astype(F)

    def coords(self,x,y):
        return cp.stack([(p*(self.n/self.width)+self.n/2) % self.n for p in (y,x)])

class Basin:
    def __init__(self,data,side):
        self.data = data
        self.origin = data['origin'].astype('f')
        self.right = data['right'].astype('f')
        self.motion = data['motion']
        self.anim = data['anim']
        self.n = side
        self.dx = 4.8/side
        # Same resolution at the lip on both sides of the volume/height-field join.
        def axis():
            h = self.dx
            extra = np.minimum(.060,h*1.055**np.arange(1,315))
            extra = 2.4+np.cumsum(np.r_[extra,.06*1.24**np.arange(1,42)])
            return np.r_[-extra[::-1], np.linspace(-2.4,2.4,side+1), extra].astype('f')
        self.x = axis()
        self.cut = (len(self.x)-side-1)//2
        self.core = (slice(self.cut,-self.cut),)*2
        x,y = cp.meshgrid(cp.asarray(self.x),cp.asarray(self.x))
        self.xg,self.yg = x,y
        self.radius = cp.hypot(x,y)
        self.near = 1-smooth(2.6,4.4,self.radius)
        self.far = 1-smooth(15.,36.,self.radius)
        uv = cp.stack([cp.interp(c+float(offset),cp.asarray(data[key]),
                                 cp.arange(len(data[key]),dtype=F)).astype(F)
                       for c,key,offset in ((y,'y',self.origin[1]), (x,'x',self.origin[0]))])
        self.z = sample(cp.asarray(data['z']),uv)
        self.shore = sample(cp.asarray(data['shore']),uv)
        self.delta = cp.stack([sample(cp.asarray(a),uv) for a in data['dz']])
        self.ocean = Spectrum(1024,35.,4.55,.0066,128,1.41)
        self.detail = Spectrum(768,10.,15.,.00149,711,2.42)
        self.uv = self.ocean.coords(x,y)
        self.detail_uv = self.detail.coords(x,y)
        self.wake = Wake(self)
        self.coast = Coast(self)
        self.bob = []
        self.last = None

    def bed(self,f):
        return self.z + cp.einsum('i,ijk->jk',cp.asarray(self.anim[np.clip(f-34,0,len(self.anim)-1)]),self.delta)

    def solve(self,f):
        sea = self.ocean.surface(f)
        fine = self.detail.surface(f)
        h = self.far*sample(sea,self.uv)
        h += self.near*sample(fine,self.detail_uv)
        if f<=60:
            wake,bob = self.wake.advance(self,f,sea,fine)
            h += self.near * sample(wake,self.detail_uv) * (1-smooth(46,60,f))
            self.bob.append(bob)
        bed = self.bed(f)
        if f>=40:
            surge,foam = self.coast.advance(self,f)
            h = h*(1-.39*smooth(-.36,0,bed)) + surge
            self.open_height = h
            # A thin draining sheet on the rest of the rising terrain.
            runoff = sample(self.coast.sheet,self.coast.uv)
            self.runoff = runoff
            # Entrained bubbles stay only in the thin return current.
            moving = (.24+12*abs(surge)+runoff*9).clip(0,1)
            shore = smooth(.057,.004,abs(bed-h))*moving
            foam = cp.maximum(foam,shore*.61)
            h = cp.maximum(h,bed-.017+runoff)
        else:
            foam = cp.zeros_like(h)
        return h,bed,foam

class Wake:
    """Forced dispersive oscillator per mode. The duck is a moving volume source.
    A damped heave DOF samples its footprint, changing displacement next step."""
    def __init__(self,B):
        n,L = B.detail.n,B.detail.width
        self.x,self.y = lattice(n,L)
        a,b = B.right.tolist()
        self.u,self.v = self.x*a+self.y*b,self.y*a-self.x*b
        self.r = cp.hypot(self.x,self.y)
        self.water = 1-smooth(3.8,4.95,self.r)
        self.ocean = B.ocean.coords(self.x,self.y)
        kx,ky,k,w = dispersion(n,L,.425)
        # In the tracking shot the hull makes headway against a small
        # following screen current. Advect its wave packet downstream.
        self.current = .5*.079*(a*kx+b*ky)
        self.h = cp.zeros((n,n),'F')
        self.vh = self.h.copy()
        self.c = cp.cos(w*.5)
        self.s = cp.sin(w*.5)/cp.maximum(w,1.e-6)
        self.acc = -w*w*self.s
        self.decay = cp.exp(-.5*(.042+.000043*k*k))
        self.filter = cp.exp(-.5*(k*.033)**2)
        self.last = None
        self.bob = self.db = 0.
        # A pressure pulse just outside the bath toy. Derivative of a Gaussian
        # avoids a DC change in sea level and launches both wave families.
        r = self.r+.012*cp.sin(4*self.u+6*self.v)+.016*cp.cos(7*self.u-2*self.v)
        q = (r-1.17)/.083
        self.pulse = (1-2*q*q)*cp.exp(-q*q)
        self.swell = cp.exp(-((r/.73)**4))
        self.back = cp.exp(-((r/1.22)**4))

    def advance(self,B,f,sea,fine):
        bg = sample(sea,self.ocean)+fine
        for step in (0,1):
            t = f-.5+.5*step
            motion = B.motion[min(99,f+50)]
            prev = B.motion[max(0,min(99,f+49))]
            dx,dy,yaw,z = ((motion+prev)*.5 if not step else motion).tolist()
            x,y = self.u-.54*dx,self.v-.54*dy
            u = x*np.cos(yaw).item()+y*np.sin(yaw).item()
            v = y*np.cos(yaw).item()-x*np.sin(yaw).item()
            r = cp.hypot((u+.017)/.53, v/(.355-.039*u))
            weight = cp.exp(-((r/.84)**4))
            h = cp.fft.ifft2(self.h).real
            # Reserve the pause. Keep some of the keyed slow roll.
            wet = float(cp.sum((bg+h)*weight)/cp.sum(weight))
            self.db += (.29*(wet-self.bob)-.68*self.db)*.5
            self.bob += self.db*.5
            heave = (.80*self.bob-.48*z*.54)*(1-smooth(26,34,t))
            # Roll and pitch change the wetted footprint as well as its centre.
            roll = np.deg2rad(2.7*np.cos(.163*min(34.,t)))
            pitch = np.deg2rad(2.2*np.sin(.235*min(t,29.)-.3))
            draft = cp.maximum(0,.17-.143*r**2-heave+cp.clip(bg,-.012,.012)
                               -roll.item()*v+pitch.item()*u)
            draft *= smooth(1.05,.88,r)*(1-smooth(41,44,t))
            # Differencing the moving waterline gives the bow compression and
            # stern rarefaction. Reflect incident velocity at the immersed hull.
            if self.last is not None:
                # The unsteady propulsive load just abaft the beam radiates
                # pairs of diverging waves. It vanishes with the forward stroke.
                stroke = smooth(0,.013,(float(prev[0])-float(motion[0]))*.54)
                stern = cp.exp(-((u-.39)/.139)**2-((abs(v)-.26)/.110)**2)
                load = (.7+.30*np.sin(.47*t).item())*stroke*stern
                self.h += cp.fft.fft2((draft-self.last)*1.07)*self.filter
                self.vh += cp.fft.fft2(load)*.005
            self.last = draft
            if 27<t<=28.5:
                self.h += cp.fft.fft2(self.pulse)*.009
            vel = cp.fft.ifft2(self.vh).real
            blocked = smooth(1.02,.88,r)*(1-smooth(41,44,t))
            self.vh = cp.fft.fft2(vel*self.water*(1-.8*blocked))
            decay = self.decay*cp.exp(-1j*self.current*(1-smooth(25.,33.,t)))
            self.h,self.vh = ((self.c*self.h+self.s*self.vh)*decay,
                              (self.acc*self.h+self.c*self.vh)*decay)
        # Static capillary climb is local to the vinyl. The broad pressure
        # head under the toy persists through the hold until land breaches.
        contact = .021*cp.exp(-((r-1.014)/.078)**2)*(1-smooth(41,44,f))
        # Bow stagnation pressure at the waterline, not a painted trail.
        contact += .011*cp.exp(-((r-1.138)/.19)**2)*cp.clip(-u*3,0.,1.)*stroke
        swell = (.096*self.swell-.007*self.back)*smooth(27,34,f)*(1-smooth(42,47,f))
        return cp.fft.ifft2(self.h).real+contact+swell,heave

class Coast:
    """Finite-volume shallow water outside the tank. A dry face has zero flux.
    The moving bed radiates long waves and the foam tracer follows compression."""
    def __init__(self,B):
        self.dx = .04
        x = cp.arange(-19.,19.,self.dx,dtype=F)
        y = cp.arange(-10.,17.,self.dx,dtype=F)
        self.uv = cp.stack([(B.yg+10.)/self.dx,(B.xg+19.)/self.dx])
        self.uv_grid = cp.stack(cp.meshgrid(cp.interp(y,cp.asarray(B.x),cp.arange(len(B.x))),
                                           cp.interp(x,cp.asarray(B.x),cp.arange(len(B.x))),indexing='ij')).astype(F)
        self.h = cp.zeros((len(y),len(x)),F)
        self.u,self.v,self.foam = (self.h.copy() for i in range(3))
        self.old = sample(B.bed(39),self.uv_grid)
        self.sheet = cp.zeros_like(self.h)
        rng = cp.random.RandomState(588)
        def pores(sigma):
            a = ndi.gaussian_filter(rng.standard_normal(self.h.shape,dtype=F),sigma)
            return a/a.std()
        self.porosity = (.97+.32*pores(3.6)+.18*pores(1.1)).clip(.24,1.8)
        xx,yy = cp.meshgrid(x,y)
        self.sponge = 1-.3*smooth(.88,1.,cp.maximum(abs(xx/19),abs((yy-3.5)/13.5)))

    def advance(self,B,f):
        bed = sample(B.bed(f),self.uv_grid)
        # The bank is porous. Use only the last few millimetres of its
        # displacement as a source outside the particle region.
        dh = ndi.gaussian_filter(bed.clip(-.15,.035)-self.old.clip(-.15,.035),1.5)
        steps = 9
        dt = 1/steps
        for i in range(steps):
            D = cp.clip(-self.old+(self.old-bed)*((i+1)/steps)+self.h+.013,0.,.305)
            flux = []
            for ax,v in ((1,self.u),(0,self.v)):
                depth = cp.minimum(D,cp.roll(D,-1,ax))
                v -= (G*dt/self.dx)*(cp.roll(self.h,-1,ax)-self.h)
                v *= (.988*self.sponge)*smooth(0,.018,depth)
                flow = depth*v
                flux.append(flow-cp.roll(flow,1,ax))
            gain = -(dt/self.dx)*(flux[0]+flux[1])
            self.h += gain + (.47/steps)*dh
            self.h *= (.990*self.sponge)*smooth(0,.012,D)
            self.foam = cp.maximum(self.foam*.975, smooth(.001,.006,gain)*smooth(.22,.02,D))
        # Finite volume drainage over a moving, rough porous plate. On
        # emerging cells retain a millimetric film. Upwind conservative flux
        # transfers it to lower neighbours until absorbed or returned to sea.
        released = (smooth(-.069,.045,bed)-smooth(-.069,.045,self.old)).clip(0,1)
        self.sheet += released*(.043/self.porosity).clip(.028,.082)
        for i in range(6):
            surface = bed+self.sheet
            amount = cp.zeros_like(bed)
            for a in (0,1):
                slope = (surface-cp.roll(surface,-1,a))/self.dx
                velocity = .053*cp.tanh(1.96*slope)
                q = cp.maximum(velocity,0)*self.sheet+cp.minimum(velocity,0)*cp.roll(self.sheet,-1,a)
                amount += cp.roll(q,1,a)-q
            self.sheet += amount/(6*self.dx)
            self.sheet *= (1-.088*self.porosity)*smooth(-.13,-.05,bed)
        self.sheet = self.sheet.clip(0,.12)
        self.old = bed
        return sample(self.h,self.uv),sample(self.foam,self.uv)
