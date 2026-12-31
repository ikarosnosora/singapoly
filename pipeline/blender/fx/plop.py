"""J's falling fruit and the quiet water in the tray.

All splashes are geometry in the same coordinates as the contact line.
The bed uses the opening's projected light and the same travelling photon maps.
The FLIP patch, entrained air and ballistic spray share one impact cache.
"""
from math import cos, sin, exp
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from film import BEAT
from kit import mesh, link
from fx import lagoon, duck, sea
from fx.shoal import Shoal
from models import folding_board

CACHE = Path(__file__).resolve().parents[1]/'out'/'j-water'/'lip'
ease = duck.ease
# Cues on J's 30 fps clock. The complete tray is visible before the lid moves.
ARRIVE, PULL, WIDE, CLOSED, END = 69, 76, 94, 107, 8*BEAT


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = 'NONE'
    return m


def grid(centre, limit):
    # Fine enough at the impact for the little return jet. From the lid
    # the far part of the tray is never more than a few pixels per wave.
    def flank(length):
        return np.unique(np.minimum(length, np.r_[np.arange(.018,2.61,.018),
                            np.arange(2.61,4.5,.042),np.arange(4.5,length,.12),length]))
    return centre + np.r_[-flank(limit+centre)[::-1],0.,flank(limit-centre)]


class Sea:
    def __init__(self,S,toy,impact,hit,scale):
        self.toy,self.impact,self.hit = toy,impact,hit
        self.scale = scale
        self.level = impact.z
        self.atlas = lagoon.Atlas()
        self.shoal = Shoal(None,None,0)
        self.to_water = np.diag([1/scale]*3+[1.])
        self.to_water[2,3] = -self.level/scale
        a,b = (v/2-.315-1.88-.17 for v in (folding_board.W,folding_board.H))
        x,y = np.meshgrid(grid(impact.x,a),grid(impact.y,b))
        k = np.arange(x.size,dtype='i').reshape(x.shape)
        quads = np.stack((k[:-1,:-1],k[:-1,1:],k[1:,1:],k[1:,:-1]),-1).reshape(-1,4)
        self.xyz = np.column_stack((x.ravel(),y.ravel(),np.zeros(x.size))).astype('f')
        self.x,self.y = self.xyz[:,:2].T
        X,Y = self.x-impact.x, self.y-impact.y
        self.r = np.hypot(X,Y)
        self.angle = np.arctan2(Y,X)
        self.whole = quads
        self.half = .018*64
        centre = int(np.argmin(self.r))
        self.patch_indices = centre + np.arange(-64,65)[:,None]*x.shape[1]+np.arange(-64,65)
        inner = (np.maximum(abs(X),abs(Y)) < self.half-.001)
        self.shell = quads[~inner[quads].any(1)]
        self.open = False
        self.edge = np.minimum(a-abs(self.x),b-abs(self.y))
        me = bpy.data.meshes.new('J • sea')
        me.from_pydata(self.xyz.tolist(),[],quads.tolist())
        me.polygons.foreach_set('use_smooth',np.ones(len(quads),bool))
        self.water = S.track(link(bpy.data.objects.new(me.name,me)))
        self.water.visible_shadow = self.water.visible_diffuse = False
        self.water.location.z = self.level
        self.shade()
        self.drops = pool_mesh('J • spray', wet('J • flying water'), impact)
        self.air = pool_mesh('J • entrained air', wet('J • bubbles',True), impact)
        # The insert descends to give the falling fruit room. Below the
        # refraction patch is a blue bottom instead of the printed card.
        mat = self.water.data.materials[0]
        self.bed = S.track(mesh('J • well',[(-2,-2,0),(2,-2,0),(2,2,0),(-2,2,0)],[(0,1,2,3)],mat,0))
        sea.set_attr(self.bed.data,'light',np.full(4,.92,'f'))
        self.bed.location = impact - Vector((0,0,.97))
        self.bed.visible_shadow = self.bed.visible_diffuse = False
        S.live(self.live)

    def shade(self):
        m = material('J • the same sand')
        self.water.data.materials.append(m)
        w = lagoon.Water(m,self.atlas,None)
        q, mul = w.q,w.mul
        w.p = w.scale(w.v('SUBTRACT',w.p,(0.,0.,self.level)),1/self.scale)
        w.z = w.m('MAXIMUM',w.xyz(w.p)[2],-.12)
        bed = self.shoal.radiance(w)
        # Red light dies rapidly with depth. Keep the clear colour of
        # the deeper sand while the caustics widen into the sunlit tray.
        self.wide = q('Value')
        red,green,blue = w.xyz(bed)
        depth = w.m('MAXIMUM', 0., w.add(red,-.025))
        clear = q('CombineXYZ',None,
                  w.mad(red,.24,.012),
                  w.mad(w.mad(depth,-1.21,green),1.25,-.110),
                  w.mad(w.mad(depth,-.68,blue),1.23,-.145))
        bed = w.rgb(self.wide,bed,clear)
        n = q('NewGeometry',out='Normal')
        slope = w.ramp(w.xyz(n)[2],.87,.999,1.,0.)
        # The steep side of the travelling crest catches the sky. Its
        # shadow follows on the opposite side in the refracted sand.
        curl = w.attr('curl')
        facing = q('VectorMath','DOT_PRODUCT',n,(-.247,.41,.878),out='Value')
        sun = w.m('POWER',w.m('MAXIMUM',0.,facing),78.)
        glint = w.add(mul(slope,w.mad(curl,.13,.018)),mul(sun,w.mad(curl,.99,.14)))
        # Broken highlights from the broad window and the sun. Only points
        # swept up by the contact solve receive the aerated white rim.
        air = w.attr('aeration')
        scatter = q('TexNoise',None,w.p)
        scatter.node.inputs['Scale'].default_value = 43.
        scatter.node.inputs['Detail'].default_value = 2.4
        white = mul(air,w.ramp(scatter,.39,.72,.02,.80))
        skim = q('VectorMath','DOT_PRODUCT',n,(.58,-.38,.72),out='Value')
        beam = mul(w.ramp(skim,.94,.998),w.mad(air,1.30,.14))
        glint = w.add(w.add(glint,beam),white)
        spray = w.scale((.79,.976,1.),glint)
        fill = w.scale(bed,w.attr('light'))
        s = q('Emission',None,fill,1.)
        # Only the patch above the fruit and bubbles takes an extra ray.
        glass = q('BsdfRefraction',None,(.47,.89,.99,1.),.023,1.333)
        body = q('MixShader',None,w.attr('through'),s,glass)
        w.link(q('AddShader',None,body,q('Emission',None,spray,1.)),w.out.inputs[0])

    def pose(self,j):
        self.bed.hide_render = j>24
        # The ray reaches the optical bed above the disappearing rind.
        # Keep a clear layer for the bubbles after the cavity fills in.
        self.bed.location.z = self.level-.97+.46*ease(11.,15.,j)
        self.water.hide_render = j>=CLOSED

    def live(self,t):
        j = round(t*BEAT)
        active = 9 <= j <= 24
        self.air.hide_render = self.drops.hide_render = not active
        if j>=CLOSED: return
        maps = self.atlas.maps+[self.shoal.mask]
        old = [m.current for m in maps if m.current]
        self.atlas.frame(j-END)
        self.wide.default_value = ease(PULL-1,WIDE-4,j)
        self.shoal.sunny.default_value = .08+.87*self.wide.default_value
        self.shoal.project(self.to_water)
        now = {m.current for m in maps if m.current}      # the same frame may be asked for twice
        for image in old:
            if image not in now and not image.users: bpy.data.images.remove(image)
        f = j-self.hit
        X,Y,r,angle = self.x,self.y,self.r,self.angle
        x0,y0 = self.impact.xy
        if active:
            with np.load(CACHE/f'{j:03d}.npz') as data:
                p,tri,foam,hits = data['p'],data['tri'],data['foam'],data['hits']
                for o,key in ((self.drops,'drops'),(self.air,'air')):
                    drops = data[key]
                    o.hide_render = not len(drops)
                    if len(drops):
                        points,faces = sea.beads(drops)
                        surface(o,points,faces)
            # Only the aerated crest turns white. Below it the thin sheet
            # must still show the refracted bottom through the cavity.
            height = p[:,2]
            foam *= .035+.83*sea.ramp((height-.025)/.19)
            height[:] = np.maximum(height,-.38+.025*np.tanh((height+.38)*8))
            px,py = p[:,:2].T
            X,Y = np.r_[X,px+x0],np.r_[Y,py+y0]
            r,angle = np.r_[r,np.hypot(px,py)],np.r_[angle,np.arctan2(py,px)]
        # Crossing swells under the refracted caustics. Preserve the pause
        # after the last bubble breaks and before the bow enters the frame.
        z = (.0040*np.sin(5*X+6*Y-.19*j)+.0028*np.sin(9*X-4*Y+.24*j)
             +.0015*np.sin(17*Y+2*np.sin(4*X)-.27*j))
        shade = np.ones_like(r)
        curl = np.zeros_like(r)
        through = np.zeros_like(r)
        if -6 < f < 29:
            d = np.hypot(X-x0+.14,Y-y0+.14)
            shade -= .48*ease(-5,.3,f)*(1-ease(5,10,f))*np.exp(-(d/(.31+.05*max(0,-f)))**2)
            through = (.78*ease(-1.2,-.15,f)*(1-ease(1.5,5.45,f))
                       *np.clip((.78-r)/.29,0,1))
            if active:
                # A second, shallower window follows the entrained air.
                through = np.maximum(through,.56*ease(4.2,6.2,f)*(1-ease(10.,15.35,f))
                                     *sea.ramp((.78-r)/.33))
            front = (r+.016*np.cos(5*angle+.11*f)+.012*np.sin(9*angle-.10*f)
                     +.007*np.cos(13*Y+6*X-.24*f)+.007*np.sin(23*X-17*Y+.13*f))
            for lag,amp,speed in ((0.,.059,.119),(3.85,.045,.108),(7.1,.025,.094)):
                u = max(0.,f-lag)
                a = ease(lag+.4,lag+2.6,f)*exp(-.072*u)*(1-ease(12,22,u))
                wave = (front-.29-speed*u)/(.094+.003*u)
                g = np.exp(-wave*wave)
                z += amp*a*(g-.58*np.exp(-((wave+1.42)*.9)**2))
                curl += a*np.exp(-(.71*wave)**2)
                shade += a*(.095*g-.23*np.exp(-((wave+1.12)*1.2)**2))
        if active:
            if len(hits):
                dz,glint = ringlets(hits,X-x0,Y-y0)
                z += dz
                curl += glint
            k = len(self.x)
            z[k:] += p[:,2]
            p[:,2] = z[k:]
            # Weld the half-cell boundary to the existing sea. Removing
            # collapsed triangles gives both sides the same vertex normals.
            border = np.max(abs(p[:,:2]),axis=1)>self.half-.0001
            i,jj = np.rint(p[border,:2]/.018).astype('i').T+64
            mapping = k+np.cumsum(~border,dtype='i')-1
            mapping[border] = self.patch_indices[jj,i]
            tri = mapping[tri]
            a,b,c = tri.T
            tri = tri[(a!=b)&(b!=c)&(c!=a)]
            p[:,:2] += (x0,y0)
            curl[k:] += np.minimum(1.,foam*.87)
            shade[k:] *= 1.-.31*np.clip(-p[:,2]*2.9,0.,1.)
            keep = np.r_[np.ones(k,bool),~border]
            shade,curl,through = shade[keep],curl[keep],through[keep]
            z = z[:k]
        if 29 <= j < CLOSED:
            root = self.toy.root
            p = root.matrix_world.translation
            yaw = root.rotation_euler.z
            u,v = (X-p.x)/.85,(Y-p.y)/.85
            stern,cross = u*cos(yaw)+v*sin(yaw),v*cos(yaw)-u*sin(yaw)
            z += .39*duck.wake(stern,cross,j-ARRIVE)*np.exp(-1.4*np.maximum(stern-.53,0)**2)
        shade[:len(self.x)] *= 1-.61*ease(PULL+3,WIDE-2,j)*np.exp(-self.edge/.4)
        self.xyz[:,2] = z*np.clip(self.edge/.14,0,1)
        me = self.water.data
        if active:
            sea.topology(me,np.vstack((self.xyz,p[~border])),self.shell,tri)
            sea.set_attr(me,'aeration',np.r_[np.zeros(k,'f'),foam[~border]])
        elif self.open:
            sea.topology(me,self.xyz,self.whole,np.empty((0,3),'i'))
        else:
            me.vertices.foreach_set('co',self.xyz.ravel())
        self.open = active
        for name,values in (('curl',curl),('light',shade),('through',through)):
            sea.set_attr(me,name,values)
        me.update()


def ringlets(hits,x,y):
    """Accumulate the tiny landings in local stencils. Refracting the
    height field carries the photon pattern through the crossing rings."""
    import cv2
    step = .009
    axis = np.arange(-320,321,dtype='f')*step
    atlas = np.zeros((len(axis),len(axis),2),'f')
    for cx,cy,age,size in hits:
        rad = .030+.045*age
        lo,hi = np.searchsorted(axis,[cx-rad-.15,cx+rad+.15])
        start,end = np.searchsorted(axis,[cy-rad-.15,cy+rad+.15])
        distance = np.hypot(axis[lo:hi]-cx,axis[start:end,None]-cy)
        a = min(1.,size/.021)*ease(0,.54,age)*(1-ease(1.1,5.85,age))
        u = (distance-rad)/(.031+.0024*age)
        g = np.exp(-u*u)
        atlas[start:end,lo:hi,0] += .0085*a*(g-.66*np.exp(-(u+1.46)**2))
        atlas[start:end,lo:hi,1] += .29*a*g
    sample = np.stack((x,y),-1).astype('f')/step+320
    # OpenCV limits each remap dimension to 32767 samples.
    n = len(sample)
    uv = np.pad(sample,((0,-n%512),(0,0))).reshape(-1,512,2)
    return cv2.remap(atlas,uv,None,cv2.INTER_LINEAR).reshape(-1,2)[:n].T


def pool_mesh(name,mat,impact):
    o = link(bpy.data.objects.new(name,bpy.data.meshes.new(name)))
    o.location = impact
    o.data.materials.append(mat)
    o.visible_shadow = o.visible_diffuse = False
    o.hide_render = True
    return o


def surface(o,points,faces):
    sea.topology(o.data,np.ascontiguousarray(points,'f'),np.empty((0,4),'i'),faces)


def wet(name, air=False):
    m = material(name)
    w = lagoon.Water(m,None,None)
    q = w.q
    # Reverse interface on the submerged air. A small directional highlight
    # moves across each drop rather than tracing a continuous white contour.
    glass = q('BsdfGlass',None,(.83,.98,1.,1.),.029,.752 if air else 1.333)
    n = q('NewGeometry',out='Normal')
    source = q('VectorMath','DOT_PRODUCT',n,(-.247,.41,.878),out='Value')
    glint = w.ramp(source,.90,.999,0.,1.46 if air else 2.7)
    edge = q('Fresnel',None,1.333)
    rim = q('Emission',None,(.80,.98,1.,1.),w.add(glint,w.mad(edge,.88 if air else .20,.042)))
    w.link(q('AddShader',None,rim,glass),w.out.inputs[0])
    return m
