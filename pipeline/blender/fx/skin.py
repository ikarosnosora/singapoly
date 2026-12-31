"""Light that gets INTO things. Call enrich() once, after city() and token(), before the first shot. It edits materials by name and never touches geometry, lamps or the world.

Each family gets its own treatment, because light goes through each of them differently:
  porcelain   the merlion: white and almost neutral, one soft glaze highlight. Only where the body is really thin (ears, ridges of the mane, edge of the fan) the light comes out warm
  bone        the tiles: thicker, creamier, light runs along the rounded edge; by night the lit face shines down into the body
  wall        white buildings: only a breath of it, path shorter than a window bar, or the facades melt
  petal       ArtScience, inside and outside: long path, shadows on the shells turn warm and soft, the lips light up
  rind        durian: yellow-green light in the thorns, none in their dry brown points
  leaf        thin blades: no volume at all, light goes straight through and comes out yellower
  bush        solid foliage lumps: a green volume
  silk        lanterns: a lamp inside red silk, amber only in the middle, red for more than half
  canvas      parasols, the washing on the HDB poles, the beach sail: sunlight shows through the cloth
  dry         stone, concrete, painted steel: nothing goes in, only the corners are cleaned
Sand is left alone on purpose. Tried at path lengths .085, .25 and .45: it either changes nothing or rubs out the palm shadows, and it costs time on every beach pixel.
Crevices: kit.mat darkens them to grey on white things. Here they go to a lighter tone of the same colour: warm on walls and tiles, neutral on the merlion (warm grooves look like stains on porcelain)."""
import bpy, re
base = lambda n: re.sub(r'(\.\d{3})+$', '', n)
# name pattern: (family, settings). First match wins; a material that matches nothing is left exactly as it was
RULES = [
    (r'Merlion • blanc de Chine$', 'body', dict(sss=.85, radius=(1., .88, .76), scale=.028, coat=.60, coat_rough=.18, ao=.55, crevice=(.62, .595, .56), pigment=(.96, .95, .93), thin=dict(radius=(1., .72, .48), scale=.045, dist=.042, tint=(1., .982, .945)))),
    (r'Merlion • enamel$', 'body', dict(sss=.40, radius=(1., .84, .66), scale=.012, crevice=(.88, .82, .74))),
    (r'skin-tile$', 'bone', dict(sss=.40, radius=(1., .86, .46), scale=.030, coat=.14, coat_rough=.19, ao=.40, crevice=(.86, .73, .52), pigment=(.97, .955, .90), glow=.58)),
    (r'enamel-ivory$', 'body', dict(sss=.45, radius=(1., .74, .46), scale=.040, ao=.25, crevice=(.92, .78, .60))),
    (r'(resin-white|pearl-shell)$', 'body', dict(sss=.80, radius=(1., .74, .52), scale=.16, coat=.55, coat_rough=.14, ao=.30, crevice=(.88, .76, .64), thin=dict(radius=(1., .60, .34), scale=.24, dist=.16, open=(.25, .75), tint=(1., .97, .91)))),
    (r'(lotus-pink|swan-white|radome|foam|garden-white|tower-white|plane-white)$', 'body', dict(sss=.70, radius=(1., .70, .48), scale=.085, coat=.55, ao=.30, crevice=(.88, .73, .60))),
    (r'ceramic-(white|ivory|#F2EBDD|#EFE2CB|#E7D3BE|#F1DAD0|#D9E1D8|#E4DCE6|#F0E3BF)$|(slt-white|tg-white|tg-cream|mrt-ivory|ion-white)$', 'body', dict(sss=.42, radius=(1., .72, .50), scale=.022, ao=.34, crevice=(.84, .74, .60))),
    (r'ceramic-', 'body', dict(sss=.30, radius=(1., .70, .50), scale=.018, ao=.40, crevice=(.80, .66, .58))),
    (r'D197 \| rind$', 'body', dict(sss=.60, radius=(.85, 1., .10), scale=.026, ao=.45, crevice=(.50, .52, .20), method='RANDOM_WALK', woody=.022)),
    (r'leaf-', 'body', dict(sss=.60, radius=(.50, 1., .14), scale=.045, ao=.38, crevice=(.72, .82, .40))),
    (r'plant-(magenta|frangi)$', 'blade', dict(through=.50, tint=(1.25, 1.05, 1.10), gain=1.25, ao=.20)),
    (r'plant-(rain|broad|blue)$', 'blade', dict(through=.45, tint=(1.25, 1.10, .45), gain=2.6, ao=.40, crevice=(.70, .85, .40))),
    (r'plant-(palm|fresh|straw|croton|turf|dry)$', 'blade', dict(through=.48, tint=(1.20, 1.10, .42), gain=1.85, ao=.36, crevice=(.72, .85, .40))),
    (r'lamp-(#DE2318|#E13D22|#D8402F)$', 'silk', {}),
    (r'clay-|(uob-granite|uob-coping|cs-slab|cs-core|ocbc-concrete|ocbc-band|orp-panel|ion-slab|steel-white|garden-steel|jewel-steel|or-white|or-kerb-white|edge-stone|hdb-(wall|trim|grey|pink\d)|sg-(concrete|white|step)|Merlion • (honed limestone|sandstone))$', 'dry', dict(ao=.36, crevice=(.80, .72, .60))),
    (r'(Crimson canvas|parasol|cloth\d|cloth-(white|#F4F1E8|#F6F2E8|#E59A95))$', 'canvas', dict(through=.42, tint=(1., .93, .80))),
]
def _sock(x, side): return [q for q in getattr(x, side) if q.enabled]
def _principled(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
def _mix(m, kind, fac, a, b):
    n, l = m.node_tree.nodes, m.node_tree.links; x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = kind
    for s, v in zip(_sock(x, 'inputs'), (fac, a, b)): l.new(v, s) if hasattr(v, 'links') else setattr(s, 'default_value', v)
    return _sock(x, 'outputs')[0]
def crevice(m, ao=None, crevice=None):
    """the kit's occlusion tint: weaker, and towards a warm light tone of the base colour instead of grey"""
    n, l = m.node_tree.nodes, m.node_tree.links; a = next((q for q in n if q.type == 'AMBIENT_OCCLUSION'), None)
    if not a: return
    r = next((k.to_node for k in a.outputs['AO'].links if k.to_node.type == 'MAP_RANGE'), None)
    if r and ao is not None: r.inputs[3].default_value = min(ao, r.inputs[3].default_value)
    d = next((q for q in n if q.type == 'HUE_SAT' and abs(q.inputs['Value'].default_value - .55) < 1e-4 and abs(q.inputs['Saturation'].default_value - 1.25) < 1e-4), None)
    if d and crevice:
        d.inputs['Value'].default_value = 1.; to = [k.to_socket for k in d.outputs[0].links]; o = _mix(m, 'MULTIPLY', 1., d.outputs[0], (*crevice, 1))
        for t in to: l.new(o, t)
def body(m, sss, radius, scale, coat=None, coat_rough=None, ao=None, crevice=None, method='BURLEY', pigment=None, thin=None, woody=0):
    """Burley on purpose: the models are built from many overlapping open shells, and a random walk leaks out of those (the merlion lost its frown and went grey, the tiles went blue)"""
    b = _principled(m); b.subsurface_method = method; I = b.inputs; I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = radius; I['Subsurface Scale'].default_value = scale
    if coat is not None: I['Coat Weight'].default_value = coat
    if coat_rough is not None: I['Coat Roughness'].default_value = coat_rough
    if pigment:   # white things sit just below white, so the glaze highlight on top has somewhere to go
        c = next(q for q in m.node_tree.nodes if q.type == 'RGB').outputs[0]; c.default_value = (*[x * y for x, y in zip(c.default_value, pigment)], 1)
    globals()['crevice'](m, ao, crevice)
    if thin: _thin(m, radius, scale, **thin)
    if woody:      # the dry brown points of the thorns: no light in there, or the green washes over them
        n, l = m.node_tree.nodes, m.node_tree.links; r = _inside(m, woody); r.inputs[1].default_value = .30; r.inputs[2].default_value = .75; r.inputs[3].default_value = sss * .1; r.inputs[4].default_value = sss; l.new(r.outputs[0], I['Subsurface Weight'])
def _math(m, op, *v):
    n, l = m.node_tree.nodes, m.node_tree.links; q = n.new('ShaderNodeMath'); q.operation = op; q.use_clamp = True
    for i, x in enumerate(v): l.new(x, q.inputs[i]) if hasattr(x, 'links') else setattr(q.inputs[i], 'default_value', x)
    return q.outputs[0]
def _inside(m, dist):
    """1 = deep inside a thick body, 0 = as thin as paper; set the inputs 1-4 of the node that comes back"""
    n, l = m.node_tree.nodes, m.node_tree.links; a = n.new('ShaderNodeAmbientOcclusion'); a.inside = True; a.samples = 4; a.inputs['Distance'].default_value = dist; r = n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; l.new(a.outputs['AO'], r.inputs[0]); return r
def _thin(m, radius0, scale0, radius, scale, dist, open=(.75, .98), tint=(1., 1., 1.)):
    """thickness, felt from inside: rays go INTO the body and count how many meet the other side within dist. Thin and lying open to the light (ears, tips, rims, blades) = long warm path; thick or down in a groove = the short neutral one, so grooves never turn pink"""
    n, l = m.node_tree.nodes, m.node_tree.links; I = _principled(m).inputs; r = _inside(m, dist); r.inputs[1].default_value = .85; r.inputs[2].default_value = .25; w = r.outputs[0]
    o = next((q for q in n if q.type == 'AMBIENT_OCCLUSION' and not q.inside), None)
    if o: e = n.new('ShaderNodeMapRange'); e.interpolation_type = 'SMOOTHSTEP'; e.inputs[1].default_value, e.inputs[2].default_value = open; l.new(o.outputs['AO'], e.inputs[0]); w = _math(m, 'MULTIPLY', w, e.outputs[0]); f = I['Subsurface Weight']; f.links or l.new(_math(m, 'MULTIPLY', _math(m, 'MULTIPLY_ADD', e.outputs[0], .8, .2), f.default_value), f)      # and less of it altogether down there: where two shells of the model meet, scattered light gets lost and draws a dark ring (the merlion's throat)
    q = n.new('ShaderNodeMix'); q.data_type = 'VECTOR'; s = _sock(q, 'inputs'); l.new(w, s[0]); s[1].default_value = radius0; s[2].default_value = radius; l.new(_sock(q, 'outputs')[0], I['Subsurface Radius'])
    k = n.new('ShaderNodeMapRange'); k.inputs[3].default_value = scale0; k.inputs[4].default_value = scale; l.new(w, k.inputs[0]); l.new(k.outputs[0], I['Subsurface Scale']); w.node.name = 'thin mask'
    src = I['Base Color'].links[0].from_socket; l.new(_mix(m, 'MULTIPLY', w, src, (*tint, 1)), I['Base Color'])      # red travels furthest, so a lit edge loses it first and would turn blue; the pigment gives it back
def bone(m, glow, **k):
    """a tile: by night its face is a lamp, so the body next to the face takes light too and lets it fade downwards"""
    import kit; body(m, **k); n, l = m.node_tree.nodes, m.node_tree.links; I = _principled(m).inputs
    g = n.new('ShaderNodeGroup'); g.node_tree = kit.night_group(); tc = n.new('ShaderNodeTexCoord'); z = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], z.inputs[0]); r = n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value = -.01; r.inputs[2].default_value = .108; r.inputs[4].default_value = glow; l.new(z.outputs[2], r.inputs[0])
    c = n.new('ShaderNodeValToRGB'); e = c.color_ramp.elements; e[0].color = (1., .52, .20, 1); e[1].position = glow; e[1].color = (1., .72, .38, 1); l.new(r.outputs[0], c.inputs[0]); q = n.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; l.new(g.outputs[0], q.inputs[0]); l.new(r.outputs[0], q.inputs[1]); l.new(q.outputs[0], I['Emission Strength']); l.new(c.outputs[0], I['Emission Color'])
def dry(m, ao, crevice):
    """stone, concrete, painted steel: no light goes in (the kit's token 10 % is switched off), only the corners are cleaned"""
    s = _principled(m).inputs['Subsurface Weight']; s.links or setattr(s, 'default_value', 0.); globals()['crevice'](m, ao, crevice)
def _through(m, share, color):
    """share of the light goes straight through a thin sheet and leaves on the other side in `color`"""
    n, l = m.node_tree.nodes, m.node_tree.links; o = next(q for q in n if q.type == 'OUTPUT_MATERIAL'); t = next((q for q in n if q.type == 'BSDF_TRANSLUCENT'), None)
    if t: x = t.outputs[0].links[0].to_node
    else: t = n.new('ShaderNodeBsdfTranslucent'); x = n.new('ShaderNodeMixShader'); src = o.inputs[0].links[0].from_socket; l.new(src, x.inputs[1]); l.new(t.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs[0])
    x.inputs[0].default_value = share; l.new(color, t.inputs[0]); return t
def _src(m): s = _principled(m).inputs['Base Color']; return s.links[0].from_socket
def blade(m, through, tint, gain, ao=None, crevice=None):
    globals()['crevice'](m, ao, crevice); t = _through(m, through, _mix(m, 'MULTIPLY', 1., _src(m), (*[c * gain for c in tint], 1)))
    for k in list(t.inputs['Normal'].links): m.node_tree.links.remove(k)      # the plants bend their normals upwards; light that comes THROUGH a leaf has to see the real sheet, or leaves above the camera stay black
def canvas(m, through, tint):
    """cloth: the sunny side keeps all of its brightness (the light that comes through is added, not taken away from it), the shaded side lights up"""
    n, l = m.node_tree.nodes, m.node_tree.links; o = next(q for q in n if q.type == 'OUTPUT_MATERIAL').inputs[0]; t = n.new('ShaderNodeBsdfTranslucent'); a = n.new('ShaderNodeAddShader'); l.new(o.links[0].from_socket, a.inputs[0]); l.new(_mix(m, 'MULTIPLY', 1., _src(m), (*[c * through for c in tint], 1)), t.inputs[0]); l.new(t.outputs[0], a.inputs[1]); l.new(a.outputs[0], o)
def silk(m):
    """what the camera sees is a lamp behind red silk; what the street receives keeps the strength it had"""
    n, l = m.node_tree.nodes, m.node_tree.links; b = _principled(m); I = b.inputs; E = I['Emission Strength']; power = E.links[0].from_socket if E.links else None
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; r = n.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'EASE'; e = r.color_ramp.elements; e[0].position = 0; e[0].color = (.95, .36, .04, 1); e[1].position = .95; e[1].color = (.24, .003, .001, 1)
    for p, c in ((.11, (.92, .17, .014, 1)), (.28, (.76, .036, .005, 1))): q = e.new(p); q.color = c
    l.new(lw.outputs['Facing'], r.inputs[0]); lp = n.new('ShaderNodeLightPath'); cam = lp.outputs['Is Camera Ray']
    if power:   # by day the bulb is off and the silk stays pure red; the amber heart comes up with the evening
        on = n.new('ShaderNodeMapRange'); on.inputs[1].default_value = .3; on.inputs[2].default_value = 1.6; l.new(power, on.inputs[0]); seen = _mix(m, 'MIX', on.outputs[0], (.80, .012, .004, 1), r.outputs[0])
        k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY_ADD'; k.inputs[1].default_value = .15; k.inputs[2].default_value = .16; l.new(power, k.inputs[0]); c = n.new('ShaderNodeMix'); s = _sock(c, 'inputs'); l.new(cam, s[0]); l.new(power, s[1]); l.new(k.outputs[0], s[2]); l.new(_sock(c, 'outputs')[0], E)
    else: seen = r.outputs[0]
    l.new(_mix(m, 'MIX', cam, I['Emission Color'].default_value[:], seen), I['Emission Color'])
    I['Roughness'].default_value = .42; I['Sheen Weight'].default_value = .25; crevice(m, .30, (.80, .45, .40)); _through(m, .32, _mix(m, 'MULTIPLY', 1., _src(m), (1.35, 1.2, .9, 1)))
def _tiles():
    """the ring shares its ivory with half the city; give the tiles their own copy"""
    for me in bpy.data.meshes:
        if re.match(r'tile\d', me.name):
            for i, m in enumerate(me.materials):
                if m and base(m.name) == 'ceramic-ivory':
                    c = bpy.data.materials.get('skin-tile') or m.copy(); c.name = 'skin-tile'; me.materials[i] = c
KIND = dict(dry=dry, bone=bone, body=body, blade=blade, silk=silk, canvas=canvas)
def enrich(only=None, skip=()):
    """returns {family: number of materials changed}. Safe to call again: a finished material is not touched twice"""
    _tiles(); done = {}
    for q in (q for m in bpy.data.materials if m.node_tree for q in m.node_tree.nodes if q.type == 'AMBIENT_OCCLUSION'): q.samples = min(q.samples, 2)      # 2 rays instead of 6 on every hit: the denoised picture is the same (0.3 of 255). The time saved is too small to measure
    for m in bpy.data.materials:
        if not m.node_tree or m.get('skin') or not _principled(m): continue
        for i, (p, kind, k) in enumerate(RULES):
            if not re.match(p, base(m.name)): continue
            if (only is None or i in only) and i not in skip: KIND[kind](m, **k); m['skin'] = 1; done[p.split('$')[0][:24]] = done.get(p.split('$')[0][:24], 0) + 1
            break
    return done
