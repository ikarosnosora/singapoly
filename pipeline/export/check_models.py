"""Opens every .glb in Blender (pip install bpy, no window) and says what is wrong with it.

    python check_models.py ../../models/glb/*.glb [--log check.jsonl]

Checked: the file opens; nothing is in extensionsRequired; triangles and outer box are those written in the file; every picture is there and can be decoded;
surfaces and their normals look the same way (share of triangles whose normals point backwards); names of animations and shape keys arrive. Exit code 1 = something is wrong."""
import argparse, contextlib, io, json, logging, os, sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_library import read


def look(path):
    want = read(path); bpy.ops.wm.read_factory_settings(use_empty=True); logging.disable(logging.CRITICAL)
    with contextlib.redirect_stdout(io.StringIO()):
        bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update(); tri = back = 0; lo, hi = np.full(3, 1e9), np.full(3, -1e9); bad, seen = [], {}
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        me = o.data
        if me.name not in seen:
            me.calc_loop_triangles(); n = len(me.loop_triangles); f = np.empty(n * 3, 'f4'); me.loop_triangles.foreach_get('normal', f); f = f.reshape(-1, 3)
            loops = np.empty(n * 3, 'i4'); me.loop_triangles.foreach_get('loops', loops); c = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', c); c = c.reshape(-1, 3)[loops].reshape(n, 3, 3).sum(1)
            area = np.empty(n, 'f4'); me.loop_triangles.foreach_get('area', area); wrong = (np.einsum('ij,ij->i', f, c) < -.05) & (area > 0)
            p = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', p); seen[me.name] = n, float(area[wrong].sum()), float(area.sum()), p.reshape(-1, 3)
        n, w, a, p = seen[me.name]; tri += n; M = np.array(o.matrix_world); q = p @ M[:3, :3].T + M[:3, 3]; lo, hi = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0))
    size = hi - lo; size = [float(size[0]), float(size[2]), float(size[1])]; back = sum(s[1] for s in seen.values()) / max(sum(s[2] for s in seen.values()), 1e-12)
    pictures = [i for i in bpy.data.images if i.source == 'FILE']
    for i in pictures:
        if not i.size[0] or not i.has_data and not i.pixels[:1]:
            bad.append(f'picture {i.name} cannot be read')
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type == 'TEX_IMAGE' and not n.image:
                bad.append(f'material {m.name}: a picture is missing')
    if len(pictures) < len(want['pictures']):
        bad.append(f'{len(want["pictures"]) - len(pictures)} pictures were not imported')
    with open(path, 'rb') as f:
        f.read(12); n = int.from_bytes(f.read(4), 'little'); f.read(4); g = json.loads(f.read(n))
    if g.get('extensionsRequired'):
        bad.append('needs ' + ', '.join(g['extensionsRequired']))
    if tri != want['triangles'] - want['doubles']:      # Blender leaves out triangles that use the same three points as another one, or one point twice
        bad.append(f'triangles {tri}, in the file {want["triangles"]}, {want["doubles"]} of them double or without surface')
    if any(abs(a - b) > .01 * max(want['size']) + .001 for a, b in zip(size, want['size'])):
        bad.append(f'size {[round(v, 3) for v in size]}, in the file {want["size"]}')
    if back > .05:      # a folded foil has some, without being wrong
        bad.append(f'{back:.1%} of the surface has its normals turned away')
    keys = {k.name for s in bpy.data.shape_keys for k in s.key_blocks}; acts = {s.name for a in bpy.data.actions for s in [a]} | {t.name for o in bpy.data.objects if o.animation_data for t in o.animation_data.nla_tracks}
    for k in want['shape_keys']:
        if k not in keys:
            bad.append('shape key is missing: ' + k)
    for a in want['animations']:
        if not any(a in x for x in acts):
            bad.append('animation is missing: ' + a)
    return dict(id=os.path.basename(path)[:-4], triangles=tri, size=[round(v, 4) for v in size], pictures=len(pictures), backwards=round(back, 4), animations=want['animations'], shape_keys=len(want['shape_keys']), extensions=want['extensions'], bad=bad)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('files', nargs='+'); a.add_argument('--log'); o = a.parse_args(); wrong = 0
    for f in o.files:
        try:
            r = look(os.path.abspath(f))
        except Exception as e:
            r = dict(id=os.path.basename(f)[:-4], bad=[f'{type(e).__name__}: {e}'[:200]])
        wrong += bool(r['bad']); print(r['id'], 'x ' + '; '.join(r['bad']) if r['bad'] else f'ok  {r["triangles"]} triangles, {r["pictures"]} pictures, {r["backwards"]:.1%} turned away', flush=True)
        if o.log:
            open(o.log, 'a').write(json.dumps(r, ensure_ascii=False) + '\n')
    print(len(o.files) - wrong, 'of', len(o.files), 'good'); sys.exit(bool(wrong))


if __name__ == '__main__':
    main()
