"""35 · the wait under the flats. Call add(S, coast.flat(S)).

All lengths are board lengths, all event times in seconds. Intersect rain
with the *posed* piece. A hit owns its incoming exposure, crown, ejecta and
capillary waves. Nothing integrates from the previously rendered frame.
"""
from math import pi, tau, sqrt
from time import perf_counter

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import kit
from film import BEAT, FPS, HANDLE
from lawn import wire, ss

UP = np.array([0., 0., 1.])
DOWN = Vector((0, 0, -1))
T = BEAT / FPS


def coords(me):
    p = np.empty((len(me.vertices), 3), 'f')
    me.vertices.foreach_get('co', p.ravel())
    return p


def place(P, M):
    m = np.asarray(M)
    return P @ m[:3, :3].T + m[:3, 3]


def change(me, p):
    me.vertices.foreach_set('co', np.ascontiguousarray(p, 'f').ravel())
    me.update()


def geometry(name, P, faces, mat, *, camera=False, smooth=True):
    """Fixed topology. Update coordinates in bulk at exposure time."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(P.size//3)
    me.vertices.foreach_set('co', np.ascontiguousarray(P, 'f').ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set('vertex_index', np.ascontiguousarray(faces, 'i').ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start', np.arange(0, faces.size, faces.shape[-1], dtype='i'))
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    me.update(calc_edges=True)
    me.materials.append(mat)
    obj = kit.link(bpy.data.objects.new(name, me))
    obj.visible_shadow = obj.visible_diffuse = False
    if camera:
        obj.visible_glossy = obj.visible_transmission = obj.visible_volume_scatter = False
    return me


def surface(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = 'NONE'
    return m, wire(m)


def output(m, shader):
    nt = m.node_tree
    nt.links.new(shader, nt.nodes['Material Output'].inputs['Surface'])
    return m


def veil(m, q, amount, color):
    # The integral across a thin scattering layer, with extinction and
    # in-scattering evaluated together. No stochastic alpha dithering.
    tr = q('Math', 'SUBTRACT', 1., amount)
    return output(m, q('AddShader', None, q('BsdfTransparent', None, tr),
                       q('Emission', None, color, amount)))


def source(socket):
    return socket.links[0].from_socket if socket.is_linked else tuple(socket.default_value)


def connect(m, socket, value):
    if hasattr(value, 'links'):
        m.node_tree.links.new(value, socket)
    else:
        for l in list(socket.links):
            m.node_tree.links.remove(l)
        socket.default_value = value


def scale(q, a, k):
    return q('VectorMath', 'SCALE', a, k)


def point(q, V, freq, wind):
    return q('VectorMath', 'ADD', q('VectorMath', 'MULTIPLY', V, freq), wind)


def fog_noise(q, p, detail=3.):
    v = q('TexNoise', None, p)
    v.node.inputs['Scale'].default_value = 1.
    v.node.inputs['Detail'].default_value = detail
    v.node.inputs['Roughness'].default_value = .56
    return v


def atmosphere(eye, centre, slides):
    """Broad overcast through the open side of the estate. Integrate the
    cloud deck at several elevations, so the underside moves faster. The
    far wall of rain sits between the hall and the towers, the nearer one
    between the hall and the player. Both are behind the depth of focus."""
    w = kit.world((.49,.62,.75), (.19,.24,.26), .61)
    q = wire(w)
    ray = q('TexCoord', out='Generated')
    z = q('SeparateXYZ', None, ray, out='Z')
    horizontal = scale(q, ray, q('Math', 'DIVIDE', 1., q('Math', 'MAXIMUM', z, .09)))
    sky = (1.08, 1.17, 1.22, 1.)
    for i, height in enumerate((1.82, 1.62, 1.43, 1.24)):
        drift = q('CombineXYZ', None, 8.*i, 1.2, 3.7)
        slides.append((drift.node.inputs[0], 8.*i, -.021))
        p = point(q, horizontal, (height, height, height), drift)
        cloud = fog_noise(q, p, 5.)
        cover = q('MapRange', None, cloud, .29+i*.025, .69, 0., .75,
                  interpolation_type='SMOOTHSTEP')
        sky = q('MixRGB', None, cover, sky, (.072+.015*i,.120+.018*i,.166+.020*i,1.))
    low = q('MapRange', None, z, .09, .58, .04, .99, interpolation_type='SMOOTHSTEP')
    sky = q('MixRGB', None, low, (1.00,1.12,1.15,1.), sky)
    lp = q('LightPath').node.outputs
    seen = q('Math', 'MAXIMUM', lp['Is Camera Ray'], lp['Is Glossy Ray'])
    block = q('MixShader', None, seen, w.node_tree.nodes['Background'].outputs[0],
              q('Background', None, sky, 1.))
    w.node_tree.links.new(block, w.node_tree.nodes['World Output'].inputs[0])

    # Soft outside light reflected twice in the edge of a drop.
    right, forward = eye.right, eye.forward
    kit.light('AREA', centre+3.4*right-1.8*forward+4.1*UP, centre,
              k=116, size=5.7, size_y=4.9, color=(.76,.93,1.))
    kit.light('AREA', centre-2.1*right+1.75*forward+2.35*UP, centre,
              k=57, size=3.8, size_y=2.1, color=(1.,.965,.92))
    kit.light('AREA', centre-1.9*right-1.1*forward+.55*UP, centre,
              k=6, size=.36, size_y=1.8, color=(1.,.72,.47))

    hall = bpy.data.objects.get('hawker')
    depth = eye.depth(centre)
    if hall:
        at = lambda p: np.asarray(hall.matrix_world @ Vector(p))
        for x in (-.52, .03, .51):
            kit.light('AREA', at((x,-.32,.33)), at((x,-.20,.05)), k=.41,
                      size=.28, size_y=.12, color=(1.,.44,.13))
        depth_hall = eye.depth(at((0.,0.,0.)))
    else:
        depth_hall = depth*1.92
    for i, (d, amount) in enumerate(((depth+.63,.135),(depth_hall+.22,.46))):
        m, q = surface('Suspended water %d' % i)
        P = q('NewGeometry', out='Position')
        h = q('SeparateXYZ', None, P, out='Z')
        wind = q('CombineXYZ', None, 0., 0., 0.)
        slides.extend(((wind.node.inputs[0], 0., -.042), (wind.node.inputs[2], 0., .24)))
        bands = fog_noise(q, point(q, P, (4.,4.,.55), wind))
        fine = fog_noise(q, point(q, P, (38.,38.,1.4), wind), 2.)
        turb = q('Math', 'MULTIPLY_ADD', bands,.62, q('Math','MULTIPLY',fine,.38))
        weight = q('MapRange', None, turb, .27,.74,amount*.60,amount*1.24)
        edge = q('MapRange', None, h, .25, .48, 0., 1., interpolation_type='SMOOTHSTEP')
        lift = q('MapRange',None,h,.32*d,.61*d,1.,.08,interpolation_type='SMOOTHSTEP')
        weight = q('Math','MULTIPLY',weight,lift)
        veil(m, q, q('Math','MULTIPLY',edge,weight), (.50,.60,.635,1.))
        eye.sheet('Sheet rain %d' % i, d, 0., d*1.2+1., m)

    for i, d in enumerate((depth-.55, depth+.26, depth+.68)):
        m, q = surface('Broken spray %d' % i)
        P = q('NewGeometry', out='Position')
        h = q('SeparateXYZ', None, P, out='Z')
        offset = q('CombineXYZ', None, 0., 0., 0.)
        slides.extend(((offset.node.inputs[0], 0., -.65), (offset.node.inputs[2], 0., -1.8)))
        curl = fog_noise(q, point(q, P, (7.,7.,19.), offset))
        wisp = q('MapRange', None, curl,.27,.72,0.,(.14,.275,.27)[i])
        foot = centre[2] - (.07 if i == 0 else .018)
        fade = q('MapRange', None, h, foot, foot+.126, 1., 0., interpolation_type='SMOOTHSTEP')
        veil(m, q, q('Math', 'MULTIPLY', fade, wisp), (.59,.70,.76,1.))
        eye.sheet('Spray %d' % i, d, foot-.10, foot+.15, m)


def materials(centre, slides):
    """Wet front follows the weave. Keep leather, cloth and glazed ceramic
    distinct. Only the market lamps come up, never every window in town."""
    for m in bpy.data.materials:
        if not m.node_tree: continue
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'),None)
        if bsdf is None: continue
        I = bsdf.inputs
        name = m.name.split('.')[0]
        q = wire(m)
        if name == 'Bag | denim':
            p = q('NewGeometry', out='Position')
            h = q('SeparateXYZ', None, p, out='Z')
            field = fog_noise(q, q('VectorMath', 'MULTIPLY', p, (19.,19.,8.)), 5.)
            front = q('Math', 'MULTIPLY_ADD', field, .24, h)
            threshold = q('Value')
            slides.append((threshold, -centre[2]-.52-.12, .24))
            wet = q('MapRange', None, q('Math','ADD',front,threshold), -.14,.09,.06,1.,
                    interpolation_type='SMOOTHSTEP')
            dye = q('MixRGB', None, wet, source(I['Base Color']), (.35,.50,.64,1.), blend_type='MULTIPLY')
            connect(m,I['Base Color'],dye)
            for socket, lo, hi in (('Roughness',.77,.43), ('Sheen Weight',.13,.025),
                                   ('Coat Weight',0.,.23)):
                connect(m,I[socket],q('MapRange',None,wet,0.,1.,lo,hi))
            I['Coat Roughness'].default_value = .24
        elif name in ('Bag | saddle','Bag | russet webbing'):
            connect(m,I['Base Color'],scale(q, source(I['Base Color']), .75))
            I['Coat Weight'].default_value = .68 if name.endswith('saddle') else .36
            I['Coat Roughness'].default_value = .14 if name.endswith('saddle') else .27
        elif name.startswith('hawker-'):
            if name in ('hawker-tube','hawker-countertube','hawker-warm'):
                connect(m,I['Emission Color'], (1.,.51,.17,1.))
                connect(m,I['Emission Strength'], 8. if name=='hawker-tube' else 12.)
            elif name.startswith('hawker-lit'):
                connect(m,I['Emission Strength'],1.25)
            elif name.startswith(('hawker-roof','hawker-floor')):
                I['Coat Weight'].default_value = .94
                I['Coat Roughness'].default_value = .12
        elif name.startswith('enamel-'):
            connect(m,I['Base Color'],scale(q,source(I['Base Color']),.75))
            # The animated water above it supplies the sharp reflection.
            I['Coat Weight'].default_value = .10
            I['Specular IOR Level'].default_value = .16
        elif name in ('skin-tile','Piece | porcelain enamel'):
            I['Coat Weight'].default_value = 1.
            connect(m, I['Base Color'],q('VectorMath','MULTIPLY',source(I['Base Color']),(.68,.77,.81)))
            I['Coat Roughness'].default_value = .065
    track = bpy.data.objects.get('track')
    if track:
        m = track.data.materials[0].copy()
        track.data.materials[0] = m
        I = m.node_tree.nodes['Principled BSDF'].inputs
        connect(m,I['Base Color'],scale(wire(m), source(I['Base Color']), .57))
        I['Coat Weight'].default_value = .76
        I['Coat Roughness'].default_value = .16


class Eye:
    def __init__(self, camera, res):
        self.pos = np.asarray(camera.matrix_world.translation)
        self.right = np.asarray(camera.matrix_world.to_3x3().col[0])
        self.forward = np.cross(UP, self.right)
        self.width = camera.data.sensor_width/camera.data.lens * res[0]/max(res)
        self.inv = np.asarray(camera.matrix_world.inverted())
        self.gate = np.array(res)/max(res)*camera.data.sensor_width/camera.data.lens

    def depth(self, p):
        return (p-self.pos) @ self.forward

    def project(self, points):
        p = place(points,self.inv)
        return .5 + p[...,:2]/-p[...,2:] / self.gate * (1.,-1.)

    def sheet(self, name, d, z0, z1, mat):
        c = self.pos + self.forward*d
        p = np.array([c+self.right*(x*d*self.width) for x in (-.8,.8,.8,-.8)])
        p[:,2] = (z0,z0,z1,z1)
        return geometry(name, p, np.array([[0,1,2,3]]), mat, camera=True)


class Piece:
    """One triangle index for rain from above, beads from the viewer and
    trickles leaving the bottom of the piping. Ignore raised sewing thread."""
    def __init__(self, root, eye):
        self.centre = np.array(root.matrix_world.translation)
        dg = bpy.context.evaluated_depsgraph_get()
        self.parts = {}
        self.surfaces = {}
        verts, faces, names = [], [], []
        n = 0
        for ob in root.children_recursive:
            if ob.type != 'MESH' or ob.hide_render or ob.name.startswith('Thread'): continue
            obj = ob.evaluated_get(dg)
            me = obj.data
            v = place(coords(me),obj.matrix_world)
            self.parts[ob.name.split('.')[0]] = v
            me.calc_loop_triangles()
            idx = np.empty((len(me.loop_triangles),3),'i')
            me.loop_triangles.foreach_get('vertices',idx.ravel())
            self.surfaces[ob.name.split('.')[0]] = v[idx]
            faces.append(n+idx)
            verts.append(v)
            names.extend([ob.name]*len(idx))
            n += len(v)
        self.bvh = BVHTree.FromPolygons(np.vstack(verts),np.vstack(faces),all_triangles=True)
        self.names = names
        self.eye = eye
        self.points = np.vstack(verts)
        self.hi = self.points.max(0)
        self.lo = self.points.min(0)

    def pick(self, p):
        v = Vector(p-self.eye.pos)
        hit, normal, face, d = self.bvh.ray_cast(Vector(self.eye.pos), v.normalized())
        if hit is None: return None
        return np.array(hit), np.array(normal), self.names[face]

    def bead_sites(self, rng):
        """Sample the real slopes facing us. Avoid back-facing strap faces
        across the hollow of the loop and keep the stitched edge readable."""
        P, R, N = [], [], []
        for name, vertices in self.parts.items():
            if not name.startswith(('Loop','Strap','Yoke','Bag • gussets','Flap • piping','Flap • denim')): continue
            cloth = name.startswith(('Bag • gussets','Flap • denim'))
            # A strap has most of its vertices in the tiny stitches near
            # the buckle. Sample by *area* to include the blank leather.
            count = 86 if cloth else 34
            trig = self.surfaces[name]
            area = np.linalg.norm(np.cross(trig[:,1]-trig[:,0],trig[:,2]-trig[:,0]),axis=1)
            ids = rng.choice(len(area),size=count*9,p=area/area.sum())
            weights = rng.dirichlet((1.,1.,1.),len(ids))
            for v in np.einsum('ni,nij->nj',weights,trig[ids]):
                p = self.pick(v)
                if p is None or np.linalg.norm(p[0]-v)>.003: continue
                pt, n, _ = p
                if n[2]<-.45: continue
                sz = (.00145+.0057*rng.random()**2)*(.64 if cloth else 1.)
                if P and np.min(np.linalg.norm(P-pt,axis=1)-R)<sz*1.25: continue
                P.append(pt)
                N.append(n)
                R.append(sz)
                count -= 1
                if count == 0: break
        return np.array(P), np.array(R),np.array(N)

    def spouts(self):
        """Two distinct contacts on the visible end of the flap. At the
        throat the drop catches on the gusset. At the low turn it runs on
        to the next seam. Use a vertex on the visible side of each turn."""
        v = self.parts['Flap • piping']
        uv = self.eye.project(v)
        # The binding is continuous, from one shoulder round to the other.
        # Choose the visible lower corner and the low point at the shoulder.
        side = 1 if uv[0,0] > uv[-1,0] else -1
        v = v[::side]
        uv = uv[::side]
        k = np.argmax(uv[:len(v)//2,0])
        turn = np.argmax(uv[:k+1,1])
        head = v[:len(v)//14]
        yield head[np.argmin(head[:,2])]
        local = v[max(0,turn-40):turn+40]
        yield local[np.argmin(local[:,2])]


class Ground:
    """Water levels on the raised enamel, the brass, the rounded step
    and the paving beneath. Read tile centres and dimensions from the set."""
    def __init__(self, piece):
        tiles = [o for o in bpy.context.scene.objects if o.name.startswith('tile.')
                 and o.type == 'MESH' and not o.hide_render]
        tile = min(tiles, key=lambda o: (o.location-Vector(piece.centre)).length)
        self.tile = tile
        self.M = np.asarray(tile.matrix_world)
        self.inv = np.linalg.inv(self.M)
        self.half = np.array(tile.dimensions[:2])*.5
        self.top = tile.location.z+tile.dimensions.z
        self.pave = tile.location.z+.015
        self.near = [o for o in tiles if (o.location-tile.location).length<2.1]
        self.axis = self.M[:3,0]
        self.across = self.M[:3,1]
        self.mid = self.M[:3,3]
        self.bag = piece

    def xy(self, p):
        return place(p,self.inv)[...,:2]

    def world(self, x, y, z):
        return self.mid + self.axis*x + self.across*y + UP*(z-self.mid[2])

    def levels(self, P):
        hit = np.full(len(P), 'grass', dtype='U6')
        z = np.full(len(P), self.mid[2]-.003)
        for tile in self.near:
            uv = place(P,tile.matrix_world.inverted())[:,:2]
            x,y = np.abs(uv).T
            # Bed below the rim. Keep spatter off the vertical riser.
            base = (x<self.half[0]*1.14)&(y<.445)
            z[base] = self.pave+.001
            hit[base] = 'step'
            d = np.abs(uv)-self.half
            body = np.linalg.norm(np.maximum(d+.09,0.),axis=1)<.09
            edge = d.max(axis=1)
            z[body] = self.top-.012
            z[body&(edge<-.045)] = self.top-.004
            z[body&(edge<-.0575)] = self.top+.001
            hit[body] = 'other'
            if tile == self.tile:
                hit[body&(edge<-.061)] = 'tile'
        return z, hit

    def land(self, P):
        z, hit = self.levels(P)
        b = self.bag
        inside = ((P[:,:2]>=b.lo[:2])&(P[:,:2]<=b.hi[:2])).all(1)
        for i in np.flatnonzero(inside):
            p, _, face, _ = b.bvh.ray_cast(Vector((*P[i,:2],b.hi[2]+.04)), DOWN)
            if p is not None and p.z>z[i]:
                z[i] = p.z
                hit[i] = 'brass' if b.names[face].startswith('Base') else 'cloth'
        P[:,2] = z
        return hit


def water(eye):
    """Water beads have thickness. Reserve a straight-through component
    for the subpixel spray, where tracing both interfaces sparkles."""
    m, q = surface('Caught water')
    glass = q('BsdfGlass',None,(.972,.994,1.,1.),.055,1.333)
    # Silver sky through the far side of the drop. Small, bright
    # sources have to survive the denoiser at a two-pixel radius.
    normal = q('NewGeometry',out='Normal')
    source = unit(-.48*eye.right-.24*eye.forward+.85*UP)
    facing = q('VectorMath','DOT_PRODUCT',normal,tuple(source),out='Value')
    flash = q('MapRange',None,facing,.85,.98,0.,.79,interpolation_type='SMOOTHSTEP')
    rim = q('Math','MULTIPLY',q('Fresnel',None,1.33),.21)
    glint = q('Emission',None,(.78,.93,1.,1.),q('Math','ADD',rim,flash))
    clear = q('MixShader', None, .19, glass, q('BsdfTransparent'))
    # Light from the sky only once, even through the inner wall of a cup.
    once = q('MixShader', None, q('LightPath',out='Is Camera Ray'), clear,
             q('AddShader',None,glint,clear))
    output(m, once)
    puddle, q = surface('Flooded glaze')
    reflection = q('BsdfAnisotropic',None,(.93,.98,1.,1.),.050)
    f = q('Fresnel', None, 1.333)
    output(puddle, q('MixShader',None,f,q('BsdfTransparent'),reflection))
    return m, puddle


def grid_indices(h, w, wrap=False):
    a = np.arange(w*(h-1)).reshape(h-1,w)
    b = np.roll(a,-1,axis=1)
    return np.stack((a,b,b+w,a+w),-1)[:,:w if wrap else w-1].reshape(-1,4)


def repeat_indices(n, step, faces):
    return (np.arange(n)[:,None,None]*step+faces).reshape(-1,faces.shape[-1])


class Beads:
    """A batch of round or stretched droplets. Fixed vertex ordering."""
    def __init__(self, name, count, mat, n=8):
        ring = np.arange(n)*tau/n
        theta = np.linspace(-pi/2+.012,pi/2-.012,n//2+2)[:,None]
        self.unit = np.stack(np.broadcast_arrays(np.cos(theta)*np.cos(ring),
                             np.cos(theta)*np.sin(ring),np.sin(theta)), -1).reshape(-1,3)
        self.count = count
        faces = repeat_indices(count,len(self.unit),grid_indices(len(theta),n,True))
        self.p = np.zeros((count,len(self.unit),3),'f')
        self.me = geometry(name, self.p, faces, mat)

    def put(self, centres, radii, stretch=None):
        k = len(centres)
        assert k<=self.count
        self.p[k:] = 0
        if k:
            self.p[:k] = np.asarray(centres)[:,None,:] + self.unit[None]*np.asarray(radii)[:,None,None]
            if stretch is not None:
                self.p[:k,:,2] += self.unit[:,2]*np.asarray(stretch)[:,None]
        change(self.me, self.p)


class Clinging(Beads):
    """On the steep faces individual beads load, slip downhill and stop.
    Project each short path back to the original cloth/leather, stopping
    at the first crease or edge. Keep the meniscus flat on the fabric."""
    def __init__(self, piece, mat, rng):
        P,R,N = piece.bead_sites(rng)
        super().__init__('Straps and binding',len(R),mat,10)
        # Give only a fraction enough mass to overcome surface tension.
        gen = np.random.default_rng(1865)
        self.when = gen.uniform(-.4,1.66,len(R))
        self.speed = gen.uniform(1.2,3.5,len(R))
        self.r = R
        self.knots = 18
        self.pth = np.repeat(P[:,None],self.knots,axis=1)
        self.normal = np.repeat(N[:,None],self.knots,axis=1)
        self.mobile = (R>.003)&(np.abs(N[:,2])<.83)&(gen.random(len(R))<.52)
        for i in np.flatnonzero(self.mobile):
            v,n = P[i],N[i]
            d = gen.uniform(.0013,.0041)
            for k in range(1,self.knots):
                tangent = n*n[2]-UP
                pt,m,_,_ = piece.bvh.find_nearest(Vector(v+d*tangent),d*.8)
                if pt is None or np.dot(m,n)<.71 or pt.z>v[2]: break
                v,n = np.asarray(pt),np.asarray(m)
                self.pth[i,k:] = v
                self.normal[i,k:] = n
        self.j = np.arange(len(R))

    def draw(self, s):
        u = ss(0.,1.,(s-self.when)*self.speed)*self.mobile
        t = (self.knots-1.001)*u
        k = t.astype('i')
        f = (t-k)[:,None]
        def read(path):
            return (1-f)*path[self.j,k]+f*path[self.j,k+1]
        n = read(self.normal)
        v = read(self.pth)
        r = self.r*(.94+.09*np.sin(4.*s+self.j))
        r *= 1.-.24*self.mobile*(1.-np.sin(u*pi))
        shape = self.unit[None]-(self.unit@n.T).T[...,None]*n[:,None]*.31
        shape[:,:,2] *= 1.10+.37*np.sin(u[:,None]*pi)
        self.p[:] = (v+.18*r[:,None]*n)[:,None]+r[:,None,None]*shape
        change(self.me,self.p)


class Events:
    """Use impact time as the clock for each trajectory. Seed even the
    off-screen run-in, so there are already rings and spray at frame -4."""
    def __init__(self, S, eye, field, rng):
        extent = eye.depth(field.bag.centre)
        lo, hi = -(HANDLE/FPS+.48), (S.cfg['beats']*BEAT+HANDLE)/FPS+1.04
        # Constant flux per square metre of the board. Smaller fast droplets
        # are more numerous in the back than the big near-lens streaks.
        d0, d1 = .44, extent+3.4
        # Resolve a greater fraction of the fine rain in the near field.
        # Farther back the curtain accounts for the unresolved fraction.
        def band(a,b,rate):
            n = int(rate*(hi-lo)*(b*b-a*a)*eye.width*.64)
            return np.sqrt(rng.uniform(a*a,b*b,n))
        depth = np.concatenate((band(d0,extent-.38,820),band(extent-.38,extent+.7,268),
                                band(extent+.7,d1,320)))
        n = len(depth)
        x = depth*eye.width*rng.uniform(-.64,.64,n)
        p = eye.pos + depth[:,None]*eye.forward + x[:,None]*eye.right
        self.time = rng.uniform(lo,hi,n)
        self.strength = .31+.85*rng.random(n)**1.70
        self.speed = 4.75+2.3*self.strength+rng.uniform(-.7,.7,n)
        self.drift = rng.uniform(-.016,.022,n)
        self.seed = rng.uniform(0,tau,n)
        self.hit = field.land(p)
        self.p, self.depth = p, depth
        self.impact = (depth < extent+1.28) & (depth>extent-.92)
        # Two larger, distinct notes on the open left of the tile. The
        # bottom of the flap is quiet between them.
        self.extra = []
        for frame,x,y in [(12,-.29,-.17),(63,-.185,-.242)]:
            self.extra.append((frame/60,field.world(x,y,field.top+.001),'tile',1.30))
        self.eye, self.field = eye, field

    def append(self, t, p, kind, size):
        self.extra.append((t,p,kind,size))

    def finish(self):
        tm,p,kind,size = zip(*self.extra)
        self.p = np.vstack((self.p,p))
        self.time = np.r_[self.time,tm]
        self.hit = np.concatenate((self.hit,kind))
        self.strength = np.r_[self.strength,size]
        self.depth = np.r_[self.depth,self.eye.depth(np.asarray(p))]
        self.speed = np.r_[self.speed,7.8,7.5,np.zeros(len(tm)-2)]
        self.drift = np.r_[self.drift,np.zeros(len(tm))]
        self.impact = np.r_[self.impact,np.ones(len(tm),bool)]
        self.seed = np.r_[self.seed,np.arange(len(tm))*1.78]


class Falling:
    """Short time integral of a refracting drop. The two sides taper to
    nothing. Give the leading meniscus more of the sky than the wake.
    Cycles still supplies the real depth of field, occlusion and perspective."""
    def __init__(self, events):
        self.e = e = events
        self.ids = np.flatnonzero(e.speed>0.)
        # At most the trajectories crossing the viewing cone concurrently
        # are resident. The remainder are just times and landing positions.
        i = self.ids
        entry = e.time[i]+.007-(e.depth[i]*.66+1.2)/e.speed[i]
        n = 1+int((np.arange(1,len(i)+1)-np.searchsorted(np.sort(e.time[i]+.007),
                                                         np.sort(entry))).max())
        self.p = np.zeros((n,6,3,3),'f')
        mat, q = surface('Shutter')
        v = q('Attribute', out='Fac', attribute_name='coverage')
        tint = q('Attribute', out='Fac', attribute_name='scatter')
        veil(mat,q,v,scale(q,(.89,.97,1.),tint))
        faces = repeat_indices(n,18,grid_indices(6,3))
        self.me = geometry('Shower',self.p,faces,mat,camera=True,smooth=False)
        self.mask = self.me.attributes.new('coverage','FLOAT','POINT')
        self.cover = np.zeros(self.p.shape[:-1],'f')
        self.tint = self.me.attributes.new('scatter','FLOAT','POINT')
        # Adding another attribute can invalidate the first RNA pointer.
        self.mask = self.me.attributes['coverage']
        self.along = np.array((0.,.045,.16,.63,.91,1.))[None,:,None,None]
        self.width = (np.array((.48,1.,1.,.90,.69,.32))[:,None]*np.array((-1.,0.,1.)))[...,None]
        self.opacity = np.array((.0,1.,.84,.72,.41,0.))[:,None]*np.array((.0,1.,.0))

    def draw(self, s):
        e, i = self.e, self.ids
        dt = e.time[i]-s
        # A fixed shutter interval, clipped at the precise first contact.
        zhi = (dt+.007)*e.speed[i]
        active = np.flatnonzero((zhi>0)&(zhi<e.depth[i]*.66+1.2))
        j = i[active]
        z0 = np.maximum(0., (dt[active]-.007)*e.speed[j])
        dz = zhi[active]-z0
        v = UP+e.drift[j,None]*e.eye.right
        w = e.strength[j]
        # A distribution of shutter widths, a few bright, broad slivers
        # among thinner streaks. The bright ones are never all in phase.
        r = (.00162*w+.00072+.00024*e.depth[j])*(.97+.23*np.sin(4.1*e.seed[j]))
        k = len(j)
        self.p[k:] = 0
        self.p[:k] = (e.p[j,None,None,:]+v[:,None,None,:]*
                      (z0[:,None,None,None]+dz[:,None,None,None]*self.along)
                      +e.eye.right*r[:,None,None,None]*self.width)
        amount = (.13+.16*w)*(.90+.23*np.cos(e.seed[j]*3))*ss(.001,.043,dz)
        tint = np.where(e.seed[j]<1.42, .27, 1.12+.34*np.sin(e.seed[j]*12.))
        self.cover[k:] = 0.
        self.cover[:k] = tint[:,None,None]
        self.tint.data.foreach_set('value',self.cover.ravel())
        self.cover[k:] = 0.
        self.cover[:k] = self.opacity*amount[:,None,None]
        self.mask.data.foreach_set('value',self.cover.ravel())
        change(self.me,self.p)


class Pool:
    """A sheet with a pinned, rounded contact line. Both successive
    wave fronts alter what is reflected. No drawn circles or dark decals."""
    def __init__(self, events, mat, paving=False):
        self.e = events
        f = events.field
        self.pave = paving
        if paving:
            half = np.array((f.half[0]*1.45,.039))
            offset = np.array((.0,-f.half[1]-.034))
            z = f.pave+.0012
        else:
            half = f.half-.061
            offset = np.zeros(2)
            z = f.top+.00115
        self.x,self.y = (np.linspace(-a,a,int(2*a/.0025)+1,dtype='f')+d
                          for a,d in zip(half,offset))
        x,y = np.meshgrid(self.x,self.y)
        p = f.mid+f.axis*x[...,None]+f.across*y[...,None]
        self.p = p.astype('f')
        self.z = z
        # The meniscus stays above the enamel and pulls back on the bevel.
        r = .043 if not paving else .013
        dx = np.abs(x-offset[0])-half[0]+r
        dy = np.abs(y-offset[1])-half[1]+r
        edge = r-np.hypot(np.maximum(dx,0.),np.maximum(dy,0.))
        if paving: edge += .004*np.cos(x*59)+.001*np.sin(x*151)
        self.edge = ss(-.001,.007,edge)
        self.rise = .0004*np.cos(x*82-y*38)*np.sin(x*14+y*8)
        faces = grid_indices(*x.shape)
        faces = faces[edge.ravel()[faces].mean(1)>0.]
        self.me = geometry('Shallow paving' if paving else 'Enamel pool',p,faces,mat)
        uv = f.xy(events.p)
        self.indices = np.flatnonzero((events.hit==('step' if paving else 'tile'))&
                                      (np.abs(uv-offset)<half+.07).all(1))
        self.sites = uv

    def draw(self,s):
        e,i = self.e,self.indices
        z = self.rise.copy()
        for j in i[(e.time[i]<=s)&(e.time[i]>s-.41)]:
            t = s-e.time[j]
            x,y = self.sites[j]
            R = .48*t+.008
            # Work on each disc only. The slower trailing trough breaks up
            # as the new drops arrive and the fronts cross one another.
            a,b = self.x.searchsorted((x-R-.018,x+R+.018))
            c,d = self.y.searchsorted((y-R-.018,y+R+.018))
            r = np.hypot(self.x[None,a:b]-x,self.y[c:d,None]-y)
            u = (r-R)/(.0045+.011*t)
            # The big drops generate longer-lived waves. Fine spatter
            # disturbs the surface briefly, then the glaze shows through.
            amp = .00225*e.strength[j]**2*np.exp(-6.3*t)*ss(.41,.28,t)
            z[c:d,a:b] += amp*(np.exp(-u*u) - .60*np.exp(-.58*(u+1.44)**2)
                                + .34*np.exp(-.68*(u+3.1)**2))
        self.p[...,2] = self.z + self.edge*np.maximum(z,-.001)-.0014*(1.-self.edge)
        change(self.me,self.p)


class Splashes:
    """The spreading rim of the little cup first rises, then folds back.
    Ejecta fan out from its tips, and fall under gravity. On cloth only
    broken spray rebounds. The phase and size belong to the incoming drop."""
    def __init__(self,e,mat):
        self.e = e
        self.hard = np.isin(e.hit, ('tile','brass','other','step'))
        self.sites = np.flatnonzero(e.impact)
        self.chips = 6
        self.tips = np.arange(36)*tau/36
        # Cross sections run up the outside, roll over the lip and return
        # inside the cup. The fourth section rounds the crest.
        self.cups = np.zeros((96,7,len(self.tips),3),'f')
        self.me = geometry('Crowns', self.cups,repeat_indices(len(self.cups),
                           7*len(self.tips),grid_indices(7,len(self.tips),True)),mat)
        self.spray = Beads('Broken drops', 2048,mat,n=6)

    def draw(self,s):
        e,ids = self.e,self.sites
        age = s-e.time[ids]
        j = ids[(age>=0.)&(age<.179)]
        t = s-e.time[j]
        h = self.hard[j]
        amplitude = np.where(h,1.,np.where(e.hit[j]=='cloth',.49,.60))*e.strength[j]
        cup = h & (t<.074) & (amplitude>.52)
        i = j[cup]
        self.cups.fill(0.)
        if len(i):
            age = (s-e.time[i])[:,None]/.074
            phase = e.seed[i,None]
            angle = self.tips[None,:]+phase
            spokes = 4+np.floor(phase*.77)
            irregular = 1.02*np.sin(3*angle+phase)+.52*np.sin(5*angle+phase)
            a = (1.+np.cos(spokes*(angle-phase)+irregular))**2*.25
            high = (np.sin(age*pi)**.88)*e.strength[i,None]**1.2
            height = high*(.008+a*(.013+.009*np.sin(phase+angle*7.)))
            height *= .78+.32*np.sin(2*angle+1.48*phase)
            r = (.007+.022*np.sqrt(age))*e.strength[i,None]**.75
            r = r*(1.+.05*np.sin(angle*3.+phase)+.063*a)
            # All normals face out of the water and both ends meet the film.
            for level,(w,z) in enumerate(((1.,-.08),(.83,.28),(1.02,.83),(1.04,1.),
                                          (.95,.91),(.72,.31),(.48,-.08))):
                layer = self.cups[:len(i),level]
                layer[:,:,0] = e.p[i,0,None]+w*r*np.cos(angle)
                layer[:,:,1] = e.p[i,1,None]+w*r*np.sin(angle)
                layer[:,:,2] = e.p[i,2,None]+z*height
        change(self.me,self.cups)
        # The thinner jets release later. Their tips do not all detach.
        phase = e.seed[j,None]
        k = np.arange(self.chips)
        u = np.sin(phase*27+k*31.92)*.5+.5
        v = np.sin(phase*84+k*7.69)*.5+.5
        a = phase+k*(tau/self.chips)+.24*(v-.5)
        dt = t[:,None]-.011-u*.016
        speed = np.sqrt(amplitude[:,None])
        z = (.006+.010*u)*amplitude[:,None]+(.5+.92*v)*speed*dt-10.5*dt**2
        r = .012*amplitude[:,None]+(.22+.56*u)*speed*dt
        size = (.0013+.0033*u**2)*amplitude[:,None]**.72
        ok = (dt>=0)&(z>0)&(u<.57+amplitude[:,None]*.38)
        p = e.p[j,None,:]+np.stack((r*np.cos(a),r*np.sin(a),z),axis=-1)
        self.spray.put(p[ok],size[ok],np.abs(.75*speed-21.*dt)[ok]*.0019)


def unit(v):
    return v/np.maximum(1.e-7,np.linalg.norm(v,axis=-1,keepdims=True))


class Threads:
    """Uneven rivulets following shallow creases and the rounded edge.
    A pulse of water changes both the local radius and the meniscus."""
    def __init__(self, events, mat):
        e = self.e = events
        b, f = e.field.bag, e.field
        self.paths, self.drops = [], []
        # A hanging drop by the piping. The visible right turn catches
        # on the denim, not on the floor. Continue down the exposed panel.
        neck, corner = b.spouts()
        corner = corner + e.eye.right*.002
        self.drip(corner,.0105,(-13,19,58,94),0.,'cloth')
        self.channel(neck, .0039, .205, 0.)
        self.channel(corner, .0027, .148, .46)
        # Drops gather at the bottom of the empty loop.
        v = b.parts['Strap • right']
        tip = v[np.argmin(v[:,2])]
        self.drip(tip,.0076,(-4,32,76,102),f.top+.001,'tile')
        # Water following the tile profile down to its bullnose. Short
        # interrupted strands and one that feeds the lower pool steadily.
        for i,(x,r) in enumerate(((-.233,.0051),(-.188,.0021),(.117,.0033),(.334,.0029))):
            y = -f.half[1]
            profile = [(y+a,f.top-z) for a,z in
                       ((.097,-.001),(.066,-.001),(.056,.001),(.047,.003),(.04,.007),
                        (.034,.011),(.018,.011),(.011,.013),(.004,.018),(.000,.024),
                        (-.002,.031),(-.003,.045 if i else .069))]
            self.path(np.array([f.world(x+np.sin(j*.57+i)*.002,a,z) for j,(a,z) in enumerate(profile)]),r,i+2.)
            p = self.paths[-1][0][-1]
            frames = range(-13+i*3,111, (8,24,15,21)[i])
            self.drip(p,min(.0071,r*1.74),frames,f.pave+.001,'step')
        self.leaves()
        self.tears = Beads('Pendulous drops',len(self.drops)*3,mat,12)
        self.count = 54
        self.angles = np.arange(10)*tau/10
        self.wires = np.empty((len(self.paths),self.count,10,3),'f')
        self.mesh = geometry('Runoff', np.zeros_like(self.wires),repeat_indices(len(self.paths),
                             self.count*10,grid_indices(self.count,10,True)),mat)
        self.bases = []
        for points,r,k in self.paths:
            t = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
            a = np.linspace(0.,t[-1],self.count)
            p = np.stack([np.interp(a,t,x) for x in points.T],axis=1)
            tangent = unit(np.gradient(p,axis=0))
            N = unit(np.cross(tangent,f.axis))
            B = np.cross(tangent,N)
            radial = (np.cos(self.angles)[:,None]*N[:,None,:]+np.sin(self.angles)[:,None]*B[:,None,:])
            self.bases.append((p,radial,a,r,k))

    def path(self, P, radius, phase):
        self.paths.append((P,radius,phase))

    def channel(self, start, radius, length, phase):
        b = self.e.field.bag
        n = unit((start-b.centre)*(1.,1.,0.))
        path = [start]
        for z in np.linspace(start[2]-.003,start[2]-length,66):
            p = start + .095*n + .0025*np.sin(64*z)*self.e.eye.right
            p[2] = z
            hit, normal, idx, _ = b.bvh.ray_cast(Vector(p),Vector(-n),.18)
            if hit is None or not b.names[idx].startswith('Bag'): continue
            pt = np.asarray(hit)+np.asarray(normal)*radius*.14
            if np.linalg.norm(pt-path[-1])>.038: break
            path.append(pt)
        if len(path)>2:
            self.path(np.array(path),radius,phase)

    def leaves(self):
        """On real leaf tips only, from the garden planted by film.make."""
        eye, f = self.e.eye, self.e.field
        chosen = []
        for o in bpy.context.scene.objects:
            if o.type!='MESH' or o.hide_render or not o.name.startswith('meadow.'): continue
            if not any(m and m.name.startswith(('plant-broad','plant-fresh','plant-rain','plant-palm'))
                       for m in o.data.materials): continue
            if not (1.1 < eye.depth(np.array(o.location)) < eye.depth(f.mid)+1.5): continue
            if len(o.data.vertices)>90000: continue
            p = place(coords(o.data),o.matrix_world)
            uv = eye.project(p)
            ok = (uv[:,0]>.02)&(uv[:,0]<.985)&(uv[:,1]>.40)&(uv[:,1]<.935)
            p = p[ok&(p[:,2]>f.mid[2]+.027)]
            if not len(p): continue
            # An outside edge, with some open air beneath it.
            pt = p[np.argmax(.65*p[:,2]-eye.depth(p))]
            if any(np.linalg.norm(pt-a)<.085 for a in chosen): continue
            chosen.append(pt)
            self.drip(pt,.0046,range(-16+len(chosen)*4,110,30+len(chosen)),f.mid[2],'grass')
            if len(chosen)>=7: break

    def drip(self, p, r, frames, level, kind):
        if kind=='cloth':
            hit, _, _, _ = self.e.field.bag.bvh.ray_cast(Vector(p-UP*.004),DOWN)
            if hit is None: return
            level = hit.z
        # The neck thins, the main mass leaves at release, then one
        # satellite drop. The impact calendar includes the exact flight.
        g = 14.
        z = p[2]-level-1.55*r
        if z<=0.: return
        flight = (sqrt(.09+2*g*z)-.3)/g
        times = np.array(list(frames))/60.
        self.drops.append((p,r,times,flight))
        for t in times:
            self.e.append(t+flight,np.array([p[0],p[1],level]),kind,min(1.2,r*131))

    def draw(self,s):
        centres, radii, stretch = [], [], []
        for p,r,times,flight in self.drops:
            i = times.searchsorted(s,side='right')
            a = s-times[i-1] if i else 99.
            until = times[i]-s if i<len(times) else 99.
            v = ss(.33,0.,until)
            size = r*(.26+.74*v)
            centres.append(p-UP*(size*(.28+1.27*v**5)))
            radii.append(size)
            stretch.append(size*.57*v**3)
            if a<flight:
                centres.append(p-UP*(1.55*r+.30*a+7*a*a))
                radii.append(r*.88)
                stretch.append(.46*r+.002)
            if .015<a<flight+.015:
                centres.append(p-UP*(.30*r+.16*(a-.015)+7.*(a-.015)**2))
                radii.append(r*.36)
                stretch.append(r*.15)
        self.tears.put(centres,radii,stretch)
        for i,(p,radial,a,r,phase) in enumerate(self.bases):
            velocity = .30+.044*phase
            u = (a-s*velocity)*124+phase
            pulse = (.78+.21*np.sin(u)+.08*np.sin(1.9*u))
            if phase<1.:
                pulse *= .64+.56*ss(.02,.9,np.cos(u*.29))
                pulse += 1.18*np.exp(-((np.mod(u+11.,22.)-11.)/.98)**2)
                pulse *= ss(a[-1],.66*a[-1],a)
            self.wires[i] = p[:,None]+(r*pulse)[:,None,None]*radial
        change(self.mesh,self.wires)


class Grass:
    """Use the lawn's own seven-vertex blades. Bend only the nearest tufts
    in short, damped responses at the times of actual impacts on them."""
    def __init__(self,e):
        self.events = e
        self.tufts = []
        for m in bpy.data.materials:
            if not m.node_tree or not m.name.startswith(('lawn-blade','plant-','meadow-slab')): continue
            b = next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if not b: continue
            b.inputs['Coat Weight'].default_value = .24 if m.name.startswith('lawn') else .57
            b.inputs['Coat Roughness'].default_value = .21
            if m.name.startswith('lawn-blade'):
                color = b.inputs['Base Color']
                connect(m,color,wire(m)('VectorMath','MULTIPLY',source(color),(.51,.63,.69)))
                for n in m.node_tree.nodes:
                    if n.type=='BSDF_TRANSLUCENT':
                        connect(m,n.inputs[0],scale(wire(m),source(n.inputs[0]),.58))
        ob = bpy.data.objects.get('lawn.blades')
        if not ob: return
        self.me = ob.data
        self.base = coords(self.me)
        self.points = self.base.copy()
        # Follow the first continuous run of blade pairs. The clover and
        # flowers that follow them are built from a different topology.
        start = np.empty(len(self.me.polygons),'i')
        self.me.polygons.foreach_get('loop_start',start)
        n = min(np.count_nonzero(np.diff(start)==4)//2, len(self.base)//7)
        indices = np.empty(len(self.me.loops),'i')
        self.me.loops.foreach_get('vertex_index',indices)
        ends = np.flatnonzero(indices[2:8*n:8]!=7*np.arange(n)+3)
        if len(ends): n = ends[0]
        if not n: return
        blades = self.base[:7*n].reshape(-1,7,3)
        tops = blades[:,6]
        f = e.field
        keep = ((np.abs(tops[:,0]-f.mid[0])<1.2)&(np.abs(tops[:,1]-f.mid[1])<1.05)
                &(tops[:,2]>blades[:,0,2]+.005))
        ids = np.flatnonzero(keep)
        order = ids[np.argsort(tops[ids,0])]
        X = tops[order,0]
        for j in np.flatnonzero((e.hit=='grass')&e.impact):
            x,y = e.p[j,:2]
            i,k = X.searchsorted((x-.042,x+.042))
            g = order[i:k]
            d = np.linalg.norm(tops[g,:2]-[x,y],axis=1)
            select = d<.042
            if not select.any(): continue
            g = g[select]
            e.p[j,2] = tops[g[np.argmin(d[select])],2]
            delta = (tops[g]-blades[g,0])*np.array([.27,.27,-.55])
            delta *= (e.strength[j]*ss(.042,0.,d[select]))[:,None]
            self.tufts.append((j,g[:,None]*7+np.arange(7),delta[:,None]*np.array([0.,0.,.12,.12,.53,.53,1.])[:,None]))

    def draw(self,s):
        if not self.tufts: return
        self.points[:] = self.base
        for j,i,d in self.tufts:
            u = s-self.events.time[j]
            if 0.<u<.32:
                self.points[i] += d*(np.sin(34*u)*np.exp(-13*u))
        change(self.me,self.points)


def add(S, flat):
    """Reuse the full stage and plant shot 33’s garden, without its flock.
    Pass light=None, blur=0 because the shutter is in the trajectories."""
    import film
    import meadow
    started = perf_counter()
    flat(0.)
    bpy.context.view_layer.update()
    meadow.GARDENS[S.cfg['n']] = meadow.GARDENS['33']
    film.finish('day', reflect=False)
    eye = Eye(S.C,S.cfg['res'])
    piece = Piece(flat.piece,eye)
    ground = Ground(piece)
    slides = []
    materials(piece.centre,slides)
    # Build the spray after meadow/lawn so the lawn survey cannot mistake
    # water sheets for paving, and the runoff can find real leaves.
    batch = []
    build = perf_counter()-started

    def exposure(t):
        tick = perf_counter()
        if not batch:
            rng = np.random.default_rng(350405)
            if hasattr(S,'garden_view') and not bpy.data.objects.get('pave.street'):
                import lawn, paving
                g = bpy.data.objects['ground']
                paving.district('33',lawn.land(g),S.garden_view[0],g)
            atmosphere(eye,piece.centre,slides)
            liquid, glaze = water(eye)
            beads = Clinging(piece, liquid, rng)
            events = Events(S,eye,ground,rng)
            stream = Threads(events,liquid)
            events.finish()
            grass = Grass(events)
            batch.extend([grass,stream,beads,Falling(events),Pool(events,glaze),
                          Pool(events,glaze,True),Splashes(events,liquid)])
            print('RAIN build %.3fs, %d beads, %d grass contacts, %d spouts' %
                  (build+perf_counter()-tick,beads.count,len(grass.tufts),len(stream.drops)),flush=True)
            tick = perf_counter()
        seconds = t*T
        for socket,initial,speed in slides:
            socket.default_value = initial+speed*seconds
        for item in batch:
            item.draw(seconds)
        print('RAIN frame %d update %.3fs'%(round(t*BEAT),perf_counter()-tick),flush=True)

    S.live(exposure)
    return flat
