"""Shots 40/41. Unstretched print coordinates, two leaves of foil, one free surface.
Wrap bay's label and torn callbacks with add(S, play). Distances in pouch units.
"""
import math
import time

import bpy
import numpy as np
from mathutils import Vector
from functools import wraps

import kit
from models import gel as stock
from film import BEAT

CUT = stock.CUT + .011        # the base sits .011 above the origin in stock.surface
NIGHT = (.0221, .0260, .1010, 1.)  # #0B1557 after PBR Neutral and the day lift
sin, cos, exp = np.sin, np.cos, np.exp
ease = stock.ease


def motion(f):
    # A little nick, a catch under tension, then through and away.
    lead = .333*ease(f, .1, 4.4) + .028*ease(f, 4.4, 6.6) + .639*ease(f, 6.3, 10.6)
    flight = max(0., f-10.6)
    snap = math.sin(1.52*flight) * math.exp(-.56*flight)
    load = (.70*ease(f, 0, 3.8) + .30*ease(f, 4, 6.8))*(1.-ease(f, 9.4, 11.8)) - .56*snap
    pitch = .59*ease(f, 10, 24) + .033*snap
    return lead, flight, load, pitch


def rotate(y, z, a):
    return y*cos(a) - z*sin(a), z*cos(a) + y*sin(a)


def mouth(f):
    a = motion(f)[-1]
    y, z = rotate(0., CUT-1.32, a)
    return Vector((0, y, 1.32+z+.245*(1-cos(a))))


def crease(v):
    return (1.-1.55*v*v)*exp(-v*v)


class Foil:
    """The two stock surfaces share a ragged material-space cut. Only the
    unloaded part separates. Buckling at the crimp persists after release."""
    def __init__(self, o):
        self.mesh = me = o.data
        self.stress = me.attributes.new('tension', 'FLOAT', 'POINT')
        for m in list(me.materials)[:2]:
            n, l = m.node_tree.nodes, m.node_tree.links
            b = n['Principled BSDF'].inputs
            a = n.new('ShaderNodeAttribute')
            a.attribute_name = 'tension'
            tint = n.new('ShaderNodeMixRGB')
            l.new(b['Base Color'].links[0].from_socket, tint.inputs[1])
            tint.inputs[2].default_value = (.86, .89, .98, 1)
            l.new(a.outputs['Fac'], tint.inputs[0])
            l.new(tint.outputs[0], b['Base Color'])
            b['Coat Roughness'].default_value = .101
        silver = me.materials[2].node_tree.nodes['Principled BSDF'].inputs
        silver['Roughness'].default_value = .205
        self.stock = []
        for strip in (False, True):
            u, v, _ = stock.pattern(strip)
            x, y, z = stock.surface(strip, 0).reshape(2, *u.shape, 3).astype(float).transpose(3, 0, 1, 2)
            # Sheared V teeth. Four mesh columns per tooth and a taper into the corners.
            end = np.minimum(v, stock.H-v)
            # Localise the rounded corners to the margins. Compressing the
            # entire row would drive adjacent teeth across each other.
            edge = u-.5
            margin = np.maximum(abs(edge)-.407, 0.)/.093
            x = np.where(end < .060, edge + (x-edge)*margin, x)
            tooth = (.5-.5*cos(76*np.pi*u))*ease(end, .043, 0)*ease(abs(edge), .407, .376)
            z += np.where(v > 1.3, -.012, .012)*tooth
            # Folds follow several short, non-parallel paths from a sealed edge.
            # Their highlights peter out before they reach the printed characters.
            d = np.maximum(0., end-stock.SEAL)
            side = np.array([-1., 1.])[:, None, None]
            r = np.where(v > 1.3, u, 1-u)
            soft = ease(d, .0, .046)*ease(abs(u-.5), .5, .47)
            for x0, slope, length, width, amp in (
                (.028,.76,.37,.014,.008), (.036,.14,.49,.018,-.014),
                (.095,.49,.26,.026,-.011), (.203,-.28,.42,.014,.008),
                (.23,.36,.14,.013,-.004), (.36,-.22,.20,.016,-.007),
                (.53,.61,.16,.018,.005), (.72,-.43,.32,.019,-.007),
                (.81,.37,.31,.011,.007), (.934,-.57,.32,.018,.012),
                (.963,-.16,.53,.019,-.010)):
                q = (r-x0-slope*d*(1.-.55*d) + .008*side*sin(d*13+x0))/(width+.028*d)
                y += side*amp*crease(q)*exp(-(d/length)**2)*soft
            # Shallow oil canning, visible principally in the reflected strips.
            y += side*soft*(.0039*sin(16*u+4*v)*sin(v*9-u*4)+.0019*sin(34*u-6*v)*cos(4*v+2*u))
            y += .006*sin(15*u+2*v)*ease(end, .32, .06)
            y += side*.026*ease(end, .18, .52)*(1-(2*u-1)**2)
            # Never pinch the two aluminium plies through one another.
            y = y.mean(axis=0)+side*np.maximum(.0022, .5*(y[1]-y[0]))
            self.stock.append((u, v-CUT+.011, x, y, z, side))
        self.pose(0.)

    def pose(self, f):
        lead, flight, pull, pitch = motion(f)
        xyz, stress = [], []
        for strip, (u, h, X, Y, Z, side) in enumerate(self.stock):
            x, y, z = X.copy(), Y.copy(), Z.copy()
            free = np.maximum(0., lead-u)
            released = ease(lead-u+flight*.31, 0., .215)
            # Fan of tensile creases ahead of the advancing crack, recoiling behind it.
            d = abs(h)
            for slope, width, amp in ((-.67, .024, -.020), (.0, .033, .013),
                                      (.68, .021, -.021), (1.52, .031, .012)):
                q = (u-lead-slope*d)/(width+.18*d)
                y += pull*amp*crease(q)*exp(-d*2.9)*ease(d, 0., .058)
            tip = exp(-((u-lead)/.133)**2)
            y += .027*tip*pull*exp(-d*5.2)
            z += .045*tip*pull*exp(-d*6)
            stress.append(np.broadcast_to((.71*tip*abs(pull)*exp(-d*52) +
                          .51*released*exp(-d*163))*(.89+.11*sin(107*u)), x.shape).ravel())
            if not strip:
                lip = released*ease(h, -.45, 0.)
                across = (1.-(2*u-1)**2)**.68*ease(abs(2*u-1), 1., .93)
                squeeze = ease(f, 9, 14)*(1-.75*ease(f, 15, 21))
                y += side*lip*across*(.144+.024*sin(10*u+1.)+.042*ease(h, -.064, 0))
                y += released*side*across*.035*squeeze*exp(-((h+.31)/.21)**2)
                depth = .5*(Y[1]-Y[0])-.0022
                y -= side*.29*depth*ease(f, 15, 23)*ease(h, -.12, -.78)
                x -= .043*(2*u-1)*lip
                z += lip*(.026*sin(11*u)-.017*(2*u-1)**2 + side*across*(.073+.033*cos(u*12)))
                z -= .036*lip*ease(h, -.205, 0)*across
            else:
                # Integrate the neutral axis by arc length; rotate both plies around
                # it so the stiff crimp stays wide even when the free tip flips over.
                s = np.linspace(0., 1., 513)
                a = 2.64*ease(s, 0, .64)+.71*np.maximum(s-.64, 0.)
                a *= 1.-.22*ease(flight, 0, 3)
                free = np.maximum(0., lead-u+((u-.5)-x)*ease(h, .0, .11))
                def integral(g):
                    return np.interp(free, s, np.r_[0., np.cumsum(g[:-1]+g[1:])/1024.])
                wing = np.interp(free, s, a)
                # Curl in an oblique plane. Unwind the width vector as the
                # curvature increases so the teeth can't fold through the cut.
                plane = .74
                roll = plane-1.54*ease(free, 0., .50)
                y = y.mean(axis=0)+side*(.0022+(.5*(y[1]-y[0])-.0022)*(1.-.82*released))
                along = (z-CUT)*sin(roll)-y*cos(roll)
                normal = (z-CUT)*cos(roll)+y*sin(roll)
                x += free-integral(cos(a))+along*sin(wing)
                arc = integral(sin(a))+along*cos(wing)
                y = normal*sin(plane)-arc*cos(plane)
                z = CUT+normal*cos(plane)+arc*sin(plane)+.016*ease(free, 0., .085)
                x, z = rotate(x-.41, z-CUT-.26, -.51*flight)
                x += .41+.31*flight
                y -= .12*flight
                z += CUT+.26+.21*flight-.013*flight**2
            bend = pull*(Z/stock.H)**2
            x, y = rotate(x, y, .135*bend)
            x += .084*bend
            z += .024*bend*(u-.4)
            a = pitch if not strip else pitch*(1.-ease(flight, 0., 2.))
            y, z = rotate(y, z-1.32, a)
            xyz.append(np.stack([x, y, z+1.32+.245*(1-cos(a))], axis=-1).ravel())
        self.mesh.vertices.foreach_set('co', np.concatenate(xyz).astype('f4'))
        self.stress.data.foreach_set('value', np.concatenate(stress).astype('f4'))
        self.mesh.update()


def enhance(build):
    """Place this decorator directly below @shot on bay.label and bay.torn."""
    @wraps(build)
    def wrapped(S):
        return add(S, build(S))
    return wrapped


def add(S, play):
    """Keep bay's lens, camera path, lights, foil and both original UV maps."""
    if getattr(play, '_gel', False):
        return play
    start = time.perf_counter()
    pouch = next(o for o in S.tracked if o.type == 'MESH' and o.name.startswith('Gel'))
    foil = Foil(pouch)
    if S.cfg['still']:
        def hold(t):
            return play(0.)
        hold._gel = True
        print('GEL still build %.3fs' % (time.perf_counter()-start), flush=True)
        return hold

    # Keep the travelling crimp sharp during the upward camera move.
    S.cfg['blur'] = min(S.cfg['blur'], .22)
    paint = S.lives.pop()
    fluid = Liquid()
    paper = next(n for n in bpy.context.scene.world.node_tree.nodes
                 if n.type == 'BACKGROUND' and n.name != 'Background')
    def act(t):
        f = max(0., min(t*BEAT, 27.))
        # Start following the opening while the strip is still in frame.
        play((f+3*ease(f, 4, 18))/BEAT)
        pouch.hide_render = f >= 27
        c = S.C
        c.data.clip_start = .015
        q = c.rotation_euler.to_matrix()
        up, forward = q.col[1], -q.col[2]
        m = mouth(f)
        c.location += forward*(.54*ease(f, 15, 26))
        view = m-c.location
        h = (.317-.414*ease(f, 2, 16))*view.dot(forward)*36/c.data.lens
        c.location += up*((view.dot(up)-h)*ease(f, 1, 9))
    act._gel = True

    def expose(t):
        f = max(0., min(t*BEAT, 27.))
        # Retain the studio's evening change but let the gel trigger it.
        paint(max(0., (f-8.4)*1.44)/BEAT)
        if f >= 20:
            paper.inputs[0].default_value = NIGHT
        pouch.hide_render = f >= 27
        if f < 27:
            foil.pose(f)
        fluid.pose(f, S.C)
    S.live(expose)
    print('GEL build %.3fs' % (time.perf_counter()-start), flush=True)
    return act


def liquid_material():
    """One refracting boundary. Long paths are indigo, thin films sapphire.
    The last few centimetres in front of the lens dissolve into the night."""
    m = bpy.data.materials.new('Gel • blackcurrant')
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    def node(kind, **inputs):
        a = n.new('ShaderNode'+kind)
        for name, value in inputs.items():
            a.inputs[name].default_value = value
        return a
    def pair(kind, a, b, fac=None):
        q = node(kind)
        for i, port in enumerate([a, b] if fac is None else [fac, a, b]):
            l.new(port, q.inputs[i])
        return q.outputs[0]

    output = node('OutputMaterial')
    absorption = node('VolumeAbsorption', Color=(.015, .373, .954, 1), Density=11.)
    scatter = node('VolumeScatter', Color=(.06, .40, 1., 1), Density=.50, Anisotropy=.28)
    medium = pair('AddShader', absorption.outputs[0], scatter.outputs[0])
    l.new(medium, output.inputs['Volume'])

    skin = node('BsdfGlass', Color=(.69, .86, 1., 1), Roughness=.046, IOR=1.385)
    facing = node('LayerWeight', Blend=.36)
    rim = node('ValToRGB')
    a, b = rim.color_ramp.elements
    a.color, b.color = (.0008, .004, .052, 1), (.002, .033, .24, 1)
    rim.color_ramp.elements.new(.68).color = (.002, .087, .44, 1)
    l.new(facing.outputs['Facing'], rim.inputs[0])
    light = node('Emission', Strength=.56)
    l.new(rim.outputs[0], light.inputs['Color'])
    body = pair('AddShader', skin.outputs[0], light.outputs[0])
    # At grazing incidence the crest projects onto itself. Let a little of
    # that light reach the lining even with Cycles refractive caustics off.
    path = node('LightPath')
    through = node('BsdfTransparent', Color=(.16, .42, .91, 1))
    body = pair('MixShader', body, through.outputs[0], path.outputs['Is Shadow Ray'])
    near = node('MapRange')
    near.interpolation_type = 'SMOOTHERSTEP'
    near.inputs[1].default_value, near.inputs[2].default_value = .48, .079
    l.new(node('CameraData').outputs['View Distance'], near.inputs[0])
    inside = node('Emission', Color=NIGHT, Strength=1.)
    l.new(pair('MixShader', body, inside.outputs[0], near.outputs[0]), output.inputs['Surface'])
    m.cycles.emission_sampling = 'NONE'
    return m


def surface(name, mat, rows, cols, count=1):
    """Build closed, outward-facing shells with one vertex at either pole.
    Coordinates are evaluated on rings; the two pole samples come last."""
    t = np.linspace(0., np.pi, rows+2)
    u = np.arange(cols)*(math.tau/cols)
    s, p = np.meshgrid((1.-cos(t[1:-1]))*.5, u, indexing='ij')
    s, p = np.r_[s.ravel(), 0., 1.], np.r_[p.ravel(), 0., 0.]
    j = np.arange(rows*cols).reshape(rows, cols)
    k = np.roll(j, -1, axis=1)
    floor = np.full(cols, rows*cols)
    caps = np.vstack((np.stack((floor, k[0], j[0]), axis=1),
                      np.stack((floor+1, j[-1], k[-1]), axis=1)))
    sides = np.stack((j[:-1], k[:-1], k[1:], j[1:]), axis=2).reshape(-1, 4)
    corners = np.r_[caps.ravel(), sides.ravel()]
    first = np.r_[np.arange(0, caps.size, 3), caps.size+np.arange(0, sides.size, 4)]
    def offsets(a, stride):
        return (a[None, :]+stride*np.arange(count)[:, None]).astype('i4').ravel()
    me = bpy.data.meshes.new(name)
    me.vertices.add(count*s.size)
    me.loops.add(count*corners.size)
    me.loops.foreach_set('vertex_index', offsets(corners, s.size))
    me.polygons.add(count*first.size)
    me.polygons.foreach_set('loop_start', offsets(first, corners.size))
    me.polygons.foreach_set('use_smooth', np.ones(count*first.size, bool))
    me.materials.append(mat)
    me.update(calc_edges=True)
    return kit.link(bpy.data.objects.new(name, me)), s, p


def write(o, xyz):
    o.data.vertices.foreach_set('co', np.ascontiguousarray(xyz, 'f4').ravel())
    o.data.update()


def spheroid(s, p):
    r = 2*np.sqrt(s*(1.-s))
    return np.stack((r*cos(p), r*sin(p), 2*s-1.), axis=-1)


def tongue(f, s, p, radius=1., eye=None):
    """Material coordinates (axial fraction, azimuth, depth). Both the meniscus
    and the entrained air use this same deformation, including the roll-over."""
    pitch = motion(f)[3]
    emerge, crest = ease(f, 9, 14), ease(f, 11, 17)
    stretch, rush = ease(f, 16, 25), ease(f, 21, 26)
    # The mass first clears the foil, then the leading film rolls over a
    # narrower waist. The extra length comes out of the collapsing pouch.
    length = -.08+.38*emerge+.37*ease(f, 12, 20)+.47*ease(f, 17, 26)
    angle = .20*ease(f, 13, 20)
    if eye is not None:
        # Last five exposures: approach along the line from mouth to entrance
        # pupil. Leave enough space for the near plane and shutter travel.
        v = eye-mouth(f)
        angle += rush*(math.atan2(-v.y, v.z)-pitch-angle)
        length += rush*(v.length-.084-length)
    w = -.23+(length+.23)*s
    exposed = ease(w, -.033, .21)
    cap = np.sqrt(np.maximum(0., 1.-np.maximum((s-.685)/.315, 0.)**2))
    foot = np.sqrt(np.maximum(0., 1.-np.minimum((s-.28)/.28, 0.)**2))
    shoulder = exp(-((s-.75)/.19)**2)
    waist = exp(-((s-.43)/.166)**2)*stretch
    rx = .246 + exposed*(.090*shoulder-.094*waist+.022*crest)
    ry = .137 + exposed*(.074*shoulder-.065*waist+.045*crest)
    # Low harmonics carried downstream. A shallow groove follows the curling
    # edge, dragging a narrow line of reflected light around the leading lobe.
    phi = p+1.46*s-.126*(f-10)
    a = radius*cap*foot
    a = a*(1.+a*exposed*(.127*sin(3*phi+.7)+.061*cos(5*phi+2*s)
                         -.119*exp(-((s-.68-.097*cos(phi*2))/.062)**2)))
    x, y = a*rx*cos(p), a*ry*sin(p)
    twist = exposed*(.62*crest-1.92*(s-.63)+.13*sin(.45*f+5*s))
    x, y = rotate(x, y, twist)
    wave = exposed*crest
    x += -.051*(1.-emerge)+wave*(.099*sin(6.1*s-1.8*stretch)-.040)*(1.-rush)
    y += wave*(.083*sin(5.4*s-.55)+.033-.088*ease(s, .68, .96))*(1.-rush)
    # A change of slope across the crest, continuous through the pole.
    w += wave*(.26*x-.145*y+.034*sin(14*x+4*s)*a)*(1.-.86*rush)
    y, z = rotate(y, w, pitch+angle)
    return np.stack((x, y, z), axis=-1) + tuple(mouth(f))


class Liquid:
    def __init__(self):
        self.mat = liquid_material()
        self.mass, self.s, self.p = surface('Gel • surge', self.mat, 104, 144)
        # Air inside the food has the reciprocal relative index of refraction.
        air = bpy.data.materials.new('Gel • air')
        air.use_nodes = True
        n, l = air.node_tree.nodes, air.node_tree.links
        b = n.new('ShaderNodeBsdfGlass')
        b.inputs['IOR'].default_value = 1./1.385
        b.inputs['Roughness'].default_value = .037
        l.new(b.outputs[0], n['Material Output'].inputs[0])
        rng = np.random.default_rng(184)
        count = 98
        self.air, s, p = surface('Gel • suspended air', air, 8, 14, count)
        self.bubbles = (rng.uniform(.42, .958, count), rng.uniform(0., math.tau, count),
                        rng.uniform(.34, .82, count))
        r = .0014+.009*rng.random(count)**4
        r[:5] = [.012, .010, .013, .008, .009]
        self.spheres = spheroid(s, p)[None, :, :]*r[:, None, None]
        self.drops = []
        # Birth on the moving crest, then lift, recoil into a bead and fall.
        for birth, u, a, size, velocity in (
            (14., .79, .18, .048, (.039, -.043, .115)),
            (15., .75, 3.37, .038, (-.017, -.079, .10)),
            (16.5, .84, 2.12, .019, (-.009, -.061, .139))):
            o, s, p = surface('Gel • bead', self.mat, 22, 32)
            self.drops.append((o, birth, u, a, size*spheroid(s, p), Vector(velocity)))
        self.strips = []
        for loc, size, height, color, watts in (
            ((-1.36, .52, 3.94), .21, 2.7, (.50, .83, 1.), 41),
            ((1.45, -.7, 3.57), .095, 1.54, (.76, .96, 1.), 23)):
            q = kit.light('AREA', loc, (0., -.4, CUT+.4), 0., size, color, height)
            q.visible_camera = q.visible_diffuse = False
            self.strips.append((q, watts))
        self.glow = kit.light('POINT', (0, 0, 0), k=0., color=(.015, .26, 1.))
        self.glow.data.shadow_soft_size = .105
        self.glow.visible_camera = self.glow.visible_glossy = False

    def pose(self, f, camera):
        show = 9.5 <= f < 27.
        self.mass.hide_render = self.air.hide_render = not show
        weight = ease(f, 9., 13.)*(1.-ease(f, 23., 26.))
        for o, watts in self.strips:
            o.data.energy = watts*weight
        self.glow.data.energy = .46*weight
        for o, birth, s, p, local, v in self.drops:
            o.hide_render = not show or f < birth-1.
            if o.hide_render:
                continue
            t = f-birth
            origin = Vector(tongue(min(f, birth), s, p, .62+.35*ease(t, -1, 0)))
            speed = v+Vector((0, 0, -.013*max(0., t)))
            o.rotation_euler = speed.to_track_quat('Z', 'Y').to_euler()
            extension = 1.+.96*exp(-((t-.65)/1.38)**2)
            xyz = local.copy()
            xyz[:, :2] *= ((1.+.26*xyz[:, 2:]/local[-1, 2])/math.sqrt(extension))
            xyz[:, 2] *= extension
            o.location = origin+v*max(t, 0.)+Vector((0, 0, -.0065*max(t, 0.)**2))
            write(o, xyz)
        if not show:
            return
        eye = camera.location
        write(self.mass, tongue(f, self.s, self.p, eye=eye))
        centres = tongue(f, *self.bubbles, eye=eye)
        write(self.air, centres[:, None, :]+self.spheres)
        self.glow.location = tongue(f, .57, 1.82, .31, eye)
