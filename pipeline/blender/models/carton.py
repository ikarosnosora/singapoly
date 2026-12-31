"""The game box as a printed chipboard carton, the kind that sat in every family's cupboard in the nineties. Same size and same interface as gamebox.py: base(), lid(), close_lid(o, k), build(opened).
Print: tex/box/top.png (28.7 x 17.7), side-long.png, side-short.png. Glossy litho paper wrapped over grey board, soft folded edges, plain white paper inside."""
import os
from transit_parts import *
import gamebox as G
from gamebox import OW, OD, IW, ID, H, T, SHOULDER, LID_H, NECK, quarter, close_lid
ART = os.path.join(HERE, 'tex', 'box'); R0 = .07
def printed(name, file, color='#D8202A'):
    """glossy printed paper: the picture on the UV map, a thin varnish, the board's slight waviness in the highlights"""
    def make():
        m = mat('carton-' + name, color, rough=.42, coat=.55, coat_rough=.16, spec=.45, ao=.35, ao_dist=.5); n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; p = os.path.join(ART, file)
        if os.path.exists(p):
            t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.extension = 'EXTEND'; t.interpolation = 'Cubic'; uv = n.new('ShaderNodeUVMap'); l.new(uv.outputs[0], t.inputs[0])
            rgb = next(q for q in n if q.type == 'RGB'); [l.new(t.outputs[0], k.to_socket) for k in list(rgb.outputs[0].links)]
        c = n.new('ShaderNodeTexCoord'); w = n.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = .55; w.inputs['Detail'].default_value = 1; f = n.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value = 38; f.inputs['Detail'].default_value = 4
        for q in (w, f): l.new(c.outputs['Object'], q.inputs['Vector'])
        a = n.new('ShaderNodeBump'); a.inputs['Strength'].default_value = .16; a.inputs['Distance'].default_value = .12; l.new(w.outputs[0], a.inputs['Height']); g = n.new('ShaderNodeBump'); g.inputs['Strength'].default_value = .07; g.inputs['Distance'].default_value = .01; l.new(f.outputs[0], g.inputs['Height']); l.new(a.outputs[0], g.inputs['Normal']); l.new(g.outputs[0], b.inputs['Normal']); l.new(a.outputs[0], b.inputs['Coat Normal']); return m
    return cached('carton-' + name, make)
def white(): return mat('carton-inside', '#F4F0E6', rough=.72, bump=.12, bump_scale=30, spec=.25, ao=.5, ao_dist=.9)
def dress(o, z0, z1, mats):
    """hand the outer faces their print: top by plan position, each side as one strip read from the outside"""
    me = o.data; me.materials.clear(); [me.materials.append(m) for m in mats]; L = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        nx, ny, nz = p.normal; k = 0 if nz > .72 and len(mats) > 2 else 1 if abs(ny) >= abs(nx) else 2; p.material_index = min(k, len(mats) - 1)
        for i in p.loop_indices:
            x, y, z = me.vertices[me.loops[i].vertex_index].co; v = (z - z0) / (z1 - z0)
            L.data[i].uv = (x / OW + .5, y / OD + .5) if k == 0 else ((x if ny < 0 else -x) / OW + .5, v) if k == 1 else ((y if nx > 0 else -y) / OD + .5, v)
    return o
def base():
    O = []; w = T - NECK; red = mat('carton-tray', '#D8202A', rough=.42, coat=.55, coat_rough=.16, bump=.08, bump_scale=30, ao=.4, ao_dist=.5); wh = white()
    O.append(G.wrap([(.55, .0), (R0, .0)] + quarter(R0, 0, 0, R0, turn=-1)[1:] + [(0, SHOULDER - .05), (.04, SHOULDER), (w, SHOULDER)], red, 'tray-print', r=.12)); O.append(G.flat(rrect(OW - 1., OD - 1., .1), wh, .004))
    O.append(G.wrap([(w, SHOULDER - .02), (w, H - .05), (w + .03, H), (T - .03, H), (T, H - .05), (T, .18), (T + .05, .16), (T + .6, .16)], wh, 'tray-inside', r=.12)); O.append(G.flat(rrect(IW - 1.1, ID - 1.1, .1), wh, .16)); return join(O, 'carton-base')
def lid():
    """origin on the lower rim plane, centred; put it at z = SHOULDER to close the box"""
    h = LID_H; w = T - NECK - .02; wh = white(); mats = [printed('top', 'top.png'), printed('long', 'side-long.png'), printed('short', 'side-short.png')]
    out = G.wrap([(0, .015), (0, .5), (0, 1.1), (0, h - R0)] + quarter(0, h - R0, R0, h)[1:] + [(.8, h)], mats[0], 'lid-print', r=.12); top = G.flat(rrect(OW - 1.6, OD - 1.6, .02), mats[0], h)
    for o in (out, top): bpy.context.view_layer.update(); dress(o, 0., h, mats)
    ins = G.wrap([(0, .015), (.015, 0), (w - .015, 0), (w, .015), (w, h - .2), (w + .05, h - .16), (w + .6, h - .16)], wh, 'lid-inside', r=.12); fl = G.flat(rrect(OW - 2 * w - 1.1, OD - 2 * w - 1.1, .1), wh, h - .16); fl.data.flip_normals(); return join([out, top, ins, fl], 'carton-lid')
def build(opened=0.):
    b = base(); l = lid(); close_lid(l, opened); return [b, l]
REVIEW = dict(views=((-24, 30), (35, 22), (0, 82)), close=[(-22, 34, .34, (.30, .30, .95)), (28, 20, .22, (.96, .02, .6))])
if __name__ == '__main__': review('carton', build, **REVIEW)
