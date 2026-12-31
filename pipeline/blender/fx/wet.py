"""Water on the board and a seekable storm for takes D and E.
The trajectories, impacts and materials live together in fx.monsoon.
Time passed to level() and lens() is in absolute film beats.
"""
from film import *
import numpy as np
from lawn import wire, ss
def road(p):
    """how far a point lies from the middle of the ring road"""
    T = L.tiles()[0]; return min(math.dist(p, q[:2]) for q in T)
def water(name, strength, k):
    """Also used for the die's impact in take E."""
    from fx.monsoon import glass
    return glass(name, strength, k)

def pool_tint(m, q, pool):
    """A sealed tile takes little stain. Keep the whole pool mask for the water reflection."""
    if not m.get('fired'): return pool
    return q('MapRange', None, pool, 0., 1., .19, .53)
def soak(k=1.):
    """tiles, their coloured heads, the road bed: darker, under a skin of water that lies in patches"""
    if bpy.context.scene.get('soaked'): return
    bpy.context.scene['soaked'] = 1
    for m in list(bpy.data.materials):
        nm = m.name.split('.')[0]; b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
        if not b or not (nm == 'skin-tile' or nm.startswith(('enamel-', 'pave', 'road'))): continue
        q = wire(m); I = b.inputs; c = I['Base Color']; src = c.links[0].from_socket if c.is_linked else tuple(c.default_value); P = q('NewGeometry', out='Position'); f = q('TexNoise', None, q('VectorMath', 'MULTIPLY', P, (2.6, 2.6, 0.))); f.node.inputs['Scale'].default_value = 1.; f.node.inputs['Detail'].default_value = 3.
        pool = q('MapRange', None, f, .44, .60, 0., 1., interpolation_type='SMOOTHSTEP'); dark = q('MixRGB', None, pool_tint(m, q, pool), (1 - .34 * k, 1 - .32 * k, 1 - .29 * k, 1.), (1 - .66 * k, 1 - .61 * k, 1 - .55 * k, 1.)); m.node_tree.links.new(q('MixRGB', None, 1., src, dark, blend_type='MULTIPLY'), c)
        e = I['Emission Strength']      # at dusk the tiles already glow from inside, and a glowing thing cannot look wet
        if e.is_linked: m.node_tree.links.new(q('Math', 'MULTIPLY', e.links[0].from_socket, .22), e)
        I['Coat Weight'].default_value = 1.; I['Coat IOR'].default_value = 1.45; m.node_tree.links.new(q('MapRange', None, pool, 0., 1., .13, .012), I['Coat Roughness'])
def add(S, start, level, box=(-9., -1., 2.6, 7.), rate=1500, seed=94, beats=(70, 112), lens=None):
    """Install one shower. The camera evaluated for each frame supplies
    the full orientation and focus, including any shake from the take."""
    from fx.monsoon import install
    storm = install(S, start, level, box, rate, seed, beats, lens, soak)
    if S.cfg['n'] in ('D','E') and bpy.data.objects.get('ground'):
        storm.foreground = Flood(box)

def gap(S, x0=-5.75, x1=-2.6, y0=4.35, y1=8.2):
    """the open view from the north to the tiles 34-37, for take D and take E alike (the join at 94 lies in it): no filler house, no tree, and the gardener (fx/meadow) plants no crown there; his gravel path ends at the hawker centre. Call it in the shot function, before the first at(t)"""
    import meadow; S.clear(x0, x1, y0, y1, ('fab.', 'green')); C = meadow.Garden
    if getattr(C, 'gap', None): return
    C.gap = True; inside = lambda x, y: x0 < x < x1 and y0 < y < y1; hero, tree, trail = C.hero, C.tree, C.trail
    C.hero = lambda g, kind, x, y, *a, **k: None if inside(x, y) else hero(g, kind, x, y, *a, **k)
    C.tree = lambda g, kind, x, y, *a, **k: None if inside(x, y) else tree(g, kind, x, y, *a, **k)
    C.trail = lambda g, P, *a, **k: trail(g, [*[p for p in P if p[0] < -3.], (-2.75, 4.86)] if abs(P[0][0] + 7.3) < .01 else P, *a, **k)

class Flood:
    """The scooped turf along the north kerb. Cut its bed before meadow
    and lawn plant the real blades. The water rises through them. All
    distances are measured from the spline, so the far bank cannot cover
    the tiles. The x limits are entirely east of the hen's path.
    """
    def __init__(self,box):
        from fx import rain as R
        path = np.array(L.spline(L.TRACK,40))
        road = path[(path[:,0]>-7.3)&(path[:,0]<-1.8)&(path[:,1]>3.)]
        self.X,self.Y = road[np.argsort(road[:,0])].T
        self.left,self.right = max(box[0],-6.14),min(box[1],-2.92)
        self.front = min(box[3],6.07)
        self.me = None
        g = bpy.data.objects['ground'].data
        P = R.coords(g)
        keep = ((P[:,0]>self.left-.45)&(P[:,0]<self.right+.44)&
                (P[:,1]>4.12)&(P[:,1]<self.front+.37))
        x,y,z = P[keep].T
        d = self.bank(x,y)
        side = y-np.interp(x,self.X,self.Y)
        # Roll down the original shoulder to meet a shallow irregular
        # basin. Preserve both grass tufts at the rim and little islets.
        bed = .248+.051*ss(.148,-.026,d)+.004*np.sin(x*24+np.sin(y*41))*np.cos(y*18)
        bed = np.minimum(bed,.242+.72*np.maximum(0.,side-.447))
        weight = ss(-.33,-.03,d)*ss(.44,.50,side)
        P[keep,2] = z+(bed-z)*weight
        R.change(g,P)
        self.sedges()

    def sedges(self):
        """Uncut tufts root in little hummocks at the shallows. Their
        spread and height leave open water over the main reflection."""
        import lawn
        rng = np.random.default_rng(5931)
        # Use a fine fringe rather than raising the entire north bank.
        x = rng.uniform(self.left,self.right,4900)
        y = rng.uniform(4.32,self.front,len(x))
        d = self.bank(x,y)
        clusters = lawn.cloud(x,y,.123,327,2)
        keep = ((d>-.046)&(d<.124)&(clusters>.365)) | (
            (d>=.124)&(clusters>.786)&(rng.random(len(d))<.29))
        x,y,d = x[keep],y[keep],d[keep]
        idx = np.repeat(np.arange(len(d)),rng.integers(6,15,len(d)))
        u,v,b,w,r = rng.random((5,len(idx)))
        angle = u*math.tau
        across = np.stack((np.sin(angle),np.cos(angle)),1)
        side = np.stack((-across[:,1],across[:,0]),1)
        foot = np.stack((x[idx],y[idx]),1) + across*(.003+.014*b[:,None])
        base = .24+.04*ss(.15,-.04,d[idx])
        height = (.046+.067*rng.random(len(d))[idx])*(.61+.58*r)
        width = .0028+.0034*w
        p = np.empty((len(idx),7,3),'f')
        tint = np.empty_like(p)
        green = np.stack((.032+v*.133,.183+v*.267,.015+v*.056),1)
        for j,f in enumerate((0.,.38,.76,1.)):
            xy = foot+height[:,None]*(across*(.22*f+.36*f*f*b[:,None]) + (-.12*f*f,.03*f))
            h = base+height*(f-.25*f*f*b)
            tip = green*(.48+.75*f)
            for k,sign in ([(6,0)] if j==3 else [(j*2,-1),(j*2+1,1)]):
                p[:,k,:2] = xy+side*(sign*width*(1.-f*f))[:,None]
                p[:,k,2] = h
                tint[:,k] = tip
        blades = lawn.Heap()
        blades.add(p,tint,[(0,1,3,2),(2,3,5,4)],[(4,5,6)])
        blades.done('lawn.marsh',bpy.data.objects['ground'])


    def bank(self,x,y):
        cross = y-np.interp(x,self.X,self.Y)
        reeds = .049*np.sin(x*9.21+y*.42)+.032*np.cos(y*17+x*13)+.016*np.sin(42*x+23*y)
        rim = np.minimum(np.minimum(x-self.left,self.right-x),np.minimum(cross-.619,self.front-y))
        rim = np.minimum(rim,np.hypot((x+5.64)*.67,y-4.85)-.085)
        rim = np.minimum(rim,np.hypot((x+3.56)*.72,y-5.29)-.074)
        rim = np.minimum(rim,np.hypot((x+4.31)*.66,y-5.02)-.024)
        rim = np.minimum(rim,np.hypot((x+5.35)*.83,y-5.33)-.035)
        return np.minimum(cross-.475,rim+reeds)

    def build(self):
        from fx import rain as R
        self.x = np.arange(self.left-.09,self.right+.10,.0075,dtype='f')
        self.y = np.arange(4.12,self.front+.105,.0075,dtype='f')
        x,y = np.meshgrid(self.x,self.y)
        self.p = np.stack((x,y,np.full_like(x,.30)),axis=-1)
        self.d = self.bank(x,y)
        self.chop = .00036*np.cos(18*x-7*y)*np.sin(14*y+12*x)
        m,q = R.surface('Monsoon • sky on water')
        edge = q('Attribute',out='Fac',attribute_name='bank')
        f = q('Math','MULTIPLY_ADD',q('Fresnel',None,1.333),.40,.57)
        reflected = q('BsdfAnisotropic')
        reflected.node.inputs['Roughness'].default_value = .027
        reflected.node.inputs['Color'].default_value = (.93,.97,1.,1.)
        shallow = q('BsdfTransparent',None,(.42,.57,.65,1.))
        skin = q('MixShader',None,f,shallow,reflected)
        R.output(m,q('MixShader',None,edge,q('BsdfTransparent'),skin))
        faces = R.grid_indices(*x.shape)
        faces = faces[self.d.ravel()[faces].max(1)>=-.002]
        self.me = R.geometry('Monsoon • flooded lawn',self.p,faces,m)
        self.ob = bpy.data.objects[self.me.name]
        self.me.attributes.new('bank','FLOAT','POINT')

    def filter_light(self,lamp):
        # Diffuse the window in the mirror alone. A bare strip light here
        # would photograph as a white rectangle even at glancing angles.
        self.build()
        self.ob.hide_render = True
        fill = light('AREA',tuple(lamp.location),(-4.65,4.,.39),0.,3.45,(.7,.85,1.),1.21)
        fill.visible_camera = False
        for ob,name,mode in ((lamp,'Dry set','EXCLUDE'),(fill,'Mirror','INCLUDE')):
            receivers = bpy.data.collections.new('Monsoon • '+name)
            receivers.objects.link(self.ob)
            receivers.collection_objects[0].light_linking.link_state = mode
            ob.light_linking.receiver_collection = receivers
        return fill


    def draw(self,wet,p,age,strength):
        """The exact same contacts make the meniscus, crown and wave. A low
        residual swell holds the reflection after the last drop in E."""
        from fx import rain as R
        mask = np.zeros(len(p),bool)
        k = float(ss(.20,.86,wet))
        if k<=0.:
            if self.me: self.ob.hide_render = True
            return mask
        if self.me is None: self.build()
        self.ob.hide_render = False
        level = .250+.053*k
        shore = .018+.345*(1.-k)
        ids = np.flatnonzero((p[:,0]>self.left-.10)&(p[:,0]<self.right+.10)&
                             (p[:,1]>4.12)&(p[:,1]<self.front+.1))
        d = self.bank(p[ids,0],p[ids,1])
        mask[ids] = d>shore
        p[mask,2] = level
        z = self.chop.copy()
        ids = np.flatnonzero(mask & (age>=0.) & (age<16.7))
        for j in ids:
            t = age[j]/30.
            x,y = p[j,:2]
            radius = .012+.49*t
            a,b = self.x.searchsorted((x-radius-.036,x+radius+.036))
            c,d = self.y.searchsorted((y-radius-.036,y+radius+.036))
            r = np.hypot(self.x[None,a:b]-x,self.y[c:d,None]-y)
            u = (r-radius)/(.008+.013*t)
            amp = .0024*strength[j]**1.65*math.exp(-6.8*t)*min(1.,max(0.,(.54-t)*9))
            z[c:d,a:b] += amp*(np.exp(-u*u)-.62*np.exp(-.69*(u+1.62)**2)+.34*np.exp(-.56*(u+3.42)**2))
        edge = ss(shore-.015,shore+.010,self.d)
        self.p[...,2] = level+edge*z-.003*(1.-edge)
        self.me.attributes['bank'].data.foreach_set('value',np.ascontiguousarray(edge,'f').ravel())
        R.change(self.me,self.p)
        return mask
