"""Inflated race gel. -Y front, Z up, base at zero, plates in tex/gel from scripts/gel_print.py.

build() returns a closed pouch with an integral tear band. Call tear(frame / 24)
on each of frames 0..24 at 30 fps. Parenting and local coordinates survive the entire shot.
The cut follows the V notch. The heat seals, short shoulder gathers, convex fill,
silver lining and curling band are geometry, with print UVs fixed to the film.

./go models/gel.py quick     standard kit check and small proofs
./go models/gel.py test      small lighting / motion proof
./go models/gel.py proofs    production contact sheets and closed .blend
"""
import os
import sys
import math
import bpy
import numpy as np
import kit
from mathutils import Vector

ART = os.path.join(kit.HERE, 'tex', 'gel')
H, CUT, SEAL, NX = 2.6, 2.345, .182, 152
FRAMES = 24
_parts = None


def ease(v, lo=0., hi=1.):
    t = np.clip((v - lo) / (hi - lo), 0., 1.)
    return t*t*(3.-2.*t)


def rows(strip):
    # Resolve the die ribs at 8 samples per pitch and the notch at 2.5 mm per BU.
    stops = ([(CUT, 0), (2.38, 14), (H-SEAL, 8), (H, 88)] if strip else
             [(0., 0), (SEAL, 88), (.51, 42), (2.07, 76), (2.31, 36), (CUT, 14)])
    return np.concatenate([[stops[0][0]]] +
        [np.linspace(a, b, n+1)[1:] for (a, _), (b, n) in zip(stops, stops[1:])])


def pattern(strip):
    u, v = np.meshgrid(np.linspace(0., 1., NX+1), rows(strip))
    # Both halves use the same seeded line in flat stock coordinates.
    rip = (.0024*np.sin(u*24) + .0013*np.sin(53*u+2) +
           .00085*np.sin(u*134) + np.random.default_rng(754).uniform(-.00125, .00125, NX+1))
    return u, v, v + rip*ease(abs(v-CUT), .038, 0.)*ease(u, .03, .12)


def coat(side):
    m = kit.mat('gel.'+side, '#E4ECF3', rough=.29, spec=.32, coat=.75, coat_rough=.155, ao=0)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bs = nodes['Principled BSDF'].inputs
    if 'Film print' in nodes:
        return m

    def image(suffix):
        n = nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(os.path.join(ART, side+suffix+'.png'), check_existing=True)
        n.interpolation = 'Linear'
        n.extension = 'EXTEND'
        if suffix:
            n.image.colorspace_settings.name = 'Non-Color'
        return n

    print_node = image('')
    print_node.name = 'Film print'
    print_node.location = (-800, 350)
    links.new(print_node.outputs[0], bs['Base Color'])
    if side == 'front':
        mask = image('-metal')
        mask.location = (-800, 0)
        # Exposed aluminium has its own neutral reflectance and lower roughness.
        mix = nodes.new('ShaderNodeMixRGB')
        mix.location = (-410, 300)
        # Half-tone regions are tinted metallic ink. Neutralise only the
        # exposed foil, so the colour of the printed race stripes survives.
        bare = nodes.new('ShaderNodeMapRange')
        bare.inputs[1].default_value, bare.inputs[2].default_value = .63, .96
        bare.location = (-600, 60)
        links.new(mask.outputs[0], bare.inputs[0])
        links.new(bare.outputs[0], mix.inputs[0])
        links.new(print_node.outputs[0], mix.inputs[1])
        mix.inputs[2].default_value = (.895, .914, .94, 1)
        links.new(mix.outputs[0], bs['Base Color'])
        links.new(mask.outputs[0], bs['Metallic'])
        for i, (key, a, b) in enumerate([('Roughness', .29, .075), ('Coat Weight', .75, .04)]):
            q = nodes.new('ShaderNodeMapRange')
            q.location = (-410, 30-275*i)
            q.inputs[3].default_value, q.inputs[4].default_value = a, b
            links.new(mask.outputs[0], q.inputs[0])
            links.new(q.outputs[0], bs[key])
    # The crimp is a coloured aluminium laminate. Pressing thins the blue
    # lacquer along each ridge, leaving a slightly brighter, satiny crown.
    seal = nodes.new('ShaderNodeAttribute')
    seal.attribute_name = 'seal'
    seal.location = (-850, -570)
    crest = nodes.new('ShaderNodeAttribute')
    crest.attribute_name = 'crest'
    crest.location = (-850, -790)
    for i, (key, value) in enumerate((
            ('Base Color', (.090, .220, .54, 1.)), ('Metallic', .71),
            ('Roughness', .225), ('Coat Weight', .34))):
        mix = nodes.new('ShaderNodeMix')
        mix.location = (-150, 345 - i * 195)
        rgb = key == 'Base Color'
        mix.data_type = 'RGBA' if rgb else 'FLOAT'
        links.new((crest if rgb else seal).outputs['Fac'], mix.inputs[0])
        a = 6 if rgb else 2
        if bs[key].is_linked:
            links.new(bs[key].links[0].from_socket, mix.inputs[a])
        else:
            mix.inputs[a].default_value = bs[key].default_value
        mix.inputs[a+1].default_value = value
        links.new(mix.outputs[2 if rgb else 0], bs[key])
    return m


def press(u, v):
    """Register the shallow steel die and the thinner lacquer in stock space."""
    e = np.minimum(v, H - v)
    seal = ease(e, SEAL, SEAL - .006)
    band = ease(e, .009, .023)*ease(e, SEAL-.003, SEAL-.015)
    phase = (e - .017 + .00052*np.sin(14*u + v) + .00032*np.sin(39*u - 4*v))/.018
    rib = np.cos(2*np.pi*phase)
    grain = np.sin(2*np.pi*(23*u + .18*np.cos(v*29) + .12*np.sin(10*u)))
    depth = band*(.00138*rib + .00052*grain)
    # The narrow polished line at each edge belongs to the sealing jaw.
    rail = np.exp(-((e-.012)/.0028)**2) + np.exp(-((e-SEAL+.008)/.0028)**2)
    crest = seal*(.30 + band*(.16 + .155*rib + .035*grain) + .49*rail)
    return depth, seal, crest


def pouch():
    # Two developable regions, front and back. Only the matching cut rows
    # share vertices at evaluation time, so an unopened pouch has no scar.
    faces, indices, maps, cut = [], [], [], []
    offset = 0
    seals, crests = [], []
    for strip in (False, True):
        u, v, z = pattern(strip)
        _, seal, crest = press(u, v)
        # Compensate for foreshortening at the rolled shoulders of the
        # inflated pack. Both halves still sample the same continuous print.
        r = 2*u - 1
        body = ease(np.minimum(v, H - v), SEAL, .61)
        ink_u = u + .056*r*(.74 - r*r)*body
        h, w = u.shape
        n = u.size
        quads = np.arange(n-w).reshape(h-1, w)[:, :-1].reshape(-1, 1) + np.array([0, 1, w+1, w])
        for back in (False, True):
            faces.append((quads[:, ::-1] if back else quads) + offset)
            indices.append(np.full(len(quads), int(back), dtype='i4'))
            maps.append(np.column_stack([(1-ink_u if back else ink_u).ravel(), z.ravel()/H]))
            seals.append(seal.ravel())
            crests.append(crest.ravel())
            edge = offset + (0 if strip else n-w)
            cut.extend(range(edge, edge+w))
            offset += n

    both = np.vstack(faces).astype('i4')
    name = 'Gel • pouch and tear band'
    me = bpy.data.meshes.new(name)
    me.vertices.add(offset)
    me.loops.add(both.size)
    me.loops.foreach_set('vertex_index', both.ravel())
    me.polygons.add(len(both))
    me.polygons.foreach_set('loop_start', np.arange(len(both), dtype='i4')*4)
    me.polygons.foreach_set('use_smooth', np.ones(len(both), bool))
    me.polygons.foreach_set('material_index', np.concatenate(indices))
    me.update(calc_edges=True)
    for attr, samples in [('seal', seals), ('crest', crests)]:
        layer = me.attributes.new(attr, 'FLOAT', 'POINT')
        layer.data.foreach_set('value', np.concatenate(samples).astype('f4'))
    uv = np.vstack(maps)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[both.ravel()].astype('f4').ravel())
    for m in (coat('front'), coat('back'), kit.mat('gel.lining', '#E7EDF3', metal=1, rough=.17, ao=0)):
        me.materials.append(m)
    o = kit.link(bpy.data.objects.new(name, me))
    g = o.vertex_groups.new(name='Cut')
    g.add(cut, 1., 'REPLACE')
    weld = o.modifiers.new('Unbroken film', 'WELD')
    weld.vertex_group = g.name
    weld.merge_threshold = .000015
    # Each leaf is one laminate. They touch along the folded sides and the crimp.
    so = o.modifiers.new('Aluminium lining', 'SOLIDIFY')
    so.offset, so.thickness = -1, .0022
    so.material_offset = so.material_offset_rim = 2
    return o


def surface(strip, t):
    u, v, z = pattern(strip)
    r = 2*u-1
    e = np.minimum(z, H-z)
    d = np.maximum(e-SEAL, 0)
    notch = .035*np.maximum(0., 1-abs(v-CUT)/.017)
    corner = .055 - np.sqrt(np.maximum(0., .055**2-np.maximum(0., .055-e)**2))
    x = r*(.5-corner) + notch*ease(u, .17, 0.)
    # Narrow the inflated waist, leaving small pinched fins at the side joins.
    shoulder = 1-np.exp(-d/.176)
    x -= .078*shoulder*r**3
    across = np.maximum(0., 1.-r*r)**.67 * ease(abs(r), .99, .90)
    depth = .223*across*shoulder*(1.+.024*np.sin(z*4.3+r*3.1)+.018*np.cos(z*7.-r))
    # Fine pressed grooves superimposed on a gently flexed sealing bar.
    rib = press(u, v)[0]
    curl = (.009*np.sin(5*r+.5*z)+.008*r*r)*np.exp(-d/.12)
    gathers = 0.
    for rx, direction, length, width, amp in [
            (-.83, .25, .16, .033, .012), (-.67, 1.3, .21, .044, -.013),
            (-.41, -.85, .135, .04, .008), (-.18, .85, .13, .046, -.006),
            (.32, -.65, .15, .04, -.008), (.63, -1.13, .19, .042, -.012),
            (.73, .5, .165, .034, .01), (.84, -.25, .125, .033, -.009)]:
        a = (np.where(z > 1.3, r, -r+.065)-rx-direction*d)/(width+.08*d)
        gathers += amp*(1-1.6*a*a)*np.exp(-a*a-(d/length)**2)
    depth += gathers*ease(d, 0, .047)*across

    # The crack travels in material space. Pressure opens each side only after
    # its matching segment of the band has lifted away.
    lead = min(1., float(ease(t, .025, .565)))
    free = np.maximum(lead-u, 0.)
    flight = max(0., t-.565)
    released = ease(lead-u+flight*3., .015, .26)
    lip = released*ease(z, CUT-.37, CUT)
    if not strip:
        depth += lip*across*(.144+.013*np.sin(11*u+2.)+.014*ease(z, CUT-.043, CUT))
        x -= .037*r*lip
        z += lip*(.014*np.sin(10*u)-.017*r*r)
    else:
        # Bend the freed length along an arc, then tumble it as a single piece.
        bend = 1.92
        a = free*bend
        dz = z-CUT
        x += free-np.sin(a)/bend + dz*np.sin(a)*.76
        z += (1.-np.cos(a))/bend + dz*(np.cos(a)-1.)
        curl -= .20*free**2 + .58*dz*np.sin(a)
        depth *= 1.-.87*released
        spin = flight*5.
        px, pz = x-.44, z-CUT-.36
        x = .44+px*np.cos(spin)+pz*np.sin(spin)+flight*2.9
        z = CUT+.36-px*np.sin(spin)+pz*np.cos(spin)+flight*(3.85-2.*flight)
        curl -= flight*.7

    # Small tension, recoil, then tip the opening toward the front camera.
    pull = math.sin(lead*math.pi*.73) - .75*float(ease(t, .565, .63))
    kick = math.exp(-10*flight)*math.sin(32*flight)
    strain = pull-.52*kick
    twist = .157*strain*(z/H)**2
    pitch = .87*float(ease(t, .50, .965))+.043*kick
    coords = []
    for side in (-1, 1):
        y = curl + rib + side*(.0022 + depth)
        X = x*np.cos(twist)-y*np.sin(twist)+.095*strain*(z/H)**2
        Y = x*np.sin(twist)+y*np.cos(twist)
        Z = z+.019*strain*x
        if not strip:
            Z = Z + lip*across*side*(.044+.018*np.cos(u*12))
        tilt = pitch if not strip else pitch*(1.-float(ease(flight, 0, .105)))
        Y, Z = (Y*np.cos(tilt)-(Z-1.32)*np.sin(tilt),
                1.32+Y*np.sin(tilt)+(Z-1.32)*np.cos(tilt)+.245*(1.-np.cos(tilt)))
        coords.append(np.stack((X, Y, Z+.011), axis=-1))
    return np.asarray(coords, dtype='f4').ravel()


def build():
    global _parts
    _parts = [pouch()]
    return tear(0.)


def tear(t, parts=None):
    """Pose the most recent build in this scene, or a supplied object list."""
    if parts is None:
        try:
            parts = _parts if _parts and _parts[0].name in bpy.context.scene.objects else None
        except ReferenceError:
            parts = None
        if parts is None:
            parts = build()
    t = min(1., max(0., float(t)))
    obj = parts[0]
    obj.data.vertices.foreach_set('co', np.concatenate([surface(False, t), surface(True, t)]))
    obj.data.update()
    return parts


REVIEW = dict(views=((0, 3), (-57, 9)), close=[(-25, 13, .31, (.5, .5, .90)),
              (-42, 16, .18, (.16, .5, .91))], night=False, res=(650, 1060), samples=32, lens=85)


def softbox_studio():
    """Only for product stills. The city supplies its own environment."""
    from fx import sky
    sky.apply('day', light=.48, mirror=.90, sat=(.40, .80), bounce=((1., .94, .84), .61))
    # A continuous sweep keeps the horizon out of the mirror.
    prof = [(-10, 0), (1.2, 0)]
    prof += [(1.2+2*math.sin(a), 2-2*math.cos(a)) for a in np.linspace(0., math.pi/2, 36)[1:]]
    prof += [(3.2, 12)]
    sweep = kit.loft([[(-14, y, z), (14, y, z)] for y, z in prof],
                     kit.mat('Gel sweep', '#EEE8DD', rough=.88, spec=.12, ao=0),
                     closed=False, caps=False, name='Gel sweep')
    sweep.visible_glossy = False
    for pos, power, width, height, col in [
            ((-3., -2.1, 4.1), 72., 2.3, 4.2, (1., .945, .87)),
            ((3.1, -.95, 2.15), 42., .73, 4.8, (.79, .9, 1.)),
            ((-.4, 1.3, 5.1), 52., 3., 1.65, (.86, .94, 1.)),
            ((.5, -3., 2.5), 21., 2.3, 2.4, (1., .93, .86)),
            ((1.72, -2.44, 3.35), 5.2, 1.12, .27, (1., .96, .91)),
            ((-1.82, -2.44, 1.), 4.8, 1.1, .28, (.86, .94, 1.)),
            ((.95, -.21, 4.72), 8., .55, 1.95, (1., .98, .95))]:
        kit.light('AREA', pos, (0, 0, 1.32), power, width, col, height)
    # Studio flags appear in bare metal but neither occlude the camera nor
    # cast shadows across the package.
    for az, w in [(-49, .50), (14, .62), (80, 1.27), (-112, 1.55)]:
        a = math.radians(az)
        flag = kit.box((w, .01, 5.5), (2.*math.sin(a), -2.*math.cos(a), 1.6),
                       kit.mat('Negative fill', '#131C32', rough=1, spec=0, ao=0),
                       r=0, rot=(0, 0, a), name='Reflector flag')
        flag.visible_camera = flag.visible_diffuse = flag.visible_shadow = False


def proofs(small):
    from PIL import Image
    kit.reset()
    objs = build()
    bpy.context.view_layer.update()
    out = kit.OUT
    if not small:
        bpy.data.libraries.write(os.path.join(out, 'gel.blend'), set(objs), fake_user=True)
    softbox_studio()
    prefix = 'gel-test' if small else 'gel'
    scale = .5 if small else 1.
    def shot(label, az, el, target, span, res, lens=79):
        a, e = math.radians(az), math.radians(el)
        pos = Vector(target) + Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e),
                                       math.sin(e))) * (lens*span/36.)
        filename = os.path.join(out, f'{prefix}-{label}.png')
        kit.shot(filename, pos, target, lens, tuple(int(k*scale) for k in res), 16 if small else 40)
        with Image.open(filename) as im:
            return im.convert('RGB')

    def grid(ims, cols, name):
        w, h = ims[0].size
        s = Image.new('RGB', (w*cols, h*(len(ims)//cols)))
        for i, im in enumerate(ims):
            s.paste(im, (i%cols*w, i//cols*h))
        s.save(os.path.join(out, f'{prefix}-{name}.jpg'), quality=96, subsampling=0)

    with kit.gpu():
        stills = [
            shot('0', 0, 4, (0., 0., 1.317), 2.97, (600, 1200)),
            shot('1', -64, 9, (0., 0., 1.317), 3.02, (600, 1200)),
            shot('c0', 32, 20, (.034, -.018, .253), 1.14, (940, 600)),
            shot('c1', -34, 14, (-.261, -.046, 2.396), .753, (940, 600)),
        ]
        w, h = stills[0].size
        s = Image.new('RGB', (w*2+stills[2].width, h))
        for i, im in enumerate(stills):
            s.paste(im, (w*min(i, 2), int(i==3)*h//2))
        s.save(os.path.join(out, f'{prefix}-sheet.jpg'), quality=96, subsampling=0)

        motion = []
        for frame in (0, 6, 9, 12, 15, 24):
            tear(frame/FRAMES)
            # Push in along the mouth axis after the band has left frame.
            k = float(ease(frame, 16, 24))
            motion.append(shot(f't{frame:02d}', -9, 14, (.064*(1-k), -.1-.54*k, 2.17-.17*k),
                               2.72-1.08*k, (660, 840)))
        grid(motion, 3, 'tear')


# The project's ./go supplies a process slot before importing this module.
if sys.argv[:2] == ['-', 'gel'] and sys.argv[2:] in (['proofs'], ['test']):
    proofs(sys.argv[2]=='test')
    raise SystemExit(0)

if sys.argv == ['-', 'gel', 'quick']:
    # Test in the common studio as well as with the reflection cards. Keep the
    # same process slot and release the batch as soon as its last shot finishes.
    with kit.gpu():
        kit.review('gel', build, views=REVIEW['views'][:1], close=REVIEW['close'][:1],
                   night=False, res=(320, 540), samples=16, lens=85)
        proofs(True)
    raise SystemExit(0)
