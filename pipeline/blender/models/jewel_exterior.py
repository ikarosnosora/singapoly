"""Jewel in A3, C and on the way out of I.

The two airport libraries have different scales. The arcades and plants are
laid out in the metres of the ride. The approach road uses apron coordinates.
"""
from math import cos, sin, pi, tau, radians, hypot
import os
import random

import bpy
import numpy as np
import kit as K
from airport import JX, JY, TOP
from models import jewel_plants as nursery
from models.transit_parts import pane

FRONT = radians(144.)  # bearing of the garden entrance on the apron
DAY_XY, DAY_Z = .853/65.185, .545/54.986


def polar(r, a, z):
    return r*cos(a), r*sin(a), z


def finish(name, colour, **opts):
    opts.setdefault('ao',0)
    m = K.mat('Jewel • '+name, colour, **opts)
    m.cycles.emission_sampling = 'NONE'
    return m


class Courses:
    """Swept sections, vertical piers and glazing, in one multi-material mesh."""
    def __init__(self):
        self.v, self.f, self.slots, self.materials = [], [], [], []

    def strip(self, material, rows, closed=False):
        if material not in self.materials:
            self.materials.append(material)
        slot = self.materials.index(material)
        last = None
        for row in rows:
            k, n = len(self.v), len(row)
            self.v.extend(row)
            if last is not None:
                for i in range(n if closed else n-1):
                    j = (i+1) % n
                    self.f.append((last+i, k+i, k+j, last+j))
                    self.slots.append(slot)
            last = k

    def arc(self, m, section, a=0., b=tau, steps=None):
        n = steps or max(1, round(192*(b-a)/tau))
        self.strip(m, ([polar(r, t, z) for r,z in section]
                       for t in np.linspace(a,b,n+1)), len(section)>2)

    def band(self, m, r, R, z, Z, *args):
        self.arc(m, [(r,z),(R,z),(R,Z),(r,Z)], *args)

    def obj(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.materials:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', np.asarray(self.slots, 'i'))
        me.update()
        return K.link(bpy.data.objects.new(name,me))


def day_shell():
    """Resample the original airport outline. Stagger adjoining triangles
    by half a bay. Twice on the way into the throat, two bays become one."""
    from airport import _P
    curve = np.array([(p.x/DAY_XY,p.z/DAY_Z) for p in _P])
    arc = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(curve,axis=0),axis=1))]
    v, faces = [], []
    s, n, phase = 0., 72, 0.
    while True:
        r, z = (np.interp(s,arc,q) for q in curve.T)
        old = n
        if (r < 27. and n == 72) or (r < 13. and n == 36):
            n //= 2
            phase = (phase+.5)/2
        elif v:
            phase += .5
        cur = np.arange(n) + len(v)
        v.extend(polar(r,(k+phase)*tau/n,z) for k in range(n))
        if s:
            for j,k in enumerate(cur):
                right = cur[(j+1)%n]
                if n == old:
                    a,b = prev[j],prev[(j+1)%n]
                    faces.extend(((a,b,k),(b,right,k)))
                else:
                    a,b,c = prev[2*j],prev[2*j+1],prev[(2*j+2)%old]
                    faces.extend(((a,b,k),(b,right,k),(b,c,right)))
        if s == arc[-1]: break
        prev = cur
        step = tau*r/n*.87
        s = arc[-1] if s+step*1.43 >= arc[-1] else s+step
    me = bpy.data.meshes.new('Valley diagrid')
    me.from_pydata(v,[],faces)
    me.update()
    return me


def unit(v):
    return v/np.maximum(1.e-8,np.linalg.norm(v,axis=1,keepdims=True))


def canopy(base):
    # Use the exact rings, tessellation and exit pane from the interior in I.
    # The lamination faces out. Sky light travelling inwards stays neutral.
    night = base is not None
    me = base.data.copy() if night else day_shell()
    me.materials.clear()
    rng = np.random.default_rng(62)
    for i,(tint,reflectance,rough) in enumerate((
            ((.97,.99,1.),.096,.027), ((.90,.98,.99),.16,.036),
            ((.81,.95,.98),.23,.028), ((.76,.90,.96),.31,.051),
            ((.69,.87,.94),.42,.046))):
        if not night:
            reflectance *= .68
        m = pane('Valley low E '+str(i),tint,base=reflectance,
                 rough=rough,power=3.25,k=.84-reflectance*.64)
        tree = m.node_tree
        mx = next(n for n in tree.nodes if n.type=='MIX_SHADER')
        glossy = next(n for n in tree.nodes if n.type=='BSDF_GLOSSY' or n.type=='BSDF_ANISOTROPIC')
        glossy.inputs[0].default_value = (.71,.905,1.,1.) if night else (.87,1.,.91,1.)
        gate = tree.nodes.new('ShaderNodeMath')
        gate.operation = 'MULTIPLY'
        tree.links.new(mx.inputs[0].links[0].from_socket,gate.inputs[0])
        face = tree.nodes.new('ShaderNodeMath')
        face.operation = 'SUBTRACT'
        face.inputs[0].default_value = 1.
        tree.links.new(tree.nodes.new('ShaderNodeNewGeometry').outputs['Backfacing'],face.inputs[1])
        tree.links.new(face.outputs[0],gate.inputs[1])
        tree.links.new(gate.outputs[0],mx.inputs[0])
        me.materials.append(m)
    # The pearl aluminium spandrels fade into clear glass above the shops.
    for i,c in enumerate(('#819CA4','#A3B8BF','#C6D6D5')):
        me.materials.append(finish('Silk aluminium '+str(i),c,metal=.44,
                             rough=.31,coat=.17,glow='#779FAF',night_glow=.17))
    points = np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',points.ravel())
    faces = np.empty((len(me.polygons),3),'i')
    me.polygons.foreach_get('vertices',faces.ravel())
    x,y,z = points[faces].mean(1).T
    angle = (np.arctan2(y,x)+pi/4)%(pi/2)-pi/4
    span, height = .51, 42.0 if night else 40.2
    portal = (angle/span)**2+(z/height)**2
    normals = np.empty_like(faces,dtype='f')
    me.polygons.foreach_get('normal',normals.ravel())
    normal = unit(normals+rng.normal(0,.016,normals.shape))
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),'?'))
    me.normals_split_custom_set(np.repeat(normal,3,axis=0).tolist())
    bias = np.clip((z-27)/17,0,1)
    shade = np.clip(np.floor(rng.random(len(x))*3.7+bias),0,4)
    shade = np.where(portal < .97, np.floor(shade*.55), shade)
    dots = np.clip((36+3*np.cos(angle*19)-z)/20,0,1)
    solid = (portal>1.01) & (rng.random(len(x))<dots*(.83 if night else .95))
    shade[solid] = rng.choice([5,6,6,7],solid.sum())
    me.polygons.foreach_set('material_index',shade.astype('i'))
    panes = K.link(bpy.data.objects.new('Valley exterior glass',me))
    if night:
        panes.visible_diffuse = panes.visible_shadow = False

    # Beaded silver cappings with a small outward ridge. The original deep
    # chords remain on the underside throughout the ride.
    steel = finish('Satin cap','#D0DAD8',rough=.28,metal=.23,coat=.22,
                   glow='#CFDEE6',glow_k=.0 if night else .13,night_glow=.19)
    edges = np.empty((len(me.edges),2),'i')
    me.edges.foreach_get('vertices',edges.ravel())
    vnormal = np.empty_like(points)
    me.vertices.foreach_get('normal',vnormal.ravel())
    a,b = points[edges].transpose(1,0,2)
    axis = unit(b-a)
    side = unit(np.cross(axis,vnormal[edges].sum(1)))
    up = unit(np.cross(side,axis))
    length = np.linalg.norm(b-a,axis=1,keepdims=True)
    w = (.046+.018*length) * np.where(abs(axis[:,2:])<.001,.71,1.)
    if night:
        # On the clear arch, let the original steel chords alone draw
        # most of the grid. A second bright seam would veil the gardens.
        mid = (a+b)/2
        u = (np.arctan2(mid[:,1],mid[:,0])+pi/4)%(pi/2)-pi/4
        clear = (u/span)**2+(mid[:,2]/height)**2
        w *= np.where(clear[:,None]<1.,.33,.87)
    else:
        w *= 1.22
    a,b = a-.46*w*axis,b+.46*w*axis
    section = [(-1.,-.78),(-.72,.36),(.72,.36),(1.,-.78)]
    p = np.stack([pt+w*(i*side+j*up) for pt in (a,b) for i,j in section],1)
    f = np.arange(len(edges))[:,None,None]*8+np.array([(0,1,5,4),(1,2,6,5),(2,3,7,6)])
    mesh = bpy.data.meshes.new('Tapered aluminium')
    mesh.from_pydata(p.reshape(-1,3).tolist(),[],f.reshape(-1,4).tolist())
    mesh.materials.append(steel)
    mesh.update()
    frame = K.link(bpy.data.objects.new('Glazing caps',mesh))
    # Contour the portal to the actual cheek of this shell.
    rr = np.hypot(*points[:,:2].T)
    ids = np.where(rr>50)[0]
    ids = ids[np.argsort(points[ids,2])]
    shell = [panes,frame]
    trim = finish('Arch','#E3E7DE',metal=.23,rough=.27,coat=.35,
                  glow='#CDDAD8',glow_k=.12,night_glow=.34)
    for gate in np.arange(4)*pi/2:
        arc = []
        for u in np.linspace(0,pi,93):
            h = .5+height*sin(u)
            r = np.interp(h,points[ids,2],rr[ids])+.18
            arc.append(polar(r,gate+span*cos(u),h))
        shell.append(K.tube(arc,.48 if night else .74,trim,seg=8,smooth_path=False,name='Portal edge'))
    return shell


class Garden:
    """Only linked, distant plants. Keep this fill off the close leaves."""
    def __init__(self,seed):
        self.rng = random.Random(seed)
        self.sources, self.plants = {}, []

    def grow(self,family,v,p,h,a=None,wide=1.):
        key = family,v
        if key not in self.sources:
            self.sources[key] = getattr(nursery,family)(v,2)
        o = K.link(self.sources[key].copy())
        if a is None: a = self.rng.random()*tau
        K.at(o,p,(0,0,a),(h*wide,h*wide,h))
        self.plants.append(o)

    def finish(self, bounce=.22):
        for o in self.sources.values(): K.retire(o)
        if bounce > .9:
            # At miniature scale the pigment already painted on each leaf
            # reads more cleanly than the close shader's bump and veins.
            leaf = finish('Distant canopy','#FFFFFF',rough=.49,spec=.32)
            bs = leaf.node_tree.nodes['Principled BSDF'].inputs
            tint = leaf.node_tree.nodes.new('ShaderNodeVertexColor')
            tint.layer_name = 'Tint'
            for key in ('Base Color','Emission Color'):
                leaf.node_tree.links.new(tint.outputs[0],bs[key])
            bs['Emission Strength'].default_value = .63
            for o in self.plants:
                o.visible_diffuse = o.visible_glossy = False
                for slot in o.material_slots:
                    if slot.material.name.startswith('Forest Valley lamina'):
                        slot.link = 'OBJECT'
                        slot.material = leaf
            return self.plants
        # Soft light reflected up by the limestone. Assign a slot on the
        # instances only, so even a shared leaf mesh keeps its indoor shader.
        leaf = next(s.material for s in self.plants[0].material_slots
                    if s.material.name.startswith('Forest Valley lamina')).copy()
        leaf.name = 'Canopy bounce'
        bs = leaf.node_tree.nodes['Principled BSDF'].inputs
        leaf.node_tree.links.new(bs['Base Color'].links[0].from_socket,bs['Emission Color'])
        bs['Emission Strength'].default_value = bounce
        leaf.cycles.emission_sampling = 'NONE'
        for o in self.plants:
            for slot in o.material_slots:
                if slot.material.name.startswith('Forest Valley lamina'):
                    slot.link = 'OBJECT'
                    slot.material = leaf
        return self.plants


def arcades(night):
    """Three floors under the garden, set back behind projecting terraces.
    The concourse rises into two planted wings, opening onto the falls."""
    garden = Garden(439)
    q, b = garden.rng, Courses()
    wall = finish('Shadowed stone','#344644',rough=.67)
    lip = finish('Limestone fascia','#DED4BF',rough=.42,coat=.16,
                 glow='#FFDAA9',night_glow=.34)
    bronze = finish('Bronze rails','#7A6551',rough=.29,metal=.55)
    line = finish('Cove lighting','#F5CC94',rough=.34,
                  glow='#FFC278',glow_k=.49,night_glow=3.15)
    beam = finish('Cantilever','#B8CAD2',rough=.26,metal=.38,
                  glow='#FFDDA8',night_glow=.19)
    teal = finish('Canopy enamel','#49777D',rough=.16,metal=.36,coat=.7)
    shop = [finish('Gallery '+str(i),c,rough=.36,glow=g,
                   glow_k=.235,night_glow=k*1.76) for i,(c,g,k) in enumerate((
        ('#7B6B52','#FFCF92',.46),('#A28062','#FFBA68',.78),
        ('#C3AD8D','#FFDB9D',1.06),('#866950','#FFC78F',.61)))]
    storefront = pane('Gallery plate',(.97,.99,.99),base=.095,rough=.052)
    b.band(wall,54.,63.3,.03,.65)
    b.band(beam,62.7,65.23,.22,.87)
    b.band(bronze,64.9,65.3,.25,.40)
    # Use a deep drum behind the far side only. On our side, the balconies
    # step down to a low porte-cochère framing a tall view into the valley.
    front = -pi/2
    b.band(wall,48.,49.,0,32.4,front+1.06,front+tau-1.06)
    for j in range(3):
        z = .62+5.34*j
        r = 57.8-1.56*j
        cut = (0.,.185,.315)[j]
        start, stop = front+cut,front+tau-cut
        n = round((stop-start)*r/8.7)
        da = (stop-start)/n
        b.band(wall,48.9,r,z,z+5.34,start,stop)
        b.band(lip,r-.15,r+3.4,z+4.84,z+5.37,start,stop)
        b.band(bronze,r+3.32,r+3.45,z+4.64,z+4.89,start,stop)
        b.band(line,r+3.25,r+3.46,z+4.51,z+4.68,start,stop)
        b.arc(storefront,[(r+1.96,z+.19),(r+1.96,z+4.61)],start,stop,n*3)
        b.band(beam,r+2.98,r+3.11,z+6.28,z+6.41,start,stop)
        for k in range(n):
            a = start+da*k
            # Deep reveals, a warm back wall and fine framing in front.
            b.arc(q.choice(shop),[(r+.23,z+.22),(r+.23,z+4.39)],a,a+da,4)
            b.band(bronze,r+.01,r+1.99,z+.15,z+4.74,a,a+.0065,1)
            b.band(beam,r+1.80,r+2.5,z+.09,z+4.82,a,a+.006,1)
            for i in range(3):
                u = a+da*i/3
                b.band(bronze,r+1.90,r+2.13,z+.16,z+4.78,u,u+.0029,1)
                b.band(beam,r+2.97,r+3.11,z+5.29,z+6.4,u,u+.0023,1)
            b.band(bronze,r+1.91,r+2.08,z+3.61,z+3.74,a,a+da,3)
            # Individual pools of warm soffit light over the walkway.
            b.arc(line,[(r+1.6,z+4.44),(r+1.6,z+4.76)],a+.014,a+da-.012,3)
            if q.random()<.68:
                garden.grow('hanging',q.choice((0,1,3,5)),
                            polar(r+3.43,a+.04,z+5.42),q.uniform(1.8,4.3),a+pi/2)
    # Glazed entry and a broad, gently curved canopy with a silver nosing.
    for u,v in [(-.18,.18),(pi-.18,pi+.18)]:
        a,c = front+u,front+v
        b.band(teal,60.,68.1,5.28,5.73,a,c,22)
        b.band(beam,67.75,68.26,5.16,5.7,a,c,22)
        b.band(line,67.70,68.12,4.99,5.18,a,c,22)
        b.arc(shop[2],[(62.5,.7),(62.5,4.86)],a,c,20)
        b.arc(storefront,[(64.8,.68),(64.8,5.15)],a,c,20)
        for t in np.linspace(a,c,11):
            b.band(beam,64.57,65.15,.6,5.18,t-.0018,t+.0018,1)
        for t in (a+.016,c-.016):
            b.band(beam,66.18,66.71,.0,5.32,t-.004,t+.004,1)
    # The green edge recedes by a terrace at each floor. Broad banana
    # leaves catch the shop light beneath a higher canopy of figs and palms.
    for j,(r,z,cut) in enumerate(((59.4,6.,.0),(57.8,11.34,.185),(56.1,16.68,.315),
                                  (52.7,21.3,.435),(49.4,25.4,.58),(46.6,29.,.78))):
        a,c = front+cut,front+tau-cut
        if j>=3:
            b.band(wall,44.8,r,z-4.73,z,a,c)
            b.band(lip,r-.43,r+.42,z-.46,z+.17,a,c)
            b.band(line,r-.05,r+.22,z-.64,z-.46,a,c)
        b.band(wall,r-1.73,r+.1,z-.12,z+.61,a,c)
        b.band(lip,r,r+.26,z+.5,z+.72,a,c)
        # Under the next balcony there is room only for short groundcover.
        count = round((c-a)*r/3.55)
        for k in range(count):
            u = a+(k+q.uniform(.12,.88))*(c-a)/count
            d = min(u-front,front+tau-u)
            if d>1.92 and j<3: continue
            if night and d>1.68 and (j<5 or k%2): continue
            exposed = j==5 or d < (.185,.315,.435,.58,.78,pi)[j]
            h = q.uniform(2.35,4.06)
            if j==0 and d<.16: h *= .34
            garden.grow('shrub',q.randrange(6),polar(r-.62,u,z+.54),h)
            if j>=3 and q.random()<.68:
                garden.grow('hanging',q.randrange(6),polar(r+.40,u,z+.69),
                            q.uniform(2.2,5.3),u+pi/2)
            if exposed and d>.18 and k%2==0:
                ht = q.uniform(9.,15.2) if j==5 else q.uniform(5.1,10.4)
                garden.grow('tree',q.choice((0,2,2,3,5)),polar(r-1.24,u,z+.46),ht)
    if not night:
        # The miniature has its own train and water. Keep the centre aisle
        # open right up to the lip of the pool and below the crossing.
        b.band(lip,19.8,55.,.05,.49)
        for j in range(4):
            r,z = 25.+5.05*j,4.+4.35*j
            a,c = front+.69+.037*j,front+tau-.69-.037*j
            b.band(wall,r,45.,.48,z,a,c)
            b.band(lip,r-.44,r+.01,z-.47,z+.21,a,c)
            for u in np.linspace(a,c,round(r*.92)):
                if abs(r*sin(u+.4)-23.)<4.6 and z<21.: continue
                garden.grow('tree',q.choice((0,1,2,3,5)),polar(r+2.,u,z),q.uniform(10.,15.))
                garden.grow('shrub',q.randrange(6),polar(r+.71,u,z),q.uniform(3.,6.))
    return [b.obj('Stepped galleries'),*garden.finish(.94 if night else .40)]


def court(night):
    # A smaller slip road across the pale apron. Ease the two kerbs away
    # from the tower footing. Radial stone courses meet its inner edge.
    b = Courses()
    garden = Garden(207)
    q = garden.rng
    radius = .702 if night else .853
    inside, outside = (.821,.933) if night else (.892,.967)
    tar = finish('Basalt drive','#5C646E',rough=.69,coat=.08)
    stone = finish('Drop off kerb','#DED4BD',rough=.52)
    paint = finish('Ivory enamel','#FAF1D6',rough=.56)
    yellow = finish('Amber line','#EFBA52',rough=.53)
    joint = finish('Mortar','#918C7E',rough=.78)
    soil = finish('Bed','#465B3C',rough=.88)
    blocks = [finish('Paver '+str(i),c,rough=.51,coat=.1)
              for i,c in enumerate(('#DFD6C7','#CFC7B9','#D9CFC0'))]
    def ring(m,profile,a=0.,c=tau,n=240):
        def row(t):
            ease = max(0.,cos(t-.65))**62
            return [polar(r-.044*ease,t,z) for r,z in profile]
        b.strip(m,(row(t) for t in np.linspace(a,c,n+1)),len(profile)>2)
    ring(tar,[(outside,.0025),(inside,.0025)])
    for d,r in ((-1,inside),(1,outside)):
        ring(stone,[(r,-.001),(r,.007),(r+d*.003,.010),(r+d*.011,.010),(r+d*.014,.006),(r+d*.014,-.001)])
        ring(yellow if d<0 else paint,[(r-d*.010,.0032),(r-d*.006,.0032)])
    cross = FRONT+.24
    for j in range(72):
        a = cross+tau*j/72
        if j%36==0: continue
        middle = .5*(inside+outside)
        ring(paint,[(middle+.002,.0032),(middle-.002,.0032)],a-.019,a+.019,3)
    for a in (cross,cross+pi):
        for r in np.linspace(inside+.017,outside-.017,7):
            ring(paint,[(r+.0023,.00345),(r-.0023,.00345)],a-.027,a+.027,3)
    ring(joint,[(inside-.009,.005),(radius-.045,.005)])
    rows = 4 if night else 2
    for row in range(rows):
        lo,hi = np.linspace(radius-.025,inside-.011,rows+1)[row:row+2]
        for i in range(96):
            a = (i+.5*(row%2))*tau/96
            ring(q.choice(blocks),[(hi-.001,.0074),(lo+.001,.0074)],a+.001,a+tau/96-.001,3)
    # In the two triangular remnants of the apron a layered grove leaves
    # a clear sightline through the arch and along the approach road.
    for side in (1,-1):
        for i in range(70):
            x,y = q.uniform(-.908,-.43),side*q.uniform(.445,.91)
            if side<0: y-=.058
            if hypot(x,y)<1.073: continue
            garden.grow('shrub',q.randrange(6),(x,y,.011),q.uniform(.041,.084))
            if i%3==0:
                garden.grow('fern',q.choice((0,1,3,5)),(x+.008,y,.010),q.uniform(.028,.06))
        for x,y,h in ((-.788,.838,.209),(-.839,.729,.157),(-.705,.871,.138)):
            garden.grow('tree',2,(x,side*y,.010),h*q.uniform(.85,1.18),wide=1.29)
    # Curved beds flank the lobby. Avoid the canopy and keep every root
    # behind the kerb, including on the smaller of the two aprons.
    for mid in (FRONT-.56,FRONT+.59,FRONT+1.38,FRONT-1.15,FRONT+2.15):
        r = (radius+inside-.01)*.5
        half = .193
        wide = (inside-radius-.017)*.40
        b.band(stone,r-wide,r+wide,.005,.018,mid-half,mid+half,22)
        b.band(soil,r-wide*.87,r+wide*.87,.016,.019,mid-half+.006,mid+half-.006,22)
        for i in range(16):
            a = mid+half*q.uniform(-.94,.94)
            garden.grow('shrub',q.choice((0,1,2,4,5)),polar(r,a,.017),q.uniform(.032,.067),wide=.72)
        for k in (0,1):
            a = mid+(-.095 if k==0 else .05)
            # Palm crowns lean out over the drop-off, leaving the glazing clear.
            garden.grow('tree',2,polar(r+.005,a,.016),q.uniform(.135,.211),wide=1.07)
            garden.plants[-1].rotation_euler = (0.,.15 if night else .34,a)
    return [b.obj('Arrival drive'),*garden.finish()]


def surround(port,night):
    parent = K.group(court(night),'Forecourt',(JX,JY,TOP))
    parent.parent = port
    return list(parent.children)


def daylight(port):
    # The water, collar, crossing and the animated tram keep their library
    # names, origins and dimensions. Retain the well of the combined base.
    import bmesh
    parts = {o.name.split('.')[0]:o for o in port.instance_collection.objects}
    for key in ('jewel-glass','jewel-panels','jewel-grid','terraces','forest','hedge'):
        parts[key].hide_render = True
    me = parts['jewel-base'].data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if hypot(v.co.x,v.co.y)>.38],context='VERTS')
    bm.to_mesh(me)
    bm.free()
    # The miniature's two exposed luminous tubes create solid horizontal
    # hoops in the skylight. The light now comes from below the balconies.
    train = parts['skytrain']
    for slot in train.material_slots:
        if slot.material.name.startswith('garden-light'):
            slot.link = 'OBJECT'
            slot.material = pane('Clear service track', (1.,1.,1.), base=0., k=0.)
    j = parts['jewel']
    model = K.group(canopy(None)+arcades(False),'Jewel gardens',j.location,
                    (0,0,FRONT+pi/2),(DAY_XY,DAY_XY,DAY_Z*j.scale.z))
    model.parent = port
    surround(port,False)


def evening(S,port,room,inside,clock):
    # Install after jewel_room so its close/distant switch has already run.
    # All objects of the approved ride remain in place up to the rim. The
    # apron clears the lower edge of frame first, then we pass the glazing.
    base = next(o for o in inside if o.name=='Doubly curved glazing')
    old = [o for o in room.children if o.name.startswith('shop light ')
           or o.name.split('.')[0] in ('Gallery','Soffit')]
    old.append(next(o for o in port.instance_collection.objects if o.name.split('.')[0]=='hedge'))
    roof, gardens = canopy(base),arcades(True)
    for o in roof+gardens: o.parent = room
    gardens += surround(port,True)
    # At the end of the ride the distant water replaces the close veil.
    # Match its luminance through the glass, then let the violet light rise.
    from fx.jewel import FALL
    lamps = [o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
             for o in inside if o.name in FALL.values()]
    powers = [(s,s.default_value) for s in lamps]
    # Past the switch the far model carries over a thousand individual
    # understory tufts and balusters, hidden behind the new planted wings.
    fine = [o for o in inside if o.name.split('.')[0] in ('bush','Baluster','Bird nest')]
    state = None
    # Plates for compose/dome.py only: 1 leaves the outer shell away,
    # 2 also keeps the panes of the interior, 3 leaves away its net as well.
    # Unset in every other render.
    bare = os.environ.get('BARE','')
    net = [o for o in inside if bare=='3' and o.name.split('.')[0]=='Triangular roof chords']
    def live(t):
        nonlocal state
        frame = round(clock(t)*14)
        above, outside = frame>=47, frame>=49
        near = -30<=frame<=62
        if state != (above,outside,near):
            for o in fine: o.hide_render = near or outside
            for o in old: o.hide_render = above
            for o in gardens: o.hide_render = not above
            for o in roof: o.hide_render = bool(bare) or not outside
            state = above,outside,near
        if not near:
            u = min(1.,(frame-63)/7.) if outside else 1.
            for socket,power in powers:
                socket.default_value = power*(.245+.755*u*u*(3.-2.*u))
        base.hide_render = near or outside
        close = bpy.data.objects.get('Glazier')
        if close: close.hide_render = not near or outside and bare!='2'
        for o in net: o.hide_render = True
    S.live(live)
