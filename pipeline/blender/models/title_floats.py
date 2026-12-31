"""Two sheets of coloured vinyl cut on the same die. Units of the drawings
are thousandths of the cap height, y down. One point, then cubic spans."""
import math
import bpy
import cv2
import numpy as np
from kit import mat, link, lathe
from fx.sea import topology


def oval(x, y, a, b, k=.57):
    return [(x,y-b), (x+k*a,y-b,x+a,y-k*b,x+a,y),
            (x+a,y+k*b,x+k*a,y+b,x,y+b),
            (x-k*a,y+b,x-a,y+k*b,x-a,y),
            (x-a,y-k*b,x-k*a,y-b,x,y-b)]


# The S has a short high shoulder and a heavier lower bowl. A very open G.
# Give the O more air than the counter in the P, to take the passenger.
CUT = {
    'S': [[(438,-5),
           (690,-5,836,103,836,227), (836,354,694,387,620,321),
           (560,266,514,235,412,235), (318,235,304,312,375,336),
           (523,387,872,371,872,670), (872,887,686,1008,429,1008),
           (202,1008,1,902,1,760), (1,632,143,591,232,665),
           (301,727,353,760,451,760), (576,760,587,675,501,646),
           (348,595,20,608,20,322), (20,112,207,-5,438,-5)]],
    'I': [[(186,0), (294,0,362,59,362,178), (362,350,358,630,358,815),
           (358,939,292,1000,176,1000), (67,1000,0,937,0,811),
           (0,611,4,365,4,179), (4,59,75,0,186,0)]],
    'N': [[(0,815), (0,619,2,397,2,173), (2,68,70,0,163,0),
           (251,0,291,25,358,112), (434,213,517,325,602,448),
           (598,354,593,258,593,166), (593,58,656,0,753,0),
           (851,0,914,61,914,170), (914,383,909,626,909,822),
           (909,932,854,1000,751,1000), (667,1000,618,967,561,889),
           (485,789,394,664,311,547), (316,654,319,721,319,825),
           (319,940,257,1000,158,1000), (51,1000,0,934,0,815)]],
    'G': [[(517,-6), (757,-6,929,99,929,221), (929,337,819,386,725,341),
           (661,302,609,273,523,273), (400,273,330,365,330,506),
           (330,658,413,739,548,739), (615,739,681,717,694,652),
           (648,652,629,654,584,654), (505,654,467,612,467,540),
           (467,466,516,427,592,427), (678,427,738,425,836,425),
           (933,425,975,466,975,578), (975,841,811,1007,521,1007),
           (195,1007,0,807,0,506), (0,189,213,-6,517,-6)]],
    'A': [[(479,-2), (603,-2,653,45,704,169), (773,341,869,573,939,758),
           (986,886,909,1000,792,1000), (688,1000,651,950,609,843),
           (512,843,444,843,340,844), (302,953,255,1000,167,1000),
           (47,1000,-34,897,12,763), (79,577,175,337,250,156),
           (298,40,353,-2,479,-2)],
          [(476,331), (490,331,499,352,513,391), (533,450,554,511,570,568),
           (583,610,569,622,536,622), (495,622,458,622,411,622),
           (376,622,368,604,382,566), (402,496,420,445,444,381),
           (455,348,463,331,476,331)]],
    'P': [[(0,808), (0,584,3,385,3,196), (3,56,68,0,205,0),
           (288,0,368,-2,443,-2), (737,-2,875,127,875,363),
           (875,595,711,729,470,729), (426,729,389,727,342,727),
           (343,755,345,781,345,827), (345,943,278,1000,170,1000),
           (64,1000,0,934,0,808)],
          [(337,313), (337,279,348,264,380,264), (410,264,427,263,456,263),
           (524,263,560,304,560,364), (560,428,523,470,452,470),
           (419,470,405,470,374,470), (345,470,337,458,337,430),
           (337,389,337,348,337,313)]],
    'O': [oval(555,500,555,508,.60),oval(555,500,270,240,.57)],
    'L': [[(0,801), (0,620,1,391,1,179), (1,62,67,0,173,0),
           (285,0,349,59,349,175), (349,349,346,534,344,678),
           (441,677,520,674,621,674), (726,674,783,734,783,835),
           (783,944,724,999,615,999), (475,999,353,998,209,998),
           (59,998,0,934,0,801)]],
    'Y': [[(300,827), (300,773,303,682,303,617), (211,496,112,376,37,267),
           (-37,161,13,44,117,9), (209,-23,281,21,336,104),
           (381,172,424,236,475,313), (530,232,572,162,619,93),
           (678,6,763,-25,852,15), (951,60,975,167,904,269),
           (823,387,735,498,646,613), (646,686,649,752,649,827),
           (649,940,585,1000,474,1000), (360,1000,300,940,300,827)]],
    '2': [[(427,-5), (665,-5,795,133,795,308), (795,466,687,563,467,738),
           (568,737,611,732,692,732), (778,732,828,778,828,865),
           (828,945,773,998,692,998), (533,998,364,1000,166,1000),
           (58,1000,2,939,2,854), (2,786,25,739,107,668),
           (266,526,497,415,497,322), (497,280,471,244,406,244),
           (346,244,305,287,272,340), (215,427,138,432,72,392),
           (-2,348,-11,267,27,192), (88,70,238,-5,427,-5)]],
    '0': [oval(418,500,418,508,.63),oval(418,500,117,228,.64)],
    '6': [[(460,1007), (177,1007,5,839,5,541), (5,185,189,-6,470,-6),
           (659,-6,783,76,783,181), (783,285,689,333,598,282),
           (488,218,330,223,309,428), (371,362,453,335,555,335),
           (749,335,873,468,873,654), (873,867,709,1007,460,1007)],
          oval(449,654,128,116)],
    '1': [[(210,821), (210,674,212,503,214,364), (114,428,0,371,0,264),
           (0,196,34,148,112,106), (243,38,292,0,378,0),
           (478,0,532,64,532,176), (532,390,529,594,529,826),
           (529,944,470,1000,364,1000), (266,1000,210,943,210,821)]],
    '.': [oval(150,850,150,150)],
    'T': [[(152,0), (330,-5,540,-5,712,0), (812,2,862,52,862,134),
           (862,222,806,268,704,268), (662,268,618,268,602,270),
           (602,430,600,640,598,822), (597,942,532,1000,430,1000),
           (326,1000,263,942,262,822), (260,640,260,430,260,270),
           (240,268,200,268,158,268), (56,268,0,222,0,134),
           (0,52,50,2,152,0)]],
    'R': [[(0,808), (0,584,3,385,3,196), (3,56,68,0,205,0),
           (288,0,368,-2,443,-2), (737,-2,868,122,868,340),
           (868,470,812,566,716,620), (766,690,816,756,858,822),
           (916,914,860,1002,758,1002), (682,1002,634,962,594,900),
           (546,826,500,752,452,680), (414,682,378,682,342,682),
           (344,732,345,781,345,827), (345,943,278,1000,170,1000),
           (64,1000,0,934,0,808)],
          [(337,303), (337,272,348,258,380,258), (410,258,427,257,456,257),
           (520,257,552,294,552,346), (552,402,518,436,452,436),
           (419,436,405,436,374,436), (345,436,337,426,337,402),
           (337,370,337,336,337,303)]],
}


def arrow():
    """A fat inflatable arrow that swings out of the line and up to the right at 45 degrees, tail thin, head round."""
    p = np.array([(60,900),(330,905),(440,690),(660,470)],float)
    t = np.linspace(0,1,40)[:,None]
    c = p[0]*(1-t)**3+3*p[1]*t*(1-t)**2+3*p[2]*t*t*(1-t)+p[3]*t**3
    d = np.gradient(c,axis=0)
    d /= np.linalg.norm(d,axis=1)[:,None]
    n = d[:,::-1]*(-1,1)
    w = 66+26*t
    e,m = d[-1],n[-1]
    b = c[-1]
    head = [b+m*430-e*40,b+e*430,b-m*430-e*40]
    q = np.array([*(c+n*w),*head,*(c-n*w)[::-1]])
    # Round every corner with a ball, outside and inside, as the other letters are.
    a = cv2.fillPoly(np.zeros((1500,1500),'uint8'),[np.rint(q+250).astype('i')],255)
    ball = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
    a = cv2.morphologyEx(a,cv2.MORPH_OPEN,ball(52))
    a = cv2.morphologyEx(a,cv2.MORPH_CLOSE,ball(26))
    a = cv2.GaussianBlur(a,(0,0),9)
    edge = max(cv2.findContours((a>127).astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0].astype(float)
    k = np.exp(-.5*(np.arange(-24,25)/9.)**2)
    k /= k.sum()
    edge = np.stack([np.convolve(np.r_[v[-24:],v,v[:24]],k,'valid') for v in edge.T],1)
    edge = (edge-edge.min(axis=0))*1000/np.ptp(edge,axis=0).max()
    return edge[::-4]


def die(ch):
    if ch=='>':
        q = arrow()*(.001,-.001)
        q = np.vstack([q,q[:1]])
        return [q-(q.min(axis=0)+q.max(axis=0))*.5],np.ptp(q,axis=0)
    paths = []
    t = np.linspace(0,1,32)[:,None]
    for path in CUT[ch]:
        start = np.array(path[0])
        curve = []
        for row in path[1:]:
            a,b,end = np.array(row).reshape(3,2)
            curve.append(start*(1-t)**3+3*a*t*(1-t)**2+3*b*t*t*(1-t)+end*t**3)
            start = end
        paths.append(np.concatenate(curve)*(.001,-.001))
    box = paths[0]
    centre = (box.min(axis=0)+box.max(axis=0))*.5
    return [p-centre for p in paths], np.ptp(box,axis=0)


def blur(a, radius):
    return cv2.GaussianBlur(a,(0,0),radius)


def cut_field(paths):
    # High resolution silhouette, then a continuous signed distance on the
    # little membrane grid. Retain this field for the meniscus and shadow.
    polys = [np.rint((p+.64)*800).astype('i') for p in paths]
    a = cv2.fillPoly(np.zeros((1025,1025),'uint8'),polys,1)
    dist = lambda v: cv2.distanceTransform(v,cv2.DIST_L2,5)
    d = (dist(a)-dist(1-a))/800
    return blur(d[::5,::5].copy(),1.26)


def membrane(d):
    # Uniform pressure on a taut sheet held at the weld. Solve -laplace(u)=2
    # on nested grids, then roll the shoulder by taking the square root.
    u = np.zeros((1,1),'f')
    for stride, steps in ((8,45),(4,34),(2,38),(1,56)):
        h = stride/160
        s = d[::stride,::stride]
        edge = np.clip(.5+s/h,0.,1.)
        u = cv2.resize(u,s.shape[::-1],interpolation=cv2.INTER_CUBIC)
        for _ in range(steps):
            u = (cv2.blur(u,(3,3))+2*h*h/3)*edge
    return blur(u,1.45)


def sample(a, p):
    xy = (p*160+102.4).astype('f')
    return cv2.remap(a,xy[:,0].copy(),xy[:,1].copy(),cv2.INTER_LINEAR).ravel()


def cushion(ch, materials):
    from scipy.spatial import Delaunay, cKDTree
    paths, size = die(ch.upper())
    d = cut_field(paths)
    u = membrane(d)
    # Equally spaced points along the die and a triangular lattice inside.
    edge, outside = [], []
    for i,p in enumerate(paths):
        steps = np.diff(p,axis=0)
        length = np.r_[0.,np.cumsum(np.linalg.norm(steps,axis=1))]
        w = np.linspace(0,length[-1],round(length[-1]*115),endpoint=False)
        v = np.stack([np.interp(w,length,c) for c in p.T],1)
        # Round the tight inner corners by about a pixel so the lip has
        # room to turn. Keep all interior samples clear of the actual weld.
        for _ in range(5):
            v = (np.roll(v,1,axis=0)+2*v+np.roll(v,-1,axis=0))*.25
        tangent = np.roll(v,-1,axis=0)-np.roll(v,1,axis=0)
        normal = tangent[:,::-1]*(1.,-1.)
        normal /= np.linalg.norm(normal,axis=1)[:,None]
        if (v*normal).sum()*(1-2*i)<0: normal *= -1
        edge.append(v)
        outside.append(normal)
    rim = np.vstack(edge)
    normal = np.vstack(outside)
    x,y = np.meshgrid(np.arange(-61,62)*.010,np.arange(-67,68)*.00866)
    x[::2] += .005
    grid = np.c_[x.ravel(),y.ravel()]
    grid = grid[sample(d,grid)>.007]
    grid = grid[cKDTree(rim).query(grid)[0]>.006]
    xy = np.vstack((rim,grid))
    mesh = Delaunay(xy)
    faces = mesh.simplices
    # Grow from interior vertices up to each weld. This picks up even the
    # tiny triangle between three rim samples in a tight bend, without
    # including the near-collinear triangles on the outside of the die.
    boundary = np.full(len(xy),-1)
    boundary[:len(rim)] = np.arange(len(rim))+1
    ends = np.cumsum([len(e) for e in edge])
    boundary[ends-1] = np.r_[0,ends[:-1]]
    a,b = np.roll(faces,1,1),np.roll(faces,-1,1)
    across = (boundary[a]!=b)&(boundary[b]!=a)&(mesh.neighbors>=0)
    inside = np.any(faces>=len(rim),axis=1)
    fringe = np.flatnonzero(~inside)
    while len(fringe):
        add = np.any(inside[mesh.neighbors[fringe]]&across[fringe],axis=1)
        if not add.any(): break
        inside[fringe[add]] = True
        fringe = fringe[~add]
    faces = faces[inside]
    # Slight corrugations run inwards a few mm from the welded perimeter.
    x,y = grid.T
    depth = sample(d,grid)
    crease = np.sin(63*x+26*y+3*np.sin(17*y))*np.sin(83*y-36*x)
    folds = (.0024*crease+.0014*np.cos(148*x+91*y))*np.exp(-depth*19.)
    height = .80*np.sqrt(np.maximum(sample(u,grid),.0002))
    height = .122*np.tanh(height/.141)*1.33 + folds
    z = np.r_[np.full(len(rim),.018),height]
    p = np.c_[xy,z]
    # The flat fin between the two halves has a small rolled edge of its own.
    lip = [(0,.018),(-.001,.010),(.001,.006),(.008,.005),(.011,.002),
           (.011,-.002),(.008,-.005),(.001,-.006),(-.001,-.011),(0,-.018)]
    rings = [np.c_[rim+normal*offset,np.full(len(rim),level)] for offset,level in lip[1:-1]]
    V = np.vstack([p,*rings,p*(1,1,-1)])
    bands = np.r_[0,len(p)+len(rim)*np.arange(len(lip)-1)]
    order = []
    for i,e in enumerate(edge):
        a = np.arange(len(e))+sum(map(len,edge[:i]))
        if (np.diff(e,axis=0)*outside[i][:-1,::-1]*(-1,1)).sum()<0: a = a[::-1]
        order.append(np.c_[a,np.roll(a,-1)])
    j,k = np.vstack(order).T
    q = np.vstack([np.c_[j+b,k+b,k+a,j+a] for a,b in zip(bands,bands[1:])])
    tri = np.vstack([faces,faces[:,::-1]+bands[-1]])
    me = bpy.data.meshes.new('Float | '+ch)
    topology(me,V.astype('f'),q,tri)
    for m in materials: me.materials.append(m)
    ids = np.r_[np.repeat([0,0,1,1,1,1,1,2,2],len(rim)),
                np.zeros(len(faces)),np.full(len(faces),2)]
    me.polygons.foreach_set('material_index',ids.astype('i'))
    # A valve near the end of a stroke. Seat its base on the local normal.
    valve = None
    if ch.isupper():
        dx,dy = {'S':(.21,.27),'I':(.01,-.30),'N':(-.31,-.29),'G':(-.29,.20),
                 'A':(.28,-.29),'P':(-.25,-.30),'O':(.34,-.22),'L':(.17,-.34),
                 'Y':(.265,.29)}[ch]
        k = len(rim)+np.argmin((x-dx)**2+(y-dy)**2)
        valve = (tuple(p[k]),me.vertices[k].normal.to_track_quat('Z','Y').to_euler())
    return me, size, d, valve, rim, normal


def skins(white):
    name = 'Ivory' if white else 'Mango'
    color, weld, belly = ('#E1E9E3','#A3CED4','#61A6B4') if white else ('#FFC20C','#FF991C','#FF780C')
    top = mat('Float | '+name,color,.265,coat=.43,coat_rough=.17,
              bump=.009,bump_scale=98,sss=.17,ao=.32,ao_dist=.12)
    tree = top.node_tree
    bs = tree.nodes['Principled BSDF'].inputs
    bs['Subsurface Scale'].default_value = .10
    bs['Subsurface Radius'].default_value = (1,.56,.16)
    # Reflections of the long white bounce card to camera left. Limit to
    # the PVC itself so there is no rectangle reflected in the open water.
    dot = tree.nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = (-.385,-.435,.813)
    tree.links.new(tree.nodes.new('ShaderNodeNewGeometry').outputs['Normal'],dot.inputs[0])
    light = tree.nodes.new('ShaderNodeMapRange')
    light.interpolation_type = 'SMOOTHERSTEP'
    tree.links.new(dot.outputs['Value'],light.inputs[0])
    for i,v in enumerate((.957,.998,0.,.52),1): light.inputs[i].default_value=v
    tree.links.new(light.outputs[0],bs['Emission Strength'])
    bs['Emission Color'].default_value = (1.,.96,.76,1.)
    top.cycles.emission_sampling = 'NONE'
    return (top,mat('Float | seam '+name,weld,.31,coat=.4,sss=.12),
            mat('Float | bottom '+name,belly,.28,coat=.32,sss=.13))


def alphabet():
    dies = {}
    for word,white in (('SINGAPOLY',False),('tapors>',True)):
        materials = skins(white)
        for ch in word: dies[ch] = cushion(ch,materials)
    return dies


def build(ch, die):
    me,size,d,valve,rim,normal = die
    o = link(bpy.data.objects.new('Float | '+ch,me))
    o.visible_shadow = False
    if valve:
        plug = lathe([(0,-.014),(.022,-.012),(.025,-.003),(.025,.001),
                      (.021,.004),(.016,.004),(.014,.002),(.012,.002),
                      (.012,.009),(.014,.011),(.013,.014),(.009,.015),(0,.015)],
                     mat('Float | stopper','#FFAA23',.29,coat=.45,sss=.22),32,
                     name='Float | filler',sm=45)
        plug.parent = o
        plug.location,plug.rotation_euler = valve
        plug.visible_shadow = False
    return o
