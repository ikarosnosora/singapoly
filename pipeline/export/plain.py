"""What a file for other programs can carry of a node material: one average colour, roughness, metal, alpha, clear coat, emission, and the painted colour layer.
The functions from mean() to plain() were written for the baked models and are used here unchanged."""
import bpy, math
import numpy as np

PAINT = [None]     # what a painted colour layer counts as while a colour is averaged: None = middle grey
def mean(sock, d=0):
    """rough average of what flows out of a socket, as (r, g, b)"""
    if d > 24: return (.5,) * 3
    n = sock.node; t = n.type; I = n.inputs; v3 = lambda v: tuple(v)[:3] if hasattr(v, '__len__') else (v,) * 3
    def inp(i): i = I[i] if not hasattr(i, 'is_linked') else i; return mean(i.links[0].from_socket, d + 1) if i.is_linked else v3(i.default_value)
    try:
        if PAINT[0] is not None and (t == 'VERTEX_COLOR' or t == 'ATTRIBUTE' and sock.name == 'Color'): return (PAINT[0],) * 3
        if t in ('RGB', 'VALUE'): return v3(n.outputs[0].default_value)
        if t == 'VALTORGB':
            e = n.color_ramp; f = 0.5 if I[0].is_linked else I[0].default_value; K = [e.evaluate(x / 32) for x in range(33)] if I[0].is_linked else [e.evaluate(f)]; w = [math.exp(-((x / 32 - .5) / .11) ** 2 / 2) if I[0].is_linked and I[0].links[0].from_node.type == 'TEX_NOISE' else 1 for x in range(len(K))]; return tuple(sum(k[i] * q for k, q in zip(K, w)) / sum(w) for i in range(3))      # noise lies around its middle, not evenly from end to end
        if t in ('MIX', 'MIX_RGB'):
            q = [i for i in I if i.enabled]; f, a, b = inp(q[0])[0], inp(q[1]), inp(q[2]); k = n.blend_type if t == 'MIX_RGB' or n.data_type == 'RGBA' else 'MIX'
            if k == 'MULTIPLY': b = tuple(x * y for x, y in zip(a, b))
            elif k == 'ADD': b = tuple(x + y for x, y in zip(a, b))
            elif k != 'MIX': b = tuple((x + y) / 2 for x, y in zip(a, b))
            f = min(max(f, 0), 1); return tuple(x + (y - x) * f for x, y in zip(a, b))
        if t == 'HUE_SAT': c = inp('Color'); k = inp('Value')[0]; return tuple(x * (k if not I['Value'].is_linked else 1) for x in c)
        if t == 'AMBIENT_OCCLUSION': return inp('Color') if sock.name == 'Color' else (.95,) * 3        # a crevice colour stays a small thing
        if t == 'MAP_RANGE':
            q = [i for i in I if i.enabled]; x = inp(q[0])[0]; a, b, c, e = (inp(q[i])[0] for i in (1, 2, 3, 4)); k = (x - a) / (b - a) if b != a else 0; k = min(max(k, 0), 1) if n.clamp else k; return (c + (e - c) * k,) * 3
        if t == 'VECT_MATH':
            q = [i for i in I if i.enabled]; a = inp(q[0]); b = inp(q[1]) if len(q) > 1 else a; return tuple({'SCALE': x * y, 'MULTIPLY': x * y, 'ADD': x + y, 'SUBTRACT': x - y, 'DIVIDE': x / y if y else 0, 'MINIMUM': min(x, y), 'MAXIMUM': max(x, y)}.get(n.operation, x) for x, y in zip(a, b))
        if t == 'MATH':
            a, b = inp(0)[0], inp(1)[0]; o = n.operation; return ({'ADD': a + b, 'SUBTRACT': a - b, 'MULTIPLY': a * b, 'DIVIDE': a / b if b else 0, 'POWER': max(a, 0) ** min(b, 16), 'MAXIMUM': max(a, b), 'MINIMUM': min(a, b)}.get(o, .5),) * 3
        if t == 'TEX_IMAGE' and n.image and n.image.size[0]:
            import numpy as np; w, h = n.image.size; a = np.empty(w * h * n.image.channels, 'f4'); n.image.pixels.foreach_get(a); c = a.reshape(-1, n.image.channels)[::97, :3].mean(0); return tuple(float(x) for x in (c if len(c) == 3 else [c[0]] * 3))
        if t in ('GAMMA', 'BRIGHTCONTRAST', 'INVERT', 'CURVE_RGB', 'RGBTOBW', 'SEPARATE_COLOR'): return inp('Color')
        if t == 'REROUTE': return inp(0)
        if t == 'GROUP' and n.node_tree:
            out = next(x for x in n.node_tree.nodes if x.type == 'GROUP_OUTPUT'); s = next((i for i in out.inputs if i.name == sock.name), out.inputs[0]); return mean(s.links[0].from_socket, d + 1) if s.is_linked else v3(s.default_value)
    except Exception: pass
    return (.5,) * 3
def painted(m):
    """name of the painted colour layer behind the base colour, if the film's material has one"""
    n = surface(m); todo = [n.inputs['Base Color']] if n else []; seen = set()
    while todo:
        i = todo.pop(0)
        for l in i.links:
            q = l.from_node
            if q in seen: continue
            seen.add(q)
            if q.type == 'VERTEX_COLOR' and q.layer_name: return q.layer_name
            if q.type == 'ATTRIBUTE' and q.attribute_type == 'GEOMETRY' and l.from_socket.name == 'Color': return q.attribute_name
            todo += q.inputs
    return None
def over_paint(m):
    """the film mixes its painted layer with other colours (noise, stains): (colour where the layer is black, colour where it is white)"""
    i = surface(m).inputs['Base Color']; out = []
    for v in (0., 1.): PAINT[0] = v; out.append(mean(i.links[0].from_socket))
    PAINT[0] = None; return out if max(abs(x - y) for x, y in zip(*out)) > .05 else [(0.,) * 3, (1.,) * 3]      # the way from the paint to the colour could not be followed: the paint as it is
def surface(m):
    """the shader that shows: the first Principled behind the output"""
    if not m or not m.node_tree: return None
    out = next((n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None); seen = [out.inputs[0].links[0].from_node] if out and out.inputs[0].is_linked else []
    while seen:
        n = seen.pop(0)
        if n.type == 'BSDF_PRINCIPLED': return n
        seen += [l.from_node for i in n.inputs if i.type == 'SHADER' for l in i.links]
    return None
def plain(m):
    """(colour linear, roughness, metal, alpha, transmission, coat) of a material, averaged"""
    n = surface(m)
    if not n: c = tuple(m.diffuse_color)[:3] if m else (.8, .8, .8); return c, .6, 0., 1., 0., 0.
    g = lambda k: mean(n.inputs[k].links[0].from_socket) if n.inputs[k].is_linked else (tuple(n.inputs[k].default_value)[:3] if hasattr(n.inputs[k].default_value, '__len__') else (n.inputs[k].default_value,) * 3)
    return tuple(min(max(x, 0), 1) for x in g('Base Color')), *(min(max(g(k)[0], 0), 1) for k in ('Roughness', 'Metallic', 'Alpha', 'Transmission Weight', 'Coat Weight'))


# ---------- new here: the plain copy of a material, and the painted layer as one attribute
def emission(m):
    """(colour, strength) of what glows by itself"""
    n = surface(m)
    if not n: return (0., 0., 0.), 0.
    g = lambda k: mean(n.inputs[k].links[0].from_socket) if n.inputs[k].is_linked else (tuple(n.inputs[k].default_value)[:3] if hasattr(n.inputs[k].default_value, '__len__') else (n.inputs[k].default_value,) * 3)
    return tuple(min(max(x, 0), 1) for x in g('Emission Color')), max(g('Emission Strength')[0], 0.)
def copy(m, layer='Paint'):
    """a plain Principled material with the same name; the painted layer, if there is one, is multiplied in, as glTF does it"""
    c, rough, metal, alpha, clear, coat = plain(m); q = bpy.data.materials.new((m.name.split('|')[0].strip() if m else 'plain') or 'plain'); q.use_nodes = True; t = q.node_tree; b = t.nodes.get('Principled BSDF') or next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); I = b.inputs
    p = bool(m and painted(m)); glow, k = emission(m); I['Base Color'].default_value = (*((1., 1., 1.) if p else c), 1.); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Alpha'].default_value = alpha if alpha < .98 else 1.; I['Coat Weight'].default_value = coat
    if clear > .5 and alpha >= .98: I['Transmission Weight'].default_value = clear
    if k > .01: I['Emission Color'].default_value = (*glow, 1.); I['Emission Strength'].default_value = min(k, 10.)
    if p: a = t.nodes.new('ShaderNodeVertexColor'); a.layer_name = layer; t.links.new(a.outputs['Color'], I['Base Color'])
    q.diffuse_color = (*c, alpha); q['title'] = (m.name.split('|')[0].strip() if m else 'plain') or 'plain'; return q
def paint(me, mats, layer='Paint'):
    """the film's painted colours (Pigment, Dye ...) as one layer, white where a material has none; every other layer goes"""
    names = [painted(m) if m else None for m in mats]
    if any(n and me.color_attributes.get(n) for n in names):
        n = len(me.loops); C = np.ones((n, 4), 'f4'); vi = np.empty(n, 'i4'); me.loops.foreach_get('vertex_index', vi); tot = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('loop_total', tot); mi = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('material_index', mi); of = np.repeat(mi, tot)
        for k, m in enumerate(mats):
            a = me.color_attributes.get(names[k] or '')
            if not a: continue
            q = np.empty(len(a.data) * 4, 'f4'); a.data.foreach_get('color', q); q = q.reshape(-1, 4); q = q[vi] if a.domain == 'POINT' else q; here = of == k if len(mats) > 1 else slice(None); a0, a1 = (np.array((*x, 1), 'f4') for x in over_paint(m)); C[here] = np.clip(a0 + q[here] * (a1 - a0), 0, 1)
        C[:, 3] = 1
    else: C = None
    for x in [x.name for x in me.color_attributes]: me.color_attributes.remove(me.color_attributes[x])
    if C is not None: me.color_attributes.new(name=layer, type='FLOAT_COLOR', domain='CORNER').data.foreach_set('color', C.ravel())
