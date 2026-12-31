"""Merlion Park, looking out across Marina Bay.

Landmarks measured from the side, from the water and from behind
* Low domed crown, ears almost flush with the swept temples.
* Double-edged arched brows, recessed eyes and a broad saddle to the nose.
* Two full whisker pads, four short whisker ridges, a round corner to the
  mouth, two small canines at either side of the jet and a tucked chin.
* Two long locks meet in a V below the chin. Shorter side locks open a
  window on the scales. The back falls in three overlapping pairs.
* Staggered fans turn through the bend of the tail, reversing up the front.
* The near-circular opening is framed by a scroll of fluted fin rays.
* Rising double fin in front, wave mosaic over a curved masonry quay.

Sculpt coordinates throughout: x across, d forward, h DOWN from the crown,
one thousand units from crown to wave. Convert to board units only at output.
"""
import math
import os
import numpy as np
import bpy
import kit as K

S = .00162
TOP = 2.
PI = math.pi
TAU = 2*PI
sin, cos = np.sin, np.cos


def grid(n):
    return np.linspace(0, 1, n)


def curve(points, t):
    """Cubic interpolation through sections, with one-sided end tangents."""
    a = np.asarray(points, dtype=float)
    v = np.clip(np.asarray(t), 0, 1) * (len(a)-1)
    i = np.minimum(v.astype(int), len(a)-2)
    w = (v-i)[..., None]
    b, c = a[i], a[i+1]
    left = (c - a[np.maximum(i-1, 0)]) * .5
    right = (a[np.minimum(i+2, len(a)-1)] - b) * .5
    return b + w*(left + w*(3*(c-b) - 2*left - right + w*(2*(b-c)+left+right)))


def xyz(x, d, h):
    return np.stack(np.broadcast_arrays(x, d, h), axis=-1)


def board(a):
    return np.asarray(a)*[S, -S, -S] + [0., 0., TOP]


def surface(v, f, mat, name, level=0):
    """All the patches here have consistent winding. Flip closed components
    as necessary before joining them, then upload contiguous quad buffers."""
    v = np.ascontiguousarray(v, dtype='f').reshape(-1,3)
    f = np.ascontiguousarray(f, dtype='i').reshape(-1,4)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.ravel())
    me.loops.add(f.size)
    me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start', np.arange(len(f), dtype='i')*4)
    me.polygons.foreach_set('use_smooth', np.ones(len(f), dtype=bool))
    me.materials.append(mat)
    me.update(calc_edges=True)
    obj = K.link(bpy.data.objects.new(name, me))
    return K.subsurf(obj, level) if level else obj


class Shell:
    """Accumulate closed, rounded lofts. Each end closes across its diameter."""
    def __init__(self):
        self.v, self.f, self.n = [], [], 0

    def add(self, rings, mirror=False):
        a = np.asarray(rings)
        n, m, _ = a.shape
        i = np.arange(n*m).reshape(n,m)
        j = np.roll(i,-1,axis=1)
        f = np.stack((i[:-1], j[:-1], j[1:], i[1:]), axis=-1).reshape(-1,4)
        k = np.arange(m//2-1)
        caps = np.stack((k, m-1-k, m-2-k, k+1), axis=-1)
        f = np.vstack((f, caps, caps[:,::-1]+(n-1)*m))
        v = a.reshape(-1,3)
        aa, bb, cc = v[f[:,0]], v[f[:,1]], v[f[:,2]]
        if (aa*np.cross(bb,cc)).sum()<0:
            f = f[:,::-1]
        # At curved end caps keep the diagonal inside the quad.
        diag = v[f[:,2]]-v[f[:,0]]
        n1 = np.cross(v[f[:,1]]-v[f[:,0]],diag)
        n2 = np.cross(diag,v[f[:,3]]-v[f[:,0]])
        concave = np.sum(n1*n2,axis=1)<0
        f[concave] = np.roll(f[concave],1,axis=1)
        self.v.append(v)
        self.f.append(f+self.n)
        self.n += n*m
        if mirror:
            self.v.append(v*[-1,1,1])
            self.f.append(f[:,[0,3,2,1]]+self.n)
            self.n += n*m

    def finish(self, m, name, level=1):
        return surface(board(np.vstack(self.v)), np.vstack(self.f), m, name, level)


def blend(a, b, r):
    return np.minimum(a,b) - (.25/r)*np.maximum(r-np.abs(a-b),0)**2


def sculpt(x,d,h):
    """Continuous plaster cast. x is the positive half, h grows downwards.
    Sculpt brow and jowl first, then incise the lids, nares and muzzle."""
    def oval(cx,cd,ch,rx,rd,rh,roll=0,lean=0,p=2):
        X = x-cx
        D = d-cd+roll*X
        H = h-ch+lean*(d-cd)
        if p==2:
            return (np.sqrt((X/rx)**2+(D/rd)**2+(H/rh)**2)-1)*min(rx,rd,rh)
        return ((abs(X/rx)**p+abs(D/rd)**p+abs(H/rh)**p)**(1/p)-1)*min(rx,rd,rh)
    def cut(field,tool,r):
        return -blend(-field,tool,r)

    # A low forehead with a flat temple and a high zygomatic ridge.
    f = oval(0,8,134,148,142,130)
    f = blend(f,oval(0,88,91,113,65,70,p=2.35),28)
    f = blend(f,oval(85,74,149,59,66,109,.32,.3,2.3),22)
    f = blend(f,oval(92,127,139,45,30,42,.74,.1),16)
    f = blend(f,oval(0,77,218,103,68,96),26)
    f = blend(f,oval(0,88,314,62,57,77),19)
    # The chin sits behind a thick, turned-out lip. Its lower plane is
    # almost straight. A narrow ledge catches light above the chin.
    f = blend(f,oval(0,141,269,82,57,45,0,.14,2.6),16)
    f = blend(f,oval(0,173,283,67,44,32,0,.24,2.55),12)
    f = blend(f,oval(0,181,259,68,38,15,0,.02,2.25),8)
    f = blend(f,oval(68,159,252,17,37,16,.23,.40),12)
    # The muzzle is a single, forward-tapered block, with two flattish
    # cushions pinched at the centre, undercut at the level of the lip.
    f = blend(f,oval(0,161,159,91,71,51,0,.09,2.3),18)
    pad = oval(45,202,163,53,56,49,.19,.035,2.16)
    f = blend(f,pad,4.7)
    f = blend(f,oval(43,196,192,43,39,18,.2,.11),9)
    f = blend(f,oval(0,205,190,53,31,15,0,.10),6)
    # Bridge with two rising planes running up between the brows.
    f = blend(f,oval(0,132,78,34,43,46),13)
    f = blend(f,oval(0,183,123,37,69,27,0,-.14,2.15),13)
    # Wing of nose. The underside steps away at the two arched cuts.
    nose = oval(0,240,128,50,34,27,0,-.03,2.28)
    nose = blend(nose,oval(0,254,143,12,18,18,0,.21),7)
    nose = blend(nose,oval(35,245,132,14,20,18,.26),8)
    f = blend(f,nose,3.5)
    # A nearly level sill and a high outer corner distinguish the
    # nostrils from the round drilled pupils.
    arch = oval(23,259,155-.35*(x-22),14.5,22,16,-.12,-.46)
    sill = h-153+.08*(x-20)-.22*(d-255)
    nostril = -blend(-arch,-sill,3.1)
    f = cut(f,nostril,2.8)
    f += 6.3*np.exp(-((x-.67*np.maximum(h-165,0))/4.3)**2
                    -((h-174)/20)**2-((d-244)/23)**2)
    # Recessed sockets, a broad continuous brow rather than a bead
    # attached at the orbital margin. Taper the outer tail into the ear.
    u = .87*(x-59)-.493*(d-146)
    n = .493*(x-59)+.87*(d-146)
    z = h-99-.045*u
    f = blend(f,(np.sqrt((u/55)**2+((n-1+.004*u*u)/27)**2+
                          ((z+33-.006*u*u-.045*u)/22)**2)-1)*21,12)
    f = blend(f,(np.sqrt((u/43)**2+((n+3+.004*u*u)/21)**2+
                          ((z-20+.006*u*u)/11)**2)-1)*11,9)
    socket = (np.sqrt(abs(u/40)**1.45+((n-11)/32)**2+
                      ((z-.0007*u*u)/20)**2)-1)*20
    f = cut(f,socket,5.5)
    f += 5.4*np.exp(-(x/5.2)**2-((h-54)/22)**2-((d-162)/25)**2)
    # The original throat datum and slot are shared with the ride.
    # Keep the side of the opening rounded up behind the canine.
    throat = np.sqrt(((d-164)*.95)**2+(h-223)**2)-27
    slot = np.maximum(np.abs(h-226)-19,(182-d)*.8)
    mouth = blend(throat,slot,12)
    cheek = np.sqrt(((d-165)*.95)**2+(h-221)**2)-34
    mouth = blend(mouth,np.maximum(cheek,63-x),5)
    # H sends water along the bottom of the slot. Its turbulent underside
    # needs a shallow runnel behind the lower lip between the incisors.
    runnel = (np.sqrt((x/21)**2+((h-238+.11*(d-194))/14)**2)-1)*14
    mouth = blend(mouth,np.maximum(runnel,172-d),3)
    # Seat the entire lower arcade just under the spray. At centre
    # the stream passes over the teeth and the gum rests on the lip.
    seat = oval(0,211,243,43,23,17,0,0,3.8)
    mouth = blend(mouth,seat,3)
    f = cut(f,np.maximum(mouth,108-d),5)
    return f


def net(volume, lo, step):
    """Quad surface net. Average true crossing positions on all active edges.
    A symmetric two-pass smoothing filter suppresses grid-frequency ripples."""
    bit = volume < 0
    sums = np.zeros(volume.shape+(4,), 'f')
    cells = []
    for i in range(3):
        a,b,c = np.roll(np.eye(3,dtype=int),-i,axis=0)
        left = tuple(slice(None,-1 if q else None) for q in a)
        right = tuple(slice(q,None) for q in a)
        p = np.argwhere(bit[left] != bit[right])
        v0, v1 = volume[tuple(p.T)], volume[tuple((p+a).T)]
        pts = np.column_stack((p+a*(v0/(v0-v1))[:,None], np.ones(len(p))))
        q = p[:,None,:]-[0*b,b,b+c,c]
        for idx in q.transpose(1,0,2):
            sums[tuple(idx.T)] += pts
        q[v0>0] = q[v0>0,::-1,:]
        cells.append(q)
    active = sums[...,3]>0
    idx = np.empty(active.shape,'i')
    out = sums[active]
    idx[active] = np.arange(len(out))
    v = out[:,:3]/out[:,3:]*step+lo
    f = idx[tuple(np.vstack(cells).transpose(2,0,1))]
    nb = np.roll(f,-1,axis=1).ravel()
    counts = np.bincount(f.ravel())[:,None]
    for alpha in [.64,-.44,.65,-.40,.64,.42]:
        neighbors = np.column_stack([np.bincount(f.ravel(),weights=q[nb]) for q in v.T])/counts
        v += alpha*(neighbors-v)
    return v, f


def head(m):
    # Cache only the net. Keep placements, all lofts and materials editable.
    f = os.path.join(K.OUT, 'merlion-mesh.blend')
    if os.path.isfile(f) and os.path.getmtime(f) >= os.path.getmtime(__file__):
        with bpy.data.libraries.load(f,link=False) as (src,dst):
            dst.meshes = [src.meshes[0]]
        mesh = dst.meshes[0]
        mesh.materials.clear()
        mesh.materials.append(m)
        return K.link(bpy.data.objects.new('Merlion • leonine mask', mesh))
    mask = carve(m)
    tmp = f + f".{os.getpid()}.blend"
    bpy.data.libraries.write(tmp, {mask.data},fake_user=True)
    os.replace(tmp, f)
    return mask


def carve(m):
    step = 1.92
    # Symmetry reduces working set and gives an exact centreline.
    x,d,h = np.ogrid[0:91,-80:149,-7:219]
    field = sculpt(*(q.astype('f')*step for q in (x,d,h)))
    v,f = net(np.concatenate((field[:0:-1],field)), np.array([-90,-80,-7])*step,step)
    return surface(board(v),f,m,'Merlion • leonine mask')


def portrait(m):
    ivory, relief, enamel, spout, throat = (Shell() for _ in range(5))
    a = grid(25)[:-1][None,:]*TAU
    b = (grid(12)[:,None]-.5)*3.08

    def orbit(u,n,h):
        return xyz(59+.87*u+.493*n,146-.493*u+.87*n,h+.045*u)

    # Turn a stone eye from the back, over the ball and down into a
    # drilled recess. The pupil is the shadow cast by its own rim.
    r,y = np.array([(.25,-26),(19,-25),(33,-18),(37,-10),(34,-4),
                    (31,-1),(25,2),(19,4.8),(13,6.4),(11,7),(10.5,7.8),
                    (9.8,7.4),(9.3,5.4),(9,-6),(8,-14),(6,-18),(.1,-19)]).T[:,:,None]
    ratio = np.interp(r,[0,9,16,30,38],[1,1,.81,.56,.5])
    ivory.add(orbit(r*cos(a)-3,y-1,98+r*ratio*sin(a)),True)
    # Double step below the arch. The two lids touch at the canthus.
    t = 2*grid(23)[:,None]-1
    for z,bend,reach,lift,depth,thick in [(70,18,49,15,14,14),
                                        (81,14,46,17,9,3.4),
                                        (87,10,39,3,11,3.6),
                                        (114,-16,41,-1,10,4.2)]:
        w = .05+.95*(1-t**2)**.56
        ivory.add(orbit(reach*t, lift-(15 if z<85 else 8)*t*t+depth*cos(a)*w,
                         z+bend*t*t+(5*t if z<85 else 1.2*t)+thick*sin(a)*w),True)

    # A concave ear rolled out at the rim, rooted just behind the cheek.
    t = grid(21)[:,None]
    r = (.04+sin(t*PI)**.53)*(1-.16*t)
    u = cos(a)*30*r
    n = sin(a)*21*r - 26*r*np.maximum(sin(a),0)**3
    ivory.add(xyz(115+18*t+.77*u+.64*n,78+20*t-.64*u+.77*n,96-70*t),True)
    # Four tapered ridges follow the actual superelliptic pad. The
    # stroke fans open on the cheek, the muzzle end is blunt and short.
    t = grid(15)[:,None]
    for j in range(4):
        angle = .52+t*(.74-.035*abs(j-1.5))
        h = 141+7.7*j+(j-1.22)*7.1*t+2*t*t
        w = (sin(t*PI)**.42+.02)
        r = np.maximum(0,1-abs((h-163)/49)**2.16)**(1/2.16)
        x = 45+(53*r+2.85*w*cos(a))*sin(angle)**(2/2.16)
        d = 202+(56*r+2.85*w*cos(a))*cos(angle)**(2/2.16)-.19*(x-45)
        ivory.add(xyz(x,d,h+1.95*w*sin(a)),True)

    # Lips turn under to form a continuous dental ridge. Small incisor
    # divisions stay shallow, the two curved canines take the light.
    for top in [True,False]:
        sg = 1 if top else -1
        z = 204 if top else 260
        d = 225 if top else 217
        x = (61 if top else 49)*cos(a)*cos(b)
        ivory.add(xyz(x,d-12+22*sin(a)*cos(b),z+sg*(1+8*sin(b))))
        for j in range(2):
            t = np.array([0,.14,.76,.93,1])[:,None]
            w = np.array([.76,1,1,.94,.77])[:,None]
            square = lambda q: np.sign(q)*abs(q)**.46
            x = 10.25+20.5*j+10.5*w*square(cos(a))
            enamel.add(xyz(x,d+9*w*square(sin(a))-.0039*x*x,
                           z+sg*(13.3*t-2+.00048*x*x)),True)
        t = grid(13)[:,None]
        w = (.02+(1-t)**.62)*(1+.30*sin(t*PI))
        enamel.add(xyz((55 if top else 47)-4*t*t+13*w*cos(a),
                       d-(10 if top else 18)+7*t-14*t**2+15*w*sin(a),
                       z+sg*(-10+t*(38 if top else 40))),True)
    # Broad tongue with a median groove. Its crown is just under the
    # jet, leaving the whole inner passage clear for the ride.
    t = grid(15)[:,None]
    w = (.015+sin(PI*t)**.46)
    x,d = 50*w*cos(a),137+70*t
    channel = 13*np.exp(-(x/21)**4)*np.clip((d-166)/24,0,1)
    relief.add(xyz(x,d,250+10*w*sin(a)+channel+2.2*np.exp(-(x/7)**2)))
    for j in range(3):
        relief.add(xyz(51*cos(a)*cos(b),154+15*j+6*sin(a)*cos(b)+9*cos(a)**2,
                       196+2*j+5*sin(b)))
    # Three fluted tapers tucked into the V of the lower jaw.
    t = grid(16)[:,None]
    w = .025+(1-t)**.76
    for side in (0,1):
        v = 17 if side else 20
        ivory.add(xyz(side*(30-17*t)+v*w*cos(a),
                      177-side*6-15*t+18*w*sin(a),
                      301+t*(81-18*side)),bool(side))

    throat.add(xyz(61*cos(a)*cos(b),112+23*sin(a)*cos(b),226+30*sin(b)))
    r = np.array([1,12,15,16,16,14,13,12,11,1])[:,None]
    d = np.array([105,106,116,127,176,179,179,176,160,158])[:,None]
    spout.add(xyz(r*cos(a),d,226+r*sin(a)))

    return [ivory.finish(m,'Merlion • almond eyes, ears and whiskers'),
            enamel.finish(m,'Merlion • canines and incisors'),
            relief.finish(m,'Merlion • palate and tongue'),
            spout.finish(K.mat('Merlion • pewter','#6C6862',rough=.52,metal=.42),'Merlion • nozzle'),
            throat.finish(K.mat('Merlion • patina','#71635C',rough=.63),'Merlion • mouth')]


def mane(m):
    body, locks = Shell(), Shell()
    a = grid(49)[:-1][None,:]*TAU
    h,d,x,r = curve([(9,10,6,6),(23,6,73,77),(75,-9,138,122),
                     (153,-10,151,155),(229,-31,147,129),(304,-17,140,160),
                     (384,-21,133,169),(475,-32,111,164),(532,-37,103,148)],grid(33)).T[:,:,None]
    body.add(xyz(x*sin(a), d+r*cos(a), h))
    # Each row is a path on the head from crown to hem. Neighbouring
    # locks share boundaries and their cross sections turn under the hems.
    paths = [
      [(57,38,29),(112,51,48),(136,50,106),(133,59,174),(113,89,235),(71,130,295),(28,161,354),(-.5,158,431)],
      [(56,28,22),(114,41,45),(144,36,109),(146,44,185),(126,80,262),(88,124,330),(52,149,425),(33,163,549)],
      [(40,21,19),(101,26,30),(146,20,86),(155,24,168),(148,44,267),(138,63,359),(130,74,449),(140,66,513)],
      [(39,12,12),(104,10,30),(148,6,93),(160,4,153),(161,5,219),(161,11,293),(156,12,357),(162,18,398)],
      [(28,-3,9),(99,-15,25),(140,-35,74),(158,-43,139),(157,-46,203),(152,-48,271),(150,-51,351),(152,-54,428)],
      [(15,-22,8),(81,-49,22),(122,-83,62),(140,-102,134),(142,-110,197),(139,-113,266),(137,-116,333),(145,-123,397)],
      [(9,-38,9),(53,-74,23),(83,-125,66),(93,-153,120),(94,-166,173),(93,-174,240),(97,-178,303),(103,-192,358)],
      [(0,-49,13),(0,-102,30),(-1,-164,78),(-1,-186,130),(-1,-192,180),(-1,-197,250),(-1,-206,317),(-1,-224,373)]
    ]

    def lock(p,q,rise,thick,tip,flare,crease=.0,rows=21,crown=False):
        # The spine of each lock is a high arris. The side planes fall
        # into narrow channels, then double under at a lifted spear tip.
        if crown:
            # Preserve the original crown and hence the exact height.
            t = np.r_[grid(rows)[:-1],.986,1][:,None]
            u = np.array([0,.04,.12,.25,.40,.57,.72,.81,.89,.96,1])[None,:]
        else:
            t = np.r_[grid(rows)[:-1],.982,.995,1][:,None]
            u = np.array([0,.035,.12,.30,.46,.515,.545,.575,.68,.84,.93,.98,1])[None,:]
        L,R = curve(p,t),curve(q,t)
        v = L+(R-L)*u[...,None]
        x,d,h = np.moveaxis(v,-1,0)
        n = xyz(x/155,(d+12)/188,-np.maximum(0,1-h/132)**2)
        n /= np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),.01)
        if crown:
            z = rise*sin(u*PI)**.84 - crease*np.exp(-((u-.81)/.052)**2)
            z = (z+flare*t**5*(.25+.75*u))*np.minimum(.50+t*3,1.)
        else:
            edge = np.maximum(0,1-abs(u-.545)/np.where(u<.545,.545,.455))
            high = edge**.72
            z = rise*(.82*high+.18*sin(u*PI))
            z -= crease*np.exp(-((u-.93)/.052)**2)
            z = z + flare*t**5*(.50+.50*high)
            z *= np.minimum(.23+t*3,1.)
            v += xyz(0,0,tip*t**5*(high-.42))
        front = v+n*z[...,None]
        back = v-n*(thick+0*u)[...,None]
        back += xyz(0,0,-14*t**4+0*u)
        rings = np.concatenate((front,back[:,::-1]),axis=1)
        locks.add(rings,True)

    for i in range(7):
        left, right = paths[i], paths[i+1]
        if i==2:
            left = left[:5]+[(151,56,322),(148,63,388),(149,67,427)]
        if i==4:
            left = left[:5]+[(154,-53,266),(157,-56,333),(161,-57,389)]
        lock(left,right,[24,31,22,23,25,26,29][i],32,
             [30,54,37,35,40,41,36][i],[7,18,16,19,22,24,17][i],5.8)
    # Two swept temple locks ahead of the ear, framing the cheek and
    # carrying the V down on either side of the small beard.
    edges = [
      [(24,111,37),(86,122,56),(122,111,112),(121,110,176),(98,124,230),(70,141,288),(29,165,336),(-3,165,372)],
      [(41,96,28),(96,106,48),(135,93,114),(138,91,183),(118,105,247),(81,138,306),(40,163,366),(-1,170,433)],
      [(61,59,24),(112,69,49),(143,64,109),(148,63,185),(133,86,243),(99,128,319),(65,150,398),(33,159,484)]]
    lock(edges[0],edges[1],17,25,29,8,2,28)
    lock(edges[1],edges[2],23,29,41,12,4,28)
    # Lower pair flanks the window above the fish shoulder.
    low = [[(143,-47,265),(145,-48,361),(150,-46,440),(155,-44,520)],
           [(111,-113,251),(121,-123,370),(121,-133,470),(135,-141,553)],
           [(55,-145,234),(64,-178,359),(69,-191,482),(73,-219,569)],
           [(-1,-162,242),(-1,-196,363),(-1,-216,486),(-1,-235,555)]]
    for left, right in zip(low,low[1:]):
        lock(left,right,23,37,34,13,4,19)
    lock([(71,-69,38),(78,-142,77),(86,-174,143),(90,-201,218)],
         [(0,-111,42),(0,-177,76),(-2,-217,142),(-2,-236,217)],20,42,19,7,2,13)
    # Paired crown ridges lift slightly as they turn back.
    lock([(1,125,39),(0,69,11),(0,17,1),(0,-62,5),(1,-163,21)],
         [(70,102,40),(57,54,18),(63,12,10),(63,-42,17),(49,-149,26)],6,25,0,8,1,14,crown=True)
    return [body.finish(m,'Merlion • nape'),locks.finish(m,'Merlion • swept mane')]


# Corresponding landmarks on the outside and inside of the bend, then
# the half-breadth. A single tube turns through 180 degrees. The tiny
# inside radius and broad outside radius require different arc lengths.
SPINE = [
    (-154,319, 116,319,116),(-178,407, 100,407,121),(-186,489, 83,498,124),
    (-192,576, 68,591,125),(-196,654, 49,679,123),(-199,720, 42,743,121),
    (-199,781, 39,786,119),(-195,839, 39,805,116),(-181,914, 44,822,109),
    (-142,987, 56,835,100),(-64,1014, 72,842,92),(18,1014, 88,840,83),
    (96,995, 102,831,76),(150,955, 111,817,68),(175,898, 113,802,61),
    (177,841, 108,784,59),(172,780, 92,764,57),(163,724, 92,720,54),
    (154,694, 100,685,49)]


def fish_point(t, a, r=0):
    d,h,D,H,x = np.moveaxis(curve(SPINE,t/(len(SPINE)-1)),-1,0)
    A,B = (d-D)*.5,(h-H)*.5
    f = cos(a)*(1+r/np.sqrt(A*A+B*B))
    return xyz((x+r)*sin(a), (d+D)*.5+A*f, (h+H)*.5+B*f)


def tail(m):
    tube, fan = Shell(), Shell()
    a = grid(49)[:-1][None,:]*TAU
    tube.add(fish_point(grid(72)[:,None]*16.95,a))
    def roll(p):
        h,d,w,r = curve(p,grid(26)).T[:,:,None]
        tube.add(xyz(w*sin(a),d+r*cos(a),h))
    # Main narrow blade rises free of the chest. The two tips are offset.
    roll([(750,121,45,33),(660,116,47,37),(572,133,46,36),
          (503,164,39,35),(447,204,31,34),(412,222,27,29),
          (398,220,21,22),(390,219,2,2)])
    roll([(628,98,47,42),(544,120,46,46),(485,150,41,45),(441,178,47,32),
          (423,185,43,23),(414,187,34,15),(407,189,4,3)])
    # The neck of the fin closes the opening above the scroll.
    roll([(446,62,74,64),(522,58,80,78),(620,59,73,72),(690,62,62,66),
          (732,67,57,61),(753,70,48,49),(765,73,30,35),(767,73,3,2)])
    # The fin ridges travel radially round the opening, ending in a volute.
    edges = [
        [(45,143,748),(45,139,677),(44,148,600),(43,163,522)],
        [(54,132,745),(57,125,673),(57,126,605),(66,135,514)],
        [(60,119,743),(67,103,677),(76,100,607),(89,105,507)],
        [(64,107,746),(76,86,677),(86,63,604),(109,63,550)],
        [(64,98,748),(77,64,688),(96,4,619),(117,18,579)],
        [(65,94,751),(81,45,703),(104,-23,663),(119,-26,671)],
        [(64,91,755),(80,36,721),(101,-25,713),(115,-30,747)],
        [(62,88,760),(77,31,738),(92,-3,771),(97,-5,812)],
        [(57,88,764),(71,36,757),(79,15,817),(79,51,853)],
        [(44,87,767),(48,39,773),(52,31,861),(54,111,844)]]
    t = np.r_[grid(18)[:-1],.98,1][:,None]
    u = np.array([0,.045,.11,.25,.50,.75,.89,.955,1])[None,:]
    for j, (l,r) in enumerate(zip(edges,edges[1:])):
        L,R = curve(l,t),curve(r,t)
        v = L+(R-L)*u[...,None]
        w = sin(PI*u)
        # Scallop the ends and turn their lips forward.
        direction = L[-1]-L[-3]+R[-1]-R[-3]
        direction[...,0]=0
        direction /= np.linalg.norm(direction)
        v += direction*(w**.65*t**3*[9,9,16,22,31,29,26,19,8][j])[...,None]
        lift = 10*(1-w)+5*t**8+4
        lift += (t**1.4)*[1,2,6,10,14,14,14,11,8][j] - 7*t**8
        front = v+xyz(lift,0,0)
        back = v-xyz(41,0,0)
        fan.add(np.concatenate((front,back[:,::-1]),axis=1),True)
    return [tube.finish(m,'Merlion • rising tail'),fan.finish(m,'Merlion • fluted fin'),scroll(m)]


def scroll(m):
    """Turn the inner surface of the fin smoothly into the round opening.
    A rolled edge, fuller on the side that meets the descending fish flank."""
    a = grid(97)[:-1][None,:]*TAU
    x,r = np.array([(0,33),(20,33),(31,34),(39,36),(45,40),(48,44),
                    (48,46),(46,49),(38,53),(22,55),(0,56)]).T
    x = np.r_[x,-x[-2:0:-1]][:,None]
    r = np.r_[r,r[-2:0:-1]][:,None]
    v = xyz(x*(1-.26*cos(a)-.07*sin(a)),76+r*cos(a),805+r*sin(a))
    i = np.arange(v.shape[0]*v.shape[1]).reshape(v.shape[:2])
    j = np.roll(i,-1,axis=1)
    f = np.stack((i,j,np.roll(j,-1,axis=0),np.roll(i,-1,axis=0)),axis=-1)
    return surface(board(v).reshape(-1,3),f[...,::-1].reshape(-1,4),m,'Merlion • tail scroll',1)


def quay():
    """Three coursed rings of limestone with a bullnose coping."""
    stone = K.mat('Merlion • honed limestone','#D2C6B7',rough=.68,bump=.09,bump_scale=138,var=.10,ao_dist=.054)
    cap = K.mat('Merlion • sandstone','#E2D8C6',rough=.59,bump=.04,bump_scale=81,ao_dist=.085)
    bed = K.mat('Merlion • joints','#AB9E92',rough=.77)
    result = []
    for r,z,h,m in [(.446,0,.023,stone),(.426,.015,.136,bed),(.456,.145,.032,cap),(.447,.172,.015,stone)]:
        o = K.cyl(r,h,(0,0,z),m,r=min(h*.37,.009),seg=128,name='Merlion • coping')
        o.scale.y = 1.245
        result.append(o)
    sections = Shell()
    for row in range(3):
        for k in range(24):
            t = np.array([0,.021,.065,.2,.35,.5,.65,.8,.935,.979,1])[:,None]
            a = (k+.5*row+.01+.98*t)*TAU/24
            r = np.array([.398,.428,.434,.435,.435,.434,.428,.398])[None,:]
            z = .021+row*.042+np.array([0,0,.001,.005,.036,.040,.041,.041])[None,:]
            sections.add(xyz(r*cos(a)/S,r*sin(a)*1.245/S,(TOP-z)/S))
    result.append(sections.finish(stone,'Merlion • coursed stone'))
    return result


def breakers():
    """Blue and ivory mosaic fillets follow the two crests along the quay."""
    colors = ['#25487E','#82C1D6','#F6F8F3','#3387BC','#ACDBE4','#FAF7ED','#3B699C','#D4EBEF','#518CB2']
    rings, glazes = [], []
    a = grid(193)[:-1]*TAU
    sy,cx = sin(a),cos(a)
    for i,c in enumerate(colors):
        sections = []
        for t in (0,.035,.14,.33,.58,.79,.92,.98,1):
            v = (i+t)/len(colors)
            rho = cos(PI*.48*v)**.76
            y = rho*sy
            wave = -.031*cos(6.7*y-.3)+.008*sin(3*a+.1)+.009*sy
            swell = .020*sin(PI*t)**.85
            r = rho+.33*swell
            z = .181+(.22+wave)*sin(PI*.5*v)**.93+swell*(.30+.18*v)
            sections.append(xyz(.437*r*cx,.539*r*sy,z))
        mat = K.mat('Merlion • kiln glaze '+str(i),c,rough=.24,coat=.45,coat_rough=.145,ao=.3,ao_dist=.05,panel=(132-7*i,2,.00048))
        rings.extend(sections if i==0 else sections[1:])
        glazes.append(mat)
    # Weld all nine coloured bands. Reset the V coordinate every eight
    # sections so the two rows of mosaic follow each rise and dip.
    o = K.loft(rings,glazes[0],caps=True,name='Merlion • mosaic tide',sm=75,uv=True)
    for glaze in glazes[1:]:
        o.data.materials.append(glaze)
    uv = o.data.uv_layers.active.data
    for face in o.data.polygons:
        if len(face.vertices)!=4:
            face.material_index = 0 if face.center.z < .2 else len(glazes)-1
            continue
        band = min(face.vertices)//(len(a)*8)
        face.material_index = band
        for i in face.loop_indices:
            uv[i].uv.y = uv[i].uv.y*len(glazes)-band
    return [o]


def scales(m):
    """Scalloped fans drawn directly on the U, not tangent planes. The
    shoulder is broad, the return is narrow. Measure pitch on a meridian
    between the side and the back so the fan pattern follows the turn."""
    plates = Shell()
    t = np.linspace(0,18,1201)
    p = fish_point(t,1.18,7)
    length = np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    rows = [76.]
    while rows[-1]<length[-1]-53:
        rows.append(rows[-1]+np.interp(rows[-1],[60,430,670,940,1090],[34,35,37,28,24]))
    rows = np.array(rows)
    u = np.linspace(-1,1,35)[:,None]
    # Longitudinal section turns under the lip. The last samples form the
    # hidden underside, with the root sunk into the stone core.
    q = np.array([0,.18,.36,.54,.71,.84,.925,.968,.991,1,.99,.96,.91,.68,.32,.06])[None,:]
    radius = np.array([-4,-1,1,3.5,6.5,8.3,13.6,14.7,13.6,11.7,8.9,3,-2,-3,-4.5,-5])[None,:]
    ripple = cos(TAU*3.5*u)
    arch = .954-np.abs(u)**2.12 + .048*ripple
    width = .505*(.34+.66*np.minimum(1,q*1.06)**.68)
    offset = q*(arch+.94)-.94
    ribs = 2.85*ripple*(1-u*u)**.44*np.maximum(0,sin(PI*q))**.36
    relief = radius*(1-.24*u*u)+ribs*np.clip((radius+1)/5,0,1)
    for i, (s,pitch) in enumerate(zip(rows,np.gradient(rows))):
        amax = np.interp(s,[60,215,300,440,540,724,858,1030],[2.66,2.6,2.28,1.95,2.25,2.55,2.4,1.98])
        spacing = np.interp(s,[60,400,680,880,1100],[.692,.692,.705,.85,.918])
        scale = np.interp(s,[60,420,670,1050],[1.14,1.13,1.,.75])
        y = np.interp(s+offset*pitch,length,t)
        for j in np.arange((i%2)*.5,5,1):
            angle = spacing*j
            if angle>amax:
                break
            a = angle+spacing*width*u
            r = relief*scale*np.clip(1.48-.32*np.abs(a),.55,1)
            # Bury the inner edges where the lifted fin overlaps the scales.
            if s < 680:
                d0,h0 = np.moveaxis(fish_point(y,a,0)[...,1:],-1,0)
                edge = np.interp(h0,[500,553,595,640,690,740,815,852],[86,57,8,-14,-32,-38,-5,48])
                r -= 15*np.clip((d0-edge+6)/24,0,1)*np.clip((h0-515)/26,0,1)*np.clip((851-h0)/21,0,1)
            plates.add(fish_point(y,a,r),j>0)
    return plates.finish(m,'Merlion • imbricated shell scales',0)


def floodlit(name,color,**kw):
    """Warm raking light from the quay, keyed by the shared Night input."""
    m = K.mat('Merlion • '+name,color,glow='#F9DAB1',night_glow=.52,**kw)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    if nodes.get('Quay washers'):
        return m
    bs = nodes.get('Principled BSDF')
    power = bs.inputs['Emission Strength']
    geo = nodes.new('ShaderNodeNewGeometry')
    normal = nodes.new('ShaderNodeVectorTransform')
    normal.vector_type = 'NORMAL'
    normal.convert_from, normal.convert_to = 'WORLD','OBJECT'
    links.new(geo.outputs['Normal'],normal.inputs[0])
    dot = nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = (-.58,-.67,-.46)
    links.new(normal.outputs[0],dot.inputs[0])
    wash = nodes.new('ShaderNodeMath')
    wash.operation = 'MULTIPLY_ADD'
    wash.inputs[1].default_value = .46
    wash.inputs[2].default_value = .53
    links.new(dot.outputs['Value'],wash.inputs[0])
    mod = nodes.new('ShaderNodeMath')
    mod.operation = 'MULTIPLY'
    mod.name = 'Quay washers'
    links.new(power.links[0].from_socket,mod.inputs[0])
    links.new(wash.outputs[0],mod.inputs[1])
    occlusion = next(n for n in nodes if n.bl_idname=='ShaderNodeAmbientOcclusion')
    strength = nodes.new('ShaderNodeMath')
    strength.operation = 'MULTIPLY'
    links.new(mod.outputs[0],strength.inputs[0])
    links.new(occlusion.outputs['AO'],strength.inputs[1])
    links.new(strength.outputs[0],power)
    return m


def cast_stone():
    """White cement, in object space so that pores stay fixed as A2 turns.
    Use one occlusion pass for the dirty creases and the quay bounce."""
    m = floodlit('cast stone','#EDEBE5',rough=.74,spec=.33,ao=.89,ao_dist=.069,
                 coat_rough=.23)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    if nodes.get('Splash'):
        return m
    bs = nodes['Principled BSDF'].inputs
    point = nodes.new('ShaderNodeTexCoord').outputs['Object']

    def texture(scale,detail):
        t = nodes.new('ShaderNodeTexNoise')
        links.new(point,t.inputs['Vector'])
        t.inputs['Scale'].default_value = scale
        t.inputs['Detail'].default_value = detail
        return t.outputs['Fac']

    def mapped(out,start,end,lo,hi):
        r = nodes.new('ShaderNodeMapRange')
        r.interpolation_type = 'SMOOTHSTEP'
        for port,value in zip(r.inputs[1:5],(start,end,lo,hi)):
            port.default_value = value
        links.new(out,r.inputs[0])
        return r.outputs[0]

    def mix(a,b,op='MULTIPLY'):
        node = nodes.new('ShaderNodeMath')
        node.operation = op
        links.new(a,node.inputs[0])
        links.new(b,node.inputs[1])
        return node.outputs[0]

    # Cast variation at the scale of a stroke, fine pinholes and the
    # very slight tooth left on the planes by the mould.
    grain = texture(380,2.0)
    lime = texture(34,3.)
    fleck = mapped(grain,.225,.395,.69,1)
    tint = mapped(lime,.22,.78,.815,1.065)
    patch = mix(fleck,tint)
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .00048
    bump.inputs['Strength'].default_value = .57
    links.new(mix(patch,grain,'ADD'),bump.inputs['Height'])
    links.new(bump.outputs['Normal'],bs['Normal'])

    # The spout wets a patch across the lower lip, fading over the
    # corners of the mouth and the chin. The crown stays dead matte.
    dist = nodes.new('ShaderNodeVectorMath')
    dist.name = 'Splash'
    dist.operation = 'DISTANCE'
    links.new(point,dist.inputs[0])
    dist.inputs[1].default_value = tuple(board((0,216,238)))
    wet = dist.outputs['Value']
    links.new(mapped(wet,.049,.172,.47,.0),bs['Coat Weight'])
    links.new(mix(mapped(wet,.041,.167,.31,.73),tint),bs['Roughness'])
    patina = nodes.new('ShaderNodeVectorMath')
    patina.operation = 'SCALE'
    links.new(bs['Base Color'].links[0].from_socket,patina.inputs[0])
    links.new(mix(patch,mapped(wet,.023,.150,.89,1)),patina.inputs['Scale'])
    links.new(patina.outputs[0],bs['Base Color'])
    return m


def build():
    white = cast_stone()
    return [head(white)]+portrait(white)+mane(white)+tail(white)+[scales(white)]+quay()+breakers()


REVIEW = dict(
    views=((-51,6),(0,0),(90,0),(180,6),(-107,-6)),
    close=[(34,-12,.316,(.5,.326,.866)),(78,-3,.345,(.5,.47,.42)),
           (-64,13,.30,(.5,.45,.15))],
    res=(768,896),samples=36,lens=135)
