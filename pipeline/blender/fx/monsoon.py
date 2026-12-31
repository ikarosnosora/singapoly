"""A short equatorial squall. All clocks here use absolute film frames.
Only the visible slice of a fixed world-space shower goes to Cycles.
"""
import math
from time import monotonic
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from film import BEAT, FPS, L, light, link, clamp
from fx import rain as R
from lawn import wire, ss

TOP = L.GROUND + .132
BED = L.GROUND + .05
TILES, STEP = L.tiles()
XY = np.array(TILES)[:,:2]
TH = np.array(TILES)[:,2]
AX = np.stack((np.cos(TH), np.sin(TH)),1)
AY = np.stack((-np.sin(TH), np.cos(TH)),1)
HALF = np.array((STEP*.45, .37))
JOIN = 94*BEAT

def glass(name, power=1., fraction=.76, flying=False):
    """Closed drops. A narrow transmitted highlight survives the pixel
    filter. A second, unbent path integrates clear time during exposure."""
    m,q = R.surface(name)
    path = q('LightPath').node.outputs
    mul = lambda a,b: q('Math','MULTIPLY',a,b)
    add = lambda a,b: q('Math','ADD',a,b)
    I = q('NewGeometry',out='Normal')
    edge = q('Fresnel',None,1.333)
    rand = q('ObjectInfo',out='Random')
    side = q('VectorMath','DOT_PRODUCT',I,(-.55,.81,.2 if flying else .70),out='Value')
    beam = q('MapRange',None,side,.78,.96,0.,1.,interpolation_type='SMOOTHSTEP')
    tone = q('MapRange',None,rand,.18,.93,.07,1.18)
    k = add(mul(edge,.32),mul(beam,.84))
    if flying:
        vertical = q('SeparateXYZ',None,q('NewGeometry',out='Incoming'),out='Z')
        sky = q('MapRange',None,vertical,-.33,.01,.16,1.,interpolation_type='SMOOTHSTEP')
        k = mul(sky,mul(tone,add(.42,k)))
    rim = q('Emission',None,(.84,.94,1.,1.),mul(k,power))
    bend = q('BsdfGlass',None,(.965,.988,1.,1.),.035,1.333)
    through = q('BsdfTransparent')
    skin = q('MixShader',None,fraction,through,bend)
    return R.output(m,q('AddShader',None,skin,q('MixShader',None,path['Is Camera Ray'],None,rim)))

def field(name):
    data = bpy.data.meshes.new(name)
    ob = link(bpy.data.objects.new(name,data))
    ob.visible_diffuse = ob.visible_shadow = ob.visible_volume_scatter = False
    return ob

class Drops:
    """Geometry Nodes instances on a vertex cloud. Ellipsoid major axes
    are the displacement over one shutter, including wind and clipping."""
    def __init__(self,name,material,segments=8,camera=False):
        ob = self.ob = field(name)
        if camera: ob.visible_glossy = ob.visible_transmission = False
        g = bpy.data.node_groups.new(name,'GeometryNodeTree')
        g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
        g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        ob.modifiers.new('Water instances','NODES').node_group = g
        node,connect = g.nodes.new,g.links.new
        src = node('NodeGroupInput')
        sphere = node('GeometryNodeMeshUVSphere')
        sphere.inputs['Segments'].default_value = segments
        sphere.inputs['Rings'].default_value = segments//2+2
        smooth = node('GeometryNodeSetShadeSmooth')
        body = sphere.outputs[0]
        if camera and name.endswith('shutter'):
            # Equal-duration coverage between the two short rounded ends.
            # Inflate a UV sphere transversely as |z| approaches 1, leaving
            # a closed, smooth lens at both ends of the exposure.
            pos = node('GeometryNodeInputPosition').outputs[0]
            xyz = node('ShaderNodeSeparateXYZ')
            connect(pos,xyz.inputs[0])
            z = xyz.outputs[2]
            square = node('ShaderNodeMath')
            square.operation = 'MULTIPLY'
            connect(z,square.inputs[0])
            connect(z,square.inputs[1])
            denom = node('ShaderNodeMath')
            denom.operation = 'MULTIPLY_ADD'
            connect(square.outputs[0],denom.inputs[0])
            denom.inputs[1].default_value = -.90
            denom.inputs[2].default_value = 1.
            factor = node('ShaderNodeMath')
            factor.operation = 'INVERSE_SQRT'
            connect(denom.outputs[0],factor.inputs[0])
            vec = node('ShaderNodeCombineXYZ')
            connect(factor.outputs[0],vec.inputs[0])
            connect(factor.outputs[0],vec.inputs[1])
            vec.inputs[2].default_value = 1.
            stretch = node('ShaderNodeVectorMath')
            stretch.operation = 'MULTIPLY'
            connect(pos,stretch.inputs[0])
            connect(vec.outputs[0],stretch.inputs[1])
            reshape = node('GeometryNodeSetPosition')
            connect(body,reshape.inputs[0])
            connect(stretch.outputs[0],reshape.inputs['Position'])
            body = reshape.outputs[0]
        connect(body,smooth.inputs[0])
        mat = node('GeometryNodeSetMaterial')
        mat.inputs['Material'].default_value = material
        connect(smooth.outputs[0],mat.inputs[0])
        inst = node('GeometryNodeInstanceOnPoints')
        connect(src.outputs[0],inst.inputs['Points'])
        connect(mat.outputs[0],inst.inputs['Instance'])
        for attr in ('Scale','Rotation'):
            node_ = node('GeometryNodeInputNamedAttribute')
            node_.data_type = 'FLOAT_VECTOR'
            node_.inputs['Name'].default_value = 'rain'+attr
            connect(node_.outputs['Attribute'],inst.inputs[attr])
        connect(inst.outputs[0],node('NodeGroupOutput').inputs[0])

    def put(self,p,r,span=None,rot=None,depth=None,ids=None):
        me = self.ob.data
        n = len(p)
        if n!=len(me.vertices):
            me.clear_geometry()
            if n: me.vertices.add(n)
        if not n: me.update(); return
        me.vertices.foreach_set('co',np.ascontiguousarray(p,'f').ravel())
        if ids is not None:
            tag = me.attributes.get('id') or me.attributes.new('id','INT','POINT')
            tag.data.foreach_set('value',np.ascontiguousarray(ids,'i'))
        for key,v in (('rainScale',np.column_stack((r,r if depth is None else depth,r if span is None else span))),
                      ('rainRotation',np.zeros((n,3),'f') if rot is None else rot)):
            a = me.attributes.get(key) or me.attributes.new(key,'FLOAT_VECTOR','POINT')
            a.data.foreach_set('vector',np.ascontiguousarray(v,'f').ravel())
        me.update()

def cut(p,camera,margin=.16):
    M = np.array(camera.matrix_world)
    x,y,d = ((p-M[:3,3]) @ M[:3,:3]).T
    half = -d*18/camera.data.lens
    return (np.abs(x)<half*.5625+margin)&(np.abs(y)<half+margin)&(d<-.34),-d

def height(xy):
    # Return the tile index and coordinates in its tangent frame. Use the
    # actual paving and enamel heights, including the step just below the lip.
    n = len(xy)
    best = np.full(n,1.e6)
    index = np.zeros(n,int)
    for i,c in enumerate(XY):
        dx = xy[:,0]-c[0]
        eligible = np.flatnonzero((np.abs(dx)<.78)&(np.abs(xy[:,1]-c[1])<.78))
        d = dx[eligible]**2+(xy[eligible,1]-c[1])**2
        use = d<best[eligible]
        j = eligible[use]
        index[j], best[j] = i,d[use]
    dv = xy-XY[index]
    u,v = np.sum(AX[index]*dv,axis=1),np.sum(AY[index]*dv,axis=1)
    ground = (best<1)&(np.abs(v)<.445)
    edge = np.stack((np.abs(u),np.abs(v)),1)-HALF
    tile = ground & (np.linalg.norm(np.maximum(edge+.09,0.),axis=1)<.09)
    face = tile & (edge.max(1)<-.061)
    z = np.select([face,tile,ground],[TOP+.0018,TOP-.004,BED+.002],default=L.GROUND+.029)
    return z,np.where(ground,index,-1),u,v,face

class Shower:
    def __init__(self,S,start,level,box,rate,seed,beats):
        rng = np.random.default_rng(seed)
        # D's travelling camera starts west of the flats. Continue the same
        # field through E, with identical placement and ageing at the cut.
        film = S.cfg['n'] in ('D','E','street')
        x0,x1,y0,y1 = box
        if film: x0,x1,y0,y1 = min(-11.8,x0),max(1.,x1),min(-2.,y0),max(9.,y1)
        lo,hi = beats
        if film: lo,hi = 86.,97.
        # A small table also avoids calling a Python camera spline per drop.
        sample = np.arange(math.floor(lo*BEAT)-2,math.ceil(hi*BEAT)+3)
        def storm(f):
            b = f/BEAT
            if film and start<94 and b>=94: return .34*max(0.,1-(b-94)/2.)**1.5
            if film and start==94 and b<94:
                if b<91.5: return .92*float(ss(87.85,89.35,b))
                return .92-.58*float(ss(91.5,94.,b))
            return clamp(level(b))
        density = np.array([storm(f) for f in sample])
        self.intensity = lambda f: np.interp(f,sample,density)
        n = int((hi-lo)*BEAT*(x1-x0)*(y1-y0)*rate/75.)
        f = rng.uniform(lo*BEAT,hi*BEAT,n)
        x,y = rng.uniform(x0,x1,n),rng.uniform(y0,y1,n)
        w = self.intensity(f)
        # Sparse, heavy first contacts, then the advancing front. Fluctuations
        # are travelling waves shared by every depth of the rain.
        if film: w *= .09+.91*ss(87.63,88.27,f/BEAT)
        w *= .89+.11*np.sin(x*3.4+y*.9+f*.14)
        keep = rng.random(n)<w
        # Draw random properties *before* thinning, so changing the intensity
        # at one time never redistributes the remaining drops.
        size = .46+.92*rng.random(n)[keep]**2
        phase = rng.uniform(0.,math.tau,n)[keep]
        original_id = np.flatnonzero(keep)
        f,x,y = f[keep],x[keep],y[keep]
        # A second population of smaller drops in travelling bands. Keep
        # these independent of the big drops so the first and last notes
        # stay exactly where the sound editor expects them.
        fine = np.zeros(len(f),bool)
        if film:
            gen = np.random.default_rng(seed+472)
            count = int(n*2.16)
            ft = gen.uniform(lo*BEAT,hi*BEAT,count)
            fx,fy = gen.uniform(x0,x1,count),gen.uniform(y0,y1,count)
            wind = .75+.25*np.sin((ft-JOIN)*math.tau/BEAT+fx*3.1+fy*.58)
            show = gen.random(count)<self.intensity(ft)*wind*ss(87.72,88.5,ft/BEAT)*ss(95.77,95.,ft/BEAT)
            ft,fx,fy = ft[show],fx[show],fy[show]
            f,x,y = np.r_[f,ft],np.r_[x,fx],np.r_[y,fy]
            # Pre-thinning IDs and marks survive an edit to the onset
            # in D. E can render independently, including the overlap.
            size = np.r_[size,gen.uniform(.44,.83,count)[show]]
            phase = np.r_[phase,gen.uniform(0.,math.tau,count)[show]]
            original_id = np.r_[original_id,n+np.flatnonzero(show)]
            fine = np.r_[fine,np.ones(len(ft),bool)]
            # Isolated fat drops reach the open ivory just ahead of the shoe.
            ti = np.array([29,29,28,30,29,30,31,31,32,31,32,33,33])
            u,v = rng.uniform(-.29,.29,len(ti)),rng.uniform(-.12,.25,len(ti))
            xh,yh = (XY[ti]+AX[ti]*u[:,None]+AY[ti]*v[:,None]).T
            f = np.r_[f,87*BEAT+np.array([.03,2.4,3.2,4.,5.,5.8,7.7,8.,9.,9.2,10.,11.,12.])]
            original_id = np.r_[original_id,n+count+np.arange(len(ti))]
            fine = np.r_[fine,np.zeros(len(ti),bool)]
            phase = np.r_[phase,rng.uniform(0.,math.tau,len(ti))]
            x,y,size = np.r_[x,xh],np.r_[y,yh],np.r_[size,rng.uniform(1.5,2.,len(ti))]
        order = np.argsort(f)
        self.drop_id = original_id[order]
        self.fine = fine[order]
        self.f,self.size = f[order],size[order]
        xy = np.column_stack((x[order],y[order]))
        z,self.tile,self.u,self.v,self.face = height(xy)
        self.p = np.column_stack((xy,z))
        self.ph = phase[order]
        self.speed = .29+.085*self.size+.02*np.sin(self.ph)
        self.wind = .154+.049*np.sin(self.f*.105+xy[:,0]*.77+xy[:,1]*.3)+.012*np.sin(self.ph*25.)
        self.cross = -.026+.022*np.cos(self.f*.14+xy[:,1])
        self.foreground = None
        self.portrait = S.cfg['n']=='D'
        self.shutter = S.cfg.get('blur') or .5
        self.streak = Drops('Monsoon • shutter',glass('Water • in flight',.072,.058,True),8,True)
        self.bead = glass('Water • impacts',.24,.70)
        self.mist = Drops('Monsoon • spatter',self.bead,6,True)
        self.crowns = Crowns(self.bead)
        self.waves = Puddles(self,box,film)
        print('WET',len(z),'contacts',flush=True)

    def draw(self,frame,camera,wet,bag):
        i = np.arange(*self.f.searchsorted((frame-17,frame+30)))
        p = self.p[i].copy()
        road = self.tile[i]>=0
        for a in np.unique(self.tile[i][road]):
            tile = bpy.data.objects.get(f'tile.{a:02d}')
            if tile:
                on = (self.tile[i]==a)&(p[:,2]>BED+.04)
                p[on,2] += tile.location.z-(L.GROUND+.035)
        dt = self.f[i]-frame
        lake = self.foreground.draw(wet,p,-dt,self.size[i]) if self.foreground else np.zeros(len(p),bool)
        # Contacts on the moving backpack occur *earlier* along the same
        # flight path. Remove their would-be impacts from the pool below.
        caught = bag.intercept(p,dt,self.wind[i],self.cross[i],self.speed[i])
        road &= ~caught
        h = self.shutter*.5
        j = np.flatnonzero(dt>-h)
        idx = i[j]
        a,b = np.maximum(0,dt[j]-h)*self.speed[idx],(dt[j]+h)*self.speed[idx]
        tilts = np.stack((self.wind[idx],self.cross[idx],np.ones(len(j))),1)
        mid = p[j]+tilts*((a+b)*.5)[:,None]
        show,depth = cut(mid,camera,.24)
        # Beyond the focused field, replace progressively more of the
        # unresolved drops with extinction in the suspended water layers.
        show &= (depth<8.9)&(np.mod(self.ph[idx]*4.311,1)<np.interp(depth,[.4,1.1,1.9,2.9,4.7,8.9],[.004,.029,.25,.83,1.,.07]))
        extra = np.mod(self.ph[idx]*.7542,1.)<ss(1.22,2.6,depth)*ss(5.44,4.04,depth)
        show &= ~self.fine[idx]|extra
        j = np.flatnonzero(show)
        k = idx[j]
        r = (.00086+.00143*self.size[k])*np.minimum(1.,(b[j]-a[j])/.024)
        r *= 1.+.91*ss(1.62,.83,depth[j])
        # Suppress glints in the middle of the picture on the card. Feather
        # the whole exposure, not just its centre, in the camera's frame.
        beat = frame/BEAT-74
        if self.portrait and 15.15<beat<19.04:
            M = np.array(camera.matrix_world)
            sx,sy,_ = ((mid[j]-M[:3,3])@M[:3,:3]).T
            magnify = camera.data.lens/36/depth[j]
            x = .5+sx*magnify*16/9
            y = .5-sy*magnify
            cx = np.interp(beat,[15.4,16.,16.55,17.2,17.8,18.65],[.91,.795,.735,.63,.49,.51])
            cy = np.interp(beat,[15.4,16.55,17.7,18.65],[.55,.565,.475,.48])
            dist = np.hypot((x-cx)/.25,(y-cy)/.152)
            ease = ss(15.15,15.55,beat)*ss(19.04,18.71,beat)
            r *= 1.-ease*(1.-ss(.91,1.49,dist))
            r = np.maximum(.000001,r)
        rot = np.column_stack((-np.arctan(self.cross[k]),np.arctan(self.wind[k]),np.zeros(len(j))))
        self.streak.put(mid[j],r,np.maximum(r,(b[j]-a[j])*.505),rot,ids=self.drop_id[k])
        # The same sites drive the impact cup, bouncing beads and wave train.
        visible,d = cut(p,camera,.25)
        ids = np.flatnonzero(visible & (dt<=.0)&(dt>-6.)&(d<6.1)&(caught|road|lake|((self.size[i]>.93)&(d>1.3))))
        k = i[ids]
        force = self.size[k]*np.select([road[ids],lake[ids],caught[ids]],[.95,.82,.72],default=.48)
        force *= np.where(self.fine[k],.62,1.)
        seconds = -dt[ids]/FPS
        self.crowns.draw(p[ids],seconds,force,self.ph[k],road[ids]|lake[ids])
        phase = self.ph[k,None]
        tip = np.arange(8)
        u = .5+.5*np.sin(phase*37+tip*31.92)
        v = .5+.5*np.sin(phase*85+tip*7.69)
        angle = phase+tip*(math.tau/8)+.43*(v-.5)
        t = seconds[:,None]-.009-u*.015
        speed = np.sqrt(force[:,None])
        vz = (.57+1.05*v)*speed
        z = (.007+.010*u)*force[:,None]+vz*t-10.5*t*t
        rho = .012*force[:,None]+(.29+.48*u)*speed*t
        r = (.00131+.00289*u**2)*force[:,None]**.74
        ok = (t>=0.)&(z>0.)&(u<.20+force[:,None]*.48)
        spritz = p[ids,None,:]+np.stack((rho*np.cos(angle),rho*np.sin(angle),z),-1)
        self.mist.put(spritz[ok],r[ok],r[ok]+np.abs(vz-21*t)[ok]*.004)
        self.waves.draw(frame,camera,wet,i[road&(dt<=0.)])

class Crowns:
    """Cup advection and collapse. Share the profile, vary each rim."""
    def __init__(self,mat):
        self.capacity = 0
        self.mat = mat
        self.angle = np.arange(24)*math.tau/24
    def draw(self,p,s,scale,phase,hard):
        sel = hard & (s<.126)&(scale>.62)
        n = int(sel.sum())
        if not n and not self.capacity: return
        if n>self.capacity:
            if self.capacity:
                bpy.data.objects.remove(self.ob,do_unlink=True)
                bpy.data.meshes.remove(self.me)
            self.capacity = max(256,n*2)
            self.pts = np.zeros((self.capacity,5,len(self.angle),3),'f')
            self.me = R.geometry('Monsoon • cups',self.pts,R.repeat_indices(self.capacity,5*len(self.angle),R.grid_indices(5,len(self.angle),True)),self.mat)
            self.ob = bpy.data.objects[self.me.name]
        self.pts.fill(0.)
        u = s[sel,None]/.126
        phase = phase[sel,None]
        a = self.angle+phase
        high = (.5+.5*np.cos((4.+np.floor(.75*phase))*self.angle+.83*np.sin(3*a+phase)))**2
        size = scale[sel,None]
        z = np.sin(math.pi*u)**.84*size*(.006+.016*high)*(.97+.30*np.sin(2*a+phase))
        d = (.005+.017*np.sqrt(u))*size**.76*(1.+.079*np.sin(3*a)+.063*high)
        for l,(w,h) in enumerate(((1.,-.10),(.91,.32),(1.055,1.),(.99,.90),(.74,-.09))):
            self.pts[:n,l] = p[sel,None]+np.stack((w*d*np.cos(a),w*d*np.sin(a),h*z),-1)
        R.change(self.me,self.pts)

def pond():
    """A polished free surface above the original glaze. The wet perimeter
    is a sharp contact line, the varying normal comes from the wave mesh."""
    m,q = R.surface('Water • thin film')
    pool = q('Attribute',out='Fac',attribute_name='waterline')
    fresnel = q('Fresnel',None,1.333)
    weight = q('Math','MULTIPLY_ADD',fresnel,.74,.25)
    clear = q('BsdfTransparent',None,(.73,.80,.86,1.))
    refl = q('BsdfAnisotropic')
    refl.node.inputs['Roughness'].default_value = .037
    film = q('MixShader',None,weight,clear,refl)
    return R.output(m,q('MixShader',None,pool,q('BsdfTransparent'),film))

class Puddles:
    """A small lattice per pour. Evolve a radial doublet from each impact
    and sum the heights before forming normals, so waves interfere."""
    def __init__(self,e,box,film):
        self.events = e
        self.mat = pond()
        self.indices = np.arange(27,41) if film else np.flatnonzero(
            (XY[:,0]>box[0]-1.)&(XY[:,0]<box[1]+1.)&(XY[:,1]>box[2]-1.)&(XY[:,1]<box[3]+1.))
        self.patch = {}
        # Recess by the brass rim. Sample face and gutter separately.
        for gutter in (False,True):
            half = np.array((STEP*.5,.034)) if gutter else HALF-.063
            offset = .409 if gutter else 0.
            xs,ys = (np.linspace(-d,d,round(2*d/.005)+1,dtype='f') for d in half)
            ys += offset
            x,y = np.meshgrid(xs,ys)
            d = np.maximum(np.abs(x)-half[0]+.042,0.)
            v = np.maximum(np.abs(y-offset)-half[1]+.042,0.)
            edge = .042-np.hypot(d,v) if not gutter else half[1]-np.abs(y-offset)
            if not gutter: edge = np.minimum(edge,np.abs(y+.1625)-.003)
            grid = R.grid_indices(*x.shape)
            grid = grid[edge.ravel()[grid].mean(1)>0.]
            self.patch[gutter] = xs,ys,x,y,edge,grid
        self.pool = {}
    def draw(self,f,camera,wet,active):
        e = self.events
        visible,depth = cut(np.column_stack((XY,np.full(len(XY),TOP))),camera,.92)
        for tile in self.indices:
            ob = bpy.data.objects.get(f'tile.{tile:02d}')
            on = bool(ob and not ob.hide_render and visible[tile] and depth[tile]<7.7 and (wet>0 or len(active)))
            for gutter in (False,True):
                key = tile,gutter
                if not on:
                    if key in self.pool: self.pool[key][0].hide_render = True
                    continue
                xs,ys,x,y,edge,grid = self.patch[gutter]
                if key not in self.pool:
                    p = np.zeros((*x.shape,3),'f')
                    p[:,:,:2] = XY[tile]+x[...,None]*AX[tile]+y[...,None]*AY[tile]
                    me = R.geometry('Run along kerb' if gutter else 'Water on enamel',p,grid,self.mat)
                    group = bpy.data.objects[me.name]
                    me.attributes.new('waterline','FLOAT','POINT')
                    # Low-frequency puddle boundaries, pinned to the board.
                    v = tile*1.7
                    field = (.65+.17*np.sin(x*13+v+y*7)+.15*np.cos(y*14-v+x*5)+
                             .05*np.sin(x*38-y*25)+.04*np.cos(x*61+y*33))
                    self.pool[key] = group,p,field
                group,p,field = self.pool[key]
                group.hide_render = False
                me = group.data
                water = ss(field-.12,field-.04,wet) if not gutter else np.full_like(x,wet)
                z = .00024*np.sin(44*x-18*y+tile)*np.cos(61*y+tile)
                if gutter:
                    z += .00165*np.sin(37*x-f*.74+tile*STEP*37+4*np.sin(y*112))*.53
                    z += .00135*np.cos(x*89+tile*STEP*89-f*1.7+y*51)
                for j in active[(e.tile[active]==tile)&((e.v[active]>.371) if gutter else e.face[active])]:
                    age = (f-e.f[j])/FPS
                    radius = .012+age*.46
                    X,Y = e.u[j],e.v[j]
                    a,b = xs.searchsorted((X-radius-.035,X+radius+.035))
                    c,d = ys.searchsorted((Y-radius-.035,Y+radius+.035))
                    distance = np.hypot(xs[None,a:b]-X,ys[c:d,None]-Y)
                    u = (distance-radius)/(.006+.012*age)
                    amp = .0033*e.size[j]**1.48*math.exp(-6.3*age)*ss(.52,.29,age)
                    z[c:d,a:b] += amp*(np.exp(-u*u)-.69*np.exp(-.69*(u+1.57)**2)+.37*np.exp(-.62*(u+3.36)**2))
                    if wet<.93:
                        splash = .012+.041*e.size[j]*ss(0.,.12,age)
                        spot = ss(splash+.007,splash,distance)*ss(.56,.39,age)
                        water[c:d,a:b] = np.maximum(spot,water[c:d,a:b])
                water *= ss(0.,.007,edge)
                base = BED+.003 if gutter else ob.location.z+.099
                p[...,2] = base+water*np.clip(z,-.0018,.009)-.001*ss(.008,0.,edge)
                me.attributes['waterline'].data.foreach_set('value',np.ascontiguousarray(water,'f').ravel())
                R.change(me,p)

def original(s):
    if s.is_linked: return s.links[0].from_socket
    value = s.default_value
    return tuple(value) if hasattr(value,'__len__') else value

class Surfaces:
    """Layer on top of the takes' existing coat animation, with a travelling
    damp front in the cloth. Do not replace any dry-shading connections."""
    def __init__(self):
        self.levels = []
        for m in list(bpy.data.materials):
            name = m.name.split('.')[0]
            bag = name.startswith('Bag | ')
            plant = name.startswith(('lawn','plant-','meadow-slab','leaf-','turf'))
            roof = 'roof' in name.lower() or name.startswith(('hdb-','fab-','hawker-'))
            track = name.startswith(('Track •','asphalt','roadline'))
            if not (bag or plant or roof or track) or not m.node_tree: continue
            b = next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
            if b is None: continue
            q = wire(m)
            v = k = q('Value')
            self.levels.append(v)
            I = b.inputs
            leather = bag and 'denim' not in name
            if bag:
                pt = q('NewGeometry',out='Position')
                z = q('SeparateXYZ',None,pt,out='Z')
                grain = R.fog_noise(q,q('VectorMath','MULTIPLY',pt,(24.,24.,13.)))
                slope = q('Math','MULTIPLY_ADD',grain,.25,z)
                front = q('Math','MULTIPLY_ADD',v,1.12,slope)
                k = q('Math','MULTIPLY',q('MapRange',None,front,1.06,1.36,0.,1.),q('MapRange',None,v,0.,.12,0.,1.))
            dye,glaze,rough = ((.68,.68,.73),.82,.095) if leather else (
                ((.42,.63,.81),.35,.20) if bag else (
                ((.51,.63,.66),.57,.17) if plant else (
                ((.38,.45,.50),1.,.075) if track else ((.72,.80,.86),.73,.14))))
            def tint(s):
                col = q('MixRGB',None,k,original(s),(*dye,1.),blend_type='MULTIPLY')
                R.connect(m,s,col)
            tint(I['Base Color'])
            if plant:
                for node in list(m.node_tree.nodes):
                    if node.type=='BSDF_TRANSLUCENT': tint(node.inputs[0])
            for slot,value in [('Coat Weight',glaze),('Coat Roughness',rough),('Roughness',rough+.19)]:
                socket = I[slot]
                R.connect(m,socket,q('MapRange',None,k,0.,1.,original(socket),value))
    def draw(self,wet):
        for v in self.levels: v.default_value = float(wet)

class Air:
    """Integrate short slices of mist. Clear camera rays pay one transparent
    bounce per layer, with no volumetric random walks or shadow rays."""
    def __init__(self,pool):
        self.layers = []
        for i,(depth,opacity) in enumerate(((4.52,.35),(5.49,.52),(6.68,.62),(2.88,.16),(3.61,.32),(4.17,.33),(9.2,.92))):
            spray = 3<=i<6
            m,q = R.surface('Blown spray' if spray else 'Squall')
            P = q('NewGeometry',out='Position')
            z = q('SeparateXYZ',None,P,out='Z')
            wind = q('CombineXYZ',None,0.,float(i),0.)
            vec = q('VectorMath','MULTIPLY',P,(8.,7.,18.) if spray else (3.4,3.4,.64))
            flow = q('VectorMath','ADD',vec,wind)
            noise = R.fog_noise(q,flow,3.)
            bands = q('MapRange',None,noise,.26,.74,.26 if spray else .58,1.27)
            if not spray:
                fine = R.fog_noise(q,R.point(q,P,(53.,37.,2.3),wind),2.)
                bands = q('Math','MULTIPLY_ADD',fine,.47,q('Math','MULTIPLY',bands,.76))
            fade = q('MapRange',None,z,TOP-.022,TOP+.127,1.,0.,interpolation_type='SMOOTHSTEP') if spray else q('MapRange',None,z,1.2,4.8,1.,.33)
            k = q('Value')
            if spray:
                base = q('MapRange',None,z,BED-.065,BED+.023,0.,1.,interpolation_type='SMOOTHSTEP')
                fade = q('Math','MULTIPLY',fade,base)
            mix = q('Math','MULTIPLY',k,q('Math','MULTIPLY',bands,fade))
            R.veil(m,q,mix,(.62,.74,.82,1.) if spray else (.55,.62,.67,1.))
            ob = field('Monsoon • vapour')
            ob.visible_transmission = ob.visible_glossy = False
            ob.data.from_pydata([(-12,0,-2),(12,0,-2),(12,0,8),(-12,0,8)],[],[(0,1,2,3)])
            ob.data.materials.append(m)
            self.layers.append((ob,k,wind.node.inputs,depth,opacity,spray))
        self.breaks = light('AREA',(-5.6,1.85,1.95),(-4.65,4.,.39),0.,2.9,(1.,.96,.88),.78)
        self.breaks.visible_camera = False
        self.reflection = pool.filter_light(self.breaks) if pool else None
    def draw(self,f,camera,level,gold):
        eye = np.array(camera.matrix_world.translation)
        forward = -np.array(camera.matrix_world)[:3,2]
        x,y = forward[:2]/max(.001,np.linalg.norm(forward[:2]))
        # The leading front is beyond the ginger cutout. As the card
        # covers it, dissolve into the closer curtains without passing
        # a piece of geometry through any of the houses.
        back = float(ss(90.09,89.54,f/BEAT))
        for ob,k,wind,d,a,spray in self.layers:
            density = level*(1. if spray else (back if d>9. else 1.-.958*back))
            ob.hide_render = density<=.001
            ob.rotation_euler.z = math.atan2(x,-y)
            ob.location = (eye[0]+d*x,eye[1]+d*y,0.)
            wind[0].default_value = (f-JOIN)*(.105 if spray else .061)
            wind[2].default_value = (f-JOIN)*(.095 if spray else .26)
            k.default_value = float(a*density)
        if self.reflection:
            self.reflection.data.energy = 5.8*level+9.3*gold
            self.reflection.data.color = (.68+.32*gold,.85-.23*gold,1.-.69*gold)
        self.breaks.data.energy = 31.*level+59.*gold
        self.breaks.data.color = (1.,.96-.40*gold,.92-.67*gold)

class Beading:
    """Sample denim, leather and binding in each moving part's own space.
    Follow steepest descent until the next seam catches the bead."""
    def __init__(self,mat):
        self.drops = Drops('Monsoon • on leather',mat,10)
        self.parts = []
        self.catch = []
        rng = np.random.default_rng(271)
        bag = next((o for o in bpy.context.scene.objects if o.name.startswith('Piece • backpack')),None)
        self.root = bag
        if not bag: return
        for ob in sorted(bag.children_recursive,key=lambda o:o.name):
            if ob.type!='MESH' or not ob.name.startswith(('Bag • gussets','Flap • denim','Strap • stay','Flap • piping','Loop •','Strap • left','Strap • right')): continue
            me = ob.data
            me.calc_loop_triangles()
            v = R.coords(me)
            tri = np.empty((len(me.loop_triangles),3),'i')
            me.loop_triangles.foreach_get('vertices',tri.ravel())
            shape = v[tri]
            normal = np.cross(shape[:,1]-shape[:,0],shape[:,2]-shape[:,0])
            area = np.linalg.norm(normal,axis=1).astype(float)
            area[normal[:,2]<-.2*area] = 0.
            if area.sum()<1.e-9: continue
            cloth = ob.name.startswith(('Bag • gussets','Flap • denim'))
            count = 132 if cloth else 36
            ids = rng.choice(len(area),size=count,p=area/area.sum())
            P = np.einsum('ni,nij->nj',rng.dirichlet((1.,1.,1.),count),shape[ids])
            N = R.unit(normal[ids])
            rad = (.002+.0086*rng.random(count)**2)*(.75 if cloth else 1.)
            mobile = (rad>.005)&(np.abs(N[:,2])<.85)
            paths = np.repeat((P+N*rad[:,None]*.26)[:,None],16,axis=1)
            tree = BVHTree.FromPolygons(v,tri,all_triangles=True)
            if cloth or ob.name.startswith('Loop •'): self.catch.append((ob,tree))
            if np.any(mobile):
                for j in np.flatnonzero(mobile):
                    p,n = P[j],N[j]
                    step = rng.uniform(.002,.007)
                    for h in range(1,16):
                        q,w,_,_ = tree.find_nearest(Vector(p+step*(n*n[2]-R.UP)),step*.8)
                        if q is None or q.z>p[2] or np.dot(w,n)<.64: break
                        p,n = np.array(q),np.array(w)
                        paths[j,h:] = p+n*rad[j]*.26
            self.parts.append((ob,paths,rad,rng.uniform(-.7,2.7,count),rng.uniform(.17,.73,count)))
    def intercept(self,p,dt,wind,cross,speed):
        caught = np.zeros(len(p),bool)
        if self.root is None or self.root.hide_render: return caught
        cx,cy,cz = self.root.matrix_world.translation
        near = (np.abs(p[:,0]-cx+.07)<.53)&(np.abs(p[:,1]-cy)<.45)
        ids = np.flatnonzero(near&(dt>-6.)&(dt<(cz+1.-p[:,2])/speed))
        if not len(ids): return caught
        delta = np.column_stack((wind[ids],cross[ids],np.ones(len(ids))))
        height = cz+1.-p[ids,2]
        origins = p[ids]+height[:,None]*delta
        for ob,tree in self.catch:
            if ob.hide_render: continue
            inv = np.asarray(ob.matrix_world.inverted_safe())
            rays = -delta@inv[:3,:3].T
            local = R.place(origins,inv)
            for j,k in enumerate(ids):
                q,_,_,distance = tree.ray_cast(Vector(local[j]),Vector(rays[j]))
                if q is None: continue
                z = height[j]-distance/np.linalg.norm(rays[j])
                if z<=0: continue
                p[k] += z*delta[j]
                dt[k] -= z/speed[k]
                caught[k] = True
                height[j] -= z
        return caught

    def draw(self,f,wet):
        p,r,span = [],[],[]
        for ob,path,rad,delay,duration in self.parts:
            if ob.hide_render: continue
            t = (f-JOIN)/FPS+2.46
            u = ss(delay,delay+duration,t)
            k = np.minimum((u*15).astype(int),14)
            m = np.arange(len(k))
            v = path[m,k]+(path[m,k+1]-path[m,k])*(u*15-k)[:,None]
            p.append(R.place(v,ob.matrix_world))
            rr = rad*ss(.05,.94,wet)*(.75+.18*np.sin(u*math.pi))*ss(delay-1.2,delay-.57,t)
            r.append(rr)
            span.append(rr*(1.15+.54*np.sin(math.pi*u)))
        if p:
            rr = np.concatenate(r)
            on = rr>.0003
            self.drops.put(np.vstack(p)[on],rr[on],np.concatenate(span)[on])
        else: self.drops.put([],[])

class CardRain:
    """Keep the moving portrait area quiet. Long trails are confined to
    the building and the two rails, and carried by the card's own hinge."""
    def __init__(self,field):
        from fx import event
        self.field = field
        self.card = next((e for e in event.ALL if field and e.clips[0][1]==field.clip),None)
        if not self.card: return
        mat = glass('Water • on the print',.72,.36)
        self.drops = Drops('Monsoon • on lacquer',mat,12)
        self.drops.ob.parent = self.card.root

    def draw(self,t):
        c = self.card
        if not c: return
        on = not c.root.hide_render and c.at+.30<t<c.shut+.42
        self.drops.ob.hide_render = not on
        if not on: return
        x,z,r,h,u = self.field.sample(c,t)
        y = -getattr(c,'face_depth',c.T*.5)-.21*r
        p = np.column_stack((x,y,z))
        size = np.vstack((r,r*.28,r*.16,r*.09))
        shape = np.vstack((h,r*.85,r*.63,r*.46))
        trail = np.stack([p+np.column_stack((np.zeros(len(x)),r*j*.038,u*r*j*1.67)) for j in range(4)])
        live = (size>.0005)&((np.arange(4)[:,None]==0)|(u>.07))
        self.drops.put(trail[live],size[live],shape[live],depth=size[live]*.74)

def roofs():
    """Read real parapet edges from the housing model, not its bounding
    box, which includes trees, water tanks and the aerials."""
    for ob in bpy.context.scene.objects:
        if not ob.name.startswith(('hdb','hawker')) or not ob.instance_collection or ob.hide_render: continue
        if ob.location.x>0 or ob.location.y<1.: continue
        for part in ob.instance_collection.objects:
            if part.type!='MESH': continue
            me = part.data
            slots = [i for i,m in enumerate(me.materials) if m and 'roof' in m.name.lower()]
            if not slots: continue
            slot = np.empty(len(me.polygons),'i')
            me.polygons.foreach_get('material_index',slot)
            ids = np.flatnonzero(np.isin(slot,slots))
            if not len(ids): continue
            start = np.empty(len(slot),'i')
            me.polygons.foreach_get('loop_start',start)
            corners = np.empty(len(me.loops),'i')
            me.loops.foreach_get('vertex_index',corners)
            p = R.place(R.coords(me)[np.unique(corners[start[ids]])],ob.matrix_world@part.matrix_world)
            p = p[p[:,2]>np.quantile(p[:,2],.36)]
            if len(p)<4: continue
            for a in np.linspace(p[:,0].min(),p[:,0].max(),10):
                pts = p[np.abs(p[:,0]-a)<.039]
                if len(pts):
                    edge = pts[pts[:,1].argmax()]
                    yield edge+np.array([0.,.005,0.])

class Runoff:
    """A pendant neck stretches at the lip, pinches and releases a train
    of smaller drops under gravity. Residual load outlasts the last gust."""
    def __init__(self,mat,card):
        self.card = card
        self.p = np.array(list(roofs())).reshape(-1,3)
        self.drops = Drops('Monsoon • eaves and card edge',mat,8)
        print('WET eaves',len(self.p),flush=True)
    def draw(self,f,t,wet,rain):
        sites = self.p
        card = self.card
        if card and not card.root.hide_render and card.at+.95<t<card.shut+.07:
            p = np.array([(i*card.w,-card.T*.48,.003) for i in (-.441,-.255,.09,.28,.43)])
            sites = np.concatenate((sites,R.place(p,card.root.matrix_world)))
        if not len(sites): return self.drops.put([],[])
        j = np.arange(len(sites))
        period = 6.7+2.6*np.sin(j*42.39)
        u = ((f-JOIN)/period+j*.813)%1.
        weight = wet*ss(JOIN+39,JOIN+5,f)*(.50+.50*rain)
        r = (.006+.006*u)*weight
        p = [sites-np.column_stack((0*u,0*u,r*(1+u)))]
        radii,span = [r],[r*(1.35+u)]
        for i in range(3):
            age = (u+i)*period/FPS
            h = .024+.28*age+9.2*age**2
            radius = .0085*weight*ss(sites[:,2]-BED,sites[:,2]-BED-.042,h)
            p.append(sites+np.column_stack((-.18*age**2,.06*age,-h)))
            radii.append(radius)
            span.append(radius*(1.13+13.*age))
        r = np.concatenate(radii)
        mask = r>.0006
        self.drops.put(np.vstack(p)[mask],r[mask],np.concatenate(span)[mask])

def install(S,start,level,box,rate,seed,beats,lens,soak):
    t0 = monotonic()
    storm = Shower(S,start,level,box,rate,seed,beats)
    from fx.event_drops import attach
    drops = attach(S)
    cast = []
    film = S.cfg['n'] in ('D','E','street')
    def pose(t):
        f = (start+t)*BEAT
        value = storm.intensity(f)
        wet = float(ss(87.18,89.,f/BEAT)) if film else float(value)
        down = float(ss(87.,88.53,f/BEAT)) if film else 1.
        gold = float(ss(93.23,94.9,f/BEAT)*ss(97.5,95.,f/BEAT)) if film else 0.
        if film and f < 86*BEAT and not cast: return
        if not cast:
            tic = monotonic()
            soak(wet if not film else 1.)
            surfaces,air,beads,card = Surfaces(),Air(storm.foreground),Beading(storm.bead),CardRain(drops)
            cast.extend([surfaces,air,beads,card,Runoff(storm.bead,card.card)])
            print('WET finishing',round(monotonic()-tic,3),flush=True)
        surfaces,air,beads,card,runoff = cast
        surfaces.draw(wet)
        air.draw(f,S.C,float(value*down),gold)
        beads.draw(f,wet)
        card.draw(t)
        runoff.draw(f,t,wet,float(value))
        storm.draw(f,S.C,wet,beads)
    S.live(pose)
    print('WET built',round(monotonic()-t0,3),flush=True)
    return storm
