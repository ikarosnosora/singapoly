"""Traffic off Sentosa. One clock, even on the handles of neighbouring takes."""
from math import cos, radians, sin
from pathlib import Path
from time import perf_counter

import bpy
from kit import OUT, link, mat, lin
from film import BEAT
from models.facade_soup import Soup
from models.citylife import oval

# ../compose/takes.py table(). The render host receives only blender/.
TAKES = [('A1', 7), ('A2', 22), ('P', 10), ('A3', 15), ('C', 34), ('D', 22),
         ('E', 14), ('F', 49), ('G', 14), ('H', 14), ('I', 39), ('88-towel', 12), ('J', 8)]
START = {}
END = 0
for _take, _duration in TAKES:
    START[_take] = END
    END += _duration

# x,y at the title, degrees from east, board units per beat, scale and load.
# Integer loads are container paint indices. Strings select complete ships.
# Starboard traffic. On NORTH the ships are at rows 1570 and 1760, well
# below the prompt at 1390. Even the feather ends of both wakes clear it.
WEST = [
    (-23.4, -15.5, 177, .029, .39, 'bulk'),
    (-5.8, -15.8, 178, .036, .47, 0),
    (16.8, -16.2, 179, .042, .40, 'tanker'),
    (25.9, -16.5, 177, .031, .43, 'gas'),
]
EAST = [
    (-34.2, -21.1, 3, .039, .41, 'tanker'),
    (-17.7, -20.5, 2, .046, .44, 'bulk'),
    (5.1, -19.8, 4, .032, .39, 'gas'),
    (23.4, -19.6, 2, .038, .50, 4),
]
# The east is already dressed for the duck's low, east-facing camera
# (take_open.west). Keep these additional moorings out of that view.
EAST_ROADS = [
    (18.6, -6.8, 144, 0, .36, 4),
    (22.3, 4.5, 156, 0, .40, 'tanker'),
    (18.1, 9.2, 148, 0, .32, 'bulk'),
]
ROADS = [
    (-15.6, -5.7, 37, 0, .36, 3),
    (-15.3, 4.2, 138, 0, .33, 'bulk'),
    (-24.9, -5.6, 29, 0, .43, 'gas'),
    (-32.2, 5.3, 103, .023, .46, 2),
    (-21.2, 24.3, 17, .027, .38, 1),
    # In the strip of sea above Changi during the cloud transitions of
    # A3 and I. Beyond the upper edge of the floating title.
    (4.35, 39.2, 184, .031, .47, 'tanker'),
    (-10.5, 34.6, 3, .026, .40, 1),
    (-10.1, -43.7, 5, .025, .50, 3),
    (17.6, -54.6, 2, .037, .42, 0),
]
PAINT = [
    ('#263F5D', '#BB5B3D'), ('#3A7068', '#C69543'), ('#90463B', '#39778B'),
    ('#34474E', '#6B9587'), ('#326483', '#A44838'),
]


# Keep the faster title traffic through the first beat of the flyover.
# As the camera moves inside the plane, the ships cover the remaining four
# beats of travel in eight. They rejoin the normal clock before A3.
CRUISE = START['P'] + 9
KEYS = (-1, START['P'] + 1, CRUISE, END + 1)


def position(route, beat):
    x, y, angle, speed, size, _ = route
    a = radians(angle)
    t = beat - START['P']
    d = speed * (5*t if t <= 1 else 5 + .5*(t-1) if beat < CRUISE else t)
    return x + d*cos(a), y + d*sin(a), -.024*size


def _fleet():
    # Reuse the original Changi hull and cargo when already in the scene.
    # Link all other meshes in one read. Appending would also localise
    # their dependencies in a city with thousands of existing data blocks.
    names = ['container-ship', 'ship-cargo']
    fleet = {n: bpy.data.objects.get(n) for n in names}
    path = Path(OUT)/'ships.blend'
    if path.is_file():
        with bpy.data.libraries.load(str(path), link=True) as (src, data):
            keys = [k for k in ['tanker','gas','bulk'] + names if not fleet.get(k) and k in src.objects]
            data.objects = keys.copy()
        fleet.update(zip(keys, data.objects))
    # During a model rebuild all routes can still sail with boats.blend.
    if not all(fleet[n] for n in names):
        with bpy.data.libraries.load(str(Path(OUT)/'boats.blend')) as (_, data):
            data.objects = names.copy()
        fleet.update(zip(names, data.objects))
    pair = [fleet.pop(n) for n in names]
    # One shader per existing paint, not per vessel. Object alpha = fraction
    # of the original pigment left (1 on the original Changi fleet).
    for obj, tags in zip(pair, (('ship-blue', 'paint-#445D73', 'paint-#3A5166'),
                                ('paint-#99594A','paint-#506A7E','paint-#80504A',
                                 'faded-#99594A','faded-#506A7E','faded-#80504A'))):
        for m in obj.data.materials:
            if not m.name.startswith(tags): continue
            n, l = m.node_tree.nodes, m.node_tree.links
            rgb = next(q for q in n if q.type == 'RGB').outputs[0]
            targets = [k.to_socket for k in rgb.links]
            info = n.new('ShaderNodeObjectInfo')
            mix = n.new('ShaderNodeMixRGB')
            l.new(info.outputs['Alpha'], mix.inputs[0])
            l.new(info.outputs['Color'], mix.inputs[1])
            l.new(rgb, mix.inputs[2])
            for socket in targets: l.new(mix.outputs[0], socket)
    return pair[0].data, pair[1].data, {k:o.data for k,o in fleet.items() if o}


def _wake():
    """Thin shoulders and a longer broken prop wash. Alpha falls both across
    and along each strip. One mesh, shared, just clear of the sea."""
    foam = mat('Strait foam', '#C6EDE6', rough=.48, spec=.17, ao=0)
    n, l = foam.node_tree.nodes, foam.node_tree.links
    a = n.new('ShaderNodeAttribute')
    a.attribute_name = 'froth'
    l.new(a.outputs['Fac'], n['Principled BSDF'].inputs['Alpha'])
    s = Soup(91)
    density = []
    for band in (-1, 1, 0):
        for i in range(65):
            t = i/64
            if band:
                x = 1.22 - 7.3*t
                y = band*(.11 + .14*(1-(1-t)**16) + .46*t + .45*t*t + .012*sin(41*t))
                w = .023 + .075*t
                strength = .52*min(1, t*12)*(1-t)**1.5
            else:
                x = -1.21 - 6.6*t
                y = .027*sin(16*t) + .016*sin(38*t)
                w = .095 + .29*t
                strength = .37*(1-t)**1.6
            for j in (-1, 0, 1):
                k = s.v((x, y+j*w*s.q.uniform(.7, 1.3), 0), (0, 0, 1))
                density.append(0 if j else strength*s.q.uniform(.45, 1.3))
                if i and j > -1: s.f((k-4, k-3, k, k-1), foam)
    wake = s.done('Strait wake')
    wake.data.attributes.new('froth', 'FLOAT', 'POINT').data.foreach_set('value', density)
    return wake


def _lights(kind):
    # Lamp sockets in boats.py and ships.py, in hull coordinates. +y is port.
    # Use the same Night control as the island windows.
    s = Soup()
    if kind == 'container':
        warm = [(-1.344, 0, .216), (-.65, 0, .638), (1.223, 0, .361)]
        x, y, z = -.597, .237, .484
    else:
        length, deck, tiers = {'tanker':(2.91,.122,5), 'gas':(2.86,.164,6),
                               'bulk':(2.76,.15,5)}[kind]
        roof = deck-.009 + tiers*.046
        warm = [(-.485*length, 0, deck+.066), (-.936, 0, roof+.20), (.46*length, 0, deck+.222)]
        x, y, z = -.866, .235, roof+.022
    for p, colour in [(p, '#FFD18B') for p in warm] + [((x,y,z), '#FF3222'), ((x,-y,z), '#16ED87')]:
        oval(s, p, (.024,)*3, mat('Running light '+colour, colour, ao=0, night_glow=6.))
    return s.done('Navigation')


def _clear_title(S):
    # The original northern freighter shows through the gap between I and
    # N. Move its entire rig, including the old wake, beyond the top edge.
    # Leave room for the white touch at (985, 1100) on the east side too.
    # Both offsets are constant through the opening and the airplane pass.
    import changi
    rigs = (o for o in S.tracked if o.name.startswith('ship at sea'))
    for rig, (kind, x, y, *_) in zip(rigs, changi.ROADS):
        if kind == 'container' and abs(x) < 13 and 10 < y < 25:
            rig.delta_location.y = 39-y
        elif kind == 'container' and 10 < x < 13 and -5 < y < -3:
            rig.delta_location = (12.48-x, -1.15-y, 0)


def _instance(label, mesh, parent=None):
    o = link(bpy.data.objects.new(label, mesh))
    o.parent = parent
    o.visible_shadow = False
    return o


def _attach(template, ship):
    # Keep the mesh builder's first object. Removing a temporary object
    # would make Blender walk every data block in the finished city.
    if template.parent:
        return _instance(template.name, template.data, ship)
    template.parent = ship
    template.visible_shadow = False
    return template


def add(S, name, beat0):
    started = perf_counter()
    if name in ('A2', 'P'): _clear_title(S)
    hull, boxes, other = _fleet()
    loaded = perf_counter()
    wake = _wake()
    lights = {}
    if S.cfg.get('longer') and not hasattr(S, 'sky'):
        S.sky = set()  # Undressed tests skip panorama.add.
    fleet = WEST + EAST + ROADS
    if name not in ('A2', 'sink'): fleet += EAST_ROADS
    for i, route in enumerate(fleet):
        _, _, angle, speed, size, load = route
        kind = load if load in other else 'container'
        # Keep the hull prefix: lagoon.Flotilla traces its waterplane onto
        # the bed. Direct sun shadows would land a ship's length away.
        ship = _instance('container-ship • '+kind, other.get(kind, hull))
        ship.rotation_euler.z = radians(angle)
        ship.scale = (size,)*3
        if kind == 'container':
            paint = PAINT[load if isinstance(load, int) else i % len(PAINT)]
            ship.color = (*lin(paint[0]), .08)
            _instance('Strait cargo', boxes, ship).color = (*lin(paint[1]), .27)
        if speed:
            wash = _attach(wake, ship)
            wash.location.z = .024 + .008/size
        if name == 'F':
            if kind not in lights: lights[kind] = _lights(kind)
            _attach(lights[kind], ship)
        # Same film-time knots on both sides of every cut and its handles.
        if speed:
            for beat in KEYS:
                ship.location = position(route, beat)
                ship.keyframe_insert('location', frame=100+(beat-beat0)*BEAT)
            if S.cfg.get('longer'):
                # film.retime leaves the sky on film time. The strait keeps
                # that clock too, even as the action on land slows down.
                from film import curves
                action = ship.animation_data.action
                S.sky.update((action.name, c.data_path, c.array_index) for c in curves(action))
        ship.location = position(route, beat0)
    done = perf_counter()
    print('STRAIT %d ships, build %.3fs (link %.3fs, instances %.3fs)' %
          (len(fleet), done-started, loaded-started, done-loaded), flush=True)
