"""Singapore flags. Obverse faces -Y, fly towards +X. Z up, time in beats.

Usage from a film shot:
    from models import flags
    mast = flags.pole('breeze')
    S.live(lambda t: flags.raise_flag(t, mast))  # or flags.wind(t, mast)
    row = flags.parapets(3)
    row.parent = S.bring('hdb')
    S.live(lambda t: flags.wind(t, row))
    bunting = flags.string(n=7, span=2.55)
    S.live(lambda t: flags.wind(t, bunting))
    pick = flags.toothpick()

Construction: National Symbols Act, First Schedule, Part 1
https://sso.agc.gov.sg/Act/NSA2022?WholeDoc=1
1959 dimensioned drawing, reproduced in The Straits Times, 9 Aug 2019 p.B28
https://static1.straitstimes.com.sg/s3fs-public/attachments/2019/08/09/st20190809-hom-028-00.pdf
See refs/flags/blueprint.png. Inches from top left: 54 x 36, two bands of 18.
On y=9 the crescent starts at x=4.78. Outer diameter 13.25, depth 3,
inner radius 7.25. The inner centre (15.03,9) also centres the star ring,
R=3.8. One star north, 72 degrees apart, all point up, diameter 3.45.
Pantone Red 032 and White (same page). #EF3340 approximates Red 032 C
on screen (https://www.hologic.com/sites/default/files/Hologic-Colors.pdf).
The PNG maps onto the exact 3:2 UV rectangle. Rounding the raster height
to a multiple of four gives equal bands on both the master and board map.
Display: https://www.nhb.gov.sg/-/media/nhb/files/resources/national-symbols/2023/general-use_examples-of-respectful-and-disrespectful-use-of-the-national-flag.pdf

Rebuild only on the render machine: python -m models.flags bake
Retrieve out/flags/ into tex/flags/ for distribution. The 16-bit vertex
textures also work in a browser: row=floor(14*t)%112, XYZ triples in
row-major order from bottom left, units of flag height, /16000 - 2.
Interpolate across the wrap. Use the 25 x 17 grid and flag-board.png
for the game. Bake weave, stitching and wood into normal and colour maps,
use double-sided cloth and thin-sheet backlighting. For the hoist animate
the assembly Z and use _unfurl on the same grid. Reuse _hanging on the
small displays, one weight per material point, v=0 at the string.
"""
from functools import lru_cache
from math import pi, tau, cos, sin, sqrt
from pathlib import Path
import sys
import numpy as np

BASE = Path(__file__).resolve().parents[1]
TEX = BASE / 'tex' / 'flags'
CACHE = BASE / 'out' / 'flags'
FRAMES, NX, NY = 112, 24, 16
WINDS = ('still', 'breeze', 'fresh')
HEIGHT, HEAD, TACK = .60, 1.96, .068


def _draw():
    """Analytic 1959 construction, 8x8 coverage in the canton. No traced bitmap."""
    from PIL import Image, ImageDraw
    w, h, ss = 4096, 2732, 8
    sx, sy = w*ss/54, h*ss/36
    mask = Image.new('L', (w//2*ss, h//2*ss))
    d = ImageDraw.Draw(mask)
    cx, cy = 4.78 + 3 + 7.25, 9
    for x,r,ink in [(4.78+6.625,6.625,255), (cx,7.25,0)]:
        d.ellipse(((x-r)*sx,(cy-r)*sy,(x+r)*sx,(cy+r)*sy), fill=ink)
    for j in range(5):
        x,y = cx+3.8*sin(tau*j/5), cy-3.8*cos(tau*j/5)
        star = []
        for k in range(10):
            r = 3.45/2 * ((3-sqrt(5))/2 if k%2 else 1)
            star.append(((x+r*sin(pi*k/5))*sx,(y-r*cos(pi*k/5))*sy))
        d.polygon(star,fill=255)
    art = Image.new('RGB',(w,h),'white')
    art.paste('#EF3340',(0,0,w,h//2))
    art.paste('white',(0,0,w//2,h//2),mask.resize((w//2,h//2),Image.Resampling.BOX))
    art.save(CACHE/'flag.png')
    art.resize((w//2,h//2),Image.Resampling.BOX).save(CACHE/'flag-board.png')

    # Woven filament pairs passing alternately over and under, 16 yarns
    # across a repeating swatch. Independent UV height for sewn selvages.
    y,x = np.mgrid[0:256,0:256]/16
    cross = np.cos(pi*x)*np.cos(pi*y)
    a,b = np.cos(pi*x)**4, np.cos(pi*y)**4
    height = .68*np.maximum(a*(1+.42*cross), b*(1-.42*cross))
    height += .025*(np.cos(8*pi*x)+np.cos(8*pi*y))
    Image.fromarray((np.clip(height,0,1)*255).astype('uint8')).save(CACHE/'taffeta.png')
    y,x = np.ogrid[0:1366,0:2048]
    seam = np.full((1366,2048),56.,dtype='f')
    for dist,along in [(x,y),(2047-x,y),(y,x),(1365-y,x)]:
        hem = 54 if dist is x else 22
        seam += 28*(dist < hem) + 46*np.exp(-((dist-hem+1)/2)**2)
        for row in (6,hem-5):
            line = np.exp(-((dist-row)/1.7)**2)
            seam += line*(95*np.clip(2*np.cos(along*.48),-1,1)+10)
    Image.fromarray(np.clip(seam,0,255).astype('uint8')).save(CACHE/'hem.png')


def _simulate(which):
    """Projective dynamics on 1.5 x 1 m woven cloth. SI unless noted.
    Local solves project warp, weft and bias springs to rest lengths.
    Global backward Euler solve includes bending and a fixed luff.
    A periodic, advected gust field loads both sides by relative normal
    pressure and skin drag. No artist-keyed positions in the wind cycle.
    """
    speed, side, bend, gust = ((.85,.15,4.,2),(2.75,.66,1.5,4),(8.7,2.1,5.1,7))[which]
    sub = 4
    dt = 1/(30*sub)
    y,x = np.mgrid[0:NY+1,0:NX+1]/NY
    start = np.stack((x,.012*np.sin(11*x+4*y)*x,y-1),axis=-1)
    p = start.reshape(-1,3).copy()
    v = np.zeros_like(p)
    ids = np.arange(len(p)).reshape(x.shape)
    free = ids[:,1:].flatten()
    hold = ids[:,0]
    # N/m per yarn bundle, diagonal springs softer than straight fibres.
    springs = []
    for rows in (ids,ids.T):
        springs.extend((i,j,500) for i,j in zip(rows[:,:-1].flat,rows[:,1:].flat))
    for slant in (ids,ids[:,::-1]):
        springs.extend((i,j,110) for i,j in zip(slant[:-1,:-1].flat,slant[1:,1:].flat))
    i,j,k = np.array(springs).T
    i,j = i.astype(int),j.astype(int)
    flat = np.stack((x,y),axis=-1).reshape(-1,2)
    rest = np.linalg.norm(flat[i]-flat[j],axis=1)
    density = .084
    inertia = density/(NY*dt)**2
    mat = np.eye(len(p))*inertia
    np.add.at(mat,(i,i),k)
    np.add.at(mat,(j,j),k)
    mat[i,j] -= k
    mat[j,i] -= k
    for rows in (ids,ids.T):
        for row in rows:
            for a,b,c in zip(row,row[1:],row[2:]):
                mat[a:c+1:b-a,a:c+1:b-a] += bend*np.outer([1,-2,1],[1,-2,1])
    solve = np.linalg.inv(mat[np.ix_(free,free)])
    fixed = mat[np.ix_(free,hold)] @ p[hold]
    x,y = x.flatten(),y.flatten()
    frames = []
    for step in range((FRAMES*2+32)*sub):
        ph = tau*step/(FRAMES*sub)
        stream = gust*ph - x*5.8 + 1.45*y
        air = np.stack((speed*(1 + .13*np.sin(2*ph-1.9*x) + .08*np.sin(stream)),
                        side*(np.sin(stream)+.48*np.sin((gust+3)*ph-9*x+3*y)
                              +.38*np.sin(ph+1.8*y)+.23*np.sin(3*stream-5*y)),
                        side*.27*np.cos(3*ph-4*x+2*y)),axis=-1)
        dy,dx = np.gradient(p.reshape(start.shape),axis=(0,1))
        n = np.cross(dx,dy).reshape(-1,3)
        n /= np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
        rel = air-v
        incidence = (rel*n).sum(axis=1,keepdims=True)
        drag = .5*1.2/density*(1.05*n*incidence*abs(incidence)
                + .085*rel*np.linalg.norm(rel,axis=1,keepdims=True))
        force = drag + (0,0,-9.81)
        old = p.copy()
        guess = p + dt*(v*.989 + dt*force)
        rhs = inertia*guess[free] - fixed
        p[free] = guess[free]
        for _ in range(9):
            d = p[i]-p[j]
            d *= ((k*rest)/np.maximum(np.linalg.norm(d,axis=1),1e-10))[:,None]
            loads = np.stack([np.bincount(i,dd,len(p))-np.bincount(j,dd,len(p))
                              for dd in d.T],axis=1)
            p[free] = solve @ (rhs + loads[free])
        v = (p-old)/dt
        if step%sub==sub-1 and step >= FRAMES*sub:
            frames.append(p.copy())
    # Crossfade through the same phase of the following cycle. The last
    # and first samples are consecutive simulated frames, never duplicates.
    loop = np.array(frames[:FRAMES])
    w = (.5+.5*np.cos(np.linspace(0,pi,32)))[:,None,None]
    loop[:32] += (np.array(frames[FRAMES:])-loop[:32])*w
    return loop.reshape(FRAMES,NY+1,NX+1,3)


def _bake():
    from PIL import Image
    import time
    CACHE.mkdir(exist_ok=True,parents=True)
    _draw()
    for i,name in enumerate(WINDS):
        t = time.monotonic()
        loop = _simulate(i)
        dx = np.linalg.norm(np.diff(loop,axis=2),axis=-1)*NY
        dz = np.linalg.norm(np.diff(loop,axis=1),axis=-1)*NY
        print(name,'s',round(time.monotonic()-t,2),'xyz',loop.min((0,1,2)),loop.max((0,1,2)),
              'fly',loop[:,:,NX].mean((0,1)), 'stretch',np.percentile(dx,[1,99]),np.percentile(dz,[1,99]),
              'hoist visibility',np.mean(np.diff(loop[:,9:15,2:11,0],axis=2)>0),
              'max step',np.linalg.norm(loop-np.roll(loop,1,0),axis=-1).max(),flush=True)
        encoded = np.rint((loop.reshape(FRAMES,-1)+2)*16000)
        assert encoded.min()>=0 and encoded.max()<65536
        Image.fromarray(encoded.astype('uint16')).save(CACHE/(name+'.png'))


if __name__ == '__main__' and sys.argv[1:] == ['bake']:
    _bake()
    sys.exit(0)


import bpy
import kit as K
from models import orkit as O


def _print(paper=False, lod=0):
    """One print on both faces, thin dyed cloth transmitting some sky light."""
    name = ('SG • folded paper' if paper else 'SG • polyester') + (' distant' if lod else '')
    m = K.mat(name,'#FFFFFF',rough=.68 if paper else .53,ao=0,spec=.3,sheen=0 if paper else .10)
    if m.get('printed'):
        return m
    m['printed'] = True
    nodes,link = m.node_tree.nodes,m.node_tree.links.new
    bsdf = nodes.get('Principled BSDF')
    def texture(file, raw=False):
        t = nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(str(TEX/file),check_existing=True)
        t.extension = 'EXTEND'
        if raw:
            t.image.colorspace_settings.name = 'Non-Color'
        return t
    colour = texture('flag-board.png' if lod else 'flag.png').outputs[0]
    link(colour,bsdf.inputs['Base Color'])
    if paper and not lod:
        grain = nodes.new('ShaderNodeTexNoise')
        link(nodes.new('ShaderNodeTexCoord').outputs['UV'],grain.inputs['Vector'])
        grain.inputs['Scale'].default_value = 104
        grain.inputs['Detail'].default_value = 2.4
        b = nodes.new('ShaderNodeBump')
        b.inputs['Distance'].default_value = .00018
        b.inputs['Strength'].default_value = .27
        link(grain.outputs[0],b.inputs['Height'])
        link(b.outputs[0],bsdf.inputs['Normal'])
    if not paper and not lod:
        repeat = nodes.new('ShaderNodeVectorMath')
        repeat.operation = 'MULTIPLY'
        repeat.inputs[1].default_value = (24,16,1)
        link(nodes.new('ShaderNodeTexCoord').outputs['UV'],repeat.inputs[0])
        weave = texture('taffeta.png',True)
        weave.extension = 'REPEAT'
        link(repeat.outputs[0],weave.inputs[0])
        previous = None
        for t,d,k in [(weave,.00047,.48),(texture('hem.png',True),.0017,.68)]:
            b = nodes.new('ShaderNodeBump')
            b.inputs['Distance'].default_value = d
            b.inputs['Strength'].default_value = k
            link(t.outputs[0],b.inputs['Height'])
            if previous:
                link(previous,b.inputs['Normal'])
            previous = b.outputs[0]
        link(previous,bsdf.inputs['Normal'])
    thin = nodes.new('ShaderNodeBsdfTranslucent')
    link(colour,thin.inputs['Color'])
    mix = nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .06 if paper else .23
    link(bsdf.outputs[0],mix.inputs[1])
    link(thin.outputs[0],mix.inputs[2])
    out = next(q for q in nodes if q.type=='OUTPUT_MATERIAL')
    link(mix.outputs[0],out.inputs['Surface'])
    return m


def _cloth(name,p,m,thickness=0):
    """Regular UV lattice, one vertex per material point."""
    h,w = p.shape[:2]
    a = np.arange(h*w).reshape(h,w)[:-1,:-1].flatten()
    faces = np.stack((a,a+1,a+w+1,a+w),axis=-1)
    o = O.raw(name,p.reshape(-1,3),faces.tolist(),m,sm=0)
    me = o.data
    me.polygons.foreach_set('use_smooth',np.ones(len(a),dtype=bool))
    uv = np.stack((faces%w/(w-1),faces//w/(h-1)),axis=-1).astype('f')
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.ravel())
    if thickness:
        mod = o.modifiers.new('Folded edge','SOLIDIFY')
        mod.thickness = thickness
        mod.offset = 0
    return o


def _uvw(o):
    """Box project the unprinted fittings. Keep planar caps flat."""
    me = o.data
    if me.uv_layers:
        return
    v = np.array([p.co[:] for p in me.vertices])
    v = (v-v.min(0))/np.maximum(np.ptp(v,axis=0),1.e-7)
    ns = np.array([p.normal[:] for p in me.polygons])
    drop = np.repeat(np.abs(ns).argmax(1),[p.loop_total for p in me.polygons])
    q = v[[l.vertex_index for l in me.loops]]
    coords = q[np.arange(len(q))[:,None],(drop[:,None]+[1,2])%3]
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',coords.astype('f').ravel())


def _family(parts,name):
    for o in parts:
        if o.type=='MESH':
            _uvw(o)
    return K.group(parts,'SG • '+name)


def _metals():
    return (K.mat('SG • aged gold','#EDB657',rough=.25,metal=1,coat=.19,coat_rough=.15,
                  bump=.009,bump_scale=160),
            K.mat('SG • powder coat','#F8F7F2',rough=.34,coat=.30,coat_rough=.20,
                  bump=.012,bump_scale=210,ao_dist=.025),
            K.mat('SG • satin steel','#BFC8CF',rough=.30,metal=.9),
            K.mat('SG • braided line','#E1D3BA',rough=.71,sheen=.16,
                  bump=.052,bump_scale=340,ao_dist=.015))


def _mast(lod):
    gold,white,steel,rope = _metals()
    seg = 12 if lod else 48
    side = 5 if lod else 10
    items = []
    def turn(name,profile,m):
        items.append(K.lathe(profile,m,seg,name='SG • '+name))
    turn('mast foot',[(0,0),(.126,0),(.131,.004),(.131,.019),(.126,.024),
                      (.067,.024),(.056,.031),(.048,.044),(.043,.078),(0,.078)],white)
    turn('brass shoe',[(.120,.004),(.132,.004),(.133,.006),(.133,.010),(.131,.012),(.120,.012)],gold)
    turn('tapered staff',[(0,.065),(.036,.065),(.036,.082),(.021,2.01),(0,2.01)],white)
    turn('cap',[(0,1.979),(.026,1.979),(.028,1.982),(.028,2.004),(.019,2.011),
                (.017,2.029),(0,2.029)],gold)
    items.append(O.pearls([(0,0,2.066)],.049,gold,'SG • ball finial',4 if lod else 12))
    if not lod:
        bolt = K.cyl(.009,.008,(.092,0,.024),steel,.0015,6,name='SG • hex bolt')
        items.append(bolt)
        items.extend(K.copies(bolt,[((.092*cos(a),.092*sin(a),.024),a,1) for a in (pi/2,pi,3*pi/2)]))
        turn('socket lip',[(.034,.071),(.044,.071),(.045,.073),(.044,.082),(.040,.085),(.035,.085)],steel)
    # Fixed continuous rope, around a sheave standing proud of the pole,
    # and back down the return side to a horn cleat.
    items.append(O.bars([([(.016,0,1.991),(.046,0,1.991)],.008),
                         ([(.029,0,.417),(.049,0,.417)],.007),
                         ([(.051,0,.359),(.045,0,.38),(.045,0,.45),(.052,0,.475)],.005)],
                        steel,side,'SG • sheave bracket and cleat'))
    wheel = K.cyl(.011,.013,(.045,.0065,1.992),gold,.002,10 if lod else 24,name='SG • sheave')
    wheel.rotation_euler.x = pi/2
    items.append(wheel)
    path = [(.043,-.005,.395),(.034,-.006,1.990)]
    path += [(.045-.011*cos(a),-.006,1.992+.011*sin(a)) for a in np.linspace(0,pi,10)]
    path += [(.056,-.006,.469),(.054,-.006,.383),(.05,-.004,.378),(.043,.003,.39),
             (.043,.005,.409),(.052,.005,.452),(.052,0,.457),(.047,-.008,.445),(.043,-.006,.395)]
    paths = [(path,.0022)]
    if not lod:
        for j in range(4):
            paths.append(([(.046+.009*cos(a),.009*sin(a),.4+.005*j) for a in np.arange(14)*tau/14],.0024,True))
        paths.append(([(.046+.005*cos(a),-.008+.003*sin(a),.323+.07*sin(a))
                       for a in np.arange(20)*tau/20],.0022,True))
    items.append(O.bars(paths,rope,side,'SG • halyard'))
    return items


def _clips(lod):
    gold,white,steel,rope = _metals()
    # Soft webbing loops off the straight luff. Each small hinged snap
    # shares the same two axes as the standing line and its sewn loop.
    side = 5 if lod else 10
    def ring(x,y,z,rx,rz):
        return [(x+rx*cos(a),y,z+rz*sin(a)) for a in np.arange(10 if lod else 24)*tau/(10 if lod else 24)]
    web = O.bars([(ring(.067,-.006,-.018,.006,.008),.002,True)],white,side,'SG • luff tab')
    snap = O.bars([(ring(.058,-.007,-.018,.008,.0046),.0017,True),
                   ([(.056,-.006,-.025),(.056,-.006,-.011)],.0032)],
                  gold,side,'SG • snap hook')
    halves = [web,snap]
    if not lod:
        halves.append(O.bars([([(.056,-.009,-.022),(.062,-.009,-.021)],.0019)],
                             steel,8,'SG • gate'))
    return halves + [K.copies(o,[((0,0,-HEIGHT+.036),0,1)])[0] for o in halves]


@lru_cache(maxsize=3)
def _cycle(strength):
    from PIL import Image
    if strength not in WINDS:
        raise ValueError('strength must be still, breeze or fresh')
    with Image.open(TEX/(strength+'.png')) as im:
        return (np.array(im,dtype='f')/16000-2).reshape(FRAMES,NY+1,NX+1,3)


def _cubic(a,b,c,d,s):
    return b + .5*s*((c-a)+s*((2*a-5*b+4*c-d)+s*(3*(b-c)+d-a)))


def _refine(p,axis):
    p = np.moveaxis(p,axis,0)
    q = np.concatenate(([2*p[0]-p[1]],p,[2*p[-1]-p[-2]]))
    out = np.empty(((len(p)-1)*4+1,*p.shape[1:]),dtype='f')
    out[::4] = p
    for j in range(1,4):
        out[j::4] = _cubic(q[:-3],q[1:-2],q[2:-1],q[3:],j/4)
    return np.moveaxis(out,0,axis)


def _wind_pose(strength,t,lod):
    cycle = _cycle(strength)
    frame = (t%8)*14
    f = int(frame)
    p = _cubic(*(cycle[(f+i)%FRAMES] for i in (-1,0,1,2)),frame-f)
    if not lod:
        p = _refine(_refine(p,1),0)
    return p * HEIGHT


def _ease(x):
    x = np.clip(x,0,1)
    return x*x*(3-2*x)


def _unfurl(p,t):
    # Gather into accordion pleats at the halyard. Unroll each warp by
    # rotating its tangent toward the simulated one, preserving its length.
    # The release travels from the clips to the outer edge.
    if t >= 4:
        return p
    h,w = p.shape[:2]
    v,u = np.ogrid[0:1:complex(h),0:1:complex(w)]
    s = (u[:,:-1]+u[:,1:])*.5
    t = max(0.,t)
    release = _ease((t-2.70-.57*s)/.73)
    angle = 1.40*np.tanh(3.2*np.sin(tau*(3.5*s+.065*v)+.10*sin(t*3)))
    d = np.diff(p,axis=1)
    yaw = angle + release*(np.arctan2(d[:,:,1],d[:,:,0])-angle)
    slope = np.arctan2(d[:,:,2],np.hypot(d[:,:,0],d[:,:,1]))
    pitch = -.18 + release*(slope+.18)
    length = (1-release)*HEIGHT*1.5/(w-1)+release*np.linalg.norm(d,axis=2)
    step = np.stack((np.cos(pitch)*np.cos(yaw), np.cos(pitch)*np.sin(yaw),
                     np.sin(pitch)),axis=-1)*length[...,None]
    return np.concatenate((p[:,:1],p[:,:1]+np.cumsum(step,axis=1)),axis=1)


def _set_mesh(o,p):
    o.data.vertices.foreach_set('co',np.ascontiguousarray(p,dtype='f').ravel())
    o.data.update()


def pole(strength='breeze',lod=0):
    """Grounded flagstaff. Example: mast=pole('fresh'); S.live(lambda t: wind(t,mast))."""
    parts = _mast(lod)
    cloth = _cloth('SG • national flag',_wind_pose(strength,0,lod),_print(lod=lod))
    cloth.location = (TACK,-.006,0)
    head = _family(_clips(lod)+[cloth],'hoisting assembly')
    head.location.z = HEAD
    root = _family(parts+[head],'white flagstaff')
    root['sg_kind'],root['sg_strength'],root['sg_lod'] = 'pole',strength,lod
    root['sg_cloth'],root['sg_head'] = cloth,head
    return root


def raise_flag(t,root=None,strength='breeze',lod=0):
    """Four beats from gathered to flying. Reuse root to seek an existing pole.
    Python reserves 'raise', so call raise_flag(t, mast) or getattr(flags,'raise')(t).
    """
    if root is None:
        root = pole(strength,lod)
    p = _wind_pose(root['sg_strength'],t,root['sg_lod'])
    # Even at the start, the lower shackle sits above the cleat.
    low = 1.10
    root['sg_head'].location.z = low+(HEAD-low)*_ease(t/3.42)
    _set_mesh(root['sg_cloth'],_unfurl(p,t))
    return root


globals()['raise'] = raise_flag


def _wood():
    m = K.mat('SG • birch','#DCB576',rough=.62,ao=.1,ao_dist=.004,spec=.30)
    if m.get('grain'):
        return m
    m['grain'] = True
    nodes,link = m.node_tree.nodes,m.node_tree.links.new
    scale = nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (340,340,8)
    link(nodes.new('ShaderNodeTexCoord').outputs['Object'],scale.inputs[0])
    wood = nodes.new('ShaderNodeTexNoise')
    wood.inputs['Scale'].default_value = 1.8
    wood.inputs['Detail'].default_value = 3
    link(scale.outputs[0],wood.inputs[0])
    col = nodes.new('ShaderNodeValToRGB')
    for stop,value,shade in zip(col.color_ramp.elements,(.24,.78),('#BC8953','#F8DA9C')):
        stop.position,stop.color = value,K.rgba(shade)
    link(wood.outputs[0],col.inputs[0])
    bsdf = nodes.get('Principled BSDF')
    link(col.outputs[0],bsdf.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .16
    bump.inputs['Distance'].default_value = .0005
    link(wood.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bsdf.inputs['Normal'])
    return m


def toothpick(lod=0):
    """A keepsake paper pick. Point at the origin, .39 high, allow .08 to insert."""
    stem = K.lathe([(0,0),(.0009,.002),(.0055,.063),(.006,.076),(.006,.384),
                    (.0054,.386),(0,.386)],_wood(),8 if lod else 32,name='SG • birch pick')
    # Thin folded paper, softly bowed above the tapered stick. The two
    # leaves pinch together just beyond the round fold.
    v,u = np.mgrid[0:1:complex(5 if lod else 17),0:1:complex(13 if lod else 49)]
    x = .197*u
    y = -.0005-.0068*np.exp(-u*20)+.006*np.sin(4.4*u)*u+.003*u*v
    z = .39-(1-v)*.197/1.5-.004*u*u
    sheet = _cloth('SG • paper pennant',np.stack((x,y,z),-1),_print(True,lod),0 if lod else .0011)
    wrapper = K.lathe([(.0058,.259),(.0067,.259),(.0067,.32433),(.0067,.390),(.0058,.390),(.0058,.32433)],
                      K.mat('SG • folded edge','#FCF9F0',rough=.68,ao=.1),
                      8 if lod else 24,name='SG • fold')
    wrapper.data.materials.append(K.mat('SG • red paper fold','#EF3340',rough=.68,ao=.1))
    for f in wrapper.data.polygons:
        if f.center.z>.3245:
            f.material_index = 1
    return _family([stem,sheet,wrapper],'paper flag pick')


def _hanging(lod,phase,t,rail):
    """Local coordinates in flag widths, top edge along X, bottom free.
    A travelling gust meets the corners at different times. At the HDB
    a wall limits inward movement, but the bottom hem can billow out.
    """
    h,w = ((5,7) if lod else (17,25))
    v,u = np.mgrid[1:0:complex(h),0:1:complex(w)]
    gust = tau*(t%8)/8
    a = 2*gust - phase - 1.2*u
    roll = .012*np.sin(11*u+phase-2.4*v)+.005*np.cos(24*u+1.2*v)
    if rail:
        # A pair of ties spaced just under a cloth width apart. The short
        # diagonal creases start at the ties, as in refs/flags/pole.jpg.
        sag = .026*np.sin(pi*u)
        crease = .011*np.sin((np.minimum(u,1-u)-.49*v)*32)*np.exp(-1.9*v)
        bow = .041 + .019*np.sin(a) + .009*np.cos(3*a-4*v)
        y = -v*bow - (roll+crease)*(sag*18+v*.78)
        x = (u-.5)*(.987-.013*v) + .007*v*np.sin(a+v)
        z = -sag-(2/3)*v+.005*v*np.cos(9*u+phase)
    else:
        theta = .27 + .19*np.sin(a) + .13*np.cos(gust+phase-2.4*u)
        theta += .09*np.cos(4*gust-2*phase+3*v-4*u)
        y = v*((2/3)*np.sin(theta)+1.6*roll)
        x = (u-.5)*(.995-.02*v)+.044*v*np.sin(gust-phase-.7*v)
        z = -(2/3)*v*np.cos(theta) + .013*v*v*np.sin(5*u+2*gust-phase)
    return np.stack((x,y,z),axis=-1)


def _pennants(settings,rail,lod):
    # Reuse a handful of cloth patterns, phase-offset at the mounting
    # points. Only a master needs a mesh update to move all its copies.
    masters,parts = {},[]
    for loc,tilt,width,pattern in settings:
        if pattern not in masters:
            angle = pattern*1.22
            o = _cloth('SG • corridor flag' if rail else 'SG • street flag',
                       _hanging(lod,angle,0,rail),_print(lod=lod))
            o['sg_phase'] = angle
            masters[pattern] = o
        else:
            o = K.link(masters[pattern].copy())
            del o['sg_phase']
        parts.append(K.at(o,loc,(0,tilt,0),width))
    return parts


def parapets(n=3,floor=7,seed=9,lod=0):
    """n flags starting on zero-based floor 7 of hdb.build()'s slab.
    Parent the result to S.bring('hdb'), with no further offset. Spill to
    adjacent floors after three per row, leaving at least two bays clear.
    """
    # hdb imports facade_soup as a sibling. Match film's module search
    # path when a board tool calls this without importing film first.
    if str(BASE/'models') not in sys.path:
        sys.path.append(str(BASE/'models'))
    from models.hdb import WASH
    import random
    # Leaf-material bounds at the rail of the current hdb-slab mesh.
    planters = {(0,2),(2,1),(3,1),(5,1),(6,4),(9,1),(9,2),(10,4)}
    if floor not in range(11) or n<0:
        raise ValueError('floor must be 0..10 and n nonnegative')
    rng = random.Random(seed)
    layout = []
    for level in sorted(range(11),key=lambda f:abs(f-floor)):
        bays = [b for b in range(5) if (level,b) not in WASH and (level,b) not in planters]
        rng.shuffle(bays)
        if len(bays)>=3 and max(bays[:3])-min(bays[:3])==2 and len(bays)>3:
            bays[1],bays[3] = bays[3],bays[1]
        for bay in sorted(bays[:min(3,n-len(layout))]):
            x = .405-.365+.136*(bay+.5)+rng.uniform(-.011,.011)
            z = .034+.115+level*.0775+.037
            layout.append(((x,-.070,z-.0005),rng.uniform(-.02,.02),
                           rng.uniform(.060,.067),(level+bay*3)%5))
        if len(layout)==n:
            break
    if len(layout)!=n:
        raise ValueError(f'At most {len(layout)} flags fit the free bays')
    parts = _pennants(layout,True,lod)
    if parts and not lod:
        # Tie loops reach back over the existing horizontal rail at y=-.062.
        cord = _metals()[-1]
        ties = O.bars([([(0,0,0),(0,.007,.002),(0,.009,.0015),
                         (0,.009,-.001),(0,.007,-.001),(0,0,-.0015)],.00032)],
                      cord,6,'SG • corridor tie')
        locs = [((x+sg*w*.49,-.070,z-sg*w*.49*sin(tilt)),0,1)
                for (x,y,z),tilt,w,i in layout for sg in (-1,1)]
        parts += [K.at(ties,locs[0][0])]+K.copies(ties,locs[1:])
    root = _family(parts,'corridor display')
    root['sg_kind'],root['sg_lod'] = 'rail',lod
    return root


def string(n=7,span=2.55,height=1.25,sag=.19,lod=0):
    """Between two attachments at (±span/2,0,height). Origin on ground below centre."""
    if n<1 or span<=0 or sag<0 or sag>.22*span:
        raise ValueError('Positive span and count required, sag in [0,.22*span]')
    width = .72*span/n
    if height-sag <= width*.78:
        raise ValueError('Raise the cord to keep every flag clear of the ground')
    # Shallow parabolic cable. Straight sections run through the sewn
    # headings. Sample both corners so every top edge stays on its cord.
    def z(x):
        return height-sag*(1-(2*x/span)**2)
    layout,points = [],[(-span/2,0,height)]
    for j in range(n):
        center = span*((j+.5)/n-.5)
        angle = np.arctan(8*sag*center/span**2)
        a,b = center-.5*width*cos(angle),center+.5*width*cos(angle)
        points.extend([(a,0,z(a)),(b,0,z(b))])
        layout.append(((center,0,(z(a)+z(b))/2),-angle,width,j%5))
    points.append((span/2,0,height))
    parts = _pennants(layout,False,lod)
    rope = _metals()[-1]
    parts.append(O.bars([(points,.0035)],rope,5 if lod else 10,'SG • bunting cord'))
    if not lod:
        end = O.bars([([(0,.009*cos(a),.009*sin(a)) for a in np.arange(14)*tau/14],.0035,True),
                      ([(0,-.009,0),(0,-.003,-.004),(0,0,0),(0,0,-.029)],.003)],
                     rope,8,'SG • cord eye')
        parts += [K.at(end,points[0])]+K.copies(end,[(points[-1],0,1)])
    root = _family(parts,'street bunting')
    root['sg_kind'],root['sg_lod'] = 'cord',lod
    return root


def wind(t,root,strength=None):
    """Pure seek, beats, also works on negative handles and subframes.
    Use S.live(lambda t: flags.wind(t,root)) in film.py shots.
    """
    kind,lod = root['sg_kind'],root['sg_lod']
    if kind=='pole':
        root['sg_head'].location.z = HEAD
        _set_mesh(root['sg_cloth'],_wind_pose(strength or root['sg_strength'],t,lod))
    else:
        for o in root.children:
            if 'sg_phase' in o:
                _set_mesh(o,_hanging(lod,o['sg_phase'],t,kind=='rail'))
    return root


def build(strength='breeze',lod=0):
    return pole(strength,lod)
