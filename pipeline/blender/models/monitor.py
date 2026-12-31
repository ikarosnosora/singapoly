"""Malayan water monitor, Sungei Buloh. -Y forward, origin under the spun rim.

build('rest') or build('walk') returns the same hierarchy as pieces.token.
pose(root, beat) samples a two-beat step, including both tongue flicks.
See refs/claude/monitor. In particular sg-4 for the lids, sg-5 for the ear
and gular pouch, sg-7 for the long lateral fold and sg-9 for the elbow.

Sculpt in thousandths of a board unit. Each sheet is tabulated in station
(distance from the tip) and azimuth, crown at zero. The same charts locate
the scale beds, the openings in the head and the water on top.
"""
import math
import time

import bpy
import numpy as np
from numpy import sin, cos, pi, exp, sqrt
import kit as K
if __package__:
    from . import pieces as PC
else:
    import pieces as PC

TAU = 2*pi


def smooth(a, b, x):
    u = np.clip((x-a)/(b-a), 0., 1.)
    return u*u*(3-2*u)


def bell(x, w):
    return exp(-((x/w)**2))


def unit(v):
    return v/np.maximum(1e-10, np.linalg.norm(v, axis=-1, keepdims=True))


def xyz(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), axis=-1)


def mix(a, b, t):
    return a + np.asarray(t)[..., None]*(b-a)


def tint(h):
    return np.array(K.lin(h))


def spline(a, x):
    """Catmull-Rom with nonuniform knots, constant beyond the end stations."""
    a = np.array(a, float)
    d = np.diff(a[:, 1:], axis=0) / np.diff(a[:, :1], axis=0)
    m = np.vstack((d[0], .5*(d[1:]+d[:-1]), d[-1]))
    i = np.clip(np.searchsorted(a[:, 0], x)-1, 0, len(d)-1)
    h = a[i+1, 0]-a[i, 0]
    f = np.clip((x-a[i, 0])/h, 0, 1)
    return (mix(a[i, 1:], a[i+1, 1:], f*f*(3-2*f)) +
            (h*f*(1-f))[..., None]*mix(m[i], -m[i+1], f))


def material(name, rough=.55, spec=.30, wet=False, grain=True):
    """The film kit's crevice colour and micro-grain. Water fills the grooves
    first. Its Fresnel lobe is separate from the much broader dry keratin."""
    m = K.mat('Salvator | '+name, '#464333', rough=rough, spec=spec, ao=.44,
              ao_dist=.012, bump=.06 if grain else 0, bump_scale=1530)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    if nodes.get('Chromatophores'):
        return m
    I = nodes['Principled BSDF'].inputs
    pigment = nodes.new('ShaderNodeVertexColor')
    pigment.name = 'Chromatophores'
    pigment.layer_name = 'Scutes'
    rgb = next(n for n in nodes if n.type == 'RGB')
    for link in list(rgb.outputs[0].links):
        links.new(pigment.outputs[0], link.to_socket)
    if grain:
        q = next(n for n in nodes if n.type == 'BUMP')
        q.inputs['Distance'].default_value = .00135
    if wet:
        moisture = nodes.new('ShaderNodeAttribute')
        moisture.attribute_name = 'Tide'
        for name, dry, soaked in (('Coat Weight', .015, .58), ('Coat Roughness', .38, .106),
                                  ('Roughness', rough, .295), ('Specular IOR Level', spec, .39)):
            ramp = nodes.new('ShaderNodeMapRange')
            ramp.inputs[3].default_value, ramp.inputs[4].default_value = dry, soaked
            links.new(moisture.outputs['Fac'], ramp.inputs[0])
            links.new(ramp.outputs[0], I[name])
        I['Coat IOR'].default_value = 1.333
        I['Subsurface Weight'].default_value = .065
        I['Subsurface Scale'].default_value = .0018
    return m


def mesh(parent, name, points, faces, mat, color=None, wet=None):
    v = np.ascontiguousarray(points.reshape(-1, 3)*.001, 'f')
    count = sum(len(f) for f in faces)
    sizes = np.concatenate([np.full(len(f), f.shape[1], 'i') for f in faces])
    indices = np.concatenate([f.ravel() for f in faces]).astype('i')
    me = bpy.data.meshes.new('Monitor • '+name)
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.ravel())
    me.loops.add(len(indices))
    me.loops.foreach_set('vertex_index', indices)
    me.polygons.add(count)
    me.polygons.foreach_set('loop_start', np.cumsum(sizes, dtype='i')-sizes)
    me.polygons.foreach_set('use_smooth', np.ones(count, bool))
    me.update(calc_edges=True)
    if color is not None:
        attribute = me.color_attributes.new('Scutes', 'FLOAT_COLOR', 'POINT')
        colors = np.ones((len(v), 4), 'f')
        colors[:, :3] = color.reshape(-1, 3)
        attribute.data.foreach_set('color', colors.ravel())
    if wet is not None:
        tide = me.attributes.new('Tide', 'FLOAT', 'POINT')
        tide.data.foreach_set('value', np.asarray(wet, 'f').ravel())
    me.materials.append(mat)
    o = K.link(bpy.data.objects.new(me.name, me))
    o.parent = parent
    return o


def key(o, label, p):
    if not o.data.shape_keys:
        o.shape_key_add(name='Basis')
    k = o.shape_key_add(name=label, from_mix=False)
    k.data.foreach_set('co', np.asarray(p*.001, 'f').ravel())
    k.slider_min, k.slider_max = -1., 1.25
    return k


def rings(p, reverse=False):
    idx = np.arange(np.prod(p.shape[:2])).reshape(p.shape[:2])
    nxt = np.roll(idx, -1, axis=1)
    f = np.stack((idx[:-1], nxt[:-1], nxt[1:], idx[1:]), -1).reshape(-1, 4)
    return [f[:, ::-1] if reverse else f]


class Chart:
    def __init__(self, points, end):
        self.points = points
        self.end = end
        dx = np.roll(points, -1, 1)-np.roll(points, 1, 1)
        self.normals = unit(np.cross(dx, np.gradient(points, axis=0)))
        self.perim = np.linalg.norm(dx, axis=-1).sum(axis=1)*.5

    def sample(self, s, a):
        p = self.points
        u = np.clip(s*(len(p)-1)/self.end, 0, len(p)-1.0001)
        v = (a*(p.shape[1]/TAU)) % p.shape[1]
        i, j = np.int32(u), np.int32(v) % p.shape[1]
        j1 = (j+1) % p.shape[1]
        def get(field):
            return mix(mix(field[i, j], field[i, j1], v-np.floor(v)),
                       mix(field[i+1, j], field[i+1, j1], v-np.floor(v)), u-i)
        return get(p), unit(get(self.normals))


# s, x, y, belly, crown, half-width. The snout is a wedge with a brow
# shelf. The flattened section of the tail turns onto its edge past the hip.
BODY = [
    (0,   84,-483,233,235, .4),
    (2,   83,-481,227,242, 10),
    (7,   81,-476,221,248, 19),
    (15,  78,-469,217,251, 24),
    (33,  71,-452,211,255, 29),
    (62,  60,-425,205,266, 35),
    (86,  51,-403,199,278, 42),
    (108, 43,-382,192,281, 47),
    (138, 32,-354,179,278, 56),
    (159, 25,-334,166,276, 55),
    (185, 17,-310,151,272, 53),
    (222,  5,-275,123,263, 58),
    (260, -6,-241, 92,248, 65),
    (309,-15,-202, 55,226, 75),
    (365,-18,-154, 19,208, 89),
    (412,-15,-111,  2,205,104),
    (475, -7, -52, -5,213,124),
    (545,  6,  15, -7,215,130),
    (608, 18,  74, -5,205,120),
    (676, 24, 140, -2,189,105),
    (730, 19, 192,  0,174, 92),
    (785,  4, 243,  1,156, 74),
    (837,-21, 287,  2,142, 60),
    (892,-62, 323,  1,127, 48),
    (949,-114,343, -8,108, 38),
    (1015,-179,346,-34, 72, 31),
    (1085,-245,326,-49, 46, 27),
    (1156,-299,280,-50, 32, 23),
    (1226,-334,220,-50, 19, 19),
    (1318,-350,130,-50,  8, 16),
    (1410,-357, 39,-50, -1, 13),
    (1490,-379,-38,-49,-10, 11),
    (1550,-411,-89,-53,-22,  9),
    (1600,-446,-122,-74,-50, 7),
    (1650,-477,-143,-108,-90, 5.2),
    (1705,-514,-149,-145,-134, 3.4),
    (1780,-585,-136,-156,-155, .45)
]


def lip(s):
    return 1.81 + .12*smooth(40,138,s) - .19*bell(s,8) + .038*sin(s*.047)


def features(s, a):
    """Local coordinates at eye, naris and tympanum."""
    t = abs(a)
    u = s-96
    v = (1.077-t)*44 + .042*u
    r = s-24
    h = (1.30-t)*24 - .16*r
    e = s-159 + 7*(t-1.62)
    j = (1.62-t)*53
    return (u, v), (r, h), (e, j)


def body():
    s = np.linspace(0, 1780, 1781)[:, None]
    a = np.arange(288)[None, :]*(TAU/288)
    a = (a+pi) % TAU-pi
    t = abs(a)
    x, y, low, high, w = spline(BODY, s[:, 0]).T[..., None]
    dx, dy = np.gradient(x, axis=0), np.gradient(y, axis=0)
    direction = np.arctan2(dx, dy)
    head = smooth(161, 100, s)
    # Shallow roof and straight sides over the maxilla. Broad underside
    # against the enamel. A narrow double ridge runs down the tail.
    X = sin(a)*(1 + (.235*head+.067)*cos(a)**2)
    Z = cos(a)*(1 + (.24*head+.12)*sin(a)**2)
    z = (low+high)*.5 + Z*(high-low)*.5
    ridge = smooth(720, 995, s)*smooth(1770, 1390, s)
    z += ridge*(6*bell(t-.085, .080)+3*bell(t, .32))
    X *= 1 - .31*ridge*bell(t, .93)
    (u, v), (r, h), (e, j) = features(s, a)
    socket = sqrt((u/16)**2 + (v/10.7)**2)
    nose = sqrt((r/6.3)**2+(h/3.5)**2)
    ear = sqrt((e/9.2)**2+(j/16)**2)
    d = (3.6*bell(socket-1.17, .45)-6.2*bell(socket, .80)
         + 4.3*bell(u+2, 32)*bell(v-14, 7.1)
         + 2.5*bell(r, 12)*bell(h-4, 6) - 5*bell(nose, .9)
         + 3.2*bell(ear-1.14, .29) - 8*bell(ear, .86)
         + 3.5*bell(s-130, 19)*bell(t-1.42, .44))
    line = t-lip(s)
    d += smooth(150, 119, s)*(1.45*bell(line+.11, .093)-2.1*bell(line, .049)
                                  - 1.32*smooth(.02, .23, line))
    # Hanging throat and the four unequal rolls where the throat turns
    # into the neck. Each has a short return into a narrow, dusty valley.
    d += 9.8*bell(s-196, 52)*bell(t-pi, .66)
    for k, amp, breadth, slope in ((178,6,6,12), (204,10,9,22), (239,9,8,21),
                                    (281,10,10,30), (326,6,8,18), (375,5,8,12)):
        l = s-k-slope*cos(a+.11)-5*sin(3*a+k)-3*sin(5*a+.4*k)
        fade = smooth(.26, 1.62, t)*(.84+.17*cos(3*a+k))
        d += fade*amp*(1.4*bell(l,breadth)-.97*bell(l-breadth*1.3,breadth*.69))
    # One slack pleat following the sternomastoid and another lower on the
    # flank. A little pinching at each insertion, a softer span in between.
    for start, end, off, amp, breadth in ((149,417,1.95,10,.135), (202,367,2.27,7,.091),
                                          (355,705,1.83,13,.105), (427,660,2.09,6,.07)):
        l = t-off-.13*sin((s-start)*.019 + .36*sin(a))-.03*sin(s*.054+a)
        d += smooth(start,start+46,s)*smooth(end,end-60,s)*amp*(
            bell(l,breadth)-.78*bell(l-1.38*breadth,breadth*.72))
    d += (1.10*sin(s*.055+4*a)+.66*sin(s*.161+6*a)+.46*sin(s*.083-11*a))*smooth(40,210,s)*smooth(1500,730,s)
    span = w*X + d*sin(a)
    z += d*cos(a)
    z = np.maximum(z, -.4-50*smooth(843, 993, s)-120*smooth(1525, 1720, s))
    return Chart(xyz(x+span*cos(direction), y-span*sin(direction), z), 1780)


def rows(chart, segment, rnd):
    """Triangulate staggered rings with an unequal number of scales.
    Merge the two lists of angular bisectors. A split or a lost file costs
    one five- or seven-sided scale, so the neck can widen into the trunk."""
    seq = np.array(segment)
    stations = [0.]
    while stations[-1] < chart.end:
        s = stations[-1]
        stations.append(s+np.interp(s, seq[:, 0], seq[:, 1])*rnd.uniform(.93, 1.07))
    stations[-1] = chart.end
    counts = np.maximum(6, np.rint(np.interp(stations, np.linspace(0, chart.end, len(chart.perim)),
                                      chart.perim)/np.interp(stations, seq[:, 0], seq[:, 2])).astype(int))
    S, A, F = [], [], []
    base = 0
    for i, (s, n) in enumerate(zip(stations, counts)):
        u = np.arange(n)
        jitter = .204 if s < 140 else .116
        a = (u+.5*(i % 2)+rnd.uniform(-jitter, jitter, n))*(TAU/n)
        step = np.interp(s, seq[:, 0], seq[:, 1])
        waviness = (.14*sin(3*a+s*.022)+.11*sin(5*a-.032*s)+rnd.uniform(-.115,.115,n))
        S.append(s+step*waviness if 0 < i < len(counts)-1 else np.full(n,s))
        A.append(a)
        b = ((a+np.roll(a,-1))*.5)
        b[-1] += pi
        b %= TAU
        if i:
            j = np.argsort(b)
            k = np.argsort(prev)
            p = j[np.searchsorted(b[j], prev) % n]+base
            q = k[np.searchsorted(prev[k], b) % last]+base-last
            F.append(np.column_stack((base-last+np.arange(last), base-last+(np.arange(last)+1)%last, p)))
            F.append(np.column_stack((q, base+(u+1)%n, base+u)))
        prev, last = b, n
        base += n
    return np.concatenate(S), np.concatenate(A), np.vstack(F), counts


def rosettes(s, a, rnd):
    """Uneven broken ocelli crossing the back. Pigment is assigned to a
    scale at its centre and carried out to the bevel in that same scale."""
    t = abs(a)
    gold = np.zeros_like(s)
    for i, (row, width, sites) in enumerate((
            (321,14,[-1.35,-.52,.18,.91,1.5]), (390,18,[-1.11,-.31,.46,1.22]),
            (463,24,[-1.55,-.76,-.10,.65,1.43]), (540,26,[-1.22,-.52,.28,.98,1.57]),
            (619,22,[-1.58,-.84,-.08,.71,1.37]), (699,20,[-1.14,-.34,.47,1.20]),
            (777,18,[-1.52,-.69,.11,.85,1.5]), (849,15,[-1.31,-.37,.42,1.22]))):
        for j, ang in enumerate(sites):
            k = i*54+j*37
            x = (s-row-12*sin(2*a+i)-7*sin(k))/(width*(1+.14*cos(k)))
            y = (a-ang-.055*cos(k))/(.213+.037*sin(k))
            r = np.hypot(x+.12*sin(y*3+k), y+.16*cos(x*3+k))
            strength = .63+.28*sin(k+4*x+2*y)+rnd.uniform(-.26,.24,len(s))
            gold = np.maximum(gold, strength*bell(r-.76,.43))
    stripes = sin(.065*s + .000029*(s-900)**2 + 1.19*sin(3*a+.014*s)+.55*sin(6*a+s*.04))
    gold += smooth(827,970,s)*smooth(.34,1,stripes)*rnd.uniform(.33,.82,len(s))
    return smooth(.17,.91,gold)*(.68+.33*rnd.random(len(s)))*smooth(2.25,1.17,t)


def colours(s, a, rnd, leg):
    a = (a+pi) % TAU-pi
    t = abs(a)
    age, dice, flake = rnd.random((3,len(s)))
    rust = .47+.24*sin(s*.054+5*a)+.11*cos(11*a-s*.12)+.30*(age-.5)
    dark = mix(tint('16191D'), tint('393528'), rust)
    gold = mix(tint('BD8C39'), tint('FFE295'), flake)
    if leg:
        spots = sin(s*.116+2.7*sin(3*a))*.27+.32*cos(a*5+.043*s)+dice
        c = mix(dark, gold, smooth(.94,1.53,spots)*.84)
        return c*(.68+.68*age[:,None])
    flecks = smooth(.90,.99,dice)*(.026+.14*age)
    border = .24*sin(5*a+.052*s)+.14*sin(7*a-.13*s)+.24*(flake-.5)
    blush = smooth(1.28, 2.50, t+border)*(1-smooth(881,1230,s))
    c = mix(dark, gold, np.maximum(flecks,rosettes(s,a,rnd)))
    c = mix(c, mix(tint('8E7141'),tint('E9CB92'),age), blush*(.37+.62*dice))
    # Charcoal temple stripe, pale broken scales on both jaws, warmer
    # folds under the throat. The upper jaw has fewer light patches.
    chin = smooth(1.4, 2.31,t+.13*sin(s*.102)+.1*sin(8*a)+.52*(dice-.5))
    ink = mix(tint('262523'),tint('574A37'),.23+age*.62+.17*sin(s*.137+3*a))
    mask = bell(t-1.09,.285)*smooth(39,82,s)*smooth(188,141,s)
    face = mix(ink, tint('17171A'), mask)
    pale = mix(tint('BD904E'),tint('FFE6AE'),flake)
    face = mix(face, pale, chin*(.38+.58*dice)+.047*smooth(.91,1,dice))
    face = mix(face, tint('DBB876'), .24*bell(t-.72,.079)*bell(s-101,45))
    c = mix(c, face, smooth(217,146,s))
    return c*(.69+.63*age[:,None])


def scale_sheet(parent, name, chart, segment, seed, leg=False):
    """Dual cells of the triangular net, folded onto the animal. A continuous
    floor between scales, two concentric bevels, then a crown or a keel.
    Every triangle contributes a single shared point to the crevice bed."""
    rnd = np.random.default_rng(seed)
    s,a,F,counts = rows(chart, segment, rnd)
    n = len(s)
    a = (a+pi) % TAU-pi
    p, normal = chart.sample(s, a)
    c = colours(s, a, rnd, leg)
    t = abs(a)
    if leg:
        h = np.interp(s, np.array(segment)[:,0], np.array(segment)[:,1])*.128
        keel = np.zeros(n)
        plate = np.zeros(n)
    else:
        plate = smooth(155,86,s)
        keel = smooth(282,438,s)*smooth(1.49,.55,t)+smooth(776,950,s)*smooth(.56,1.4,t)
        h = (1.13+.47*keel-.61*plate)*smooth(1795,1499,s)*smooth(1,19,s)
        h *= 1-.31*bell(t-2.06,.31)
        h *= 1-.31*bell(s-201,92)
        # Finer, flatter scales along the hidden wall of each flexural crease.
        # Distortion is measured before the outer keratin is laid down.
        p1,_ = chart.sample(s+.65,a)
        p0,_ = chart.sample(s-.65,a)
        stretch = np.linalg.norm(p1-p0,axis=1)/1.30
        fold = smooth(1.06,2.0,stretch)*smooth(110,175,s)*smooth(472,310,s)
        c = mix(c,tint('92714B'),fold*.16)
        h *= 1-.38*fold
        h += smooth(765,1000,s)*smooth(1710,1300,s)*2.4*bell(t,.15)
        for (u,v),rx,ry in zip(features(s,a),(16,7,10),(10.5,4,17)):
            h *= .09+.91*smooth(.81,1.32,np.hypot(u/rx,v/ry))
    h *= rnd.uniform(.78,1.19,n)
    # Circular mean in chart space. The three cells at a crease meet
    # on the fold, including across the ventral seam.
    ss = s[F].mean(axis=1)
    aa = np.arctan2(sin(a[F]).sum(axis=1), cos(a[F]).sum(axis=1))
    floor, _ = chart.sample(ss, aa)
    corners = np.repeat(np.arange(len(F)), 3)
    ids = F.ravel()
    other = np.roll(F, -1, 1).ravel()
    code = ids*n+other
    order = np.argsort(code)
    rev = order[np.searchsorted(code[order], other*n+ids)%len(order)]
    ok = code[rev] == other*n+ids
    prev = (rev//3)*3 + (rev+1)%3
    ang = (aa[corners]-a[ids]+pi)%TAU-pi
    ds = ss[corners]-s[ids]
    # The interior of each face is a little higher at its trailing end.
    # Head shields are flatter, and a high longitudinal arris runs down
    # each dorsal scute. More domed beads grow around the neck.
    spec = np.interp(s, np.array(segment)[:,0], np.array(segment)[:,1])
    along = np.clip(ds/spec[ids], -.7,.7)
    blade = bell(ang*np.interp(s[ids],np.linspace(0,chart.end,len(chart.perim)),chart.perim)/TAU,
                 .225*spec[ids])
    bed = c[F].mean(axis=1)*.24
    points = [p+normal*h[:,None], floor]
    colors = [c,bed]
    span = [s, ss]
    for width, level in ((.928,.21),(.663,.79)):
        r = width+.034*plate[ids]
        pt, no = chart.sample(s[ids]+ds*r, a[ids]+ang*r)
        loft = level + .1*plate[ids]+(.34*blade-.27)*keel[ids] + .13*along
        points.append(pt + no*(h[ids]*loft)[:,None])
        colors.append(c[ids]*(.59+.49*level+.10*along)[:,None])
        span.append(s[ids]+ds*r)
    # Complete the one open sector of each boundary cell. Incoming and
    # outgoing boundary half-edges refer to the same terminal scale.
    rim = np.flatnonzero(~ok)
    incoming = rim[np.argsort(other[rim])]
    prev[rim[np.argsort(ids[rim])]] = incoming//3*3 + (incoming+1)%3
    i = np.arange(len(ids))
    j = prev
    base = n+len(F)
    v, w = base+i, base+j
    k = len(ids)
    faces = [np.column_stack((n+corners[j], n+corners[i], v,w)),
             np.column_stack((w,v,v+k,w+k)), np.column_stack((ids[i],w+k,v+k))]
    # Close the tiny ends of the loft at the nose and tail or inside
    # the armpit and knuckles. Boundary duals end at the first/last row.
    for count, start in ((counts[0],0), (counts[-1],n-counts[-1])):
        ix = np.flatnonzero(~ok & (ids >= start) & (ids < start+count))
        q = np.argsort(ids[ix])
        z = n+corners[ix[q]]
        faces.append((z[::-1] if not start else z)[None,:])
    pos = np.concatenate(points)
    col = np.concatenate(colors)
    span = np.concatenate(span)
    x,y,z = pos.T
    tide = 139 - .181*y + 43*bell(y-200,157) + 6*sin(.056*y+1.3*sin(.04*x)) + 1.6*cos(.22*x+.36*y)
    wet = smooth(-3.1,2.7,tide-z)
    if not leg:
        # A last wash over the hip and tail behind the waterline.
        wet = np.maximum(wet, .68*smooth(593,767,span))
        wet += (.09+.065*cos(.12*x+.04*y))*(1-wet)*smooth(230,51,span)
    # A narrow silt deposit just above the tide mark, broken on the crowns.
    mud = (.34+.25*sin(.12*y+sin(.27*z)))*bell(z-tide-3,5.6)
    mud += .12*smooth(78,4,z)*(.5+.5*sin(.18*x-.09*y))
    col = mix(col,tint('926F47'),mud)
    col *= (1-.44*wet)[:,None]
    o = mesh(parent, name, pos, faces, material('scales',.496,.315,True),col,wet)
    o['scales'] = int(n)
    return o,pos,span


def openings(parent, chart, side):
    """Use the undimpled skull for the projection of the lids. Depress the
    tear duct into the inner canthus and carry the dark stripe past the eye."""
    angle = np.arange(96)[None,:]*(TAU/96)
    cs, sn = cos(angle), sin(angle)

    def lidpoint(u, v):
        return chart.sample(96+u, side*(1.077-(v-.042*u)/44))

    front, _ = lidpoint(-15.,0.)
    back, _ = lidpoint(15.,0.)
    roof, _ = lidpoint(0.,10.)
    jaw, _ = lidpoint(0.,-10.)
    uvec, vvec = unit(back-front), unit(roof-jaw)
    norm = side*unit(np.cross(uvec,vvec))
    vvec = side*unit(np.cross(norm,uvec))
    eye = (front+back+roof+jaw)*.25 + norm*.22

    def oval(r):
        u = cs*r*12.4
        v = (5.92*sn-1.56*abs(sn)+.48*cs-.72*cos(2*angle)-.35*sin(3*angle))*r
        return u,v

    def globe(u,v):
        depth = 4.52-.023*(u*u+v*v)
        return eye+u[...,None]*uvec+v[...,None]*vvec+depth[...,None]*norm

    r = np.linspace(.0001,1.04,40)[:,None]
    u,v = oval(r)
    rho = np.hypot(u+1.36,v-1.34)
    striae = sin(np.arctan2(v-.6,u+1.12)*59 + .9*sin(rho*2))
    iris = mix(tint('2B170E'),tint('64402A'),.61+.21*striae+.12*cos(rho*6))
    iris = mix(iris,tint('110F10'),smooth(6.2,7.3,rho))
    iris = mix(iris,tint('090812'),smooth(4.93,4.58,rho))
    p = globe(u,v)
    mesh(parent,'Cornea',p,rings(p,side>0),material('cornea',.063,.58,grain=False),iris)

    P,C = [],[]
    for radius, h, blend, pigment in ((.98,.06,0,'251D19'),(1.04,1.27,0,'392721'),
            (1.13,1.67,.03,'B59963'),(1.27,1.85,.13,'A38253'),(1.37,1.59,.30,'826544'),
            (1.49,.46,.49,'38261A'),(1.58,1.0,.64,'65503B'),(1.75,1.12,.89,'52402A'),
            (1.98,-1.26,1,'453522')):
        u,v = oval(radius)
        pt, n = lidpoint(u,v)
        ripple = (.185*sin(angle*41)+.13*sin(angle*27)+.18*cos(angle*13))*(radius-.84)*2
        ring = mix(globe(u,v)+norm*h,pt+n*h,blend) + ripple[...,None]*norm
        P.append(ring[0])
        C.append(tint(pigment)*(.61-.24*sn+.23*sin(angle*47)+.18*cos(angle*14)).T)
    P = np.array(P)
    mesh(parent,'Lids',P,rings(P,side>0),material('eyelids',.43,.35),np.array(C))

    for nose in (True, False):
        # A bevel asymmetrical enough to break the outline on the sky side.
        P,C = [],[]
        for radius, depth, pigment in ((.001,.35,'120C0B'),(.48,.55,'211310'),
                (.77,.68,'2A1B18'),(.87,.94,'533528'),(.97,1.25,'8B6749'),
                (1.06,1.5,'927457'),(1.18,.88,'76583D'),(1.29,-.5,'503D30')):
            if nose:
                u = cs*radius*6.65
                v = sn*radius*3.45*(1-.21*cs)
                p,n = chart.sample(24+u, side*(1.30-(v+.16*u)/24))
            else:
                v = sn*radius*16.6
                p,n = chart.sample(159+cs*radius*9.5+7*v/53, side*(1.62-v/53))
            P.append((p+n*depth)[0])
            C.append(tint(pigment)*(.77+.18*cos(angle*16)+.11*sn).T*(1 if nose else .45))
        P = np.array(P)
        mesh(parent, 'Naris' if nose else 'Ear',P,rings(P,side>0),
             material('recess',.62,.12),np.array(C))

    s = np.linspace(.18,145,181)[:,None]
    offset = np.array([-.065,-.037,-.021,0,.019,.036,.062])
    p,n = chart.sample(s,side*(lip(s)+offset))
    fade = smooth(145,111,s)
    p += n*(fade*np.array([-.4,.27,.93,1.51,.99,.24,-.5]))[...,None]
    c = np.array([tint(h) for h in ('866546','533521','301D11','160E0C','2A1710','66472F','AF854F')])
    mesh(parent,'Jaw line',p,[
        rings(p,side<0)[0].reshape(len(p)-1,len(offset),4)[:,:-1].reshape(-1,4)],
        material('mouth',.64,.18),np.broadcast_to(c,p.shape))


def sweep(table, n=88, m=48):
    """Cross sections of a limb from girdle through elbow to palm."""
    end = table[-1][0]
    s = np.linspace(0,end,n)
    x,y,z,w,h = spline(table,s).T[...,None]
    axis = unit(np.gradient(xyz(x,y,z),axis=0))
    wide = unit(np.cross(axis, [0,0,1]))
    vertical = np.cross(wide,axis)
    a = np.arange(m)[None,:]*(TAU/m)
    points = xyz(x,y,z)+wide*(w*sin(a))[...,None]+vertical*(h*cos(a))[...,None]
    return points


def bent_leg(side, fore):
    if fore:
        # Elbow points back, carpus turns outwards. The far wrist is
        # further ahead than the near wrist in the initial four-point stance.
        knots = [(0, 40,-130,111,9,11),(32, 69,-120,106,41,47),
                 (69,103,-106, 88,37,41),(99,128,-98, 67,32,33),
                 (120,145,-98, 54,29,28),(140,161,-108,44,30,32),
                 (165,174,-126,32,28,29),(191,182,-152,23,21,20),
                 (211,188,-170,16,17,15),(228,194,-185,13,23,13),
                 (246,201,-200,10,25,10),(258,205,-210,9,13,7),
                 (264,207,-214,9,1,1)]
    else:
        knots = [(0, 55,163,99,8,10),(35,91,148,86,49,54),
                 (76,125,126,69,50,52),(107,152,111,53,42,45),
                 (135,177,111,41,33,35),(156,192,126,35,30,32),
                 (187,198,155,31,32,31),(213,194,181,26,26,26),
                 (245,185,211,19,19,18),(264,181,229,13,21,14),
                 (282,182,246,10,26,10),(296,186,260,9,18,8),
                 (305,190,267,9,1,1)]
    end = knots[-1][0]
    # On the far foreleg open the elbow early and pull the toes forward.
    table = []
    for s,x,y,z,w,h in knots:
        bias = smooth(10,end,s)
        if side < 0:
            x += (31-34*bias if fore else -16)*bias
            y -= (42 if fore else 34)*bias
        if fore:
            x -= 9+22*bias
            y += 14+26*bias
        else:
            x += 3-34*bias**3
            y -= 29+22*bias
        table.append((s,side*x,y,z,w,h))
    p = sweep(table,250,92)
    t = np.linspace(0, end, len(p))[:,None]
    a = TAU*np.arange(p.shape[1])[None,:]/p.shape[1]
    # Short, unequal skin pleats at the inner elbow and wrist.
    for st,am in ((96,.046),(119,.082),(133,.053),(end-53,.077),(end-43,.051)):
        q = t-st-6*cos(2*a+st)
        f = am*(bell(q,4)-bell(q-5,2.7))
        p += (p-p.mean(axis=1,keepdims=True))*f[...,None]
    p[...,2] = np.maximum(p[...,2],.03)
    return Chart(p,end), np.array(table[-3][1:4])


def foot_step(o, p, s):
    # Heel off, an outward arc, pads touching before the tips uncurl.
    w = smooth(20,226,s)
    reach = xyz(7*w, -46*w, 3*bell(s-121,61))
    lifted = xyz(17*w,-5*w, 41*w+9*bell(s-144,54))
    if np.min(s) > 220:
        lifted[:,2] -= 17*smooth(252,330,s)
    key(o,'Reach',p+reach)
    key(o,'Lift',p+lifted)


def leg(parent,side,fore):
    chart, palm = bent_leg(side,fore)
    end = chart.end
    o,p,s = scale_sheet(parent,'Foreleg' if fore else 'Hind leg',chart,
            [(0,5,5),(67,6.1,6.4),(117,4.8,4.9),(165,5.4,5.1),(end-54,3.4,4),(end,3.5,3.5)],
            530+side+7*fore,True)
    step = fore and side==1
    if step:
        foot_step(o,p,s)
    horn = material('horn',.343,.37)
    skin = material('fingers',.34,.32)
    for i in range(5):
        # Thumb short, fourth digit longest. Hind feet trail outwards.
        length = ((31,43,52,58,42) if fore else (36,53,66,73,47))[i]
        angle = ((-47,-17,10,38,76) if fore else (-116,-80,-51,-20,26))[i]*pi/180
        if not fore:
            angle = pi + (.775-.38*i)
        f = np.array([side*sin(angle),-cos(angle),0.])
        tangent = np.array([side*cos(angle),sin(angle),0.])
        root = palm + np.array([side*(i-2)*8, (i-2)*3.3, -1.4])
        if not fore:
            root = palm + np.array([side*(i-2)*8, -(i-2)*1.9, -1.5])
        # Slight arch over each knuckle with a row of transverse scutes.
        t = np.linspace(-.16,1,54)[:,None]
        a = np.arange(16)[None,:]*TAU/16
        fold = cos((t+.03)*TAU*(7+i))
        knuckle = bell(t-.38,.092)+bell(t-.87,.082)
        axis = root+length*t*f + (2.4*sin(t*pi)) * tangent
        axis[:,2] = 6.1+2.6*knuckle[:,0]+1.4*cos(t[:,0]*5)
        rad = 6.8-3.0*t+.74*knuckle+.39*fold
        v = axis[:,None,:]+(rad*sin(a))[...,None]*tangent+xyz(0,0,rad*.91*cos(a))
        v[...,2] = np.maximum(.08,v[...,2])
        col = mix(tint('2A251F'),tint('766147'),.31+.076*fold+.18*cos(3*a+9*t+i))
        digit = mesh(parent,'Digit',v,rings(v,side<0),skin,col)
        if step:
            foot_step(digit,v.reshape(-1,3),np.broadcast_to(246+t*length,v.shape[:2]).ravel())
        # Taper along a hooked centre line. The pale wear facet lies under
        # the curve. There is no ball at the joint between toe and nail.
        t = np.linspace(0,1,20)[:,None]
        l = 16.8+2*sin(3*i)
        start = axis[-1]-f*3
        axis = start+l*(1.3*t-.3*t*t)*f + 2.4*t*t*tangent
        axis[:,2] += (9.3*t-15.3*t*t)[:,0]
        tangent3 = unit(np.gradient(axis,axis=0))[:,None,:]
        up = side*unit(np.cross(tangent,tangent3))*(-1)
        rad = 3.9*(1.004-t)**.72
        v = axis[:,None,:]+(rad*sin(a))[...,None]*tangent+up*(rad*1.28*cos(a))[...,None]
        col = mix(tint('312920'),tint('938B7B'),.21-.115*cos(a)+.43*t)
        nail = mesh(parent,'Hook',v,rings(v,side<0),horn,col)
        if step:
            foot_step(nail,v.reshape(-1,3),np.broadcast_to(246+length+t*l,v.shape[:2]).ravel())


def tongue(parent):
    sheen = material('tongue',.215,.52,grain=False)
    a = np.arange(20)[None,:]*(TAU/20)
    for branch in (0,-1,1):
        s = np.linspace(76,144,45)[:,None] if branch else np.linspace(-9,80,48)[:,None]
        t = s/144
        fork = np.maximum(0,(s-76)/68)
        w = (2.86*(1.03-fork)**.78 if branch else 6.5-2.3*t)
        h = w*(.81 if branch else .55)
        x = w*sin(a)+branch*(2.15+21*fork**1.49)
        z = h*cos(a)-.83*bell(x,1.7)-43*t*t+6*sin(pi*t)-branch*9*fork**1.6
        p = xyz(x,-s,z)
        color = mix(tint('60577E'),tint('383671'),.52+.36*sin(t*3.5)+.1*sin(3*a))
        color = mix(color,tint('161B38'),smooth(.68,1,t+0*a))
        ob = mesh(parent,'Fork' if branch else 'Tongue',p,rings(p,True),sheen,color)
        ob.location = (.084,-.483,.234)
        ob.rotation_euler.z = .382
        ob['flick'] = 1
        key(ob,'Scent',p+xyz(5*t*t,0,32*np.maximum(0,t)**2.2-branch*3.8*fork))


def beads(root, chart, head):
    """Refracting drops, mostly tucked under the jaw and in the pleats."""
    water = K.mat('Salvator | water','#F0F7FF',rough=.054,trans=1,ior=1.333,ao=0)
    # Pendant under the chin. Narrow neck stretched by the weight of the
    # lower lobe. Conserve volume as it gathers once over the two beats.
    origin,_ = chart.sample(98.,2.93)
    h,r = np.array([(-17,.08),(-16.4,2.2),(-15.1,3.7),(-13.6,4.39),(-11.4,4.55),
                    (-9.3,4.16),(-6.4,2.92),(-4,2.34),(-2,2.39),(0,3.06),(2,3.8)]).T
    a = TAU*np.arange(32)[None,:]/32
    p = xyz(sin(a)*r[:,None],-cos(a)*r[:,None],h[:,None])
    drop = mesh(head,'Runoff',origin+p,rings(p),water)
    key(drop,'Ribs',origin+p*np.array([.854,.854,1.37]))
    for s,a,r,length in ((54,2.24,2.6,1.3),(66,2.34,1.2,1.1),(118,2.46,4.9,1.57),
                          (136,-2.05,2.8,1.23),(161,2.23,1.9,1.23),(214,2.39,3.9,1.6),
                          (278,1.65,4.3,1.26),(309,1.5,1.75,1.1),(310,-1.69,3.3,1.43),
                          (468,1.32,5.3,1.5),(476,1.29,1.45,1.1),(590,-1.42,4.1,1.57),
                          (608,1.36,2.6,1.3),(774,1.11,4.6,1.22),(900,1.04,5.2,1.26),
                          (621,.85,4.8,1.3),(628,.80,1.9,1.1),(731,-.93,3.8,1.17),
                          (235,1.27,3.5,1.2),(238,1.19,1.4,1.1),
                          (715,-.29,6.4,1.01),(723,-.24,2.9,1.),(752,.34,4.1,.88),
                          (762,.32,1.9,1.),(806,-.49,3.4,1.),(891,.29,4.9,1.07),
                          (1050,.9,3.5,1.33),(1135,.66,2.7,1.12)):
        p,n = chart.sample(float(s),float(a))
        b = np.linspace(-1.57,1.57,17)[:,None]
        t = np.arange(24)[None,:]*TAU/24
        w = r*cos(b)*(1-.26*sin(b))
        pos = p+n*(1.+.36*r)+xyz(w*sin(t),-w*cos(t),length*r*sin(b))
        ob = mesh(head if s<180 else root,'Bead',pos,rings(pos),water)
        if s>=180:
            breathe(ob,pos.reshape(-1,3),np.full(pos.shape[0]*pos.shape[1],s))


def breathe(o,p,s):
    chest = bell(s-492,132)
    x,y,z = p.T
    breath = xyz((x+6)*.061*chest,-1.3*chest,z*.031*chest)
    head = smooth(675,177,s)
    weight = xyz(8*head,-24*head,6*head*smooth(4,87,z))
    key(o,'Ribs',p+breath)
    key(o,'Transfer',p+weight)


def pose(root, beat=0., planted=False):
    """Two flicks and a single forefoot step. Times in beats."""
    t = float(beat)*14.
    ease = PC.ease
    step = ease(5,23,t)
    lift = ease(2,11,t)*(1-ease(13,23,t))
    weight = ease(1,26,t)
    ribs = .5-.5*math.cos(TAU*max(0,min(t,27))/27)
    flick = max(ease(1,4.5,t)*(1-ease(6,10,t)),ease(12,16.5,t)*(1-ease(19,23,t)))
    scent = math.sin((t-2.6)*.96)*flick
    if planted:
        lift = step = weight = 0.
    keys = dict(Transfer=weight,Reach=step,Lift=lift,Ribs=ribs,Scent=scent)
    for o in root.children_recursive:
        if o.get('piece_part')=='head':
            o.location=(.008*weight,-.024*weight,.006*weight)
        if o.get('flick'):
            o.scale = (.012+.988*min(flick*3,1),.001+.999*flick,.004+.996*flick)
        if o.type=='MESH' and o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks[1:]:
                k.value=keys[k.name]
    return root


def _build(stance):
    if stance not in ('rest','walk'):
        raise ValueError(stance)
    start = time.perf_counter()
    root,action = PC.token('monitor')
    head = PC.node('Monitor • muzzle',action)
    head['piece_part'] = 'head'
    chart = body()
    o,p,s = scale_sheet(action,'Hide',chart,
          [(0,3.4,4.3),(13,4.9,5.4),(54,5.9,5.7),(92,4.97,4.95),(122,4.1,4.05),
           (149,3.1,3.2),(164,3.36,3.4),(198,3.8,4.2),(259,4.39,4.75),
           (358,5.3,5.0),(454,6.91,5.9),(584,7.66,6.0),(700,6.64,5.8),
           (769,7.2,6.7),(975,8.1,6.5),(1350,6.4,4.1),(1650,4.2,2.7),(1780,3,1.6)],471)
    breathe(o,p,s)
    for side in (1,-1):
        openings(head,chart,side)
        leg(action,side,True)
        leg(action,side,False)
    tongue(head)
    beads(action,chart,head)
    pose(root, 1.17 if stance=='walk' else 0)
    root['build_seconds'] = time.perf_counter()-start
    print('MONITOR %.3f s, %s scales' % (root['build_seconds'],
          sum(o.get('scales',0) for o in root.children_recursive)), flush=True)
    return root


def build(pose='rest'):
    return _build(pose)


