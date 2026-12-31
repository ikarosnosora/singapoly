"""Light under the water of the board.

Bake on the render machine with $SIM_PYTHON fx/lagoon.py bake.
The renderer reads one frame (two RGB maps) and never imports CuPy.
The cache is periodic in both coordinates and in time. Units are board
units, seconds and linear radiance. Pixels are centred, y increases north.
"""
import math
import os
from pathlib import Path
import time
import numpy as np

ROOT = Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'lagoon'))
CACHE = ROOT / 'rays1'
N, LENGTH, PERIOD = 768, 6.4, 180
FOCUS = (.32, .65, 1.12, 1.92)


def spectrum(xp, n):
    """Three wind/cross-swell bands. Specify RMS slope per band. Quantise
    frequencies, never phases, so passing through frame zero is continuous."""
    kx = xp.fft.fftfreq(n, LENGTH/n).astype('f')[None, :] * math.tau
    ky = kx.T
    k = xp.maximum(xp.hypot(kx, ky), .1)
    rng = np.random.default_rng(37291)
    a = xp.zeros((n, n), 'complex64')
    for wavelength, spread, axis, wind, slope in (
            (.85, .45, .94, .78, .045),
            (.248, .40, 1.95, .49, .072),
            (.093, .29, 1.32, .37, .045)):
        angle = (kx * math.cos(axis) + ky * math.sin(axis)) / k
        w = xp.exp(-.5 * (xp.log(k * (wavelength / math.tau)) / spread)**2)
        # k^-2 transforms log radial density to spectral power per lattice site.
        w *= (1 - wind + 2 * wind * angle**2) * (1 + .69 * angle) / (k*k)
        w[0, 0] = 0
        phase = xp.asarray(rng.standard_normal((n, n, 2), dtype='f').view('complex64')[..., 0])
        a += phase * xp.sqrt(w / xp.sum(w)) * (slope * n * n) / k
    omega = xp.sqrt(1.62*k + .000026*k**3)
    turns = xp.rint(omega * (PERIOD / (30 * math.tau)))
    def frame(i):
        wave = (a * xp.exp(-1j * (math.tau*i/PERIOD) * turns)).astype('complex64')
        return [xp.fft.ifft2(wave * (-1j * v)).real.astype('f') for v in (kx, ky)]
    return frame


# A stratified sheet of rays. Trace Snell refraction of the wave perturbation
# about the mean ray. Reapply the mean ray and obliquity at the receiving point
# in the shader, so even continuously changing sun positions need no rebake.
# Gather all wavelengths into irradiance (the dispersion is very slight).
TRACE = r"""
extern "C" __global__ void trace(const float *nx, const float *ny, float *bed) {
    int id = blockIdx.x*blockDim.x + threadIdx.x;
    if (id >= N*N*SS*SS) return;
    int sx = id%(SS*N), sy = id/(SS*N);
    int i = sx/SS, j = sy/SS;
    float a = float(sx%SS+.5f)/SS, b = float(sy%SS+.5f)/SS;
    int p = i+N*j, q = (i+1)%N+N*j, r = i+N*((j+1)%N), s = (i+1)%N+N*((j+1)%N);
    float x = (1-b)*((1-a)*nx[p]+a*nx[q]) + b*((1-a)*nx[r]+a*nx[s]);
    float y = (1-b)*((1-a)*ny[p]+a*ny[q]) + b*((1-a)*ny[r]+a*ny[s]);
    float c = rsqrtf(1.f+x*x+y*y);
    float eta = 1.f/(1.333f + .004f*((sx+2*sy)%3-1));
    float k = (eta*c - sqrtf(1.f-eta*eta*(1.f-c*c)))*c;
    float travel = (N/L)*k/(eta-k);
    const float depth[4] = {DEPTHS};
    #pragma unroll
    for(int m=0; m<4; ++m) {
        float u = i+a + depth[m]*travel*x;
        float v = j+b + depth[m]*travel*y;
        int l = __float2int_rd(u), t = __float2int_rd(v);
        float h = u-l, g = v-t;
        int left = (l+N)%N, right = (left+1)%N;
        int below = (t+N)%N, above = (below+1)%N;
        float *dest = bed+N*N*m;
        atomicAdd(dest+N*below+left,(1-h)*(1-g));
        atomicAdd(dest+N*below+right,h*(1-g));
        atomicAdd(dest+N*above+left,(1-h)*g);
        atomicAdd(dest+N*above+right,h*g);
    }
}
"""


def bake():
    import cupy as cp
    from cupyx.scipy.ndimage import gaussian_filter
    cp.get_default_memory_pool().set_limit(size=1 << 30)
    cache = CACHE.with_name(CACHE.name + '.building-' + str(os.getpid()))
    cache.mkdir(parents=True)
    ss = 8
    kernel = cp.RawKernel(f'#define SS {ss}\n#define N {N}\n#define L {LENGTH}f\n'
                          '#define DEPTHS ' + ','.join(f'{d}f' for d in FOCUS) + '\n' + TRACE, 'trace')
    waves = spectrum(cp, N)
    start = time.monotonic()
    last = None
    for i in range(PERIOD):
        nx, ny = waves(i)
        irradiance = cp.zeros((4, N, N), 'f')
        kernel(((N*N*ss*ss+255)//256,), (256,), (nx, ny, irradiance))
        irradiance /= ss*ss
        # Finite solar disc plus reconstruction filter. Wider penumbra at depth.
        values = [nx*1.63+.5, ny*1.63+.5]
        for field, sigma in zip(irradiance, (.52, .72, 1.05, 1.72)):
            b = gaussian_filter(field, sigma, mode='wrap')
            values.append(cp.sqrt(b)*.38)
        packed = cp.stack(values).reshape(2, 3, N, N).transpose(0, 2, 3, 1)
        a = cp.rint(cp.clip(packed, 0, 1)*255).astype('u1').get()
        np.save(cache / f'{i:03}.npy', a)
        if i == 0:
            first = a
            print('SLOPES', float(nx.std()), float(ny.std()), 'FLUX', irradiance.mean((1,2)).get())
            print('PERCENTILES', np.percentile(a, (1, 10, 50, 90, 99, 99.9), axis=(1,2)))
        if i == 1:
            diff = np.abs(a.astype('f')-last).mean()
        last = a
        if i % 30 == 0:
            print(i, 'seconds', round(time.monotonic()-start, 3), 'MB', cp.get_default_memory_pool().total_bytes()//10**6, flush=True)
    seam = np.abs(first.astype('f')-last).mean()
    print('loop MAE', seam, 'regular MAE', diff, 'rays', PERIOD*N*N*ss*ss)
    assert abs(seam/diff-1) < .10
    cache.rename(CACHE)
    print('READY', CACHE, time.monotonic()-start)


class Map:
    """Cycles persistent data keys generated textures by image ID. Reuse
    the array, give each exposure a fresh ID and release the previous one."""
    def __init__(self, name):
        self.name = name
        self.nodes = []
        self.current = None

    def bind(self, node):
        self.nodes.append(node)
        node.image = self.current

    def upload(self, values, packed=False):
        import bpy
        h,w = values.shape[:2]
        tex = bpy.data.images.new('Lagoon • '+self.name,w,h,float_buffer=True,is_data=True,alpha=packed)
        if packed: tex.alpha_mode = 'CHANNEL_PACKED'
        tex.use_half_precision = True
        tex.pixels.foreach_set(values.ravel())
        tex.update()
        for node in self.nodes: node.image = tex
        self.current = tex


class Atlas:
    """Update a fixed pair of images. No growing list of Image datablocks."""
    def __init__(self):
        self.basin = None
        self.maps = [Map(label) for label in ('normal + shoal', 'shoal to strait')]
        self.buf = np.ones((N, N, 4), 'f')
        self.current = None

    def frame(self, f):
        i = f % PERIOD
        if self.current == i: return
        k = int(i)
        data = np.load(CACHE / f'{k:03}.npy')
        if i > k:      # in slow motion the sea goes on between two of its pictures
            data = data*(1.-i+k) + np.load(CACHE / f'{(k+1) % PERIOD:03}.npy')*(i-k)
        for im, rgb in zip(self.maps, data):
            np.multiply(rgb, 1/255., out=self.buf[:,:,:3])
            im.upload(self.buf)
        self.current = i


class Flotilla:
    """The boats have shadow visibility off in changi.dry and life.
    Rasterise their waterplanes once per exposure, then trace back from
    the bed to this mask along the refracted solar ray. Narrow penumbra."""
    def __init__(self):
        import bpy, cv2
        self.hulls = []
        for obj in bpy.context.scene.objects:
            if obj.type != 'MESH' or not obj.name.lower().startswith(
                    ('sailboat', 'tug', 'container-ship', 'river launch', 'buoy', 'bumboat')):
                continue
            if not len(obj.data.vertices): continue
            co = np.empty((len(obj.data.vertices), 3), 'f')
            obj.data.vertices.foreach_get('co', co.ravel())
            z = co[:,2]
            outline = co[z < z.min() + .34*(z.max()-z.min()), :2]
            if len(outline) < 3: continue
            hull = cv2.convexHull(np.ascontiguousarray(outline)).reshape(-1, 2)
            # The fabric lets some sunlight through. A sparse set of
            # points on the actual sails suffices to project their outline.
            sail = co[z > .135][::5] if obj.name.startswith('sailboat') else None
            self.hulls.append((obj, hull, sail))
        self.floats = None
        island = bpy.data.objects.get('sentosa')
        if island and island.instance_collection:
            group = island.instance_collection.objects.get('swim-buoys')
            if group and len(group.data.vertices):
                pts = np.empty((len(group.data.vertices),3),'f')
                group.data.vertices.foreach_get('co',pts.ravel())
                M = np.asarray(island.matrix_world @ group.matrix_local)
                xy = pts @ M[:2,:3].T + M[:2,3]
                # The buoy chain occupies only a metre. The green channel
                # uses a second, tighter crop so each bead has its own shadow.
                self.floats = (xy.min(axis=0)+xy.max(axis=0))*.5
                dots = np.rint((xy-self.floats)*640+(639.5,767.5)).astype('i')
                self.beads = dots[(dots[:,0]>=0)&(dots[:,0]<1280)&
                                  (dots[:,1]>=0)&(dots[:,1]<1536)]
        self.tex = None
        if self.hulls or self.floats is not None:
            self.tex = Map('waterlines')
            self.buf = np.ones((1536, 1280, 4), 'f')
            self.mask = np.zeros((1536, 1280), 'u1')

            if self.floats is not None:
                self.mask[self.beads[:,1],self.beads[:,0]] = 255
                self.buf[:,:,1] = cv2.GaussianBlur(self.mask,(15,15),2.15)/255.

    def update(self, light):
        if not self.tex: return
        import cv2
        self.mask.fill(0)
        for obj, hull, sail in self.hulls:
            if obj.hide_render or abs(obj.matrix_world.translation.z) > .5: continue
            M = np.asarray(obj.matrix_world)
            if sail is not None and len(sail)>2:
                high = sail @ M[:3,:3].T + M[:3,3]
                shade = high[:,:2] - high[:,2:3]*light.slope
                points = np.rint((shade*32 + (639.5,767.5))*16).astype('i')
                cv2.fillConvexPoly(self.mask,cv2.convexHull(points),95,lineType=cv2.LINE_AA,shift=4)
            xy = hull @ M[:2,:2].T + M[:2,3]
            poly = np.rint((xy*32 + (639.5,767.5))*16).astype('i')
            cv2.fillConvexPoly(self.mask, poly, 255, lineType=cv2.LINE_AA, shift=4)
        self.buf[:,:,0] = cv2.GaussianBlur(self.mask,(9,9),.89)/255.
        self.tex.upload(self.buf)


class Light:
    """Uniforms sampled after the shot's own sunrise, lamps and camera.
    Read the evaluated lamp: the hour can change even during a single shot."""
    def __init__(self, hour, sunk=None):
        self.sunk = sunk
        import bpy
        self.hour = hour
        self.sun = next((o for o in bpy.context.scene.objects if o.type=='LIGHT' and o.data.type=='SUN'), None)
        self.params = []

    def socket(self, q, key, rgb=False):
        # RGB sockets clamp negative components, losing half the compass.
        socket = q('CombineXYZ' if key in ('incident','ray') else 'RGB' if rgb else 'Value')
        socket.node.label = 'Lagoon • '+key
        self.params.append((key, socket))
        return socket

    def update(self, frame):
        import bpy
        sun = self.sun
        sky = bpy.data.node_groups.get('Night')
        night = (sky.nodes['Night'].outputs[0].default_value if sky and sky.nodes.get('Night')
                 else float(self.hour in ('night', 'late')))
        if sun:
            x,y,z = sun.matrix_world.to_3x3().col[2].normalized()
            energy = sun.data.energy
            lamp = tuple(sun.data.color)
        else:
            x,y,z,energy,lamp = -.6,-.48,.64,3.,(1.,.9,.8)
        # Snell's law for air to seawater. In the crosswind direction a
        # sloping normal deflects oblique light by (1 - cos_i/(n*cos_t)).
        self.slope = np.array((x,y))/max(.13,z)
        c = math.sqrt(1.333**2 - x*x - y*y)
        gain = (1-max(0,z)/c)/(1-1/1.333)
        # In the dark opening of the lap the window circuit can be off
        # even though the moon is already up. Keep the two independent.
        moon = (lamp[2]-lamp[0]-.17)/.39
        near = max(0.,min(1.,max(moon,(night-.42)/.58)))
        day = 1-near*near*(3-2*near)
        clear = max(0.,min(1., energy/2.75))
        noon = min(1.,energy*max(.0,z)/1.55)
        # At a low sun the white bank still has the skylight, but
        # the shaft of direct light has a smaller cross-section.
        strength = day*(.51+.24*clear+.25*noon)
        params = dict(lap=frame*.123, incident=(x,y,z,1.), ray=(x/c,y/c,0.,1.),
                      focus=gain, sun=day*clear*(.48+.52*noon), calm=.65+.35*day,
                      glint=day*clear, colour=(*lamp,1.),
                      light=(strength+.009, strength+.025, strength+.084*(1-day),1.),
                      direct=.26*day/max(1.,energy/3.0))
        if self.sunk is not None:
            # The eye-level duck has a hand-lit FLIP surface. Respect it
            # until land is clear and the camera starts looking down.
            pitch = bpy.context.scene.camera.matrix_world.col[2].z
            a = max(0., min(1., (pitch-.066)/.345)) * max(0., 1.-self.sunk.value)
            params['rise'] = a*a*(3.-2.*a)
        for key, sock in self.params:
            if key in ('incident','ray'):
                for component, value in zip(sock.node.inputs, params[key]):
                    component.default_value = value
            else:
                sock.default_value = params[key]


# One fixed chart for the whole board. Spans the stretched edge of the tray
# too: an islet at y=-7 must be free to trail a bar well beyond y=-8.5.
SPAN = (40, 30)


def shelf(ground):
    """RGBA = optical depth, grass cover, signed wash distance, sand grain.
    Construct once, in world XY, independently of the shot's ocean topology.
    No per-ray search for a shoreline or per-frame rebuild of the sand."""
    import bpy, cv2, island, layout
    from lawn import land, ss
    ppm = 40
    w,h = (s*ppm for s in SPAN)
    grid = land(ground)
    x = (np.arange(w,dtype='f')+.5-w/2)/ppm
    y = (np.arange(h,dtype='f')+.5-h/2)/ppm
    u,v = np.meshgrid((x-grid.x0)/grid.dx,(y-grid.y0)/grid.dy)
    shore = cv2.remap(-grid.f['shore'],u,v,cv2.INTER_LINEAR,borderValue=10.)
    sea = (shore>0).astype('uint8')
    # Sentosa has a separate thin shell and is absent from 'shore'.
    a,b,_,k = layout.PLACE['sentosa']
    for outline in island.SHELL if bpy.data.objects.get('sentosa') else ():
        pts = np.array(layout.spline(outline,12))*k+(a,b)
        cv2.fillPoly(sea,[np.rint(pts*ppm+(w/2-.5,h/2-.5)).astype('i')],0)
    d = cv2.distanceTransform(sea,cv2.DIST_L2,0)/ppm
    d -= cv2.distanceTransform(1-sea,cv2.DIST_L2,0)/ppm
    d = cv2.GaussianBlur(d,(0,0),1.25)
    # Keep the subpixel contact from the original grid, even on small keys.
    d += ss(.29,.08,abs(shore))*(shore-d)
    rng = np.random.default_rng(701)
    def field(size):
        samples = rng.standard_normal((round(SPAN[1]/size),round(SPAN[0]/size)),dtype='f')
        return cv2.resize(samples,(w,h),interpolation=cv2.INTER_CUBIC)
    current = field(2.05)
    drift = field(.83)
    grain = .62*field(.32)+.30*field(.14)+.15*field(.064)
    # Independent contours: the inner beach, a ledge of limestone and
    # the darker channels scoured across its outer edge.
    width = np.clip(.84+.55*current+.22*drift,.22,2.0)
    dist = d+.09*grain*ss(.02,.47,d)
    lip = ss(.05,.84,dist/width)
    ledge = ss(.61,1.19,dist/(.53+.48*width)+.19*drift)
    cut = ss(1.04,1.93,dist-.45*current+.34*field(1.37)+.17*grain)
    depth = .255+.035*drift+.26*lip+.37*ledge+.43*cut
    depth += .105*ss(1.7,3.7,dist+.46*drift)+.028*grain
    # Scour close to the rocks in narrow sections. Keep the pale sand
    # only where there is a ledge wide enough to hold it.
    depth += .46*ss(.83,.22,width)*ss(.02,.51,d)*(1-ss(.5,1.8,d))

    # The tide sweeps around headlands. A bent spindle with a long tail,
    # defined by its two ends, half width and signed bow in board units.
    def banks(strokes):
        mask = np.zeros_like(d)
        for x0,y0,x1,y1,r,bow in strokes:
            extra = abs(bow)+2*r
            i,j = x.searchsorted([min(x0,x1)-extra,max(x0,x1)+extra])
            m,n = y.searchsorted([min(y0,y1)-extra,max(y0,y1)+extra])
            dx,dy = x1-x0,y1-y0
            length = math.hypot(dx,dy)
            X,Y = x[None,i:j]-x0, y[m:n,None]-y0
            t = np.clip((X*dx+Y*dy)/length**2,0.,1.)
            side = (Y*dx-X*dy)/length - bow*4*t*(1-t)
            side += r*(.24*drift[m:n,i:j]+.17*grain[m:n,i:j])
            width = r*(.18+3.8*t*(1-t))*(1.45-.93*t)
            value = ss(1.5,.08,abs(side)/width)*ss(0.,.17,t)*ss(1.,.73,t)
            area = mask[m:n,i:j]
            np.maximum(area,value,out=area)
        return mask
    bars = banks([
        (-11.5,-2.3,-10.3,-6.9,.55,.48), (-10.7,-6.2,-7.1,-6.8,.39,-.43),
        (-8.0,-3.4,-6.9,-7.2,.46,.46), (-6.5,-7.1,-2.3,-8.4,.54,-.36),
        (-3.3,-4.2,-1.45,-7.8,.45,-.22), (3.45,-4.88,5.98,-7.58,.54,.24),
        (5.6,-6.8,8.42,-8.1,.43,-.26), (8.42,-4.15,11.58,-6.58,.52,-.31),
        (10.7,-5.89,13.55,-5.2,.37,-.34), (10.2,.38,12.7,-2.55,.48,-.48),
        (-11.05,2.92,-13.43,5.58,.64,.32), (-8.3,6.1,-4.6,8.36,.58,.42),
        (.65,6.25,2.82,7.83,.35,.16), (7.35,5.47,12.24,7.03,.59,.54)])
    depth -= bars*np.maximum(depth-(.26+.045*grain),0.)*.96
    grass = banks([
        (-12.65,2.39,-11.75,4.42,.28,.23), (-9.98,-4.47,-7.65,-5.48,.35,.36),
        (-5.8,-7.6,-2.6,-8.1,.32,-.25), (2.68,-6.5,4.92,-5.9,.28,-.18),
        (6.2,-6.67,9.38,-5.16,.39,.11), (11.3,-2.2,11.4,.42,.28,.31),
        (-5.2,7.45,-2.25,7.14,.36,-.22), (4.56,7.18,7.8,6.76,.36,.35)])
    grass *= ss(-.58,.45,grain+.38*field(.11))*ss(.13,.41,d)
    chart = Map('shelf')
    # Use the same fine sand for the broken wash and ripple phase. This
    # saves a procedural noise evaluation on both surface and bottom.
    detail = np.clip(.5+.14*field(.215)+.057*field(.092)+.035*field(.048),.02,.98)
    chart.upload(np.stack((np.maximum(depth,.21),grass,1.-d/8,detail),axis=2),packed=True)
    return chart


class Water:
    """One graph vocabulary for surface and bed, including one common
    coordinate system. Warp the photon footprints and normals together."""
    def __init__(self, material, atlas, light):
        from lawn import wire
        self.tree = material.node_tree
        self.q = q = wire(material)
        self.link = self.tree.links.new
        self.out = next(n for n in self.tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        self.p = q('NewGeometry',out='Position')
        self.eye = q('NewGeometry',out='Incoming')
        self.z = self.xyz(self.p)[2]
        self.distance = q('CameraData', out='View Distance')
        self.material = material
        self.atlas = atlas
        self.light = light

    def v(self, op, *args): return self.q('VectorMath', op, *args)
    def m(self, op, *args): return self.q('Math', op, *args)
    def mul(self, x, y): return self.m('MULTIPLY',x,y)
    def mad(self, x,y,z): return self.m('MULTIPLY_ADD',x,y,z)
    def add(self, x, y): return self.m('ADD',x,y)
    def scale(self,x,y): return self.v('SCALE',x,y)
    def ramp(self, x,a,b,u=0.,v=1.):
        return self.q('MapRange',None,x,a,b,u,v,interpolation_type='SMOOTHSTEP')
    def xyz(self, v): return self.q('SeparateXYZ',None,v).node.outputs
    def attr(self, name): return self.q('Attribute',attribute_name=name,out='Fac')
    def uniform(self, name, rgb=False): return self.light.socket(self.q,name,rgb)
    def mix(self,w,a,b): return self.q('Mix',None,w,a,b,data_type='FLOAT')
    def rgb(self,w,a,b): return self.q('Mix',None,w,a,b,data_type='RGBA')

    def uv(self, p):
        # Smooth current around sandbars. Its gradient is small compared
        # with wave slopes. No cross-fade or double images at tile borders.
        xy = self.v('MULTIPLY', p, (1.,1.,0.))
        flow = self.q('TexNoise',None,xy,out='Color')
        flow.node.inputs['Scale'].default_value = .31
        flow.node.inputs['Detail'].default_value = 1.4
        return self.scale(self.v('ADD',xy,self.scale(flow,.84)), 1/LENGTH)

    def sample(self, index, uv):
        t = self.q('TexImage',None,uv)
        self.atlas.maps[index].bind(t.node)
        return self.xyz(t)

    def chart(self):
        uv = self.v('ADD',(.5,.5,0.),self.v('MULTIPLY',self.p,(1/SPAN[0],1/SPAN[1],0.)))
        tex = self.q('TexImage',None,uv,extension='CLIP')
        self.atlas.chart.bind(tex.node)
        depth,grass,shore = self.xyz(tex)
        return depth,grass,self.mad(shore,-8.,8.),tex.node.outputs['Alpha']

    def surface(self):
        q = self.q
        glass = next(n for n in self.tree.nodes if n.type=='BSDF_PRINCIPLED'
                     and n.inputs['Transmission Weight'].default_value > .9)
        old = [l.to_socket for l in glass.outputs[0].links]
        rise = self.uniform('rise') if self.light.sunk is not None else None
        for l in list(self.out.inputs['Volume'].links):
            if rise is None:
                self.tree.links.remove(l)
            else:
                density = l.from_node.inputs['Density']
                self.link(self.mad(rise,-density.default_value,density.default_value),density)
        # Preserve the geometry of the wash, bow waves, rafts and the FLIP
        # solve. Only the finer capillary slope comes from the atlas.
        uv = self.uv(self.p)
        nx,ny,_ = self.sample(0,uv)
        long_x,long_y,_ = self.sample(0,self.scale(uv,.31))
        slopes = q('CombineXYZ',None,self.add(nx,-.5),self.add(ny,-.5),0.)
        slopes = self.scale(slopes,self.ramp(self.distance,7,74,.48,.31))
        long = q('CombineXYZ',None,self.add(long_x,-.5),self.add(long_y,-.5),0.)
        slopes = self.v('ADD',slopes,self.scale(long,.22))
        base = q('NewGeometry',out='Normal')
        n = self.v('NORMALIZE',self.v('ADD',base,self.scale(slopes,self.uniform('calm'))))
        if rise is not None:
            old_n = glass.inputs['Normal'].links[0].from_socket
            n = q('Mix',None,rise,old_n,n,data_type='VECTOR')
        self.link(n,glass.inputs['Normal'])
        glass.inputs['Roughness'].default_value = .029
        glass.inputs['IOR'].default_value = 1.333
        # A grazing path sees the real reflected scene. Split off the weak
        # overhead reflection analytically, so a 2% Fresnel event can't turn
        # into a white clump after the 26-sample denoiser.
        cosine = self.q('VectorMath','DOT_PRODUCT',self.eye,n,out='Value')
        face = self.mul(self.ramp(cosine,.39,.78),
                        self.add(1., self.mul(-1.,q('NewGeometry',out='Backfacing'))))
        penumbra = self.attr('float penumbra')
        tide = self.rgb(penumbra,(.98,.995,1.,1.),(.15,.26,.42,1.))
        clear = q('BsdfRefraction',None,tide,.009,1.333,n)
        water = q('MixShader',None,face,glass.outputs[0],clear)
        sun = self.uniform('incident',True)
        half = self.v('NORMALIZE',self.v('ADD',sun,self.eye))
        shine = self.q('VectorMath','DOT_PRODUCT',half,n,out='Value')
        spark = self.ramp(shine,.9991,.99994,0.,3.6)
        cam = q('LightPath',out='Is Camera Ray')
        beam = self.mul(self.mul(cam,self.uniform('glint')),self.ramp(cosine,.11,.42))
        reflected = self.scale(self.uniform('colour',True),self.mul(spark,beam))
        sky = self.scale(self.uniform('light',True),self.mul(face,q('Fresnel',None,1.333,n)))
        sky = self.v('MULTIPLY',sky,(.11,.37,.66))
        # Sky brightness varies toward the sun. The broad reflection is
        # continuous; the brightest tips of the existing raft swells catch it.
        sky_angle = self.mad(self.mul(2.,cosine),self.xyz(n)[2],self.mul(-1.,self.xyz(self.eye)[2]))
        horizon = self.ramp(sky_angle,.39,.98,.022,0.)
        wind = self.add(horizon,self.ramp(shine,.74,.97,0.,.018))
        flash = self.mul(self.attr('float specular'),self.ramp(ny,.36,.71,.02,.72))
        sheen = self.mul(self.add(wind,flash),self.mul(beam,face))
        sky = self.v('ADD',sky,self.scale((.65,.90,1.),sheen))
        sky = self.v('ADD',sky,reflected)
        water = q('AddShader',None,water,q('Emission',None,sky,cam))
        if self.atlas.basin:
            water = self.atlas.basin.surface(self,water,n,face,cam)
        if rise is not None: water = q('MixShader',None,rise,glass.outputs[0],water)
        for target in old: self.link(water,target)
        self.material.cycles.emission_sampling = 'NONE'
        # The launch simulation owns its spray and the rafts own their
        # wakes. Add only the short, broken run-up on the beach. Shots
        # with a separate moving shore cache have their own contact.
        attrs = {n.attribute_name for n in self.tree.nodes if n.type=='ATTRIBUTE'}
        foam = next((n for n in self.tree.nodes if n.type=='MIX_SHADER' and
                     n.inputs[2].links and n.inputs[2].links[0].from_node.type=='BSDF_PRINCIPLED'
                     and n.inputs[2].links[0].from_node != glass),None)
        if foam and 'crest' not in attrs:
            _,_,d,flecks = self.chart()
            x,y,_ = self.xyz(self.p)
            phase = self.mad(x,1.8,self.mad(y,2.6,self.uniform('lap')))
            wave = self.m('SINE',self.mad(flecks,3.8,phase))
            gap = self.mad(self.z,3.125,d)
            gap = self.add(gap,self.mad(wave,.018,-.025))
            cover = self.ramp(self.mad(wave,.078,flecks),.458,.601,0.,.86)
            lace = self.mul(cover,self.ramp(self.m('ABSOLUTE',gap),.004,.029,1.,0.))
            if rise is not None:
                lace = self.mul(lace,self.ramp(self.uniform('rise'),.992,1.))
            if 'aeration' in attrs:
                lace = self.m('MAXIMUM',lace,foam.inputs[0].links[0].from_socket)
            self.link(lace,foam.inputs[0])

    def bed(self, boats):
        q = self.q
        surface = self.out.inputs['Surface']
        dry = surface.links[0].from_socket
        depth = self.m('MAXIMUM',0.,self.mul(-1.,self.z))
        shore = self.mul(-1., self.attr('shore'))
        # Headlands keep their measured distance. A stretched outer rim
        # (island.extend_sea) must recede, even with the old vertex data.
        x,y,_ = self.xyz(self.p)
        rim = self.m('MAXIMUM',self.add(self.m('ABSOLUTE',x),-13.9),
                     self.add(self.m('ABSOLUTE',y),-8.4))
        shore = self.m('MAXIMUM',shore,rim)
        # The model only has room for a unit of relief. Continue its shelf
        # falloff optically in the strait, beyond the last sloping sand.
        offshore = self.ramp(shore,1.55,11.6,0.,1.52)
        bay = self.ramp(self.attr('quay'),.05,-.02)
        # The enclosed basin shelves toward the quay. The lip directly
        # under the granite stays in shade, then the sun reaches the shelf.
        if self.atlas.basin:
            patch = self.atlas.basin.weight(self,bay)
            inset = self.mul(-1.,self.attr('quay'))
            shelf = self.ramp(inset,.11,1.13,.18,1.16)
            offshore = self.mad(patch,self.add(shelf,-.94),offshore)
        extra = self.add(offshore,self.mul(.94,bay))
        direction = self.m('MAXIMUM',.61,self.m('ABSOLUTE',self.xyz(self.eye)[2]))
        through = self.m('DIVIDE',depth,direction)
        path = self.add(self.add(self.mul(.55,depth),self.mul(.45,through)),extra)
        # Use the chart only in open salt water. Keep the original quay,
        # distant azure, and true path of a bed still rising from below.
        target,grass,beach,warp = self.chart()
        bank = self.mul(self.ramp(beach,5.7,3.),self.ramp(self.attr('quay'),.04,.23))
        if self.light.sunk is not None:
            bank = self.mul(bank,self.uniform('rise'))
        path = self.mix(bank,path,self.mad(self.add(through,self.mul(-1.,depth)),.45,target))
        # Beer-Lambert attenuation on the two legs. The limiting colour at
        # infinity is light scattered back by the water column.
        transmit = q('CombineXYZ',None,*[self.m('EXPONENT',self.mul(-k,path)) for k in (6.4,1.14,.91)])
        scatter = self.v('MULTIPLY',self.v('SUBTRACT',(1.,1.,1.),transmit),(.005,.091,.317))
        origin = self.v('ADD', self.p, self.scale(self.uniform('ray',True),depth))
        uv = self.uv(origin)
        # The short wave caustic becomes subpixel from above. A second
        # fixed, longer swell replaces it continuously rather than sliding
        # the texture with the camera. Its normals are also on the surface.
        wide = self.ramp(self.distance,8.,44.)
        large = self.scale(uv,.31)
        short = [self.sample(0,uv)[2], *self.sample(1,uv)]
        long = [self.sample(0,large)[2], *self.sample(1,large)]
        bands = [self.mix(wide,a,b) for a,b in zip(short,long)]
        f = self.mul(depth,self.uniform('focus'))
        lumen = bands[0]
        for lo,hi,b in zip(FOCUS,FOCUS[1:],bands[1:]):
            lumen = self.mix(self.ramp(f,lo,hi),lumen,b)
        flux = self.mad(self.mul(lumen,lumen),1/.38**2,-1.)
        sunlight = self.mul(self.uniform('sun'),self.ramp(depth,.014,.12))
        fade = self.mul(self.ramp(path,.40,1.86,1.,.10), self.ramp(self.distance,9.,54.,1.,self.mad(bank,.10,.32)))
        fade = self.mul(fade,self.mad(bay,-.80,1.))
        if self.atlas.basin:
            fade = self.mix(patch,fade,self.ramp(inset,.13,.92,.60,.28))
        focused = self.mad(flux,self.mul(.51,self.mul(sunlight,fade)),1.)
        if boats.tex:
            st = self.v('ADD',(.5,.5,0),self.v('MULTIPLY',origin,(1/40,1/48,0)))
            mask = self.q('TexImage',None,st,extension='CLIP')
            boats.tex.bind(mask.node)
            shade = self.mul(self.xyz(mask)[0],.76)
            if boats.floats is not None:
                x,y = boats.floats
                st = self.v('ADD',(.5-x/2,.5-y/2.4,0),self.v('MULTIPLY',origin,(.5,1/2.4,0)))
                beads = self.q('TexImage',None,st,extension='CLIP')
                boats.tex.bind(beads.node)
                shade = self.mad(self.xyz(beads)[1],.49,shade)
            focused = self.mul(focused,self.mad(shade,-1.,1.))
        # Sand ripples, parallel to the coast, deformed only in board space.
        phase = self.mad(shore,49.,self.mul(5.,warp))
        relief = self.mul(self.ramp(path,.17,.84,1.,0.),self.ramp(self.distance,4.,22.,1.,0.))
        ripple = self.mad(self.m('SINE',phase),self.mul(.047,relief),1.)
        sand = self.v('MULTIPLY',transmit,(.94,.939,.83))
        # Green light survives the shallows. A few meadows interrupt the
        # sand without extinguishing the moving caustic on their leaves.
        clear = self.mul(bank,self.ramp(path,.96,.29))
        sand = self.v('MULTIPLY',sand,self.rgb(clear,(1.,1.,1.,1.),(.97,1.,.89,1.)))
        sand = self.v('MULTIPLY',sand,self.rgb(grass,(1.,1.,1.,1.),(.23,.545,.46,1.)))
        contact = self.mad(self.attr('reef shade'),-.43,1.)
        if self.atlas.basin:
            contact = self.mul(contact,self.mix(patch,1.,self.ramp(inset,.015,.16,.22,1.)))
        sand = self.scale(sand,self.mul(ripple,contact))
        reflected = self.v('MULTIPLY',self.uniform('light',True),
                         self.v('ADD',scatter,self.scale(sand,self.mad(focused,.85,.15))))
        # The direct component receives the actual sun and shadows of the
        # palms, pylons and buildings. Keep the diffuse sky under the shadows.
        spill = q('LightPath',out='Diffuse Depth')
        flat = q('Emission',None,reflected,self.ramp(spill,0.,1.,1.,.09))
        diffuse = q('BsdfDiffuse',None,self.scale(sand,self.mul(focused,self.uniform('direct'))))
        wet = q('AddShader',None,flat,diffuse)
        under = self.ramp(self.z,.002,-.014)
        if self.light.sunk is not None: under = self.mul(under,self.uniform('rise'))
        mix = q('MixShader',None,under,dry,wet)
        self.material.cycles.emission_sampling = 'NONE'
        self.link(mix,surface)
        def show():
            # title_water.Water installs a temporary painted bottom lazily.
            # Its foam, displacement, spray and penumbra stay on the surface.
            if surface.links[0].from_socket != mix: self.link(mix,surface)
        return show



def sandbar():
    """The thin land mesh of Sentosa ends in a stair-step cut below the
    water. Reveal the luminous bank underneath before the shell ends.
    shore.bind already does this on shots with a moving tide mark."""
    import bpy
    from lawn import wire
    island = bpy.data.objects.get('sentosa')
    if not island or not island.instance_collection: return
    shell = island.instance_collection.objects.get('sentosa-land')
    if not shell or 'wash' in shell.data.attributes: return
    m = shell.data.materials[0]
    q = wire(m)
    z = q('SeparateXYZ',None,q('NewGeometry',out='Position'),out='Z')
    below = q('MapRange',None,z,-.001,-.014,0.,1.,interpolation_type='SMOOTHSTEP')
    output = next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    surface = output.inputs['Surface']
    blend = q('MixShader',None,below,surface.links[0].from_socket,q('BsdfTransparent'))
    m.node_tree.links.new(blend,surface)


def reef(ground, light, atlas):
    """A few small heads of table coral and fans of ribbon grass. Each
    patch is individually placed, outside the shipping lanes. Root them
    in the actual height field, including the gently moving launch bed."""
    import bpy
    from kit import link
    from lawn import wire
    import random
    if ground.is_holdout or ground.hide_render: return None
    me = ground.data
    points = np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',points.ravel())
    rows = np.flatnonzero(np.diff(points[:,1]))
    if not len(rows): return None
    cols = rows[0]+1
    if len(points)%cols: return None
    grid = points.reshape(-1,cols,3)
    def bottom(x,y):
        i,j = grid[0,:,0].searchsorted(x), grid[:,0,1].searchsorted(y)
        if not (0<i<cols and 0<j<len(grid)): return 0.
        a,b = grid[j-1,i-1,:2],grid[j,i,:2]
        u,v = ((x,y)-a)/(b-a)
        heights = grid[j-1:j+1,i-1:i+1,2]
        return (1-v,v) @ heights @ (1-u,u)
    rng = random.Random(775)
    rand = rng.uniform
    P,F,C = [],[],[]
    ambient = np.zeros(grid.shape[:2],'f')
    def ground_contact(x,y,r):
        # Local occlusion of skylight, in the sand's own coordinates.
        # Fixed on the rising bank, and zero outside the planted patches.
        i,j = grid[0,:,0].searchsorted([x-2*r,x+2*r])
        a,b = grid[:,0,1].searchsorted([y-2*r,y+2*r])
        land = grid[a:b,i:j]
        d2 = ((land[:,:,0]-x)**2 + (land[:,:,1]-y)**2)/(r*r)
        area = ambient[a:b,i:j]
        np.maximum(area,np.exp(-d2),out=area)
    def ring(x,y,z,r,tint):
        # A gently fluted rim and a lighter growing edge.
        i = len(P)
        for j in range(14):
            th = math.tau*j/14
            rr = r*(1+.084*math.sin(5*th)+.061*math.cos(3*th))
            P.append((x+rr*math.cos(th),y+rr*math.sin(th)*.86,z+.09*rr*math.cos(6*th)))
            C.append(tint)
        return i
    def plate(x,y,z,r,tint):
        ground_contact(x,y,r*1.17)
        previous = None
        for h,k,b in ((-.6,.22,.48),(.16,.38,.64),(.37,.96,.90),(.51,1.,1.25),(.43,.64,.85),(.41,.05,.66)):
            i = ring(x,y,z+h*r,r*k,[v*b for v in tint])
            if previous is not None:
                for a in range(14):
                    b = (a+1)%14
                    F.append((previous+a,previous+b,i+b,i+a))
            previous = i
        F.append(tuple(range(i,i+14)))
    def tuft(x,y,z):
        ground_contact(x,y,.023)
        for _ in range(11):
            i = len(P)
            angle = rand(-math.pi, math.pi)
            c,s = math.cos(angle),math.sin(angle)
            w,h,b = rand(.002,.005), min(rand(.024,.066),-.76*z), rand(.2,.81)
            for u,width in ((0.,.51),(.31,1.),(.63,.84),(.90,.55),(1.,.025)):
                d = h*b*u**1.75
                for side in (-1,1):
                    P.append((x+c*d-w*s*side*width+.021*u*u,y+s*d+w*c*side*width,z-.008+h*u))
                    C.append((.04+.30*u,.34+.48*u,.20+.36*u))
            for j in range(i,i+8,2): F.append((j,j+1,j+3,j+2))
    for x,y,angle in ((6.80,-6.17,-.3),(8.99,-5.37,.38),(-8.81,-5.08,.43),
                      (11.53,-1.36,1.76),(-3.02,-7.81,.39),(3.36,7.68,.16)):
        for _ in range(4):
            dx = rand(-.15,.15)
            u,v = x+dx*math.cos(angle),y+dx*math.sin(angle)+rand(-.071,.071)
            z = bottom(u,v)
            if -.47 < z < -.105:
                colour = rng.choice(((1.,.61,.41),(.96,.81,.51),(1.,.52,.37)))
                for j in range(5):
                    r = rand(.018,.042)
                    xp,yp = u+rand(-.048,.048),v+rand(-.035,.035)
                    plate(xp,yp,bottom(xp,yp)+.006,r,colour)
        for _ in range(10):
            dx = rand(-.32,.32)
            u,v = x+dx*math.cos(angle), y+dx*math.sin(angle)+rand(-.11,.11)
            z = bottom(u,v)
            if -.42 < z < -.091: tuft(u,v,z)
    if not F: return None
    shade = me.attributes.new('reef shade','FLOAT','POINT')
    shade.data.foreach_set('value',ambient.ravel())
    me = bpy.data.meshes.new('Lagoon • garden')
    me.from_pydata(P,[],F)
    me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    a = me.attributes.new('reef','FLOAT_VECTOR','POINT')
    a.data.foreach_set('vector',np.asarray(C,'f').ravel())
    me.update()
    m = bpy.data.materials.new('Lagoon • coral and grass')
    m.use_nodes = True
    m.cycles.emission_sampling = 'NONE'
    q = wire(m)
    colour = q('Attribute',attribute_name='reef',out='Vector')
    z = q('SeparateXYZ',None,q('NewGeometry',out='Position'),out='Z')
    tint = q('CombineXYZ',None,*[q('Math','EXPONENT',q('Math','MULTIPLY',k,z)) for k in (2.38,1.22,.50)])
    albedo = q('VectorMath','MULTIPLY',colour,tint)
    position = q('NewGeometry',out='Position')
    projected = q('VectorMath','SUBTRACT',position,q('VectorMath','SCALE',light.socket(q,'ray',True),z))
    footprint = q('TexImage',None,q('VectorMath','SCALE',projected,1/LENGTH))
    atlas.maps[0].bind(footprint.node)
    brightness = q('SeparateXYZ',None,footprint,out='Z')
    wash = q('Math','MULTIPLY_ADD',brightness,1.63,.52)
    albedo = q('VectorMath','SCALE',albedo,wash)
    bs = m.node_tree.nodes['Principled BSDF'].inputs
    connect = m.node_tree.links.new
    connect(q('VectorMath','SCALE',albedo,.44),bs['Base Color'])
    connect(q('VectorMath','MULTIPLY',albedo,light.socket(q,'light',True)),bs['Emission Color'])
    bs['Emission Strength'].default_value = .75
    bs['Specular IOR Level'].default_value = .10
    me.materials.append(m)
    return link(bpy.data.objects.new(me.name,me))


def apply(S, hour):
    """Register with S.live after the shot's own ocean and sky passes."""
    import bpy
    from film import BEAT, tick
    if getattr(S,'_lagoon_reference',False): return
    sea = bpy.data.objects.get('water')
    if sea and sea.hide_render: sea = bpy.data.objects.get('sea')
    if not sea or sea.type != 'MESH' or not sea.data.materials: return
    material = sea.data.materials[0]
    if not material or not material.node_tree: return
    nodes = material.node_tree.nodes
    if not any(n.type=='VOLUME_ABSORPTION' for n in nodes): return
    if not any(n.type=='BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value>.9
               for n in nodes): return
    ground = next((o for o in bpy.context.scene.objects if o.type=='MESH'
                   and 'shore' in o.data.attributes and 'quay' in o.data.attributes
                   and o.name != 'sea-bed'),None)
    if not ground: return
    if not CACHE.is_dir():
        print('LAGOON: missing',CACHE,'keeping original water',flush=True)
        return
    started = time.monotonic()
    atlas = Atlas()
    atlas.chart = shelf(ground)
    keys = ground.data.shape_keys
    sunk = keys.key_blocks.get('Sunk') if keys else None
    light = Light(hour,sunk)
    boats = Flotilla()
    if S.cfg['n'] in ('A2','P','F'):
        from fx.marina import Basin
        atlas.basin = Basin(S,boats,Map('quay and wakes'))
    replace = [Water(m,atlas,light).bed(boats) for m in ground.data.materials
               if m and m.name.startswith('ground') and m.node_tree]
    if not replace: return
    surface = Water(material,atlas,light)
    surface.surface()
    from fx import shore; shore.beach(S, ground, surface)
    shoal = getattr(S,'shoal',None)
    if shoal: shoal.bind(surface)
    sandbar()
    garden = reef(ground,light,atlas)
    start = dict(A0=3,A2=9,P=27,A3=33,C=48,D=82,E=102,F=116,H=179,I=192)
    name = S.cfg['n']
    offset = start.get(name,0)
    # The opening hold can change length. P shares its first exposure
    # with the end of A2 and registers that shot in opening_time().
    if name == 'P':
        from film import REG
        offset = start['A2'] + REG.get('A2',{}).get('beats',18)
    print('LAGOON build %.3fs, %d hulls'%(time.monotonic()-started,len(boats.hulls)),flush=True)
    def frame(t):
        clock = getattr(S,'clock',None)      # a take with its own time for the water
        f = shoal.frame if shoal else round((clock(t)+offset)*BEAT*4)/4 if clock else tick(t+offset)
        if garden and sunk is not None:
            garden.location.z = -5.6*sunk.value
        # Never free one image between allocations. Persistent Cycles uses
        # its address as part of the texture key. Reusing the outgoing normal
        # map's address for irradiance in the same sync flashes a bright frame.
        maps = atlas.maps + ([boats.tex] if boats.tex else [])
        if shoal: maps.append(shoal.mask)
        if atlas.basin: maps.append(atlas.basin.tex)
        previous = [m.current for m in maps if m.current]
        atlas.frame(f)
        light.update(f)
        boats.update(light)
        if shoal: shoal.update()
        if atlas.basin: atlas.basin.update(f,t)
        for old in previous:
            if not old.users: bpy.data.images.remove(old)
        if getattr(S,'_title_rafts',None):
            for show in replace: show()
    return frame


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['bake']:
        bake()
