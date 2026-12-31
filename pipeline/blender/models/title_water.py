"""The high view of shot 6. Continue the existing closed volume and its
aeration mask. The original cache always supplies the unmodified grid first."""
import math
from math import exp, sin, cos
import bpy
import cv2
import numpy as np
from fx.duck import ease
from fx.title import surge, surfaced, pushed, breath, LATE
from fx.sea import set_attr, ramp, beads, topology
from kit import link, mat
from sand import Finish


def bottom(material):
    # At first light the real sun is nearly horizontal. Give the seabed the
    # light scattered by the upper layer of water. Use distance *to land*,
    # not the tray's border, even out behind the little southern islands.
    F = Finish(material,1/1920)
    q = F.q
    strength = q('Value')
    clock = q('Value')
    z = q('SeparateXYZ',None,F.p,out='Z')
    depth = F.mul(-1.,F.attribute('shore'))
    water = F.mul(F.range(z,.001,-.17),F.range(depth,-.03,.22))
    drift = q('CombineXYZ',None,clock,F.mul(clock,-.46),0.)
    p = q('VectorMath','ADD',F.p,drift)
    wide = F.noise(.28,3)
    depth = F.mad(wide,1.52,F.add(-.76,depth))
    near = F.range(depth,.06,2.10)
    far = F.range(depth,1.12,10.4)
    tint = F.mix(near,(.58,.94,.75,1),(.048,.535,.485,1))
    tint = F.mix(far,tint,(.016,.214,.341,1))
    tide = q('TexNoise',None,p,out='Color')
    tide.node.inputs['Scale'].default_value = .87
    tide.node.inputs['Detail'].default_value = 2.
    xy = q('VectorMath','ADD',F.p,q('VectorMath','MULTIPLY',tide,(1.32,1.32,0.)))
    cell = q('TexVoronoi',None,xy,voronoi_dimensions='2D',feature='DISTANCE_TO_EDGE')
    cell.node.inputs['Scale'].default_value = 1.21
    lines = F.range(cell,.0,.100,1.,0.)
    focus = F.mul(F.mul(lines,F.mad(far,-.117,.14)),F.range(F.noise(.57,2),.29,.61))
    pool = F.mad(wide,.41,F.mad(F.noise(1.3,2),.11,.74))
    chalk = q('Emission',None,tint,F.add(pool,focus))
    output = next(n for n in material.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
    old = output.inputs[0].links[0].from_socket
    scattered = q('MixShader',None,F.mul(strength,water),old,chalk)
    def enable(on):
        F.link(scattered if on else old,output.inputs[0])
    return strength,clock,enable


def surface(material):
    from lawn import wire
    q = wire(material)
    tree = material.node_tree
    bs = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED'
              and n.inputs['Transmission Weight'].default_value>.9).inputs
    attr = lambda name: q('Attribute',attribute_name=name,out='Fac')
    shade = attr('float penumbra')
    # Routed through the same transmitting lobe as the light from the bed.
    tint = q('Mix',None,shade,tuple(bs['Base Color'].default_value),
             (.14,.25,.38,1.),data_type='RGBA')
    # Thin glints on just the windward faces. The narrow source is reflected
    # only on the higher waves. Never illuminate the models from below.
    noise = q('TexNoise',None,q('TexCoord',out='Object'))
    noise.node.inputs['Scale'].default_value = 7.
    noise.node.inputs['Detail'].default_value = 2.
    fleck = q('MapRange',None,noise,.42,.665,.095,1.15,interpolation_type='SMOOTHERSTEP')
    bright = q('Math','MULTIPLY',attr('float specular'),fleck)
    cam = q('LightPath',out='Is Camera Ray')
    reflected = q('Math','MULTIPLY',bright,cam)
    color = tuple(bs['Emission Color'].default_value)
    sample = material.cycles.emission_sampling
    def enable(on):
        for src,name in ((tint,'Base Color'),(reflected,'Emission Strength')):
            socket = bs[name]
            if on: tree.links.new(src,socket)
            elif socket.is_linked: tree.links.remove(socket.links[0])
        bs['Emission Color'].default_value = (1.,.97,.843,1.) if on else color
        material.cycles.emission_sampling = 'NONE' if on else sample
    return enable


def coordinates(o):
    p = np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get('co',p.ravel())
    return p


def gaussian(a):
    return np.exp(-a*a)


def sea_state(x,y,f):
    # Long travelling swells carrying a patchwork of shorter capillary waves.
    # Keep the last light from the east on some, not all, of their crests.
    a = 1.84*y+.68*x-.133*f+.43*np.sin(x*1.45-y*.92)
    b = 3.12*y-1.17*x-.219*f+.88*np.sin(1.8*x+y+.042*f)
    c = 7.5*y+3.2*x-.34*f+1.63*np.sin(x*2.9-y*1.72-.041*f)
    d = 11.4*y-5.1*x+.445*f+np.sin(x*5.3+y*2.13+.103*f)
    h = .031*np.sin(a)+.019*np.sin(b)+.010*np.sin(c)+.005*np.sin(d)
    spec = .31*np.cos(a)+.24*np.cos(b)+.26*np.cos(c)+.19*np.cos(d)
    wind = .52+.25*np.cos(.48*x-.81*y)+.23*np.sin(.94*x+.37*y)
    light = (.057*ramp((spec-.29)/.54)+1.45*ramp((spec-.768)/.26))*wind
    light += .016*wind*ramp((h+.01)/.05)
    return h,light


class Water:
    def __init__(self,ground,sea,rafts):
        self.water,self.rafts = sea,rafts
        self.strength,self.clock,self.bed = bottom(ground.data.materials[0])
        self.glass = surface(sea.data.materials[0])
        self.active = False
        self.ring = next(r for r in rafts if r.ch=='O')
        p = coordinates(sea)
        # Redistribute a part of the unused horizon margin over the north.
        # The rows are still monotone, and never open the volume or touch land.
        self.index = np.flatnonzero((p[:,2]>-.6)&(abs(p[:,0])<23)&
                                    (p[:,1]>-27)&(p[:,1]<25))
        self.x = p[self.index,0]
        self.stretch = np.maximum(p[:,1]-7.8,0.)*.82
        self.stretch += np.minimum(p[:,1]+10.,0.)*.10
        # Maintain short, even facets all the way to the top of the gate.
        # Otherwise the perspective grid turns tiny glints into tall bars.
        self.stretch += 2.35*np.maximum(p[:,1]-14.7,0.)
        # Identify the final footprints independently of which exposure
        # is rendered first. They begin to emerge near the end of the turn.
        y = p[self.index,1]+self.stretch[self.index]
        self.masks = [np.flatnonzero((abs(self.x-r.home.x)<r.width*.55+2.7)&
                                      (abs(y-r.home.y)<r.height*.55+(9 if r.index<5 else 3.3))) for r in rafts]
        self.north = np.flatnonzero(y>7.3)
        self.splash = Spray(rafts)
        self.shadow = np.zeros(len(p),'f')
        self.spec = np.zeros(len(p),'f')

    def off(self):
        if self.active:
            self.bed(False)
            self.glass(False)
            self.active = False
        self.splash.hide()

    def __call__(self,f):
        if f<82+LATE:
            self.off()
            return
        if not self.active:
            self.bed(True)
            self.glass(True)
            self.active = True
        alpha = ease(82+LATE,103+LATE,f)
        self.strength.default_value = .944*alpha
        self.clock.default_value = .017*(f-82)
        me = self.water.data
        p = coordinates(self.water)
        use = self.index
        p[:,1] += alpha*self.stretch
        x,y = self.x,p[use,1]
        height = p[use,2]
        aeration = np.empty(len(p),'f')
        me.attributes['aeration'].data.foreach_get('value',aeration)
        foam = aeration[use]
        shade = np.zeros_like(x)
        mask = ramp((np.maximum(np.abs(x)*.61,np.abs(y))-7.45)/1.7)
        sea = mask>0
        h,bright = sea_state(x[sea],y[sea],f)
        height[sea] += mask[sea]*h*alpha
        shine = np.zeros_like(x)
        shine[sea] = mask[sea]*bright*alpha*(1-.89*ramp((y[sea]-20.)/6.))
        for r,j in zip(self.rafts,self.masks):
            up = surfaced(r,f)
            if up is None: continue
            age = f-up
            if age < -6: continue
            hit = ease(-6,-3,age)
            if r.little: hit *= breath(f)*(1-ease(pushed(r)-1.,pushed(r)+1.2,f))      # pushed under: the water closes over it
            dx,dy = x[j]-r.rig.location.x,y[j]-r.rig.location.y
            a = r.rig.rotation_euler.z
            def field(x,y):
                u = (x*cos(a)+y*sin(a))*(160/r.scale[0])+102.4
                v = (y*cos(a)-x*sin(a))*(160/r.scale[1])+102.4
                # Remap limits either dimension to 32766. The close-up
                # patch of the original ocean has hundreds of extra columns.
                def blocks(a):
                    return np.pad(a.astype("f",copy=False),(0,-len(a)%256)).reshape(-1,256)
                values = cv2.remap(r.field,blocks(u),blocks(v),cv2.INTER_LINEAR,
                                   borderMode=cv2.BORDER_CONSTANT,borderValue=-.6)
                return -values.ravel()[:len(u)]*r.height
            k = .43 if r.little else 1.
            sd = field(dx,dy)
            # Shadow filtered by the surface, widening while the raft is up.
            elev = max(0.,r.rig.location.z)
            off = .56*k+elev*.47
            dark = field(dx+off,dy+.16*off)
            soft = ramp(.63-dark/(1.28*k+.65*elev))
            contact = ramp(.6-sd/(.34*k))
            amount = (.81*soft+.29*contact)*hit
            shade[j] = np.maximum(shade[j],amount)
            # Contact angle and broken line of entrained bubbles.
            dip = max(0.,1-elev/(.48*k))
            wet = gaussian((sd-.065*k)/(.096*k+.026))*hit
            tooth = .64+.23*np.sin(x[j]*29+y[j]*9)+.13*np.sin(y[j]*37-x[j]*13)
            height[j] += .046*k*wet*dip
            foam[j] += wet*tooth*(.38*dip+.61*exp(-.24*abs(age+.6)))
            shine[j] += wet*.10*dip
            if age<13:
                # First the displacement during emergence, then the slap.
                t = max(0,age+4)
                radius = np.hypot(dx,dy)
                q = radius-((.36+.055*sin(r.phase))*r.height+.24*t)
                envelope = exp(-.145*t)*hit*k
                wave = envelope*gaussian((q+.21)/.59)*(.73+.27*np.sin(3.1*dx+2.2*dy))
                height[j] += .11*wave*np.cos(q*10)
                shine[j] += .13*wave*gaussian((q+.08)/.105)
                foam[j] += .17*tooth*wave*gaussian(q/.14)
        if 140<=f-LATE<174:
            j = self.north
            t = f-140-LATE
            dx,dy = x[j]-self.ring.home.x,y[j]-self.ring.home.y
            d = np.hypot(dx,dy)+.06*np.sin(2.3*dx+1.85*dy)+.035*np.sin(3.6*dy-1.6*dx)
            wave = d-(1.04+.82*t)
            roll = exp(-.088*t)*ramp((y[j]-7.3)/1.35)*ramp((t+.7)/3)
            height[j] += .245*roll*gaussian((wave+.58)/1.31)*np.cos(wave*5.3)
            shine[j] += .65*roll*gaussian((wave-.13)/.12)
            foam[j] += .48*roll*gaussian(wave/.19)*(.58+.42*np.sin(dx*8+dy*6))
            foam[j] += .73*gaussian((d-2.57-.20*t)/.45)*exp(-.18*t)
        # The tap travels in the air. Only its soft shadow crosses the sea.
        if hasattr(self,'tap'): self.tap.shadow(x,y,shade)
        p[use,2] = height
        me.vertices.foreach_set('co',p.ravel())
        self.shadow[use] = np.minimum(shade,.94)
        self.spec[use] = shine
        aeration[use] = np.minimum(foam,1)
        set_attr(me,'aeration',aeration)
        set_attr(me,'float penumbra',self.shadow)
        set_attr(me,'float specular',self.spec)
        me.update()
        self.splash(f,self.ring)


def liquid(name,material):
    me = bpy.data.meshes.new(name)
    ob = link(bpy.data.objects.new(name,me))
    me.materials.append(material)
    ob.visible_shadow = False
    return ob


class Spray:
    """Torn skirt at emergence, then a single radial curtain behind the duck.
    Angles and launch speeds are drawn just once. Ballistics can be evaluated
    on any exposure, including isolated renders and reverse play."""
    def __init__(self,rafts):
        water = mat('Title | flying water','#DCF9FF',.082,trans=.83,ior=1.333,
                    spec=.60,ao=0,glow='#D9FFFF',glow_k=.096)
        water.cycles.emission_sampling = 'NONE'
        self.rafts = rafts
        skin = mat('Title | film of water','#ECFCFF',.059,trans=.962,ior=1.333,
                   spec=.46,ao=0,glow='#CBF8FF',glow_k=.021)
        skin.cycles.emission_sampling = 'NONE'
        self.runoff = liquid('Tide | runoff',skin)
        tension = self.runoff.modifiers.new('Beading','SMOOTH')
        tension.factor = .77
        tension.iterations = 5
        self.runoff.modifiers.new('Film','SOLIDIFY').thickness=.010
        self.drops = liquid('Tide | beads',water)
        self.sheet = liquid('Tide | broken rim',water)
        self.sheet.modifiers.new('Membrane','SOLIDIFY').thickness=.018
        rng = np.random.default_rng(226)
        batches = []
        for r in rafts:
            if r.little: continue
            n = 52
            idx = rng.integers(0,len(r.rim),n)
            a = math.radians(r.angle)
            basis = np.array(((cos(a),sin(a)),(-sin(a),cos(a))))
            lip = (r.rim[idx]*r.scale[:2])@basis
            normal = r.normal[idx]@basis
            born = rng.uniform(-3.8,.35,n)+r.land
            xy = lip+np.array(r.home[:2])+normal*rng.uniform(0,.16,(n,1))
            v = normal*rng.uniform(.04,.23,(n,1))
            if r.index<5:
                retreat = np.array([surge(t) for t in born])
                xy[:,1] -= retreat
                v[:,1] += .48*(retreat-np.array([surge(t+1) for t in born]))
            vz = rng.uniform(.04,.31,n)
            batches.append(np.c_[born,xy,v,vz,rng.uniform(.017,.055,n),rng.uniform(.08,.47,n)])
        n = 162
        a = rng.uniform(0,math.tau,n)
        unit = np.c_[np.cos(a),np.sin(a)]
        xy = unit*rng.uniform(1.28,2.45,(n,1))
        xy += np.array(next(r for r in rafts if r.ch=='O').home[:2])
        v = unit*rng.uniform(.10,.46,(n,1))
        z = rng.uniform(.32,.76,n)*(.92+.18*np.sin(9*a))
        batches.append(np.c_[rng.uniform(139.88,142.05,n)+LATE,xy,v,z,rng.uniform(.021,.080,n),rng.uniform(.2,.59,n)])
        self.events = np.vstack(batches)
        u,v = np.meshgrid(np.linspace(0,math.tau,337),np.linspace(0,1,19))
        self.u,self.v = u,v
        i = np.arange(u.size).reshape(u.shape)
        self.faces = np.stack((i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]),axis=-1)
        self.comb = .58+.22*np.sin(8*u+.3)+.13*np.sin(15*u+1.2)+.12*np.cos(29*u)
        self.comb += .35*np.maximum(np.sin(11*u+2),0)**8

    def hide(self):
        self.runoff.hide_render = self.drops.hide_render = self.sheet.hide_render = True

    def drain(self,f):
        # While the PVC lifts it takes a skirt of water with it. The skirt
        # clings to the moving weld above, stretches out at its foot and
        # breaks into rivulets on the return. No rebuild of the ocean.
        sheets,faces = [],[]
        v = np.linspace(0,1,9)[:,None]
        for raft in self.rafts:
            age = f-raft.land
            if raft.little or not -4<=age<=0: continue
            x,y = (raft.rim*raft.scale[:2]).T
            M = np.asarray(raft.rig.rotation_euler.to_matrix())
            top = np.c_[x,y,np.full_like(x,.032)]@M.T+np.asarray(raft.rig.location)
            outward = raft.normal@M[:2,:2].T
            u = np.arange(len(x))*.048+raft.phase
            uneven = .40*np.sin(2.5*u)+.29*np.sin(6.4*u)+.23*np.cos(13.1*u)
            width = (.114+.043*(age+4))*(1+.63*uneven)
            reach = width*(1-v)**2.1+.037*np.sin(6*v+5*u)+.06*np.cos(17*u+5*v)*(1-v)
            xy = top[None,:,:2]+outward[None]*reach[:,:,None]
            h = top[:,2]+.08*uneven
            z = -.032+v*(h+.032)+.023*np.cos(16*u+7*v)
            sheet = np.dstack((xy,z))
            j = np.arange(z.size).reshape(z.shape)
            q = np.stack((j[:-1,:-1],j[:-1,1:],j[1:,1:],j[1:,:-1]),-1)
            torn = uneven+.17*np.cos(u*8+2*v) < -.74+.284*(age+4)+.30*v+.23*np.sin(3.1*v)
            keep = ~np.any(torn.ravel()[q],-1)
            keep &= np.linalg.norm(np.diff(top,axis=0),axis=1)<.16
            if keep.any():
                faces.append(q[keep]+sum(map(len,sheets)))
                sheets.append(sheet.reshape(-1,3))
        if sheets:
            topology(self.runoff.data,np.vstack(sheets).astype('f'),np.vstack(faces),np.empty((0,3),'i'))
            self.runoff.hide_render = False

    def __call__(self,f,r):
        self.hide()
        if f<101+LATE or f>157+LATE: return
        if f<=126+LATE: self.drain(f)
        born,x,y,u,v,w,rad,z0 = self.events.T
        t = f-born
        z = z0+w*t-.062*t*t
        mask = (t>=0)&(z>0.)
        if mask.any():
            drops = np.c_[x+u*t,y+v*t,z,rad,u,v,w-.124*t][mask]
            p,tri = beads(drops)
            topology(self.drops.data,p.astype('f'),np.empty((0,4),'i'),tri)
            self.drops.hide_render = False
        if not 140<=f-LATE<=147: return
        u,v = self.u,self.v
        t = f-140-LATE
        radius = 2.09+.139*t+.14*np.sin(6*u+.9)+.086*np.sin(15*u)
        radius += v*(.30+.117*t)+.31*v**4
        h = (.54,1.47,2.16,2.33,2.00,1.38,.80,.36)[t]
        z = -.08+h*self.comb*v+.055*np.cos(14*u+4*v)
        xyz = np.stack((r.home.x+np.cos(u)*radius,r.home.y+np.sin(u)*radius,z),-1)
        crest = (v+.12*np.sin(13*u+3*v)+.10*np.sin(23*u-1.9*v))<1.27-.123*t
        holes = np.cos(12*u+6*v)*np.sin(21*u-4*v)
        crest &= (holes < 1.43-.154*t) | (v<.16)
        faces = self.faces[crest.ravel()[self.faces].all(-1)]
        if len(faces):
            topology(self.sheet.data,xyz.reshape(-1,3).astype('f'),faces,np.empty((0,3),'i'))
            self.sheet.hide_render = False
