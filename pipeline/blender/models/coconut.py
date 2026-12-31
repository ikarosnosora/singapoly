"""Cocos nucifera, Singapore. Ground at the root, Z up, leaning towards +X.
Photos and source list in refs/coconut. Sizes follow plants.coconut, with
larger loose fruit for the tabletop. Example in shots/coconut_study.py:

    p = coconut(1)     # or static(1) for plants.coconut-style mesh copies
    S.track(*moving(p, drop=True))
    # inside at(t), in beats
    wind(t, 1., p)
    fall(t, p)

For web export keep the double-sided blades, 'Tint' as COLOR_0, UVMap,
and morphs. Drive the morph weights and node transforms from the same
sines or sample at 30 Hz (112 distinct frames). Bake microrelief and the
coir multiplier to tiling normal / albedo textures. UVs repeat per strand,
so use a separate packed UV set for a unique AO bake. Use thin-leaf
backlighting, a small clearcoat on green husk and transmission on water.
No particle system, alpha cutout, displacement or strand renderer needed.
"""
from math import sin, cos, pi, tau, exp, sqrt
import os
import random

import bpy
from mathutils import Vector as V, Euler
import kit as K

Z, X, Y = V((0, 0, 1)), V((1, 0, 0)), V((0, 1, 0))
O = V((0, 0, 0))
GOLDEN = pi * (3 - sqrt(5))
PALMS = ('straight', 'bowed', 'young', 'pair', 'king')
FRUITS = ('green', 'brown', 'drink', 'half', 'sprout')


def _rad(a):
    return V((cos(a), sin(a), 0))


def _c(hex_):
    return V(K.lin(hex_))


def _unit(x):
    return min(1., max(0., x))


def _mat(kind):
    # All pigment is painted into the mesh. The coir follows the meridians.
    rough, noise, fibre = {
        'blade': (.48, .0, 0), 'stalk': (.53, .065, 0),
        'wood': (.78, .22, .34), 'shell': (.76, .16, .94),
        'skin': (.39, .055, .14), 'pith': (.70, .11, .23),
        'flesh': (.32, .035, 0), 'paper': (.64, .064, 0),
        'silk': (.81, .0, 0), 'water': (.06, 0, 0),
    }[kind]
    m = K.mat('Kelapa ' + kind, '#FFFFFF', rough=rough, spec=.32 if kind != 'water' else .5,
              ao=0, coat=.16 if kind in ('skin', 'flesh') else 0, coat_rough=.24,
              sss=.19 if kind == 'flesh' else 0, sheen=.11 if kind in ('shell', 'silk') else 0,
              trans=.84 if kind == 'water' else 0, ior=1.333 if kind == 'water' else 1.46)
    if m.get('tinted'):
        return m
    n, link = m.node_tree.nodes, m.node_tree.links.new
    bs = n.get('Principled BSDF')
    bs.inputs['Subsurface Scale'].default_value = .009
    tint = n.new('ShaderNodeVertexColor')
    tint.layer_name = 'Tint'
    col = tint.outputs['Color']
    if noise:
        tex = n.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = 255 if kind == 'wood' else 173
        tex.inputs['Detail'].default_value = 3.
        link(n.new('ShaderNodeTexCoord').outputs['Object'], tex.inputs[0])
        height = tex.outputs[0]
        if fibre:
            tile = n.new('ShaderNodeTexImage')
            tile.image = bpy.data.images.load(os.path.join(K.HERE, 'tex', 'coconut', 'coir.png'),
                                              check_existing=True)
            tile.image.colorspace_settings.name = 'Non-Color'
            link(n.new('ShaderNodeUVMap').outputs[0], tile.inputs[0])
            mix = n.new('ShaderNodeMixRGB')
            mix.inputs[0].default_value = fibre
            link(height, mix.inputs[1])
            link(tile.outputs[0], mix.inputs[2])
            height = mix.outputs[0]
            x = n.new('ShaderNodeMixRGB')
            x.blend_type = 'OVERLAY'
            x.inputs[0].default_value = min(1, .22 + fibre)
            link(col, x.inputs[1])
            link(height, x.inputs[2])
            col = x.outputs[0]
        b = n.new('ShaderNodeBump')
        b.inputs['Distance'].default_value = .0038
        b.inputs['Strength'].default_value = noise
        link(height, b.inputs['Height'])
        link(b.outputs[0], bs.inputs['Normal'])
    link(col, bs.inputs['Base Color'])
    if kind == 'blade':
        t = n.new('ShaderNodeBsdfTranslucent')
        lift = n.new('ShaderNodeVectorMath')
        lift.operation = 'MULTIPLY'
        link(col, lift.inputs[0])
        lift.inputs[1].default_value = (1.95, 1.55, .72)
        link(lift.outputs[0], t.inputs[0])
        mix = n.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = .36
        link(bs.outputs[0], mix.inputs[1])
        link(t.outputs[0], mix.inputs[2])
        link(mix.outputs[0], n.get('Material Output').inputs['Surface'])
    m['tinted'] = True
    return m


class _Surface:
    """One draw object per moving part. Each loft has a continuous UV seam."""
    def __init__(self):
        self.verts, self.colors, self.faces, self.uv = [], [], [], []
        self.slots, self.ids = [], []

    def rows(self, rings, kind, tint, closed=True, caps=False, tile=(1., 1.)):
        # Rows run from base to tip, vertices from left to right or CCW.
        n, m = len(rings[0]), len(rings)
        w = n if closed else n-1
        base = len(self.verts)
        if kind not in self.slots:
            self.slots.append(kind)
        index = self.slots.index(kind)
        for j, row in enumerate(rings):
            self.verts.extend(row)
            for i in range(n):
                color = tint(j, i) if callable(tint) else tint
                self.colors.extend((*color, 1.))
            if not j:
                continue
            v0, v1 = (j-1)*tile[1]/(m-1), j*tile[1]/(m-1)
            b = base + (j-1)*n
            for i in range(w):
                a, c = b+i, b+(i+1)%n
                self.faces.append((a, c, c+n, a+n))
                u0, u1 = i*tile[0]/w, (i+1)*tile[0]/w
                self.uv.extend((u0,v0, u1,v0, u1,v1, u0,v1))
            self.ids.extend([index]*w)
        if caps and closed:
            bottom,top = (True,True) if caps is True else caps
            for j, order in ((0, range(n-1,-1,-1)), (m-1, range(n))):
                if not (top if j else bottom):
                    continue
                self.faces.append(tuple(base+n*j+i for i in order))
                self.ids.append(index)
                for i in order:
                    self.uv.extend((.5+.49*cos(tau*i/n), .5+.49*sin(tau*i/n)))

    def tube(self, path, radii, kind, tint, n=5, caps=False, flat=1.):
        rings = []
        normal = None
        for j, p in enumerate(path):
            d = (path[min(j+1, len(path)-1)]-path[max(0,j-1)]).normalized()
            if normal is None:
                normal = d.cross(Y if abs(d.y) < .92 else X)
            normal = (normal-d*d.dot(normal)).normalized()
            side = d.cross(normal)
            rings.append([p+(normal*cos(tau*k/n)*flat+side*sin(tau*k/n))*radii[j]
                          for k in range(n)])
        self.rows(rings, kind, tint, caps=caps)

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        for slot in self.slots:
            me.materials.append(_mat(slot) if isinstance(slot,str) else slot)
        me.polygons.foreach_set('material_index', self.ids)
        me.polygons.foreach_set('use_smooth', [True]*len(self.faces))
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', self.uv)
        tint = me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT')
        tint.data.foreach_set('color', self.colors)
        me.update()
        return me


def _obj(name, parent=None, data=None, loc=O):
    o = K.link(bpy.data.objects.new(name, data))
    o.parent = parent
    o.location = loc
    if data is None:
        o.empty_display_size = .025
    return o


def _linked(key, build):
    me = bpy.data.meshes.get(key)
    return me if me is not None else build().mesh(key)


def _stem(height, lean, phase, lod, twin):
    """Annular leaf scars meander over the bark. Scar lips grow closer
    towards the crown. The heel flares into a skirt of adventitious roots."""
    s = _Surface()
    rng = random.Random(310+phase)
    count = (15 if twin else 23) if lod else (27 if twin else 39)
    count = max(9, round(count * min(height/.49, 1.)))
    n = (7 if twin else 9) if lod else (14 if twin else 19)
    def centre(u):
        # The bent trunk initially reaches out, then seeks the vertical.
        dx = lean*(1-(1-u)**(1.82 if lean > .3 else 1.55))
        y = .011*sin(pi*u)*sin(phase+5*u)
        return V((dx+.007*sin(tau*u)*sin(pi*u), y, height*u))
    rings, colors = [], []
    shifts = [rng.uniform(-.13,.13) for i in range(count+1)]
    bark, collar = _c('#ACA093'), _c('#685043')
    profile = [(0, .965, .6), (.19, 1.042, 1.08)] if lod else [
        (0, .966, .53), (.077, 1.024, .73), (.17, 1.064, 1.18), (.36, 1., 1.)]
    for j in range(count+1):
        shade = rng.uniform(.89, 1.12)
        for t, bulge, value in (profile if j < count else profile[:1]):
            h = (j+t+shifts[j]*sin(pi*j/count))/count
            u = h+.033*sin(h*pi)
            p = centre(u)
            d = (centre(min(1.,u+.001))-centre(max(0.,u-.001))).normalized()
            d = Z.lerp(d, min(1.,u*14)).normalized()
            a = Y.cross(d).normalized()
            b = d.cross(a)
            r = (.0188-.0058*u+.024*exp(-u*18)+.005*exp((u-1)*14))*bulge
            ring, paint = [], []
            for i in range(n):
                q = i*tau/n
                wave = sin(2*q+j*.36)+.53*cos(5*q+j*.83)+.23*cos(8*q-j)
                side = a*cos(q)+b*sin(q)
                flute = .022*sin(3*q+u*8)+.021*sin(7*q)+.095*exp(-18*u)*wave
                ring.append(p+side*r*(1+flute)+d*(wave*.00145*sin(pi*u)**.4))
                pigment = bark.lerp(collar, .77*exp(-u*9)+.75*exp((u-1)*21))
                paint.append(pigment*value*shade*(.97+.077*wave+.08*sin(9*q+5*u)))
            rings.append(ring)
            colors.append(paint)
    s.rows(rings, 'wood', lambda j,i: colors[j][i], caps=True, tile=(.6, 3.4))
    if not lod:
        for i in range(14 if twin else 26):
            a = i*GOLDEN
            f, l = _rad(a), _rad(a+pi/2)
            base = rng.uniform(.012,.036)
            root = centre(base/height)
            p = root+f*.022
            end = f*rng.uniform(.043,.067)+l*.006
            s.tube([p, p+f*.008-Z*.003, end*.82+root*.45+Z*.006, end-Z*.004],
                   [.0035,.0042,.0028,.0018], 'wood', collar*rng.uniform(.65,1.36), 5)
    return s


def _frond(name, age, length, elevation, arc, seed, lod, twin, gold):
    """Integrate along the rachis, then hang paired, folded pinnae from
    its local frame. Old pinnae tend to tear along the fold."""
    s = _Surface()
    r = random.Random(seed)
    dry = age > .923
    segments = (6 if twin else 8) if lod else (13 if twin else 18)
    sides = (3 if lod else (5 if twin else 7))
    path = [O.copy()]
    twist = r.uniform(-.38,.38)
    hook = r.uniform(-.22,.22)
    for i in range(segments):
        u = (i+.5)/segments
        a = elevation-arc*u**1.16
        path.append(path[-1]+V((cos(a), hook*u**2, sin(a))).normalized()*length/segments)
    ribs = [_c('#B6B345' if not gold else '#E3AB3F'), _c('#C2C962')]
    if dry:
        ribs = [_c('#956037'), _c('#BD874B')]
    radii = [length*(.003+.012*(1-i/segments)**1.2+.015*exp(-i*14/segments))
             for i in range(segments+1)]
    tint = lambda j,i: ribs[0].lerp(ribs[1], j/segments)*(.69+.33*cos(tau*i/sides))
    if lod and twin:
        s.rows([[p-Y*w, p+Y*w] for p,w in zip(path,radii)], 'stalk', tint, False)
    else:
        s.tube(path, radii, 'stalk', tint, sides, flat=.72)
    # Ray-like offset fields, absolutely zero along the central rib.
    breeze, flutter = [O]*len(s.verts), [O]*len(s.verts)
    if dry:
        color = _c('#AA713B')
    elif age < .24:
        color = _c('#A4C548').lerp(_c('#559644'), age/.24)
    elif age < .73:
        color = _c('#4B923C').lerp(_c('#21633D'), (age-.24)/.49)
    else:
        color = _c('#336F39').lerp(_c('#939334'), (age-.73)/.20)
    color *= r.uniform(.86,1.14)
    pairs = ((10 if twin else 15) if lod else (27 if twin else 44))
    pairs = max(7, int(pairs*(.79 if age < .12 or dry else 1.)))
    start = .135+.066*age
    missing = (-1 if r.random() < .5 else 1, r.uniform(.35,.89))
    for k in range(pairs):
        for sign in (-1,1):
            u = start+(.985-start)*(k+.14*sign+r.uniform(-.12,.12))/pairs
            if (age > .32 and sign == missing[0] and abs(u-missing[1]) < .018) or (
                    r.random() < (.20 if dry else .012+.027*age)):
                continue
            index = min(segments-1,int(u*segments))
            c = path[index].lerp(path[index+1],u*segments-index)
            tangent = (path[index+1]-path[index]).normalized()
            normal = tangent.cross(Y).normalized()
            side = normal.cross(tangent)
            pitch = twist*u+.096*sin(u*9+seed)
            across = (side*cos(pitch)+normal*sin(pitch))*sign
            # The first few pinnae are short, the middle vanes longest.
            span = (.24+.045*age)*sin(pi*(.066+.90*u))**.75
            if age < .10:
                span *= .60
            if dry:
                span *= .82
            sweep = .29+.78*u**2+1.24*exp(-age*10)+r.uniform(-.07,.07)
            rake = .30-.25*u+r.uniform(-.095,.095)
            run = (across+tangent*sweep+normal*rake).normalized()
            droop = (.34+.80*age+.42*dry)*r.uniform(.78,1.23)*(1.09-.31*u)
            size = length*span*r.uniform(.92,1.05)
            width = length*((.46 if lod else .40)/pairs)*(.94+.20*sin(pi*u)-.33*u**3)
            width *= r.uniform(.80,1.1)*(.71 if dry else 1.)
            cut = (not lod and r.random() < (.028+.125*age+.28*dry))
            cracked = (r.random() < (.035*age+.13*dry))
            pigment = color.lerp(_c('#AD9639'), max(0.,age-.54)*r.random()*.42)
            pigment *= r.uniform(.74,1.26)
            bend = r.uniform(-.10,.10)
            lag = u*6+sign*1.8+sin(k*.71)
            freq = r.random()*tau
            blown = (normal*.72+Y*.38+Z*.24)*size
            # Split blades share the same root. The two tongues part at
            # about 60% of the way out and catch a different amount of sun.
            for part in ((-1,1) if cut else (0,)):
                skew = r.uniform(.70,.94) if part == 1 else (.73 if cracked else 1.)
                rows, tints = [], []
                steps = (0.,.54,1.) if lod else (0.,.34,.62,.85,1.)
                for t in steps:
                    v = t*(1-(1-skew)*max(0.,(t-.62)/.38))
                    turn = run-Z*(droop*2*v)+normal*(bend*2*v)
                    blade = (tangent-turn*(turn.dot(tangent)/turn.length_squared)).normalized()
                    ridge = turn.cross(blade).normalized()*-sign
                    pos = c+size*(run*v-Z*(droop*v*v)+normal*bend*v*v)
                    w = width*(.66+.40*sin(pi*t))*(1-.955*t**6)
                    if cracked and t == 1.:
                        w = width*.38
                    pos += blade*(part*width*max(0.,(t-.62)/.38)**2*.96)
                    gap = part*width*max(0.,(t-.62)/.38)*.14
                    row, shades = [], []
                    for f in ((-1,1) if lod else ((-1,0) if part < 0 else
                                                  (0,1) if part > 0 else (-1,0,1))):
                        row.append(pos+blade*(f*w+gap)+ridge*w*(.36*(1-abs(f))))
                        sun = (.74+.28*sin(pi*t*.8))*(1.20 if f == 0 else 1+.095*f)
                        tip = .85 if t == 1. and (cracked or dry) else max(0.,t-.88)*age
                        shades.append(pigment.lerp(_c('#C28B45'),tip)*sun)
                        breeze.append(blown*(t*t)*.078*sin(lag+.5*t))
                        flutter.append((ridge+blade*(.55*f))*size*(t*t)*.042*cos(freq+1.3*t))
                    rows.append(row)
                    tints.append(shades)
                s.rows(rows, 'blade', lambda j,i:tints[j][i], False)
    o = _obj(name, data=s.mesh(name))
    o.shape_key_add(name='Still air')
    for label, delta in (('Pinnae bend', breeze), ('Tip tremor', flutter)):
        key = o.shape_key_add(name=label)
        key.slider_min, key.slider_max = -2., 2.
        key.data.foreach_set('co', [v for a,b in zip(s.verts,delta) for v in a+b])
    return o


def _sheath(r, lod, twin, gold):
    s = _Surface()
    fiber = _c('#86502B')
    chartreuse = _c('#9DB740' if not gold else '#D89A38')
    s.tube([Z*u for u in (-.009,.009,.035,.052,.068)],
           [.016,.024,.025,.017,.005], 'wood', fiber, 8 if lod else 16)
    # Alternating sheaths, prominent remnants of snapped petioles and tow.
    for j in range(4 if lod else 11):
        a = j*GOLDEN+.21
        d, w = _rad(a), _rad(a+pi/2)
        p = Z*(-.017+.004*j)
        c = p+d*.014
        tip = p+d*r.uniform(.028,.045)+Z*r.uniform(.025,.059)
        middle = p+d*.022+Z*.021
        s.rows([[q+w*f*width-d*f*f*.004 for f in (-1.,0.,1.)] for q,width in
                ((c,.008),(middle,.014),(tip,.003))], 'wood',
               lambda k,i:fiber.lerp(chartreuse,.29 if j>5 else .08)*(.62+.28*k),False)
        if not lod:
            for h in range(2 if twin else 4):
                end = tip+w*r.uniform(-.012,.012)+d*r.uniform(-.004,.006)+Z*r.uniform(-.012,.023)
                s.tube([c, middle+w*r.uniform(-.013,.013), end],
                       [.00072,.00055,.00011], 'silk', _c('#C59C64')*r.uniform(.45,1), 3)
    # Pale pleated, still unopened centre spear.
    s.tube([Z*.046,Z*.107,Z*.157+X*.008,Z*.208+X*.023],
           [.003,.006,.0035,.00043],'stalk',_c('#C1D658'),5 if lod else 9,flat=.48)
    # Split spathe and branched yellow flower spike.
    d, w = _rad(-.74), _rad(.83)
    stem = Z*.027
    end = d*.132+Z*.079
    yellow = _c('#EDBB47')
    s.tube([stem,stem+d*.044+Z*.022,end],[.004,.003,.0006],'stalk',yellow,4)
    if not lod:
        s.rows([[q+w*f*b-Z*.004*(1-abs(f)) for f in (-1,0,1)] for q,b in
                [(stem,.003),(stem+d*.057+Z*.013,.009),(end-Z*.021,.001)]],
               'stalk', _c('#C7913F'), False)
        for k in range(5 if twin else 11):
            t = .39+.54*k/11
            p = stem.lerp(end,t)+Z*.003
            a = p+(Z*.042+w*(.045*sin(k*2.53))+d*.019)*(1.32-t)
            s.tube([p,p.lerp(a,.55)+Z*.004,a],[.0016,.0011,.0004],'stalk',yellow,4)
            for i in range(3 if twin else 6):
                v = p.lerp(a,(i+1)/7)+Z*(.004*sin(pi*(i+1)/7))
                s.tube([v-w*.002,v,v+w*.002],[.00044,.00166,.00044],
                       'stalk',_c('#FFDE74'),3)
    return s


def _cluster_nut(gold, lod):
    s = _Surface()
    color = _c('#FF9C1D' if gold else '#99B831')
    tip = _c('#D77419' if gold else '#728B21')
    n = 6 if lod else 16
    cross = [(.09,-1.18),(.82,-.66),(.99,.10),(.76,.72),(.16,1.06)] if lod else [
        (.055,-1.30),(.35,-1.14),(.69,-.82),(.89,-.45),(.965,.06),
        (.917,.48),(.75,.79),(.39,1.02),(.12,1.08)]
    s.rows([[_rad(a)*(radius*(1+.046*cos(3*a)))+Z*z for a in
             [i*tau/n for i in range(n)]] for radius,z in cross], 'skin',
           lambda j,i: color.lerp(tip,.96*abs(2*j/(len(cross)-1)-1))*(.91+.11*sin(3*i+j*.18)),
           caps=True)
    if not lod:
        s.tube([-Z*1.315,-Z*1.278],[.057,.096],'wood',_c('#855627'),6,True)
        s.tube([Z*.91,Z*.982,Z*1.08,Z*1.12],[.38,.41,.22,.08],
               'stalk', _c('#836128' if gold else '#71762B'),7, True)
    return s


def _clusters(root, crown, sheath, r, lod, gold, twin, drop):
    key = 'Kelapa {} bunch {}'.format('king' if gold else 'green', lod)
    me = _linked(key, lambda:_cluster_nut(gold,lod))
    straw = _c('#CE8D30' if gold else '#9F9A38')
    for b, az in enumerate((-1.28,.83,3.02)):
        d, w = _rad(az), _rad(az+pi/2)
        node = d*.050+Z*(.013+.008*b)
        sheath.tube([Z*.024, node+Z*.009, node-Z*.026], [.004,.003,.002], 'stalk', straw, 4)
        layout = [(.078, .001,-.052),(.060,-.022,-.018),(.060,.021,-.013),
                  (.046,-.027,-.061),(.087,.010,.012)]
        for k, (out, side, z) in enumerate(layout[:(2 if twin and lod else
                                                   3 if lod or twin else 5 if gold else 4)]):
            pos = d*out+w*side+Z*(z+.008*b)
            size = r.uniform(.018,.022) if k else .023
            if gold:
                size *= 1.10
            tilt = -(.40 if k == 0 else .76 if k == 4 else r.uniform(.10,.50))
            rot = (0.,tilt,az)
            end = pos+Euler(rot).to_matrix()@Z*size
            sheath.tube([node, node.lerp(end,.60)+Z*.008, end],
                         [.002,.0015,.0011], 'stalk', straw, 3 if lod else 5)
            if drop and b == k == 0:
                nut = _obj('Kelapa loose fruit', root, me)
                nut['socket'] = tuple(pos)
                nut['tilt'] = rot
                nut['radius'] = size
                nut['loose'] = True
            else:
                nut = _obj('Kelapa bunch %d' % (b+1), crown, me, pos)
            nut.rotation_euler = rot
            nut.scale = (size,)*3


def _tree(root, v, phase, lod, twin, offset=O, turn=0., scale=1., drop=True):
    r = random.Random(7300+phase)
    height = (.593,.541,.228,.531,.277)[v]
    lean = (.026,.421,.052,.231,.019)[v]
    length = (.346,.336,.335,.321,.254)[v]
    count = (25,24,22,21,23)[v]
    stem = _obj('Kelapa ringed stem', root,
                _linked('Kelapa bark %d-%d'%(phase,lod), lambda:_stem(height,lean,phase,lod,twin)),
                offset)
    stem.scale = (scale,)*3
    stem.rotation_euler.z = turn
    stem['axis'] = turn
    stem['phase'] = phase
    crown = _obj('Kelapa crown', stem, loc=(lean,0,height))
    crown['crown'] = True
    sheath = _sheath(random.Random(24+phase),lod,twin,v==4)
    _clusters(root, crown, sheath, random.Random(55+phase), lod, v==4, twin, drop)
    _obj('Kelapa spathe and flowers', crown, sheath.mesh('Kelapa crown fibres'))
    for i in range(count):
        age = (i+.45)/count
        az = i*GOLDEN+phase*1.41+r.uniform(-.138,.138)
        # Vertical inner spears, high arches, a lower skirt and spent leaves.
        el = 1.51-1.61*age**1.08+r.uniform(-.108,.108)
        curve = .29+1.17*sin(pi*age*.90)**.86+r.uniform(-.14,.14)
        span = length*(.665+.398*sin(pi*age)**.74)*r.uniform(.91,1.07)
        if age > .923:
            el = r.uniform(-.83,-.51)
            curve = r.uniform(.77,1.16)
            span *= .91
        if v == 2:
            el += .16*age
            curve *= .84
            span = min(span, .225/max(.10,-sin(el-.58*curve)))
        if v == 4:
            el += .08
        name = 'Kelapa %02d %s' % (i+1,'spent' if age>.923 else 'spear' if age<.12 else 'frond')
        leaf = _frond(name,age,span,el,curve,phase*57+i,lod,twin,v==4)
        leaf.parent = crown
        leaf.location = Z*(.054-.041*age)+_rad(az)*(.005+.015*age)
        leaf['az'] = az
        leaf['age'] = age
        leaf.rotation_euler.z = az
    return stem


# Stored on the objects to make a saved hierarchy usable after reopening.
# Cache the rig lookup because Blender's children search scans the scene.
_last = None
_rigs = {}


def coconut(v=0, lod=0):
    """As in plants.coconut, 1 leans towards +X and 2 is young.
    Also accepts 'straight', 'bowed', 'young', 'pair', 'king'."""
    global _last
    if isinstance(v,str):
        v = PALMS.index(v)
    if v not in range(5) or lod not in (0,1):
        raise ValueError('Use a palm index 0..4 and lod 0 or 1')
    root = _obj('coconut-%d %s'%(v,PALMS[v]))
    root['palm'] = v
    root['lod'] = lod
    if v == 3:
        _tree(root,v,4,lod,True,X*.025)
        _tree(root,v,5,lod,True,-X*.030+Y*.017,pi+.16,.84,False)
    else:
        _tree(root,v,(1,2,3,4,6)[v],lod,False)
    _last = root
    wind(0,0,root)
    return root


palm = coconut


def _rig(root):
    if root is None:
        root = _last
    if root is None or 'palm' not in root:
        raise ValueError('First build a palm with coconut(v)')
    if root not in _rigs:
        branches = []
        for stem in root.children:
            if 'axis' in stem:
                crown = next(o for o in stem.children if 'crown' in o)
                leaves = [o for o in crown.children if 'az' in o]
                branches.append((stem,crown,leaves))
        loose = next(o for o in root.children if 'loose' in o)
        grains = [o for o in root.children if 'grain' in o]
        _rigs[root] = (root,branches,loose,grains)
    return _rigs[root]


def _gust(u):
    return .77*sin(u)+.26*sin(2*u-.9)+.115*sin(3*u+.25)


def _angles(stem,t,strength):
    turn = stem['axis']
    u = (t%8)*tau/8+.39*stem['phase']
    g = strength*_gust(u)
    stem_angles = (.0022*strength*sin(u-.53), .0065*g, turn)
    h = strength*_gust(u-.34)
    crown_angles = (-.012*h,.020*h,.047*h)
    return u, stem_angles, crown_angles


def _attached(branch,t,strength,nut):
    stem,crown,_ = branch
    _,a,b = _angles(stem,t,strength)
    rot = Euler(a).to_matrix()
    top = Euler(b).to_matrix()
    p = crown.location + top@V(nut['socket'])
    return (stem.location + rot@p*stem.scale.x,
            (rot@top@Euler(nut['tilt']).to_matrix()).to_euler())


def wind(t, strength=1., root=None):
    """Beats. A periodic 8-beat response, independent of frame order.
    Omit root for the most recently built palm. Call before fall()."""
    root,branches,nut,_ = _rig(root)
    root['breeze'] = strength
    for stem,crown,leaves in branches:
        u,a,b = _angles(stem,t,strength)
        stem.rotation_euler, crown.rotation_euler = a,b
        for i,leaf in enumerate(leaves):
            az,age = leaf['az'], leaf['age']
            delay = .54+.45*age+.14*cos(az)
            v = u-delay
            wave = strength*(.65*_gust(v)+.35*sin(3*v+az))
            pitch = wave*(.026+.044*age)*(.68+.45*cos(az))
            leaf.rotation_euler = (wave*.059*sin(az),pitch,az+.024*wave*sin(az))
            keys = leaf.data.shape_keys.key_blocks
            keys[1].value = strength*(.74*sin(3*v+az)+.26*cos(5*v+age))
            keys[2].value = strength*(.67*sin((9+i%4)*v+az)+.33*cos(16*v-az))
    nut.location, nut.rotation_euler = _attached(branches[0], t, strength, nut)


def _grain():
    s = _Surface()
    s.tube([-Z*.69,O,Z*.84],[.31,1.,.27],'pith',_c('#EAC994'),4,True)
    return s


def _sand(root,grains):
    if not grains:
        for i in range(9 if root['lod'] else 23):
            grain = _obj('Kelapa sand',root,_linked('Kelapa sand grain',_grain))
            grain['grain'] = i
            grain.scale = (0.,)*3
            grains.append(grain)


def moving(root=None, drop=False):
    """Pass the result to S.track with *, before the first frame."""
    root,branches,nut,grains = _rig(root)
    if drop:
        _sand(root,grains)
    return [o for stem,crown,leaves in branches for o in (stem,crown,*leaves)] + [nut]+grains


def fall(t, root=None):
    """Local beat 0 releases a real fruit. Two diminishing rebounds and
    rolling friction on a flat bed of sand in the palm's local XY plane."""
    root,branches,nut,grains = _rig(root)
    _sand(root,grains)
    strength = root.get('breeze',0.)
    origin, start = _attached(branches[0], min(0.,t), strength, nut)
    radius = nut['radius']
    g = 1.10
    impact = sqrt(2*(origin.z-radius)/g)
    first, second = .64*impact, .265*impact
    after = max(0.,t-impact)
    n = max(0.,t)
    direction = _rad(-.68)
    # Horizontal speed increases as the oblique impact starts it spinning.
    roll = _unit((after-first-second)/1.48)
    travel = (.049*min(n,impact)+.139*min(after,first)+
              .117*min(second,max(0.,after-first))+.105*1.48*roll*(1-roll*.5))
    spin = .95*min(n,impact)+(travel-.049*min(n,impact))/radius
    if t <= impact:
        h = (origin.z-radius)*(1-(n/impact)**2)
    elif after < first:
        h = .5*g*after*(first-after)
    else:
        h = .5*g*max(0.,(after-first)*(first+second-after))
    # Measure contact against the actual rotating shell, including the
    # asymmetrical tip. After the last roll the pose is exactly stationary.
    rot = start.copy()
    rot.y += spin
    rot.z += _unit(n/impact)*.60
    normal = rot.to_matrix()[2]
    support = -radius*min(normal.dot(v.co) for v in nut.data.vertices)
    nut.location = origin+direction*travel
    nut.location.z = radius+h+(support-radius*1.01)*_unit(n/impact)**3
    nut.rotation_euler = rot
    hit = origin+direction*(.049*impact)
    for grain in grains:
        i = grain['grain']
        k = (i*1.681)%1.
        age = t-impact-.065*k
        duration = .24+.38*((i*.457)%1.)
        u = _unit(age/duration)
        reach = radius*(1.4+4.2*k)
        grain.location = hit+_rad(i*GOLDEN)*(radius*.48+reach*u)+direction*.029*u
        grain.location.z = .5*g*duration**2*u*(1-u)
        grain.rotation_euler = (i+u*6.,i*4+u*3.,i*7.)
        size = (.0014+.0017*k)*min(1., 10*u, 7*(1-u))
        grain.scale = (size,size*.82,size*1.32)
    return nut


# Loose fruit. All sections below run from the style end (-Z) towards
# the flower attachment (+Z). Angles in radians, sizes in board units.
def _shell(a, lat, sprout=False):
    # Three low sutures meet at the germ end. Retain more husk on a seed.
    h = sin(lat)
    radius = .17 if sprout else .148
    ridge = (.5+.5*cos(3*a+.19*h))**13
    r = radius*cos(lat)*(1+.042*cos(3*a)+.012*sin(7*a+h)+.024*ridge)
    z = radius*(1.34 if sprout else 1.095)*h
    if sprout:
        r *= 1-.098*h*h+.063*h
        z += .005*cos(3*a)*cos(lat)**2
    return _rad(a)*r+Z*z+X*(.007*h)


def _coir(s, rng, lod, half=False, sprout=False):
    # Curled ends lifting away from flat combed fibres.
    count = (650 if half else 1190) if not lod else (43 if half else 74)
    light, dark = (_c('#D8B983'),_c('#85522C')) if sprout else (_c('#C58C58'),_c('#60351F'))
    for _ in range(count):
        angle = rng.random()*tau
        lat = rng.uniform(-1.46, -.15 if half else .95 if not sprout else 1.35)
        du = rng.uniform(-.08,.08)
        dv = min(rng.uniform(.055,.39), (-.045 if half else 1.10 if not sprout else 1.52)-lat)
        width = rng.uniform(.00036,.0010)*(1.35 if lod else 1.)
        off = rng.uniform(.0015,.0047)
        curl = rng.random()**4
        path = []
        for i in range(3 if lod else 5):
            u = i/(2 if lod else 4)
            a = angle+u*du+.012*sin(u*9+angle*3)
            p = _shell(a,lat+dv*u,sprout)
            path.append(p+p.normalized()*(off*sin(u*3.7)+.016*curl*u**2-.00054))
        s.tube(path,[width*.73,width,width*.21] if lod else
               [width*.77,width,width*.82,width*.53,width*.12],
               'silk',dark.lerp(light,rng.random()**1.85),3)


def _dry_fruit(lod, kind):
    half, sprout = kind == 'half',kind == 'sprout'
    rng = random.Random(336)
    s = _Surface()
    n = 30 if lod else 128
    m = (9 if half else 21) if lod else (31 if half else 72)
    dark = _c('#683A21' if not sprout else '#905929')
    sun = _c('#A8693C' if not sprout else '#C79458')
    end = .023 if half else pi/2-.009
    # Each depression has a raised weathered lip and a dark recessed plug.
    eyes = [(_shell(a,lat),radius) for a,lat,radius in
            ((.93,1.18,.0165),(3.19,1.23,.014),(5.08,1.27,.019))]
    rim = [.006*sin(i*tau/n*5)+.003*sin(i*tau/n*11)+rng.uniform(-.0025,.0025)
           -.011*max(0.,cos(i*tau/n+.96))**78 for i in range(n)]
    rows, tint = [], []
    for j in range(m+1):
        t = j/m
        lat = -pi/2+.011+(end+pi/2-.011)*t
        ring, paint = [], []
        for i in range(n):
            a = tau*i/n
            p = _shell(a,lat,sprout)
            p += p.normalized()*rng.uniform(-.0014,.0014)*cos(lat)
            c = dark.lerp(sun,.46+.22*sin(4*a+lat)+.14*sin(13*a-.43*lat))
            c *= rng.uniform(.76,1.18)
            if half:
                p.z += t**6*rim[i]
                c *= 1-.68*t**18
            elif not sprout and lat > .87:
                d = min((p-q).length/r for q,r in eyes)
                p += p.normalized()*(.0036*exp(-((d-1.24)/.32)**2)-.009*exp(-d**4))
                c = c.lerp(_c('#BA8857'),.74*exp(-((d-1.32)/.33)**2))
                c = c.lerp(_c('#24140F'),_unit((1.13-d)*4.8))
            ring.append(p)
            paint.append(c)
        rows.append(ring)
        tint.append(paint)
    s.rows(rows, 'shell', lambda j,i:tint[j][i], caps=(True,not half), tile=(1.,.5 if half else 1.))
    if half:
        # Close each side of the cracked rim independently to preserve the
        # edge between the fibrous shell, brown testa and wet endosperm.
        def edge(radius,z):
            return [V((p.x*radius,p.y*radius,p.z+z)) for p in rows[-1]]
        s.rows([rows[-1],edge(.993,.0018),edge(.934,.0022),edge(.926,.0006)],
               'shell', _c('#49231A'))
        bowl = [edge(.926,.0006),edge(.910,.0021),edge(.73,.0029),edge(.702,.0005)]
        for j in range(1, (7 if lod else 22)+1):
            a = (pi/2-.012)*j/(7 if lod else 22)
            bowl.append([V((p.x*.69*cos(a),p.y*.69*cos(a),p.z*cos(a)**5-.107*sin(a)))
                         for p in rows[-1]])
        s.rows(bowl, 'flesh',lambda j,i:_c('#FFF9ED').lerp(_c('#CCC5BC'),
               .84*_unit((j-2)/(.49*len(bowl))))*(.968+.016*cos(i*.51+j)),
               caps=(False,True))
    _coir(s,rng,lod,half,sprout)
    if sprout:
        # Lie on one side. A longitudinal split opens around the new shoot.
        rot = Euler((.23,1.13,-.14)).to_matrix()
        s.verts = [rot@p for p in s.verts]
        _shoot(s,rot@_shell(pi,.98,True),lod)
    return s


def _shoot(s,p,lod):
    heel = _c('#995625')
    green = _c('#BCD342')
    axis = Z+X*.20
    s.tube([p-Z*.025,p,p+axis*.043,p+axis*.116],[.029,.021,.016,.009],
           'stalk',lambda j,i:heel.lerp(green,j/3),8 if lod else 13,True)
    for i in range(5):
        d = _rad(i*GOLDEN)
        s.tube([p-d*.009,p+d*.019,p+d*.033+Z*.055],
               [.009,.011,.0006], 'shell',heel*(.71+i*.14), 5)
    # Bifid juvenile leaves. Alternating mountain and valley pleats across
    # one entire lamina, not the pinnate leaves of a miniature adult.
    for j,(a,high,reach,droop) in enumerate(((2.90,.36,.21,.146),(-.21,.38,.156,.105),
                                             (1.9,.446,.081,.069),(-1.9,.26,.14,.14))):
        d,w = _rad(a), _rad(a+pi/2)
        axis = (w*.57+X*(.55 if w.x>0 else -.55)).normalized()
        m,n = (7,6) if lod else (18,16)
        leaf, pigment = [], []
        for i in range(m+1):
            row, col = [], []
            for k in range(n+1):
                f = 2*k/n-1
                u = i/m
                v = u-max(0.,u-.72)*(.82 if k==n//2 else .09*abs(f))
                pos = p+Z*(.045+high*v-droop*v**3)+d*reach*v**1.6
                width = .005+.041*sin(v*pi*.95)**.82
                r = (.001 if k%2 else -.0028)+.006*f*f
                row.append(pos+axis*f*width+d*r*sin(pi*v))
                c = _c('#68AA36').lerp(green,.27+.28*cos(f*pi)+.26*v)
                col.append(c*(.77+.26*(k%2)+.15*v))
            leaf.append(row)
            pigment.append(col)
        s.rows(leaf,'blade',lambda i,k:pigment[i][k],False)


def _husk(a,v):
    # A blunt triangular section with three long pale ribs. One is higher.
    q = v*pi - pi/2
    h = sin(q)
    r = .181*cos(q)*(1+.118*h+.054*cos(3*a+.33*h)+.015*sin(a*5+q*2))
    return _rad(a)*r+Z*(.218*h)+X*(.011*h*h)


def _blemishes(s,rng,limit):
    # Faint abrasions and small islands of russet on the waxy exocarp.
    for i in range(115):
        a = rng.uniform(0,tau)
        v = rng.uniform(.21,limit-.034)
        u, w = rng.uniform(.008,.038), rng.uniform(.0016,.004)
        long = i%12 == 1
        if long:
            u *= 6
            w *= .66
        line = rng.uniform(-.23,.23)
        rows = []
        for t in (-1,-.6,-.2,.24,.69,1.):
            row = []
            for f in (-1,1):
                h = v+line*t*u+(1-.83*t*t)*w*f*rng.uniform(.73,1.18)
                p = _husk(a+t*u,h)
                row.append(p+p.normalized()*.00039)
            rows.append(row)
        c = _c('#DCC085') if long else _c('#916128')
        s.rows(rows,'skin',c*rng.uniform(.76,1.26),False)


def _calyx(s,lod):
    for j in range(6):
        angle = j*GOLDEN
        rows = []
        for k in range(6):
            t = k/5
            q = .964-t*(.095+.014*sin(j))
            width = 1.10-.97*t**1.6
            row = []
            for i in range(7):
                f = i/3-1
                p = _husk(angle+f*width,q)
                row.append(p+p.normalized()*(.008+.002*sin(j)-.006*f*f-.003*t))
            rows.append(row)
        s.rows(rows,'stalk',lambda k,i: _c('#8A832C').lerp(_c('#66411C'),(k/5)**3),False)
    s.tube([Z*.21,Z*.225+X*.002,Z*.247-X*.003,Z*.253-X*.007],
           [.032,.024,.015,.014], 'wood',lambda j,i:_c('#867032')*(.72+.29*cos(i)),10 if lod else 24,True)


def _cup(s,edge,lod):
    n = len(edge)
    # Shaved with a cleaver. Flats from overlapping cuts remain under the
    # green skin and the lip follows a smaller, imperfect circular cut.
    def cut(r,z,amount):
        row = []
        for i in range(n):
            a = i*tau/n
            facet = cos(pi/9)/cos((a+.18+.055*sin(3*a))%(tau/9)-pi/9)
            h = .0021*sin(3*a)+.0025*cos(7*a)+.0012*sin(14*a)
            row.append(_rad(a)*(r*(1+amount*(facet-1)+.012*sin(6*a)))+Z*(z+h))
        return row
    hat = [edge,cut(.166,.110,1.),cut(.130,.142,.8),cut(.108,.154,.53),cut(.100,.155,.37)]
    s.rows(hat,'pith',lambda j,i:_c('#F6DCAC')*(.93+.064*cos(tau*i/n*9)+.017*sin(i*7)))
    rim = [hat[-1],cut(.096,.155,.25),cut(.088,.154,.23),cut(.084,.151,.21),
           cut(.082,.147,.20),cut(.082,.109,.14),cut(.099,.046,.1),
           cut(.092,-.05,.14),cut(.06,-.101,.15),cut(.001,-.12,.0)]
    s.rows(rim,'flesh',lambda j,i:_c('#FFFCF1')*(1-.22*(j/9)**2),caps=(False,True))
    # A level, gently concave meniscus visible through the cut. It extends
    # just under the flesh. The fluid and the paper are separate surfaces.
    profile = [(.001,-.100),(.064,-.094),(.090,.041),(.084,.139),(.081,.141),
               (.078,.138),(.070,.137),(.039,.1368),(.002,.1368)]
    s.rows([[_rad(tau*i/n)*radius+Z*z for i in range(n)] for radius,z in profile],
           'water', _c('#C7E8DE'),caps=True)
    if not lod:
        for i in range(13):
            a = 1.1+1.66*sin(i*1.66)
            p = _rad(a)*(.067+.009*cos(13*i))+Z*.1374
            r = .0012+.0019*sin(3.4*i)**2
            s.tube([p-Z*r,p,p+Z*r*.78],[r*.26,r,r*.23],'water',_c('#E7FFEC'),7,True)
    _straw(s,lod)


def _straw(s,lod):
    start = V((-.009,.002,.033))
    axis = V((.26,.10,1.)).normalized()
    side = axis.cross(Y).normalized()
    tang = axis.cross(side)
    n, m = (10,42) if lod else (24,126)
    def circle(u,radius):
        return [start+axis*(.344*u)+
                (side*cos(a)+tang*sin(a))*radius for a in
                [i*tau/n+u*tau*7 for i in range(n)]]
    red,white = _c('#D44332'),_c('#FFF7E3')
    s.rows([circle(i/m,.011) for i in range(m+1)],'paper',
           lambda j,i: red if i < n//3 else white)
    s.rows([circle(1,.011),circle(1.001,.0106),circle(1.001,.0094),circle(1,.009),
            circle(.7,.009),circle(0,.009)], 'paper',lambda j,i:white*(1. if j<3 else .51))


def _young_fruit(lod,drink):
    s = _Surface()
    rng = random.Random(100+int(drink))
    n, m = (28,15) if lod else (108,58)
    limit = .647 if drink else .994
    rows, colors = [], []
    lime, green = _c('#B5CB42'),_c('#65972D')
    for j in range(m+1):
        row, tones = [], []
        v = .006+(limit-.006)*j/m
        for i in range(n):
            a = tau*i/n
            p = _husk(a,v)
            if drink:
                p.z = max(-.174,p.z)
                h = .015*sin(3*a+.7)+.011*cos(7*a)+.0031*sin(13*a)
                p.z += h*(j/m)**12
            # Muted patches under the stalk and narrow vertical flushing.
            k = .46+.22*cos(3*a+.75*v)+.18*sin(v*pi*2.2+2.3)+.095*sin(7*a-.5)
            c = green.lerp(lime,k)
            c *= rng.uniform(.948,1.055)*(.97+.045*sin(14*a+v*.4))
            row.append(p)
            tones.append(c)
        rows.append(row)
        colors.append(tones)
    s.rows(rows,'skin',lambda j,i:colors[j][i],caps=(True,not drink))
    if drink:
        _cup(s,rows[-1],lod)
    else:
        _calyx(s,lod)
        s.tube([-Z*.220+X*.011,-Z*.215+X*.011],[.004,.010],'wood',_c('#614427'),12,True)
    if not lod:
        _blemishes(s,rng,limit)
    return s


def fruit(kind='green',lod=0):
    """green, brown (dehusked), drink, half, sprout. All rest on local Z=0.
    Repeated calls instance the same meshes. Rotate the parent to place."""
    if kind not in FRUITS or lod not in (0,1):
        raise ValueError('Choose a fruit from %s and lod 0 or 1' % (FRUITS,))
    root = _obj('Coconut '+kind)
    build = (lambda:_young_fruit(lod,kind=='drink')) if kind in ('green','drink') else (
             lambda:_dry_fruit(lod,kind))
    mesh = _linked('Kelapa fruit %s-%d'%(kind,lod),build)
    body = _obj('Kelapa '+kind,root,mesh)
    body.rotation_euler = {'green':(.71,-.75,-.18),'brown':(.64,.31,-.94),
                           'half':(.20,-.17,.19)}.get(kind,(0.,0.,0.))
    normal = body.rotation_euler.to_matrix()[2]
    body.location.z = -min(normal.dot(v.co) for v in mesh.vertices)
    return root


def static(v=0, lod=1):
    """One linked mesh for fabric.plant_masters and other .copy() callers.
    The default coconut() returns the articulated hierarchy instead.
    Merge the rest geometry without dropping per-point pigment or the UVs.
    """
    global _last
    if isinstance(v,str):
        v = PALMS.index(v)
    name = 'coconut-%d-kelapa-%d' % (v,lod)
    me = bpy.data.meshes.get(name)
    if me is None:
        recent = _last
        tree = coconut(v,lod)
        _last = recent
        bpy.context.view_layer.update()
        surface = _Surface()
        for o in tree.children_recursive:
            if o.type != 'MESH':
                continue
            mesh = o.data
            slots = []
            for material in mesh.materials:
                if material not in surface.slots:
                    surface.slots.append(material)
                slots.append(surface.slots.index(material))
            offset = len(surface.verts)
            matrix = o.matrix_world
            surface.verts.extend(matrix@p.co for p in mesh.vertices)
            colors = [0.]*(4*len(mesh.vertices))
            mesh.color_attributes['Tint'].data.foreach_get('color',colors)
            surface.colors.extend(colors)
            uv = [0.]*(2*len(mesh.loops))
            mesh.uv_layers.active.data.foreach_get('uv',uv)
            surface.uv.extend(uv)
            for face in mesh.polygons:
                surface.faces.append(tuple(offset+i for i in face.vertices))
                surface.ids.append(slots[face.material_index])
        me = surface.mesh(name)
        _rigs.pop(tree)
        for o in (*tree.children_recursive,tree):
            K.retire(o)
    return _obj(name,data=me)

