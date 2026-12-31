"""Shot 6, in 30 fps exposures. The last nine rafts up out of the water."""
from math import sin, cos, exp, pi, radians as rad
from time import perf_counter
from types import SimpleNamespace

import bpy
from mathutils import Euler, Vector
from kit import link
from film import BEAT, clamp
from fx.duck import ease, Toy


# All measurements are on the held 1080 x 1920 gate. Points are projected
# back to the water once, so the letters belong to the world during the turn.
ROWS = [
    ('SINGA', 335, 164, (169,68,173,187,186), 24, (4,-5,0,5,-2),
     (5.,-3.,2.,-4.,-3.), (119,122,124,127,129)),
    ('POLY', 526, 177, (171,229,142,186), 25, (1,-3,5,0),
     (-6.,4.,-2.,-5.), (132,135,138,140)),
    # Lowercase marks the cloud line. Keep the old dies as hidden layout guides.
    ('tap to start', 1390, 58, (55,61,56,26,55,70,26,58,55,61,57,55), 10, (0,1,0,0,0,-1,0,1,0,0,-1,0),
     (3.,-2.,-3.,0.,2.,-3.,0.,-2.,3.,-1.,2.,-3.), (118,)*12),      # up long before the breath makes them visible: by then they float quietly
]
# The line of a game waiting for you: it glows up, dims and glows up again, one long breath, and when it is brightest, at PRESS, it is pushed.
# One cloud front runs from the phone's heart through the invitation.
# GONE is its lifetime. Only wisps trail it for a few more exposures.
LATE = 14      # since 22:55: everything with the name is a beat later than it was built (surge, the duck, its splash), so that the merlion has its moment
BREATH = (60,.34)      # frames from bright to bright, and what is left when it is dim
PRESS = 189
GONE = 6
TOUCH = (985,1100)      # on the gate
SPEED = 110.      # px a frame, the ring that takes the letters along
ARROW = (856,1236,150,150)      # middle and size on the gate. It points up to the right, at (1000, 1090)
def pushed(r): return PRESS+r.wait
def breath(f):
    """0 before it is there, 1 bright. The brightest moment is PRESS; before the first one it comes slowly out of nothing"""
    n,low = BREATH
    if f>=PRESS: return 1.
    w = .5+.5*cos(2*pi*(f-PRESS)/n)
    return low+(1-low)*w if f>=PRESS-n else (w if f>PRESS-1.5*n else 0.)
def surfaced(r,f):
    """frame of the last time this raft came up. None while it is under"""
    last = r.land
    if r.little:
        if f >= (pushed(r) + GONE): return None
    return last


def project(x,y,cam):
    eye, aim, lens = cam
    v = Vector(aim)-Vector(eye)
    k = lens*1920/36
    front = v.normalized()
    right = front.cross(Vector((0,0,1))).normalized()
    up = right.cross(front)
    ray = front+right*((x-540)/k)+up*((960-y)/k)
    return Vector(eye)-ray*(eye[2]/ray.z)


def layout(S):
    import changi
    cam = changi.NORTH
    rafts = []
    for text,y,h,widths,gap,dy,tilt,land in ROWS:
        x = 540-(sum(widths)+gap*(len(text)-1))*.5
        for c,w,off,a,f in zip(text,widths,dy,tilt,land):
            if c==' ':
                x += w+gap
                continue
            little = not c.isupper()
            px,py = x+w*.5,y+off+(h*.35 if c=='.' else 0)
            p = project(px,py,cam)
            r = project(px+w*.5,py,cam)
            top = project(px,py-h*.5,cam)
            bottom = project(px,py+h*.5,cam)
            rig = S.track(link(bpy.data.objects.new('Anchor | '+c,None)))
            rafts.append(SimpleNamespace(ch=c,rig=rig,little=little,home=p,
                         width=2*(r.x-p.x),height=top.y-bottom.y,angle=a,
                         land=f,phase=2.35*len(rafts),index=len(rafts),wait=((px-TOUCH[0])**2+(py-TOUCH[1])**2)**.5/SPEED))
            x += w+gap
    # An arrow swims beside the line and breathes with it, at the place on the right where a phone shows its heart.
    x,y,h,w = ARROW
    p,r = project(x,y,cam),project(x+w*.5,y,cam)
    rafts.append(SimpleNamespace(ch='>',rig=S.track(link(bpy.data.objects.new('Anchor | arrow',None))),little=True,home=p,
                 width=2*(r.x-p.x),height=project(x,y-h*.5,cam).y-project(x,y+h*.5,cam).y,angle=0.,
                 land=118,phase=1.7,index=len(rafts),wait=1.))
    return rafts


def surge(f):
    f -= LATE
    return 5.65*(1-ease(100,110,f))+.99*(1-ease(99,104,f))


def pose(r,f,origin):
    up = surfaced(r,f)
    age = -9. if up is None else f-up
    i = r.phase
    k = .32 if r.little else 1.
    drift = .06*sin(.064*f+i)
    x,y = r.home.x+k*drift,r.home.y+.047*k*cos(.081*f+i)
    # The first line rides out with the receding surge. During the swing
    # this keeps the S clear of the phone's top controls.
    if r.index<5: y -= surge(f)
    if r.ch=="A": x -= .32*(1-ease(108+LATE,111+LATE,f))
    pitch = 1.35*sin(.147*f+i)+.9*cos(i)
    roll = 1.6*cos(.13*f-i)-.98*sin(i)
    yaw = r.angle+.75*sin(.07*f+i)
    z = .113 + .034*sin(.177*f+i)+.014*cos(.234*f-i)
    if age<0:
        u = ease(-8,-2,age)
        depth = (4.45 if up in (None,r.land) else 1.7) if r.little else 1.96
        hop = .32 if r.little else .69
        z += -depth+(depth+hop)*u if age<-2 else hop*(1-((age+2)/2)**2)
        pitch += (6.+3*sin(i))*(1-ease(-4,0,age))
        roll += 8*cos(i)*(1-ease(-3,0,age))
        yaw -= 7*sin(i)*(1-ease(-5,0,age))
    else:
        z -= .22*exp(-.36*age)*sin(.95*age)
        roll += 3*cos(i)*exp(-.28*age)*sin(.79*age)
    if r.little:
        t = f-pushed(r)      # down like a key, then under
        u = clamp((t-.6)/(GONE-.6))
        if t>=-1: z -= .5*ease(-1,1.,t)+4.6*u**1.5
        r.rig.scale = (1-.62*u**1.3,)*3      # away from us
    if not r.little and f>=140+LATE:
        d = r.home-origin
        if r.ch=='O':
            t = f-140-LATE
            z -= .52*exp(-.235*t)*sin(.87*t)
            roll += 10*exp(-.22*t)*sin(.84*t)
            pitch += 7*exp(-.26*t)*sin(.89*t)
        else:
            t = max(0.,f-140-LATE-d.length/.87)
            q = exp(-.154*t)*sin(.78*t)*min(1,7/d.length)
            z += .29*q
            pitch += 9*q*d.y/d.length
            roll -= 9*q*d.x/d.length
            yaw += 2.7*q*cos(i)
    if r.ch=='>' and f>=r.land:
        q = (breath(f) if f>PRESS-BREATH[0] else 1.)*(1-ease(PRESS,PRESS+2,f))      # it swims out with the light and back with it
        x += .42*q
        y += .42*q
    r.rig.location = x,y,z*k
    r.rig.rotation_euler = (rad(pitch),rad(roll),rad(yaw))


def returning(S,ring):
    root = bpy.data.objects['duck • root']
    parts = {o.get('duck_part'):o for o in root.children_recursive}
    toy = SimpleNamespace(root=root,head=parts['head'],hull=parts['hull'])
    def act(f):
        # Use the existing toy, right down to the beads on the cheek.
        f -= LATE
        if f<128: return
        t = max(0,f-140.)
        bounce = exp(-.255*t)*sin(.89*t)
        squash = 1-.26*bounce
        size = ring.width*.244
        u = clamp((f-130)/10.)
        yaw = rad(34-145*(1-u)+2.1*sin(t*.11))
        pitch = 12+360*(1-u)-16*bounce+2.1*sin(.19*t)
        roll = -3+116*(1-u)+11*bounce+1.5*cos(.163*t)
        pivot = Vector((-.08,0.,.78))*size
        end = ring.rig.location + Vector((-.04,-.08,size*.55-.28*bounce))
        pos = end
        if f<140:
            c = S.C
            side = c.rotation_euler.to_matrix()
            offset = Vector((14*(1-u)**1.4,20*(1-u)**1.48+22*(1-ease(130,131.2,f)),0))
            pos = c.location+(end+side@offset-c.location)*(.089+.911*u**1.72)
        turn = Euler((rad(roll),rad(pitch),yaw)).to_matrix()
        Toy.act(toy,pos-turn@pivot,size,yaw,pitch,roll,6,10-9*bounce,-3,.64*bounce,squash)
        # Park the collapsed toy on its new ray for two exposures. No
        # shutter can sample the trip from the old launch point to the lens.
        if f<130: root.scale = (0.,0.,0.)
    return act


def launch(rafts):
    from models import title_floats
    start = perf_counter()
    dies = title_floats.alphabet()
    for r in rafts:
        o = title_floats.build(r.ch,dies[r.ch])
        _,size,r.field,_,r.rim,r.normal = dies[r.ch]
        r.scale = o.scale = (r.width/size[0],r.height,r.height*.85)
        o.parent = r.rig
        r.parts = (o,*o.children)
    print('TITLE build %.3fs'%(perf_counter()-start),flush=True)


def add(S,go):
    if getattr(S,'_title_rafts',None): return go
    rafts = S._title_rafts = layout(S)
    ring = next(r for r in rafts if r.ch=='O')
    duck = returning(S,ring)
    ground,sea = bpy.data.objects["ground"],bpy.data.objects["water"]
    surface = None
    def at(t):
        go(t)
        f = t*BEAT
        if f<82: return
        for r in rafts: pose(r,f,ring.home)
        duck(f)
    def live(t):
        nonlocal surface
        f = round(t*BEAT)
        if f<82 and not hasattr(ring,'parts'): return
        if surface is None:
            from models.title_water import Water
            from models.title_cloud import Tap
            from fx import title
            launch(rafts)
            # The old guides still serve shots/title.py's gate checks.
            # Only the yellow name displaces water.
            surface = Water(ground,sea,[r for r in rafts if not r.little])
            surface.tap = Tap(title)
        surface.tap(f)
        surface(f)
        for r in rafts:
            up = surfaced(r,f)
            for ob in r.parts:
                ob.hide_render = r.little or up is None or f<up-7
        cam = S.C.data
        g = f-LATE
        cam.dof.use_dof = 131<=g<139
        if cam.dof.use_dof:
            cam.dof.focus_distance = 65
            cam.dof.aperture_fstop = .15+.06*(g-130)
        if 130<=g<=141:
            shutter = S.cfg['blur'] or .5
            bpy.context.scene.render.motion_blur_shutter = shutter*(.43+.57*ease(134,131,g))
    S.live(live)
    return at
