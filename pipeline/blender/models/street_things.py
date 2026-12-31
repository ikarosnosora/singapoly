"""Reserve pieces, in board units. Front is -Y. All times are seconds.

The returned empty is on the ground (river surface for the boat). Pose its
children with swing(k, t), drive(bus, distance, doors), bob(boat, t).
In a film.py shot use "from models import street_things as street", then
    k = K.at(street.kopi(), position)
    S.track(*street.moving(k))
inside the shot builder, and street.swing(k, t*BEAT/FPS) in the pose function.
Both vehicles point along +X. The front of the shelter faces -Y. The bus
uses its object colour for lamp power. Bake that to emissive for a GLB.
For glTF keep linked instances, apply bevels, export the coffee morphs and
sample the rigid transforms or port the short pose functions. Bake procedural
colour, bump and roughness, replace the film's Fresnel mix with thin alpha
and clearcoat. UVs repeat on plain stock, use a second atlas for baked AO.
References in refs/street_things, refs/web/{bus,bumboat}.
"""
import math
import os
import random
from math import sin, cos, pi, tau
import bpy
from mathutils import Vector
import kit as K
from models.orkit import bars, pearls, crom, sstep, skin, lerp


def _attach(parent, obj, role=None):
    obj.parent = parent
    if role:
        obj['street_role'] = role
    return obj


def _root(name, scale=1.):
    return K.group([], name, scale=scale)


def moving(root):
    return [o for o in root.children_recursive if o.get('street_role')]


def _uv(o):
    # Stock parts share a box projection. Keep UVs on parametric skins.
    m = o.data
    if m.uv_layers:
        return
    uv = m.uv_layers.new(name='UVMap')
    bounds = o.bound_box
    lo = Vector(bounds[0])
    d = max(max(Vector(bounds[6]) - lo), 1e-6)
    points = [(v.co - lo) / d for v in m.vertices]
    for face in m.polygons:
        a = max(range(3), key=lambda i: abs(face.normal[i]))
        for li in face.loop_indices:
            p = points[m.loops[li].vertex_index]
            uv.data[li].uv = (p[(a+1) % 3], p[(a+2) % 3])


def _finish(root):
    for o in root.children_recursive:
        if o.type == 'MESH':
            _uv(o)
    # Keep the public scale at 1 so kit.at(root, position) cannot undo
    # centimetres or the elevation-to-board conversion.
    if abs(root.scale.x-1.) > 1.e-6:
        name = root.name
        root.name = name+' • units'
        return K.group([root],name)
    return root


def _curve(knots, steps):
    return [crom(knots, i / steps) for i in range(steps+1)]


def _stock(name, colour, rough=.36, **kw):
    return K.mat('Street • ' + name, colour, rough=rough, **kw)


def _ramp(m, factor, stops, socket='Base Color'):
    tree = m.node_tree
    node = tree.nodes.new('ShaderNodeValToRGB')
    ramp = node.color_ramp
    ramp.elements.remove(ramp.elements[1])
    for j, (v, c) in enumerate(stops):
        e = ramp.elements.new(v) if j else ramp.elements[0]
        e.position = v
        e.color = K.rgba(c)
    tree.links.new(factor, node.inputs[0])
    tree.links.new(node.outputs[0], tree.nodes['Principled BSDF'].inputs[socket])
    return node


# 1  Kopi peng. Dimensions in cm inside the root. The air pocket, shoulder
# and heat seal belong to the bag. Only the drink and its meniscus slosh.
def _film():
    m = _stock('Polyethylene', '#EEF9FF', .135, coat=.4, ao=0, spec=.63)
    if not m.get('thin'):
        n, link = m.node_tree.nodes, m.node_tree.links.new
        shader = n['Principled BSDF']
        f = n.new('ShaderNodeFresnel')
        f.inputs['IOR'].default_value = 1.44
        fac = n.new('ShaderNodeMath')
        fac.operation = 'MULTIPLY_ADD'
        fac.inputs[1].default_value, fac.inputs[2].default_value = .74, .046
        link(f.outputs[0], fac.inputs[0])
        link(fac.outputs[0], shader.inputs['Alpha'])
        m['thin'] = True
    return m


def _drink():
    m = _stock('Condensed milk and Nanyang roast', '#71301B', .24, coat=.34, ao=0)
    if not m.get('stirred'):
        n, link = m.node_tree.nodes, m.node_tree.links.new
        tc = n.new('ShaderNodeTexCoord').outputs['Generated']
        xyz = n.new('ShaderNodeSeparateXYZ')
        link(tc, xyz.inputs[0])
        warp = n.new('ShaderNodeTexNoise')
        warp.inputs['Scale'].default_value = 4.8
        warp.inputs['Detail'].default_value = 4
        warp.inputs['Distortion'].default_value = .6
        link(tc, warp.inputs[0])
        f = n.new('ShaderNodeMath')
        f.operation = 'MULTIPLY_ADD'
        f.inputs[1].default_value = .32
        link(warp.outputs[0], f.inputs[0])
        link(xyz.outputs[2], f.inputs[2])
        _ramp(m, f.outputs[0], [(0,'#FFEDBC'),(.21,'#F1C287'),(.265,'#C78045'),
                               (.36,'#974C26'),(.64,'#733018'),(.92,'#59210F'),(1,'#4D1F10')])
        m['stirred'] = True
    return m


def _pouch(a, h):
    # The folded bag is nearly flat along the weld. Pressure pulls the
    # corners outward and makes a full, almost circular section higher up.
    c, s = cos(a), sin(a)
    foot = max(0., 1-h/4.6)
    neck = sstep((h-9.2)/7.0)
    rim = max(0., (h-16.2)/2.25)
    rx = 4.35 + 1.83*foot**1.7 - 3.63*neck + 1.65*rim
    ry = (.048 + 3.53*math.sqrt(max(0., 1-foot**3))) * (1-.823*neck) + 1.10*rim
    fold = (.50*sin(11*a + h*.13 + .6*sin(3*a)) + .34*sin(17*a-h*.17)
            + .24*sin(23*a+h*.25) + .15*sin(31*a-h*.3))
    k = .014 + .06*foot + .205*sstep((h-7.4)/7) + .125*rim
    g = 1 + k*fold + .009*sin(5*a+1.7*h) + .008*sin(13*a-2.1*h)
    g = 1 + (g-1)*(.09+.91*sstep(h/.98))
    x = c*rx*g - .39*neck - rim*.34
    y = s*ry*g + .09*cos(3*a)*foot + .045*sin(1.8*h)*neck
    z = h + 3.05 + foot**2*(.42 - 1.05*c*c) + rim*(.45*sin(3*a)+.24*cos(5*a))
    return Vector((x, y, z))


def _filled_levels(lod):
    edge = 11.45
    levels = ([.014,.22,.75,1.6,3,4.6,7,8.5,10,edge] if lod else
              [.014,.06,.17,.34,.55,.82,1.15,1.5] + [1.9+i*(edge-1.9)/30 for i in range(31)])
    return levels


def _liquid(parent, lod, n):
    levels = _filled_levels(lod)
    edge = levels[-1]
    rings = [(h,1.,0.) for h in levels] + [(edge,r,d) for r,d in
             ((.986,-.055),(.941,-.11),(.82,-.134),(.55,-.135),(.18,-.135))]
    def point(i, j, tilt):
        h, r, dz = rings[j]
        a = tau*i/n
        p = _pouch(a, h)
        # Solve the contact line on the film, not on a constant-radius cup.
        slope = tilt * sstep((h-7.2)/(edge-7.2))
        for k in range(2):
            p = _pouch(a, h + slope*p.x*r)
        gap = .989 - (.024 if lod else 0)*sstep((h-7.2)/(edge-7.2))
        return (p.x*r*gap, p.y*r*gap, p.z+dz+.01+.032*max(0.,1-h/.51))
    body = K.loft([[point(i,j,0) for i in range(n)] for j in range(len(rings))],
                  _drink(), name='Kopi • liquid', sm=72, uv=True)
    _attach(parent, body, 'coffee')
    body.shape_key_add(name='Basis')
    for sign, label in ((1,'Rise right'),(-1,'Rise left')):
        key = body.shape_key_add(name=label)
        for k, p in enumerate(key.data):
            p.co = point(k % n, k // n, sign*.245)
    if lod:
        return
    # Fine crescent of light foam breaks along one side of the meniscus.
    rng = random.Random(22)
    bubbles = []
    for i in range(104):
        a = rng.uniform(3.35,5.86) if i < 82 else rng.uniform(0,tau)
        p = _pouch(a, edge)
        r = .024 + rng.random()**3*.090
        p.xy *= rng.uniform(.82,.967)
        p.z -= .121
        bubbles.append((tuple(p),r))
    froth = pearls(bubbles, 0, _stock('Kopi froth','#CD8852',.24,coat=.6,ao=.1),
                    'Kopi • foam', 2)
    _attach(parent, froth, 'foam')


def _straw(parent, lod):
    # A real bore and three narrow red longitudinal print stripes.
    straw = _stock('Straw','#FFFAEB',.28,coat=.32)
    stripe = _stock('Straw print','#EA3E2D',.29,coat=.35)
    bore = _stock('Straw bore','#A08772',.56)
    n = 15 if lod else 36
    stem = [(4.8,.307),(21.96,.307)]
    if not lod:
        stem += [(22+i*.088, .336 if i % 2 else .301) for i in range(15)]
    stem += [(23.30,.307),(27.15,.307),(27.19,.29),(27.19,.239),(27.14,.225),(4.8,.225)]
    def ring(h,r):
        theta = .252 + .22*sstep((h-22)/1.35)
        x = -.18+.257*(h-19.25)+max(h-22.67,0)*.25
        return [(x+r*cos(a)*cos(theta),-.10+r*sin(a),h-r*cos(a)*sin(theta))
                for a in [tau*i/n for i in range(n)]]
    o = K.loft([ring(h,r) for h,r in stem], straw, caps=False, sm=58, uv=True, name='Kopi • straw')
    o.data.materials.append(stripe)
    o.data.materials.append(bore)
    for p in o.data.polygons:
        row,col = divmod(p.index,n)
        if row >= len(stem)-2:
            p.material_index = 2
        elif col % (n//3) < n//12:
            p.material_index = 1
    _attach(parent,o)


def _raffia(parent, lod, colour):
    m = _stock('Raffia', colour, .32, sheen=.18, coat=.32)
    turns = 22 if lod else 72
    coil = [(-.39+.90*cos(a), .753*sin(a), 18.95+.72*i/turns+.048*sin(a))
            for i in range(turns+1) for a in [tau*3*i/turns]]
    knot = [(-.99,-.43,19.45),(-1.32,-.72,19.51),(-1.55,-.47,19.19),
            (-1.29,-.15,19.03),(-1.12,-.74,19.35),(-1.62,-.77,19.50),(-2.46,-.74,19.18)]
    # Pulled flat at the hook, then a slow twist down to the binding.
    _attach(parent,bars([(coil,.116),(_curve(knot,10 if lod else 26),.132)],m,6 if lod else 10,
                        'Kopi • three turns and knot',80))
    path = [(-1.29,-.48,19.34),(-1.89,-.51,21.7),(-1.07,-.21,25.46),
            (-.37,0,28.93),(-.23,0,29.24),(0,0,29.34),(.23,0,29.24),(.36,0,28.95),
            (.83,.32,25.3),(1.11,.63,21.31),(.26,.44,19.41)]
    pts = _curve(path, 24 if lod else 94)
    rings = []
    for i,p in enumerate(pts):
        axis = (Vector(pts[min(i+1,len(pts)-1)])-Vector(pts[max(i-1,0)])).normalized()
        a = Vector((0,1,0)).cross(axis).normalized()
        b = axis.cross(a)
        f = i/(len(pts)-1)
        angle = 1.07*sin(17*f+.4)+.38*sin(33*f)
        u,v = a*cos(angle)+b*sin(angle), b*cos(angle)-a*sin(angle)
        rings.append([Vector(p)+u*(.143*cos(t))+v*(.072*sin(t))
                      for t in [tau*j/6 for j in range(6)]])
    _attach(parent,K.loft(rings,m,name='Kopi • pink loop',sm=80,uv=True))


def kopi(lod=0, tie='#F22661', hook=True):
    """Hanging kopi. Hook centre at (0, 0, .87), optional brass counter hook."""
    root = _root('Kopi • dabao', .030)
    if hook:
        brass = _stock('Satin brass','#C49753', .29, metal=.92, coat=.18)
        enamel = _stock('Counter enamel','#236558', .29, coat=.58)
        path = [(-9,3.7,1),(-9,3.7,26.7)] + [
            (-6.6-2.4*cos(a),3.7,26.7+2.4*sin(a))
            for a in [pi/2*i/12 for i in range(1,13)]]
        path += [(-1.5,3.7,29.1)] + [(-1.5+1.5*sin(a),2.2+1.5*cos(a),29.1)
            for a in [pi/2*i/10 for i in range(1,11)]]
        path += [(0,.48,29.1),(0,0,29.04),(0,-.51,29.16),(0,-.9,29.55),(0,-1,29.98)]
        if lod:
            path = path[:2]+path[3:14:2]+path[14:25:2]+path[25:]
        _attach(root, bars([(path,.294)],
                           brass, 6 if lod else 16, 'Kopi • hook',78))
        _attach(root, pearls([path[-1]],.393,brass,'Kopi • hook end',2 if lod else 4))
        _attach(root, K.lathe([(0,0),(3.05,0),(3.15,.15),(3.12,.42),(2.93,.65),
                             (1.22,.82),(.77,1.06),(.57,1.75),(0,1.75)],
                            enamel,16 if lod else 64,(-9,3.7,0),'Kopi • foot'))
        _attach(root, K.lathe([(.3,1.45),(.69,1.45),(.69,1.76),(.48,1.87),(.42,2.73),(.29,2.79)],
                             brass,10 if lod else 40,(-9,3.7,0),'Kopi • ferrule'))
    pivot = _attach(root,K.group([],'Kopi • pivot',(0,0,29.05)),'swing')
    bag = _attach(pivot,K.group([],'Kopi • packet',(0,0,-29.05)))
    # Match folds vertex-for-vertex below the highest point of the slosh.
    n = 36 if lod else 120
    levels = [0]+_filled_levels(lod)
    if lod:
        levels = sorted(levels+[9.25,10.5,11.])
    levels += ([12,12.55,13.4,14.6,15.7,16.25,17.1,18.45] if lod else
               [levels[-1]+i*7/30 for i in range(1,31)])
    wrapper = K.loft([[_pouch(tau*i/n,h) for i in range(n)] for h in levels],
                     _film(), caps=False, name='Kopi • creased film',sm=76,uv=True)
    # Blender's normal repair on an open loft can choose the inside.
    if sum(p.normal.xy.dot(p.center.xy)*p.area for p in wrapper.data.polygons)<0:
        wrapper.data.flip_normals()
    _attach(bag, wrapper)
    seal = _stock('Heat weld','#CBDAE5',.28,coat=.31,alpha=.37,ao=0)
    def weld(u,v):
        p = _pouch(pi*u,0)
        p.z -= .295*v
        p.y += .12*sin(7*u)*v
        return p
    _attach(bag,skin(weld,n//2,2,seal,'Kopi • heat seal',uv=True))
    if not lod:
        rng = random.Random(27)
        drops = []
        for i in range(254):
            a,h = rng.uniform(0,tau),rng.uniform(1.2,12.95)
            r = .017 + .081*rng.random()**3
            p = _pouch(a,h) + Vector((cos(a),sin(a),0))*(r*.17)
            drops.append((tuple(p),r))
        dew = _stock('Condensation','#F9FCFF',.066,trans=.93,ior=1.333,coat=.32,ao=0)
        _attach(bag,pearls(drops,0,dew,'Kopi • condensation',2))
        seam = [([_pouch(a,h) for h in levels],.021) for a in (0,pi)]
        seam.append(([_pouch(tau*i/n,18.45) for i in range(n)],.036,True))
        _attach(bag,bars(seam,seal,5,'Kopi • folded edges'))
    _liquid(bag,lod,n)
    _straw(bag,lod)
    _raffia(bag,lod,tie)
    return _finish(root)


def swing(root, t, amount=1.):
    """Pendulum with a delayed free surface. amount=0 hangs at rest."""
    u = tau*t/1.62
    angle = .133*sin(u)*amount
    tilt = (.139*sin(u-.37)+.054*sin(2.87*u+.85))*amount
    for o in moving(root):
        role = o['street_role']
        if role == 'swing':
            o.rotation_euler = (.021*sin(u*1.3)*amount,angle,.044*cos(u)*amount)
        elif role == 'coffee':
            keys = o.data.shape_keys.key_blocks
            keys[1].value = max(0,tilt/.245)
            keys[2].value = max(0,-tilt/.245)
        elif role == 'foam':
            o.rotation_euler.y = -math.atan(tilt)
            o.location.x = 14.35*sin(-o.rotation_euler.y)
            o.location.z = 14.35*(1-cos(o.rotation_euler.y))
    return root


# 3  Lorong 6, not the little dragon at Lorong 1. Profile proportions and
# returns measured on orange.jpg (head), orange01 and e-tp-dragon-back.
# Coordinates below are elevation units. One square tessera = 4 units.
def _mosaic(colour):
    m = _stock('Mosaic',colour,.38,coat=.20,coat_rough=.26,ao=0)
    if m.get('glazed'):
        return m
    n, link = m.node_tree.nodes, m.node_tree.links.new
    uv = n.new('ShaderNodeTexImage')
    uv.image = bpy.data.images.load(os.path.join(K.HERE,'tex','street_things','tesserae.png'),
                                    check_existing=True)
    uv.image.colorspace_settings.name = 'Non-Color'
    channels = n.new('ShaderNodeSeparateXYZ')
    link(uv.outputs[0],channels.inputs[0])
    tint = n.new('ShaderNodeVectorMath')
    tint.operation = 'SCALE'
    tint.inputs[0].default_value = K.lin(colour)
    link(channels.outputs[0],tint.inputs['Scale'])
    cement = n.new('ShaderNodeMixRGB')
    link(channels.outputs[1],cement.inputs[0])
    link(tint.outputs[0],cement.inputs[1])
    cement.inputs[2].default_value = K.rgba('#D0BA99')
    bsdf = n['Principled BSDF']
    link(cement.outputs[0],bsdf.inputs['Base Color'])
    bevel = n.new('ShaderNodeBump')
    bevel.inputs['Distance'].default_value = .00048
    bevel.inputs['Strength'].default_value = .52
    link(channels.outputs[2],bevel.inputs['Height'])
    link(bevel.outputs[0],bsdf.inputs['Normal'])
    m['glazed'] = True
    return m


def _aggregate(name, scale, stops):
    m = _stock(name,stops[-1][1],.65,spec=.31,ao=0)
    if not m.get('aggregate'):
        n, link = m.node_tree.nodes,m.node_tree.links.new
        g = n.new('ShaderNodeTexNoise')
        g.inputs['Scale'].default_value = scale
        g.inputs['Detail'].default_value = 2.6
        link(n.new('ShaderNodeTexCoord').outputs['Object'],g.inputs[0])
        _ramp(m,g.outputs[0],stops)
        b = n.new('ShaderNodeBump')
        b.inputs['Distance'].default_value = .00054
        b.inputs['Strength'].default_value = .39
        link(g.outputs[0],b.inputs['Height'])
        link(b.outputs[0],n['Principled BSDF'].inputs['Normal'])
        m['aggregate'] = True
    return m


def _elevation(parent, name, poly, y, depth, material, hole=(), bevel=0, lod=0):
    """Extrude a profile in XZ. The eye is cut right through both cheeks."""
    import bmesh
    bm = bmesh.new()
    for path in (poly,hole):
        if not path:
            continue
        vs = [bm.verts.new((x,0,z)) for x,z in path]
        for i,v in enumerate(vs):
            bm.edges.new((vs[i-1],v))
    bmesh.ops.triangle_fill(bm,edges=list(bm.edges),use_beauty=True,use_dissolve=False)
    bm.verts.index_update()
    front = [tuple(v.index for v in f.verts) for f in bm.faces]
    edges = [(e.verts[0].index,e.verts[1].index) for e in bm.edges if e.is_boundary]
    vs = [v.co.copy() for v in bm.verts]
    bm.free()
    count = len(vs)
    verts = [(p.x,y+dy,p.z) for dy in (-depth/2,depth/2) for p in vs]
    faces = front + [tuple(i+count for i in f[::-1]) for f in front]
    faces += [(i,j,j+count,i+count) for i,j in edges]
    o = K.mesh(name,verts,faces,material,sm=0)
    if material.get('glazed'):
        uv = o.data.uv_layers.new(name='UVMap')
        for l in o.data.loops:
            px,_,pz = verts[l.vertex_index]
            uv.data[l.index].uv = (px/64,pz/64)
    if bevel and not lod:
        K.rounded(o,bevel,2,37)
    return _attach(parent,o)


def _twin(parent, obj, loc, angle=0.):
    o = obj.copy()
    K.link(o)
    o.parent = parent
    o.location = loc
    o.rotation_euler.z = angle
    return o


def _dragon_face(parent, stone, red, blue, lod):
    # Plot the profile from the top left of the elevation. White terrazzo
    # shows through the mosaic at the mouth, teeth, foreleg and two horns.
    def plot(coords):
        return [(x,576-y) for x,y in coords]
    def eye(r):
        return [(544+r*cos((i+.5)*pi/4),307+r*sin((i+.5)*pi/4)) for i in range(8)]
    shell = plot([(305,97),(358,93),(475,196),(514,195),(514,156),(560,152),
                  (663,238),(792,234),(838,267),(846,344),(775,497),(692,497),
                  (654,457),(604,457),(607,576),(456,576),(456,438),(364,352),
                  (364,214),(303,156)])
    cheek = plot([(315,105),(337,103),(410,170),(422,169),(466,207),(526,204),
                  (524,165),(535,164),(539,202),(547,202),(547,163),(557,162),
                  (682,271),(736,270),(752,247),(790,245),(826,275),(833,338),
                  (809,387),(735,388),(680,347),(632,347),(633,380),(662,397),
                  (692,397),(705,408),(773,429),(776,460),(764,485),(720,484),
                  (695,447),(655,446),(645,438),(589,437),(592,518),(567,518),
                  (547,491),(535,491),(535,558),(483,555),(467,538),(467,422),
                  (460,422),(460,395),(431,394),(431,378),(416,377),(377,338),
                  (401,313),(378,293),(394,274),(431,273),(443,255),(405,224),
                  (391,224),(311,151)])
    inner = plot([(376,227),(468,310),(517,334),(630,337),(672,352),(723,375),
                  (789,375),(766,431),(704,431),(666,399),(593,401),(521,401),
                  (418,353),(376,338)])
    ring = _mosaic('#502E32')
    for side in (-1,1):
        def face(label,poly,y,depth,mat,hole=(),b=0):
            return _elevation(parent,'Dragon • '+label,poly,side*(y+25),depth,mat,hole,b,lod)
        face('terrazzo cheek',shell,140,24,stone,eye(28),2.4)
        face('vermilion scales',cheek,152.45,1.5,red,eye(48))
        face('octagonal reveal',eye(48.2),152.4,1.45,ring,eye(42.5))
        face('cobalt lining',inner,127.6,1.4,blue)
        if not lod:
            face('inside foreleg',plot([(470,460),(589,460),(591,564),(470,564)]),
                 127.6,1.4,blue)
    def slab(label,x,z,w,h,m,depth=310):
        return _attach(parent,K.box((w,depth,h),(x,0,z),m,0 if lod else 2.4,
                                     seg=2,name='Dragon • '+label))
    slab('lookout floor',600,207,440,29,stone)
    slab('nose sill',812,231,52,25,stone)
    slab('nose lintel',811,297,49,22,stone)
    # Six red breeze blocks across the recessed opening of the nose.
    brick = _stock('Glass block','#C4492C',.28,coat=.49)
    for side in (-1,1):
        _attach(parent,K.box((48,73,58),(812,side*119,248),stone,0 if lod else 2,2,
                             name='Dragon • nose return'))
    block = _attach(parent,K.box((23,25,38),(809,-69,257),brick,0 if lod else 1.8,2,
                                 name='Dragon • red glass'))
    for i in range(1,6):
        _twin(parent,block,(809,-69+i*27.6,257))


def _slides(parent, stone, red, blue, lod):
    # Two open flumes off the landing, either side of the first hoops.
    wall = [(56,0),(56,48),(107,61),(261,144),(292,144),(345,190),
            (385,190),(443,240),(468,224),(375,98),(334,98),(304,67),(304,0)]
    inset = [(68,0),(68,32),(273,132),(304,132),(347,177),(379,177),
             (432,218),(441,211),(368,110),(329,110),(292,72),(292,0)]
    for side in (-1,1):
        for j,cy in enumerate((85,165)):
            _elevation(parent,'Dragon • flume parapet',wall,cy*side,16,stone,bevel=2.1,lod=lod)
            _elevation(parent,'Dragon • flume tiles',inset,cy*side+side*8,1.6,
                       red if j else blue,lod=lod)
        rows = []
        for x,z in _curve([(57,17),(93,20),(126,31),(181,63),(327,150),
                           (397,202),(429,230),(459,236)],10 if lod else 36):
            rows.append([(x,side*125+y,z+dz) for y,dz in
                         ((-34,2),(-27,.3),(0,0),(27,.3),(34,2),(34,-15),(-34,-15))])
        _attach(parent,K.loft(rows,stone,name='Dragon • polished chute',sm=52,uv=True))


def _ribcage(parent, stone, red, blue, lod):
    # Open along the crown. Frames stay vertical round the two bends.
    from models.orkit import along
    route = [(398,-24,290),(266,-21,266),(76,1,271),(-156,-69,318),(-340,-47,329),
             (-470,99,304),(-518,315,297),(-435,491,296),(-298,557,293),
             (-93,557,289),(90,525,270),(210,476,225),(270,445,162),(324,420,87),(388,399,58)]
    path = along(_curve(route,240))
    def frame(t):
        p = Vector(path(t))
        d = Vector(path(min(1,t+.002))) - Vector(path(max(0,t-.002)))
        return p,Vector((-d.y,d.x,0)).normalized()
    def pt(f,a,r=55.):
        p,across = f
        return p + across*(sin(a)*r) - Vector((0,0,r*cos(a)))
    palette = ['#F8F3E8','#116FB3','#00785D','#D5352D','#2CA9D0','#FFF7ED','#915138']
    paints = [_stock('Ring enamel',c,.34,coat=.41,coat_rough=.21,bump=.009,bump_scale=.39) for c in palette]
    nr,seg,sides = (37,9,4) if lod else (147,18,6)
    def colour(t):
        return (6+round(t*18))%7 if t<.90 else 0
    seen = {}
    for i in range(nr+1):
        t = i/nr
        p,norm = frame(t)
        k = colour(t)
        # Reuse one mesh per colour and hoop shape.
        phase = min(4, int(sstep((t-.86)/.09)*5))
        key = k,phase
        amax = 2.47 - phase*.273
        theta = math.atan2(-norm.x,norm.y)
        if key in seen:
            _twin(parent,seen[key],p,theta)
        else:
            hoop = [(0,55*sin(a),-55*cos(a)) for a in
                    [lerp(-amax,amax,q/seg) for q in range(seg+1)]]
            o = bars([(hoop,3.75 if lod else 2.55)],paints[k],sides,'Dragon • steel hoop',100)
            seen[key] = _attach(parent,K.at(o,p,(0,0,theta)))
    rails = []
    for a in (-2.47,2.47,-.53,.53):
        if lod and abs(a)<1:
            continue
        rail = []
        steps = 25 if lod else 126
        for j in range(steps+1):
            t = j/steps
            phi = a if abs(a)<1 else a*(1-.442*sstep((t-.86)/.09))
            rail.append(pt(frame(t),phi,56))
        rails.append((rail,3.2))
    rail_sides = 4 if lod else 7
    spine = bars(rails,paints[0],rail_sides,'Dragon • long rails',86)
    for m in paints[1:]:
        spine.data.materials.append(m)
    for f in spine.data.polygons:
        station = (f.index%(steps*rail_sides+2))//rail_sides
        f.material_index = colour((station+.5)/steps)
    _attach(parent,spine)

    # Splayed piers in white terrazzo, inset blue and orange panels.
    for i,t in enumerate((.125,.267,.413,.558,.71,.835)):
        p,norm = frame(t)
        h = p.z-51
        pier = _attach(parent,K.group([],'Dragon • pier',(p.x,p.y,0),
                                     (0,0,math.atan2(norm.y,norm.x))))
        _elevation(pier,'Dragon • trestle',[(-67,0),(67,0),(37,h),(-37,h)],
                   0,31,stone,bevel=2,lod=lod)
        for side in (-1,1):
            _elevation(pier,'Dragon • trestle tiles',[(-55,0),(55,0),(27,h-9),(-27,h-9)],
                       15.7*side,1.3,blue if i%2 else red,lod=lod)
    tail = _attach(parent,K.group([],'Dragon • tail',(205,478,0),(0,0,-.381)))
    for s in (-1,1):
        _elevation(tail,'Dragon • tail return',[(-48,0),(-48,231),(39,224),(147,120),
                   (209,90),(209,0)],s*61,20,stone,bevel=2,lod=lod)
        _elevation(tail,'Dragon • tail flash',[(-34,0),(-34,210),(22,208),(42,180),
                   (80,165),(126,108),(165,78),(78,85),(114,53),(17,77),(31,0)],
                   s*71,1.5,red,lod=lod)
    _attach(tail,K.box((65,110,10),(200,0,2),stone,0 if lod else 3,2,name='Dragon • runout'))

    # Ladder runs beside the mouth of the tunnel, between the chutes.
    ladder = _attach(parent,K.group([],'Dragon • ladder',(248,52,0),(0,0,pi/2)))
    for i in range(10):
        pos = (0,-14.8*i,11+i*23.5)
        _attach(ladder,K.box((49,19,5),pos,paints[(i//2)%5],0 if lod else 1.5,2,
                             name='Dragon • tread'))
    for s in (-1,1):
        posts = [((s*24,9,0),(s*24,-147,235)),((s*24,9,52),(s*24,-147,287)),
                 ((s*24,9,0),(s*24,9,52)),((s*24,-147,235),(s*24,-147,287))]
        _attach(ladder,bars([(p,3.7) for p in posts],paints[1],5 if lod else 9,
                            'Dragon • ladder rail'))


def _sand(parent,lod):
    from models.orkit import outline
    sand = _aggregate('Fine sand',.61,[(.23,'#A67F51'),(.45,'#EAD4AE'),
                    (.66,'#FAECCE'),(.8,'#FFEDD0')])
    path = outline(804,478,4.5,140,201)
    n = 32 if lod else 94
    rings = []
    for r,z in ([(.02,3),(.91,3),(.99,1),(1,-12),(.997,-26)] if lod else
                [(j/22,2) for j in range(1,22)]+[(.986,1),(.998,-2),(1,-7),(1,-21),(.994,-26)]):
        row = []
        for j in range(n):
            x,y = path(j/n)
            x,y = 140+(x-140)*r,201+(y-201)*r
            height = z + (1+sin(.051*x)*cos(.027*y)+.72*sin(.075*y+.044*x))*(z>0)
            row.append((x,y,height))
        rings.append(row)
    _attach(parent,K.loft(rings,sand,name='Dragon • sand',sm=60))
    if lod:
        return
    # Porcelain kerb with the intermittent blue bands of the sandpit.
    from models.orkit import tile
    verts,faces,indices = [],[],[]
    def corner(u,inset):
        p = Vector(path(u))
        tangent = Vector(path(u+.0002))-Vector(path(u-.0002))
        return p+Vector((-tangent.y,tangent.x)).normalized()*inset
    for j in range(95):
        a,b = (j+.007)/95,(j+.993)/95
        quad = [corner(a,-1),corner(b,-1),corner(b,17),corner(a,17)]
        corners,polys = tile(quad,-24,8,c=1.1)
        start = len(verts)
        verts.extend(corners)
        faces.extend(tuple(idx+start for idx in poly) for poly in polys)
        indices.extend([int(j%19 in (0,2))]*len(polys))
    kerb = K.mesh('Dragon • tiled kerb',verts,faces,_stock('Kerb','#EAE6DA',.58),sm=30)
    kerb.data.materials.append(_stock('Kerb','#7E9DB7',.51))
    kerb.data.polygons.foreach_set('material_index',indices)
    _attach(parent,kerb)
    # Small drifts in the sheltered parts of the sandpit.
    rng = random.Random(123)
    spots = []
    for x,y in ((540,-180),(-337,-163),(0,252),(370,538),(-560,197),(219,-185)):
        for i in range(22):
            spots.append(((x+rng.gauss(0,39),y+rng.gauss(0,16),3.2),rng.uniform(.57,1.83)))
    from models.orkit import balls
    _attach(parent,balls(spots,1,sand,'Dragon • scattered sand',1))


def dragon(lod=0, sand=True):
    """Toa Payoh, Lorong 6. Width 2.25, height .71 with sand."""
    root = _root('Toa Payoh • dragon playground', .0014)
    parent = _attach(root,K.group([],'Dragon • plinth',(-140,-201,26 if sand else 0)))
    stone = _aggregate('Terrazzo',.49,[(.26,'#746354'),(.34,'#A89888'),(.39,'#D8D0BD'),
                        (.53,'#F3EEDF'),(.74,'#FFFAEE')])
    red,blue = _mosaic('#E44721'),_mosaic('#314491')
    _dragon_face(parent,stone,red,blue,lod)
    _slides(parent,stone,red,blue,lod)
    _ribcage(parent,stone,red,blue,lod)
    if sand:
        _sand(parent,lod)
    return _finish(root)


# 2  A single packet on the table. The hall's table uses the same red
# and the same spacing. This close version adds the welded spider below.
def _marble():
    m = _stock('White laminate','#EFE9E1',.29,coat=.44,coat_rough=.17,ao=0)
    if m.get('veined'):
        return m
    n,link = m.node_tree.nodes,m.node_tree.links.new
    axes = n.new('ShaderNodeVectorMath')
    axes.operation = 'MULTIPLY'
    axes.inputs[1].default_value = (.93,2.16,1.)
    link(n.new('ShaderNodeTexCoord').outputs['Generated'],axes.inputs[0])
    grain = n.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 2.64
    grain.inputs['Detail'].default_value = 6
    grain.inputs['Distortion'].default_value = 1.34
    link(axes.outputs[0],grain.inputs[0])
    _ramp(m,grain.outputs[0],[(.28,'#F8F6EB'),(.38,'#E7E5DF'),(.413,'#D6D7D6'),
        (.42,'#B5B9B6'),(.432,'#E6E5E0'),(.481,'#F2F1E9'),(.55,'#FCFAF1'),
        (.602,'#F0EBE4'),(.62,'#DAD7CD'),(.64,'#F2F0E7')])
    m['veined'] = True
    return m


def _packet(parent, z, lod):
    packet = _attach(parent,K.group([],'Chope • pocket tissues',(0,0,z),(0,0,.28)))
    white = _stock('Wrapper','#F5F9F4',.26,coat=.56)
    ink = _stock('Wrapper blue','#169ABD',.24,coat=.46)
    light = _stock('Wrapper pale blue','#7EDDE6',.31,coat=.47)
    paper = _stock('Folded tissue','#FCF9F0',.81,sheen=.27,bump=.11,bump_scale=14)
    # The two end seals flatten to a wavy single layer. A white panel runs
    # down the back. Blue print and a curved tear-away flap on the top.
    profile = [(-3.22,-1.31),(-2.85,-1.54),(2.85,-1.54),(3.22,-1.31),
               (3.34,-.88),(3.34,.92),(3.19,1.32),(2.84,1.51),
               (1.8,1.57),(0,1.59),(-1.8,1.57),(-2.84,1.51),(-3.19,1.32),
               (-3.34,.92),(-3.34,-.88)]
    rings = []
    steps = 12 if lod else 48
    for i in range(steps+1):
        x = (2*i/steps-1)*7.74
        end = sstep((abs(x)-5.77)/1.42)
        row = []
        for j,(y,h) in enumerate(profile):
            f = sin(y*4.7+2*x)*.12 + sin(y*1.85-2.56*x)*.14
            row.append((x+.11*end*cos(y*6.5),y*(1+.068*end)+.045*sin(x*2.57+j),
                        1.56+h*(1-.948*end)+end*f+.02*sin(j+x*5.3)))
        rings.append(row)
    o = _attach(packet,K.loft(rings,white,sm=58,uv=True,name='Chope • crimped wrapper'))
    o.data.materials.append(ink)
    o.data.materials.append(light)
    for face in o.data.polygons:
        i,j = divmod(face.index,len(profile))
        x = 2*(i+.5)/steps-1
        if i < steps and (j<6 or j>11 or .41 < abs(x+.14*cos(j*1.3)) < .88):
            face.material_index = 2 if j in (6,11) or abs(x)>.85 else 1
    # A little of the top tissue has lifted with the resealable tab.
    _attach(packet,K.box((7.9,2.46,.22),(.25,0,3.05),light,.10,2,name='Chope • pull tab'))
    _attach(packet,K.box((6.7,.75,.14),(.22,.05,3.25),ink,.065,2,name='Chope • slit'))
    def tissue(u,v):
        return (-2.8+u*5.93+.27*v*sin(8*u),
                .18-v*1.51+.31*v*sin(u*7.4),
                3.39+v*(1.4+.46*sin(4.14*u)+.21*sin(15*u))-.91*v**3+.18*sin(24*u)*v)
    o = skin(tissue,8 if lod else 28,3 if lod else 10,paper,'Chope • first sheet',uv=True)
    _attach(packet,o)
    if not lod:
        o.modifiers.new('Paper thickness','SOLIDIFY').thickness = .033
        crimp = [([(x,y,1.56+.12*sin(y*4.7+2*x)+.14*sin(y*1.85-2.56*x)+.085)
                   for y in [i*.14 for i in range(-24,25)]],.037)
                 for s in (-1,1) for x in (s*7.35,s*7.53)]
        _attach(packet,bars(crimp,white,5,'Chope • crimp ribs'))


def chope(lod=0, colour='#DC3927', seats=4):
    """Fixed red stools and a single packet. Front of the table at -Y."""
    from models import hawker
    root = _root('Hawker • taken',.00505)
    steel = _stock('Brushed steel','#A7ACAE',.38,metal=.84,coat=.15)
    rubber = _stock('Seat gasket','#353639',.64)
    seat = _stock('Moulded polypropylene',colour,.32,coat=.47,coat_rough=.17,bump=.009,bump_scale=3.5)
    n = 18 if lod else 108
    height, radius = 71., 52.
    reach = radius*hawker.RR/hawker.RT_
    rs = radius*hawker.RS/hawker.RT_
    def spin(name,profile,m,segments=n,loc=(0,0,0)):
        if lod:
            samples = {'laminate':(0,1,2,4,7), 'rolled edge':(0,2,3,5),
                       'pedestal':(0,1,5,6,9,10), 'socket':(0,1,4,5,7,9),
                       'seat shell':(0,1,3,4,6,9)}
            profile = [profile[j] for j in samples[name]]
        o = K.lathe(profile,m,segments,loc,name='Hawker • '+name,sm=52)
        return _attach(root,o)
    spin('laminate', [(0,66),(51,66),(51.94,66.9),(52,69.7),
                       (51.82,70.49),(51.29,70.91),(50.4,height),(0,height)],_marble())
    spin('rolled edge',[(50.4,65.5),(51.4,65.5),(52.04,66.1),(52.08,67.34),
                        (51.8,67.66),(51.46,67.52)],steel)
    if not lod:
        spin('under rim',[(48,64.8),(50,64.8),(51,65.35),(51,66),(48,66)],rubber)
    spin('pedestal',[(0,0),(13,0),(13,1.1),(12,1.84),(7.6,2.8),(6,4.9),
                      (6,60),(8,62),(23,64),(23,66),(0,66)],steel,14 if lod else 56)
    # One leg assembly, instanced radially. The arm joins both uprights.
    assembly = []
    div = 9 if lod else 46
    for name,prof,m in (
        ('socket',[(0,0),(9.7,0),(9.6,1.25),(6,2.6),(4.1,4.35),
                   (4.1,36.8),(6.4,38.4),(12.2,39.1),(12.2,40.3),(0,40.3)],steel),
        ('seat shell',[(0,39.46),(rs*.86,39.46),(rs*.96,40.05),(rs,41.3),
                       (rs,44.82),(rs*.98,45.8),(rs*.925,46.35),(rs*.78,46.5),
                       (rs*.44,45.93),(0,45.54)],seat),
        ('undershell',[(9.8,38.87),(12.05,38.87),(12.84,39.48),(12.5,39.85),(10,39.85)],rubber)):
        if not lod or name != 'undershell':
            assembly.append(spin(name,prof,m,div,(reach,0,0)))
    assembly.append(_attach(root,K.box((reach-5,5.3,6.8),((reach+5)/2,0,4.8),
                                       steel,.96,1 if lod else 3,name='Hawker • radial strut')))
    assembly.append(_attach(root,bars([([(4,0,45),(31,0,65)],2.12)],steel,
                                      6 if lod else 12,'Hawker • gusset')))
    if not lod:
        bolts = [(reach+7.82*cos(i*tau/4+.78),7.82*sin(i*tau/4+.78),2) for i in range(4)]
        assembly.append(_attach(root,pearls(bolts,.66,steel,'Hawker • fasteners',2)))
        ribs = [([(reach+12.4*cos(a),12.4*sin(a),39.36),
                  (reach+16.38*cos(a),16.38*sin(a),40.18)],.37)
                for a in [i*tau/12 for i in range(12)]]
        assembly.append(_attach(root,bars(ribs,seat,6,'Hawker • moulded ribs')))
    for j in range(1,seats):
        phi = j*tau/seats
        for o in assembly:
            x,y,z = o.location
            _twin(root,o,(x*cos(phi)-y*sin(phi),x*sin(phi)+y*cos(phi),z),phi)
    _packet(root,height,lod)
    return _finish(root)


# 5  Keep the actual Orchard Road body and the River boat. The source
# libraries are the usual out/vehicles.blend and out/boats.blend. Work on
# private copies only. Fallback to the original constructors on a clean build.
def _source(library, prefix):
    path = os.path.join(K.OUT,library+'.blend')
    if os.path.isfile(path):
        with bpy.data.libraries.load(path) as (src,dst):
            dst.objects = [next(n for n in src.objects if n.split('.')[0] == prefix)]
        obj = K.link(dst.objects[0])
        K.at(obj)
    elif library == 'boats':
        from models import boats
        obj = boats.bumboat(prefix.split('-')[1])
    else:
        from models import vehicles
        obj = vehicles.bus()
    for slot in obj.material_slots:
        m = slot.material
        original = m.name.rsplit('.',1)[0] if m.name[-4:-3]=='.' and m.name[-3:].isdigit() else m.name
        other = bpy.data.materials.get(original)
        if other is not None and other != m:
            slot.material = other
    # The merge utility allocates a blank UV layer for each baked mesh.
    while obj.data.uv_layers:
        obj.data.uv_layers.remove(obj.data.uv_layers[0])
    return obj


def _parts(mesh, bm):
    """Connected components of the baked model, independent of vertex order."""
    seen = set()
    for start in bm.verts:
        if start in seen:
            continue
        component = [start]
        seen.add(start)
        for v in component:
            for e in v.link_edges:
                w = e.other_vert(v)
                if w not in seen:
                    seen.add(w)
                    component.append(w)
        if not start.link_faces:
            continue
        material = mesh.materials[start.link_faces[0].material_index]
        box = [(min(q),max(q)) for q in zip(*(p.co for p in component))]
        centre = tuple((a+b)/2 for a,b in box)
        span = tuple(b-a for a,b in box)
        yield material.name,centre,span,component


def _simplify(o, bm, angle, target):
    import bmesh
    bmesh.ops.dissolve_limit(bm,angle_limit=math.radians(angle),
                             verts=list(bm.verts),edges=list(bm.edges),
                             delimit={'MATERIAL','SHARP'})
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    # Use the same reduced topology for render, export and the next instance.
    count = len(o.data.loop_triangles)
    if count > target:
        dec = o.modifiers.new('Reduce hidden detail','DECIMATE')
        dec.ratio = target/count
        dec.use_collapse_triangulate = True
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg)
        o.modifiers.clear()
        o.data = me
    o.data.name = o.name
    _uv(o)
    return o


def _lamps(shell):
    # Object colour is an instance control. No global change to the film's
    # night setting when just one vehicle's driving lights are switched on.
    for slot in shell.material_slots:
        m = slot.material
        if not m.name.startswith(('v-head','v-tail')):
            continue
        key = 'Street • ' + m.name
        if key not in bpy.data.materials:
            lamp = m.copy()
            lamp.name = key
            n,link = lamp.node_tree.nodes,lamp.node_tree.links.new
            channel = n.new('ShaderNodeSeparateXYZ')
            link(n.new('ShaderNodeObjectInfo').outputs['Color'],channel.inputs[0])
            power = n.new('ShaderNodeMath')
            power.operation = 'MULTIPLY'
            power.inputs[1].default_value = 7.5 if 'head' in key else 3.8
            link(channel.outputs[0],power.inputs[0])
            link(power.outputs[0],n['Principled BSDF'].inputs['Emission Strength'])
        slot.material = bpy.data.materials[key]
    shell['tint'] = True


# (door centre, clear width), kerb = +Y, nose = +X
_DOORS = ((.22325,.0435),(.004,.060))


def _coachwork(lod):
    import bmesh
    body = _source('vehicles','bus')
    body.name = 'Bus • coachwork'
    bm = bmesh.new()
    bm.from_mesh(body.data)
    remove = []
    for name,(x,y,z),(w,d,h),verts in _parts(body.data,bm):
        wheel = (abs(y)>.04 and z<.049 and abs(z-.0275)<.015 and w<.060
                 and min(abs(x-c) for c in (.168,-.122,-.182))<.017)
        door = (y>.073 and z<.14 and d<.004 and
                any(abs(x-c)<width/2 and w<width+.003 for c,width in _DOORS))
        detail = lod and (name.startswith(('v-seam','v-rubber','v-line','metal-')) or
                          max(w,d,h)<.014 and not name.startswith(('v-head','v-tail')))
        if wheel or door or detail or name.startswith('v-blind'):
            remove.extend(verts)
    bmesh.ops.delete(bm,geom=remove,context='VERTS')
    # Cut the green flank at the real jambs and sill. Back each cut with
    # a recessed, lined vestibule so the step and stanchions can be seen.
    def panels():
        return [f for f in bm.faces if f.material_index == 0 and
                all(v.co.y>.07 for v in f.verts) and f.calc_center_median().z < .18]
    for axis,q in ((2,.026),(2,.134),*((0,c+d*w/2) for c,w in _DOORS for d in (-1,1))):
        faces = panels()
        g = set(faces)
        for f in faces:
            g.update(f.edges)
            g.update(f.verts)
        xyz = Vector((0,0,0))
        xyz[axis] = 1
        bmesh.ops.bisect_plane(bm,geom=list(g),plane_co=xyz*q,plane_no=xyz,dist=1.e-7)
    cuts = []
    for face in panels():
        x,y,z = face.calc_center_median()
        if .026<z<.134 and any(abs(x-c)<w/2 for c,w in _DOORS):
            cuts.append(face)
    bmesh.ops.delete(bm,geom=cuts,context='FACES')
    _lamps(body)
    return _simplify(body,bm,7 if lod else .65, 3250 if lod else 35900)


def _wheels(root,lod,mats):
    if not lod:
        from models import vehicles
        master = vehicles.wheel(.0275,.022,mats,'bus',seg=24)
        if master.data.uv_layers:
            master.data.uv_layers.remove(master.data.uv_layers[0])
    else:
        prof = [(0,-.010),(.025,-.010),(.0275,-.008),(.0275,.008),(.024,.011),
                (.017,.011),(.014,.009),(.007,.011),(0,.011)]
        master = K.lathe(prof,mats['tyre'],12,name='Bus • wheel')
        master.data.materials.append(mats['rim'])
        for face in master.data.polygons:
            face.material_index = int(face.center.z>.008 and math.hypot(*face.center.xy)<.017)
    master.name = 'Bus • wheel'
    for i,x in enumerate((.168,-.122,-.182)):
        for side in (1,-1):
            wheel = master if i==0 and side==1 else K.link(master.copy())
            K.at(wheel,(x,.0655*side,.0275),(-side*pi/2,0,0))
            _attach(root,wheel,'wheel')


def _entrance(root, idx, lod, mats):
    c,w = _DOORS[idx]
    trim = mats['trim']
    yellow = _stock('Grab poles','#F7BC32',.32,coat=.51)
    well = _stock('Vestibule','#273D48',.60)
    window = _stock('Door glazing','#203843',.107,coat=.77)
    def panel(parent,label,size,loc,m,r=.0007):
        return _attach(parent,K.box(size,loc,m,0 if lod else r,2,
                                      name='Bus • '+label))
    panel(root,'stepwell',(w,.003,.110),(c,.022,.025),well)
    panel(root,'tread',(w+.002,.054,.006),(c,.049,.0204),trim)
    panel(root,'sill',(w,.003,.002),(c,.075,.0254),yellow)
    panel(root,'soffit',(w,.052,.003),(c,.049,.1335),trim)
    for side in (-1,1):
        x = c+side*w/2
        panel(root,'door jamb',(.002,.054,.111),(x,.049,.024),trim)
        panel(root,'bright edge',(.0016,.002,.11),(x,.076,.025),mats['wire'])
        door = _attach(root,_root('Bus • door'),'door')
        door['side'],door['entry'] = side,idx
        panel(door,'rubber seal',(w*.495,.0035,.106),(0,0,.027),trim)
        panel(door,'window',(w*.397,.0018,.090),(0,.0018,.036),window,.00085)
        if lod:
            continue
        panel(door,'push bar',(.00165,.0023,.043),(-side*w*.119,.0039,.054),yellow)
        panel(door,'toe plate',(w*.393,.0011,.004),(0,.0019,.030),mats['wire'])
        a = x-side*.006
        _attach(root,bars([([(a,.046,.026),(a,.046,.131)],.00125)],yellow,9,'Bus • pole'))
        panel(root,'fare reader',(.009,.007,.014),(a,.049,.068),mats['wire'])
        panel(root,'tap pad',(.007,.002,.008),(a,.052,.072),mats['glass'])
    if not lod:
        panel(root,'second step',(w,.027,.006),(c,.037,.026),mats['wire'])
        panel(root,'step edge',(w,.003,.0015),(c,.05,.031),yellow)


def bus(lod=0, doors=0., lights=.14):
    """Same size and axles as vehicles.bus(), no operator marks or blind art."""
    from models import vehicles
    root = _root('City • double decker')
    mats = vehicles.mats()
    _attach(root,_coachwork(lod),'lights')
    _wheels(root,lod,mats)
    for j in range(2):
        _entrance(root,j,lod,mats)
    drive(root,0,doors,lights)
    return _finish(root)


def drive(root, distance=0., doors=0., lights=.14):
    """Travel in local board units, doors and lights in [0,1]. Move root separately."""
    for o in moving(root):
        role = o['street_role']
        if role == 'wheel':
            o.rotation_euler.y = distance/.0275
        elif role == 'lights':
            o.color = (max(0,min(lights,1)),1,1,1)
        elif role == 'door':
            idx,d = o['entry'],o['side']
            c,w = _DOORS[idx]
            if idx:
                # Rear plug doors first clear the body and then slide apart.
                o.location = (c+d*w*(.25+.52*sstep((doors-.16)/.84)),
                              .076+.007*sstep(doors/.23),0)
            else:
                # Inward-swinging front pair.
                phi = sstep(doors)*pi*.484
                o.rotation_euler.z = d*phi
                o.location = (c+d*(w*.5-.002*sstep(doors)-w*.25*cos(phi)),
                              .076-w*.25*sin(phi)-.003*sstep(doors),0)
    return root


def bus_stop(lod=0):
    """Orchard Road shelter, benches and blue bus flag. Kerb is on -Y."""
    from models import orchard
    root = _root('City • bus stop')
    steel = _stock('Galvanised posts','#B9BFC4',.36,metal=.84)
    teal = _stock('Stop enamel','#185365',.35,coat=.4)
    white = _stock('Shelter','#F5F3EA',.34,coat=.32)
    blue = _stock('Bus flag','#167FA7',.32,coat=.45)
    green = _stock('Service slat','#C7E34D',.32,coat=.31)
    grey = _stock('Roof seam','#858C92',.45)
    glass = _stock('Information panel','#B7D0CA',.28,coat=.63)
    M = dict(white=white,band=teal,green=green,paper=white,roof=white,grey=grey,
             steel=steel,joint=grey,granite=K.clay('#908F88',bump_scale=135),
             ad1=glass,ad2=glass,tube=K.lamp('#FFF6E4',glow_k=.36,night_glow=8))
    # Keep the shelter itself. Replace the miniature's plain edge-on flag.
    shelter = orchard.shelter(M)
    for o in shelter:
        if o.location.x<-.30 or (lod and (o.dimensions.x<.003 or o.dimensions.z<.009)):
            K.retire(o)
            continue
        o.location.z -= orchard.WALK
        o.name = 'Stop • '+('bench' if o.data.materials[0]==M['granite'] else 'shelter')
        if lod:
            o.modifiers.clear()
        _attach(root,o)
    pole = _attach(root,K.group([],'Stop • flag',(-.319,-.062,0),(0,0,.35)))
    def plate(name,x,z,w,h,depth,m,y=0,r=.0011):
        return _attach(pole,K.box((w,depth,h),(x,y,z),m,0 if lod else r,
                                  seg=2,name='Stop • '+name))
    plate('spine',0,0,.053,.285,.012,teal)
    for s in (-1,1):
        plate('post',s*.028,0,.007,.287,.016,steel)
    plate('cap',0,.284,.065,.0035,.017,steel)
    plate('symbol field',0,.22,.05,.049,.0022,blue,-.0063)
    plate('information band',0,.204,.05,.012,.002,blue,-.0063)
    plate('name band',0,.197,.050,.006,.002,glass,-.0063)
    if lod:
        plate('services',0,.146,.05,.043,.002,green,-.0063)
    else:
        for i in range(4):
            for j in range(3):
                plate('service slat',(j-1)*.01665,.145+i*.0113,.016,.0108,.002,
                      green if i or j==0 else white,-.0064,.00035)
        plate('route case',0,.041,.045,.081,.003,steel,-.006)
        plate('route sheet',0,.043,.041,.076,.002,glass,-.0076)
    # Pictogram only, no branding, lettering, route numbers or decoration.
    plate('bus silhouette',0,.228,.024,.030,.002,white,-.008,.001)
    plate('windscreen',0,.24,.019,.012,.001,blue,-.0092)
    plate('blind',0,.254,.011,.002,.001,blue,-.0092)
    for side in (-1,1):
        plate('tyre',side*.008,.225,.004,.005,.0015,white,-.008)
        plate('headlight',side*.007,.232,.004,.003,.001,blue,-.0092)
    return _finish(root)


# 4  Boat Quay. Water at z=0, never parent the wake to the rocking hull.
def _waterline(parent,lod):
    froth = _stock('Broken water','#ECFFF6',.25,coat=.41,ao=0)
    ridge = _stock('Bow crest','#8CD6D7',.16,coat=.72,ao=0)
    rng = random.Random(129)
    wash = _attach(parent,_root('River • wake'),'wake')
    strips = []
    spray = []
    for s in (1,-1):
        def wave(u,v):
            x = .422 - u*1.09
            y = .026+.102*(1-math.exp(-u*7))+.085*u+.005*sin(21*u)
            width = (.01+.048*u)*sin(pi*u)**.66
            z = .001+.009*(1-v)**2*(1-.6*u)*sin(pi*u)**.45
            return (x,s*(y+width*v),z)
        _attach(wash,skin(wave,13 if lod else 70,2 if lod else 5,ridge,'River • pressure wave',uv=True))
        for a,b in ((0,.30),(.325,.425),(.51,.80),(.88,.99)):
            m = 6 if lod else 22
            pp,rr = [],[]
            for j in range(m+1):
                u = lerp(a,b,j/m)
                p = Vector(wave(u,.11+.095*sin(63*u)))
                pp.append(p)
                rr.append(.0005+.0041*sin(j*pi/m)**.58*(.72+.23*sin(u*83)))
            strips.append((pp,rr))
        if lod:
            continue
        for j in range(79):
            u = rng.random()
            p = Vector(wave(u,rng.random()**2))
            spray.append((tuple(p),rng.uniform(.0007,.0035)))
        for j in range(6):
            start = rng.uniform(-.52,-.435)
            end = start-rng.uniform(.08,.228)
            y = s*rng.uniform(.019,.10)
            path = [(lerp(start,end,u),y+.005*sin(9*u)+s*.024*u,.002+.0015*sin(15*u))
                    for u in [j/12 for j in range(13)]]
            strips.append((path,[.0003+.004*sin(pi*j/12) for j in range(13)]))
    _attach(wash,bars(strips,froth,4 if lod else 6,'River • foam',75))
    if spray:
        from models.orkit import balls
        _attach(wash,balls(spray,0,froth,'River • spray',1))


def bumboat(lod=0, colour='green', wake=True):
    """River cruise. Same waterline, painted bow and launch as boats.bumboat."""
    import bmesh
    root = _root('River • bumboat')
    ship = _attach(root,_root('River • launch'),'float')
    body = _source('boats','bumboat-'+colour)
    body.name = 'River • hull and cabin'
    bm = bmesh.new()
    bm.from_mesh(body.data)
    remove,tyres,lamps = [],[],[]
    for name,centre,(w,d,h),verts in _parts(body.data,bm):
        x,y,z = centre
        if name.startswith('lantern-red'):
            lamps.append(centre)
        elif name.startswith('rubber-') and .039<w<.043 and abs(y)>.09 and .039<h<.043:
            # The shortest axis of each rubber ring follows the flared hull.
            from mathutils import Matrix
            axes = Matrix.Identity(3)
            for i in range(3):
                for j in range(3):
                    axes[i][j] = sum((p.co[i]-centre[i])*(p.co[j]-centre[j]) for p in verts)
            inv = axes.inverted_safe()
            n = Vector((0,math.copysign(1,y),0))
            for i in range(5):
                n = (inv@n).normalized()
            tyres.append((centre,n.to_track_quat('Z','Y').to_euler()))
        elif not lod or (name.startswith('paint-') or
                         max(w,d,h)>.08 and not (d<.002 and w>.5) or
                         name.startswith('rubber-') and x>.3 or
                         h>.062 and abs(y)>.08):
            continue
        remove.extend(verts)
    bmesh.ops.delete(bm,geom=remove,context='VERTS')
    body = _simplify(body,bm,7 if lod else .86, 3380 if lod else 38200)
    _attach(ship,body)
    rubber = _stock('Tyre fender','#24242B',.62)
    r = .0205
    profile = [(.56,-.21),(.89,-.32),(1,.19),(.62,.32)] if lod else [
        (.56,-.19),(.63,-.32),(.87,-.32),(.98,-.22),(1,-.075),
        (.986,0),(1,.075),(.98,.22),(.87,.32),(.63,.32),(.56,.19)]
    if tyres:
        tyre = K.lathe([(a*r,b*r) for a,b in profile],rubber,8 if lod else 19,
                       name='River • tyre',sm=63)
        for j,(p,rot) in enumerate(tyres):
            _attach(ship,K.at(tyre if not j else K.link(tyre.copy()),p,rot))
    if lamps:
        paper = _stock('Silk lantern','#E23A20',.40,glow='#FF5524',glow_k=.16,night_glow=6)
        n = 3 if lod else 12
        profile = [(sin(a)*.0105*(1-.056*(j%2)),-.0086*cos(a))
                   for j in range(n+1) for a in [j*pi/n]]
        lantern = K.lathe(profile,paper,6 if lod else 12,name='River • lantern',sm=58)
        for j,p in enumerate(lamps):
            _attach(ship,K.at(lantern if not j else K.link(lantern.copy()),p))
    if wake:
        _waterline(root,lod)
    return _finish(root)


def bob(root,t,amount=1.):
    """Quiet displacement and roll about the waterline, t in seconds."""
    u = tau*t/2.9
    for o in moving(root):
        if o['street_role']=='float':
            o.location.z = amount*(.0048*sin(u)+.0015*sin(2.3*u-.3))
            o.rotation_euler = (amount*.031*sin(1.47*u),amount*.013*sin(u-.71),0)
        elif o['street_role']=='wake':
            o.scale.y = 1+amount*.026*sin(2*u+.35)
            o.location.x = amount*.009*sin(2*u-1.8)
    return root


def build(lod=0):
    """Family for kit.review. Return the six independently placeable roots."""
    items = (kopi(lod),dragon(lod),chope(lod),bus(lod),bus_stop(lod),bumboat(lod))
    for o,(x,y,heading) in zip(items,(
            (-1.47,.4,0),(0,.45,-.07),(1.75,.4,.64),
            (-.54,-.66,3.66),(-1.29,-.53,-.07),(.65,-.61,-.14))):
        K.at(o,(x,y,0),(0,0,heading))
    return list(items)

