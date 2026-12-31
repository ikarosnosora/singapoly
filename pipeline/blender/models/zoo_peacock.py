"""Sentosa. The train has a lifted tail underneath it and seven independently
spreading courses of coverts. Local +Z is along a rachis, -Y faces the viewer.
"""
from fx.zoo_b import (K, V, Sheets, sin, cos, pi, tau, rad, ease, bump, mix,
                      feather_mat, colour, joint, child, oval, hull, eye, spline)
import random

NECK=[
    (.173,.038,.006,.010),(.19,.04,.083,.119),(.242,.047,.15,.209),
    (.329,.053,.186,.28),(.426,.051,.194,.305),(.489,.040,.169,.283),
    (.545,-.008,.137,.218),(.59,-.108,.107,.114),(.653,-.154,.078,.077),
    (.74,-.177,.062,.060),(.802,-.183,.054,.051),(.85,-.183,.055,.048),
    (.88,-.183,.038,.033)]


def body(b):
    hull(b,'silk underdown',NECK,K.mat('Pavo down','#073666',rough=.48,ao=0))
    rows=spline(NECK,6)
    def at(z,a,h):
        for (z0,*p),(z1,*q) in zip(rows,rows[1:]):
            if z0<=z<=z1:
                y,w,d=mix(p,q,(z-z0)/(z1-z0))
                return ((w+h)*sin(a),y-(d+h)*cos(a),z)
        raise ValueError(z)
    tract=Sheets(); rng=random.Random(30)
    for i in range(28):
        base=.854-.023*i
        n=round(17+20*ease(.72,.4,base))
        for j in range(n):
            a=tau*(j+.5*(i%2))/n
            z=base+rng.uniform(-.002,.002)
            if cos(a)<.03 and .55<z<.63: continue
            blue=colour('#0951BA'); sea=colour('#00C3BC')
            k=ease(.79,.39,z)
            c=mix(blue,colour('#008DAB'),k)
            c=mix(c,colour('#052441'),ease(.35,.22,z))
            e=mix(colour('#00AEC6'),sea,k)
            if cos(a)<-.08 and z<.60:
                c,e=colour('#206764'),colour('#A5C755')
            h=rng.uniform(.94,1.08)
            for l,(u,w) in enumerate(((0,.47),(.27,.91),(.60,1),(.86,.74),(.97,.41),(1,.04))):
                pts=[]; colors=[]
                for x in (-1,-.58,0,.58,1):
                    v=z-.042*u
                    pts.append(at(v,a+x*w*4.12/n, .001+u*.0075-.0027*x*x*w))
                    colors.append((.83+.19*u-.22*x*x-.13*(l==5))*h)
                tract.row(pts,[tuple(f*k for f in c) for k in colors],
                          [tuple(f*k for f in e) for k in colors],l)
    tract.finish(b,'lapping sapphire hackles',feather_mat('sapphire',1.,.40,.36))
    for s in (-1,1):
        w=joint('mantle',b)
        oval(w,'primaries',(s*.129,.103,.383),(.086,.257,.139),
             K.mat('indigo','#102839',rough=.47),(-.19,0,0),4)
        A=Sheets()
        for j in range(10):
            t=j/9
            A.plume((s*.161,-.055,.38+.085*t),(s*(.15-.07*t),.312+.116*t,.222+.115*t),
                    (s,.14,-.5),.041,colour('#C26E3C' if j<4 else '#1E3442'),cam=.46)
        for i in range(6):
            for j in range(11):
                a=-1.24+.241*j+.083*(i%2)
                def xy(q,l):
                    u=cos(a)**.54
                    return (s*(.109+(.117+l)*u*cos(q)),.093+.236*sin(a)+.021*cos(q),.399+.146*u*sin(q)-.052*sin(a))
                c=colour(['#89AB4A','#448854','#126655','#095653','#073844','#102C40'][i])
                A.plume(xy(1.63-.39*i,0),xy(.95-.39*i,.012),
                        (s*cos(a),sin(a)*.45,.79-.24*i),.033*(.5+.5*cos(a)),c,colour('#00A886'),cam=.22)
        A.finish(w,'peacock shoulder',feather_mat('mantle',.76,.30,.39))


def face(h):
    blue=K.mat('Pavo crown','#0656A5',rough=.32,metal=.33,coat=.19)
    oval(h,'crown',(0,0,.004),(.085,.096,.084),blue,level=5)
    mask=Sheets()
    for s in (-1,1):
        # White bare skin above and below the dark stripe through the eye.
        for low in (False,True):
            for i,(v,d) in enumerate(((-.99,.02),(-.71,.68),(-.4,1),(-.12,1),(.19,.72),(.58,.2),(.75,.02))):
                p=[]
                for j in range(6):
                    a=v-.24*low
                    e=(-.34+.13*v if low else .286+.19*v)+(j/5-.5)*d*(.49 if low else .263)
                    p.append((s*.087*cos(e)*cos(a),.098*cos(e)*sin(a),.004+.086*sin(e)))
                mask.row(p,[colour('#F3F0DA')]*6,step=i)
        eye(h,(s*.081,-.023,.013),s,.017,'#814725',.24)
    mask.finish(h,'ivory face patches',feather_mat('mask',0,0,.49))
    for top in (1,-1):
        m=K.mat('slate keratin', '#B5A597' if top>0 else '#6C5E51',rough=.30,coat=.23)
        hull(h,'bill',[(y,z+top*r,w,r) for y,z,w,r in [
            (-.169,-.026,.001,.001),(-.154,-.015,.010,.006),
            (-.118,-.009,.025,.011),(-.085,-.008,.036,.019),(-.062,-.011,.04,.016)]],m,'Y')
    for s in (-1,1):
        oval(h,'nares',(s*.018,-.113,.009),(.004,.010,.003),K.mat('nares','#3D3635'),(.23,0,-s*.28))
    crest=joint('crest • follow',h,(0,.016,.072))
    tips=Sheets()
    for i in range(15):
        v=i/14*2-1
        end=V((.015*sin(i*2.4)+v*.028,.066+v*.083,.134-.038*v*v-.022*v+.004*sin(i*4)))
        tips.stem([(.005*sin(i),v*.016,0),end*.60+V((0,-.008,0)),end],
                  [.0024,.00165,.0015],colour('#4B4442'))
        d=end.normalized()
        tips.plume(end-d*.014,end+d*.023,(1,-.40,.1),.014,colour('#0261B0'),colour('#04CFBE'),cam=.25)
    tips.finish(crest,'fan crest',feather_mat('crest',1,.4,.32))
    return crest


def ocellus(A,L,W,phase):
    """Rounded bronze medallion, turquoise lagoon and indented violet eye.
    Nested rings follow the same folded plane as the surrounding vane."""
    def y(x,z):
        return .013*(x/W)**2-.041*(z/L)**2+.015*sin(phase)*x
    for i,(r,d,c,f) in enumerate([
        (1.0,0,'#133F37','#3F8052'),(.96,0,'#86C368','#A7BC52'),
        (.88,0,'#375926','#529633'),(.83,0,'#8C6026','#C9974A'),
        (.71,0,'#DA9D3D','#F4C355'),(.63,.024,'#784421','#A5632D'),
        (.60,.032,'#006FA0','#089C93'),(.55,.044,'#00C7E1','#29D8B4'),
        (.43,.067,'#0C8ED2','#008AA4'),(.386,.082,'#242281','#103C86'),
        (.30,.114,'#0B1046','#092853'),(.168,.139,'#0C0C33','#12205C'),
        (.002,.160,'#0C0C33','#12205C')]):
        P=[]; C=[]; D=[]
        for j in range(40):
            a=j*tau/40
            x=W*.825*r*sin(a)*(1+.145*cos(a))
            z=L-W*(1.43-1.03*(d+r*cos(a)+(max(0,-cos(a))**16)*(.135 if .18<r<.43 else 0)))
            P.append((x,y(x,z)-.003-.003*(1-r),z))
            k=.96+.095*sin(a*11+phase)
            C.append(colour(c,k)); D.append(colour(f,k))
        A.row(P,C,D,i,True)
    return y


def feather(parent,L,W,phase):
    a=Sheets()
    y=ocellus(a,L,W,phase)
    profile=[(.0,.12),(.09,.29),(.23,.64),(.42,.82),(.66,.95),(.84,1),(.92,.98),(.966,.84),(.995,.55),(1,.08)]
    for j,(v,w) in enumerate(spline(profile,4)):
        p=[]; c=[]; f=[]
        for q in (-1,-.83,-.61,-.42,-.23,-.04,0,.04,.23,.42,.61,.83,1):
            x=W*w*q*(1-.055*abs(q)**5*(sin(j*2.4+phase)+1))
            z=L*v+W*.38*abs(q)**1.5*sin(v*pi)
            p.append((x,y(x,z),z))
            k=.68+.28*cos(2.22*j+phase)+.16*abs(q)+.15*v
            c.append(colour('#377436' if q<0 else '#286143',k))
            f.append(colour('#B6AD44' if q<0 else '#6FA04B',k))
        a.row(p,c,f,j)
    for s in (-1,1):
        for j in range(27):
            v=.14+.78*j/27
            w=next(w+(u-w)*(v-h)/(k-h) for (h,w),(k,u) in zip(profile,profile[1:]) if h<=v<=k)
            col=colour(('#718E39','#92A752','#277951','#548641')[j%4],.80+.16*sin(phase+j))
            for i in range(6):
                t=i/5
                x=W*s*w*(.025+t*(1.11+.25*sin(j+phase)))
                z=L*v+(min(L*(1-v),.18)*(.84+.27*sin(j*3.6)))*(t**1.54)
                h=W*(.036+.015*sin(j*4+phase))*(1.1-.89*t)
                a.row([(x,y(x,z)-.001,z-h),(x,y(x,z)-.001,z+h)],[col,col],
                      [colour('#C1B14D')]*2,i)
    P=[(0,y(0,z)-.0018,z) for z in [(L-W*2.38)*i/12 for i in range(13)]]
    a.stem(P,[.0033-.00225*j/12 for j in range(13)],colour('#D4B472'),6)
    return a.finish(parent,'ocellated covert',feather_mat('train',.95,.37,.37))


def train(parent):
    rng=random.Random(72)
    vanes=[]
    for layer,n in enumerate((10,13,15,18,20,23,25)):
        length=.484+layer*.171
        w=.068+.0025*layer
        masters=[feather(parent,length,w,j*2.14+layer) for j in range(3)]
        for j in range(n):
            q=masters[j] if j<3 else child(K.link(masters[j%3].copy()),parent)
            a=((j+.5)/n-.5)*rad(202)+rng.uniform(-.017,.017)
            k=rng.uniform(.975,1.027)*(1-.050*abs(a)**2)
            q.scale=(rng.uniform(.98,1.05),1,k)
            q.rotation_mode='YXZ'
            q.location=(.067*sin(a),.174+.023*layer+.023*abs(a),.484-.015*layer-.032*abs(a))
            vanes.append((q,a,layer,rng.uniform(-.065,.065)))
    return vanes


def rig():
    root=joint('Pavo cristatus')
    b=joint('breast • breathe',root)
    body(b)
    h=joint('head • look',b,(0,-.183,.851))
    crest=face(h)
    train_root=joint('train • settle',b)
    vanes=train(train_root)
    shin=K.mat('tarsus','#99816A',rough=.49,bump=.06,bump_scale=160)
    legs=[]
    for s in (-1,1):
        leg=joint('hock',root,(s*.073,-.012,.017)); legs.append(leg)
        hull(leg,'shank',[(0,0,.014,.014),(.025,.004,.013,.013),(.08,.014,.012,.012),(.164,.043,.019,.018),
                          (.18,.041,.018,.020),(.239,.01,.033,.045),(.27,.00,.028,.039)],shin,seg=18)
        scutes=Sheets()
        for j in range(12):
            z=.012+j*.011
            y=.20*z+.014*(z/.15)**3
            p=[(.0135*sin(t),y-.0135*cos(t),z-.003*cos(t)) for t in (-1.48,-1,-.5,0,.5,1,1.48)]
            scutes.stem(p,[.0011]*len(p),colour('#C3AC90'),5)
        scutes.finish(leg,'tarsal scutes',feather_mat('scutes',0,0,.45))
        A=Sheets()
        for j in (-1,0,1,2):
            p=V((s*.073,-.012,.015))
            d=V((j*.049,-.094+.022*abs(j),-.008)) if j!=2 else V((s*.016,.060,-.008))
            A.stem([p,p+d*.32,p+d*.66,p+d,p+d*1.10],[.012,.009,.008,.006,.001],colour('#89745E'),9)
            A.stem([p+d*.94,p+d*1.1,p+d*1.17],[.006,.003,.0004],colour('#3C3735'))
        A.finish(root,'toes',feather_mat('foot',0,0,.48))
    def animate(t,action=None):
        if action=='folded': t=0.
        if action=='display': t=3.85
        rise=ease(.60,3.46,t); dip=bump(.51,.88,1.48,t)
        b.location.z=.021*rise-.031*dip+.002*sin(t*3.7)
        for o in legs: o.scale.z=1+b.location.z/.26
        left=ease(.12,.49,t); right=ease(1.06,1.41,t)
        h.rotation_euler=(rad(-4+7*dip+5*bump(1.06,1.25,1.55,t)),
                          rad(5*left-9*right),rad(8-41*left+101*right-15*ease(3.25,3.77,t)))
        crest.rotation_euler.x=.21*bump(.24,.45,.74,t)-.25*bump(1.21,1.43,1.8,t)
        train_root.rotation_euler.z=.038*sin(6*(t-3))*bump(2.5,3.45,4.45,t)
        for q,a,layer,phase in vanes:
            lag=.27*abs(a)+phase+layer*.015
            k=ease(.87+lag,3.17+lag,t)
            pitch=ease(.66+lag*.3,2.89+lag,t)
            flex=.018*bump(2.77+lag,3.32+lag,3.94+lag,t)
            q.rotation_euler=(rad(-104+layer*.7)*(1-pitch)+(-.13+.055*abs(a))*pitch,
                              a*(.045+.955*k+flex),phase+.115*a*k)
    animate(0)
    return root,[b,h,crest,train_root,*legs,*(q[0] for q in vanes)],animate


def build():
    r,_,pose=rig(); pose(3.85)
    return [r,*r.children_recursive]
