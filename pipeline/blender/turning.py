"""Turned feet and fired tiles. Board units, with all heights local to the existing pivots."""
from math import atan2, cos, sin, hypot, pi, tau, tan
import bpy
import kit as K


def _brass(name, colour, rough, brushed=False, metal=.87):
    m = K.mat(name, colour, metal=metal, rough=rough, coat=.14, coat_rough=.17, ao=0)
    m['gilt'] = True  # already allows a little diffuse gold under the blue sky
    if brushed and not m.get('turned'):
        tree = m.node_tree
        bs = tree.nodes['Principled BSDF'].inputs
        tangent = tree.nodes.new('ShaderNodeTangent')
        tangent.direction_type = 'RADIAL'
        tangent.axis = 'Z'
        tree.links.new(tangent.outputs[0], bs['Tangent'])
        (bs.get('Anisotropic IOR Level') or bs['Anisotropic']).default_value = .62
        # Fine horizontal brush marks modulate the width of the highlight, never the normal.
        grain = tree.nodes.new('ShaderNodeTexNoise')
        grain.noise_dimensions = '1D'
        grain.inputs['Scale'].default_value = 410.
        grain.inputs['Detail'].default_value = 1.
        xyz = tree.nodes.new('ShaderNodeSeparateXYZ')
        tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['Object'], xyz.inputs[0])
        tree.links.new(xyz.outputs['Z'], grain.inputs['W'])
        width = tree.nodes.new('ShaderNodeMath')
        width.operation = 'MULTIPLY_ADD'
        width.inputs[1].default_value = .115
        width.inputs[2].default_value = rough-.0575
        tree.links.new(grain.outputs['Fac'], width.inputs[0])
        tree.links.new(width.outputs[0], bs['Roughness'])
        m['turned'] = True
    return m


def _surface(name, materials, solids):
    """Closed contours stacked bottom to top. Each row names the finish up to the next row.
    Extra coplanar rows before the caps keep broad highlights level, including at the corners."""
    vertices, faces, slots = [], [], []
    for rows in solids:
        prev = None
        for points, z, slot in rows:
            n = len(points)
            start = len(vertices)
            vertices.extend((x,y,z) for x,y in points)
            if prev is None:
                faces.append(tuple(reversed(range(start, start+n))))
                slots.append(slot)
            else:
                for j in range(n):
                    k = (j+1) % n
                    faces.append((prev+j, prev+k, start+k, start+j))
                slots.extend([last]*n)
            prev, last = start, slot
        faces.append(tuple(range(prev, prev+n)))
        slots.append(last)
    me = bpy.data.meshes.new(name)
    me.from_pydata(vertices, [], faces, shade_flat=False)
    for m in materials:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', slots)
    me.update()
    return me


def foot():
    """A single shell. The pad, both lips, the waist and the crown all move with the brass."""
    name = 'Base • turned foot'
    if me := bpy.data.meshes.get(name):
        return me
    satin = _brass('Base • brushed brass', '#D8A465', .29, True)
    edge = _brass('Base • burnished brass', '#EDBF79', .204)
    felt = K.mat('Base • baize', '#365E50', rough=.89, sheen=.3, spec=.24,
                 bump=.055, bump_scale=172, ao=.20, ao_dist=.02)
    china = K.mat('Piece | porcelain enamel', '#FFF5E0', rough=.29, coat=.49,
                  coat_rough=.166, ao=.55, ao_dist=.044)
    # Radius, height, finish of the following interval. No new origin or extra children.
    # Match the original lower tangent points exactly. coast.wheel computes the
    # rolling distance from the convex hull of the real foot, not just the diameter.
    profile = [
        (.270,0,2), (.289,0,2), (.297,.001,2), (.298,.0026,2), (.298,.0040,0),
        (.301,.0040,0), (.305,.005,0), (.309,.010,1),
        (.310,.015,1), (.3094,.0165,1), (.307,.018,1), (.304,.019,0),
        (.302,.0205,0), (.3015,.022,0), (.3015,.0285,0), (.302,.0305,0),
        (.305,.032,1), (.308,.0327,1), (.3095,.0336,1), (.310,.035,1),
        (.309,.040,0), (.306,.044,0), (.300,.047,1), (.295,.047,1),
        (.292,.0462,0), (.290,.044,0), (.288,.0418,0), (.285,.041,3),
        (.282,.042,3), (.279,.0446,3), (.275,.046,3), (.269,.0465,3),
        (.263,.0465,3), (.260,.0456,3), (.258,.0446,3), (.256,.0444,3),
        (.253,.0453,3), (.250,.0478,3), (.247,.0492,3), (.240,.050,3),
        (.205,.0514,3), (.160,.052,3), (.11,.052,3)]
    circle = [(cos(tau*j/160),sin(tau*j/160)) for j in range(160)]
    rows = [([(x*r,y*r) for x,y in circle],z,i) for r,z,i in profile]
    return _surface(name, [satin, edge, felt, china], [rows])


def _finish(m, step, rim=False):
    """One glaze and one pool of light in tile coordinates, including under a card.
    Keep the reflection normal independent of the fine tooth in the enamel."""
    if m.get('fired'):
        return
    from fx.lawn import wire
    m['fired'] = 1
    q = wire(m)
    tree = m.node_tree
    link = tree.links.new
    bs = tree.nodes['Principled BSDF'].inputs
    def mul(a, b): return q('Math', 'MULTIPLY', a, b)
    def remap(v, a, b, lo, hi):
        return q('MapRange', None, v, a, b, lo, hi)
    def grain(scale, detail):
        g = q('TexNoise', None, local)
        g.node.inputs['Scale'].default_value = scale
        g.node.inputs['Detail'].default_value = detail
        return g
    def wash(v, rgb):
        return q('MixRGB', None, v, rgb, (1., .84, .63, 1.), blend_type='MULTIPLY')
    local = q('TexCoord', out='Object')
    xyz = q('SeparateXYZ', None, local).node.outputs
    tooth = grain(93. if rim else 67., 1.15)
    rough = (.43,.57) if rim else (.165,.28)
    link(remap(tooth,.21,.79,*rough),bs['Roughness'])
    bump = q('Bump')
    bump.node.inputs['Distance'].default_value = .00095 if rim else .00070
    bump.node.inputs['Strength'].default_value = .32
    link(tooth,bump.node.inputs['Height'])
    link(bump,bs['Normal'])
    base = bs['Base Color'].links[0].from_socket
    if rim:
        # Warm the biscuit at the foot. A recessed shoulder shades its joint with the bed.
        low = remap(xyz[2], .016, .073, .64, 0.)
        tone = mul(remap(tooth,.22,.78,.955,1.035),remap(xyz[2],.017,.045,.59,1.))
        link(q('VectorMath','SCALE',wash(low,base),tone),bs['Base Color'])
        return

    # Distance to a rounded rectangular edge. Equal falloff at the four
    # midpoints, with a gradual turn around the corners and no diagonal seams.
    W, D = step*.90-.115, .74-.115
    uv = q('VectorMath','SUBTRACT',local,(0., .12*D+.003, 0.))
    uv = q('VectorMath','MULTIPLY',uv,(2./W,2./(.76*D-.006),0.))
    uv2 = q('VectorMath','MULTIPLY',uv,uv)
    r = q('VectorMath','LENGTH',uv2,out='Value')
    pool = remap(r,0.,1.12,1.,0.)
    # The central field is milkier than the thin band next to the wire.
    edge = remap(r,.57,1.1,0.,.47)
    kiln = q('ObjectInfo',out='Random')
    mottling = remap(grain(12.,1.6),.22,.78,.95,1.018)
    fine = remap(tooth,.25,.75,.953,1.046)
    fleck = remap(tooth,.74,.83,1.,.79)
    value = mul(mul(fine,fleck),mottling)
    pigment = mul(mul(value,remap(kiln,0.,1.,.973,1.01)),remap(r,.62,1.12,1.,.91))
    card = q('Attribute',out='Fac',attribute_type='OBJECT',attribute_name='card_light')
    paint = q('MixRGB', None, card, base, (1.,.64,.19,1.), blend_type='MULTIPLY')
    link(q('VectorMath','SCALE',wash(edge,paint),pigment),bs['Base Color'])
    link(remap(kiln,0.,1.,.023,.042),bs['Coat Roughness'])
    bs['Coat Weight'].default_value = 1.
    bs['Coat IOR'].default_value = 1.57

    # F substitutes its moving light at these two inlets. The picture
    # cards have an independent envelope, carried by the same physical face.
    source = bs['Emission Strength'].links[0].from_socket
    night = q('Group',node_tree=K.night_group())
    lift = remap(night,0.,.5,.55,2.40)
    peak = q('Math','MAXIMUM',source,mul(card,lift),name='Tile light')
    amber = q('MixRGB',None,remap(card,0.,.32,0.,1.),
              tuple(bs['Emission Color'].default_value),(1.,.55,.113,1.),name='Tile tint')
    tint = wash(remap(pool,0.,1.,.89,0.),amber)
    link(tint,bs['Emission Color'])
    ao = next(n for n in tree.nodes if n.type=='AMBIENT_OCCLUSION')
    shade = remap(ao.outputs['AO'],0.,1.,.42,1.)
    falloff = remap(pool,0.,1.,.31,1.17)
    # Warm reflected light on the sole and in the wire, with the same
    # direct luminance through the frosted cover.
    bounce = q('Math','MULTIPLY_ADD',q('LightPath',out='Is Diffuse Ray'),.46,1.)
    link(mul(mul(peak,shade),mul(falloff,mul(value,bounce))),bs['Emission Strength'])
    m.cycles.emission_sampling = 'NONE'


def _outline(w, d, radii, cy=0, cuts=()):
    """Rounded CCW polygon. Only the inside shoulder is relieved on a tight bend.
    Insetting the circular arcs along their normals gives the bevel a constant width."""
    points = [(w*.5,d*.5),(-w*.5,d*.5),(-w*.5,-d*.5),(w*.5,-d*.5)]
    for nx,ny,dist in cuts:
        clipped = []
        for p,q in zip(points,points[1:]+points[:1]):
            u,v = (x*nx+y*ny-dist for x,y in (p,q))
            if u <= 0:
                clipped.append(p)
            if (u < 0 < v) or (u > 0 > v):
                clipped.append(tuple(a+(b-a)*u/(u-v) for a,b in zip(p,q)))
        points = clipped
    arcs = []
    for i,(x,y) in enumerate(points):
        a,b = points[i-1],points[(i+1)%len(points)]
        start = atan2(a[0]-x, y-a[1])
        span = (atan2(x-b[0], b[1]-y)-start)%tau
        r = radii[i] if isinstance(radii,tuple) else radii
        if cuts:
            r = min(r, .47*min(hypot(x-u,y-v) for u,v in (a,b))/tan(.5*span))
        steps = max(3, round(20*span/pi))
        mid = start+span*.5
        cx,cy_ = x-r*cos(mid)/cos(span*.5), cy+y-r*sin(mid)/cos(span*.5)
        for j in range(steps+1):
            ang = start+span*j/steps
            arcs.append((cx,cy_,cos(ang),sin(ang),r))
    def outline(offset):
        return [(x+u*(r-offset), y+v*(r-offset)) for x,y,u,v,r in arcs]
    return outline


def _tile(name, w, d, mats, cuts=()):
    def rows(shape, profile, slot):
        return [(shape(inset),z,slot) for inset,z in profile]
    body = rows(_outline(w,d,.09,cuts=cuts), [
        (.026,0),(.019,0),(.016,.004),(.016,.020),(.014,.023),(.012,.024),
        (.007,.024),(.004,.025),(.001,.027),(0,.030),(0,.034),
        (0,.076),(0,.080),(.0006,.082),(.006,.088),(.008,.089),
        (.010,.0894),(.014,.0894),(.026,.0894)], 0)
    # A crowned wire with a shadow at either shoulder. The carrier below
    # the two pours stays visible in the narrow channel between them.
    W,D = w-.115,d-.115
    metal = rows(_outline(W+.024,D+.024,.057), [
        (.004,.085),(0,.088),(0,.091),(.0008,.093),(.0024,.0947),
        (.0046,.0958),(.006,.096),(.0078,.0957),(.010,.0945),
        (.0118,.0928),(.013,.092),(.017,.092)], 1)
    lip = [(.003,.0898),(0,.091),(0,.093),(.0008,.0945),
           (.003,.0962),(.005,.0969),(.007,.097),(.010,.097)]
    front = rows(_outline(W,D*.76-.006,(.045,.045,.016,.016), .12*D+.003), lip, 2)
    head = rows(_outline(W,D*.24-.006,(.016,.016,.045,.045), -.38*D-.003), lip, 3)
    return _surface(name, mats, [body,metal,front,head])


def tile_set(step, colours):
    # Leave the original material hooks in place for skin, rain, sea and night.
    body = K.mat('skin-tile', '#F5EFE3', rough=.50, coat=.12, ao=.53, ao_dist=.07)
    gold = _brass('Tile • inlaid gold', '#E7AE50', .186, metal=.79)
    face = K.mat('enamel-ivory', '#F9F4E9', rough=.23, coat=1., coat_rough=.03,
                 ao=.43, ao_dist=.066, glow='#FFD9A0', night_glow=1.30)
    _finish(face, step)
    _finish(body, step, rim=True)
    out = []
    for i,c in enumerate(colours):
        strip = K.mat(f'enamel-{i}', c, rough=.19, coat=.89, coat_rough=.064,
                      ior=1.50, ao=.34, ao_dist=.042)
        strip['fired'] = 1
        name = f'tile{i}'
        me = _tile(name, step*.90, .74, [body,gold,face,strip])
        out.append(K.link(bpy.data.objects.new(name,me)))
    return out


def fit_turns(tiles, poses, step):
    """Equal relief on the two inside corners of each narrow joint, without moving
    the centres, changing the extents or cutting into the enamel. Straights stay linked."""
    cuts = [[] for _ in tiles]
    width = step*.90
    for i,(x,y,a) in enumerate(poses):
        j = (i+1)%len(tiles)
        X,Y,b = poses[j]
        axis = atan2(Y-y,X-x)
        def shoulder(t):
            u,v = cos(t),sin(t)
            return u,v,(width/2-.09)*abs(u)+(.37-.09)*abs(v)+.09
        p,q = shoulder(axis-a),shoulder(axis+pi-b)
        gap = hypot(X-x,Y-y)-p[2]-q[2]
        if gap < .028:
            for h,(u,v,reach) in ((i,p),(j,q)):
                cuts[h].append((u,v,reach-(.028-gap)/2))
    for ob,relief in zip(tiles,cuts):
        if relief:
            ob.data = _tile(ob.data.name,width,.74,list(ob.data.materials),relief)


def seat(X,Y,Z):
    """Keep the north bank below the bed where the hill used to pierce the gold in E."""
    import fabric, layout as L
    import numpy as np
    high = Z > L.GROUND+.042
    distance = fabric.track_dist(X[high],Y[high])
    u = np.clip((distance-.439)/.20,0,1)
    Z[high] -= (Z[high]-L.GROUND-.042)*(1-u*u*(3-2*u))
