"""Shot 6. A cache reader only. No simulation libraries in Blender.

After duck.landfall, create waves = sea.Breakthrough(ground, water, toy, origin, right,
city_time=city_time) for the current cut. Omit the clock for the four-beat lead.
Call waves(f) from S.live at 30 fps and add waves.heave(f) to the toy's keyed z.
Remove the old tide, spray and foam callbacks. See shots/sea.py for the proof rig.
"""
import os
from pathlib import Path
from time import perf_counter
import numpy as np
import bpy

CACHES = Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'sea6'))


def ramp(x):
    v = np.clip(x,0,1)
    return v*v*(3.-2.*v)


def multiply(tree, source, scale, add=0):
    node = tree.nodes.new('ShaderNodeMath')
    node.operation = 'MULTIPLY_ADD'
    tree.links.new(source,node.inputs[0])
    node.inputs[1].default_value = scale
    node.inputs[2].default_value = add
    return node.outputs[0]


def attribute(tree,name):
    a = tree.nodes.new('ShaderNodeAttribute')
    a.attribute_name = name
    return a.outputs['Fac']


def blend(tree,socket,factor,colour):
    n = tree.nodes.new('ShaderNodeMixRGB')
    tree.links.new(factor,n.inputs[0])
    if socket.links:
        tree.links.new(socket.links[0].from_socket,n.inputs[1])
    else:
        n.inputs[1].default_value = socket.default_value
    n.inputs[2].default_value = colour
    n.blend_type = 'MULTIPLY'
    tree.links.new(n.outputs[0],socket)


def water_shader(material):
    # Keep Morning.over, the sun track, the shadow path and the absorbing
    # medium. Replace the old static shore stripes and the high static bump.
    tree = material.node_tree
    mix = next(n for n in tree.nodes if n.type=='MIX_SHADER' and n.inputs[0].links
               and n.inputs[0].links[0].from_node.type=='MATH')
    for node in tree.nodes:
        if node.type=='BUMP':
            node.inputs['Strength'].default_value = .04
            node.inputs['Distance'].default_value = .021
        elif node.type=='BSDF_PRINCIPLED' and node.inputs['Transmission Weight'].default_value>.9:
            node.inputs['IOR'].default_value = 1.333
            node.inputs['Roughness'].default_value = .036
    # Morning.over uses the grazing angle. Apply it only beyond the action
    # so water that flies above the horizon still refracts the real sky.
    output = next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    sky = output.inputs[0].links[0].from_node
    if sky!=mix and sky.type=='MIX_SHADER':
        amount = tree.nodes.new('ShaderNodeMath')
        amount.operation = 'MULTIPLY'
        tree.links.new(sky.inputs[0].links[0].from_socket,amount.inputs[0])
        distance = tree.nodes.new('ShaderNodeMapRange')
        distance.interpolation_type = 'SMOOTHERSTEP'
        distance.inputs[1].default_value = 8
        distance.inputs[2].default_value = 24
        tree.links.new(tree.nodes.new('ShaderNodeCameraData').outputs['View Distance'],distance.inputs[0])
        tree.links.new(distance.outputs[0],amount.inputs[1])
        tree.links.new(amount.outputs[0],sky.inputs[0])
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 42.
    noise.inputs['Detail'].default_value = 2.5
    geometry = tree.nodes.new('ShaderNodeNewGeometry')
    tree.links.new(geometry.outputs['Position'],noise.inputs[0])
    fleck = multiply(tree,noise.outputs[0],3.3,-.98)
    fleck.node.use_clamp = True
    product = tree.nodes.new('ShaderNodeMath')
    product.operation = 'MULTIPLY'
    tree.links.new(attribute(tree,'aeration'),product.inputs[0])
    tree.links.new(fleck,product.inputs[1])
    tree.links.new(product.outputs[0],mix.inputs[0])


def coat(ground):
    # Install after lawn.lay so the same contact map acts on both scans.
    for mat in ground.data.materials:
        if not mat or not mat.name.startswith('ground') or mat.get('sea6_wet'): continue
        mat['sea6_wet'] = True
        tree = mat.node_tree
        bs = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED').inputs
        w = attribute(tree,'last_wash')
        blend(tree,bs['Base Color'],w,(.68,.75,.76,1.))
        tree.links.new(multiply(tree,w,.28),bs['Coat Weight'])
        bs['Coat IOR'].default_value = 1.333
        bs['Coat Roughness'].default_value = .145


def polish(tree,wet,amount):
    bs = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED').inputs
    for prop,k in (('Coat Weight',amount),('Coat Roughness',-.037)):
        socket = bs[prop]
        add = tree.nodes.new('ShaderNodeMath')
        add.operation = 'MULTIPLY_ADD'
        tree.links.new(wet,add.inputs[0])
        add.inputs[1].default_value = k
        if socket.links:
            tree.links.new(socket.links[0].from_socket,add.inputs[2])
        else:
            add.inputs[2].default_value = socket.default_value
        tree.links.new(add.outputs[0],socket)


class Film:
    """Coat residues in object space. The tiles share meshes and materials,
    but emerge on different exposures. Keep their drying state per instance."""
    def __init__(self,toy,heights):
        self.hull=toy.hull
        self.tiles = [bpy.context.scene.objects.get(f'tile.{i:02d}') for i in range(heights.shape[1])]
        self.tile_heights = heights
        p = np.empty((len(toy.hull.data.vertices),3),'f')
        toy.hull.data.vertices.foreach_get('co',p.ravel())
        self.z=p[:,2]
        # A light tooth at the contact edge prevents a perfectly straight belt.
        self.edge = .018*np.sin(p[:,0]*43+p[:,1]*21)+.011*np.cos(p[:,1]*62)
        for mat in self.hull.data.materials:
            if mat and 'vinyl' in mat.name:
                polish(mat.node_tree,attribute(mat.node_tree,'wet_hull'),.32)
        for mat in {m for tile in self.tiles if tile for m in tile.data.materials if m and 'enamel-' in m.name}:
            tree=mat.node_tree
            wet=attribute(tree,'sea6_rinse')
            wet.node.attribute_type='OBJECT'
            noise=tree.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value=12
            noise.inputs['Detail'].default_value=3
            tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['Object'],noise.inputs['Vector'])
            wetness=tree.nodes.new('ShaderNodeMath')
            wetness.operation='MULTIPLY'
            tree.links.new(multiply(tree,noise.outputs[0],1.34,.19),wetness.inputs[0])
            tree.links.new(wet,wetness.inputs[1])
            polish(tree,wetness.outputs[0],.18)

    def apply(self,f,heave):
        if f<=56:
            belt=.37-heave/.54+.154*ramp((f-42.)/2.)-.09*ramp((f-44.)/6.)
            wet=ramp((belt+self.edge-self.z)/.068)*(1-.64*ramp((f-45)/8))
            set_attr(self.hull.data,'wet_hull',wet)
            self.hull.data.update()
        if self.tiles:
            # Age since clearing the surface, computed directly for either edit direction.
            t=np.arange(len(self.tile_heights))+34
            age=((self.tile_heights>-.08)&(t[:,None]<=f)).sum(axis=0)+max(0,f-int(t[-1]))
            for tile,frames in zip(self.tiles,age):
                if tile: tile['sea6_rinse']=float(np.exp(-frames*.093))


def set_attr(mesh,name,values):
    key = mesh.attributes.get(name) or mesh.attributes.new(name,'FLOAT','POINT')
    key.data.foreach_set('value',np.ascontiguousarray(values,'f').ravel())


def topology(mesh,p,quads,tris):
    mesh.clear_geometry()
    mesh.vertices.add(len(p))
    mesh.vertices.foreach_set('co',p.ravel())
    n = len(quads)+len(tris)
    loops = np.concatenate([quads.ravel(),tris.ravel()]).astype('i',copy=False)
    starts = np.r_[np.arange(0,quads.size,4),np.arange(0,tris.size,3)+quads.size].astype('i')
    mesh.loops.add(len(loops))
    mesh.loops.foreach_set('vertex_index',loops)
    mesh.polygons.add(n)
    mesh.polygons.foreach_set('loop_start',starts)
    mesh.polygons.foreach_set('use_smooth',np.ones(n,bool))
    mesh.update(calc_edges=True)


def grid(x,origin,cut):
    n = len(x)
    X,Y = np.meshgrid(x+origin[0],x+origin[1])
    p = np.column_stack((X.ravel(),Y.ravel(),np.zeros(X.size,'f')))
    i = np.arange(n*n,dtype='i').reshape(n,n)
    faces = np.stack((i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]),-1)
    # One closed volume including the horizon skirt and a bottom fan.
    edge = np.r_[i[0],i[1:,-1],i[-1,-2::-1],i[-2:0:-1,0]]
    bottom = p[edge].copy()
    bottom[:,2] = -9.
    j = len(p)+np.arange(len(edge),dtype='i')
    walls = np.stack((edge,j,np.roll(j,-1),np.roll(edge,-1)),-1)
    fan = np.stack([j,np.full_like(j,len(p)+len(j)),np.roll(j,-1)],-1)
    p = np.vstack((p,bottom,np.asarray([[0.,0.,-9.]],'f')))
    whole = np.vstack((faces.reshape(-1,4),walls))
    keep = np.ones(faces.shape[:2],bool)
    keep[cut:-cut,cut:-cut] = False
    shell = np.vstack((faces[keep],walls))
    return p,whole,shell,fan


def beads(drops):
    # Inertia along the launch direction, surface tension rounds each apex.
    r = drops[:,3,None,None]
    v = drops[:,4:7]
    speed = np.linalg.norm(v,axis=1,keepdims=True)
    direction = v/np.maximum(.00001,speed)
    a,b = np.meshgrid(np.arange(10)*np.pi*.2,np.arange(1,7)*np.pi/7)
    sphere = np.c_[np.sin(b).ravel()*np.cos(a).ravel(),
                   np.sin(b).ravel()*np.sin(a).ravel(),np.cos(b).ravel()]
    sphere = np.vstack((sphere,[0,0,1],[0,0,-1]))
    stretch = np.minimum(1.25,speed[:,None,:]*2.3)
    along = (direction @ sphere.T)[:,:,None] * direction[:,None,:]
    xyz = (sphere-along)/np.sqrt(1+stretch) + along*(1+stretch)
    verts = drops[:,None,:3]+xyz*r
    i = np.arange(60).reshape(6,10)
    j = np.roll(i,-1,axis=1)
    a = np.stack((i[:-1],i[1:],j[:-1]),-1).reshape(-1,3)
    b = np.stack((j[:-1],i[1:],j[1:]),-1).reshape(-1,3)
    faces = np.vstack((a,b,np.stack((i[0],j[0],np.full(10,60)),-1),
                       np.stack((j[-1],i[-1],np.full(10,61)),-1)))
    return verts.reshape(-1,3), (faces[None]+np.arange(len(r))[:,None,None]*62).reshape(-1,3)


class Breakthrough:
    def __init__(self,ground,water,toy,origin,right,cache=None,city_time=None):
        default = CACHES/('cityA' if city_time is not None else 'filmC')
        self.path=Path(cache or os.environ.get('SEA6_CACHE',default))
        with np.load(self.path/'layout.npz') as meta:
            self.x = meta['x']
            self.origin = meta['origin']
            self.side = int(meta['side'])
            self.first,self.last = int(meta['first']),int(meta['last'])
            self.bob = meta['bob']
            self.tile_heights = meta['tiles']
            if city_time is not None:
                from film import BEAT
                clock = [city_time(f/BEAT) for f in range(34,96)]
                if 'clock' not in meta or not np.allclose(meta['clock'],clock,atol=1.e-5):
                    raise ValueError('City timing changed. Bake shot 6 with the city clock again.')
            if not (np.allclose(self.origin,origin[:2],atol=.001) and
                    np.allclose(meta['right'],right[:2],atol=.001)):
                raise ValueError('The launch moved. Re-export the shot 6 colliders and bake again.')
        self.cut = (len(self.x)-self.side-1)//2
        self.p,self.whole,self.shell,self.fan = grid(self.x,self.origin,self.cut)
        self.ground,self.water,self.toy = ground,water,toy
        self.ready = False
        self.patch = None
        water_shader(water.data.materials[0])

    def heave(self,f):
        return float(np.interp(f-self.first,np.arange(len(self.bob)),self.bob))

    def __call__(self,f):
        started = perf_counter()
        frame = round(f)
        if frame > self.last: frame = f = self.last      # the map after the rise (shots/changi.NORTH): from up there the wash is long still
        if not self.first<=frame<=self.last:
            raise IndexError(f'Shot 6 water cache ends at {self.last}, requested {frame}')
        if not self.ready:
            coat(self.ground)
            self.film = Film(self.toy,self.tile_heights)
            self.ready = True
        self.film.apply(frame,self.heave(frame))
        with np.load(self.path/f'{frame:04d}.npz') as data:
            h = data['h']
            foam = data['foam'].astype('f')/255.
            wet = data['wet'].astype('f')/255.
            set_attr(self.ground.data,'last_wash',wet)
            self.ground.data.update()
            patch = 'vertices' in data
            p = self.p
            p[:h.size,2] = h.ravel()
            aeration = np.zeros(len(p),'f')
            aeration[:h.size] = foam.ravel()
            mesh = self.water.data
            if patch:
                v,tri = data['vertices'],data['faces']
                ix = np.rint((v[:,:2]+2.4)*(self.side/4.8)).astype('i')
                on_ring = np.any((ix==0)|(ix==self.side),axis=1)
                idx = (ix[:,1]+self.cut)*len(self.x)+ix[:,0]+self.cut
                if on_ring.sum()!=self.side*4 or len(np.unique(idx[on_ring]))!=self.side*4:
                    raise ValueError('Nonconforming ocean join')
                remap = np.where(on_ring,idx,len(p)+np.cumsum(~on_ring)-1)
                tri = remap[tri]
                xyz = v[~on_ring]
                weight = data['trapped'][~on_ring]/255. if 'trapped' in data else 1.
                aeration = np.r_[aeration,aeration[idx[~on_ring]]*weight]
                drops = data['drops']
                if len(drops):
                    d,faces = beads(drops)
                    tri = np.vstack((tri,faces+len(p)+len(xyz)))
                    xyz = np.vstack((xyz,d))
                    aeration = np.r_[aeration,np.zeros(len(d),'f')]
                xyz[:,:2] += self.origin
                p = np.vstack((p,xyz)).astype('f',copy=False)
                topology(mesh,p,self.shell,np.vstack((self.fan,tri)))
            elif self.patch is not False:
                topology(mesh,p,self.whole,self.fan)
            else:
                mesh.vertices.foreach_set('co',p.ravel())
            self.patch = patch
            set_attr(mesh,'aeration',aeration)
            mesh.update()
        print(f'SEA frame {frame} load {perf_counter()-started:.3f}s',flush=True)
