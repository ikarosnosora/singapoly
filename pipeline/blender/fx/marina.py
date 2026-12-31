"""Sheltered water on the high plates of the board.

Use the same wind and refracted sunlight as lagoon. Only short disturbances
from the launches and fountain need a separate patch, in board coordinates.
"""
import math
import numpy as np
import layout as L
from models.island import sdf, ss


class Basin:
    # 80 texels per unit, about twice the pixel density of the high map.
    left, bottom, width, height, rate = -4.5, -4., 9., 4., 80

    def __init__(self, stage, boats, texture):
        self.stage = stage
        self.tex = texture
        self.controls = []
        self.office = None
        self.boats = [o for o,_,_ in boats.hulls if o.name.lower().startswith('river launch')]
        self.x = self.left+(np.arange(round(self.width*self.rate),dtype='f')+.5)/self.rate
        self.y = self.bottom+(np.arange(round(self.height*self.rate),dtype='f')+.5)/self.rate
        x,y = np.meshgrid(self.x,self.y)
        # Use the same spline and diminishing river width as the actual quay.
        d = -sdf(L.spline(L.BAY,12),x,y)
        river = L.spline(L.RIVER,10,closed=False)
        for i,(a,b) in enumerate(river):
            d = np.maximum(d,.21-.09*i/len(river)-np.hypot(x-a,y-b))
        self.data = np.zeros((*x.shape,4),'f')
        self.data[:,:,0] = ss(-.022,.024,d)
        self.fade = ss(.013,.086,d)
        self.slope = np.zeros(x.shape,'f')

    def patch(self,x,y,r):
        a,b = self.x.searchsorted((x-r,x+r))
        c,d = self.y.searchsorted((y-r,y+r))
        return self.x[None,a:b]-x,self.y[c:d,None]-y,np.s_[c:d,a:b]

    def splash(self,x,y,t):
        # Each crest travels out from the actual impact, rather than
        # switching a whole ring on at once. The quay damps the last arc.
        dx,dy,sl = self.patch(x,y,.70)
        r = np.hypot(dx,dy)
        theta = np.arctan2(dy,dx)
        r += .008*np.sin(6*theta+11*r-.14*t)+.005*np.cos(13*theta-9*r+.23*t)
        front = ss(-.04,.05,.030*t-r)
        band = ss(.023,.115,r)*ss(.61,.16,r)*front
        phase = 39*r-.89*t+.24*np.sin(3*theta-.21*t)
        self.slope[sl] += .0048*np.sin(phase)*band
        beads = .58+.21*np.sin(18*theta-19*r+.32*t)+.21*np.cos(29*theta+25*r-.42*t)
        froth = ss(.195,.035,r)*ss(.15,.73,beads)*front
        crest = ss(.34,.97,np.cos(phase))*band*(.30+.32*beads)
        self.data[:,:,3][sl] += .88*froth+crest

    def wake(self,o,f):
        if o.hide_render or abs(o.matrix_world.translation.z)>.06: return
        M = o.matrix_world
        x,y,_ = M.translation
        scale = M.col[0].xyz.length
        if scale<.02: return
        dx,dy,sl = self.patch(x,y,1.98*scale)
        a,b = M[0][0]/scale**2,M[1][0]/scale**2
        aft = -(a*dx+b*dy)
        across = np.abs(a*dy-b*dx)
        length = ss(-.32,.26,aft)*ss(1.72,.32,aft)
        track = across-.123-.245*(aft+.17)+.017*np.sin(12*aft+.23*f)
        wash = length*np.exp(-(track/.079)**2)
        self.slope[sl] += .0045*wash
        bubbles = ss(.37,.52,aft)*ss(1.39,.53,aft)*np.exp(-(across/.115)**2)
        self.data[:,:,3][sl] += (.30*wash+.47*bubbles)*(.86+.14*np.sin(25*aft-.61*f))

    def weight(self,w,mask):
        active = w.q('Value',label='High view of Marina Bay')
        self.controls.append(active)
        return w.mul(mask,active)

    def update(self,f,t):
        # The camera rises off the duck, leaves the map behind the plane
        # and descends to the night race. Keep low angles exactly as lit.
        from film import BEAT
        a,b = {'A2':(104,116), 'P':(16,8), 'F':(59,47)}[self.stage.cfg['n']]
        mix = float(ss(a,b,t*BEAT))
        for value in self.controls: value.default_value = mix
        if self.office is not None:
            self.office.default_value = .9*(.30+.70*float(ss(1.,4.,t)))
        if not mix and self.tex.current: return
        self.slope.fill(0)
        self.data[:,:,3] = 0
        hit = getattr(self.stage,'_bay_impact',None)
        if hit and hit[2]>0: self.splash(*hit)
        for o in self.boats: self.wake(o,f)
        dy,dx = np.gradient(self.slope,1/self.rate)
        self.data[:,:,1] = .5-dx*self.fade
        self.data[:,:,2] = .5-dy*self.fade
        self.data[:,:,3] *= self.fade
        self.tex.upload(self.data,packed=True)

    def surface(self,w,water,n,face,cam):
        """A real glossy return for buildings and windows. Keep surface
        normals, foam and sky response together, even in moonlight."""
        q = w.q
        uv = w.v('MULTIPLY',w.v('SUBTRACT',w.p,(self.left,self.bottom,0.)),
                 (1/self.width,1/self.height,0.))
        tex = q('TexImage',None,uv,extension='CLIP')
        self.tex.bind(tex.node)
        bay,dx,dy = w.xyz(tex)
        foam = tex.node.outputs['Alpha']
        wet = self.weight(w,w.mul(bay,w.mul(face,cam)))
        offset = q('CombineXYZ',None,w.add(dx,-.5),w.add(dy,-.5),0.)
        ripple = w.v('NORMALIZE',w.v('ADD',n,offset))
        day = w.uniform('glint')
        mirror = q('BsdfAnisotropic',None,(.75,.91,1.,1.),.13)
        w.link(ripple,mirror.node.inputs['Normal'])
        water = q('MixShader',None,w.mul(wet,w.mad(day,-.155,.26)),water,mirror)
        # Only sunward facets catch the long, quiet sheen of the sky.
        side = q('VectorMath','DOT_PRODUCT',ripple,(-.34,.94,0.),out='Value')
        crest = w.ramp(side,.018,.17,0.,.19)
        sparkle = w.scale((.53,.89,1.),w.mul(crest,w.mad(day,.95,.05)))
        if self.stage.cfg['n']=='F':
            # The lit storeys are smaller than a reflected pixel during
            # the flyover. Integrate their warm return as two narrow lobes
            # at the actual tower positions, carried by the wind normals.
            import bpy
            from mathutils import Vector
            cbd = bpy.data.objects.get('cbd')
            if cbd and cbd.instance_collection:
                self.office = q('Value',label='Office lights')
                for tower in cbd.instance_collection.all_objects:
                    if not tower.name.startswith(('cbd-raffles1','cbd-capitaspring')): continue
                    height = max(v[2] for v in tower.bound_box)
                    point = cbd.matrix_basis @ tower.matrix_basis @ Vector((0,0,.76*height))
                    lamp = w.v('NORMALIZE',w.v('SUBTRACT',tuple(point),w.p))
                    h = w.v('NORMALIZE',w.v('ADD',lamp,w.eye))
                    dot = q('VectorMath','DOT_PRODUCT',h,ripple,out='Value')
                    gain = w.mul(self.office,w.ramp(dot,.99915,.99996))
                    sparkle = w.v('ADD',sparkle,w.scale((.49,.284,.156),gain))
        bubbles = w.scale((.74,.95,1.),w.mul(foam,.95))
        return q('AddShader',None,water,q('Emission',None,w.v('ADD',sparkle,bubbles),wet))


def fountain(S,clock,hero,facing,spout):
    """The small fountain on the two matching map plates. Follow the
    lion's pop and turn, but decelerate the falling water slightly so it
    lands inside the stone wall. Drive the splash from that same parabola."""
    import bpy
    from fx import jet
    x,y,h,s = L.PLACE['merlion']
    z = L.GROUND+.01+1.63*s
    gravity = .0165
    fall = math.sqrt(2*(z-.02)/gravity + (.02/gravity)**2) + .02/gravity
    liquid = jet.liquid('Map spray',.34,.17,.14)
    rng = np.random.default_rng(75)
    count,beads = 520,260
    r = rng.random((count,5))
    b = rng.random((beads,5))
    faces = (jet.ICO[None]+12*np.arange(count+beads)[:,None,None]).reshape(-1,3)
    me = jet.mesh('merlion spout',np.zeros(((count+beads)*12,3)),faces,liquid)
    obj = bpy.data.objects[me.name]
    def reach(u):
        return .24*s+.098*u*(1-.195*u/fall)
    def live(t):
        frame = clock(t)
        f = frame-spout
        S._bay_impact = None
        obj.hide_render = f<0
        if f<0: return
        # Ease the remaining turn out along the stream. At the first
        # contact the head is still turning and the far edge of the jet
        # would otherwise clip the stone bank.
        angle = math.radians(h)+facing(frame)
        impact = math.radians(h)+facing(frame+5.)
        scale = hero(frame)
        age = (r[:,0]*fall+f)%fall
        u = age/fall
        direction = angle+(impact-angle)*u**3
        vx,vy = np.sin(direction),-np.cos(direction)
        d = reach(age)*(1+.042*(r[:,1]-.5)*u)
        wide = .009+.047*u**1.5
        a = (r[:,2]-.5)*2*wide
        high = z+.02*age-.5*gravity*age**2+(r[:,3]-.5)*2*wide
        p = np.column_stack((x+scale*(vx*d-vy*a),y+scale*(vy*d+vx*a),
                             high+(scale-1.)*(high-L.GROUND)*(1-u)))
        size = np.where(age<=f,.022+.019*r[:,4],0.)*(1-.31*u)*scale
        # Aerated beads fan out from the impact. Thin toward the ends and
        # sink into the ring instead of hovering at a fixed height.
        cx,cy = x+scale*math.sin(impact)*reach(fall),y-scale*math.cos(impact)*reach(fall)
        S._bay_impact = (cx,cy,f-fall)
        life = 9.
        age = (b[:,0]*life+f)%life
        angle = math.tau*b[:,1]
        radius = (.025+.026*age)*(.46+.54*b[:,2])
        high = .023+.047*b[:,3]*age-.007*age**2
        fan = np.column_stack((cx+radius*np.cos(angle),cy+radius*np.sin(angle),high))
        bead = np.where((age<=f-fall)&(high>-.01),.012+.014*b[:,4],0.)*(1-age/life)**.6
        centres = np.vstack((p,fan))
        radii = np.concatenate((size,bead))
        jet.write(me,centres[:,None]+jet.UNIT[None]*radii[:,None,None])
    S.live(live)
