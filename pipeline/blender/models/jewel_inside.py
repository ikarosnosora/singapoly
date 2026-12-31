"""Jewel, from the garden rather than from the island. One unit = 1 m.
From blender/: python -m models.jewel_inside
Build once. The library contains a complete still fall plus the movable
train. Live playback uses the small cross-section cache in fx.jewel.
"""
from pathlib import Path
import time
import math
import random
import numpy as np
import bpy
from mathutils import Vector
from kit import (OUT, TAU, alive, at, box, cyl, group, lathe, link, loft, mat,
                 mesh, reset, retire, tube)
from models.transit_parts import (arc_block, bush, join, pane, spline, tree)
from math import cos, sin, pi

DECK = 5.4
TRACK = 12.0
BRIDGE = 13.0
ANGLE = -.17


def circle(r, z, n=144):
    return [(r*cos(i*TAU/n), r*sin(i*TAU/n), z) for i in range(n)]


def trim(name, r, z, radius, material):
    return tube(circle(r,z), radius, material, cyclic=True, smooth_path=False, name=name)


def frame(name, v, edges, width, depth, material):
    """An extruded rectangular section for each chord. The deep edge
    faces the inside of the roof, with a little flange on both sides."""
    a,b = np.array(v)[np.asarray(edges)].transpose(1,0,2)
    def unit(x):
        return x/np.maximum(1.e-7,np.linalg.norm(x,axis=1,keepdims=True))
    axis = unit(b-a)
    mid = (a+b)*.5
    radial = mid.copy()
    radial[:,2] = 0
    normal = unit(mid-unit(radial)*37.-np.array([0,0,28]))
    side = unit(np.cross(axis,normal))
    up = unit(np.cross(side,axis))
    w = np.asarray(width)[:,None]
    a,b = a-.43*w*axis,b+.43*w*axis
    vertices = np.stack([p+side*x*w+up*z*w for p in (a,b)
                         for x,z in ((-.5,-depth),(.5,-depth),(.5,0),(-.5,0))],1)
    f = np.array([(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    faces = (f[None]+8*np.arange(len(a))[:,None,None]).reshape(-1,4)
    me = bpy.data.meshes.new(name)
    me.from_pydata(vertices.reshape(-1,3).tolist(),[],faces.tolist())
    me.materials.append(material)
    me.update()
    return link(bpy.data.objects.new(name,me))


def roof(steel, dark, gold):
    profile = spline([(r,0,z) for r,z in [(5.1,40.59),(6.7,42.66),(10,45.92),
                    (16,50.24),(24,53.30),(34,54.92),(44,54.43),(52,51.92),
                    (59,46.1),(63,36.0),(65,23.),(65,8.),(64,0)]], 1500)
    path = [profile[0]]
    count = [28]
    index = 0
    # The circumference doubles twice before the crest. Split the
    # triangles only at those two rings, with no T joints in the glass.
    while index < len(profile)-1:
        n = 28 if path[-1].x < 10.6 else 56 if path[-1].x < 23.9 else 112
        step = TAU*path[-1].x/n*.91
        index = min(len(profile)-1, index+round(step/(profile[1]-profile[0]).length))
        if index > len(profile)-10:
            index = len(profile)-1
        path.append(profile[index])
        count.append(n)
    v,f = [],[]
    for i,(p,n) in enumerate(zip(path,count)):
        shift = i*.5
        if i and n != count[i-1]:
            shift = previous*2
        elif i:
            shift = previous+.5
        previous = shift
        cur = np.arange(len(v),len(v)+n)
        v.extend((p.x*cos((j+shift)*TAU/n),p.x*sin((j+shift)*TAU/n),p.z)
                 for j in range(n))
        if i:
            for j, k in enumerate(prev):
                nxt = prev[(j+1)%len(prev)]
                if n==len(prev):
                    f.extend(((k,cur[j],nxt),(k,cur[j-1],cur[j])))
                else:
                    f.extend(((k,cur[j*2+1],nxt),(k,cur[j*2],cur[j*2+1]),
                              (nxt,cur[j*2+1],cur[(j*2+2)%n])))
        prev = cur
    glass = [pane('Jewel skylight '+str(i), tint, base=.073, rough=.035,
                  body=.018*i, body_color='#C4E4E7') for i,tint in enumerate(
              ((.94,.99,1.),(.82,.93,.98),(.76,.91,.94),(.93,.97,.97)))]
    shell = mesh('Doubly curved glazing',v,f,glass[0],0)
    for m in glass[1:]:
        shell.data.materials.append(m)
    rng = random.Random(43)
    for poly in shell.data.polygons:
        poly.material_index = rng.choice((0,0,0,1,1,2,3))
    edges = sorted({tuple(sorted((a,b))) for t in f for a,b in zip(t,t[1:]+t[:1])})
    w = [.060+.025*math.dist(v[a],v[b]) for a,b in edges]
    frame('Triangular roof chords',v,edges,w,1.72,steel)
    # The dark spill lip is interrupted by a thin warm slot reflected in
    # the first few millimetres of the curtain and in the glass below it.
    lathe([(4.68,40.), (5.21,40.), (5.32,40.14), (5.29,40.62),
           (5.12,40.81), (4.74,40.77),(4.68,40.51)], dark,192,name='Weir')
    trim('Oculus wash',4.69,40.02,.053,gold)
    trim('Polished lip',5.25,40.14,.049,steel)
    trim('Weir crown',4.89,40.77,.064,steel)
    for j in range(12):
        a = TAU*(j+.5)/12
        for d in (-.103,.103):
            tube([(38*cos(a),38*sin(a),21.7),
                  (36*cos(a+d),36*sin(a+d),54.9)],.214,steel,
                  smooth_path=False,name='Forked pier')


def basin(steel, dark, gold):
    glaze = mat('Jade reflecting pool','#183735',rough=.076,coat=.97,
                coat_rough=.04,bump=.17,bump_scale=3.,ao=0)
    lip = mat('Basalt coping','#24363A', rough=.23,coat=.65)
    bell = mat('Crystal bell','#D6F7FA',rough=.062,trans=.93,ior=1.48,ao=0)
    floor = mat('Travertine','#D9C9AF',rough=.35,coat=.42,coat_rough=.24,
                bump=.095,bump_scale=2.,ao=0)
    lathe([(10.8,-.23),(65,-.23),(65,0),(10.8,0)],floor,192,name='Concourse')
    lathe([(7.25,-.38),(11.25,-.38),(11.25,.36),(7.25,.36)],dark,192,name='Black well')
    lathe([(7.38,.34),(11.18,.34),(11.18,.47),(7.38,.47)],glaze,192,name='Pool')
    lathe([(11.13,-.06),(11.6,-.06),(11.6,.46),(11.51,.54),(11.16,.54),
           (11.13,.49)],lip,192,name='Coping')
    lathe([(4.98,-6.),(5.19,-6.),(5.35,-3.),(5.8,-1.16),(6.44,-.25),
           (7.52,.39),(7.50,.49),(7.31,.49),(6.24,-.08),(5.59,-1.02),
           (5.14,-2.88)],bell,192,name='Acrylic funnel')
    trim('Well rim',7.38,.45,.034,gold)
    trim('Hand rail',11.43,1.29,.035,steel)
    loft([circle(11.44,z) for z in (.51,1.27)],
         pane('Pool guard',base=.10),caps=False,name='Glass balustrade')
    for i in range(48):
        a = i*TAU/48
        cyl(.031,.83,(11.44*cos(a),11.44*sin(a),.48),steel,r=.012,seg=8,name='Stanchion')
    cyl(6.,.6,(0,0,-6.2),mat('Downstairs foam','#D9EEEA',glow='#F2FCFF',
                             glow_k=.52,bump=.44,bump_scale=9.),name='Catch basin')
    for d in (.83,2.0,3.6):
        trim('Stone joint',11.66+d,.001,.022,dark)


def railway(steel, dark, gold):
    # A skew crossing behind the fall. The deck, shoes and the train
    # share one transform, so the wheels stay on their guideway.
    start = set(alive())
    box((86,3.15,1.29),(0,0,-1.29),steel,.17,name='Viaduct')
    box((86,2.82,.31),(0,0,-1.51),dark,.13,name='Underside')
    for y in (-1.38,1.38):
        box((86,.21,.34),(0,y,-.04),dark,.065,name='Rail')
        box((86,.077,.047),(0,y*1.14,-.93),gold,.016,name='Service lamps')
    for x in (-31,-13,13,31):
        cyl(.58,BRIDGE-.86,(x,0,-BRIDGE),steel,top=.75,name='Viaduct support')
        box((2.18,2.31,.55),(x,0,-1.91),steel,.21,name='Headstock')
    for i in range(-20,21):
        box((.034,.023,1.17),(2*i,-1.58,-1.21),dark,r=.008,name='Joint')
    line = group(list(set(alive())-start),'Skytrain crossing',(0,TRACK,BRIDGE),(0,0,ANGLE))
    railcar = mat('Skytrain pearl','#FAF6E9',rough=.25,metal=.21,coat=.66,ao=0)
    glass = mat('Skytrain smoke','#142F41',rough=.12,metal=.31,coat=.8,ao=0,
                glow='#80B8BC',night_glow=.18)
    seam = mat('Door rubber','#48515A',rough=.41,ao=0)
    light = mat('Saloon glass','#5A7B85',rough=.11,coat=1.,ao=0,
                glow='#FFDA95',night_glow=1.65)
    start = set(alive())
    box((8.75,2.46,2.52),(0,0,.26),railcar,.43,seg=6,name='Car')
    box((8.22,2.18,.42),(0,0,.045),dark,.14,name='Bogie')
    box((8.85,2.5,1.47),(0,0,1.04),glass,.31,seg=6,name='Smoked band')
    box((6.73,1.92,.16),(0,0,2.76),steel,.078,name='Air conditioner')
    for side in (-1,1):
        for i in range(8):
            x = (i-3.5)*.955
            box((.84,.048,1.01),(x,side*1.24,1.29),light,.022,name='Window')
            if i in (1,2,5,6):
                box((.82,.04,.7),(x,side*1.233,.44),seam,.016,name='Door')
                box((.75,.046,.63),(x,side*1.242,.47),railcar,.016,name='Panel')
        for y in (-.73,.73):
            box((.12,.37,.18),(side*4.32,y,.84),gold,.055,name='Headlamp')
    car = join(list(set(alive())-start),'Skytrain car')
    cars = [car]
    for side in (-1,1):
        c = link(car.copy())
        c.location.x = side*9.05
        cars.append(c)
    train = group(cars,'Valley shuttle',(-8,0,0))
    train.parent = line


def fronds(seed, leaves, feathery):
    """Arching compound fern or a fan of broad folded banana leaves.
    Each blade has a bowed spine and two independently lit surfaces."""
    rng = random.Random(seed)
    v,f,indices = [],[],[]
    def blade(p,u,w,h,idx,segments=5):
        k = len(v)
        for i in range(segments+1):
            s = i/segments
            side = w*(.018+sin(s*pi)**.69)
            c = p+u*s+Vector((0,0,h*sin(pi*s)))
            curl = Vector((0,0,side.length*.31))
            v.extend((c-side-curl,c,c+side-curl))
            if i:
                j = k+3*i
                f.extend(((j-3,j-2,j+1,j),(j-2,j-1,j+2,j+1)))
                indices.extend((idx,idx))
    for i in range(13):
        a = i*2.39996+rng.uniform(-.2,.2)
        axis = Vector((cos(a),sin(a),0))
        across = Vector((-sin(a),cos(a),0))
        size = rng.uniform(.72,1.12)
        idx = rng.randrange(len(leaves))
        base = axis*.04
        u = (axis*(.35+.66*i/12)+Vector((0,0,.99-.86*i/12)))*size
        h = .26*size
        if not feathery:
            blade(base,u,across*size*.17,h,idx,10)
            blade(base,u,across*.008,h+.006,0,9)
            continue
        blade(base,u,across*.011,h,idx,14)
        for j in range(13):
            s = .06+.069*j
            c = base+u*s+Vector((0,0,h*sin(pi*s)))
            mid = (u+Vector((0,0,h*pi*cos(pi*s)))).normalized()
            for side in (-1,1):
                leaf = (mid*(.27+.42*s)+side*across)*(.15*sin(pi*s)**.65*size)
                blade(c,leaf,mid*.030,.024,idx,3)
    o = mesh('Bird nest' if not feathery else 'Fern',v,f,leaves[0],0)
    for m in leaves[1:]:
        o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index',np.asarray(indices,'i'))
    return o


def forest(steel, dark, gold):
    rng = random.Random(322)
    leaves = [mat('Rain leaf '+str(i),c,rough=.35,coat=.47,coat_rough=.18,
                  var=.27,sss=.055,ao=0,bump=.045,bump_scale=14)
              for i,c in enumerate(('#A3C84F','#6CA840','#327544','#115744',
                                    '#488535','#307F65','#95BB45'))]
    bark = mat('Cinnamon bark','#785640',rough=.76,bump=.25,bump_scale=7.,ao=0)
    vine = mat('Cascading moss','#4A7636',rough=.52,ao=0,var=.24)
    flowers = [mat('Torches '+str(i),c,rough=.48,coat=.30,ao=0,var=.16)
               for i,c in enumerate(('#E84858','#FA9934','#D72E6B'))]
    stone = mat('Limestone','#BCA78F',rough=.46,bump=.11,bump_scale=4.,ao=0)
    wood = mat('Teak','#B57949',rough=.30,bump=.1,bump_scale=14.,coat=.38,ao=0)
    under = mat('Planter shadow','#354F44',rough=.64,ao=0)
    inner = mat('Gallery light','#91543B',rough=.28,glow='#FFB555',glow_k=.21,
                night_glow=2.7,ao=0,var=.24)
    trunks = [tree(9,3.46,leaves[i],bark,i+40,pads=7,leaves=107)
              for i in (4,2,3,6,5)]
    bushes = [bush(1,m,i+45,n=56,leaf=.58) for i,m in enumerate(leaves)]
    blooms = [bush(.46,m,i+8,n=28,leaf=.62) for i,m in enumerate(flowers)]
    ferns = [fronds(321+i,[leaves[j] for j in (0,1,2,4)],True) for i in range(2)]
    fans = [fronds(412+i,[leaves[j] for j in (6,5,2,3,4)],False) for i in range(3)]
    def plant(src,x,y,z,k,tall=1):
        return at(link(src.copy()),(x,y,z),(0,0,rng.random()*TAU),(k,k,k*tall))
    def palm(x,y,z,h):
        lean = rng.uniform(-.85,.85)
        tube([(x,y,z),(x-.24,y,z+h*.42),(x+lean,y,z+h)],h*.016,bark,seg=6,name='Palm stem')
        plant(rng.choice(ferns),x+lean,y,z+h, h*rng.uniform(.33,.43),.61)
    # Warm, glazed gallery bands behind six receding planted shelves.
    for j in range(6):
        z = j*5.4
        lathe([(48,z),(49,z),(49,z+5.4),(48,z+5.4)],under,144,name='Gallery')
        lathe([(46.5,z),(48.3,z),(48.3,z+.61),(46.5,z+.61)],steel,144,name='Soffit')
        for i in range(46):
            a = i*pi/46
            arc_block(47.66,47.97,a,a+.061,3.45,rng.choice([inner,inner,dark]),
                      z=z+.76,r=.04,n=4,name='Gallery glazing')
    for k in range(6):
        r = 15.5+k*5.1
        z = 3.66+k*4.03
        a0,a1 = -1.03+.021*k,pi+1.03-.021*k
        arc_block(r,48,a0,a1,z,under,r=.24,n=136,name='Valley terrace')
        arc_block(r-.24,r+1.14,a0,a1,.52,stone,z-.46,r=.13,n=136,name='Planter rim')
        arc_block(r-.16,r+.38,a0,a1,.074,gold,z-.62,r=.022,n=136,name='Underlight')
        arc_block(r-.72,r+.8,a0,a1,.85,dark,z-1.59,r=.12,n=136,name='Balcony')
        for height in (.27,1.05):
            pts = [((r-.56)*cos(a),(r-.56)*sin(a),z+height)
                   for a in np.linspace(a0,a1,146)]
            tube(pts,.049,steel,seg=6,smooth_path=False,name='Guard')
        for a in np.linspace(a0,a1,64):
            x,y = (r-.56)*cos(a),(r-.56)*sin(a)
            cyl(.049,1.88,(x,y,z-.78),steel,r=.015,seg=8,name='Baluster')
        for i in range(round(3.6*r)):
            a = rng.uniform(a0,a1)
            x,y = r*cos(a),r*sin(a)
            plant(rng.choice(bushes),x,y,z+.30,rng.uniform(.62,1.72))
            if rng.random()<.61:
                plant(rng.choice(bushes),x*.98,y*.98,z-.58,.69,rng.uniform(1.4,3.7))
            if rng.random()<.31:
                plant(rng.choice(blooms),x*.97,y*.97,z+.7,rng.uniform(.67,1.48))
        for i in range(round(1.28*r)):
            a = rng.uniform(a0,a1)
            x,y = (r+2.32)*cos(a),(r+2.32)*sin(a)
            # Leave a real gap between the canopy and the train.
            if abs(y-TRACK-x*math.tan(ANGLE)) < 5.3 and z<17:
                continue
            h = rng.uniform(6.8,13.4) if k<4 else rng.uniform(8.7,16.2)
            if rng.random()<.22:
                palm(x,y,z,h)
            else:
                plant(rng.choice(trunks),x,y,z,h/9,rng.uniform(.87,1.28))
        for i in range(round(1.4*r)):
            a = rng.uniform(a0,a1)
            plant(rng.choice(fans),(r+.44)*cos(a),(r+.44)*sin(a),z,rng.uniform(1.16,2.63))

    # The front looking-out terrace, raised just above the train of
    # dark foliage. Fine planks, bullnose, inset strip of brass at the edge.
    box((20.,11.,DECK-.16),(0,-22.,0),stone,.25,name='Lookout')
    for j in range(32):
        box((20.,.336,.17),(0,-16.68-j*.343,DECK-.17),wood,.025,name='Teak board')
    box((19.85,.087,.03),(0,-16.74,DECK-.02),gold,.012,name='Bronze inlay')
    box((20.1,.25,.31),(0,-16.47,DECK-.31),steel,.097,name='Nosing')
    for side in (-1,1):
        for i in range(24):
            x,y = side*rng.uniform(6.4,10.1), rng.uniform(-24,-16.9)
            plant(rng.choice(fans+ferns),x,y,DECK,rng.uniform(.65,2.31))
        for i in range(12):
            x,y = side*rng.uniform(2.,6.8),rng.uniform(-28.,-25.)
            plant(rng.choice(ferns+fans),x,y,DECK-.2,rng.uniform(1.6,3.7))
        for k in range(9):
            x = side*rng.uniform(10.,15.)
            y = rng.uniform(-17.,-7.)
            palm(x,y,0,rng.uniform(10,20))
            plant(rng.choice(trunks),x,y,0,rng.uniform(.8,1.2))
    for o in trunks+bushes+blooms+ferns+fans:
        retire(o)


def build():
    steel = mat('Porcelain steel','#E2E9E2',rough=.32,metal=.14,coat=.29,ao=0)
    dark = mat('Gunmetal','#30414B',rough=.27,metal=.45,coat=.32,ao=0)
    gold = mat('Honey slots','#FCE8C0',rough=.34,glow='#FFD078',
               glow_k=.44,night_glow=4.8,ao=0)
    roof(steel,dark,gold)
    basin(steel,dark,gold)
    railway(steel,dark,gold)
    forest(steel,dark,gold)
    return alive()


if __name__ == '__main__':
    start = time.monotonic()
    reset()
    build()
    from fx import jewel
    jewel.water_meshes()
    target = Path(OUT)/'jewel-inside.blend'
    tmp = target.with_suffix('.tmp.blend')
    bpy.data.libraries.write(str(tmp),set(alive()),fake_user=True,compress=True)
    tmp.replace(target)
    print('Jewel library',len(alive()),'objects',target.stat().st_size//2**20,
          'MiB',round(time.monotonic()-start,2),'s',flush=True)
