"""Finish of the marathon. Wrap bay.into_the_stadium's at(t) with add(S,at).
Use the placed dome, the live rig and the two staged contacts as anchors.
"""
import math
from math import sin, cos, pi, radians, exp
import time
import bpy
from mathutils import Vector, Matrix
from film import BEAT, clamp, ring, L
from kit import light, link, mat
from models import stadium_finish as arena
import pieces


def smooth(a,b,f):
    t = clamp((f-a)/(b-a))
    return t*t*(3-2*t)


def crest(a,b,c,f):
    return smooth(a,b,f)*smooth(c,b,f)


def laces(bow):
    """The cotton ties bend progressively away from their knot. Carry the
    heat-sealed tips through the very same deformation as the two cords."""
    tails = []
    for o in bow.children:
        if not o.name.startswith(('Bow • ends','Bow • aglet','Bow • loop')): continue
        loop = 'loop' in o.name
        side = 1 if sum(v.co.x for v in o.data.vertices)>0 else -1
        o.shape_key_add(name='Tied')
        tail = o.shape_key_add(name='Slipstream')
        for v in tail.data:
            x,y,z = v.co
            t = smooth(.025,.24,v.co.length)
            if loop:
                v.co = x*.97, y+.037*t, z+t*(.089+.025*side)
            else:
                # Fold the hanging end up and back, away from the eyelets.
                a = -t*(1.71+side*.12)
                v.co = x+side*(.024*t), y*cos(a)+z*sin(a), -y*sin(a)+z*cos(a)+.18*t
        tails.append((tail,side,loop))

    def fly(f):
        for key,side,loop in tails:
            t = f-.45*side+(.5 if loop else 0.)
            key.value = .35*crest(.4,4,9,t)+crest(14,19.7,28.8,t)*(.89+.105*sin(t*1.36+side))
    return fly


def run(S, shoe, bag, root):
    P = {o.get('piece_part'):o for o in shoe.children_recursive}
    B = {o.get('piece_part'):o for o in bag.children_recursive}
    base, action = P['base'], P['action']
    fly = laces(P['bow'])
    # During the bank, the lowest point of the heel can extend past the
    # rim. Seat only the part of the rubber directly over the enamel.
    import numpy as np
    road = []
    for o in P['shoe'].children:
        if not o.name.startswith('Road •'): continue
        points = np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',points.ravel())
        model = np.asarray(P['shoe'].matrix_basis @ o.matrix_basis)
        road.append(points @ model[:3,:3].T + model[:3,3])
    tread = np.concatenate(road)

    def seat():
        normal = base.rotation_euler.to_matrix()
        tilt = normal.transposed() @ action.rotation_euler.to_matrix()
        ground = (tread*np.asarray(action.scale)) @ np.asarray(tilt).T
        over = ground[:,0]**2+ground[:,1]**2 < .285**2
        # A hint of compression in the rubber outsole.
        z = pieces.PLINTH - ground[over,2].min() - .002
        action.location = base.location + normal.col[2]*float(z)

    # A broad reflection from the lit threshold sweeps under the coin.
    pos = root.matrix_basis @ Vector((0,-1.37,.33))
    glow = S.track(light('AREA',pos,pos+Vector((0,0,1)),0,.54,(1,.76,.52),.24))
    glow.name = 'Kallang • reflected light'
    # In the handles, finish on the blue runner just inside the opening.
    # The staging parabola by itself keeps descending through the floor.
    mat_top = root.matrix_basis @ Vector((0,-1.214,.060))

    right = S.C.matrix_basis.col[0].xyz

    def move(f):
        # Preserve both planted poses and the path. The body compresses
        # before the coin releases and the laces follow a few frames later.
        dip = crest(10,14,15.6,f)
        leap = crest(14,16.4,21,f)
        float_ = crest(14,20.8,28.7,f)
        fall = smooth(20,26.8,f)
        shoe.location.z += .008*smooth(17,14,f) + .048*float_
        settle = smooth(27,29,f)
        if f > 27:
            shoe.location.x += (mat_top.x-shoe.location.x)*settle
            shoe.location.y += (mat_top.y-shoe.location.y)*settle
            shoe.location.z = max(mat_top.z,shoe.location.z)
            shoe.scale = shoe.scale*(1-.39*settle)
        stretch = action.scale.z-.068*dip+.038*leap-.15*crest(28.4,29.4,31.6,f)
        action.scale = (stretch**-.46, stretch**-.46, stretch)
        action.rotation_euler.x += radians(4*dip-14*fall-10*settle)
        action.rotation_euler.z += radians(20*smooth(16,22,f)+7*fall)
        action.rotation_euler.y += radians(-5*fall)
        # Twist about the coin's own normal so the rim remains flush under
        # the shoe. The tip and bank are damped as the coin clears the gate.
        bank = base.rotation_euler
        bank.y += radians(9*float_)
        bank.x += radians(4*(fall-settle))
        spin = radians(55*smooth(14,28.7,f))
        base.rotation_euler = (bank.to_matrix()@Matrix.Rotation(spin,3,'Z')).to_euler()
        seat()
        fly(f)
        # Keep the whole hop to the left of the opening, then settle and watch.
        hop = crest(7.5,10.8,14,f)
        bag.scale = bag.scale*.857
        bag.location += right*.107
        B['base'].location.z += .068*hop
        B['action'].rotation_euler.y += radians(-6*hop)
        pieces._seat(B['base'],B['action'],'backpack')
        glow.data.energy = .17+.67*crest(18,26.5,31.5,f)
        # Keep the focus on the runner as depth increases. No change to
        # the shot's camera path, roll, field of view or time of the cut.
        dof = S.C.data.dof
        if dof.use_dof:
            eye = S.C.matrix_basis
            depth = (eye.translation-shoe.location).dot(eye.col[2].xyz)
            dof.focus_distance += (depth-dof.focus_distance)*(.24+.67*smooth(16,26,f))
            dof.aperture_fstop *= 1.36
    return move


def sky_line(S, root, shoe):
    """Clear the block sprouting from the arch in this view, keeping
    the neighbourhood at each side and the original sky."""
    m = S.C.matrix_basis.inverted()
    dome = m@root.location
    for o in S.objs:
        if not o.name.startswith(('fab.', 'hdb.')): continue
        v = m@o.location
        if v.z < dome.z and abs(v.x/v.z-dome.x/dome.z)<.157:
            o.hide_render = True
    # sky.daylight supplies the HDR fill after the shot has been built.
    # Keep the direction of bay.morning's low sun for the actual shadows.
    sun = next((o for o in bpy.context.scene.objects
                if o.type=='LIGHT' and o.data.type=='SUN'),None)
    if sun:
        aim = sun.rotation_euler.copy()
        def morning(t):
            sun.rotation_euler = aim
            sun.data.angle = radians(7)
            sun.data.color = (1.,.843,.665)
            sun.data.energy = 3.35
        S.live(morning)
    # The broad overhead light casts a second soft contact on the carpet
    # and picks out the moving edge of the enamel as the foot comes up.
    plant = shoe.location.copy()
    fill = light('AREA',plant+Vector((0,0,3.25)),plant,8.6,1.04,(.86,.92,1.))
    fill.name = 'Kallang • softbox'
    fill.visible_glossy = False


def add(S,at):
    start = time.perf_counter()
    S.stadium_finish = True
    S.cfg['blur'] = min(S.cfg['blur'],.21)
    root = next(o for o in S.objs if o.name.split('.')[0]=='stadium')
    shoe,bag = [next(o for o in S.tracked if o.get('piece')==kind and not o.parent)
                for kind in ('shoe','backpack')]
    # Recover the two tile parameters from the planted coin positions.
    tiles, step = L.tiles()
    def where(t):
        at(t)
        pos = shoe.location
        i = min(range(len(tiles)),key=lambda j: math.dist(tiles[j][:2],pos.xy))
        x,y,a = tiles[i]
        return i+((pos.x-x)*cos(a)+(pos.y-y)*sin(a))/step
    first,last = where(0.),where(1.)
    sky_line(S,root,shoe)
    flutter = arena.approach(S,ring,shoe.location.z+.008,first,last)
    arena.dress(root)
    wave = arena.spectators(S,root)
    move = run(S,shoe,bag,root)
    plant = shoe.location.copy()+Vector((0,0,.008))
    toss = paper(S,root,shoe,at,move,plant)
    print('Kallang • built in %.3f s' % (time.perf_counter()-start),flush=True)

    def play(t):
        at(t)
        f = t*BEAT
        move(f)
        wave(f)
        flutter(f)
        toss(f)
    play(0.)
    return play


def paper(S, root, shoe, at, move, plant):
    """Lift from the gate and from the carpet. Lay out complete trajectories
    once, on the staged camera. Reject a whole flight that would come between
    lens and runner. Nothing pops out of existence around the silhouette."""
    import random
    import island
    import skin
    import numpy as np
    from film import HANDLE
    from mathutils import Euler
    rng = random.Random(6038)
    uni = rng.uniform
    sheets = []
    for c in island.ENAMEL:
        m = mat('Kallang • paper', c, rough=.66, spec=.32, sheen=.12, ao=0)
        skin.canvas(m,.53,(1.,.95,.9))
        sheets.append(m)
    sheets.extend([mat('Kallang • petals',c,rough=.61,ao=0,sss=.22)
                   for c in ('#FF8D87','#F9E6BD')])
    sheets.append(mat('Kallang • grit','#E5CBAF',rough=.94,ao=0))
    # The projected limits of the real rig, before it has been baked.
    # Reuse samples of the sole and the last, plus a ring around the coin.
    parts = {o.get('piece_part'):o for o in shoe.children_recursive}
    body,act,foot = (parts[k] for k in ('shoe','action','base'))
    samples = []
    last = [Vector((x,y,z)) for x in (-.21,.21)
            for y,lo,hi in ((-.59,.016,.23),(-.33,-.04,.39),(.10,-.06,.63),(.51,-.03,.55))
            for z in (lo,hi)]
    coin = [Vector((.31*cos(k*pi/12),.31*sin(k*pi/12),0)) for k in range(24)]
    end = 2*BEAT+HANDLE
    for f in range(BEAT,end+1):
        at(f/BEAT)
        move(f)
        m = S.C.matrix_basis.inverted()
        local = m @ shoe.matrix_basis
        a,b = local @ act.matrix_basis @ body.matrix_basis, local @ foot.matrix_basis
        pts = [a@v for v in last]+[b@v for v in coin]
        x,y,d = zip(*[(v.x/-v.z,v.y/-v.z,-v.z) for v in pts])
        samples.append((m,min(x),max(x),min(y),max(y),max(d)))
    eye = samples[0][0].inverted()
    right,near = eye.col[0].xyz,eye.col[2].xyz
    up = Vector((0,0,1))
    near.z = 0
    near.normalize()
    central = root.matrix_basis
    def clear(path,radius):
        for i,p in enumerate(path):
            m,x0,x1,y0,y1,depth = samples[i]
            v = m@p
            d = -v.z
            if d > depth+radius or d <= 0: continue
            if x0*d-radius < v.x < x1*d+radius and y0*d-radius < v.y < y1*d+radius:
                return False
        return True

    # A single mesh with one pose per frame. Deformation blur is real,
    # even for a ribbon unwinding or crossing the near focal plane.
    poses = [[] for _ in samples]
    faces,colors = [],[]
    def ribbon(paths,color):
        first = len(poses[0])
        for row,points in zip(poses,paths): row.extend(points)
        for i in range(first,len(poses[0])-2,2):
            faces.append((i,i+1,i+3,i+2))
            colors.append(color)

    def burst(sign,mode):
        lens = mode == 'lens'
        curl = mode == 'streamer'
        phase = uni(0,2*pi)
        launch = uni(.05,2.8)
        origin = central@Vector((sign*uni(.18,.33),uni(-1.57,-1.48),uni(.08,.18)))
        rise = uni(1.16,2.95)
        fan = uni(-.70,-.035) if sign<0 else uni(.13,1.26)
        reach = uni(.13,.93 if sign<0 else 1.38)
        if lens:
            # A few scraps come all the way out. They pass below the
            # hero and peel away to the edges, soft in the close focus.
            v = samples[0][0]@origin
            reach = -v.z-uni(.4,.84)
            fan = -v.x+sign*uni(.20,.39)
            rise = uni(1.5,1.82)
        scale = uni(.89,1.38)
        width = (.014 if curl else .019)*scale
        length = (.352 if curl else uni(.028,.054))*scale
        speed = uni(.45,.84)
        twist = uni(2.8,4.7)*pi
        def position(dt):
            t = max(0.,dt)/13
            reach_t = (1.-exp(-2.55*t))/.922
            return (origin + right*(fan*reach_t + .042*sin(phase+dt*.78)*t)
                    + near*(reach*reach_t)
                    + up*(rise*reach_t-.76*t*t+.04*t*sin(phase+dt*.92)))
        times = [i-launch for i in range(len(poses))]
        path = [position(d) for d in times]
        if not clear(path,.20 if curl else .058): return False
        color = rng.choice((0,0,0,1,2,2,3,4))
        frames = []
        for d,p in zip(times,path):
            gain = smooth(0.,1.7,d)
            if curl:
                points = []
                # A strip curls about its flight direction. As the tip
                # slows down, gravity pulls the free end below the fold.
                axis = (right*(sign*.56)+up*(1.-max(d,0)*.051)+near*.22).normalized()
                cross = axis.cross(near).normalized()
                depth = axis.cross(cross)
                for i in range(31):
                    u = i/30
                    roll = phase+u*twist-d*.37+.32*sin(7*u+d*.38)
                    off = cross*cos(roll)+depth*sin(roll)
                    centre = p+gain*(axis*((u-.5)*length)+off*(.018+.019*u))
                    for sg in (-1,1): points.append(centre+off*(sg*.5*gain*width))
            else:
                r = Euler((phase+d*speed,.45*phase+.36*d,phase+1.1*sin(.44*d))).to_matrix()
                points = [p+r@Vector((s*width*.5,u*length,.027*u*u))*gain
                          for u in (-.5,-.25,0.,.25,.5) for s in (-1,1)]
            frames.append(points)
        ribbon(frames,color)
        return True

    for sign in (-1,1):
        for mode,number in (('sheet',36),('streamer',3),('lens',3)):
            for _ in range(number):
                for attempt in range(16):
                    if burst(sign,mode): break

    # Bent flower petals and finer carpet grit leave the contact patch
    # in a short, low spray, mostly caught by the wake behind the heel.
    for i in range(34):
        petal = i < 9
        size = uni(.012,.021) if petal else uni(.0018,.0047)
        angle = uni(-.42*pi,1.4*pi)
        direction = near*sin(angle)+right*cos(angle)
        origin = plant+direction*uni(.201,.267)
        reach = uni(.10,.43)
        height = uni(.055,.198) if petal else uni(.019,.125)
        span = uni(7.8,13) if petal else uni(4.3,8)
        delay = uni(0,1.4)
        phase = uni(-pi,pi)
        frames = []
        for j in range(len(poses)):
            t = clamp((j-delay)/span)
            scale = size*smooth(0,.1,t)*smooth(1,.68,t)
            p = origin+(direction*reach+right*.06)*(1-(1-t)**2)+up*(4*t*(1-t)*height)
            r = Euler((t*6+phase,phase+t*8,phase-t*4)).to_matrix()
            frames.append([p+r@Vector((side*(1-.86*u*u),u*1.35,.55*u*u))*scale
                           for u in (-1,-.6,0,.6,1) for side in (-1,1)])
        ribbon(frames,rng.choice([5,5,6]) if petal else 7)

    me = bpy.data.meshes.new('Kallang • flutter')
    me.from_pydata(poses[0],[],faces)
    for m in sheets: me.materials.append(m)
    me.polygons.foreach_set('material_index',np.asarray(colors,'i'))
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    me.update()
    o = S.track(link(bpy.data.objects.new(me.name,me)))
    o.shape_key_add(name='Packed')
    keys = []
    for i,row in enumerate(poses[1:],1):
        key = o.shape_key_add(name='Flight %02d'%i)
        key.data.foreach_set('co',np.asarray(row,'f').ravel())
        keys.append(key)
    def toss(f):
        for i,k in enumerate(keys,BEAT+1):
            k.value = max(0.,1-abs(f-i))
    return toss
