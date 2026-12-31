"""Shiseido Forest Valley. One linked, unit-height mesh per species / distance.

tree: spreading fig, upright evergreen, feather palm, rain tree, traveller,
      copper-flushing syzygium.
shrub: philodendron, monstera, banana, prayer plant, torch ginger, heliconia.
fern: bird's nest, sword fern, bromeliad, curly asplenium, maidenhair, scarlet cup.
hanging: heartleaf, money plant, creeping fig, satin pothos, peperomia, dischidia.

Use K.at(K.link(master.copy()), xyz, (0,0,yaw), (h,h,h)). Hanging plants
start at the lip and trail down, facing -Y. Retire masters after placement.
"""
import math
import random
from math import sin, cos, pi, tau
import bpy
import kit as K
from models.coconut import _Surface, _rad, _c, O, X, Y, Z, GOLDEN


def _material(kind):
    bark = kind == 'bark'
    m = K.mat('Forest Valley ' + kind, '#ffffff', rough=.78 if bark else .42,
              spec=.29, coat=0 if bark else .13, coat_rough=.24, ao=0)
    if m.get('veined'):
        return m
    n, link = m.node_tree.nodes.new, m.node_tree.links.new
    bs = m.node_tree.nodes['Principled BSDF']
    def wire(src, dest):
        if isinstance(src, (int, float, tuple)):
            dest.default_value = src
        else:
            link(src, dest)

    def math_op(op, *args):
        a = n('ShaderNodeMath')
        a.operation = op
        for i, x in enumerate(args):
            wire(x, a.inputs[i])
        return a.outputs[0]

    def mix(fac, a, b):
        node = n('ShaderNodeMixRGB')
        for i, src in enumerate((fac,a,b)):
            wire(src, node.inputs[i])
        return node.outputs[0]

    def scale(a, b):
        node = n('ShaderNodeVectorMath')
        node.operation = 'MULTIPLY'
        wire(a,node.inputs[0])
        wire(b,node.inputs[1])
        return node.outputs[0]

    attr = n('ShaderNodeVertexColor')
    attr.layer_name = 'Tint'
    pigment = attr.outputs[0]
    if bark:
        xyz = n('ShaderNodeTexCoord').outputs['Object']
        def grain(k, stretch):
            t = n('ShaderNodeTexNoise')
            link(scale(xyz, (1,1,stretch)), t.inputs[0])
            t.inputs['Scale'].default_value = k
            t.inputs['Detail'].default_value = 3.
            return t.outputs[0]
        height = grain(178,.21)
        patch = math_op('MULTIPLY_ADD', grain(54,1), 10., -6.)
        pigment = mix(patch,scale(pigment, math_op('MULTIPLY_ADD',height,1.55,.23)),
                      (*K.lin('#93A36B'),1.))
    else:
        # Each blade owns a UV square. Fine lateral veins climb from a pale rib.
        uv = n('ShaderNodeSeparateXYZ')
        link(n('ShaderNodeUVMap').outputs[0],uv.inputs[0])
        x, y = uv.outputs[0], uv.outputs[1]
        abs_x = math_op('ABSOLUTE',math_op('SUBTRACT',x,.5))
        rib = math_op('MAXIMUM',0.,math_op('MULTIPLY_ADD',abs_x,-52.,1.))
        vein = math_op('SINE',math_op('MULTIPLY',77.,math_op('MULTIPLY_ADD',abs_x,-.34,y)))
        height = math_op('MULTIPLY_ADD',vein,.078,rib)
        pigment = mix(math_op('MULTIPLY',height,.47),pigment,
                      scale(pigment,(3.7,1.95,1.12)))
        # Island random is stable per leaf through instancing and camera moves.
        rng = n('ShaderNodeNewGeometry').outputs['Random Per Island']
        link(math_op('MULTIPLY_ADD',rng,.29,.235),bs.inputs['Roughness'])
        link(math_op('MULTIPLY_ADD',rng,-.32,.345),bs.inputs['Coat Weight'])
        thin = n('ShaderNodeBsdfTranslucent')
        link(scale(pigment,(2.04,1.69,.96)),thin.inputs[0])
        both = n('ShaderNodeMixShader')
        # Let the cool waterfall light through the thinner leaf margins.
        rim = math_op('POWER',math_op('MULTIPLY',abs_x,2.),4.)
        link(math_op('MULTIPLY_ADD',rim,.16,.414),both.inputs[0])
        link(bs.outputs[0],both.inputs[1])
        link(thin.outputs[0],both.inputs[2])
        link(both.outputs[0],m.node_tree.nodes['Material Output'].inputs['Surface'])
    bump = n('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .42 if bark else .19
    bump.inputs['Distance'].default_value = .008 if bark else .00072
    link(height,bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    link(pigment,bs.inputs['Base Color'])
    m['veined'] = True
    return m


class _Plant(_Surface):
    def __init__(self, v, lod):
        super().__init__()
        self.lod, self.v = lod, v
        self.leaf = _material('lamina')
        self.bark = _material('bark')
        self.r = random.Random(9874 + v*851)
        self.dye = random.Random(1205 + v*83)
        self.jade, self.olive = _c('#105D50'), _c('#537135')
        self.flush, self.spent = _c('#98C454'), _c('#B39A43')

    def pigment(self, green, age, flush=None):
        # Keep colour noise separate from the growth pattern. Only unfurling
        # tips and the occasional senescent inner blade break the deep greens.
        d = self.dye
        if age < .1:
            return green.lerp(flush if flush is not None else self.flush,
                              d.uniform(.4,.72))*d.uniform(.77,1.06)
        if age>.67 and d.random()<.045:
            return green.lerp(self.spent,d.uniform(.45,.84))
        tint = self.jade if d.random()<.62 else self.olive
        return green.lerp(tint,d.uniform(.04,.42))*d.uniform(.63,1.34)

    def stem(self, path, radius, color, tip=.23, wood=False, sides=None):
        sides = sides or (6,4,3)[self.lod]
        self.tube(path,[radius*(1-(1-tip)*i/(len(path)-1)) for i in range(len(path))],
                  self.bark if wood else self.leaf, color, sides)

    def blade(self, p, a, length, w, lift, bend, color, steps, roll=0., shape='oval',
              folds=1, twist=.23, wave=0.):
        """Follow the curved midrib, with independent banks of the blade."""
        d, cross = _rad(a), _rad(a+pi/2)
        rows = []
        perforated = shape == 'split' and not self.lod
        if perforated:
            folds = 5
        heart = shape in ('split','heart')
        cuts = {}
        if shape=='banana' and steps>10:
            cuts = {int(steps*t):s for t,s in ((.36,-1),(.57,1),(.74,-1),(.83,1))
                    if cos(21*a+t*32.)>-.16}
        for i in range(steps+1):
            t = i/steps
            pos = p + length*(d*(cos(lift)*t + bend*.26*sin(lift)*t*t)
                              + Z*(sin(lift)*t - bend*.62*t*t))
            n = Z*(cos(lift)+bend*.52*sin(lift)*t) - d*(sin(lift)-bend*1.24*t)
            n.normalize()
            angle = roll+twist*t
            side = cross*cos(angle) + n*sin(angle)
            top = n*cos(angle)-cross*sin(angle)
            if heart:
                q = sin(pi*t**.69)**.61*(1.24-.64*t)
            elif shape == 'fig':
                # A short petiole, rounded shoulders and a drawn-out drip tip.
                q = sin(pi*max(0.,(t-.096)/.904))**.60*(1-.61*t**6)
            elif shape == 'strap':
                q = (.42+.59*sin(pi*t*.76)**.66)*(1-.96*t**8)
            elif shape == 'banana':
                q = sin(pi*t**1.18)**.45
            else:
                q = sin(pi*t)**.82*(1.2-.42*t)
            width = w*(q+.024)
            row = []
            for j in range(-folds,folds+1):
                f = j/folds
                edge = abs(f)
                ripple = wave*sin(29*t+2*f)*edge*edge
                notch = .0
                if heart:
                    notch = -.59*sin(edge*1.91)*math.exp(-((t-.175)/.175)**2)
                if shape == 'split' and 1<i<steps-1:
                    if (j>0 and i%4==0) or (j<0 and i%4==2):
                        f *= .43 if t<.42 else .25
                        edge = abs(f)
                if cuts.get(i,0)*j>0:
                    f *= .42
                    edge = abs(f)
                fold = (.136*edge+.062*sin(t*pi*2)*f) if shape=='fig' else .38*edge-.18*edge**4
                row.append(pos+side*(width*f) + top*(width*(fold+ripple))
                           + d*(width*(notch+.24*edge*t)))
            rows.append(row)
        start = len(self.faces)
        def shade(i,j):
            edge = abs(j/folds-1)
            value = .72+.35*i/steps+.105*(j==folds)+.066*(j/folds-1)
            if shape=='striped':
                value *= .93+.34*cos(35*i/steps-4*edge)*edge
            if shape=='silver':
                value *= 1+.81*sin(edge*pi)
            return color*value
        self.rows(rows,self.leaf,shade,False)
        if perforated:
            # Inner windows between the midrib and primary lateral veins.
            for k in (17,13,9,7,5):
                col = folds + (1 if k%4==1 else -2)
                face = start+2*folds*k+col
                self.faces.pop(face)
                self.ids.pop(face)
                del self.uv[face*8:face*8+8]

    def trunk(self, points, radii, color, palm=False):
        # Fluted basal collar, furrowed grain and buttresses.
        count = (16,9,5)[self.lod]
        rings = []
        for i,(p,r) in enumerate(zip(points,radii)):
            ring = []
            for j in range(count):
                a = j*tau/count
                swell = (.028 if palm else .08+.22/(1+i*i))*cos(5*a+.23*i)
                ring.append(p+_rad(a)*(r*(1+swell)))
            rings.append(ring)
        self.rows(rings,self.bark,lambda i,j:color*(.88+.13*sin(j*3+i*.4)+.12*cos(j*1.8)))
        if not self.lod:
            for j in range(6):
                d = _rad(j*GOLDEN)
                p = points[1]
                w = radii[0]
                self.stem([p+Z*w*.42,p*.51+d*w*.78+Z*w*.23,d*w*1.24+Z*w*.37,d*w*1.93+Z*w*.12],
                          .37*w,color*.85,.23,True)

    def tree(self):
        v,l,r = self.v,self.lod,self.r
        if v == 2:
            return self.palm()
        if v == 4:
            return self.traveller()
        bark = _c(('#826044','#756149','#A78262','#735642','#8C7759','#846047')[v])
        mid = _c(('#276C41','#155D46','#43783F','#396B37','#35703E','#205C43')[v])
        new = _c(('#93B749','#74AD51','#96C360','#8FB449','#9CC450','#C8764B')[v])
        width = (.34,.238,.27,.402,.32,.27)[v]
        pts = [O]+[Z*(.055+.068*i)+_rad(i*.87+v)*(.009+.0021*i)+X*i*.003 for i in range(12)]
        self.trunk(pts,[.051,.034]+[.026-.00195*i for i in range(11)],bark)
        for k in range(9):
            p = pts[4+k]
            a = k*GOLDEN+v+r.uniform(-.21,.21)
            radial,side = _rad(a),_rad(a+pi/2)
            reach = width*(1-.67*(k/8)**2)*r.uniform(.77,1.09)
            height = (.245+.065*sin(k*1.8))*(1-k/16)
            if v == 1:
                height *= 1.24
            if v == 3:
                height += .175*(1-k/8)
            if v == 5:
                height += .056*(k/8)
            path = [p, p+radial*reach*.29+Z*height*.46,
                    p+radial*reach*.67+Z*height*.7+side*.028,
                    p+radial*reach+Z*height]
            stem = path
            if l==0:
                stem = [p]
                for j in range(3):
                    elbow = path[j].lerp(path[j+1],.48)+side*(.011*sin(a*14+j*2))
                    stem.extend((elbow+Z*.008,path[j+1]))
            self.stem(stem,.015*(1-.062*k),bark,.17,True,(8,5,3)[l])
            for j in range((4,4,3)[l]):
                base = path[1+j//2]
                head = path[2+j//2]+side*((-1 if j%2 else 1)*r.uniform(.046,.115))
                head += Z*r.uniform(.012,.099)+radial*r.uniform(-.058,.035)
                branch = [base,base.lerp(head,.6)+Z*.037,head]
                self.stem(branch if l<2 else [base,head],.005,bark,.27,True,(5,3,3)[l])
                tint = mid*r.uniform(.84,1.22)
                for b in range((5,4,4)[l]):
                    axis = b*GOLDEN+a+j
                    direction = _rad(axis)
                    end = head+direction*r.uniform(.054,.12)+Z*r.uniform(-.034,.089)
                    if l == 0:
                        self.stem([head,head.lerp(end,.45)+Z*.013,end],.0024,bark,.19,True,3)
                    elif l == 1:
                        self.rows([[q-X*.0018,q+X*.0018] for q in (head,end)],self.leaf,tint,False)
                    count = (8,4,1)[l]
                    for h in range(count):
                        along = .19+.81*(h+1)/count
                        tip = head.lerp(end,along)+Z*(.013*min(along/.45,(1-along)/.55) if l==0 else 0.)
                        if l == 2:
                            tip = head
                        # Leave a few twigs bare at their ends. The lead leaf
                        # stands higher, older blades hang at many pitches.
                        if h==count-1 and l<2 and (7*k+5*j+b)%13==0:
                            continue
                        age = (1-along) if l<2 else self.dye.random()
                        if h==count-1 and l<2 and self.dye.random()>(.83,.41)[l]:
                            age = .25
                        leaf = self.pigment(tint,age,new)
                        length = (.076,.102,.168)[l]*r.uniform(.72,1.18)
                        turn = axis+h*GOLDEN if l<2 else axis
                        self.blade(tip,turn,length,length*(.292,.32,.44)[l],
                                   r.uniform(-.44,.89)+.34*along,r.uniform(.48,.97),
                                   leaf,(8,4,2)[l],r.uniform(-1.08,1.08),'fig',
                                   twist=r.uniform(-.81,.81),wave=.038)

    def palm(self):
        # The rachis and swept pinnae of the coconut, with a slender
        # ringed stipe, green crownshaft and finer leaflets for the atrium.
        l,r = self.lod,self.r
        def axis(t):
            return Z*t+X*(.030*sin(4*t))+Y*(.049*t*t)
        bark = _c('#918371')
        count = (26,15,7)[l]
        pts,radii = [],[]
        for i in range(count+1):
            z = .612*i/count
            w = .014+.014*math.exp(-31*z)+.00064*sin(36*z)
            pts.append(axis(z))
            radii.append(w)
            if i<count and l<2:
                pts.append(axis(z+.0022))
                radii.append(w*.934)
        self.trunk(pts,radii,bark,True)
        head = axis(.717)
        self.stem([pts[-1],axis(.635),head],.018,_c('#8EAA4C'),.73,False,(12,7,4)[l])
        for j in range((21,18,14)[l]):
            age = j/(20,17,13)[l]
            a = j*GOLDEN+r.uniform(-.11,.11)
            path = [head-Z*(.052*age)]
            n = (16,10,5)[l]
            length = (.238+.138*sin(age*pi*.78))*r.uniform(.93,1.07)
            pitch = 1.53-1.59*age
            bend = .36+1.71*sin(age*2.3)
            side = _rad(a+pi/2)
            for i in range(n):
                t = (i+.5)/n
                e = pitch-bend*t**1.21
                path.append(path[-1]+(_rad(a+.16*t)*cos(e)+Z*sin(e))*length/n)
            if l<2:
                self.stem(path,.0045,_c('#A0AD4F'),.12,False,(6,3)[l])
            else:
                self.rows([[p-side*.004,p+side*.004] for p in path],self.leaf,_c('#899834'),False)
            color = self.pigment(_c('#207849'),age)
            color = color.lerp(_c('#8F763F'),max(0.,age-.76)*1.19)
            pairs = (34,15,9)[l]
            for i in range(pairs):
                for sign in (-1,1):
                    t = .154+.827*(i+.26+sign*.12)/pairs
                    ix = int(t*n)
                    p = path[ix].lerp(path[ix+1],t*n-ix)
                    tangent = (path[ix+1]-path[ix]).normalized()
                    normal = tangent.cross(side).normalized()
                    sweep = .23+.8*t*t+.42*(1-age)**4+r.uniform(-.12,.12)
                    vel = (side*sign+tangent*sweep+normal*.27).normalized()
                    size = length*(.22+.072*age)*sin(pi*t)**.58*r.uniform(.88,1.13)
                    w = length*(.39,.41,.43)[l]/pairs
                    rows = []
                    for u in ((0.,.28,.53,.79,1.),(0.,.55,1.),(0.,.54,1.))[l]:
                        pos = p+size*(vel*u-Z*(.27+.68*age)*u*u)
                        width = w*(1-.935*u**3)
                        row = [pos-tangent*width,pos+tangent*width]
                        if l==0:
                            row.insert(1,pos+normal*width*.48)
                        rows.append(row)
                    self.rows(rows,self.leaf,color*r.uniform(.72,1.33),False)

    def traveller(self):
        # Distichous petioles nest into the central fan. Each paddle is
        # folded against a stout rib and torn only along the lateral veins.
        l,r = self.lod,self.r
        bark = _c('#8D714A')
        self.trunk([Z*z for z in (0.,.052,.22,.29,.315)],
                   [.057,.036,.029,.034,.031],bark,True)
        count = (19,15,11)[l]
        for i in range(count):
            angle = (2*i/(count-1)-1)*1.29+r.uniform(-.041,.041)
            t = abs(angle)/1.33
            a = (pi if angle<0 else 0)+r.uniform(-.106,.106)
            p = Z*(.30-.061*t)+_rad(a)*t*.022
            shaft = _rad(a)*sin(abs(angle))+Z*cos(angle)
            root = p+shaft*.104+Z*.031
            joint = p+shaft*r.uniform(.306,.391)+Z*.041
            petiole = _c('#93A743').lerp(_c('#BD6731'),.72*t*t)
            self.stem([p,root,joint] if l<2 else [p,joint],.014,petiole,.23,
                      False,(8,5,3)[l])
            color = self.pigment(_c('#236E47'),t)
            color = color.lerp(_c('#B09940'),max(0.,t-.71)*2)*r.uniform(.74,1.12)
            size = r.uniform(.29,.372)*(1-.2*t)
            if l<2:
                # Alternate exposed dry margins at the bottom of each sheath.
                self.blade(p,a,.156,.02,1.46-.57*t,.35,petiole*.73,(7,3)[l],.0,'strap')
            self.blade(joint,a,size,size*.248,1.48-1.24*t,
                       .179+.58*t,color,(29,13,6)[l],r.uniform(.75,1.42)*(1 if i%3 else -1),
                       'banana',(4,2,1)[l],r.uniform(-.8,.8),.089)

    def flowers(self,heliconia):
        l,r = self.lod,self.r
        # A torch of overlapping waxy bracts, or the alternate open beaks
        # of a small parrot's heliconia. Only two of the shrubs bear flowers.
        count = (2,2,1)[l]
        for i in range(count):
            d = _rad(-1.2+i*2.15)
            head = d*(.29-.037*i)+Z*(.78-.18*i)
            self.stem([O,head*.48-d*.056,head] if not l else [O,head],
                      .012,_c('#779842'),.65,False,(8,4,3)[l])
            n = ((8,6,4) if heliconia else (27,16,6))[l]
            for j in range(n):
                t = j/(n-1)
                a = (i+pi*(j%2)+.21) if heliconia else j*GOLDEN
                if heliconia:
                    color = _c('#E13A1A').lerp(_c('#FFCA38'),t)
                    p = head+Z*(.175*t)
                    size = .167-.086*t
                    if j:
                        self.stem([p-Z*(.175/(n-1)),p],.0076,color,.89,False,3)
                    self.blade(p,a,size,.024,.86-.16*t,.29,color,
                               (9,4,2)[l],0.,'strap',(2,1,1)[l],.1)
                else:
                    color = _c('#D62D46').lerp(_c('#FF926F'),t*.88)
                    p = head+Z*(.077*t)
                    size = .115-.063*t
                    self.blade(p,a,size,size*.39,.72+.83*t,.79-.73*t,color,
                               (9,4,2)[l],.12,'banana',(3,1,1)[l],.26)

    def shrub(self):
        v,l,r = self.v,self.lod,self.r
        green = _c(('#1C6544','#195C3D','#438345','#387544','#30744B','#357243')[v])
        stem = _c('#90A244')
        count = (18,15,10)[l]
        banana = v==2
        if v>=4:
            self.flowers(v==5)
        if banana:
            self.stem([O,Z*.17,Z*.31],.057,_c('#9A9F51'),.48,False,(12,7,4)[l])
        for i in range(count):
            t = i/(count-1)
            a = i*GOLDEN+r.uniform(-.12,.12)+v
            reach = (.035+.365*t)*r.uniform(.82,1.12)
            root = _rad(a)*(.018 if banana else .039)+Z*(.199 if banana else .008)
            joint = _rad(a)*reach+Z*((.53-.31*t)*r.uniform(.86,1.15)+.102*banana)
            self.stem([root,root.lerp(joint,.53)-_rad(a)*.038,joint] if l<2 else [root,joint],
                      .014 if banana else .0092,stem,.52,False,(7,4,3)[l])
            color = self.pigment(green,t)
            size = r.uniform(.45,.62)*(.75+.36*sin(pi*(.86*t+.043)))
            shape = ('heart','split','banana','striped','strap','banana')[v]
            self.blade(joint,a,size,size*(.405,.434,.213,.278,.164,.223)[v],
                       1.27-.82*t+r.uniform(-.155,.14),.38+.64*t,color,
                       (25,10,5)[l] if v==1 else (17,9,5)[l],r.uniform(-.48,.48),
                       shape,(3,2,1)[l],r.uniform(-.6,.6),.083 if banana else .06)

    def fern(self):
        v,l,r = self.v,self.lod,self.r
        if v in (1,4):
            return self.pinnate()
        brom = v in (2,5)
        count = (35,28,17)[l]
        green = _c(('#438B45','#3F7935','#216B55','#347B46','#477430','#2B7050')[v])
        for i in range(count):
            t = i/(count-1)
            a = i*GOLDEN+v+r.uniform(-.12,.12)
            size = (.58+.55*sin(pi*t*.83))*r.uniform(.76,1.11)
            color = self.pigment(green,t)
            if brom and t<.31:
                color = _c('#FF6043' if v==2 else '#E03657').lerp(_c('#FFA638'),1-t*3.)
                size *= .97
            self.blade(_rad(a)*.024+Z*.01,a,size,size*(.132 if brom else .122),
                       1.52-.93*t+r.uniform(-.066,.066),.24+.49*t,color,
                       (24,10,5)[l],r.uniform(-.32,.32),'strap',(3,2,1)[l],
                       r.uniform(-.65,.65),.036 if brom else (.245 if v==3 else .16))

    def pinnate(self):
        l,r = self.lod,self.r
        count = (16,13,8)[l]
        for i in range(count):
            age = i/(count-1)
            a = i*GOLDEN
            lift = 1.51-.73*age+(.092 if self.v==4 else 0.)
            d = _rad(a)
            size = (.65+.55*sin(pi*age*.85))*r.uniform(.78,1.17)
            def along(t):
                return (d*(cos(lift)*t+.33*t*t)+Z*(sin(lift)*t-(.26+.33*age)*t*t))*size
            n = (14,8,4)[l]
            path = [along(i/n) for i in range(n+1)]
            color = self.pigment(_c('#32763E' if self.v==1 else '#45803E'),age)
            if l<2:
                self.stem(path,.008,_c('#8DA640'),.15,False,3)
            else:
                self.rows([[p-_rad(a+pi/2)*.009,p+_rad(a+pi/2)*.009] for p in path],
                          self.leaf,color,False)
            for j in range(n):
                for sign in (-1,1):
                    t = .129+.852*(j+.31+.14*sign)/n
                    length = .212*size*sin(pi*t)**.65
                    if self.v==4:
                        length *= .73
                    j0 = int(t*n)
                    start = path[j0].lerp(path[j0+1],t*n-j0)
                    self.blade(start,a+sign*(1.29-.51*t),length,
                               size*(.026,.046,.078)[l],.36-.57*t,.33,
                               color*r.uniform(.78,1.27),(6,2,1)[l],sign*.21,
                               'oval' if self.v==1 else 'banana')

    def hanging(self):
        l,v,r = self.lod,self.v,self.r
        green = _c(('#206947','#4C8741','#306E50','#246750','#477638','#24704C')[v])
        # The leaders separate over the lip. Vary the free drop, lateral sweep,
        # distance out from the wall and internode spacing independently.
        width = (.53,.57,.49,.61,.55,.46)[v]
        lengths = (1.,.74,.56,.38,.23)
        positions = ((-.26,.47,-.49,.12,.3),(.17,-.48,-.16,.48,.31),
                     (-.45,.41,.02,-.21,.24))
        for i in range((5,5,3)[l]):
            x = width*positions[v%3][i]
            length = lengths[i]+(.0 if not i else .071*sin(i*3.7+v*4.3))
            n = round((16,12,7)[l]*length)+1
            phase = .8*v+2.27*i
            path = []
            for j in range(n+1):
                t = j/n
                drop = t*length
                drift = .066*sin(6.2*drop+phase)+.045*sin(11*drop+.56*phase)
                away = (.105+.054*cos(6*drop+phase))*(1-math.exp(-29*drop))
                path.append(X*(x+drift*(.25+.75*t)+.22*x*t)-Y*away-Z*drop)
            self.stem(path,.0048,_c('#61773E'),.33,False,(6,4,3)[l])
            for j,p in enumerate(path[1:]):
                t = (j+1)/n
                sign = (-1)**(j+i)
                if j==0 and l<2:
                    self.blade(path[0],-pi/2+.48*sin(phase),.135,.049,-.32,.83,green,
                               (8,4)[l],.133*cos(i),'heart')
                a = -pi/2+sign*r.uniform(.43,1.87)
                color = self.pigment(green,1-t)
                size = (.113,.129,.16)[l]*(1.12-.49*t)*r.uniform(.75,1.2)
                size *= (1.,1.05,.78,.96,.87,.74)[v]
                self.blade(p,a,size,size*(.4,.37,.32,.415,.451,.37)[v],
                           r.uniform(-1.08,.14),r.uniform(.5,.91),color,(12,5,2)[l],
                           sign*r.uniform(.16,1.31),('heart','heart','oval','silver','banana','oval')[v],
                           (3,1,1)[l],r.uniform(-.55,.55),.05)

    def finish(self, name, down):
        # Seat the cut surface in the planter. Scale equally on all axes.
        sign = -1 if down else 1
        base = min(sign*p.z for p in self.verts)
        scale = 1/(max(sign*p.z for p in self.verts)-base)
        self.verts = [(p-Z*(sign*base))*scale for p in self.verts]
        return self.mesh(name)


def _master(family, v, lod):
    name = 'Jewel-%s-%d-L%d' % (family,v,lod)
    me = bpy.data.meshes.get(name)
    if me is None:
        plant = _Plant(v,lod)
        getattr(plant,family)()
        me = plant.finish(name,family=='hanging')
    return K.link(bpy.data.objects.new(name,me))


def tree(v=0,lod=0):
    return _master('tree',v,lod)


def shrub(v=0,lod=0):
    return _master('shrub',v,lod)


def fern(v=0,lod=0):
    return _master('fern',v,lod)


def hanging(v=0,lod=0):
    return _master('hanging',v,lod)


def _study(lod=0):
    """Run with python -m models.jewel_plants. No film scene changes."""
    import time
    import sys
    if sys.platform == 'darwin':
        raise RuntimeError('Render on the project GPU only')
    scene = K.reset()
    start = time.perf_counter()
    def place(f,v,pos,size,yaw=0):
        K.at(f(v,lod),pos,(0,0,yaw),(size,)*3)

    place(tree,0,(-.146,.03,0),1.30,.45)
    place(tree,2,(.281,.256,0),1.41,-.33)
    place(shrub,1,(-.332,-.24,0),.386,.53)
    place(shrub,2,(.37,-.116,0),.43,.59)
    place(fern,0,(.08,-.4,0),.239,1.3)
    place(fern,2,(.414,-.317,0),.167)
    place(fern,1,(-.427,.14,0),.23)
    place(shrub,4,(.054,.041,0),.372,-.36)
    place(hanging,0,(-.189,-.577,.002),.656,-.33)
    place(hanging,1,(.281,-.537,.002),.47,.49)
    print('Grove build',round(time.perf_counter()-start,3),flush=True)
    K.world(k=.32,sky=(.22,.29,.56),ground=(.14,.17,.28))
    base = K.mat('Valley basalt','#314450',rough=.43,ao=0,bump=.06,bump_scale=36.)
    brass = K.mat('Valley trim','#CD985D',rough=.31,metal=.73,ao=0)
    edge = K.mat('Valley coping','#AB9E8B',rough=.55,bump=.04,ao=0)
    K.cyl(.583,.668,(0,0,-.729),base,r=.031,seg=144)
    K.cyl(.609,.051,(0,0,-.061),edge,r=.009,seg=144)
    K.cyl(.592,.013,(0,0,-.074),brass,r=.003,seg=144)
    K.cyl(.567,.025,(0,0,-.025),K.mat('Loam','#302924',ao=0,bump=.27),r=.005)
    K.cyl(.54,.043,(0,0,-.75),brass,r=.01,seg=128)
    K.box((24.,24.,.04),(0,0,-.79),K.mat('Wet slate','#162737',rough=.32,ao=0))
    K.box((16.,.05,10.),(0,1.99,-.8),K.mat('Blue hour','#233552',ao=0))
    K.light('AREA',(-1.84,-1.75,2.59),(0,0,.43),k=94,size=1.53,color=(1.,.68,.42))
    K.light('AREA',(1.67,.98,1.65),(0,0,.53),k=191,size=.64,size_y=2.6,color=(.34,.46,1.))
    K.light('AREA',(-.83,.85,1.83),(0,0,.55),k=59,size=.79,color=(.91,.94,1.))
    K.light('AREA',(.31,-1.86,.36),(0,0,.211),k=22,size=1.48,color=(.84,.91,1.))
    K.light('POINT',(-.109,-.197,.082),k=2.4,size=.062,color=(1.,.52,.18))
    K.light('POINT',(.85,-.85,-.43),k=7.,size=.17,color=(1.,.48,.22))
    K.light('POINT',(.08,.81,.58),k=25.,size=.38,color=(.34,.38,1.))
    K.shot('jewel-plants-%d.png'%lod,(.49,-6.05,1.66),(.022,0,.338),lens=83,
           res=(1080,1920),samples=42)



def _gallery():
    """Middle-distance model sheet. Same light and distance for all species."""
    import sys
    if sys.platform=='darwin':
        raise RuntimeError('Render on the project GPU only')
    K.reset()
    K.world(k=.28, sky=(.31,.42,.63),ground=(.27,.26,.32))
    mat = K.mat('Gallery sill','#405565',rough=.56,ao=0)
    wall = K.mat('Gallery slate','#233447',rough=.71,ao=0)
    K.box((14.,.062,9.),(0,1.18,-4.5),wall)
    for f, z, size in ((tree,.72,1.32),(shrub,-.26,.71),(fern,-1.07,.56),(hanging,-1.18,1.)):
        for v in range(6):
            x = (v-2.5)*1.71
            K.at(f(v,1),(x,-.475 if f==hanging else 0,z),(0,0,.05),(size,)*3)
        if f!=hanging:
            K.box((10.43,.95,.10),(0,0,z-.10),mat,r=.022)
    K.light('AREA',(-2.6,-3.8,5.),(0,0,0),k=730,size=5.5,size_y=3.6,color=(1.,.89,.7))
    K.light('AREA',(3.,-2.52,1.),(0,0,0),k=228,size=3.6,color=(.8,.91,1.))
    K.light('AREA',(.1,.85,3.),(0,0,0),k=533,size=9.,size_y=.57,color=(.45,.66,1.))
    K.light('AREA',(.5,-4.18,-1.13),(0,0,0),k=242,size=7.,size_y=1.8,color=(1.,.93,.84))
    for z in (.385,-.439):
        K.light('AREA',(0,-.68,z),(0.,.0,z-.39),k=41.,size=10.,size_y=.18,color=(1.,.83,.56))
    cam = K.camera((0,-16.,3.1),(0.,0.,-.06))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 10.68
    K.shot('jewel-plants-gallery.png',res=(2100,960),samples=24)

if __name__ == '__main__':
    import sys
    if 'proofs' in sys.argv:
        _study(0)
        _gallery()
    elif 'gallery' in sys.argv:
        _gallery()
    else:
        _study(int(sys.argv[1]) if len(sys.argv)>1 else 0)

