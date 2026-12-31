"""A one-unit cast die, centred on the origin. +Z is the result.
"""
from math import pi, cos, sin, tau
import numpy as np
from kit import at, bpy, link, mat, rgba

R = .5
PIP = {
    1: [(0, 0)],
    2: [(-1, 1), (1, -1)],
    3: [(-1, 1), (0, 0), (1, -1)],
    4: [(-1, 1), (1, 1), (-1, -1), (1, -1)],
    5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)],
    6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]
}
# +Z, -Y, +X, -X, +Y, -Z. Right-angle rotations of the same master.
FACES = {
    1: (1, 5, 3, 4, 2, 6),
    2: (2, 1, 3, 4, 6, 5),
    3: (3, 2, 1, 6, 5, 4),
    4: (4, 2, 6, 1, 5, 3),
    5: (5, 6, 3, 4, 1, 2),
    6: (6, 2, 3, 4, 5, 1),
    42: (42, 2, 3, 4, 5, 1),
}
# Local tangent frames, exactly axis aligned so adjacent faces weld.
SIDES = (lambda x,y,z: (x,y,z), lambda x,y,z: (x,-z,y),
         lambda x,y,z: (z,x,y), lambda x,y,z: (-z,-x,y),
         lambda x,y,z: (x,z,-y), lambda x,y,z: (x,-y,-z))


def _resin():
    red = mat('die-red', '#B20C11', rough=.13, spec=.31, ior=1.49,
              coat=1., coat_rough=.047, sss=.54, sss_tint=(1., .13, .065), ao=0)
    nodes, links = red.node_tree.nodes, red.node_tree.links
    if 'Optical path' in nodes:
        return red
    b = nodes['Principled BSDF']
    b.subsurface_method = 'BURLEY'
    b.inputs['Subsurface Scale'].default_value = .029
    b.inputs['Coat IOR'].default_value = 1.49
    def node(kind, x, y):
        n = nodes.new('ShaderNode' + kind)
        n.location = (x, y)
        return n
    # Shorter paths through the rolled rim retain more of the warm light.
    # Pre-tint the bulk so even a broad, backlit face stays opaque enough
    # to hide the spots behind it.
    tc = node('TexCoord', -1150, 250)
    # Fourth power follows the softened square of a face.
    square = node('VectorMath', -930, 365)
    square.operation = 'MULTIPLY'
    length = node('VectorMath', -740, 365)
    length.operation = 'DOT_PRODUCT'
    for i in range(2):
        links.new(tc.outputs['Object'], square.inputs[i])
        links.new(square.outputs[0], length.inputs[i])
    ramp = node('ValToRGB', -575, 360)
    ramp.name = 'Optical path'
    cr = ramp.color_ramp
    cr.interpolation = 'EASE'
    cr.elements.remove(cr.elements[1])
    cr.elements[0].position = .0625
    cr.elements[0].color = rgba('#94030C')
    for r, c in ((.079,'#B80910'), (.092,'#D90E0B'), (.117,'#F1240C')):
        cr.elements.new(r).color = rgba(c)
    links.new(length.outputs['Value'], ramp.inputs[0])
    links.new(ramp.outputs[0], b.inputs['Base Color'])
    # Fine polishing passes affect only the width of grazing reflections.
    grain = node('VectorMath', -910, -15)
    grain.operation = 'MULTIPLY'
    grain.inputs[1].default_value = (9., 190., 172.)
    links.new(tc.outputs['Object'], grain.inputs[0])
    noise = node('TexNoise', -700, -5)
    noise.inputs['Scale'].default_value = 1.
    noise.inputs['Detail'].default_value = 1.
    links.new(grain.outputs[0], noise.inputs['Vector'])
    polish = node('MapRange', -480, -15)
    for inp, v in zip(list(polish.inputs)[1:5], (.625, .786, 0., .175)):
        inp.default_value = v
    links.new(noise.outputs[0], polish.inputs[0])
    grazing = node('LayerWeight', -430, -340)
    rim = node('Math', -220, -55)
    rim.operation = 'MULTIPLY_ADD'
    links.new(grazing.outputs['Facing'], rim.inputs[0])
    links.new(polish.outputs[0], rim.inputs[1])
    rim.inputs[2].default_value = .045
    links.new(rim.outputs[0], b.inputs['Coat Roughness'])
    # The small transmitted component is strongest in the turned edge.
    edge = node('MapRange', -495, 640)
    edge.interpolation_type = 'SMOOTHSTEP'
    for inp, v in zip(list(edge.inputs)[1:5], (.070, .092, .02, .255)):
        inp.default_value = v
    links.new(length.outputs['Value'], edge.inputs[0])
    links.new(edge.outputs[0], b.inputs['Transmission Weight'])
    # A shadow ray crosses the casting twice. Tint both crossings to let
    # a little light through the thinner shoulder without tracing caustics.
    shadow = node('LightPath', 215, 700)
    ray = node('BsdfTransparent', 185, 290)
    tint = node('CombineXYZ', -125, 590)
    links.new(edge.outputs[0], tint.inputs[0])
    links.new(tint.outputs[0], ray.inputs[0])
    mix = node('MixShader', 480, 320)
    links.new(shadow.outputs['Is Shadow Ray'], mix.inputs[0])
    links.new(b.outputs[0], mix.inputs[1])
    links.new(ray.outputs[0], mix.inputs[2])
    out = nodes['Material Output']
    out.location = (735, 325)
    links.new(mix.outputs[0], out.inputs['Surface'])
    return red


# Concentric tool paths. Depth is in units of the bore radius. The casting
# turns down into the bore and closes under the enamel. A narrow open
# capillary gap separates the two solids, even at the bottom of the bowl.
_CUP = ((1.105, 0), (1.055, 0), (1.018, .009), (.990, .030),
        (.974, .065), (.967, .135), (.921, .207), (.785, .269),
        (.540, .330), (.270, .363))
_FILL = ((.27, .343), (.535, .309), (.777, .249), (.903, .188),
         (.941, .126), (.942, .078), (.935, .049), (.914, .024),
         (.889, .016), (.852, .018), (.789, .032), (.63, .057),
         (.42, .078), (.21, .089))


def _casting(name, materials, layout):
    """Build the rolled shell, cutouts and inlays as one rigid mesh."""
    verts, faces, slots, shared = [], [], [], {}
    def point(x, y, z=R):
        p = orient(x, y, z)
        if z == R:
            key = tuple(round(v, 7) for v in p)
            if key in shared:
                return shared[key]
            shared[key] = len(verts)
        verts.append(p)
        return len(verts) - 1

    def face(f, slot=0):
        faces.append(f)
        slots.append(slot)

    def join(outer, inner, slot=0):
        for i in range(len(inner)):
            face((outer[i-1], outer[i], inner[i], inner[i-1]), slot)

    def cap(ring, centre, slot=0, bottom=False):
        for i in range(len(ring)):
            a, b = ring[i-1], ring[i]
            face((b, a, centre) if bottom else (a, b, centre), slot)

    def bore(edge, x, y, radius):
        # Circle starts at the lower left and follows the square CCW.
        count = len(edge)
        dirs = [(cos(i*tau/count - 3*pi/4), sin(i*tau/count - 3*pi/4)) for i in range(count)]
        def ring(k, depth):
            return [point(x+u*k*radius, y+v*k*radius, R-depth*radius) for u,v in dirs]
        for j, dims in enumerate(_CUP):
            nxt = ring(*dims)
            join(edge, nxt, 0 if j <= 4 else 1)
            edge = nxt
        cap(edge, point(x, y, R-.375*radius), 1)
        prev = ring(*_FILL[0])
        cap(prev, point(x, y, R-.355*radius), 2, True)
        for dims in _FILL[1:]:
            nxt = ring(*dims)
            join(prev, nxt, 2)
            prev = nxt
        cap(prev, point(x, y, R-.093*radius), 2)

    # 84 is divisible by 3, 6 and 7. Thus every layout meets exactly the
    # same rim, with no booleans, slivers or changing silhouette on the cut.
    a, n, steps = .364, 84, 16
    coords = [-a + 2*a*i/n for i in range(n+1)]
    for orient, number in zip(SIDES, layout):
        grid = coords
        for k in range(1, steps+1):
            v = a + (R-a)*k/steps
            grid = [-v, *grid, v]
        for j, y in enumerate(grid[:-1]):
            for i, x in enumerate(grid[:-1]):
                if steps <= i < steps+n and steps <= j < steps+n:
                    continue
                u, v = grid[i+1], grid[j+1]
                face((point(x,y), point(u,y), point(u,v), point(x,v)))
        cols, rows = (6, 7) if number == 42 else (3, 3)
        radius = .0375 if number == 42 else .108 if number == 1 else .0815
        for j in range(rows):
            ys = coords[j*n//rows:(j+1)*n//rows+1]
            for i in range(cols):
                xs = coords[i*n//cols:(i+1)*n//cols+1]
                x, y = (xs[0]+xs[-1])/2, (ys[0]+ys[-1])/2
                border = ([(u,ys[0]) for u in xs[:-1]] +
                          [(xs[-1],v) for v in ys[:-1]] +
                          [(u,ys[-1]) for u in xs[:0:-1]] +
                          [(xs[0],v) for v in ys[:0:-1]])
                edge = [point(u,v) for u,v in border]
                # Follow the crown right up to the tool path. Long triangles
                # from here to the cell centre scallop the horizon reflection.
                if number != 42 and (i != 1 or j != 1):
                    for k in (.94, .88, .816, .755):
                        inner = [point(x+(u-x)*k,y+(v-y)*k) for u,v in border]
                        join(edge, inner)
                        edge = inner
                if number == 42 or (number and (i-1,j-1) in PIP[number]):
                    bore(edge, x, y, radius)
                else:
                    cap(edge, point(x,y))

    # Roll a nearly spherical octant onto a flatter face. Match the
    # diagonal support of the p=9.2 body used for the corner pivot in E.
    p = np.array(verts)
    flat = .333
    exponent = -np.log(3.)/np.log((R*3**(-1/9.2)-flat)/(R-flat))
    d = np.maximum(np.abs(p)-flat, 0.)
    # Apply the surface displacement intact to every point down the drill,
    # otherwise a radial projection would collapse the inlay onto the face.
    axis = np.argmax(np.abs(p), axis=1)
    ix = np.arange(len(p)), axis
    d[ix] = R-flat
    scale = ((d/(R-flat))**exponent).sum(axis=1)**(-1/exponent)
    # A little crown across each broad face keeps the sky reflection moving.
    local = p.copy()
    local[ix] = np.sign(p[ix])*R
    old = ((np.abs(local)/R)**9.2).sum(axis=1)**(-1/9.2)
    crown = .31
    p += (1-crown)*np.sign(p)*d*(scale[:,None]-1.) + crown*local*(old[:,None]-1.)
    # Analytic normals keep the reflection unbroken where the rectangular
    # face lattice meets the polar tool paths. Let Blender shade the cups.
    def unit(v):
        return v / np.linalg.norm(v, axis=1, keepdims=True)
    normals = unit((1-crown)*unit(d**(exponent-1)) + crown*unit(abs(local)**8.2))
    normals *= np.sign(p)
    normals[np.max(np.abs(verts),axis=1) < R] = 0.
    me = bpy.data.meshes.new(name)
    me.from_pydata(p.tolist(), [], faces)
    for m in materials:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', np.asarray(slots, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
    me.update()
    me.normals_split_custom_set_from_vertices(normals.tolist())
    return link(bpy.data.objects.new(name, me))


def body(m):
    return _casting('die', [m], (0,)*6)


def die(top=1):
    wall = mat('die-bore', '#4C0907', rough=.32, ao=0)
    enamel = mat('die-ink', '#FFFAF1', rough=.215, coat=.54, coat_rough=.12, ao=0)
    return _casting(f'die-{top}', [_resin(), wall, enamel], FACES[top])


def build():
    return [at(die(5), (-.75, 0, .5), (0, 0, .35))]


REVIEW = dict(views=((-12, 32), (0, 60)), close=[(-10, 45, .45, (.78, .5, .9))], night=False)
