#!/usr/bin/env python3
"""One model of the film, built from its script, as files other programs can open.

    pip install -r pipeline/requirements.txt
    python pipeline/build_model.py merlion --out build/                       merlion.blend + merlion.glb
    python pipeline/build_model.py shoe die duck --out build/ --formats blend,glb,fbx,obj,usdz
    python pipeline/build_model.py film --out pipeline/blender/out --formats blend      every library the shots load: the whole town, the players, plants, vehicles
    python pipeline/build_model.py --list                                     every name

.blend   the model as the film uses it: procedural materials, modifiers, parts with their pivots
others   the same shapes, all modifiers applied; every material becomes one plain colour (its average), painted colours stay as a colour layer. The fine surface of the
         film (noise, weave, stains) is made of shader nodes and does not fit into these formats: for that take the .blend, or a baked model from models/
--formats '' only builds and measures. Every .glb is read back and compared with the source, triangles and size (--no-check leaves it out)

No picture is rendered and nothing is baked. One Blender unit = one unit of the board; z is up, the front looks to -y; in the .glb y is up, as glTF wants it."""
import argparse, ast, contextlib, glob, importlib.util, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(HERE, 'blender')
# a name that is not a file in blender/models with build(), or needs something special: name -> (file, call, only these objects and what hangs below them)
MORE = {
    'shoe': ('pieces', 'build()', 'Piece • shoe'), 'backpack': ('pieces', 'build()', 'Piece • backpack'),
    'die': ('dice', 'die(6)', None),
    'coconut_palm': ('coconut', 'coconut(0, 0)', None), 'coconut_palm_2': ('coconut', 'coconut(1, 0)', None), 'coconut_palm_3': ('coconut', 'coconut(2, 0)', None),
    'raintree': ('plants', 'raintree(0)', None), 'royal_palm': ('plants', 'royalpalm(0)', None), 'fan_palm': ('plants', 'fanpalm(0)', None), 'shrub': ('plants', 'shrub(0)', None),
    'kopi_bag': ('street_things', 'kopi(lod=0)', None), 'bus': ('street_things', 'bus(lod=0)', None), 'bus_stop': ('street_things', 'bus_stop(lod=0)', None), 'dragon_playground': ('street_things', 'dragon(lod=0)', None),
    'cable_cabin': ('cablecar', "cabin('red')", None), 'cable_station': ('cablecar', 'station()', None), 'flag_pole': ('flags', 'pole()', None),
    'quay': ('island', 'quay()', None), 'tiles': ('island', 'tiles()', None), 'terraces': ('fabric', 'masters()', None),
}
NOT = {'title_floats': 'needs the letters and the die: fx/title.py', 'airliner_cabin': 'is a set for take P', 'jewel_inside': 'python -m models.jewel_inside'}
FILM = 'pieces durian duck airliner boats ships vehicles cablecar plants raintrees'.split()      # besides these every place in layout.PLACE
def names():
    N = dict(MORE)
    for f in sorted(glob.glob(os.path.join(B, 'models', '*.py'))):
        id = os.path.basename(f)[:-3]
        if id in NOT or id in N: continue
        if any(isinstance(n, ast.FunctionDef) and n.name == 'build' and len(n.args.args) - len(n.args.defaults) == 0 for n in ast.parse(open(f, encoding='utf8').read()).body): N[id] = (id, 'build()', None)
    return dict(sorted(N.items()))
SOLID = ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META')
def below(o): return [o, *o.children_recursive]
def empty_scene():
    import bpy, kit
    try: kit.reset()
    except Exception as e: print('no graphics card for Cycles, not needed here:', e); bpy.ops.wm.read_factory_settings(use_empty=True)      # reset() asks for the card of the film machines
    kit._M.clear()
def module(name):
    """by file, not by name: Blender carries a module called manta of its own"""
    if name in sys.modules and getattr(sys.modules[name], '__file__', None): return sys.modules[name]
    q = importlib.util.spec_from_file_location(name, os.path.join(B, 'models', name + '.py')); m = sys.modules[name] = importlib.util.module_from_spec(q); q.loader.exec_module(m); return m
def build(id):
    """-> the finished objects, alone in an empty scene"""
    import bpy, kit
    mod, call, only = names()[id]; empty_scene(); m = module(mod); eval('m.' + call, {'m': m}); s = bpy.context.scene; O = [o for o in kit.alive() if not o.name.startswith(('stage', 'cam', 'SUN', 'AREA'))]
    if only:
        top = [o for o in O if o.name.startswith(only)]; keep = {x for o in top for x in below(o)}
        for o in [o for o in O if o not in keep]: bpy.data.objects.remove(o)
        O = [o for o in s.objects if o in keep]
    for o in O:      # the switches of the viewport follow those of the render
        o.hide_viewport = False
        for q in o.modifiers:
            q.show_viewport = q.show_render
            if q.type in ('SUBSURF', 'MULTIRES'): q.levels = q.render_levels
    bpy.context.view_layer.update(); return O
def measure(O=None):
    """triangles and outer size of what the renderer would see, copies made by instancing included"""
    import bpy, numpy as np
    dg = bpy.context.evaluated_depsgraph_get(); n = 0; lo, hi = np.full(3, 1e9), np.full(3, -1e9); T = {}
    for i in dg.object_instances:
        if i.object.type not in SOLID or i.object.original.hide_render: continue
        key = i.object.original.name_full, i.object.data.name if i.object.data else ''
        if key not in T:
            try: me = i.object.to_mesh()
            except RuntimeError: T[key] = None; continue
            if me is None or not len(me.vertices): T[key] = None; continue
            me.calc_loop_triangles(); a = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3); use = np.zeros(len(a), bool); v = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', v); use[v] = True; T[key] = len(me.loop_triangles), a[use]; i.object.to_mesh_clear()
        if T[key] is None or not len(T[key][1]): continue
        W = np.array(i.matrix_world); p = T[key][1] @ W[:3, :3].T + W[:3, 3]; n += T[key][0]; lo, hi = np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0))
    return n, tuple(float(x) for x in hi - lo)
def plain_scene(O):
    """the evaluated meshes with plain materials, same names, same places, still hanging on each other -> the new objects"""
    import bpy; from mathutils import Matrix; sys.path.insert(0, os.path.join(HERE, 'export')); import plain
    dg = bpy.context.evaluated_depsgraph_get(); s = bpy.context.scene; M, K, new, W = {}, {}, {}, {}; loose = []; hair = [o.name for o in O if o.type == 'CURVES' and not o.hide_render]
    def simple(m): p, q, z = m.decompose(); return max(abs(a - b) for r, t in zip(Matrix.LocRotScale(p, q, z), m) for a, b in zip(r, t)) < 1e-5
    todo = []
    for i in dg.object_instances:
        o = i.object.original
        if i.object.type not in SOLID or o.hide_render: continue
        key = o.name_full, i.object.data.name if i.object.data else ''
        if key not in K:
            try: me = bpy.data.meshes.new_from_object(i.object, preserve_all_data_layers=True, depsgraph=dg)
            except RuntimeError: me = None
            if me is not None and len(me.polygons):
                mats = [x.material.original if x.material else None for x in i.object.material_slots] or [m for m in me.materials] or [None]; plain.paint(me, mats)
                # Clearing the slots also resets every polygon to slot zero.
                indices = [0] * len(me.polygons)
                me.polygons.foreach_get('material_index', indices)
                me.materials.clear()
                for m in mats:
                    k = m.name if m else ''
                    if k not in M: M[k] = plain.copy(m)
                    me.materials.append(M[k])
                me.polygons.foreach_set('material_index', indices)
                me.name = o.name
            else: me = None
            K[key] = me
        if K[key] is not None: todo.append((o, K[key], i.matrix_world.copy(), i.is_instance))
    for o, me, w, copy in todo:
        if not simple(w): me = me.copy(); me.transform(w); w = Matrix.Identity(4)      # sheared: the formats know only place, turn and size
        q = bpy.data.objects.new(o.name, me); q.matrix_world = w; W[q] = w; loose.append(q)
        if not copy: new[o] = q
    for o in O:      # empties that something hangs on stay as nodes
        if o.type == 'EMPTY' and simple(o.matrix_world): q = bpy.data.objects.new(o.name, None); W[q] = o.matrix_world.copy(); new[o] = q; loose.append(q)
    links = [(q, new[o.parent]) for o, q in new.items() if o.parent in new]
    old = list(s.objects); names_ = {q: o.name for o, q in new.items()}
    for o in old: bpy.data.objects.remove(o)
    for q in loose: s.collection.objects.link(q)
    bpy.data.orphans_purge(do_recursive=True)
    for q, n in names_.items(): q.name = n
    for q in loose:
        if q.data: q.data.name = q.name
    for m in {m for q in loose if q.data for m in q.data.materials if m}: m.name = m['title']
    for q, p in links:
        m = W[p].inverted_safe() @ W[q]
        if simple(m): q.parent = p; q.matrix_basis = m
        else: q.matrix_basis = W[q]
    for q in loose:
        if not q.parent: q.matrix_basis = W[q]
    used = {q.parent for q in loose if q.parent}
    while gone := [q for q in s.objects if q.type == 'EMPTY' and not q.children]: [bpy.data.objects.remove(q) for q in gone]
    if hair: print(f'  {len(hair)} objects are hair curves and stay in the .blend only: {hair[:3]}')
    bpy.context.view_layer.update(); return list(s.objects)
@contextlib.contextmanager
def quiet():
    """the exporters talk a lot. Errors still come through"""
    sys.stdout.flush(); keep = os.dup(1); hole = os.open(os.devnull, os.O_WRONLY); os.dup2(hole, 1)
    try: yield
    finally: sys.stdout.flush(); os.dup2(keep, 1); os.close(keep); os.close(hole)
def write(kind, f):
    import bpy
    if kind == 'glb': bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', export_apply=False, export_yup=True, export_animations=False, export_morph=False, export_skins=False, export_vertex_color='MATERIAL', export_cameras=False, export_lights=False, export_extras=False)
    elif kind == 'fbx': bpy.ops.export_scene.fbx(filepath=f, object_types={'MESH', 'EMPTY'}, bake_anim=False, colors_type='LINEAR', mesh_smooth_type='FACE')
    elif kind == 'obj': bpy.ops.wm.obj_export(filepath=f, export_materials=True, export_colors=True, forward_axis='NEGATIVE_Z', up_axis='Y')
    elif kind == 'usdz': bpy.ops.wm.usd_export(filepath=f, export_animation=False, export_materials=True, export_lights=False, export_cameras=False, convert_world_material=False)
    elif kind == 'stl': bpy.ops.wm.stl_export(filepath=f)
    else: sys.exit(f'unknown format {kind}: blend, glb, fbx, obj, usdz, stl')
def one(id, out, kinds, check=True):
    import bpy
    t0 = time.time(); O = build(id); n, size = measure(); say = lambda *a: print(' ', *a, flush=True); print(f'{id}: {len(O)} objects, {n} triangles, {" x ".join(f"{x:.3f}" for x in size)}, built in {time.time() - t0:.1f} s', flush=True)
    if not n: sys.exit(f'{id}: nothing to export')
    if 'blend' in kinds:
        f = os.path.join(out, f'{id}.blend')
        # A project file keeps the active scene and viewport when opened directly.
        # Builders may leave thousands of hidden construction meshes behind.
        keep = set(O)
        for obj in list(bpy.context.scene.objects):
            if obj not in keep:
                for collection in list(obj.users_collection): collection.objects.unlink(obj)
        sys.path.insert(0, os.path.join(HERE, 'export'))
        import plain
        for m in {slot.material for obj in O for slot in obj.material_slots if slot.material}:
            m.diffuse_color = (*plain.plain(m)[0], m.diffuse_color[3])
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == 'VIEW_3D': area.spaces.active.shading.color_type = 'MATERIAL'
        bpy.ops.wm.save_as_mainfile(filepath=f, compress=True, copy=True)
        say(f, f'{os.path.getsize(f) / 1e6:.2f} MB')
    rest = [k for k in kinds if k != 'blend']; ok = True
    if rest:
        plain_scene(O)
        for k in rest:
            f = os.path.join(out, f'{id}.{k}')
            with quiet(): write(k, f)
            say(f, f'{os.path.getsize(f) / 1e6:.2f} MB')
    if 'glb' in rest and check:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with quiet(): bpy.ops.import_scene.gltf(filepath=os.path.join(out, f'{id}.glb'))
        bpy.context.view_layer.update(); n2, s2 = measure(); off = max(abs(a - b) for a, b in zip(size, s2)) / max(size); ok = abs(n2 - n) <= max(2, .002 * n) and off < .002
        say(f'read back: {n2} triangles ({n2 - n:+d}), {" x ".join(f"{x:.3f}" for x in s2)}, largest difference in size {100 * off:.3f} %', 'OK' if ok else 'DIFFERENT')
    return ok
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('names', nargs='*'); p.add_argument('--out', default='build'); p.add_argument('--formats', default='blend,glb'); p.add_argument('--list', action='store_true'); p.add_argument('--no-check', action='store_true'); a = p.parse_args(); N = names()
    if a.list or not a.names: print('\n'.join(f'{k:20} models/{f}.py  {c}' for k, (f, c, _) in N.items())); return
    if 'film' in a.names: sys.path.insert(0, B); import layout; a.names = [n for n in a.names if n != 'film'] + FILM + sorted({k.split('.')[0] for k in layout.PLACE})
    bad = [n for n in a.names if n not in N]
    if bad: sys.exit(f'no model called {bad}. --list shows all' + ''.join(f'\n{n}: {NOT[n]}' for n in bad if n in NOT))
    out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True); sys.path[:0] = [B, os.path.join(B, 'models')]; sys.path.append(os.path.join(B, 'fx'))
    try: import bpy
    except ImportError: sys.exit('bpy is missing: Python 3.13 and  pip install -r pipeline/requirements.txt')
    if len(a.names) > 1:      # every model in a process of its own: the scripts keep materials and node groups at hand, and those die with the scene
        import subprocess
        bad = [n for n in a.names if subprocess.run([sys.executable, os.path.abspath(__file__), n, '--out', out, '--formats', a.formats, *(['--no-check'] if a.no_check else [])]).returncode]
        if bad: sys.exit(f'not finished: {bad}')
        return
    if a.names == ['ships'] and not os.path.isfile(os.path.join(B, 'out', 'boats.blend')):      # takes two of its ships out of that library
        import subprocess; subprocess.run([sys.executable, os.path.abspath(__file__), 'boats', '--out', os.path.join(B, 'out'), '--formats', 'blend'], check=True)
    os.chdir(B); bad = [n for n in a.names if not one(n, out, [k for k in a.formats.split(',') if k], not a.no_check)]
    if bad: sys.exit(f'not the same after reading back: {bad}')
if __name__ == '__main__': main()
