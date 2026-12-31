"""The last player to leave the station. All times are local frames at 30 fps.

    python -m fx.hand slip               # continue peep

Only the silhouette goes to Cycles. compose/hand.py exposes the real print locally.
"""
import json
import math
import os
from pathlib import Path
import sys
import numpy as np

import film
from film import BEAT, HANDLE, OUT, bpy, link, light, Vector, Matrix, clamp
from station import _m as m
import towel

W = m.W
rad = math.radians
DIR = Path(OUT)/'towel'
ART = Path(OUT).parent/'tex'/'hand'
EYE, AIM, FOCUS = (Vector(W(*p)) for p in ((.415,-1.552,.86), (.45,0,.446), (.36,-.66,.38)))
NEAR, DOOR, FELL = (Vector(W(*p)) for p in ((.638,-1.079,.965), (.486,-.05,.54), (.505,-.20,.45)))
PIVOT = Vector((0, 0, .37))         # through the rind, without the foot
PINCH = Vector((.058, -.010, .138))  # inside the oblique end of the stem
GRAB, RELEASE, END = 115, 146, 168
CHASE = RELEASE + 6
LOCK = (DOOR-NEAR).to_track_quat('-Z','Y').to_matrix()
SLOW = 2  # solve two samples for each frame of the quick pull


def ease(f, a, b):
    u = clamp((f-a)/(b-a))
    return u*u*u*(10 + u*(6*u-15))


def air(j):
    """J's clock, camera space. Fruit alone, scale .86, stand pose."""
    R = Matrix.Rotation(rad(-45-9*j), 3, 'Z') @ Matrix.Rotation(rad(-75), 3, 'X')
    return .50, .46+.008*j+.002*j*j, .34-.018*j, R


def step(f):
    """Keep the drape and all the corresponding joints on the same clock.
    The careful crossing takes 17 frames, then twelve, then ten."""
    return float(np.interp(f, [-5, 15, 32, 44, 54, 59, 63, 67, 68],
                           [-5,  0, 14, 28, 42, 47, 56, 64, towel.LAST]))


def path(f):
    """In addition to rocking along the local X axis, make ground towards
    the door. The stage carries the whole dressed player and its shadow."""
    return Vector(W(0, m.K(f,(17,-.393),(28,-.23),(33,-.23),(41,-.103),
                          (45,-.103),(52,-.046),(63,-.046),(67,0)), 0))


def local_grip(dur):
    ob = m.parts(dur)['stem']
    p = PINCH.copy()
    while ob != dur:
        p = ob.matrix_basis @ p
        ob = ob.parent
    return p


def rim(f):
    """Same pivot for the coin in the picture and in the cloth solver.
    The disc is left balanced on its rim. As the hem drops past the tilted
    edge the disc falls flat, rings against the ground and rebounds once.
    """
    a = rad(m.K(f, (GRAB,-15), (116,-21), (122,-21), (123,0), (124,7), (125,0)))
    centre = Vector(W(m.HX,-.30))
    centre.z += .86*.31*abs(math.sin(a))
    return centre, a


def leave_foot(dur):
    """The existing brass mesh stays in station space. A joint in its old
    place lets the approved performance run unmodified. After the pop that
    joint travels with the fruit, while the actual foot never moves in XY."""
    disc = m.parts(dur)['base']
    disc.parent = dur.parent
    disc.scale = (.86,)*3
    joint = link(bpy.data.objects.new('Plinth joint',None))
    joint.parent = dur
    joint['piece_part'] = 'base'
    def pose(f):
        if f < GRAB:
            disc.location = dur.matrix_basis @ joint.location
            disc.rotation_euler = joint.rotation_euler
        else:
            pos, bank = rim(f)
            disc.location = pos
            disc.rotation_euler = (0,bank,0)
    return disc, pose


def carry(dur, f):
    """Stage coordinates. The end of the stalk stays fixed in the fingers.
    Use exactly the same joints for the colliders and the picture."""
    m.hover(dur, 70, 60)
    grip = dur.matrix_basis @ local_grip(dur)
    if f <= GRAB:
        return grip
    q = (f-GRAB)*SLOW
    if q <= 2:
        q = ease(q,0,2)
        m.fruit(dur,m.HX,-.30,bank=-15-6*q,lean=5+8*q,tall=1.05+.018*q,
                flick=15-4*q,nod=-4)
        return dur.matrix_basis @ local_grip(dur)
    lift = ease(q, 0, 10)
    flick = ease(q, 1.5, 6)
    back = ease(f, 130.35, 132)
    throw = m.K(f, (132,0), (133,.40), (134,1))
    grip += Vector((.28*flick + .235*back - .71*throw,
                    -.17*lift - .095*back - .70*throw,
                    .68*lift + .077*back - .37*throw))
    u = 1-ease(q, 0, 7)
    m.fruit(dur, m.HX, -.30, bank=-15*u, lean=5*u, tall=1+.05*u, flick=15*u, nod=-4*u)
    lag = 15*ease(q,0,5) - 18*ease(q,4,11) + 12*back - 23*throw
    dur.rotation_euler = (rad(5*lift - 13*back + 29*throw),
                          rad(lag), rad(-12*lift + 18*back - 24*throw))
    dur.location = grip - dur.rotation_euler.to_matrix() @ (.86*local_grip(dur))
    return grip


def slip():
    """Continue the approved warp/weft, shear, bend and self-contact solve.
    The grasp sweeps one fold sideways off the polished stalk. Kinetic friction
    on the rind is low during the slip, much higher at the tiled floor.
    """
    import tempfile, ctypes, subprocess
    film.reset()
    dur = film.Stage({}).piece('durian')
    first, last = towel.FIRST, towel.LAST
    towel.FIRST, towel.LAST = 0, 10*SLOW
    try:
        balls, origin = towel.colliders(dur, lambda r,i: carry(r, GRAB+i/SLOW))
    finally:
        towel.FIRST, towel.LAST = first, last
    # Replace the moving rim at the end of each collider row with the platform
    # disc. Include the enamel face, so a corner can settle over its edge.
    points = [(0.,0.,.026)]
    for r, count in ((.054,10),(.111,18),(.167,26),(.222,36),(.282,72)):
        points.extend((r*math.cos(a),r*math.sin(a),.026) for a in np.arange(count)*math.tau/count)
    coin = np.empty((len(balls),len(points),4))
    for i,row in enumerate(coin):
        pos,a = rim(GRAB+i/SLOW)
        row[:,:3] = np.array(points) @ np.array(Matrix.Rotation(a,3,'Y')).T + (np.array(pos)-origin)/towel.SCALE
        row[:,3] = .034
    balls = np.concatenate((balls[:,:-72],coin),axis=1)
    seam = np.load(DIR/'peep.npz')['verts'][-1]
    p = np.ascontiguousarray((seam-origin)/towel.SCALE, 'd')
    h, w = p.shape[:2]
    cache = np.empty((len(balls), h, w, 3))
    cache[0] = p
    # Start from the stationary last peep exposure, with settling disabled.
    def change(src, old, new):
        assert src.count(old) == 1, old
        return src.replace(old, new)
    src = change(towel.SOLVER, 'bool relax = run==0;', 'bool relax = false;')
    src = change(src, 'int f=-run;', 'int f=1;')
    src = change(src, 'std::min(.94,1.2*', 'std::min(.075,.085*')
    src = change(src, 'p[i].z-=gravity*dt*dt;', '''
                double t=f-1.+double(s)/sub;
                double brush=exp(-pow((t-1.14)/1.32,2));
                p[i].x-=100*brush*dt*dt;
                p[i].y+=23*brush*dt*dt;
                p[i].z+=(35*brush-gravity)*dt*dt;
                if(old[i].z<.014) {
                    p[i].x=.45*p[i].x+.55*old[i].x;
                    p[i].y=.45*p[i].y+.55*old[i].y;
                }''')
    width, length = towel.CUTS['peep'][:2]
    with tempfile.TemporaryDirectory() as td:
        lib = Path(td)/'slip.so'
        subprocess.run(['g++','-O3','-std=c++17','-fPIC','-shared','-x','c++','-','-o',str(lib)],
                       input=src, text=True, check=True)
        fall = ctypes.CDLL(str(lib)).fall
        I, D = ctypes.c_int, ctypes.c_double
        arr = np.ctypeslib.ndpointer(np.float64, flags='C_CONTIGUOUS')
        fall.argtypes = [I]*4+[arr]*3+[D,D,I,I,D,D,I]
        fall.restype = None
        fall(w,h,len(balls),balls.shape[1],p,balls,cache,width/(w-1),length/(h-1),0,22,56.,.074,-20)
    cache = cache[::SLOW]
    for i, state in enumerate(cache):
        print('SLIP', i+GRAB, 'x %.2f : %.2f  z %.3f : %.3f  on tile %.2f' %
              (state[...,0].min(),state[...,0].max(),state[...,2].min(),state[...,2].max(),
               (state[...,2] < .03).mean()), flush=True)
    assert np.isfinite(cache).all() and cache[...,2].min() >= .008
    assert cache[-1,...,2].max() < .4
    with open(DIR/'notice.new', 'wb') as fp:
        np.savez_compressed(fp, verts=(cache*towel.SCALE+origin).astype('f'))
    os.replace(DIR/'notice.new', DIR/'notice.npz')


def unpack(cloth, wear, stage):
    """New keys on the old topology, including its three turned-back hem rows."""
    data = np.load(DIR/'notice.npz')['verts']
    # The tiled apron has a field of 3.2 mm studs. Raise only the folds
    # touching that narrow band, feathering the edge over a single row.
    row = np.asarray(stage[1])
    y = (data @ row[:3]+row[3])/m.U
    band = np.clip((.062-abs(y+.156))/.020,0,1)
    low = np.clip((.17+m.FL*m.U-data[...,2])/.12,0,1)
    data[...,2] += .0032*m.U*band*low
    keys = []
    for f, co in enumerate(towel.make_hem(data)[1:], GRAB+1):
        k = cloth.shape_key_add(name='slip %d'%f, from_mix=False)
        k.data.foreach_set('co',co.ravel())
        keys.append(k)
    rest = cloth.data.shape_keys.key_blocks[str(towel.LAST)]
    def pose(f):
        wear(step(f))
        if f >= GRAB:
            rest.value = clamp(GRAB+1-f)
        f = min(f, GRAB+len(keys))
        for j, key in enumerate(keys, GRAB+1):
            key.value = max(0.,1-abs(f-j))
    return pose


def join_view(dur, stage):
    """Preserve the exact old lens, even its small travel during the shutter,
    for the last two exposures and the handles on J's side of the cut."""
    carry(dur, 134)
    p = stage @ (dur.matrix_basis @ PIVOT)
    eye = NEAR + Vector((.015,.045,.055))
    angle = (p-eye).to_track_quat('-Z','Y').to_matrix() @ Matrix.Rotation(.067,3,'X')
    start = angle.transposed() @ stage.to_3x3() @ dur.rotation_euler.to_matrix()
    return eye, angle, start.to_quaternion()


def film_point(x, y, depth):
    return Vector(((x-.5)*.675*depth, (.5-y)*1.2*depth, -depth))


def flight(f):
    """In the station's world axes. Time in frames, gravity straight down.
    The camera, never the root of the airborne piece, corrects the framing."""
    t = f-RELEASE
    start = NEAR + LOCK @ film_point(.705,.533,2.24)
    right = LOCK.col[0]
    forward = Vector((-right.y,right.x,0))
    velocity = -.086*right - .027*forward + Vector((0,0,.150))
    return start + velocity*t + Vector((0,0,-.5*.0154*t*t))


def framing(f):
    """Six frames locked off. Let the fruit get well left of centre before
    catching it, then let the camera overtake it and look into the water."""
    p = LOCK.transposed() @ (flight(f)-NEAR)
    if f <= CHASE:
        return p
    j = f-END
    x,y,width,_ = air(j)
    close = film_point(x,y,.62*.86*30/(20.25*width))
    if f >= END-4:
        return close
    # Follow behind the apex, then let the falling piece get ahead of us.
    # Leave room above the crown for the stalk throughout the turn.
    catch = film_point(.279+.221*ease(f,155,165), .207+.27*ease(f,155,165), 2.08)
    return p.lerp(catch,ease(f,CHASE,156.8)).lerp(close,ease(f,159,164))


def lens(S, stage, join):
    """Reverse dolly, the same cloth moves all the way out of the white.
    Dolly after the steps, lock off before the catch. Only the throw itself
    carries the camera forward and downwards towards the morning sea."""
    from take_changi import Cloud
    cloud = Cloud(S, [])
    cloud.veil(lambda t: 1-ease(t*BEAT,1.35,5.75))
    peep = np.load(DIR/'peep.npz')['verts']
    patches = peep[:,18:24,18:24].mean((1,2))
    forward = (AIM-EYE).normalized()
    warm = S.track(light('AREA', (.28,-3.16,2.76), (1.,-2.,1.32),
                         k=0, size=2.2, color=(1.,.96,.88)))
    warm.visible_glossy = False

    def aim(f):
        if f < 16:
            k = ease(f,1,16)
            patch = stage @ Vector(patches[round(step(f))-towel.FIRST]) + path(f)
            d = .19 * (2.82/.19)**k
            direction = Vector((-.06,.73,-.69)).normalized().lerp(forward,k).normalized()
            target = patch.lerp(EYE+forward*2.82, ease(f,7,16))
            eye, look = target-direction*d, target
            focus = d + ease(f,9,16)*(math.dist(EYE,FOCUS)-2.82)
            stop = 68-12*k
        elif f <= CHASE:
            creep = ease(f,43,67)
            eye, look = EYE.lerp(NEAR,creep), AIM.lerp(DOOR,creep)
            focus, stop = math.dist(eye,FOCUS.lerp(FELL,creep)), 56 + 14*creep
            if f >= RELEASE:
                focus = -framing(f).z
        else:
            follow = ease(f,CHASE,159)
            dip = ease(f,155,162)
            pan = Matrix.Rotation(.55*follow,3,'Z') @ LOCK @ Matrix.Rotation(.14*follow-.77*dip,3,'X')
            point = framing(f)
            eye = flight(f) - pan @ point
            look = eye + pan @ Vector((0,0,-3.4))
            # Once the station has passed completely behind the lens plate,
            # rebase camera and fruit together to the original blue setup.
            e,r,_ = join
            chase = ease(f,END-6,END-1)
            aim = DOOR.lerp(e + r @ Vector((0,0,-3.4)),1) + Vector((-.42,.18,-.93))*chase
            exit_eye = NEAR.lerp(e,1) + Vector((-.18,.19,-.15))*chase
            blend = ease(f,159,164)
            if f >= 164:
                eye,look = exit_eye,aim
            else:
                eye,look = eye.lerp(exit_eye,blend),look.lerp(aim,blend)
            focus = -point.z
            stop = 70-44*follow+36*chase
        c = S.cam(eye,look,30,fstop=stop,focus=focus)
        c.data.clip_start = .018
        warm.data.energy = 13*(1-ease(f,2,13))
        cloud.ride((eye,look,30), f<9)
        return c
    return aim


def spin(f):
    # The fruit tumbles through a whole turn. As the camera dives with it
    # its apparent angular velocity falls to J's nine degrees per frame.
    if f >= END-3:
        return air(f-END)[3]
    t = f-RELEASE
    run = 24.375
    theta = -39 + run*t - .5*(run-9)*max(0,t-13)**2/6
    return Matrix.Rotation(rad(-theta),3,'Z') @ Matrix.Rotation(rad(-75),3,'X')


def toss(dur, stage, c, f, join):
    """From the lift to the snap the woody tip goes into the fist. The rind
    lags as the hand changes direction. At release the rind leads the shot."""
    grip = stage @ carry(dur, min(f,120))
    camera = c.rotation_euler.to_matrix()
    palm = camera.transposed() @ (grip-c.location)
    if f <= 120:
        return palm
    pin = .86*(local_grip(dur)-PIVOT)
    if f <= 142:
        draw = m.K(f,(128,0),(136,1.045),(137,.975),(138,1))
        shift = film_point(.855,.507,2.42)
        palm = palm.lerp(shift,draw)
        roll = m.K(f,(120,0),(123,6),(127,-2),(130,2),(134,20),
                   (136,1),(137,-3),(138,0))
        R = Matrix.Rotation(rad(-roll),3,'Z') @ camera.transposed() @ stage.to_3x3() @ dur.rotation_euler.to_matrix()
        p = palm - R @ pin
    elif f < RELEASE:
        # Pressure against the pull, bottom of the arc, then a fast upswing.
        x,y,d,a = ((.85,.646,2.40,-7),(.86,.674,2.36,-29),(.801,.61,2.30,-48))[round(f)-143]
        p = film_point(x,y,d)
        R = Matrix.Rotation(rad(-a),3,'Z') @ Matrix.Rotation(rad(-75),3,'X')
        palm = p + R @ pin
    else:
        p,R = framing(f),spin(f)
        # Keep even the original rounding of the outgoing rotation.
        if f >= END-3:
            R = join[2].slerp(R.to_quaternion(),1).to_matrix()
        palm = framing(RELEASE) + spin(RELEASE) @ pin
    # Forced perspective for the miniature. Keep gravity, the centre of
    # mass and the locked-off station intact. The projected diameter recedes
    # as on a longer throw until the camera dives in behind the piece.
    scale = .86
    if RELEASE < f < END-4:
        distance = 2.24 + .071*(f-RELEASE)
        scale *= 1 + (-p.z/distance-1)*(1-ease(f,156,164))
    dur.scale = (scale,)*3
    rot = stage.to_3x3().transposed() @ camera @ R
    dur.rotation_euler = rot.to_euler()
    dur.location = stage.inverted() @ (c.location + camera @ p) - rot @ (scale*PIVOT)
    foc = c.data.dof
    foc.focus_distance += (-p.z-foc.focus_distance)*ease(f,121,129)
    return palm


def plane(name, mat, pts, faces=((0,1,2,3),), coords=(0,0,1,0,1,1,0,1)):
    me = bpy.data.meshes.new(name)
    me.from_pydata(pts, [], faces)
    uv = me.uv_layers.new()
    uv.data.foreach_set('uv', np.float32(coords))
    me.materials.append(mat)
    ob = link(bpy.data.objects.new(name,me))
    ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = ob.visible_volume_scatter = False
    return ob


def silhouette(S):
    """A shadow caster only. Coordinates in pixels relative to the grip, in
    Blender camera axes. The same transforms drive the print on the Mac."""
    if not (ART/'fist.json').is_file(): raise FileNotFoundError(f'{ART}: fist.json {{"size": [w, h], "grip": [x, y]}} and fist-mask.png are missing. The hand of the film is a private photograph; put the outline of one of your own there')
    meta = json.loads((ART/'fist.json').read_text())
    w,h = meta['size']
    cx,cy = meta['grip']
    mat = bpy.data.materials.new('Hand • shadow')
    mat.use_nodes = True
    tree = mat.node_tree
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(ART/'fist-mask.png'))
    tex.image.colorspace_settings.name = 'Non-Color'
    tex.extension = 'CLIP'
    tree.links.new(tex.outputs[0],tree.nodes['Principled BSDF'].inputs['Alpha'])
    pts = [(x-cx,cy-y,0) for x,y in ((0,h),(w,h),(w,0),(0,0))]
    ob = S.track(plane('Fingers • shadow',mat,pts))
    ob.visible_camera = False
    poses = {}

    def save():
        # Linear sub-frame sampling of the camera-parented plane is the same
        # interpolation film.make applies to its position, rotation and scale.
        frames = {}
        for f in range(-HANDLE, END+HANDLE):
            row = []
            for dt in np.linspace(-.25,.25,9):
                i = math.floor(f+dt)
                pose = poses[i]+(poses[i+1]-poses[i])*(f+dt-i)
                x,y,z,turn,s = pose
                row.append([.5-x*30/(20.25*z), .5+y*30/(36*z), turn, -s*30/(20.25*z), -z])
            frames[f] = row
        daily = Path(sys.argv[0]).name == 'daily.py'
        book = dict(frames=frames, art=meta, fps=30, beat=BEAT, handle=HANDLE,
                    step=int(os.getenv('STEP','2')) if daily else 1)
        dest = Path(OUT)/'film'/'88-towel'/'hand.json'
        if sys.argv[1:2] == ['sling']:
            dest = Path(OUT)/'film'/'sling'/'hand.json'
        elif sys.argv[1:2] == ['proof']:
            dest = Path(OUT)/'film'/'end-plates'/'hand.json'
        elif daily:
            dest = Path(OUT)/'daily'/'view'/'88-towel-hand.json'
        elif 'final' in sys.argv:
            dest = Path(OUT).parents[1]/'assets'/'v2'/'3d'/'88-towel-hand.json'
        if sys.argv[2:3] == ['test']:
            times = map(float,sys.argv[3].split(',')) if len(sys.argv)>3 else (0,3.5,(END-1)/BEAT)
            book['tests'] = {f'test-{t:.2f}.png':round(t*BEAT) for t in times}
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(f'.{os.getpid()}.tmp')
        tmp.write_text(json.dumps(book,separators=(',',':')))
        os.replace(tmp,dest)

    def at(c, grip, f):
        # The fist is downstage of the last rings of wood. No part of the
        # arm ever has to go behind the player, no foreground matte needed.
        ob.parent = c
        p = grip
        inside = ease(f,95,104)
        hover = 1-ease(f,113,GRAB)
        depth = max(.8, -p.z-.055)
        x = .5-p.x*30/(20.25*p.z) + .76*(1-inside)
        y = .5+p.y*30/(36*p.z) - .045*(1-inside) - .145*hover
        angle = -8 + 5*inside + 6*ease(f,115,120)
        angle += m.K(f,(128,0),(136,-58),(137,-53),(138,-55),
                     (142,-55),(143,-48),(144,-25),(145,13),(146,56),
                     (147,75),(148,93),(149,109),(150,121),(151,130))
        scale = .368/meta['fist_width']
        # The thumb leads the follow-through. As the wrist relaxes the
        # fingers hang over the left side and the entire wrist falls away.
        if f > RELEASE:
            dx,dy = meta['watch'][0]-cx,meta['watch'][1]-cy
            cs,sn = math.cos(rad(angle)),math.sin(rad(angle))
            wrist_x = m.K(f,(147,.57),(148,.245),(149,-.065),(150,-.35),(151,-.63))
            wrist_y = m.K(f,(147,.463),(148,.425),(149,.454),(150,.528),(151,.64))
            x = wrist_x - (cs*dx-sn*dy)*scale/depth/.675
            y = wrist_y - (sn*dx+cs*dy)*scale/depth/1.2
        ob.location = ((x-.5)*20.25*depth/30, (.5-y)*36*depth/30, -depth)
        ob.rotation_euler = (0,0,rad(-angle))
        ob.scale = (scale,)*3
        ob.hide_render = f < 95 or f >= 157
        poses[round(f)] = np.array([*ob.location, angle, scale])
        if round(f) == END+HANDLE:
            save()
    return at


def blossom(dur):
    """Keep the original closed, rounded skin, star and thorns. The part that
    rested against the enamel is a paler circle in the rind itself, so the
    relief and all the deformation of the surrounding skin continue through it.
    Shared by the station and J."""
    skin = m.parts(dur)['body'].data
    tint = skin.color_attributes['Pigment'].data
    for v in skin.vertices:
        x,y,z = v.co
        if z > -.281:
            continue
        r = math.hypot(x-.028, y+.004)
        u = .79*(1-ease(r,.043,.058))
        if u:
            light = .90+.10*math.cos(120*r)
            col = tint[v.index]
            col.color = (*Vector(col.color[:3]).lerp(Vector((.68,.45,.135))*light,u),1.)


def blue(S, dur):
    """The view behind the player as we pass the last lamp. Stretched caustics
    radiate from just behind the fruit and resolve into J's clear blue."""
    from fx.sky import negative
    blossom(dur)
    mat = bpy.data.materials.new('First light on the sea')
    mat.use_nodes = True
    tree = mat.node_tree
    add, wire = tree.nodes.new, tree.links.new
    mix = add('ShaderNodeMixShader')
    wire(add('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
    em = add('ShaderNodeEmission')
    wire(em.outputs[0],mix.inputs[2])
    wire(mix.outputs[0],tree.nodes['Material Output'].inputs[0])
    base = add('ShaderNodeRGB').outputs[0]
    # Sample broad and fine ripples along direction, with a little radial
    # drift, to get streaks without a pinwheel at the centre of the lens.
    def vec(op, a, b=None):
        v = add('ShaderNodeVectorMath')
        v.operation = op
        wire(a,v.inputs[0])
        if b is not None:
            if isinstance(b,tuple):
                v.inputs[1].default_value = b
            else:
                wire(b,v.inputs[1])
        return v.outputs[0]
    q = vec('SUBTRACT',add('ShaderNodeTexCoord').outputs['UV'],(.5,.522,0.))
    v = vec('ADD',vec('NORMALIZE',vec('ADD',q,(0.,0.,.044))),vec('MULTIPLY',q,(.92,.92,.92)))
    noise = add('ShaderNodeTexNoise')
    wire(v,noise.inputs['Vector'])
    noise.inputs['Scale'].default_value = 13
    noise.inputs['Detail'].default_value = 3
    val = add('ShaderNodeMath')
    val.operation = 'MULTIPLY_ADD'
    wire(noise.outputs[0],val.inputs[0])
    shade = add('ShaderNodeVectorMath')
    shade.operation = 'SCALE'
    wire(base,shade.inputs[0])
    wire(val.outputs[0],shade.inputs['Scale'])
    wire(shade.outputs[0],em.inputs[0])
    # The low rays in the dive meet the nearest floor tiles before a flat
    # screen. Fold only the bottom margin towards the lens, below the fruit.
    # Unfold on the blue, back to the exact planar UVs and distance used by J.
    points = [(x,y,0) for y in (-3,-.61,4) for x in (-4,4)]
    faces = [(0,1,3,2),(2,3,5,4)]
    coords = [(points[i][k]+4)/8 for face in faces for i in face for k in (0,1)]
    sea = S.track(plane('Horizon',mat,points,faces,coords))
    sea.shape_key_add(name='Flat')
    bend = sea.shape_key_add(name='Near platform',from_mix=False)
    for i in (0,1):
        x,y,_ = points[i]
        bend.data[i].co = (.48*x,.48*y,2.57*.52)
    sea.visible_shadow = False
    def live(t):
        f = BEAT*t
        # Lift the colour and dissolve the station together. A linear ramp
        # in display space avoids a dark frame behind the falling fruit.
        u = clamp((f-154)/8)
        a = min(1.,u*1.6)
        col = np.array([43,97,127])*(1-u) + np.array([30,170,205])*u
        base.default_value = (*negative(np.float32([col/255]))[0],1.)
        mix.inputs[0].default_value = a
        val.inputs[1].default_value = .77-.57*u
        val.inputs[2].default_value = 1-.5*val.inputs[1].default_value
        motion = ease(f,0,4)*(1-ease(f,11,15))
        scene = bpy.context.scene
        scene.render.motion_blur_shutter = .5-.31*motion
    S.live(live)
    targets = bpy.data.collections.new('Fruit in flight')
    for o in dur.children_recursive:
        if o.type == 'MESH':
            targets.objects.link(o)
    lamps = []
    for p, size, col, power in [((-.94,1.44,-.65),1.36,(1.,.88,.63),76),
                                 ((1.3,.20,-1.5),1.6,(.60,.84,1.),19),
                                 ((-.3,1.6,-3.4),1.2,(.52,.86,1.),54)]:
        ob = S.track(light('AREA',p,(0,0,-2.25),size=size,color=col,k=0))
        ob.light_linking.receiver_collection = targets
        ob.visible_glossy = False
        lamps.append((ob,power))
    def at(c, f):
        sea.parent = c
        # Slip in between the fruit and the near tiles. The plane retreats
        # as the piece recedes so even the last handle clears it.
        sea.location = (0,0,-2.57-1.05*ease(f,END-4,END+3))
        bend.value = 1-ease(f,159,162)
        sea.hide_render = f < 154
        for ob,power in lamps:
            ob.parent = c
            ob.data.energy = power*(.50*ease(f,116,120) + .5*ease(f,153,161))
    return at


def add(S, dur, cloth, stage, wear, sneak):
    track = S.track(stage)
    stage = stage.matrix_basis.copy()
    dress = unpack(cloth,wear,stage)
    set_lamps = [(S.track(o),o.data.energy) for o in bpy.context.scene.objects if o.type == 'LIGHT']
    disc, foot = leave_foot(dur)
    # The foot remains in the station light even as the fruit clears it.
    target = bpy.data.collections.new('Empty enamel')
    target.objects.link(disc)
    glint = S.track(light('AREA',W(.74,-.42,.86),W(.505,-.194),size=.94,k=0,color=(1.,.82,.57)))
    glint.light_linking.receiver_collection = target
    glint.visible_glossy = False
    join = join_view(dur,stage)
    from fx import platform_display
    display = platform_display.hang(S, NEAR, DOOR)
    # Stretch only the illuminated hold of the existing station display.
    sign_clock = lambda f: min(f,132)+max(0,f-155)
    relay = S.lives.pop()
    S.live(lambda t: relay(sign_clock(t*BEAT)/BEAT))
    # Once the whip fills with blue the camera looks down through the apron.
    # Clear the whole set, including the floor, before it could cut the sea.
    fruit = set(dur.children_recursive)
    station = [o for o in bpy.context.scene.objects if o.type == 'MESH'
               and o not in fruit and not o.hide_render and not o.hide_viewport]
    S.track(*station)
    shutter = silhouette(S)
    aim = lens(S,stage,join)
    sky = blue(S,dur)

    def at(t):
        f = t*BEAT
        track.location = stage.translation + path(f)
        c = aim(f)
        dress(f)
        if f < 68:
            sneak(dur, step(f))
            pin = stage @ (dur.matrix_basis @ local_grip(dur)) + path(f)
            grip = c.rotation_euler.to_matrix().transposed() @ (pin-c.location)
        else:
            grip = toss(dur,stage,c,f,join)
        foot(f)
        glint.data.energy = 13*ease(f,116,120)*(1-ease(f,153,158))
        shutter(c,grip,f)
        sky(c,f)
        display(sign_clock(f))
        for ob in station:
            ob.hide_render = f >= 159
        for o,power in set_lamps:
            o.data.energy = power*(1-ease(f,154,159))
    return at


def sling():
    """Full cadence with motion blur, final five beats, no final files."""
    S,cfg,_ = film.make('88-towel')
    film.setup(cfg,(288,512),int(os.getenv('SPP','10')))
    dst = Path(OUT)/'film'/'sling'
    first = int(sys.argv[2]) if len(sys.argv)>2 else END-70
    with film.gpu():
        for f in dict.fromkeys([f for f in range(136,166) if f>=first]+list(range(first,END))):
            film.draw(S,f,str(dst/f'{f:04d}.png'))


def proof():
    """python -m fx.hand proof [first]   Full-cadence test plates only.
    With a first frame, renew just the tail using the same cloth cache.
    Add 'join' to check the actual incoming shot on the same lane."""
    import time
    start_at = int(sys.argv[2]) if len(sys.argv)>2 and sys.argv[2].isdigit() else 0
    if not (DIR/'notice.npz').exists():
        slip()
    S,cfg,_ = film.make('88-towel')
    film.setup(cfg,(480,854),int(os.getenv('SPP','24')))
    dst = Path(OUT)/'film'/'end-plates'
    dst.mkdir(exist_ok=True)
    durations = [0.]*END
    if start_at:
        durations[:start_at] = json.loads((dst/'time.json').read_text())[:start_at]
    # Expose the key poses first so the timing can be judged while the
    # machine works through the in-betweens.
    keys = [67,68,115,117,120,125,131,138,*range(143,168)]
    with film.gpu():
        for f in dict.fromkeys([f for f in keys if f >= start_at]+list(range(start_at,END))):
            start = time.perf_counter()
            film.draw(S,f,str(dst/f'{f:04d}.png'))
            durations[f] = time.perf_counter()-start
        for f in range(END,END+HANDLE):
            film.draw(S,f,str(dst/f'{f:04d}.png'))
        # A/B the shadow on a still. This file is never included in the movie.
        caster = bpy.data.objects['Fingers • shadow']
        caster.visible_shadow = False
        film.draw(S,GRAB,str(dst/'shadow-off.png'))
    print('MEAN %.3fs MEDIAN %.3fs' % (np.mean(durations),np.median(durations)),flush=True)
    (dst/'time.json').write_text(json.dumps(durations))
    if 'join' in sys.argv[2:]:
        join()


def join():
    """Render the actual incoming exposures for the cut check without writing
    to the other artist's review folder or to either take's final frames."""
    S,cfg,_ = film.make('J')
    film.setup(cfg,(480,854),int(os.getenv('SPP','24')))
    dst = Path(OUT)/'film'/'end-plates'
    dst.mkdir(exist_ok=True)
    with film.gpu():
        for f in range(-1,7):
            film.draw(S,f,str(dst/f'J{f:02d}.png'))


def underside():
    """Inspect the uncovered blossom end in isolation under the flight lamps."""
    film.reset()
    S = film.Stage(dict(blur=0,still=True,alpha=False))
    dur = S.piece('durian',base=False)
    m.fruit(dur,0,0,z=0)
    c = S.cam((.12,-.39,-1.96),.86*PIVOT,115)
    blue(S,dur)(c,END)
    film.setup(S.cfg,(640,640),26)
    with film.gpu():
        film.draw(S,END,str(Path(OUT)/'film'/'end-underside.png'))


if __name__ == '__main__':
    {'slip':slip,'proof':proof,'join':join,'underside':underside,'sling':sling}[sys.argv[1]]()
