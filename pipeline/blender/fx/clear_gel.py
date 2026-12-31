"""The cache is in the rotating torn mouth's frame. Only E uses this mesh."""
import os
from pathlib import Path
import bpy
import numpy as np
import kit
from fx import gel

CACHE = Path(os.environ.get('GEL_CACHE', Path(kit.HERE).parent / 'compose/gel_clear/cache'))

def dielectric(name, ior, roughness, tint):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    glass = n.new('ShaderNodeBsdfGlass')
    glass.inputs['IOR'].default_value = ior
    glass.inputs['Roughness'].default_value = roughness
    glass.inputs['Color'].default_value = (*tint, 1)
    l.new(glass.outputs[0], n['Material Output'].inputs[0])
    return m

class Clear:
    def __init__(self, parent):
        self.mat = dielectric('Citrus syrup', 1.38, .024, (1., .993, .979))
        me = bpy.data.meshes.new('Meniscus')
        self.mass = kit.link(bpy.data.objects.new('Meniscus', me))
        me.materials.append(self.mat)
        air = dielectric('Entrained air', 1/1.38, .024, (1., 1., 1.))
        self.air, s, p = gel.surface('Entrained air', air, 10, 16, 660)
        self.unit = gel.spheroid(s, p)
        self.mass.parent = self.air.parent = parent
        self.last = None

    def draw(self, f):
        k = min(58, round(f*2))
        self.air.hide_render = self.mass.hide_render = k < 18
        if k < 18 or self.last == k:
            return
        with np.load(CACHE / f'{k:03}.npz') as data:
            v, faces, b, A, r = (data[i] for i in ('v','f','b','a','r'))
        # Continue the submerged inlet below the sightline through the torn foil.
        # Do not move the exposed free surface or any of its bubbles.
        for points in (v,b):
            depth = np.maximum(-points[:,2]-.08, 0.)
            points[:,2] -= 25*depth**2
        m = self.mass.data
        m.clear_geometry()
        m.vertices.add(len(v))
        m.vertices.foreach_set('co', v.ravel())
        a, b1, c = v[faces].transpose(1,0,2)
        if (a*np.cross(b1,c)).sum() < 0:
            faces = faces[:,::-1]
        m.loops.add(faces.size)
        m.loops.foreach_set('vertex_index', faces.ravel())
        m.polygons.add(len(faces))
        m.polygons.foreach_set('loop_start', np.arange(0, faces.size, 3, dtype='i'))
        m.polygons.foreach_set('use_smooth', np.ones(len(faces),bool))
        m.update(calc_edges=True)
        # Surface tension rounds the air pockets. Keep the principal strain axes.
        U, sigma, V = np.linalg.svd(A)
        strain = np.clip(np.log(np.maximum(sigma, 1e-5))*.21, -.2, .2)
        A = (U*np.exp(strain-strain.mean(1,keepdims=True))[:,None,:])@V
        gel.write(self.air, b[:,None,:]+(self.unit @ A.transpose(0,2,1))*(1.18*r[:,None,None]))
        for o in (self.mass, self.air):
            o.location = gel.mouth(f)
            o.rotation_euler = (gel.motion(f)[3],0,0)
        self.last = k


def laminate(m):
    """Rolled aluminium. Crimp and brush stay in material space as the tear opens."""
    nodes, links = m.node_tree.nodes, m.node_tree.links
    new = lambda name: nodes.new('ShaderNode'+name)
    wire = links.new
    metal = next(n for n in nodes if n.type=='BSDF_PRINCIPLED').inputs
    uv = new('UVMap').outputs[0]
    split = new('SeparateXYZ')
    wire(uv,split.inputs[0])
    ramp = new('ValToRGB')
    wire(split.outputs[1],ramp.inputs[0])
    stops = ramp.color_ramp.elements
    stops[0].color = (.19,.23,.31,1)
    stops[1].color = (.98,.76,.52,1)
    for y,c in [(.51,(.28,.36,.49)),(.77,(.51,.61,.74)),(.855,(.77,.79,.84)),(.902,(1,.83,.62))]:
        stops.new(y).color = (*c,1)
    wire(ramp.outputs[0],metal['Base Color'])
    metal['Metallic'].default_value = .87
    metal['Roughness'].default_value = .32
    if 'Anisotropic IOR Level' in metal: metal['Anisotropic IOR Level'].default_value = .39
    normal = None
    for size,dist,strength in [((11,19,1),.008,.45),((63,1400,1),.00024,.25)]:
        scale = new('VectorMath')
        scale.operation='MULTIPLY'
        scale.inputs[1].default_value=size
        wire(uv,scale.inputs[0])
        noise=new('TexNoise')
        wire(scale.outputs[0],noise.inputs['Vector'])
        noise.inputs['Scale'].default_value=1.
        noise.inputs['Detail'].default_value=2.
        if normal is None:
            folds = noise.outputs[0]
        brush = noise.outputs[0]
        bump=new('Bump')
        bump.inputs['Distance'].default_value=dist
        bump.inputs['Strength'].default_value=strength
        wire(noise.outputs[0],bump.inputs['Height'])
        if normal is not None: wire(normal,bump.inputs['Normal'])
        normal=bump.outputs[0]
    wire(normal,metal['Normal'])
    # Approximate multiply reflected skylight at depth, attenuated at contact.
    ao=new('AmbientOcclusion')
    ao.inputs['Distance'].default_value=.105
    wire(ramp.outputs[0],ao.inputs['Color'])
    # Broken reflections in crumpled foil, with fine longitudinal rolling marks.
    bands = new('ValToRGB')
    wire(folds,bands.inputs[0])
    dark, bright = bands.color_ramp.elements
    dark.position = .32
    dark.color = (.22,.26,.32,1)
    bright.position = .64
    bright.color = (1.,1.,1.,1)
    bands.color_ramp.elements.new(.48).color=(.72,.75,.8,1)
    bands.color_ramp.elements.new(.55).color=(.46,.5,.55,1)
    reflected = ao.outputs['Color']
    for grain,factor in [(bands.outputs[0],.82),(brush,.28)]:
        mix=new('MixRGB')
        mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=factor
        wire(reflected,mix.inputs[1])
        wire(grain,mix.inputs[2])
        reflected=mix.outputs[0]
    wire(reflected,metal['Emission Color'])
    amount=new('MapRange')
    wire(split.outputs[1],amount.inputs[0])
    amount.inputs[1].default_value=.48
    amount.inputs[2].default_value=.90
    amount.inputs[3].default_value=.38
    amount.inputs[4].default_value=.44
    wire(amount.outputs[0],metal['Emission Strength'])
