"""Trading-card stock for fx.event. The cut lives in X,Z with its foot at Z=0.
The two printing plates come from an SVG drawing of our own. Only the Mac
sees the image beneath the ink. Keep the stencil and the picture on ONE surface
so the same camera, focus, foreground objects and shutter sample both.
"""
import math
import bpy
import numpy as np
from kit import link, rgba
from models.card import Ink

SHORT, LONG, RADIUS = 6.3, 8.8, .30


def material(edition, front):
    plate = ('frame-' if front else 'back-') + edition
    name = 'Event • ' + plate
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    press = Ink(name)
    node, op, add, mul, mix = press.node, press.op, press.add, press.mul, press.mix
    ink = press.print(plate)
    foil = press.print(plate + '-foil')
    alpha = ink.node.outputs['Alpha'] if front else 1.
    # The silver rule on the racing stock keeps its cool white. Only the
    # yellow separation on the peacock stock gets gilt metal.
    if edition == 'wild':
        gilt = op('SMOOTH_MIN', 1., mul(foil, 1.2), .1)
        ink = mix(op('GREATER_THAN', foil, .66), ink, rgba('#FFD071'))
    else:
        gilt = foil
    tooth = press.noise(490)
    bump = node('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .44
    bump.inputs['Distance'].default_value = .00078
    press.wire(bump.inputs['Height'], add(gilt, mul(.040, tooth)))
    normal = bump.outputs[0]
    coat = add(.20, mul(.62, gilt))
    base = ink
    # A little reflected fill preserves the deep inks at night. The moving
    # bright part of the lines comes from the actual environment and lamps.
    glow = mix(mul(.37, gilt), mix(.34, (0, 0, 0, 1), ink), ink)
    if front:
        info = node('ShaderNodeObjectInfo').outputs
        visible = info['Alpha']
        hole = op('SUBTRACT', 1., alpha)
        picture = mul(visible, hole)
        rgb = [mul(picture, op('COMPARE', info['Object Index'], k, .1)) for k in (1., 2., 3.)]
        aov = node('ShaderNodeOutputAOV', aov_name='cards')
        press.wire(aov.inputs['Color'], node('ShaderNodeCombineXYZ', *rgb).outputs[0])

        # Without its picture the face is a printed card back, never a bare white sheet; only while it still lies in the
        # tile (object property lie = 1) it has the ivory of the tile.
        rear = press.print('back-' + edition)
        if edition == 'wild':
            rear = mix(op('GREATER_THAN', press.print('back-wild-foil'), .66), rear, rgba('#FFD071'))
        lie = node('ShaderNodeAttribute', attribute_type='OBJECT', attribute_name='lie').outputs['Fac']
        up = op('SUBTRACT', 1., lie)
        base = mix(lie, mix(alpha, mix(visible, rear, (0., 0., 0., 1.)), ink), rgba('#FBF6EA'))
        gilt = mul(gilt, up)
        coat = add(coat, mul(-.10, picture))
        # On secondary rays, the moving picture lights the pieces with the
        # mean of the clip. On camera it is black apart from clear varnish.
        bounce = node('ShaderNodeVectorMath', info['Color'], operation='SCALE')
        bounce.inputs['Scale'].default_value = 1.5
        ray = node('ShaderNodeLightPath').outputs['Is Camera Ray']
        shine = diffraction(press)
        glow = mix(lie, mix(alpha, mix(visible, mix(.34, (0, 0, 0, 1), rear), mix(ray, bounce.outputs[0], shine)), glow), (0, 0, 0, 1))
        spec = mul(.27, op('SUBTRACT', 1., picture))
    else:
        spec = .27
    press.set(Base_Color=base, Metallic=mul(.91, gilt),
              Roughness=add(add(.32, mul(-.19, gilt)), mul(.06, tooth)),
              Specular_IOR_Level=spec, Coat_Weight=coat, Coat_IOR=1.38,
              Coat_Roughness=add(.14, mul(-.065, gilt)), Normal=normal,
              Coat_Normal=normal, Thin_Film_Thickness=mul(gilt, add(300., mul(120., tooth))),
              Thin_Film_IOR=1.46, Emission_Color=glow, Emission_Strength=1.)
    return press.material


def diffraction(press):
    """The direction of the lens in the paper's tangent plane carries a
    narrow spectrum across the varnish. Object attribute = turn speed only.
    """
    node, op, add, mul = press.node, press.op, press.add, press.mul
    motion = node('ShaderNodeAttribute', attribute_type='OBJECT', attribute_name='press_turn').outputs['Fac']
    geo = node('ShaderNodeNewGeometry').outputs
    tangent = node('ShaderNodeTangent', direction_type='UV_MAP').outputs[0]
    bitangent = node('ShaderNodeVectorMath', geo['Normal'], tangent, operation='CROSS_PRODUCT').outputs[0]
    def dot(t):
        return node('ShaderNodeVectorMath', t, geo['Incoming'], operation='DOT_PRODUCT').outputs['Value']
    u, v = node('ShaderNodeSeparateXYZ', press.uv).outputs[:2]
    shift = add(mul(1.04, dot(tangent)), mul(.82, dot(bitangent)))
    x = add(add(u, mul(-.62, v)), add(shift, -.19))
    ramp = node('ShaderNodeValToRGB', add(.5, mul(1.9, x)))
    c = ramp.color_ramp
    c.interpolation = 'EASE'
    c.elements[0].color = c.elements[1].color = (0., 0., 0., 1.)
    for pos, hue in ((.22, '#937AD1'), (.40, '#82DFEE'), (.52, '#E2FBC7'),
                     (.66, '#FFD4A1'), (.82, '#DB76A5')):
        c.elements.new(pos).color = rgba(hue)
    return press.mix(mul(.095, motion), (0., 0., 0., 1.), ramp.outputs[0])


def _surface(name, points, quads, mat, uv=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], quads.tolist(), shade_flat=False)
    mesh.materials.append(mat)
    if uv is not None:
        data = mesh.uv_layers.new(name='UVMap')
        data.data.foreach_set('uv', uv[quads].astype('f4').ravel())
    mesh.update()
    return link(bpy.data.objects.new(name, mesh))


def _cut(w, h, thickness, wild):
    """Rounded die, slight cylindrical bow, raised ocelli. The perimeter
    of the two skins is also the contour of the cut edge, down to the vertex.
    """
    short = min(w, h)
    radius = short * RADIUS / SHORT
    def axis(span):
        # Units of the original 1260 px plate. Extra rings at the die and
        # at the shoulders of the two narrow foil rules.
        end = 60 * (1 - np.cos(np.linspace(0, math.pi / 2, 13)))
        if wild:
            end = np.r_[end, 40, 42, 44, 46, 53, 55, 57, 59, np.arange(48, 120, 6)]
        end = np.unique(np.round(end, 3)) * short / 1260
        return np.r_[end, np.linspace(end[-1], span - end[-1], 19)[1:-1], span - end[::-1]]
    x, z = np.meshgrid(axis(w), axis(h))
    rows, cols = x.shape
    x, z = x.ravel(), z.ravel()
    # Project just the corner quadrants to a round instead of stretching
    # the UV map. An equal offset in both axes keeps both edge tangents.
    dx = np.maximum(0., radius - np.minimum(x, w-x))
    dz = np.maximum(0., radius - np.minimum(z, h-z))
    x += np.sign(w/2-x) * dx * (1 - np.sqrt(1 - .5 * (dz/radius)**2))
    z += np.sign(h/2-z) * dz * (1 - np.sqrt(1 - .5 * (dx/radius)**2))
    uv = np.column_stack((x/w, z/h))
    border = radius - np.hypot(np.maximum(0, radius-np.minimum(x, w-x)),
                               np.maximum(0, radius-np.minimum(z, h-z)))
    roll = short * .00155 * np.maximum(0., 1 - border / (.0021*short))**2
    lift = 0.
    if wild:
        dx, dz = np.minimum(x, w-x) / short * 1260, np.minimum(z, h-z) / short * 1260
        a, b = dx - 77, dz - 77
        lift = short * .0027 * np.maximum(0., 1 - ((a+b)/46)**2 - ((a-b)/35)**2)**1.35
        for offset, r, width in ((44, 29, 3.), (57, 20, 1.8)):
            d = np.hypot(np.maximum(0, r+offset-dx), np.maximum(0, r+offset-dz)) - r
            lift += short * .00036 * np.maximum(0., 1 - (d/width)**2)
    bow = short * .0045 * ((2*x/w-1)**2 - .33)
    ids = np.arange(len(x)).reshape(rows, cols)
    q = ids[:-1, :-1].reshape(-1, 1) + (0, 1, cols+1, cols)
    rim = np.r_[ids[0, :-1], ids[:-1, -1], ids[-1, :0:-1], ids[:0:-1, 0]]
    def surface(sign, embossed):
        return np.column_stack((x-w/2, bow-sign*(thickness/2 - roll + (lift if embossed else 0)), z))
    return surface, uv, q, rim


def _edge(edition, surface, rim, solid):
    ink = '#043735' if edition == 'wild' else '#081C50'
    core = '#08736A' if edition == 'wild' else '#1641AF'
    papers = [solid('Event • paper ' + color, rgba(color)[:3], .40, .12, shine=.17)
              for color in (ink, '#FFEAC4', core)]
    bands = (1., .80, .52, -.52, -.80, -1.)
    rings = [surface(sign, False)[rim] for sign in bands]
    n = len(rim)
    i = np.arange(n)
    k = (i + 1) % n
    strip = np.column_stack((i, i+n, k+n, k))
    faces = np.vstack([strip + j*n for j in range(len(bands)-1)])
    edge = _surface('Event • cut', np.vstack(rings), faces, papers[0])
    for m in papers[1:]:
        edge.data.materials.append(m)
    edge.data.polygons.foreach_set('material_index', np.repeat([0, 1, 2, 1, 0], n).astype('i4'))
    return edge


def build(card, clip, style, back, ratio, solid):
    """Populate Card.parts/faces/backs. The tracking rectangle is reported
    in the existing cards.json 'ratio' field, so the Mac uses the same crop.
    """
    style = style or ('race' if clip.startswith('race/') else 'wild')
    back = back or style
    if style not in ('race', 'wild') or back not in ('race', 'wild'):
        raise ValueError('Expected wild or race for the card and its back')
    card.style = style
    landscape = ratio[0] > ratio[1]
    w = card.w
    h = card.h = w * (SHORT/LONG if landscape else LONG/SHORT)
    short = min(w, h)
    card.T = short * .0125
    card.face_depth = card.T / 2
    # The first 42 pixels of the green border are solid. The racing photo
    # bleeds to the die edge in the two opposite corners.
    margin = card.z0 = short * (42/1260 if style == 'wild' else 0.)
    card.pw, card.ph = w - 2*margin, h - 2*margin
    surface, uv, quads, rim = _cut(w, h, card.T, style == 'wild')
    card.parts = [_edge(style, surface, rim, solid)]
    card.faces, card.backs = [], []
    for k, sign in enumerate((1, -1)):
        q = quads if not k else quads[:, ::-1]
        coords = uv.copy()
        if k:
            coords[:, 0] = 1 - coords[:, 0]
        reverse = coords
        if landscape:
            reverse = np.column_stack((coords[:, 1], 1 - coords[:, 0]))
            if style == 'wild':
                coords = reverse
        f = _surface('card picture ' + clip, surface(sign, True), q, material(style, True), coords)
        f['tint'] = 1
        f['press_turn'] = 0.
        card.faces.append(f)
        card.backs.append(_surface('card back', surface(sign, False), q, material(back, False), reverse))
    # film.draw calls live functions for the sampled frame, including handles.
    # Ignore the tiny breathing motion after landing. No spectrum in a hold.
    def turn(t):
        def angle(t):
            o = card.where(t)
            return o.get('swing', 0.) - o['turns'] + .25 * o['flat']
        value = 0. if card.root.hide_render else min(1., abs(angle(t+.02) - angle(t-.02)) * 22.)
        for f in card.faces:
            if f['press_turn'] != value:
                f['press_turn'] = value
                f.update_tag()
    card.S.live(turn)
