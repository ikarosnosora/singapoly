"""Close work on the Sports Hub for shot 60. Everything uses the coordinates
of the placed stadium. The dome, moving leaves, tiers, aisles, track, fence,
finish arch and main screen are the parts from models/stadium.py.
"""
from math import cos, sin, pi, radians, sqrt, acos
import numpy as np
import bpy
from kit import link, mat
from facade_soup import Soup
import stadium as hub


def part(root, name):
    return next(o for o in root.instance_collection.objects if o.name.split('.')[0] == name)


def seats(root):
    # The two six-sided faces are the front and back of each tip-up shell.
    # Mount each spectator over the pan, never in the aisles or on the steps.
    me = part(root, 'stadium-seats').data
    verts = np.empty((len(me.vertices), 3), 'f')
    me.vertices.foreach_get('co', verts.ravel())
    offsets = np.empty(len(me.polygons), 'i')
    me.polygons.foreach_get('loop_start', offsets)
    faces = np.flatnonzero(np.diff(offsets) == 6)[::2]
    index = np.empty(len(me.loops), 'i')
    me.loops.foreach_get('vertex_index', index)
    backs = verts[index[offsets[faces, None]+np.arange(6)]]
    foot = backs[np.arange(len(faces))[:, None], backs[:,:,2].argsort()[:,:2]].mean(1)
    inset = foot[:,:2] / np.linalg.norm(foot[:,:2], axis=1)[:,None]
    foot[:,:2] -= inset * .005
    foot[:,2] += .005
    return foot


def spectators(S, root):
    """Tiny lacquered people. One pair of poses per bank, on a slight
    diagonal so the lower tier leads its neighbours in the gallery."""
    rng = np.random.default_rng(6034)
    p = seats(root)
    p = p[rng.random(len(p)) < .82]
    n = len(p)
    size = rng.uniform(.85, 1.12, (n,1,1))
    p[:,:2] += rng.normal(0, .00062, (n,2))
    # Octahedra with full shoulders and narrower heads. Leave enough red
    # and ivory in the shirts that the seat mosaic survives at phone size.
    paint = [mat('Kallang • fans', c, rough=.65, ao=0, glow=c, glow_k=.29)
             for c in ('#CE3639','#FBF1DA','#90313B','#204969','#EE9358',
                       '#79B7C9','#45A895','#402C30','#BD724C','#E8AB82')]
    shirt = rng.choice(7, n, p=[.36,.17,.14,.11,.075,.075,.07])
    shirt[(p[:,2] > .235) & (rng.random(n) < .51)] = 1
    cap = rng.choice([0,1,7,8,9], n, p=[.18,.13,.27,.2,.22])
    bead = np.array([(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,1),(0,0,-1)], 'f')
    tris = [(i,(i+1)%4,4) for i in range(4)] + [((i+1)%4,i,5) for i in range(4)]
    def poses(cheer):
        # The hip stays put. The arms start alongside the body and turn
        # up and out, carrying the shirt colour into the crest.
        v = []
        for x,z,sx,sy,sz in ((0, .006+.005*cheer, .0077,.006,.008+.005*cheer),
                            (0, .016+.010*cheer,.005,.005,.0052),
                            (-1,.006+.016*cheer,.0019,.002,.0055),
                            (1,.006+.016*cheer,.0019,.002,.0055)):
            a = bead * (sx,sy,sz) + (x*(.006+.0015*cheer),0,z)
            if x: a[:,0] += x * bead[:,2] * (.005*cheer-.002)
            v.append(a)
        return np.concatenate(v)
    rest = poses(0)
    delta = (poses(1)-rest) * rng.uniform(.73, 1.12, (n,1,1))
    # Build the triangulation once for each sector with bulk mesh writes.
    sector = np.clip(((p[:,0]-.48*p[:,2]+1.36)*8).astype(int),0,19)
    keys = []
    for j in np.unique(sector):
        group = sector == j
        count = int(group.sum())
        positions = p[group,None,:]+size[group]*rest
        indices = np.arange(count*4)[:,None,None]*6 + np.array(tris)
        colors = np.repeat(np.column_stack((shirt[group],cap[group],shirt[group],shirt[group])), 8)
        me = bpy.data.meshes.new('Kallang • bank')
        me.vertices.add(count*24)
        me.vertices.foreach_set('co', positions.astype('f').ravel())
        me.loops.add(indices.size)
        me.loops.foreach_set('vertex_index', indices.astype('i').ravel())
        me.polygons.add(indices.size//3)
        me.polygons.foreach_set('loop_start', np.arange(0,indices.size,3,dtype='i'))
        for m in paint: me.materials.append(m)
        me.polygons.foreach_set('material_index', colors.astype('i'))
        me.polygons.foreach_set('use_smooth', np.ones(colors.size,bool))
        me.update()
        o = S.track(link(bpy.data.objects.new(me.name,me)))
        o.parent = root
        o.shape_key_add(name='Seated')
        key = o.shape_key_add(name='Standing')
        key.data.foreach_set('co', (positions+size[group]*delta[group]).astype('f').ravel())
        keys.append((key, (19-int(j))*.52))
    print(f'Kallang • {n} spectators in {len(keys)} banks', flush=True)

    def wave(f):
        for key, delay in keys:
            phase = (f-14-delay)/6.2
            key.value = sin(pi*phase)**2 if 0 < phase < 1 else 0.
    return wave


def dress(root):
    """Draw the running rails on the horseshoe, rim lights and external
    struts over the horizontal blades. Compare refs/claude/stadium/nat01,
    hub05 and nat05. The ETFE leaves stay parked for the whole shot."""
    s = Soup(6061)
    cold = mat('Kallang • rail', '#6B8094', rough=.36, metal=.52, ao=0)
    pearl = mat('Kallang • strut', '#FCF7EC', rough=.34, coat=.35, ao=.28, ao_dist=.045)
    dark = mat('Kallang • housing', '#2E3749', metal=.37, rough=.49, ao=0)
    led = mat('Kallang • flood', '#FFF8E2', glow='#FFF3DE', glow_k=4.8, ao=0)
    up = (0,0,1)
    for sign in (-1,1):
        # Raised seam and the bogie track just outside each white arch.
        x = sign*(hub.XO+.038)
        R = hub.RS+.012
        path = [hub.sph(x, acos(y/sqrt(R*R-x*x)), R)
                for y in np.linspace(-1.318,.64,60)]
        s.sweep(path,[hub.up(p) for p in path],.017,.012,cold)
        for p in path[1::4]:
            s.box((.031,.014,.010),p,pearl,.0012)
        # Fan of exposed steel over the skirt, feet on the outer apron.
        for deg in (30,48,66,84,102):
            a = radians(deg)
            def edge(angle, fraction):
                z = hub.BZ+(hub.skirt(angle)-hub.BZ)*fraction
                r = hub.rad(z)+.019
                return sign*r*sin(angle), -r*cos(angle), z
            for d in (-8,8):
                line = [edge(a+radians(d*u),u) for u in np.linspace(0,1,9)]
                s.sweep(line,[hub.up(p) for p in line],.012,.013,pearl)
            s.box((.045,.047,.025), edge(a,0),cold,.004,a*sign)
        # Paired lamps under the two long trusses. A black back plate
        # separates the warm lenses from the white roof.
        for y in np.linspace(-.98,.44,12):
            x = sign*(hub.XO-.041)
            z = hub.CZ + sqrt((hub.RS-.106)**2-x*x-y*y)
            s.rod((x,y,z), (sign*hub.XO,y,z+.045), .0035,cold,6)
            s.box((.028,.078,.019),(x,y,z-.008),dark,.003)
            for k in (-1,0,1):
                s.rod((x,y+k*.023,z), (x-sign*.012,y+k*.023-.006,z-.016), .009,led,10)
    # Diagonal bands of abstract light on the existing jumbotron and two
    # shorter boards. No numbers, logos or timing display.
    glass = [mat('Kallang • video',c,rough=.36,ao=0,glow=c,glow_k=1.45)
             for c in ('#1A3E77','#2755A0','#287CCB','#41AFDF','#81D5E6','#FFF4D4')]
    x,y,z = hub.SCREEN
    for side in (-1,0,1):
        w,h = (.22,.056) if side else (.317,.096)
        x0,y0,z0 = x+side*.346, y+(.035 if side else 0), z+(.023 if side else .011)
        if side:
            s.box((w+.014,.014,h+.012),(x0,y0+.008,z0-.006),dark,.002)
            for d in (-.08,.08):
                s.rod((x0+d,y0+.006,z0+h),(x0+d,y0+.034,z0+h+.084),.0028,cold)
        def panel(u,v):
            return x0+w*(u-.5), y0-.004-h*v*.0875, z0+h*v
        for i in range(30):
            for j in range(7):
                u = i/30+.019*j+.14*side+.18*cos(i*.13+j*.31)
                col = int(3+2.88*sin(u*6.6))
                s.poly([panel((i+a)/30,(j+b)/7) for a,b in ((0,0),(1,0),(1,1),(0,1))],glass[col])
    # Each second lane has a slightly deeper blue beneath the white seams.
    ink = mat('Kallang • lanes','#2D6BB3',rough=.74,ao=0)
    for lane in (0,2,4):
        r = .335+.0205*lane
        a,b = [[(x,y,hub.BZ+.0046) for x,y in hub.loop(.33,rad)] for rad in (r,r+.0205)]
        s.strip(b,a,[up]*len(a),[up]*len(a),ink,True)
    for lamp in root.instance_collection.objects:
        if lamp.name.startswith('stadium-light-') and 'full' in lamp:
            lamp.data.energy = lamp['full']*(.96 if 'end' in lamp.name else .64)
    obj = s.done('Kallang • roof rails, lamps and videowalls')
    obj.parent = root


def approach(S, ribbon, z, start_tile, plant_tile):
    """A blue roll of felt laid over the last porcelain tiles. The feet of
    the interlocking rails sit on the concrete bed outside the brass trim."""
    import island
    import skin
    from functools import lru_cache
    ribbon = lru_cache(maxsize=None)(ribbon)
    from kit import mesh
    s = Soup(6062)
    hem = mat('Kallang • binding','#1C467F',rough=.78,sheen=.16,ao=.14)
    ice = mat('Kallang • thread','#CCE7F9',rough=.69,ao=0)
    pile = mat('Kallang • felt','#2A6FC1',rough=.9,sheen=.28,bump=.14,bump_scale=410,ao=.33,ao_dist=.044)
    silver = mat('Kallang • tube','#D6DDD9',rough=.34,metal=.52,ao=.16)
    rubber = mat('Kallang • foot','#374354',rough=.6,ao=.25)
    gold = mat('Kallang • ferrule','#DCAC59',metal=.66,rough=.3,ao=0)
    cloth = [mat('Kallang • bunting',c,rough=.72,sheen=.22,ao=0) for c in island.ENAMEL]
    for m in cloth: skin.canvas(m,.33,(1.,.91,.78))
    start,end = plant_tile-1.43,plant_tile+.64
    def point(t,x,h):
        u,v,a = ribbon(t)
        return u-x*sin(a), v+x*cos(a), h
    # The tape is woven into the carpet. Continuous shoulders roll beneath
    # the hem, leaving the coloured tile edges exposed.
    cross = [(-.285,-.007,hem),(-.285,-.003,hem),(-.282,0,hem),(-.271,0,hem),
             (-.264,0,ice),(-.259,0,pile),(-.256,0,ice)]
    profile = cross + [(-x,d,m) for x,d,m in cross[::-1]]
    rows = []
    for t in np.linspace(start,end,85):
        rows.append([point(t,x,z+d) for x,d,m in profile])
    for a,b in zip(rows,rows[1:]):
        for k,(_,_,m) in enumerate(profile[1:],1):
            s.poly([a[k-1],b[k-1],b[k],a[k]],m if k<len(cross) else pile if k==len(cross) else profile[k-1][2])
    for row in (rows[0],rows[-1]):
        s.poly(row[::-1] if row is rows[0] else row,hem)
    # Galvanised tube and turned brass catches. Leave the city side open
    # from the plant onwards so that the airborne coin clears everything.
    flags = []
    for sign in (-1,1):
        n = 5 if sign<0 else 8
        side = sign*.399
        for k in range(n):
            t = start+.304*k
            a,b = t+.012,t+.294
            floor = z-.089
            def r(v,h,ox=0):
                return point(v,side+ox,floor+h)
            for v in (a,b):
                s.rod(r(v,.006),r(v,.175),.0054,silver)
                s.rod(r(v,.156),r(v,.168),.0065,gold)
                s.beam(r(v,.005,-.035),r(v,.005,.035),.017,.010,rubber)
            for h in (.107,.174): s.rod(r(a,h),r(b,h),.0052,silver)
            for v in np.linspace(a,b,10)[1:-1]:
                s.rod(r(v,.107),r(v,.174),.0029,silver,6,caps=False)
            if k not in ((1,3,4) if sign<0 else (1,7)): continue
            pole = .31 if sign>0 else .342 if k%2 else .294
            s.rod(r(b,.173),r(b,pole),.0049,silver)
            s.rod(r(b,pole-.004),r(b,pole+.006),.0071,gold)
            # Two orthogonal modes of the same cloth wave. The pole edge
            # is pinned and the free tip catches the wake a little later.
            px,py,pz = r(b,pole-.009)
            angle = ribbon(b)[2]+pi+.18*sign
            uvs = [(i/16,j/4) for i in range(17) for j in range(5)]
            def cloth_pose(phase,wind):
                return [(.005+.138*u,
                         u*(.012+.026*wind)*sin(6.4*u-1.6*v+phase),
                         -.082*v*(1-.53*u)-.028*u+.022*wind*u*cos(5*u+phase)) for u,v in uvs]
            faces = [(i,i+5,i+6,i+1) for i in range(80) if i%5!=4]
            o = mesh('Kallang • pennant',cloth_pose(0,0),faces,cloth[0 if sign>0 else (k+4)%5],sm=80)
            o.location = px,py,pz
            o.rotation_euler.z = angle
            o.shape_key_add(name='Still')
            keys = []
            for j in range(2):
                key = o.shape_key_add(name='Wind')
                key.slider_min = -1
                for v,p in zip(key.data,cloth_pose(j*pi/2,1)): v.co = p
                keys.append(key)
            flags.append((keys,b,sign))
            S.track(o)
    s.done('Kallang • marathon carpet and railings')

    def flutter(f):
        for (first,second),t,sign in flags:
            d = f - min(15.4, (t-start_tile)*14/(plant_tile-start_tile))
            gust = max(0., 1.-abs(d-2.8)/7.5)
            w = .18+.77*gust
            phase = -.49*f+3.5*t+sign+.9*gust
            first.value,second.value = w*cos(phase), w*sin(phase)
    return flutter
