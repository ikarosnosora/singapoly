"""Paving, open drains and small street furniture. All measurements in
board units. The street builder works in the frame of the road centreline,
so both the zebra crossing and the kerb inlets follow the same bend."""
import math
from mathutils import Vector
import numpy as np
import bpy
import fabric
import kit
import layout as L
from plants import Plant, UP, unit, ramped


def roadbed(mesh, vertices, paved):
    """The Orchard Road set moves for the north-facing reverse. Seat it
    in the slope before laying turf, so the bank never rises through the
    asphalt under a taxi. Keep its sidewalks and painted lines intact."""
    street = bpy.data.objects.get('orchard')
    if not street or street.hide_render: return
    from orchard import HL, HW, ROAD
    from island import ss
    mat = street.matrix_world
    local = np.array(mat.inverted(), 'f4')
    x, y = vertices[:,0], vertices[:,1]
    u, v = (row[0]*x + row[1]*y + row[3] for row in local[:2])
    d = np.maximum(abs(u)-HL, abs(v)-HW)
    near = d < .14
    cap = mat.translation.z + .5*ROAD*mat.to_scale().z
    z = vertices[near,2]
    vertices[near,2] = z - np.maximum(0.,z-cap) * ss(.14,.035,d[near])
    p = paved.reshape(-1)
    p[near] = np.maximum(p[near], ss(.084,.02,d[near]))
    mesh.vertices.foreach_set('co',vertices.ravel())
    mesh.attributes['paved'].data.foreach_set('value',p)
    mesh.update()


def surface(F):
    """Staggered warm and cool precast slabs with a stretch of terracotta
    every few courses. Integrate the joints over the width of a pixel."""
    q = F.q
    p = q('VectorRotate', None, F.p, None, None, .105, rotation_type='Z_AXIS')
    x, y = q('SeparateXYZ', None, p).node.outputs[:2]
    v = F.mul(y, 1/.11)
    row = F.op('FLOOR', v)
    u = F.mad(x, 1/.203, F.mul(row, .5))
    course = F.op('FLOORED_MODULO', row, 12.)
    r = q('TexWhiteNoise', None, q('CombineXYZ', None, F.op('FLOOR',u), row, 0.), noise_dimensions='2D')
    def edge(a, size):
        t = F.op('ABSOLUTE', F.add(F.op('FRACT', a), -.5))
        return F.mad(t, -size, .5*size)
    dist = F.op('MINIMUM', edge(u,.203), edge(v,.11))
    # Smooth both sides of each seam, then fade below sampling resolution.
    span = F.mad(F.pixel, 1.22, .0037)
    joints = F.mul(F.range(dist, 0., span, 1., 0.), F.op('DIVIDE', .00365, span))
    local = F.fade(.014,.048)
    tile = F.mix(r, '#B8BAB0', '#E1DACE')
    tile = F.mix(F.op('LESS_THAN',course,1.), tile, F.mix(r, '#C18D70', '#E6B590'))
    tile = F.mix(local, '#D3C8B6', tile)
    sand = F.mul(F.fade(.002,.010), F.mad(F.noise(88.,.6),1.,-.5))
    tint = F.mad(joints, -.46, F.mad(sand,.28, F.mad(F.noise(4.,1.),.23,.87)))
    mask = F.mul(F.attribute('paved'), F.range(F.attribute('quay'), .05, .17))
    F.layer(mask, F.tint(tile, tint), F.mad(r,.095,.66), F.mad(joints,-1.,F.mul(sand,.10)), .0035)


class Street:
    """A handful of painted, bevelled parts baked into a single mesh."""
    def __init__(self, G, eyes):
        self.G, self.eyes = G, eyes
        self.roads = any(o.name.startswith('road') and not o.hide_render for o in bpy.data.objects)
        self.P = P = Plant(704)
        for name, tone in dict(ivory='#FFF5E4', limestone='#D8CEBA', iron='#3E5254',
                brass='#D7924A', tile='#BE7458', white='#FAF6DF', blue='#216977',
                enamel='#479E95', curb='#EEE6D6', rubber='#354346', zinc='#9CAEAA',
                yellow='#F6B83F', timber='#A76542', soil='#665340', red='#BC4934').items():
            setattr(self,name,P.m(kit.mat('paving-' + name, tone, rough=.61, spec=.26,
                                         ao=.29, ao_dist=.03)))
        self.leaf = P.m(ramped('broad'))
        self.lime = P.m(ramped('fresh'))
        self.flower = P.m(ramped('magenta','petal'))
        self.set(0.,0.,0.)

    def set(self,x,y,angle,z=None):
        self.origin = Vector((x,y,float(self.G('z',x,y)) if z is None else z))
        self.t = Vector((math.cos(angle), math.sin(angle), 0.))
        self.n = UP.cross(self.t)
    def at(self,x,y,z):
        return self.origin + self.t*x + self.n*y + UP*z
    def visible(self,r):
        x,y,z = self.origin
        return self.eyes(np.array([x]),np.array([y]),np.array([z+.06]), r)[0] < 99
    def box(self,x,y,z,l,w,h,m, bevel=.28):
        self.P.bar(self.at(x-l/2,y,z), self.at(x+l/2,y,z), w/2, m, u=h/2, c=bevel)
    def rod(self,A,B,r,m):
        self.P.limb([self.at(*A), self.at(*B)], [r,r], m, 8, foot=True)

    def road(self,index,distance,side=0.):
        pts, _ = fabric.ribbon(fabric.ROADS[index][0])
        for a,b in zip(pts,pts[1:]):
            l = math.dist(a,b)
            if distance <= l:
                k = distance/l
                t = math.atan2(b[1]-a[1],b[0]-a[0])
                self.set(a[0]+(b[0]-a[0])*k-side*math.sin(t),
                         a[1]+(b[1]-a[1])*k+side*math.cos(t), t, L.GROUND)
                return
            distance -= l
        raise ValueError('beyond street')

    def crossing(self,index,along):
        if not self.roads: return
        w = fabric.ROADS[index][1]
        self.road(index,along)
        if not self.visible(w+.23): return
        # The edge bars are just below the white paint. Curb paint changes
        # from limestone to black and white on the two approaches.
        self.box(0,0,.0385,.234,2*w-.009,.0025,self.rubber)
        for i in range(-2,3):
            self.box(0,.35*w*i,.0405,.171,.207*w,.002,self.white)
        for sign in (-1,1):
            self.box(sign*.153,-sign*w*.5,.039,.013,.82*w,.002,self.white)
            for j in (-1,1):
                for i in range(4):
                    self.road(index,along+j*(.132+.065*i),sign*(w+.011))
                    self.box(0,0,.0524,.062,.024,.003,self.iron if i%2 else self.ivory)
            self.road(index,along,sign*(w+.036))
            self.box(0,0,.054,.113,.041,.003,self.yellow)
            for i in range(-4,5):
                for j in (-1,1): self.P.ball(self.at(i*.011,j*.008,.056),.003,.55,self.yellow,6,3,.5)
            self.road(index,along+sign*.131,sign*(w+.051))
            for i in range(4):
                self.rod((0,0,.052+.03*i),(0,0,.082+.03*i),.005,self.white if i%2 else self.iron)
            self.P.ball(self.at(0,0,.18),.017,.55,self.yellow,12,7)
    def gutter(self,index,a,b):
        if not self.roads: return
        w = fabric.ROADS[index][1]
        for i,at in enumerate(np.arange(a,b,.13)):
            for side in (1,-1):
                self.road(index,at,side*(w+.084))
                if not self.visible(.16): continue
                self.box(0,0,.023,.131,.032,.042,self.iron)
                self.box(0,side*.018,.024,.128,.011,.049,self.curb)
                self.box(0,-side*.075,.039,.128,.008,.013,self.iron)
                if i % 4 == 1:
                    for j in range(-5,6): self.box(j*.011,0,.046,.005,.030,.005,self.zinc)
                else:
                    self.box(0,0,.045,.126,.023,.003,self.zinc)
                    for j in (-1,1): self.box(j*.042,0,.047,.013,.005,.002,self.iron)
                self.box(-.062,-side*.048,.052,.0025,.050,.0017,self.zinc)
    def planter(self,l=.48,w=.14,high=.075,flowers=False):
        if not self.visible(l/2+.16): return
        P, r = self.P, self.P.r
        self.box(0,0,high/2-.014,l,w,high+.024,self.limestone)
        self.box(0,0,high-.008,l+.01,w+.01,.019,self.curb)
        self.box(0,0,high+.002,l-.019,w-.021,.004,self.soil)
        for i in range(round(l/.052)):
            c = self.at((i+.51)*.052-l/2,r.uniform(-.14,.14)*w,high)
            for j in range(14):
                a = j*2.4 + i
                d = unit(self.t*math.cos(a)+self.n*math.sin(a)+UP*(.4+j/8))
                P.broad(c,d,UP,r.uniform(.052,.088),r.uniform(.016,.028),
                        r.uniform(.36,.7),self.leaf if i%3 else self.lime,.22,.36)
            if flowers and i%3:
                for j in range(4):
                    P.ball(c + self.n*r.uniform(-.018,.018) + self.t*r.uniform(-.013,.013)
                           + UP*r.uniform(.044,.065), .009, r.uniform(.34,.68), self.flower,7,4)

    def shelter(self, bays=3, stop=False):
        """A fluted, shallow-pitched linkway roof, supported at the back
        only for a bus shelter. Under it a slatted seat and a blank route pole."""
        step = .19
        l = step*bays
        if not self.visible(l/2+.22): return
        self.box(0,0,.006,l+.046,.177,.040,self.limestone)
        for i in range(bays+1):
            x = step*i-l/2
            for s in ((1,) if stop else (-1,1)):
                self.box(x,.060*s,.11,.014,.016,.196,self.ivory)
                self.box(x,.060*s,.045,.020,.024,.046,self.zinc)
                self.rod((x,.060*s,.161), (x,0,.206),.0055,self.zinc)
            self.box(x,0,.206,.015,.198,.014,self.zinc)
        self.box(0,0,.216,l+.04,.204,.018,self.ivory)
        for j in range(-7,8):
            self.box(0,.0128*j,.226+.022*(1-abs(j/8)),l+.018,.014,.016,
                     self.enamel if stop else self.blue)
        self.box(0,0,.25,l+.035,.023,.012,self.ivory)
        if stop:
            self.box(0,-.098,.217,l+.035,.012,.019,self.red)
            for j in range(3): self.box(0,.016*j,.064,l*.65,.012,.008,self.timber)
            for x in (-.11,.11): self.box(x,.015,.042,.013,.045,.038,self.iron)
            x = -.5*l-.061
            self.rod((x,-.06,-.012),(x,-.06,.239),.005,self.zinc)
            self.box(x,-.06,.205,.073,.012,.086,self.ivory)
            self.box(x,-.067,.227,.064,.004,.029,self.blue)
            for j in range(3): self.box(x-.016+j*.018,-.067,.185,.012,.004,.009,self.yellow)

    def cycle(self,x,y,color):
        """A little step-through city bike, two mudguards, a rear carrier."""
        at = lambda a,h: self.at(x+a,y,h)
        def rod(a,b,r,m): self.rod((x+a[0],y,a[1]),(x+b[0],y,b[1]),r,m)
        for centre in (-.049,.049):
            def arc(r,start,end,rim,m):
                points = [at(centre+r*math.cos(t),.034+r*math.sin(t)) for t in np.linspace(start,end,25)]
                self.P.limb(points,[rim]*len(points),m,6)
            arc(.030,0.,math.tau,.0037,self.rubber)
            arc(.026,0.,math.tau,.0016,self.zinc)
            arc(.037,.53,2.63,.002,color)
            for j in range(6):
                a = math.tau*j/6
                rod((centre,.034),(centre+.025*math.cos(a),.034+.025*math.sin(a)),.0009,self.zinc)
        chain = ((-.049,.034),(-.016,.075),(.0,.031),(-.049,.034))
        for a,b in zip(chain,chain[1:]): rod(a,b,.0027,color)
        rod((0.,.031),(.032,.071),.0037,color)
        rod((.049,.034),(.026,.086),.003,color)
        rod((.026,.086),(.039,.098),.0025,self.zinc)
        rod((-.027,.079),(-.006,.079),.0045,self.rubber)
        rod((-.076,.076),(-.024,.076),.0025,self.zinc)
        self.rod((x+.039,y-.019,.098),(x+.039,y+.019,.098),.0026,self.iron)

    def finish(self,host):
        if not self.P.V: return
        o = kit.link(bpy.data.objects.new('pave.street', self.P.done('pave.street')))
        o.is_holdout = host.is_holdout


def district(shot, G, eyes, host):
    shot = shot.split('-')[0]
    if shot not in ('31','33','13'): return
    s = Street(G,eyes)
    if shot == '33':
        # Northbound towards the estate. Keep a clear view from the street
        # over the lawn to the stalls and entrance of the hawker centre.
        s.gutter(1,.44,2.60)
        s.crossing(1,2.10)
        s.road(1,1.45,.322)
        s.origin.z = float(G('z',*s.origin[:2]))
        s.shelter(stop=True)
        for a in (1.10,1.79,2.32):
            s.road(1,a,-.33)
            s.origin.z = float(G('z',*s.origin[:2]))
            s.planter(.32,.13,.063,True)
        s.road(1,1.49,-.327)
        s.origin.z = float(G('z',*s.origin[:2]))
        s.cycle(-.035,-.008,s.blue)
        s.cycle(.02,.051,s.red)
        s.set(-2.27,2.47,1.47)
        s.shelter(4)
    if shot == '31':
        s.gutter(5,.55,2.33)
        s.crossing(5,1.62)
        s.set(-4.20,-.42,1.53)
        s.shelter(4)
        for x,y,t,l in ((-4.63,-1.19,.1,.64),(-3.59,-1.20,-.32,.78),
                        (-3.97,-2.03,-.17,.57),(-4.68,-.23,1.50,.67),(-3.38,1.67,1.18,.48)):
            s.set(x,y,t)
            s.planter(l,.18,.085,True)
        s.set(-4.07,-1.35,.11)
        s.cycle(-.08,0,s.blue)
        s.cycle(.12,.009,s.yellow)
    if shot == '13':
        s.gutter(7,1.12,2.86)
        s.crossing(7,2.29)
        s.gutter(5,2.32,2.92)
        for x,y,t in ((-4.67,-2.68,.11),(-4.17,-2.81,-.04),(-5.11,-2.29,1.44)):
            s.set(x,y,t)
            s.planter(.41,.145,.073,True)
        s.set(-4.53,-2.25,-.17)
        s.shelter(5)
    s.finish(host)
