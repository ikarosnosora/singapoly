"""A photograph cut out along its edge and stood up in the world: flat, a white paper edge, a real shadow.

    from fx import cutout
    cat = cutout.Standee(S, 'cat', 1.6)                    # tex/cut/cat.png, 1.6 units high
    hen = cutout.Standee(S, 'hen', .5, ground=660 / 700)   # tex/cut/hen/0000.png ...: a walk. ground = where the feet are, share of the height from the top
    in at(t): cat.put((x, y, z), cam[0]); hen.put((x, y, z), cam[0])      # the walk advances one picture every 1/30 s, or frame=lambda t: ... in Standee(); z = under the feet (or the lower edge); it turns towards cam upright; lean in degrees; flip = mirror

Pictures of people do not go through here: those stay on the Mac (fx/event)."""
import os, glob, math, bpy
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tex', 'cut')
def nothing(name):
    print(f'NO PICTURE tex/cut/{name}.png -> nothing stands there. Your own: a PNG with alpha, or a folder {name}/0000.png ... for a walk. Those of the film are private photographs', flush=True)
    im = bpy.data.images.new('nothing', 4, 5, alpha=True); im.pixels = [0.] * 80; im.pack(); return im
class Standee:
    def __init__(s, S, name, height, ground=1., light=.10, frame=lambda t: t * 14):
        one = os.path.join(ROOT, name + '.png'); fs = [one] if os.path.exists(one) else sorted(glob.glob(os.path.join(ROOT, name, '*.png')))
        s.pics = [bpy.data.images.load(f, check_existing=True) for f in fs] or [nothing(name)]; w, h = s.pics[0].size; H, W = height, height * w / h; b = -H * (1 - ground)
        me = bpy.data.meshes.new('cutout-' + name); me.from_pydata([(-W / 2, 0, b), (W / 2, 0, b), (W / 2, 0, b + H), (-W / 2, 0, b + H)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
        s.o = o = bpy.data.objects.new('cutout-' + name, me); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new('cutout-' + name); m.use_nodes = True; t = m.node_tree; N = t.nodes; p = N['Principled BSDF']
        s.tex = i = N.new('ShaderNodeTexImage'); i.image = s.pics[0]; i.extension = 'CLIP'; i.interpolation = 'Cubic'
        t.links.new(i.outputs['Color'], p.inputs['Base Color']); t.links.new(i.outputs['Alpha'], p.inputs['Alpha']); p.inputs['Roughness'].default_value = .62; p.inputs['Specular IOR Level'].default_value = .3
        t.links.new(i.outputs['Color'], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = light      # a print is a little brighter than fur in the shade
        me.materials.append(m); S.track(o); s.frame = frame
        if len(s.pics) > 1: S.live(lambda t: setattr(s.tex, 'image', s.pics[int(s.frame(t)) % len(s.pics)]))
    def put(s, loc, cam, lean=0., flip=False, scale=1.):
        o = s.o; o.location = loc; a = math.atan2(cam[0] - loc[0], -(cam[1] - loc[1])); o.rotation_euler = (math.radians(lean), 0, a); o.scale = (-scale if flip else scale, 1, scale); return o
