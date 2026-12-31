"""Musang King | the third commuter. Front -Y; the pivot on the board is z=0.

durian() uses the shared pieces.token() base. pose(root, action, phase) owns
the moving parts and the rigid base. The board controls the root. Call fruit()
for unrigged produce, poses_sheet() or beats_sheet() in fresh
Blender sessions for the two extra studio plates.

Reference study, refs/durian + the Balestier stall in an own photograph
* D197 — a short oval, fuller below the shoulders, one cheek larger than the other.
* Five unequal chambers, divided by grooves that wander up the fruit.
* Profile — dense, interlocking broad pyramids. Their ridges catch more light than their faces.
* The big thorns grow round the middle. At the neck they bunch up and turn towards the stalk.
* Stalk — a bare, flared socket and a stub of wood with a pale, oblique cut.
* Star & seam — blunt ochre star at the blossom end. The radial arms lead into the five clefts.
* New green in the troughs, warmer olive sides, bruised honey-brown tips.
"""
from math import cos, sin, pi, exp, radians
from random import Random

from mathutils import Euler, Vector
from kit import TAU, group, lin, mat, loft, mesh, subsurf

if __package__:
    from .pieces import token, PLINTH
else:
    from pieces import token, PLINTH

STEP = TAU / 5
WIDTH = .254
HEIGHT = .308
NECK = Vector((-.028, .004, HEIGHT - .010))


def _point(u, v):
    """One turn in u per valve, v from blossom (-pi/2) to stalk (+pi/2)."""
    h, r = sin(v), cos(v)
    a = STEP * u + .39*h + .095 + .043*sin(3*v + 2*STEP*u)
    lobe = cos(TAU*u)
    f = 1 + r*(.039*lobe - .036*((1-lobe)*.5)**6 + .046*sin(2*a + 1.25*h) + .022*cos(a+4*v))
    radius = WIDTH * r * (1 - .11*h + .123*h*h) * f
    return Vector((radius*sin(a) - .028*h + .012*(1-h*h)*sin(3*v), -radius*cos(a)*.965 + .004*h,
                   HEIGHT*h - .010*exp(-((pi/2-v)/.19)**2)))


def _rows(rnd):
    """Two adjacent rows share a zigzag edge. Alternate the number of
    notches so that the points lie on slanting ranks, cropped at each seam."""
    counts = [2, 3, 4, 3, 4, 5, 4, 5, 4, 5, 4, 3, 4, 3, 2]
    fences = []
    for j in range(len(counts)+1):
        x = (j / len(counts) - .5)*pi
        v = .853*x + .066*sin(2*x)
        knots = [(-.477, v, 0), (.477, v, 0)]
        for neighbor, sign in [(j-1, -1), (j, 1)]:
            if 0 <= neighbor < len(counts):
                n = counts[neighbor]
                for k in range(1, n):
                    knots.append((.954*(k/n - .5) + rnd.uniform(-.012, .012),
                                  v + sign*rnd.uniform(.024, .042), sign))
        fences.append(sorted(knots))
    for j, count in enumerate(counts):
        a, b = fences[j:j+2]
        left, right = 0, 0
        for _ in range(count):
            i = next(i for i in range(left+1, len(a)) if a[i][2] >= 0)
            k = next(k for k in range(right+1, len(b)) if b[k][2] <= 0)
            yield [(u, v) for u, v, _ in a[left:i+1] + b[right:k+1][::-1]]
            left, right = i, k


def _colors(u, v, a, paint):
    """Overlapping grades of citron to olive follow the spiral shoulders.
    A tiny amber end softens each thorn without drawing a stripe around it."""
    sun = .44 + .23*sin(4*a+3*v+.6) + .13*sin(2*a-3*v) + paint.uniform(-.21, .21)
    leaf = Vector(lin('658433')).lerp(Vector(lin('AFC54A')), sun)
    leaf = leaf.lerp(Vector(lin('EABF48')), .24*abs(sin(v)) + .15*(2*u)**2)
    tip = Vector(lin('825123')).lerp(Vector(lin('C99E38')), paint.random())
    edge = Vector(lin('D6C448'))
    return (leaf*.50, leaf*.72, leaf*.94, leaf.lerp(edge, .18), leaf.lerp(edge, .35),
            leaf.lerp(edge, .46).lerp(tip,.24), leaf.lerp(tip,.69), tip*.84)


def _core():
    rind = _pigment('valleys', '#858F35', rough=.68, spec=.28, ao=.36,
                    ao_dist=.028, bump=.073, bump_scale=180)
    rings, colors = [], []
    for j in range(97):
        v = pi*(j/96-.5)*.999
        ring = []
        for i in range(200):
            u = i/40
            ridge = ((1-cos(TAU*u))*.5)**6
            ring.append(_point(u,v))
            g = Vector(lin('7C8D32')).lerp(Vector(lin('908837')), ridge)
            # The five arms of the basal scar fade into the grooves.
            star = max(0, min(1, 6*(.27 + .36*ridge - (v+pi/2))))
            colors.append(g.lerp(Vector(lin('9A6731')), star))
        rings.append(ring)
    return _tint(loft(rings, rind, sm=180, name='Durian • body'), colors)


def _flex(obj, relief=None):
    """Make a length and girth pair. Move the thorn foot with the skin,
    fade out the strain along its axis, keep the rounded cap the same size."""
    obj.shape_key_add(name='Basis')
    for label, mask in [('Length', (0,0,1)), ('Girth', (1,1,0))]:
        key = obj.shape_key_add(name=label, from_mix=False)
        key.slider_min, key.slider_max = -.52, .4
        values = []
        for i, p in enumerate(obj.data.vertices):
            moved = relief[i] if relief else p.co
            values.extend(p.co[k]+mask[k]*moved[k] for k in range(3))
        key.data.foreach_set('co', values)
        key.value = 0.


def _scale(body, spikes, stretch):
    wide = stretch**-.43
    for part in (body, spikes):
        keys = part.data.shape_keys.key_blocks
        keys['Length'].value = stretch-1
        keys['Girth'].value = wide-1
    return wide


def _body(actor=True):
    skin = _core()
    rind = _pigment('rind', '#9AAA46', rough=.48, coat=.16, coat_rough=.31,
                    ao=.35, ao_dist=.035, bump=.084, bump_scale=183, sss=.038)
    paint = Random(742)
    rnd = Random(1209)
    colors, relief, feet = [], [], []
    points, faces = [], []
    for lobe in range(5):
        for patch in _rows(rnd):
            n = len(patch)
            u = sum(a for a, v in patch)/n
            v = sum(b for a, b in patch)/n
            root = _point(lobe+u, v)
            a = (lobe+u)*STEP + .39*sin(v) + .095
            rake = v - .16*sin(2*v) + .08
            axis = Vector((sin(a)*cos(rake), -cos(a)*cos(rake), sin(rake)))
            axis.x += rnd.uniform(-.17, .17)
            axis.y += rnd.uniform(-.17, .17)
            axis.z += rnd.uniform(-.16, .16)
            height = (.023+.041*cos(v)**1.45) * rnd.uniform(.82, 1.18)
            delta = [_point(lobe+a, b)-root for a, b in patch]
            start = len(points)
            pigment = _colors(u,v,a,paint)
            tip = axis.normalized()*height
            feet.extend((*root,*tip))
            m = n*2
            for k, (width, h, corner) in enumerate([
                    (1.02, -.31, .13), (1.13, -.025, .10), (1.01, .12, .09),
                    (.62, .45, .095), (.36, .695, .135), (.225, .88, .16),
                    (.161, .96, .22), (.055, 1, .31)]):
                for i, p in enumerate(delta):
                    for neighbor in (delta[i-1], delta[(i+1)%n]):
                        offset = p.lerp(neighbor, corner)*width
                        points.append(root + tip*h + offset)
                        colors.append(pigment[k])
                        relief.append(root + offset*(1-max(h,0)**2) + tip*h*.18)
                if k:
                    for i in range(m):
                        a = start + (k-1)*m + i
                        b = start + (k-1)*m + (i+1)%m
                        faces.append((a, b, b+m, a+m))
            faces.extend((tuple(reversed(range(start, start+m))),
                          tuple(range(len(points)-m, len(points)))))
    # The stall uses the same cage, one fewer subdivision, no animation data.
    spikes = subsurf(mesh('Durian • thorns', points, faces, rind, sm=0), 2 if actor else 1)
    _tint(spikes, colors)
    spikes.parent = skin
    spikes['piece_part'] = 'thorns'
    skin['piece_part'] = 'body'
    skin['support'] = feet
    if actor:
        _flex(spikes, relief)
        _flex(skin)
    return skin


def _pigment(name, color, **params):
    """Feed the kit's AO, sheen and bump recipe with interpolated local colour."""
    m = mat('D197 | ' + name, color, **params)
    graph = m.node_tree
    if not graph.nodes.get('Rind pigment'):
        swatch = graph.nodes.new('ShaderNodeVertexColor')
        swatch.name = 'Rind pigment'
        swatch.layer_name = 'Pigment'
        rgb = next(n for n in graph.nodes if n.type == 'RGB')
        # The same micro-grain that breaks the highlight lifts the high spots.
        noise = next(n for n in graph.nodes if n.type == 'TEX_NOISE')
        grain = graph.nodes.new('ShaderNodeMapRange')
        grain.inputs[3].default_value = .66
        grain.inputs[4].default_value = 1.34
        graph.links.new(noise.outputs[0], grain.inputs[0])
        tint = graph.nodes.new('ShaderNodeVectorMath')
        tint.operation = 'SCALE'
        graph.links.new(swatch.outputs[0], tint.inputs[0])
        graph.links.new(grain.outputs[0], tint.inputs['Scale'])
        for wire in list(rgb.outputs[0].links):
            graph.links.new(tint.outputs[0], wire.to_socket)
    return m


def _tint(obj, colors):
    attr = obj.data.color_attributes.new(name='Pigment', type='FLOAT_COLOR', domain='POINT')
    attr.data.foreach_set('color', [v for c in colors for v in (*c, 1.)])
    return obj


def _stem():
    wood = _pigment('stalk', '#90542D', rough=.53, bump=.095, bump_scale=142,
                    coat=.09, coat_rough=.31, ao=.4, ao_dist=.025)
    # Soft woody knuckle at the base, a waist, then the lighter chipped end-grain.
    profile = [
        (-.029,.038,'6F4932'), (-.009,.053,'855432'), (.004,.054,'72442B'),
        (.013,.051,'AC7540'), (.019,.041,'B17B45'), (.024,.038,'704221'),
        (.029,.038,'81512B'), (.035,.040,'B78045'), (.043,.039,'9E6335'),
        (.063,.034,'985830'), (.097,.031,'91512E'), (.128,.033,'A5673C'),
        (.142,.036,'A96F40'), (.149,.038,'955730'), (.153,.037,'774429'),
        (.155,.034,'7C4728'), (.156,.031,'D9A667'), (.156,.028,'F0CC86'),
        (.155,.023,'DEAA65'), (.155,.021,'C78B4E'), (.155,.019,'E9B873'),
        (.155,.009,'E4B16D'), (.155,.005,'C38D4D'), (.155,.001,'BA8747')]
    rings, colors = [], []
    for z, r, hexcolor in profile:
        band = []
        t = max(z/.155, 0)
        for i in range(80):
            a = i*TAU/80
            fluting = .030*cos(6*a+t) + .014*cos(13*a-2*t) + .010*sin(23*a+t)
            ray = r*(1+fluting)
            band.append((.080*t**2.1 + ray*cos(a), -.013*t*t + ray*sin(a),
                         z - ray*(.72*cos(a)+.36*sin(a))*t**1.5))
            colors.append(Vector(lin(hexcolor))*(1+4*fluting*(r/.05)))
        rings.append(band)
    return subsurf(_tint(loft(rings, wood, sm=180, name='Durian • stalk'), colors), 1)


def _seat(body, wide=1, tall=1):
    """Support plane under the deformed fruit. Only the tips need testing."""
    down = body.rotation_euler.to_matrix().transposed() @ Vector((0,0,-1))
    dx, dy, dz = down
    support = body['support']
    h = HEIGHT*abs(dz)*tall
    for i in range(0,len(support),6):
        x,y,z,tx,ty,tz = support[i:i+6]
        depth = dx*(x*wide + tx*(.82+.18*wide)) + dy*(y*wide + ty*(.82+.18*wide))
        h = max(h, depth + dz*(z*tall + tz*(.82+.18*tall)))
    return h - .00025


def _make(pivot, actor):
    body = _body(actor)
    body.parent = pivot
    body.location.z = _seat(body)
    if not actor:
        del body['support']
    stem = _stem()
    stem['piece_part'] = 'stem'
    stem.parent = body
    stem.location = NECK
    return body


def durian():
    """A wordless player. The same removable brass base as the shoe and bag."""
    root, pivot = token('durian')
    _make(pivot, True)
    return pose(root, 'stand', 0.)


def fruit():
    """Unrigged produce for the stall, no plinth. Scale and place the root."""
    root = group([], 'Musang King')
    _make(root, False)
    return root


def _ease(a, b, t):
    x = min(1., max(0., (t-a)/(b-a)))
    return x*x*(3-2*x)


def _beat(a, b, c, t):
    return _ease(a,b,t) * (1-_ease(b,c,t))


def pose(root, name='stand', t=0.):
    """Seekable, t=0..1 per beat. The caller owns the root transform.
    Stand and run loop. Tiptoe takes a small step to the right. Put the
    edge of a door at root-local x=0 for peek. No camera or frame handlers.
    """
    parts = {o.get('piece_part'):o for o in root.children_recursive}
    body, stem = parts['body'], parts['stem']
    if name not in ('stand','run'):
        t = max(0., min(1., t))
    p = TAU*t
    tall = 1.
    x = y = jump = pitch = lean = twist = nod = flick = 0.
    step = bank = 0.
    if name == 'stand':
        tall = 1 + .011*sin(p)
        lean = 2*sin(p)
        flick = 4*sin(p) - 2*sin(2*p)
        nod = 3*sin(p)
    elif name == 'hop':
        load = _beat(0,.13,.24,t)
        land = _beat(.74,.83,.97,t)
        flight = min(1.,max(0.,(t-.19)/.59))
        jump = .247*4*flight*(1-flight)
        bank = -6*sin(pi*flight)**2
        tall += -.20*load + .15*_beat(.17,.26,.54,t) + .10*_beat(.55,.74,.81,t) - .26*land
        lean = -11*sin(pi*flight)
        nod = 19*load - 26*sin(TAU*flight) + 22*land
        flick = -25*_beat(.18,.35,.73,t) + 16*land
    elif name == 'tiptoe':
        # Test the floor, freeze with one side raised, then steal two inches.
        edge = _ease(.075,.29,t) - _ease(.57,.83,t)
        tuck = _beat(.65,.852,1,t)
        probe = _beat(0,.112,.26,t)
        x = .025*edge - .023*probe
        step = .044*_ease(.18,.34,t) + .068*_ease(.52,.8,t)
        bank = 13*edge - 3*probe
        jump = .31*abs(sin(radians(bank)))
        lean = 15*edge - 6*tuck - 6*probe
        tall += .045*edge - .091*tuck - .046*probe
        pitch = 6*edge
        flick = -61*_beat(.04,.37,.79,t) + 9*tuck
        nod = 10*sin(4*p)*edge
    elif name == 'run':
        stride = sin(p)
        jump = .075*stride**2
        bank = 5*stride**3
        tall += .03 - .123*cos(2*p)
        pitch = 62 + 3*cos(2*p)
        lean = 10*stride
        twist = -12*cos(p)
        nod = -26 - 12*sin(2*p)
        flick = -26 + 9*cos(p)
    elif name == 'blocked':
        approach = 1 - _ease(.09,.22,t)
        hit = _beat(.085,.205,.355,t)
        rebound = _beat(.23,.38,.56,t)
        fall = _beat(.47,.58,.74,t)
        rattle = _beat(.36,.55,.93,t)*sin(7*p)
        y = -.125*_ease(0,.15,t) + .192*_ease(.18,.48,t)
        jump = .082*_beat(.27,.412,.55,t)
        tall += -.423*hit + .188*rebound - .135*fall + .012*rattle
        pitch = 26*approach - 28*rebound + 7*fall
        lean = -6*hit + 3*rattle
        nod = -16*approach + 6*hit - 28*rebound + 14*fall
        flick = 33*hit - 32*rebound + 12*rattle + 14*_ease(.63,.9,t)
    elif name == 'sit':
        # Sink, list, and flop onto the left cheek. Once sideways, length
        # runs across the board. Relaxing the girth makes the fruit sag.
        sag = _beat(0,.23,.47,t)
        slump = _ease(.17,.61,t)
        sigh = _beat(.46,.63,.80,t)
        lean = -81*slump - 12*sigh + 4*_beat(.64,.79,.94,t)
        x = -.032*slump
        tall += -.165*sag + .081*slump + .125*sigh
        flick = -55*_ease(.34,.73,t) + 13*_beat(.68,.82,.96,t)
        nod = 13*slump + 11*sag
    elif name == 'peek':
        # The stalk appears a fraction of a beat before the body follows.
        look = _ease(.04,.48,t) - .19*_ease(.55,.73,t) + .16*_ease(.76,1,t)
        step = -.426 + .43*look
        lean = 34*look + 37*_beat(.01,.18,.415,t) - 8*_ease(.59,.83,t)
        flick = 14*_beat(0,.185,.41,t) - 28*_ease(.5,.76,t)
        twist = -14*look
        tall += .045*look
    else:
        raise ValueError('Unknown durian action: ' + name)

    wide = _scale(body, parts['thorns'], tall)
    body.rotation_euler = tuple(map(radians, (pitch,lean,twist)))
    body.location = (x, 0, _seat(body,wide,tall))
    # Ride the rigid foot in flight. In tiptoe the brass rim is the fulcrum.
    # The action pivot rides the top face, even when the base banks.
    foot, pivot = parts['base'], parts['action']
    rot = Euler((0,radians(bank),0))
    foot.rotation_euler = pivot.rotation_euler = rot
    foot.location = (step,y,jump)
    pivot.location = foot.location + rot.to_matrix() @ Vector((0,0,PLINTH))
    stem.location = (NECK.x*wide, NECK.y*wide, NECK.z*tall)
    stem.rotation_euler = (radians(nod), radians(flick), 0)
    return root


def build():
    root = durian()
    return [root, *root.children_recursive]


REVIEW = dict(views=((0, 9), (90, 16), (180, 15), (-35, 42)),
              close=[(-12, 18, .33, (.48,.14,.51)), (123, 33, .37, (.53,.49,.866))],
              res=(864, 864), samples=40)


POSES = (
    # Action, phase in its beat, angle towards the camera
    ('stand', 0., 0.), ('hop', .418, -13.), ('tiptoe', .35, -4.),
    ('run', .255, 82.), ('blocked', .205, 7.), ('sit', .642, -7.), ('peek', .51, 0.),
)


def _cast(n):
    """Copy the cage for independent shape keys. Brass and wood stay linked."""
    import kit
    first = durian()
    yield first
    for _ in range(n-1):
        clones = {}
        for src in (first, *first.children_recursive):
            dst = kit.link(src.copy())
            if src.get('piece_part') in ('thorns','body'):
                dst.data = src.data.copy()
            clones[src] = dst
        for src, dst in clones.items():
            if src.parent:
                dst.parent = clones[src.parent]
        yield clones[first]


def _plate(name, width, height, target, elevation, pixels, samples, rows=1):
    import os
    from PIL import Image
    import kit
    kit.studio(width/4)
    cam = kit.camera((0, -8., target+8.*sin(radians(elevation))), (0,0,target))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = width
    path = os.path.join(kit.OUT, 'durian-'+name)
    kit.shot(path+'.png', res=(pixels,round(pixels*height/width)), samples=samples)
    shot = Image.open(path+'.png').convert('RGB')
    if rows > 1:
        w, h = shot.width//rows, shot.height
        sheet = Image.new('RGB',(w, h*rows))
        for i in range(rows):
            sheet.paste(shot.crop((w*i,0,w*(i+1),h)),(0,i*h))
        shot = sheet
    shot.save(path+'.jpg', quality=96, subsampling=0)


def poses_sheet(pixels=3500, samples=32):
    """From a fresh kit scene, render a single orthographic line-up."""
    import kit
    kit.reset()
    # Extra space on the left of the sprawling stem, less under the hop.
    centers = (-2.79, -1.94, -1.15, -.156, .80, 1.927, 2.86)
    for i, piece in enumerate(_cast(len(POSES))):
        action, phase, az = POSES[i]
        pose(piece, action, phase)
        piece.location.x = x = centers[i]
        piece.rotation_euler.z = radians(az)
        # These panels show the edge of the train door in this proof only.
        if action == 'peek':
            kit.box((.438,.06,.98), (x-.219,-.396,0), kit.paint('ivory'), r=.025, seg=8)
            kit.box((.029,.052,.962), (x-.006,-.392,0), kit.paint('slate'), r=.012, seg=6)
            kit.box((.350,.03,.394), (x-.226,-.423,.533), kit.paint('slate'), r=.014, seg=8)
            kit.box((.326,.016,.369), (x-.226,-.433,.546), kit.glass('window'), r=.008, seg=8)
            kit.box((.421,.003,.046), (x-.221,-.427,.431), kit.paint('jade'),r=.0014)
            kit.box((.421,.003,.009), (x-.221,-.427,.413), kit.paint('jade'),r=.0014)
    _plate('poses', 6.55,1.42,.55,10,pixels,samples)


def beats_sheet(pixels=1800, samples=24):
    """Contact sheet. Each row reads from left to right, with extra samples
    around impact. Only the studio proof uses the lighter subdivision."""
    import kit
    beats = [('tiptoe', -6, (.00,.108,.24,.41,.69,.88)),
             ('blocked', 37, (.06,.205,.31,.409,.573,.88)),
             ('sit', -8, (.0,.23,.39,.52,.643,1.))]
    frames = [(action,t,az) for action, az, phases in beats for t in phases]
    kit.reset()
    for i, piece in enumerate(_cast(len(frames))):
        action, phase, az = frames[i]
        pose(piece, action, phase)
        piece.location.x = 1.03*(i-(len(frames)-1)/2)
        piece.rotation_euler.z = radians(az)
        for part in piece.children_recursive:
            if part.get('piece_part') == 'thorns':
                part.modifiers[0].render_levels = part.modifiers[0].levels = 1
    _plate('beats', 1.03*len(frames),1.245,.50,10,pixels*len(beats),samples,rows=len(beats))

