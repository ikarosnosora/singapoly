"""A2's invitation. Lengths here are pixels on the held 1080 gate, y down.

Each bank is a small 3-D density field. March it from the sunlit tops down,
carrying both the sun's and the eye's transmittance. Fixed samples, including
at the torn edge, so independent exposures never sparkle. Only the resulting
radiance and coverage go into Cycles. No external plates or baking order.

    python -m models.title_cloud study    # isolated on turquoise
    python -m models.title_cloud after    # eight A2 stills at film size
    python -m models.title_cloud motion   # 30 fps, half resolution
"""
import math
from functools import cached_property
import cv2
import numpy as np


def smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)


def wind(size, scale, seed):
    rng = np.random.default_rng(seed)
    h,w = size
    def octave(s):
        n = rng.standard_normal((round(h/s)+2,round(w/s)+2), dtype='f')
        return cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC)
    return octave(scale)+.56*octave(.45*scale)+.32*octave(.18*scale)+.19*octave(.07*scale)


class Bank:
    """Cumulus cores, smaller turrets, then wisps. Unit = typical core radius."""
    def __init__(self, w, h, unit, seed, fringe=0.):
        self.rng = np.random.default_rng(seed)
        self.unit = unit
        self.seed = seed
        self.fringe = fringe
        self.z = np.linspace(1.9,-1.65,24,dtype='f')*unit
        self.field = np.full((len(self.z),h,w),-3.,'f')
        self.y,self.x = np.indices((h,w),dtype='f')

    def lobe(self,x,y,z,r):
        a,b,c = r*self.rng.uniform(.89,1.13,3)
        h,w = self.x.shape
        i,j = max(0,int(x-1.6*a)),min(w,int(x+1.6*a)+1)
        k,l = max(0,int(y-1.6*b)),min(h,int(y+1.6*b)+1)
        if i>=j or k>=l: return
        view = self.field[:,k:l,i:j]
        xy = ((self.x[k:l,i:j]-x)/a)**2+((self.y[k:l,i:j]-y)/b)**2
        d = (1.-xy.astype('f')-((self.z[:,None,None]-float(z))/float(c))**2)*float(r/self.unit)
        np.maximum(view,d,out=view)

    def tuft(self,x,y,r):
        u = self.rng.uniform
        z = u(-.27,.25)*r
        self.lobe(x,y,z,r*u(.85,1.08))
        for j in range(8):
            angle = u(0,math.tau)
            k = r*u(.50,1.04)
            self.lobe(x+k*math.cos(angle),y+k*math.sin(angle),z+u(-.5,.8)*r,r*u(.22,.56))

    def trail(self,points):
        """Interpolate radii along the spine too. Never a solid outline."""
        p = np.asarray(points)
        s = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]
        def at(pos):
            return [float(np.interp(pos,s,a)) for a in p.T]
        # A continuous low stratum supports widely spaced towers. The
        # small offshoots grow from their shoulders, never a row of beads.
        for pos in np.linspace(0.,s[-1],max(2,round(s[-1]/(.45*self.unit))+1)):
            x,y,r = at(pos)
            self.lobe(x,y,-.28*r,.91*r)
        u = self.rng.uniform
        pos = u(0.,.36)*self.unit
        while pos < s[-1]:
            x,y,r = at(pos)
            r *= u(1.04,1.34)
            z = u(-.06,.32)*r
            self.lobe(x,y,z,r)
            a = u(0.,math.tau)
            for size,offset in ((.70,.54),(.36,.91)):
                a += u(.6,2.2)
                self.lobe(x+offset*r*math.cos(a),y+offset*r*math.sin(a),
                          z+u(.14,.64)*r,size*r)
            pos += self.unit*u(1.45,2.12)

    def finish(self):
        h,w = self.x.shape
        # Low frequencies sculpt the billows. Short frequencies eat into
        # the surface and leave filaments. Adjacent depths share the noise.
        for size,amp in ((1.1,.24),(.52,.18),(.23,.14),(.12,.10)):
            s = size*self.unit
            nz = round(3.55/size)+1
            n = self.rng.standard_normal((nz,round(h/s)+2,round(w/s)+2),dtype='f')
            n = cv2.resize(n.reshape(nz,-1),(n.shape[1]*n.shape[2],len(self.z)),
                           interpolation=cv2.INTER_CUBIC).reshape(len(self.z),*n.shape[1:])
            for plane,a in zip(self.field,n):
                plane += amp*cv2.resize(a,(w,h),interpolation=cv2.INTER_CUBIC)
        self.flow = [wind((h,w),self.unit*1.8,self.seed+i) for i in range(1,5)]
        if self.fringe:
            # Scud pulled off the lower cloud base, down-sun to camera left.
            # Start from the density, before shading or extinction.
            base = smooth((self.field.max(axis=0)+.3)/1.15)
            self.scud = cv2.GaussianBlur(base,(0,0),self.unit*.47)
        return self

    def light(self,breath,clock):
        # Two slow winds roll past each other with depth. The outer
        # condensate evaporates first, leaving the shaded cores longest.
        unit = self.unit
        k = (.098+.09*(1-breath))*unit
        a,b,c,d = self.flow
        u,v = k*math.sin(clock),k*math.cos(clock)
        x,y = self.x+a*u+b*v,self.y+c*u+d*v
        cover = np.zeros_like(x)
        lit = np.zeros_like(x)
        beam = np.ones_like(x)
        step = unit*3.55/(len(self.z)-1)
        drift = np.array(((1.,0.,-.98*step),(0.,1.,.72*step)),'f')
        # Keep the type a little denser than the arrow for the small gate.
        gain = (.43-.13*self.fringe)*breath**1.48
        edge = 1.28-.41*self.fringe
        for height,plane in zip(self.z,self.field):
            f = cv2.remap(plane,x+height*.065*math.cos(clock),y+height*.09*math.sin(clock),
                          cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=-3.)
            density = np.clip((f+.42+.13*self.fringe-.35*(1-breath))*edge,0.,1.)
            through = np.exp(-gain*density*density)
            contribution = (1.-cover)*(1.-through)
            lit += contribution*beam*(.95+.23*(height/unit))
            cover += contribution
            beam = cv2.warpAffine(beam*through,drift,x.shape[::-1],borderValue=1.)
        if self.fringe:
            # A thin, torn layer under the towers catches filtered light.
            # Sample upwind with a different curl on each wisp.
            r = self.fringe*unit
            xx,yy = x+r*(.83+.38*d),y-r*(.59+.29*b)
            source = cv2.remap(self.scud,xx,yy,cv2.INTER_LINEAR)
            threads = smooth((source*(1.25+.31*c+.16*a)-.055)/.95)
            veil = (1.-cover)*threads*(.36*self.fringe*breath)
            lit += veil*(.22+.24*beam)
            cover += veil
        # Cool diffuse sky in the folds, a warm key, and broad scattering.
        indirect = cv2.GaussianBlur(lit,(0,0),unit*.32)
        key = .78*lit+.22*indirect*cover
        if self.fringe:
            # Blue-grey bounce at the base. Preserve the bright sunlit caps.
            shadow = cv2.GaussianBlur(cover-lit,(0,0),unit*.22)
            key = np.maximum(0.,key-self.fringe*.27*cover*np.maximum(0.,shadow))
        out = np.dstack((.25*cover+1.16*key, .42*cover+1.00*key,
                         .68*cover+.71*key, cover))
        return cv2.GaussianBlur(out,(0,0),.63+.57*self.fringe)


# Round open counters, with room to grow ragged without closing up on a phone.
STROKES = {
    't': [[(.12,.13),(.88,.13)],[(.50,.15),(.50,.88)]],
    'a': [[(.11,.88),(.47,.12),(.55,.12),(.89,.88)],[(.24,.66),(.76,.66)]],
    'p': [[(.16,.88),(.16,.12),(.59,.12),(.76,.17),(.84,.29),(.81,.43),
           (.68,.52),(.47,.55),(.16,.55)]],
    'o': [[(.5+.38*math.cos(a),.5+.39*math.sin(a)) for a in np.linspace(0,math.tau,25)]],
    's': [[(.81,.22),(.66,.13),(.43,.10),(.23,.16),(.15,.28),(.21,.39),
           (.39,.46),(.67,.53),(.83,.62),(.85,.74),(.75,.84),(.56,.90),(.33,.89),(.13,.79)]],
    'r': [[(.15,.88),(.15,.12),(.60,.12),(.78,.16),(.85,.28),(.81,.42),
           (.68,.51),(.49,.54),(.15,.54)],[(.52,.54),(.87,.89)]],
}


def arrow(w,h):
    b = Bank(w+100,h+100,h*.107,369,fringe=1.)
    for spine in [
        [(.055,.92,.070),(.21,.86,.087),(.39,.74,.10),(.63,.49,.115),(.88,.14,.114)],
        [(.34,.14,.091),(.63,.11,.103),(.91,.09,.101),(.90,.39,.103),(.88,.66,.091)],
        [(.6,.21,.09),(.78,.29,.10),(.79,.40,.080)],
    ]:
        b.trail([(50+x*w,50+y*h,r*h) for x,y,r in spine])
    return b.finish()


def line(row):
    text,y,height,widths,gap,dy,tilt,_ = row
    total = sum(widths)+gap*(len(text)-1)
    h = height*1.12
    b = Bank(int(total)+96,int(h)+96,h*.118,982,fringe=.61)
    x = 48
    for ch,w,off,angle in zip(text,widths,dy,tilt):
        t = math.radians(angle)
        for spine in STROKES.get(ch,[]):
            trail = []
            for u,v in spine:
                dx,dy_ = (u-.5)*w,(v-.5)*h
                trail.append((x+w/2+dx*math.cos(t)+dy_*math.sin(t),
                              48+h/2+off+dy_*math.cos(t)-dx*math.sin(t),
                              h*(.105 if ch in 'srpa' else .118)))
            b.trail(trail)
        x += w+gap
    return b.finish()


def press():
    b = Bank(240,240,22,247)
    b.tuft(120,120,25)
    for radius,n in ((23,8),(44,16)):
        for a in np.linspace(0,math.tau,n,endpoint=False):
            b.tuft(120+radius*math.cos(a),120+radius*math.sin(a),b.rng.uniform(16,22))
    return b.finish()


def curl():
    # A bank unrolled along the circumference. Unevenly spaced high spots
    # and low fog in between, not a second front or a flat veil in the centre.
    b = Bank(1536,120,16,541)
    for i in range(115):
        b.tuft(i*13.4,60+b.rng.uniform(-6,6),b.rng.uniform(9,22))
    return b.finish()


def advect(bank,rgba,x,y,travel,life):
    """Shear the trailing clouds radially as the pressure wave passes."""
    distance = np.hypot(x,y)
    a,b,c,d = [cv2.GaussianBlur(q,(0,0),bank.unit*.35) for q in bank.flow]
    q = smooth((travel-distance+42)/life)
    u = q*(35.+13.*a+6.*b)
    v = q*(10.*c+5.*d)
    r = np.maximum(1.,distance)
    dx,dy = (u*x+v*y)/r,(u*y-v*x)/r
    # Velocity shear through the depth. Let the faster strands pull
    # ahead of the slower ones, then lose the thinnest threads first.
    w = sum(cv2.remap(rgba,bank.x-dx*k,bank.y-dy*k,cv2.INTER_LINEAR)
            for k in (.48,.66,.84,1.02,1.20,1.38))/6.
    thin = 1.-smooth(q*(1.16+.26*d+.16*b))
    w *= (thin*(1.-smooth((q-.58)/.42)))[...,None]
    w += q[...,None]*(cv2.GaussianBlur(w,(0,0),1.9)-w)
    return w


class Clouds:
    def __init__(self, title):
        self.title = title
        self.row = next(row for row in title.ROWS if row[0]=='tap to start')
        self.ax,self.ay,h,w = title.ARROW
        self.width,self.height = w,h
        self.tx,self.ty = title.TOUCH
        text,y,_,widths,gap,*_ = self.row
        half = (sum(widths)+gap*(len(text)-1))/2
        self.length = max(math.hypot(x-self.tx,y-self.ty) for x in (540-half,540+half))
        self.speed = title.SPEED
        self.life = title.GONE

    @cached_property
    def words(self): return line(self.row)
    @cached_property
    def pointer(self): return arrow(self.width,self.height)
    @cached_property
    def puff(self): return press()
    @cached_property
    def wave(self): return curl()

    def tiles(self,f):
        """(layer, centre, gate width, linear premultiplied RGBA), back to front."""
        t = f-self.title.PRESS
        strength = self.title.breath(f)
        if strength<.003 or t>=self.life*2: return
        clock = 2.55*t/self.title.BREATH[0]
        a = max(0.,t)/self.life
        travel = 45.+self.speed*max(0.,t)+(self.length-45.-self.life*self.speed)*a*a
        for b,x,y in ((self.words,540.,self.row[1]),(self.pointer,self.ax,self.ay)):
            swim = 1. if t<-self.title.BREATH[0] else strength
            if b is self.pointer:
                if t>=self.life+1: continue
                x += self.width*.10*swim
                y -= self.height*.10*swim
            rgba = b.light(strength,clock)
            h,w = rgba.shape[:2]
            if t>0:
                rgba = advect(b,rgba,b.x+x-w/2-self.tx,b.y+y-h/2-self.ty,
                              travel,self.speed*self.life*.68)
            if rgba[:,:,3].max()>.001:
                yield 'arrow' if b is self.pointer else 'words',(x,y),w,rgba
        if -7<t<4:
            squeeze = smooth((t+7.)/7.)
            swell = smooth(max(0.,t)/4.)
            power = smooth((t+7.)/4.7)*(1.-swell)
            size = 1.40-.66*squeeze+.66*swell
            rgba = self.puff.light(float(power),.5+.18*t)
            r = np.hypot(self.puff.x-120,self.puff.y-120)
            dent = smooth((t+2.)/3.)
            rgba *= (1.-dent*np.exp(-(r/(25.+64.*swell))**2))[...,None]
            yield 'puff',(self.tx,self.ty),240*size,rgba
        if 0<t<self.life:
            scroll = self.wave.light(1.,.24*t)
            # Coarser grid in the wider, faster moving vapour.
            r = int(travel+128)
            y,x = np.mgrid[-r:r:2,-r:r:2].astype('f')
            angle = np.arctan2(y,x)
            s = (angle%math.tau)*scroll.shape[1]/math.tau
            k = np.hypot(x,y)
            d = (k-travel)/(.98+.70*a)
            rgba = cv2.remap(scroll,s,60.+d,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
            # Integrate the expanding front over half an exposure.
            blur = cv2.GaussianBlur(scroll,(1,0),6.)
            rgba = .36*rgba+.64*cv2.remap(blur,s,60.+d,cv2.INTER_LINEAR)
            amount = (.76-.64*a)*smooth((1.-a)*2.6)
            rgba *= (amount*(.38+.62*smooth(.56+1.8*y/travel)))[...,None]
            yield 'wave',(self.tx,self.ty),2*r,rgba


class Layer:
    """A patch parallel to the actual sea. Project only at construction,
    into the original north view. During the camera move it stays in place."""
    def __init__(self,name,z,cam):
        import bpy
        from kit import link
        from fx.lagoon import Map
        self.z = z
        eye,aim,lens = cam
        self.eye = np.array(eye,'f')
        front = np.array(aim,'f')-self.eye
        front /= np.linalg.norm(front)
        right = np.cross(front,(0.,0.,1.))
        right /= np.linalg.norm(right)
        up = np.cross(right,front)
        self.front,self.right,self.up = front,right,up
        self.focus = 1920*lens/36
        # Subdivide the trapezoid to hold the perspective interpolation
        # error below one pixel even as a ring crosses the entire gate.
        y,x = np.mgrid[0:1:25j,0:1:25j].astype('f')
        idx = np.arange(x.size).reshape(x.shape)
        faces = np.stack((idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]),-1).reshape(-1,4)
        uv = np.column_stack((x.ravel(),y.ravel()))
        self.uv = uv-.5
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(0.,0.,0.)]*x.size,[],faces)
        mesh.uv_layers.new().data.foreach_set('uv',uv[faces].ravel())
        self.ob = link(bpy.data.objects.new(name,mesh))
        for k in ('shadow','diffuse','glossy','transmission','volume_scatter'):
            setattr(self.ob,'visible_'+k,False)
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.cycles.emission_sampling = 'NONE'
        mesh.materials.append(m)
        nodes,links = m.node_tree.nodes,m.node_tree.links
        nodes.clear()
        tex = nodes.new('ShaderNodeTexImage')
        tex.extension = 'CLIP'
        self.map = Map(name)
        self.map.bind(tex)
        # The marcher returns integrated radiance. Add it once and let the
        # remaining light through, avoiding stochastic transparency.
        transmitted = nodes.new('ShaderNodeMath')
        transmitted.operation = 'SUBTRACT'
        transmitted.inputs[0].default_value = 1.
        links.new(tex.outputs['Alpha'],transmitted.inputs[1])
        air = nodes.new('ShaderNodeBsdfTransparent')
        links.new(transmitted.outputs[0],air.inputs[0])
        glow = nodes.new('ShaderNodeEmission')
        links.new(tex.outputs['Color'],glow.inputs[0])
        add = nodes.new('ShaderNodeAddShader')
        links.new(air.outputs[0],add.inputs[0])
        links.new(glow.outputs[0],add.inputs[1])
        links.new(add.outputs[0],nodes.new('ShaderNodeOutputMaterial').inputs[0])

    def put(self,centre,width,rgba):
        h,w = rgba.shape[:2]
        x,y = centre
        u,v = self.uv.T
        ray = (self.front*self.focus + (x+width*u-540)[:,None]*self.right
               + (960-y+width*h/w*v)[:,None]*self.up)
        p = self.eye + ray*((self.z-self.eye[2])/ray[:,2:])
        self.ob.data.vertices.foreach_set('co',p.astype('f').ravel())
        self.ob.data.update()
        self.map.upload(rgba[::-1],packed=True)
        self.ob.hide_render = False

    def ground(self,x,y):
        # Project the water vertices once, after the arrival of the island.
        dx,dy,dz = x-self.eye[0],y-self.eye[1],-self.eye[2]
        def dot(v): return dx*float(v[0])+dy*float(v[1])+dz*float(v[2])
        k = self.focus/dot(self.front)
        return 540.+k*dot(self.right),960.-k*dot(self.up)


class Tap(Clouds):
    def __init__(self,title):
        super().__init__(title)
        self.layers = {}
        self.gate = None

    def __call__(self,f):
        import bpy, changi
        previous = []
        for layer in self.layers.values():
            layer.ob.hide_render = True
        self.shadows = []
        for name,centre,width,rgba in self.tiles(f):
            if name not in self.layers:
                height = {'words':.82,'arrow':1.18,'puff':1.49,'wave':1.62}[name]
                self.layers[name] = Layer('Cloud | '+name,height,changi.NORTH)
            layer = self.layers[name]
            if layer.map.current: previous.append(layer.map.current)
            layer.put(centre,width,rgba)
            h,w = rgba.shape[:2]
            # Soft penumbra down-sun, put directly into the water material.
            x,y = centre
            shift = 15*layer.z
            alpha = cv2.resize(rgba[:,:,3],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
            penumbra = cv2.GaussianBlur(alpha,(0,0),max(1.,shift*.35*w/width))
            self.shadows.append((x-shift,y+.68*shift,width,penumbra))
        for old in previous:
            if not old.users: bpy.data.images.remove(old)

    def shadow(self,x,y,shade):
        if not self.shadows: return
        if self.gate is None:
            self.gate = next(iter(self.layers.values())).ground(x,y)
        u,v = self.gate
        for cx,cy,width,penumbra in self.shadows:
            h,w = penumbra.shape
            j = np.flatnonzero((np.abs(u-cx)<width/2)&(np.abs(v-cy)<width*h/(2*w)))
            if not len(j): continue
            # cv2 remap's maximum row length is 32766.
            a = np.pad(((u[j]-cx)*w/width+w/2).astype('f'),(0,-len(j)%256)).reshape(-1,256)
            b = np.pad(((v[j]-cy)*w/width+h/2).astype('f'),(0,-len(j)%256)).reshape(-1,256)
            shade[j] = np.maximum(shade[j],.72*cv2.remap(penumbra,a,b,cv2.INTER_LINEAR).ravel()[:len(j)])


if __name__=='__main__':
    import sys, time
    import film
    import take_open
    from fx import title
    take_open.west()
    clouds = Clouds(title)
    if sys.argv[1]=='study':
        from pathlib import Path
        out = Path('out/cloud-study')
        out.mkdir(exist_ok=True)
        for dt in (-title.BREATH[0],-title.BREATH[0]//2,-4,0,1,2,3,4,5,6,8,10):
            start = time.perf_counter()
            im = np.full((1920,1080,3),(.005,.31,.54),'f')
            for name,(x,y),w,rgba in clouds.tiles(title.PRESS+dt):
                w = round(w)
                h = round(w*len(rgba)/rgba.shape[1])
                q = cv2.resize(rgba,(w,h))
                u,v = round(x-w/2),round(y-h/2)
                a,b = max(0,-u),max(0,-v)
                c,d = min(w,1080-u),min(h,1920-v)
                chunk = q[b:d,a:c]
                old = im[v+b:v+d,u+a:u+c]
                old[:] = old*(1.-chunk[:,:,3:])+chunk[:,:,:3]
            pic = np.clip(im[912:1560,:,::-1],0,1)**(1/2.2)
            cv2.imwrite(str(out/f'bank{dt}.png'),np.rint(pic*255).astype('uint8'))
            print('Cloud',dt,round(time.perf_counter()-start,3))
    elif sys.argv[1] in ('after','motion','review'):
        # Use distinct files. Other A2 artists may be testing the same beats.
        from pathlib import Path
        import subprocess
        from statistics import median
        S,cfg,_ = film.make('A2')
        results = {}
        modes = ('after','motion') if sys.argv[1]=='review' else (sys.argv[1],)
        for mode in modes:
            out = Path('out/cloud-study')/mode
            out.mkdir(exist_ok=True,parents=True)
            frames = [-title.BREATH[0],-title.BREATH[0]//2,-4,0,2,4,6,10]
            first = -round(1.5*title.BREATH[0])
            if mode=='motion':
                frames = range(first,2*title.GONE+1)
            film.setup(cfg,(540,960) if mode=='motion' else film.RES,
                       12 if mode=='motion' else cfg['samples'])
            print('CLOCK',take_open.A2_,title.PRESS,title.BREATH,first,title.GONE)
            times = []
            marks = {}
            with film.gpu():
                for i,dt in enumerate(frames):
                    f = title.PRESS+dt-take_open.A2_
                    start = time.perf_counter()
                    film.draw(S,f,str(out/f'{i:03}.png'))
                    seconds = time.perf_counter()-start
                    times.append(seconds)
                    for ob in film.bpy.data.objects:
                        if ob.name.startswith('Cloud | ') and not ob.hide_render:
                            marks.setdefault(ob.name,[]).append(f)
                    print('TOTAL',f,dt,round(seconds,3),flush=True)
            results[mode] = (round(median(times[1:]),3),{k:(v[0],v[-1]) for k,v in marks.items()})
            if mode=='motion':
                subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate',str(film.FPS),
                                '-i',str(out/'%03d.png'),'-frames:v',str(len(frames)),
                                '-pix_fmt','yuv420p','-crf','14',str(out.parent/'title-cloud.mp4')],check=True)
        print('A2 cloud review, warm median and visible spans',results)
