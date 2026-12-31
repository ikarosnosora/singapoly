"""Oriental pied hornbill. Bill and casque follow the male seen at Changi.
The fruit travels between two known points in the gape in world space, then
rides down the bill. Legs compress over anchored toes after the flare.
"""
from mathutils import Euler
from fx.zoo_b import (K, V, Sheets, sin, cos, pi, tau, rad, ease, bump, mix,
                      feather_mat, colour, joint, child, oval, hull, eye, spline)


def bill(head):
    jaw=joint('mandible • gape',head,(0,-.056,-.014))
    ivory=feather_mat('laminated horn',0,.035,.33,.23)
    # The seam is an arc. Each half is a flattened elliptical section at the lip.
    stations=[(.044,-.026,.070,.084,.060),(.094,-.006,.065,.070,.059),
              (.152,.006,.054,.055,.052),(.224,.005,.041,.045,.042),
              (.290,-.011,.026,.033,.026),(.334,-.033,.011,.016,.012),
              (.348,-.046,.001,.001,.001)]
    for top,parent in ((1,head),(-1,jaw)):
        a=Sheets()
        for i,(d,z,w,h,k) in enumerate(spline(stations,7)):
            pts=[]; cs=[]
            for j in range(40):
                u=j*tau/40; height=max(0,cos(u))**.86
                x=w*sin(u)
                pos=V((x,-d,z+top*(.001+height*(h if top>0 else k))))
                pts.append(pos if top>0 else pos-jaw.location)
                tint=mix(colour('#D89B4E'),colour('#FFEDB1'),ease(.02,.74,height)*.64+.30*ease(.14,.31,d))
                if top<0: tint=mix(tint,colour('#FFF1BF'),.46)
                rim=ease(.13,.018,height)
                dark=max(.97*rim,ease(.108,.095,d-.019*height+.003*sin(9*u)))
                cs.append(mix(tint,colour('#30262A'),dark))
            a.row(pts,cs,step=i,loop=True)
        a.finish(parent,'maxilla' if top>0 else 'mandible',ivory)
    casque=Sheets()
    for i,(d,z,w,r) in enumerate(spline([
        (-.022,.089,.003,.002),(.002,.085,.039,.023),(.051,.093,.059,.043),
        (.122,.108,.052,.053),(.183,.118,.043,.049),(.216,.132,.033,.035),
        (.249,.148,.016,.013),(.253,.151,.001,.001)],6)):
        pts=[]; cs=[]
        for j in range(48):
            u=j*tau/48; x=w*sin(u); v=cos(u)
            pts.append((x,-d,z+r*v))
            c=mix(colour('#EABB60'),colour('#FFF1B7'),.53+.38*v+.043*sin(18*u))
            k=max(ease(.052,.033,d+.012*v), ease(.192,.20,d-.066*v+.003*sin(7*u)))
            cs.append(mix(c,colour('#211E24'),k))
        casque.row(pts,cs,step=i,loop=True)
    casque.finish(head,'hollow casque',ivory)
    return jaw


def face(head,black):
    oval(head,'crown',(0,.01,0),(.114,.124,.113),black,level=5)
    mask=Sheets()
    for s in (-1,1):
        for low in (False,True):
            for i,(a,w) in enumerate(spline([(-1.17,.04),(-.84,.82),(-.48,1),(-.16,.70),(.18,.31),(.44,.005)],3)):
                p=[]; c=[]
                for j in range(9):
                    k=j/4-1
                    e=(-.60+.215*k*w if low else .118+.353*k*w)+.065*sin(4*a)
                    phi=a-(.17 if low else 0)
                    p.append((s*.116*cos(e)*cos(phi),.01+.126*cos(e)*sin(phi),.115*sin(e)))
                    c.append(mix(colour('#F8F5DF'),colour('#96CED2'),(1-abs(k))*.58))
                mask.row(p,c,step=i)
        eye(head,(s*.102,-.049,.009),s,.021,'#663B20',.43)
    mask.finish(head,'pale orbital skin',feather_mat('orbital',0,.0,.49))
    return bill(head)


def wing(b,s,black):
    w=joint('shoulder',b,(s*.117,-.069,.324))
    shoulder=oval(w,'scapula',(s*.006,.13,-.064),(.05,.182,.089),black,(-.54,0,0),4)
    def sheets(opening):
        a=Sheets()
        def p(span,chord,lift=0):
            # Chordwise camber continues into the wrist as the hand folds.
            x=.015+.049*sin(pi*span)-.024*span**3+.008*(1-chord)
            folded=V((s*x,.325*span+.035*chord,-.19*span-.077*chord))
            spread=V((s*(.536*span+.052*chord),.025+.253*chord-.057*span,
                      .055*sin(span*pi)-.056*chord))
            return folded.lerp(spread,opening)+V((s*lift*(1-opening),0,lift*opening))
        normal=(s*(1-opening),.15,opening+.18)
        for i in range(15):
            v=i/14
            start=p(.44*v,.07,.001)
            tip=p(.35+.72*v,.96-.91*v**3)
            a.plume(start,tip,normal,.036+.007*v,colour('#141822'),colour('#283744'),.14)
            a.plume(start.lerp(tip,.85+.08*v),tip+V((s*.006,0,-.003)),normal,.027,
                    colour('#F2F0DB'),cam=.15)
        for row in range(4):
            for j in range(10-row):
                v=(j+.44*(row%2))/10
                start=p(v*.78,.10*row,.012+row*.004)
                end=p(v*.82+.20,.45+.089*row-.21*v,.013+.005*row)
                c=colour(('#252E34','#1C2532','#17202A','#1E2831')[row],1+.1*sin(j))
                a.plume(start,end,normal,.025,c,colour('#30414D'),.23)
        return a
    folded=sheets(0)
    wing=folded.finish(w,'primaries • fold',feather_mat('hornbill wing',.43,.13,.43))
    wing.shape_key_add(name='Basis')
    key=wing.shape_key_add(name='Flare')
    key.data.foreach_set('co',[u for v in sheets(1).v for u in v])
    mantle=Sheets()
    for j in range(5):
        for i in range(8-j):
            v=-.91+.255*i+.063*(j%2)
            def patch(u,l):
                return (s*(.051+l)*cos(u)*cos(v),.182*sin(v),.09*sin(u)*cos(v))
            mantle.plume(patch(1.32-.39*j,0),patch(.52-.39*j,.008),
                         (s,.32*sin(v),.61-.28*j),.023,colour('#1B2430',.91+.14*cos(i*2+j)),
                         colour('#354454'),.15)
    mantle.finish(shoulder,'scapulars',feather_mat('hornbill wing',.43,.13,.43))
    return w,wing,shoulder,key


def tail(b):
    obj=joint('rectrices',b,(0,.155,.199))
    a=Sheets()
    for i in range(-5,6):
        v=i/5
        p=V((.041*v,-.063,.011-.007*abs(v)))
        q=V((.104*v,.448-.046*v*v,.023-.031*abs(v)))
        a.plume(p,q,(0,0,1),.033,colour('#16202B'))
        if abs(i)>1:
            for side in (-1,1):
                off=V((0,0,.003*side))
                a.plume(p.lerp(q,.35 if side<0 else .71)+off,q+off,
                        (0,0,side),.030,colour('#FFF8E8'),cam=.084)
    a.finish(obj,'white tipped tail',feather_mat('tail edge',0,.03,.46))
    return obj


def feet(r,s):
    foot=joint('grip',r,(s*.067,0,0))
    a=Sheets()
    for j in (-1,0,1,2):
        x=.019*j if j!=2 else -.011*s
        d=1 if j==2 else -1
        P=[(.18*x,0,.018),(.53*x,d*.023,.013),(x,d*.043,.010),
           (x*1.2,d*.055,-.001),(x*1.25,d*.057,-.018)]
        a.stem(P,[.012,.010,.009,.008,.006],colour('#655D54'),9)
        a.stem([P[-2],P[-1],(x*1.3,d*.056,-.027),(x*1.30,d*.051,-.034)],
               [.007,.006,.004,.0003],colour('#201E20'),8)
    a.finish(foot,'curled toes',feather_mat('claws',0,.05,.43))
    hull(foot,'tarsus',[(.012,0,.015,.016),(.072,.015,.017,.015),
                         (.106,.024,.020,.019),(.166,-.001,.029,.034)],
         K.mat('hornbill legs','#645B53',rough=.48),seg=20)
    return foot


def rig():
    root=joint('Anthracoceros albirostris')
    r=joint('approach',root)
    b=joint('breast',r)
    black=K.mat('satin black','#121A24',rough=.39,coat=.074,coat_rough=.33,sheen=.078,bump=.035,bump_scale=177)
    white=K.mat('breast ivory','#FEF6E4',rough=.55,sheen=.18,bump=.05,bump_scale=146)
    hull(b,'snow belly',[(.071,.075,.012,.028),(.086,.084,.083,.125),(.150,.062,.131,.184),
                          (.215,.027,.151,.185),(.291,.0,.132,.145),(.353,-.02,.102,.099),
                          (.386,-.02,.040,.052)],white)
    hull(b,'nape',[(.267,-.052,.047,.075),(.293,-.045,.098,.112),(.340,-.014,.126,.137),
                   (.406,-.021,.103,.109),(.466,-.051,.091,.093),
                   (.523,-.066,.096,.087),(.584,-.067,.05,.048)],black)
    head=joint('look',b,(0,-.071,.531))
    jaw=face(head,black)
    wings=[wing(b,s,black) for s in (-1,1)]
    feet_=[feet(r,s) for s in (-1,1)]
    fan=tail(b)
    berry=joint('fig • flight',r)
    oval(berry,'wild fig',(0,0,0),(.031,.031,.033),
         K.mat('fig skin','#D42A1A',rough=.30,coat=.38,coat_rough=.15,bump=.076,bump_scale=241),level=4)
    oval(berry,'calyx',(0,0,.030),(.011,.011,.004),K.mat('calyx','#4D5C2C'),level=3)
    def angles(t):
        pitch=(4-17*bump(.86,1.08,1.46,t)-17*bump(2.04,2.21,2.46,t)
               +74*ease(2.28,2.67,t)-73*ease(3.36,3.86,t))
        yaw=17+20*ease(1.18,1.77,t)-5*ease(2.12,2.4,t)
        return Euler((-rad(pitch),rad(22*bump(1.28,1.77,2.24,t)),rad(yaw)))
    def lift(t):
        return -.056*bump(.95,1.14,1.51,t)-.022*bump(2.1,2.31,2.57,t)+.011*bump(2.4,2.84,3.89,t)
    def in_bill(t,p):
        return V((0,0,lift(t)))+Euler((0,0,rad(26))).to_matrix()@(head.location+angles(t).to_matrix()@V(p))
    release,catch=34/14,46/14
    held=(0,-.334,-.064)
    caught=(0,-.215,-.043)
    def animate(t,action=None):
        if action=='perch': t=1.6
        u=max(0,1-t)
        r.location=(-.42*u*u,.73*u**1.52,.385*u**1.49)
        b.location.z=lift(t); b.rotation_euler.z=rad(26)
        for o in feet_:
            o.scale.z=1+lift(t)/.17
            o.rotation_euler.x=rad(14*u)
        flare=1-ease(.98,1.49,t)
        for s,(pivot,mesh,shoulder,key) in zip((-1,1),wings):
            shoulder.location=(s*(.006+.104*flare),.13-.055*flare,-.064+.077*flare)
            shoulder.rotation_euler=(-.54+.57*flare,0,-s*1.33*flare)
            shoulder.scale=(1.,1-.22*flare,1-.56*flare)
            key.value=flare
            pivot.rotation_euler.y=-s*rad((24+41*cos(2*pi*(t-.15)*1.37))*flare)
            pivot.rotation_euler.z=s*rad(-17*flare)
        fan.rotation_euler.x=-rad(14+37*ease(.31,1.04,t)-8*bump(1,1.28,1.65,t))
        head.rotation_euler=angles(t)
        jaw.rotation_euler.x=rad(11+21*ease(release-.02,release+.108,t)-32*ease(catch-.02,catch+.26,t))
        if t<=release: p=in_bill(t,held)
        elif t<catch:
            k=(t-release)/(catch-release)
            p=in_bill(release,held).lerp(in_bill(catch,caught),k)+V((0,0,1.34*k*(1-k)))
        else:
            p=in_bill(t,mix(caught,(0,-.063,-.023),ease(catch,catch+.23,t)))
        berry.location=p
        berry.rotation_euler.y=5*ease(release,catch,t)
        berry.scale=(max(.00001,1-ease(catch+.08,catch+.22,t)),)*3
    animate(0)
    return root,[r,b,head,jaw,fan,berry,*feet_,*(o for row in wings for o in row[:3])],animate


def build():
    root,_,animate=rig(); animate(1.65)
    return [root,*root.children_recursive]
