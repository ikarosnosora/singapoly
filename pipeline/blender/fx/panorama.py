"""A world sky for a travelling camera. The atlas is +90 to -7.5 degrees,
left to right from west through north, east, south to west. At 35 mm there
are 1,101 samples across the gate. Bake the heavy part once on the render machine.
"""
import math
import os
from pathlib import Path
import random
import tempfile
import time

if __name__ == "__main__":
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

import bpy
import numpy as np
import kit
import sky
import skies

# Azimuth from +X towards +Y, altitude, diameter, power, RGB, windows.
# Unwrapped: no Euler branch cut, even running D in reverse.
SUN = {
    'late':   (  8, 39,  6, .43,      (.40,.56,1), 1.),
    'night':  (  2, 34,  6, .55*1.05, (.42,.60,1), 1.),
    'dawn':   (-17,  6,  5, 3.,       (1,.62,.38), .45),
    'morning':(-41, 31,  7, 4.8*.93,  (1,.84,.64), 0.),
    'day':    (-99, 43,  7, 4.8*.95,  (1,.87,.68), 0.),
    'rain':   (-128,31, 39, .43,      (.85,.93,1), .10),
    'dusk':   (-161, 8,  8, 3.*1.05,  (1,.62,.38), .45),
}
# The clock continues through the visible joins A3/C, C/D and D/E.
START = dict(A2=-55, P=-37, A3=-31, C=-16, D=18, E=38, F=-24, H=-6, I=-8)
# Per take: beat -> degrees added to the sun of the clear hours, so that it
# never stands behind the lens (that is a flash: shadows hide behind things).
# The low suns of dawn and dusk are in the picture and stay where they are.
# See fx/light_heading.py.
SIDE = {
    'A3': [(0.,60.),(6.,65.),(7.5,95.),(15.,90.)],
    'C': [(0.,90.),(8.,90.),(14.,112.),(34.,112.)],
    'D': [(0.,112.),(20.,112.)],
    'F': [(0.,0.),(29.5,0.),(31.2,-55.),(39.,-45.),(46.,-20.),(49.,-20.)],
}
def aside(take, t):
    keys = SIDE.get(str(take)) or [(0., 0.)]
    if t <= keys[0][0]: return keys[0][1]
    for (lo, a), (hi, b) in zip(keys, keys[1:]):
        if t <= hi:
            p = (t-lo)/(hi-lo)
            return a+(b-a)*p*p*(3-2*p)
    return keys[-1][1]
W = 12288
CACHE = Path(kit.OUT) / 'sky-cache'
ORIGINAL = 'trade04'
VERSION = 'trade06'
RAIN = ('7989AC 9BAAC3 BDCCDE D2DEE6 E5E9ED', '7284A3 A9B8CE D7E4ED F9F6E9')
COOL = {
    'dawn': '668CD5 99B1EB C2B9E2 E8B0CA F0D4C5',
    'dusk': '514C96 8668B0 B579B3 F28D94 FFD0AA',
}
# Six towers plus broken, smaller groups. The altitude of the shelf
# increases with angular size: all are on one condensation plane.
# azimuth, elevation of base, horizontal extent, rise, air, shear.
BANKS = [
    (  22,  9, 31, 20, .038, -.12), (  83,  7, 24, 11, .09, .16),
    ( 146, 11, 36, 23, .025, -.08), (-149,  8, 27, 16, .06, .06),
    ( -81, 10, 30, 22, .036, .14),  ( -39,  7, 22, 13, .12, -.12),
    (   3,3.9, 18,  6, .31, .07),   (  57,  4, 20,  7, .22, .12),
    ( 102,  5, 17,  4, .26, .09),   ( 129,  3, 15,  5, .39, -.09),
    ( 178,  5, 21,  7, .21, -.06),  (-130,3.4, 15,  4, .34, .15),
    (-108,4.6, 17,  6, .27, -.10),  ( -69,  4, 19,  5, .22, .12),
    ( -25,  3, 14,  4, .38, .04),   (  65, 19, 17,4.7, .12, -.12),
]

def field(hour, w):
    """Display-referred, like skies.render. Work in strips to bound RAM."""
    import cv2
    from scipy.interpolate import PchipInterpolator
    h = w * 13 // 48
    az, alt = SUN[hour][:2]
    warm = hour in COOL
    night = hour in ('night', 'late')
    rain = hour == 'rain'
    palette = RAIN if rain else skies.PALETTE[hour]
    def ramp(key):
        stops = [0,4,10,19,31,90] if not rain else [0,6,15,26,43,90]
        return PchipInterpolator(stops,
                skies.colors(' '.join([*key.split()[::-1],key.split()[0]])))
    a = np.empty((h, w, 4), 'f4')
    x = (180-(np.arange(w,dtype='f4')+.5)*360/w)[None,:]
    angle = np.radians(x-az)
    cos_a = np.cos(angle)
    cs, sn = math.cos(math.radians(alt)), math.sin(math.radians(alt))
    weather = np.random.default_rng(774).standard_normal((256,256),dtype='f4')
    def noise(x,y,period=256):
        return cv2.remap(weather[:,:period], x, y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
    for j in range(0,h,96):
        strip = a[j:j+96]
        y = (90-(np.arange(j,j+len(strip),dtype='f4')+.5)*360/w)[:,None]
        e = np.radians(y)
        c = np.cos(e)
        side = .5+.5*c*cos_a
        dist = np.maximum(0, 2*(1-c*cos_a*cs-np.sin(e)*sn))
        v = np.maximum(y,0)
        strip[:,:,:3] = ramp(palette[0])(v)
        strip[:,:,3] = 1
        rgb = strip[:,:,:3]
        def wash(color, strength):
            rgb[:] += (skies.colors(color)-rgb)*strength[...,None]
        if warm:
            rgb[:] += (ramp(COOL[hour])(v)-rgb)*(1-side**2)[...,None]
            wash('FFD1A8' if hour=='dawn' else 'FFBB64',.61*np.exp(-8*dist))
            wash('FFF1BE',.84*np.exp(-64*dist))

        elif night:
            wash('89B5EE',.1*np.exp(-8*dist))
            wash('DB806A' if hour=='night' else '7B556C',
                 (.12+.055*np.cos(np.radians(3*x+60)))*np.exp(-v/3))
        else:
            wash('FFF6DF',(.40 if rain else .27)*np.exp(-6*dist))
        if not night:
            # Noise on the sphere, so both the meridian and pole close.
            u = np.broadcast_to((x+180)/360,dist.shape)
            b = np.broadcast_to(y,dist.shape)
            if rain:
                p = c*np.cos(angle)/(np.sin(e).clip(0)+.22)
                q = c*np.sin(angle)/(np.sin(e).clip(0)+.22)
                f = noise(p*2,q*2)
                q = q+.08*f
                f = .55*f+sum(k*noise(p*i,q*i*1.4) for i,k in
                              [(4,.31),(9,.18),(18,.10),(38,.05),(80,.026)])
                rgb[:] += (.105*f*sky.step(1,16,y))[...,None]
            else:
                vane = (b+1.86*np.sin(4*np.radians(x))+.34*noise(32*u,b*.10,32)
                        +.09*noise(128*u,b*.54,128))
                threads = sum(k*noise(32*i*u, vane*i*.64, min(32*i,256)) for i,k in
                              [(1,.52),(2,.28),(4,.14),(8,.07),(16,.04)])
                wash('FFDAB9' if warm else 'F1F8FF', .084*np.clip(threads-.18,0,1)
                     *sky.step(10,27,y)*sky.step(73,38,y))
        # Below the shelf the reflected sky gives way to distant water.
        sea = dict(day='70C8D9', morning='96D7D7', night='152455', late='101941',
                   rain='88A8B8', dawn='AB9FB6', dusk='C68B83')
        wash(sea[hour], .87*sky.step(-.1,-7,y))
    if night:
        rng = random.Random(879)
        for _ in range(118):
            i = rng.randrange(w)
            j = int((90-math.degrees(math.asin(rng.uniform(.19,.96))))*w/360)
            patch = a[j-7:j+8, (i+np.arange(-7,8))%w, :3]
            dy,dx = np.mgrid[-7:8,-7:8]
            star = np.exp(-((dx*math.sin(math.tau*j/w))**2+dy**2)*rng.uniform(.35,1.1))
            patch += (skies.colors('E3F4FF')-patch)*(rng.uniform(.13,.42)*star[...,None])
            a[j-7:j+8, (i+np.arange(-7,8))%w, :3] = patch
    return np.clip(a,0,1,out=a)

def paint(hour,w,version=VERSION):
    import cv2
    cv2.setNumThreads(4)
    a = field(hour,w)
    h = len(a)
    az, el = SUN[hour][:2]
    warm = hour in COOL
    night = hour in ('night','late')
    rain = hour == 'rain'
    cloud = skies.colors((RAIN if rain else skies.PALETTE[hour])[1])
    def bank(seed, bearing, base, width, rise, fog, lean):
        # Render each volume in its own tangent frame. Only send the
        # relevant rectangle to CUDA. Modular columns include the west seam.
        ang = math.radians(bearing-az)
        e = math.radians(el)
        sun = (math.sin(ang)*math.cos(e),math.sin(e),math.cos(ang)*math.cos(e))
        tint = cloud.copy()
        if night:
            tint *= .79+.21*max(0.,math.cos(ang))
        if warm:
            tint[2:] += (skies.colors('FFB0AC FFDFD5')-tint[2:])*(1-math.cos(ang))*.36
        light = np.array([*sun,*tint.ravel(),warm,night],'f4')
        size = width*w/360
        x = (180-bearing)*w/360
        y = (90-base)*w/360
        left,right = math.floor(x-.78*size),math.ceil(x+.78*size)
        top,bottom = max(0,int(y-(rise/width+.32)*size)),min(h,math.ceil(y+.16*size))
        cols = np.arange(left,right)%w
        part = np.ascontiguousarray(a[top:bottom,cols])
        H,W_ = part.shape[:2]
        cells = list(skies.updrafts(seed,rise/width,0))
        # Two sunlit banks seen end-on. Split the heavy leeward lobes
        # into smaller, staggered plumes inside the tracing window. The
        # new edges get the same extinction and self-shadow as the core.
        shape = hour == 'day' and version != ORIGINAL and bearing in (83, -81)
        if shape and bearing == 83:
            cells[18] = (.508,.214,-.193,.124)
            cells[17] = (.594,.143,-.123,.063)
            cells[16] = (.467,.326,-.130,.064)
        elif shape:
            cells[6] = (.267,.072,.073,.103)
            cells[7] = (.359,.066,-.035,.072)
            cells[18] = (.453,.048,-.098,.047)
            cells[22] = (.508,.031,.065,.026)
        b = np.array([(x-left)/W_,(y-top)/H,size/W_,rise/width,fog,
                      (seed*.618034)%1,lean,0,*(u for cell in cells for u in cell)],'f4')
        err = skies.renderer()(part.ctypes.data,W_,H,1,b.ctypes.data,light.ctypes.data)
        if err: raise RuntimeError(err.decode())
        # Looking down the beam at sunset, almost no self-shadow is
        # visible. Model the skylight contribution by tracing the same
        # density to the zenith. It brings cool rose under the lobes.
        if warm and math.cos(ang)<-.58 and width>15:
            up = np.ascontiguousarray(a[top:bottom,cols])
            rose = skies.colors('665282 A87BA5 F1B4BF FFDBCD')
            ambient = np.array([0,1,0,*rose.ravel(),0,0],'f4')
            err = skies.renderer()(up.ctypes.data,W_,H,1,b.ctypes.data,ambient.ctypes.data)
            if err: raise RuntimeError(err.decode())
            part += (up-part)*(.6*sky.step(.58,1.,-math.cos(ang)))
        # The CUDA kernel stops tracing at |u|=.75, even if the wind
        # has drawn a tendril beyond it. Dissolve the last wisps back
        # into the underlying banks before they hit that rectangle.
        u = (np.arange(left,right,dtype='f4')+.5-x)/size
        v = (y-np.arange(top,bottom,dtype='f4')-.5)/size
        ends = sky.step(.746,.665,np.abs(u))
        caps = sky.step(-.145,-.092,v)*sky.step(rise/width+.295,rise/width+.22,v)
        if shape:
            # Wind-frayed fringe varying with both height and longitude.
            # Keep the hard safety fade too, even on the outward curls.
            rng = np.random.default_rng(seed)
            def gust(n):
                grid = rng.standard_normal((n,n),dtype='f4')
                return cv2.resize(grid,(W_,H),interpolation=cv2.INTER_CUBIC)
            curl = .042*gust(12)+.021*gust(30)+.009*gust(87)
            reach = .73 if bearing == 83 else .56
            ends = ends*sky.step(reach,reach-.24,np.abs(u)+curl)
        feather = caps[:,None]*ends
        old = a[top:bottom,cols]
        a[top:bottom,cols] = old+(part-old)*feather[...,None]
    rng = random.Random(893)
    x = -180.
    while x < 180:
        size = rng.uniform(7,15)
        bank(rng.randrange(9999),x,rng.uniform(.85,1.6),size,
             size*rng.uniform(.09,.19),rng.uniform(.55,.79),rng.uniform(-.14,.14))
        x += size*rng.uniform(.72,1.13)
    def soften(start,r):
        strip = a[start:]
        m = math.ceil(r*4)
        strip[:] = cv2.GaussianBlur(np.pad(strip,((0,0),(m,m),(0,0)),'wrap'),(0,0),r)[:,m:-m]
    soften(int(w*80/360),w/3650)
    for i,(x,y,size,rise,fog,lean) in sorted(enumerate(BANKS),key=lambda item:item[1][1]):
        if rain: fog += .29
        if night: fog += .25
        bank(7201+i*37,x,y,size,rise,fog,lean)
    soften(int(w*42/360),w/(5200 if rain else 15100))
    return a

def publish(a,path):
    """Scene-linear, ZIP half RGB. Only the rename is visible to readers."""
    im = bpy.data.images.new('Develop',W,len(a),float_buffer=True)
    scene = bpy.data.scenes.new('Develop')
    try:
        im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel())
        im.update()
        del a
        cfg = scene.render.image_settings
        cfg.file_format = 'OPEN_EXR'
        cfg.color_mode = 'RGB'
        cfg.color_depth = '16'
        cfg.exr_codec = 'ZIP'
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            name = Path(tmp)/path.name
            im.save_render(str(name),scene=scene)
            if name.stat().st_size < W: raise RuntimeError(f'Empty sky {name}')
            os.replace(name,path)
    finally:
        bpy.data.images.remove(im)
        bpy.data.scenes.remove(scene)


def texture(hour,version=VERSION):
    """The negative is 12K all the way to the zenith. For Cycles pack
    the quiet cap above 37.5 degrees into 256 rows. No resampling in the
    cumulus, the sun or the sea. Save 288 MiB with two active hours."""
    import fcntl
    import cv2
    src = cache(hour,version)
    path = src.with_suffix('.cap.exr')
    if path.is_file(): return path
    with open(str(path)+'.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if path.is_file(): return path
        cv2.setNumThreads(4)
        im = bpy.data.images.load(str(src))
        try:
            data = np.empty((W*13//48,W,4),'f4')
            im.pixels.foreach_get(data.ravel())
        finally:
            bpy.data.images.remove(im)
        cut = W//8
        cap = cv2.resize(data[cut:],(W,W//48),interpolation=cv2.INTER_AREA)
        publish(np.concatenate([data[:cut],cap])[::-1],path)
    return path

def cache(hour,version=VERSION):
    """The EXR contains scene linear RGB. Blender's writer uses half and
    ZIP. The second existence check lets a queue of cold starts share work."""
    import fcntl
    CACHE.mkdir(exist_ok=True,parents=True)
    if hour != 'day': version = ORIGINAL
    path = CACHE / f'{version}-{hour}-{W}.exr'
    if path.is_file(): return path
    with open(str(path)+'.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if path.is_file(): return path
        start = time.monotonic()
        a = paint(hour,W,version)
        for j in range(0,len(a),64):
            block = a[j:j+64,:,:3]
            block[:] = sky.negative(block)
        publish(a,path)
        print('PANORAMA',path.name,round(time.monotonic()-start,2),'s',flush=True)
    return path

if __name__ == '__main__':
    import sys
    for hour in sys.argv[1:]:
        start = time.monotonic()
        f = texture(hour)
        check = bpy.data.images.load(str(f))
        print('CHECK',hour,tuple(check.size),check.depth,check.colorspace_settings.name,
              round(time.monotonic()-start,2),flush=True)
        bpy.data.images.remove(check)

# Keep the low-frequency, colour-calibrated lighting of sky.apply. Leave
# the high-frequency photograph out of specular and transmission paths.
FILL = { # source plate, light level, cast, specular scale
    'day':     ('day',   .625, (1.07,1.01,.90), 1.38),
    'morning': ('day',   .625, (1.06,1.02,.98), 1.14),
    'rain':    ('day',    .98, (.87,.97,1.12), .88),
    'dawn':    ('dawn',   .45, (.76,.95,1.22), .65),
    'dusk':    ('dawn',   .75, (.96,.94,1.22), .86),
    'night':   ('night',  .20, (1,1,1), 1.03),
    'late':    ('night',  .15, (.88,.94,1), .85),
}

def diffuse(hour):
    kind, strength, cast, _ = FILL[hour]
    q = sky.LOOK[kind]
    az, el = SUN[hour][:2]
    raw = sky.read(q['file'])
    w = raw.shape[1]
    u,e = q['sun']
    up = np.minimum(raw[:len(raw)//2],q['clip'])
    offset = (.5-(az+q.get('swing',0))/360)%1
    up = np.roll(up,round(offset*w)-round(u*w),1)
    up = sky.bend(up,e,el if kind!='night' else e,q.get('skip',0))
    m = (up@sky.LUMA).mean()
    small = sky.blur(sky.shrink(sky.sat(up,q['sat'][0],q['tint']),8),3)
    small *= .6*strength/m
    if hour=='rain': small = .3*small+.7*small.mean(axis=(0,1))
    g,k = q['bounce']
    lower = np.broadcast_to(np.array(g,'f4')*k*.6,small.shape)
    return sky.blur(np.concatenate([small*np.array(cast,'f4'),lower]),2)

def rig(S):
    sun, boxes = sky.lamps()
    if not sun: sun = kit.light('SUN',(0,-1,1))
    sun.visible_glossy = False
    boxes = sorted(boxes,key=lambda ob: ob.location.x)
    # Assign the three day softboxes to left, back and right. Only the
    # first is used at sunrise and sunset. Never touch small practicals.
    poses = [(-14,-16,17),(0,26,18),(20,-12,14)]
    widths = [22,24,20]
    while len(boxes)<3:
        i = len(boxes)
        boxes.append(kit.light('AREA',poses[i],size=widths[i],k=0))
    for ob in boxes: ob.visible_glossy = False
    def values(hour):
        az,el,angle,power,col,night = SUN[hour]
        yield sun.data,'energy',power
        yield sun.data,'color',col
        yield sun.data,'angle',math.radians(angle)
        warm = hour in COOL
        energy = {'dawn':(1040,0,0),'dusk':(1404,0,0),'rain':(960,1010,630),
                  'night':(0,0,0),'late':(0,0,0)}.get(hour,(570,450,270))
        colors = [(.62,.72,1) if warm else (1,.92,.80),(.70,.85,1),(1,.80,.72)]
        if hour=='rain': colors = [(.93,.96,1),(.74,.86,1),(.87,.92,1)]
        from mathutils import Vector
        for i,ob in enumerate(boxes):
            yield ob.data,'energy',energy[i] if i<3 else 0
            if i>=3: continue
            loc = (-20,-14,14) if i==0 and warm else poses[i]
            size = 18 if i==0 and warm else widths[i]
            yield ob,'location',loc
            yield ob,'rotation_euler',tuple((-Vector(loc)).to_track_quat('-Z','Y').to_euler())
            yield ob.data,'color',colors[i]
            yield ob.data,'size',size
            yield ob.data,'size_y',size
    return sun,values

# The little graph builder only connects enabled sockets (Mix and VectorMath
# change their layout when their operation changes).
class Graph:
    def __init__(self,t):
        self.t = t

    def node(self,kind,*args,out=0,**props):
        n = self.t.nodes.new('ShaderNode'+kind)
        for k,v in props.items(): setattr(n,k,v)
        for x,v in zip([s for s in n.inputs if s.enabled],args):
            if v is None: continue
            if hasattr(v,'links'): self.t.links.new(v,x)
            else: x.default_value = v
        return n.outputs[out] if isinstance(out,str) else [s for s in n.outputs if s.enabled][out]

    def m(self,op,*args): return self.node('Math',*args,operation=op)
    def v(self,op,*args): return self.node('VectorMath',*args,operation=op)
    def mix(self,k,a,b): return self.node('Mix',k,a,b,data_type='RGBA')
    def ramp(self,value,a,b): return self.node('MapRange',value,a,b,0.,1.,interpolation_type='SMOOTHERSTEP')

def dome(names,images):
    """The same function of direction in the world and on the last water.
    One shader group owns the keys, including when two takes join."""
    t = bpy.data.node_groups.new('Singapore • sky','ShaderNodeTree')
    for io,name,typ in [('INPUT','Direction','Vector'),('OUTPUT','Light','Color')]:
        t.interface.new_socket(name=name,in_out=io,socket_type='NodeSocket'+typ)
    g = Graph(t)
    d = t.nodes.new('NodeGroupInput').outputs[0]
    xyz = g.node('SeparateXYZ',g.v('NORMALIZE',d)).node.outputs
    x,y,z = xyz[:3]
    az = g.m('ARCTAN2',y,x)
    el = g.m('ARCSINE',z)
    # The distant shelf barely moves. Wind increases towards the tops.
    # The horizontal shear and a sub-degree swell have zero slope at
    # the ends, including overhead, and are periodic around the seam.
    wind = g.node('Value',name='Trade wind')
    rise = g.node('Value',name='Updraft')
    depth = g.ramp(el,.045,.30)
    aloft = g.m('MULTIPLY',depth,g.ramp(el,1.14,.53))
    fast = g.m('MULTIPLY_ADD',aloft,.83,.17)
    u = g.m('MULTIPLY_ADD',g.m('MULTIPLY',wind,fast),1.,
            g.m('MULTIPLY_ADD',az,-1/math.tau,.5))
    v = g.m('MULTIPLY_ADD',el,1/math.radians(97.5),1/13)
    bulge = g.m('MULTIPLY',aloft,g.m('SINE',g.m('MULTIPLY_ADD',az,5.,rise)))
    v = g.m('MULTIPLY_ADD',bulge,.0017,v)
    # v is the fractional height of the full negative before packing.
    bottom = g.m('MULTIPLY',v,13/7)
    cap = g.m('MULTIPLY_ADD',v,13/49,36/49)
    v = g.m('MINIMUM',bottom,cap)
    half = .51/(W*7//48)
    v = g.m('MINIMUM',1-half,g.m('MAXIMUM',half,v))
    uv = g.node('CombineXYZ',u,v,0.)
    tint = None
    factors = []
    for name in names:
        sample = g.node('TexImage',uv,image=images[name],extension='REPEAT',interpolation='Linear')
        if tint is None: tint = sample
        else:
            k = g.node('Value',name='To '+name)
            factors.append(k)
            tint = g.mix(k,tint,sample)
    # There is just one moving disc. Do not cross-dissolve an old
    # position in the sky against a new position in the water.
    key = g.node('CombineXYZ',name='Sun')
    warm = g.node('Value',name='First light')
    dot = g.node('VectorMath',g.v('NORMALIZE',d),g.v('NORMALIZE',key),
                 operation='DOT_PRODUCT',out='Value')
    face = g.ramp(dot,math.cos(.020),math.cos(.016))
    bloom = g.ramp(dot,math.cos(.095),math.cos(.013))
    hot = g.m('MULTIPLY',warm,g.m('MULTIPLY_ADD',face,.83,g.m('MULTIPLY',bloom,.17)))
    # Dim the disc under a rose cloud. The clear apricot sky is much
    # brighter in green than the cloud face, even at the solar limb.
    clear = g.ramp(g.node('SeparateXYZ',tint,out='Y'),.45,1.02)
    clear = g.m('MAXIMUM',clear,g.ramp(x,-.74,-.38))
    tint = g.mix(g.m('MULTIPLY',hot,clear),tint,(1.84,1.71,1.25,1.))
    t.links.new(tint,t.nodes.new('NodeGroupOutput').inputs[0])
    return t,wind,rise,factors,(key.node.inputs,warm)

def horizon(group):
    """On a grazing camera ray the water dissolves into exactly the same
    sample the world would return. Distance also covers a finite water mesh."""
    water = bpy.data.objects.get('water')
    if water is None: return
    for mat in water.data.materials:
        if not mat or not mat.node_tree: continue
        t = mat.node_tree
        output = next((n for n in t.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if not output or not output.inputs[0].links: continue
        old = output.inputs[0].links[0].from_socket
        g = Graph(t)
        ray = g.node('NewGeometry',out='Incoming')
        z = g.node('SeparateXYZ',ray,out='Z')
        distance = g.node('CameraData',out='View Distance')
        haze = g.m('MAXIMUM',g.ramp(z,.074,.003),g.ramp(distance,110.,390.))
        vis = g.m('MULTIPLY',g.node('LightPath',out='Is Camera Ray'),haze)
        rgb = g.node('Group',g.v('SCALE',ray,-1.),node_tree=group)
        out = g.node('MixShader',vis,old,g.node('Emission',rgb))
        t.links.new(out,output.inputs[0])

def focus_plane(cam,group):
    """As in sky.backcloth, project each aperture sample back to focus.
    Here the result is a 3D direction in world space. The screen has no
    image or UVs of its own. It is invisible in all indirect passes."""
    if not cam.data.dof.use_dof: return None
    d = 2350.
    mesh = bpy.data.meshes.new('Aperture')
    mesh.from_pydata([(-d*3,-d*3,0),(d*3,-d*3,0),(d*3,d*3,0),(-d*3,d*3,0)],[],[(0,1,2,3)])
    card = kit.link(bpy.data.objects.new('Aperture',mesh))
    card.parent = cam
    card.location.z = -d
    card.visible_shadow = card.visible_diffuse = card.visible_glossy = False
    card.visible_transmission = card.visible_volume_scatter = False
    mat = bpy.data.materials.new('Aperture')
    mesh.materials.append(mat)
    mat.use_nodes = True
    mat.cycles.emission_sampling = 'NONE'
    t = mat.node_tree
    t.nodes.clear()
    g = Graph(t)
    ray = g.node('VectorTransform',g.node('NewGeometry',out='Incoming'),
                 vector_type='VECTOR',convert_from='WORLD',convert_to='OBJECT')
    slope = g.v('DIVIDE',ray,g.node('SeparateXYZ',ray,out='Z'))
    focus = g.node('Value',name='Plane of focus')
    xy = g.v('ADD',g.node('TexCoord',out='Object'),g.v('SCALE',slope,g.m('SUBTRACT',d,focus)))
    point = g.v('MULTIPLY_ADD',xy,(1.,1.,0.),g.node('CombineXYZ',0.,0.,g.m('MULTIPLY',focus,-1.)))
    direction = g.node('VectorTransform',point,vector_type='VECTOR',convert_from='OBJECT',convert_to='WORLD')
    colour = g.node('Group',direction,node_tree=group)
    t.links.new(g.node('Emission',colour),t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    return focus

def world(S,names,images):
    group,wind,rise,factors,disc = dome(names,images)
    horizon(group)
    wd = bpy.data.worlds.new('Singapore')
    bpy.context.scene.world = wd
    wd.use_nodes = True
    wd.cycles.sampling_method = 'NONE'
    t = wd.node_tree
    t.nodes.clear()
    g = Graph(t)
    path = g.node('LightPath').node.outputs
    ray = g.node('TexCoord',out='Generated')
    focus = focus_plane(S.C,group)
    colour = g.node('Group',ray,node_tree=group)
    daylight = None
    levels = {}
    for i,name in enumerate(names):
        plate = diffuse(name)
        levels[name] = float(np.mean(plate[:len(plate)//2]@sky.LUMA))
        env = g.node('TexEnvironment',image=sky.image('Sky fill • '+name,plate/levels[name]))
        if not i: daylight = env
        else:
            k = g.node('Value',name='Fill • '+name)
            daylight = g.mix(k,daylight,env)
    fill = g.node('Background',daylight,name='light')
    gloss = g.node('Background',colour,name='mirror')
    seen = g.node('Background',colour,name='screen')
    shiny = g.node('MixShader',path['Is Glossy Ray'],fill,gloss)
    output = g.node('MixShader',g.m('MAXIMUM',path['Is Camera Ray'],path['Is Transmission Ray']),shiny,seen)
    t.links.new(output,t.nodes.new('ShaderNodeOutputWorld').inputs[0])
    return wind,rise,focus,disc,factors,[t.nodes['Fill • '+n].outputs[0] for n in names[1:]],levels,fill.node.inputs[1],gloss.node.inputs[1]

def add(S,hours):
    """Return the same pose for any t, including the handles. film.make
    also samples poses for the garden. Bake socket and colour keys once."""
    from film import BEAT,FPS
    start = time.monotonic()
    if isinstance(hours,str): hours = [(0.,hours)]
    names = list(dict.fromkeys(name for _,name in hours))
    images = {}
    # C starts on the original morning plate. H retains its approved day
    # sky even on a cold cache, including the rapid pan through the west.
    version = ORIGINAL if S.cfg['n'] == 'H' else VERSION
    for name in names:
        im = bpy.data.images.load(str(texture(name,version)),check_existing=True)
        im.use_half_precision = True
        images[name] = im
    wind,rise,focus,disc,fade,fill,levels,light,mirror = world(S,names,images)
    sun,lighting = rig(S)
    sheet = sky.paper_sheet((0.,0.,0.))
    if sheet:
        sheet.visible_camera = sheet.visible_transmission = False
    night = [g.nodes['Night'].outputs[0] for g in bpy.data.node_groups
             if g.name.startswith('Night') and 'Night' in g.nodes]
    def values(name):
        yield from lighting(name)
        yield light,'default_value',levels[name]
        yield mirror,'default_value',FILL[name][3]
        if sheet:
            kind = FILL[name][0]
            rgb = sky.lin(sky.PAPER[kind]) if name!='rain' else sky.lin('#9DB4CA')
            for node in sheet.data.materials[0].node_tree.nodes:
                if node.type=='EMISSION': yield node.inputs[0],'default_value',(*sky.unview(rgb),1.)
                if node.type=='BSDF_DIFFUSE': yield node.inputs[0],'default_value',(*rgb,1.)
    presets = {n:list(values(n)) for n in names}
    offset = START.get(str(S.cfg['n']).upper(),0)
    side = SIDE.get(str(S.cfg['n'])) or []
    moving = len(names)>1 or len(side)>1
    # No visible error at a four-frame spacing on a several-beat ease.
    # Include the exact endpoints and both sides of a hold.
    spacing = max(1,min([4]+[int((hi-lo)*BEAT/14) for (lo,_),(hi,_) in zip(hours,hours[1:])]))
    def light_at(t):
        f = t*BEAT
        def setkey(obj,prop,val):
            setattr(obj,prop,val)
            if moving: obj.keyframe_insert(prop,frame=100+f)
        a = b = hours[0][1]
        k = 0.
        for (lo,first),(hi,last) in zip(hours,hours[1:]):
            a,b = first,last
            p = min(1.,max(0.,(t-lo)/(hi-lo)))
            k = p*p*(3-2*p)
            if t<=hi: break
        # At most two EXRs are live. Pick the lower of the two inputs
        # fully and then mix over it, skipping every intervening socket.
        ia,ib = names.index(a),names.index(b)
        for i,sockets in enumerate(zip(fade,fill),1):
            v = float(i==min(ia,ib))
            if i==max(ia,ib) and ia!=ib: v = k if ib>ia else 1-k
            for sock in sockets: setkey(sock,'default_value',v)
        az,el = [math.radians(SUN[a][i]*(1-k)+SUN[b][i]*k) for i in (0,1)]
        clear = (1-k)*(a in ('day','morning'))+k*(b in ('day','morning'))
        az += math.radians(aside(S.cfg['n'],t)*clear)
        glow = ((1-k)*(a in COOL)+k*(b in COOL))**3
        if a in ('night','late') and b=='dawn':
            # Lower the blue night key BEFORE showing the solar disc.
            # Once the disc and its reflection emerge, they only rise.
            phase = 2*k-1
            h = phase*phase*(3-2*abs(phase))
            el = math.radians(.85+(SUN[a if phase<0 else b][1]-.85)*h)
            glow = h if phase>0 else 0.
        direction = (math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el))
        setkey(sun,'rotation_euler',(math.pi/2-el,0,az+math.pi/2))
        setkey(sun,'location',tuple(18*x for x in direction))
        for sock,v in zip(disc[0],direction): setkey(sock,'default_value',v)
        setkey(disc[1],'default_value',glow)
        for (ob,prop,x),(_,_,y) in zip(presets[a],presets[b]):
            if isinstance(x,tuple): v = tuple(m+(n-m)*k for m,n in zip(x,y))
            else: v = x+(y-x)*k
            setkey(ob,prop,v)
        kit.set_night(SUN[a][5]*(1-k)+SUN[b][5]*k)
        well = bpy.data.materials.get('card • light')
        if well and 'lift' in well.node_tree.nodes:      # the lit tile: paint by day, lamp by night
            setkey(well.node_tree.nodes['lift'].outputs[0],'default_value',.55+1.85*min(1.,2*(SUN[a][5]*(1-k)+SUN[b][5]*k)))
        if moving:
            for sock in night: sock.keyframe_insert('default_value',frame=100+f)
    # Animation curves are evaluated by frame_set, including random
    # access. Build them up front. Re-tagging all the windows while
    # film.make surveys the lawn is very expensive in a whole city.
    times = {beat for beat,_ in hours}
    for (lo,a),(hi,b) in zip(hours,hours[1:]):
        if a!=b:
            n = max(1,math.ceil((hi-lo)*BEAT/spacing))
            times.update(lo+(hi-lo)*i/n for i in range(1,n))
    for (lo,a),(hi,b) in zip(side,side[1:]):
        if a!=b: times.update(lo+(hi-lo)*i/max(1,round((hi-lo)*BEAT/4)) for i in range(max(1,round((hi-lo)*BEAT/4))+1))
    for t in sorted(times,reverse=True): light_at(t)
    # A take that was drawn out later: the clouds go by its clock (film.shot longer=).
    longer = S.cfg.get('longer')
    marks = range(-6,round((S.cfg['beats']+2)*BEAT)+7) if longer else (round(S.cfg['beats']*BEAT)+6,-6)
    for f in marks:
        sec = ((longer[1](f/BEAT)*BEAT if longer else f)+offset*BEAT)/FPS
        for sock,v in [(wind,.13*sec/360),(rise,sec*.43)]:
            sock.default_value = v
            sock.keyframe_insert('default_value',frame=100+f)
    seen = set()
    def at(t):
        S.C.data.clip_end = max(5000.,S.C.data.clip_end)
        f = round(t*BEAT)
        if focus is not None and f not in seen and abs(t*BEAT-f)<1e-5:
            seen.add(f)
            focus.default_value = max(.1,S.C.data.dof.focus_distance)*1.026
            focus.keyframe_insert('default_value',frame=100+f)
    at(0.)
    print(f'PANORAMA {names} in {time.monotonic()-start:.2f}s',flush=True)
    return at
