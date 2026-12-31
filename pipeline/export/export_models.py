"""One model -> .glb .fbx .usdz .obj .stl .blend, with Blender as a Python module (pip install bpy, no window).

    python export_models.py ../../models/glb/duck.glb --to fbx,usdz,obj --out out
    python export_models.py duck.blend --bake duck/bake --to glb --out out
    python export_models.py merlion.blend --take "Merlion*" --to glb,stl --out out

What goes in
    .glb    any model of this project or another plain glTF file
    .blend  the file a script in pipeline/blender/models writes, or a light mesh made from it
--bake DIR  DIR/color.png orm.png normal.png glow.png (orm = shade, roughness, metal in red, green, blue): they become the material of
            every mesh part whose material is called like the model; other materials (glass, dew, chrome) stay as they are.
            Without it a .blend keeps its own materials. A pattern made of nodes does not travel: such a material
            arrives as its average colour in .glb/.fbx/.usdz/.obj (plain.py works it out). The script names them.
--take P    only objects whose name fits the pattern (* and ?), with everything below them
--max N     longest side of a picture (default 2048)
--night N   strength of the glow picture (default 0 = lamps off, the picture is in the file all the same)
"""
import argparse, fnmatch, os, sys

import bpy

FORMATS = ('glb', 'fbx', 'usdz', 'obj', 'stl', 'blend')


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path.lower().endswith(('.glb', '.gltf')):
        bpy.ops.import_scene.gltf(filepath=path)
        for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere') and not o.users_scene]:      # the importer's own helper for bones
            bpy.data.objects.remove(o)
        return
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    if not scene.objects:      # a file that holds only the objects, without a scene
        for o in bpy.data.objects:
            scene.collection.objects.link(o)


def take(patterns):
    keep = {o for o in bpy.context.scene.objects if any(fnmatch.fnmatch(o.name, p) for p in patterns)}
    if not keep:
        sys.exit('nothing fits --take; there is: ' + ', '.join(sorted(o.name for o in bpy.context.scene.objects if not o.parent))[:2000])
    keep |= {c for o in keep for c in o.children_recursive}
    for o in list(bpy.data.objects):
        if o not in keep:
            bpy.data.objects.remove(o)


def picture(path, data, longest):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    w, h = im.size
    if max(w, h) > longest:
        im.scale(round(w * longest / max(w, h)), round(h * longest / max(w, h)))
    im.pack()
    return im


def baked(name, folder, longest, night):
    """the baked pictures as one Principled material, wired the way the glTF exporter reads it"""
    mats = [m for m in bpy.data.materials if m.name.split('.')[0] == name]
    if not mats:
        mats = [bpy.data.materials.new(name)]
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.data.materials.clear(); o.data.materials.append(mats[0])
    have = {k: os.path.join(folder, k + '.png') for k in ('color', 'orm', 'normal', 'glow')}
    have = {k: picture(p, k in ('orm', 'normal'), longest) for k, p in have.items() if os.path.exists(p)}
    for m in mats:
        t = m.node_tree; t.nodes.clear()
        out, bsdf = t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeBsdfPrincipled')
        t.links.new(bsdf.outputs[0], out.inputs[0])

        def tex(kind):
            n = t.nodes.new('ShaderNodeTexImage'); n.image = have[kind]; return n
        if 'color' in have:
            t.links.new(tex('color').outputs[0], bsdf.inputs['Base Color'])
        if 'orm' in have:
            s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex('orm').outputs[0], s.inputs[0])
            t.links.new(s.outputs[1], bsdf.inputs['Roughness']); t.links.new(s.outputs[2], bsdf.inputs['Metallic'])
        if 'normal' in have:
            n = t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex('normal').outputs[0], n.inputs['Color'])
            t.links.new(n.outputs[0], bsdf.inputs['Normal'])
        if 'glow' in have and night:
            t.links.new(tex('glow').outputs[0], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = night
    for o in bpy.data.objects:      # the first UV map belongs to the pictures; a second one only served the preview
        if o.type == 'MESH' and any(s.material in mats for s in o.material_slots) and o.data.uv_layers:
            for u in list(o.data.uv_layers)[1:]:
                o.data.uv_layers.remove(u)
            for c in list(o.data.color_attributes):
                o.data.color_attributes.remove(c)


def carried(sock, depth=0):
    """can glTF, FBX, USD or OBJ say what flows into this socket: a value, a picture, a painted layer, or those multiplied"""
    if not sock.is_linked:
        return True
    n = sock.links[0].from_node
    if n.type in ('TEX_IMAGE', 'VERTEX_COLOR', 'ATTRIBUTE'):
        return True
    return n.type in ('MIX', 'MIX_RGB') and depth < 4 and all(carried(i, depth + 1) for i in n.inputs if i.type == 'RGBA')


def straight():
    """a picture that is mixed with one colour through a mask (print on foil): the exporters would take the mask, so the picture goes in directly"""
    for m in bpy.data.materials:
        for n in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'] if m.node_tree else []:
            sock = n.inputs['Base Color']; mix = sock.links[0].from_node if sock.is_linked else None
            if mix and mix.type in ('MIX', 'MIX_RGB') and mix.inputs[0].is_linked:
                linked = [i.links[0] for i in mix.inputs if i.type == 'RGBA' and i.is_linked]
                if len(linked) == 1 and linked[0].from_node.type == 'TEX_IMAGE':
                    m.node_tree.links.new(linked[0].from_socket, sock)


def patterns():
    """names of materials whose colour comes from a pattern, which no exchange format can carry"""
    used = {s.material for o in bpy.context.scene.objects for s in o.material_slots if s.material and s.material.node_tree}
    return sorted(m.name for m in used if not all(carried(n.inputs['Base Color']) for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'))


def averages(bad):
    """pattern -> a plain material with its average colour, roughness, metal and glow; painted layers stay as vertex colours, pictures stay pictures"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import plain
    objects = [o for o in bpy.context.scene.objects if o.material_slots]
    for me in {o.data for o in objects if o.type == 'MESH'}:
        plain.paint(me, list(me.materials) or [None])
    old = {s.material for o in objects for s in o.material_slots if s.material and (s.material.name in bad or plain.painted(s.material))}
    new = {m: plain.copy(m) for m in old}
    for o in objects:
        for s in o.material_slots:
            s.material = new.get(s.material, s.material)      # a slot of a shared mesh is changed only once
    for m, q in new.items():
        name, m.name = m.name, 'node ' + m.name
        q.name = name


def beside(path):
    """an .obj only names its pictures: they are written into the same folder, as <model>_<picture>.png"""
    folder, stem = os.path.dirname(os.path.abspath(path)), os.path.splitext(os.path.basename(path))[0]
    before = {}
    for i in [i for i in bpy.data.images if i.users and i.type == 'IMAGE' and min(i.size) > 0]:
        before[i] = i.filepath_raw, i.file_format
        name = os.path.splitext(i.name)[0].replace('/', '_')
        i.filepath_raw = os.path.join(folder, (name if name.startswith(stem) else f'{stem}_{name}') + '.png')
        i.file_format = 'PNG'; i.save()
    return before


def write(kind, path, night):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    if kind == 'glb':
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=92, export_apply=not any(k for k in bpy.data.shape_keys),
                                  export_yup=True, export_animations=True, export_morph=True, export_lights=False, export_cameras=False)
    elif kind == 'fbx':
        bpy.ops.export_scene.fbx(filepath=path, object_types={'MESH', 'EMPTY', 'ARMATURE'}, path_mode='COPY', embed_textures=True, axis_forward='-Z', axis_up='Y',
                                 use_mesh_modifiers=not any(k for k in bpy.data.shape_keys), bake_anim=True, add_leaf_bones=False)
    elif kind == 'usdz':
        bpy.ops.wm.usd_export(filepath=path, export_animation=bool(bpy.data.actions), export_materials=True, generate_preview_surface=True, export_textures_mode='NEW', convert_orientation=True)
    elif kind == 'obj':
        before = beside(path)
        bpy.ops.wm.obj_export(filepath=path, path_mode='STRIP', export_materials=True, export_pbr_extensions=True, export_animation=False)
        for i, (file, kind_) in before.items():      # the formats after this one take the pictures from memory again
            i.filepath_raw, i.file_format = file, kind_
    elif kind == 'stl':
        bpy.ops.wm.stl_export(filepath=path)
    elif kind == 'blend':
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, copy=True)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('model', nargs='+'); a.add_argument('--to', default='glb'); a.add_argument('--out', default='out'); a.add_argument('--bake')
    a.add_argument('--take', action='append'); a.add_argument('--max', type=int, default=2048); a.add_argument('--night', type=float, default=0); a.add_argument('--name')
    o = a.parse_args(); kinds = o.to.split(',')
    if set(kinds) - set(FORMATS):
        a.error('--to: one or more of ' + ', '.join(FORMATS))
    for f in o.model:
        if not os.path.isfile(f):
            sys.exit(f'no such file: {f}')
    for f in o.model:
        name = o.name or os.path.splitext(os.path.basename(f))[0]
        load(os.path.abspath(f))
        if o.take:
            take(o.take)
        if o.bake:
            baked(name, os.path.abspath(o.bake), o.max, o.night)
        kinds.sort(key=lambda k: k != 'blend')      # the .blend first, as it is; the other formats may need plain materials
        for k in kinds:
            if k != 'blend' and not o.bake and f.lower().endswith('.blend') and (bad := straight() or patterns()):
                print(f'{name}: {len(bad)} materials are patterns made of nodes, each arrives as its average colour: ' + ', '.join(bad[:8]) + (' ...' if len(bad) > 8 else ''))
                averages(bad)
            path = os.path.abspath(os.path.join(o.out, name + '.' + k)); write(k, path, o.night)
            print(f'{name}.{k}: {os.path.getsize(path) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
