"""苏丹回教堂，参考 refs/mosque/6、8、9。
金色洋葱主穹顶、黑色瓶底箍、琥珀窗框的高尖拱、象牙墙和巧克力棕描边、
挑出阳台的四角八方宣礼塔、山花两侧小金穹、矛尖女儿墙与星月尖饰。
"""
from kit import *
from math import pi,sin,cos
def build():
    E=ceramic('ivory'); D=paint('#5E4742'); gold=mat('Hammered gold','#F1B849',metal=.76,rough=.32,coat=.13,bump=.045,bump_scale=37)
    honey=paint('#D9A459'); pane=glass('#263B46',night_glow=1.35)
    P=[]
    def B(x,y,z,w,d,h,m,r=.004):
        P.append(box((w,d,h),(x,y,z),m,r,2))
    def octa(x,y,z,r,h,m):
        P.append(prism([(r*cos((k+.5)*pi/4),r*sin((k+.5)*pi/4)) for k in range(8)],h,m,(x,y,z),.003,2))
    def bulb(x,y,z,R):
        # cubic meridian from the spring to the finial
        profile=[(0,0)]
        for curve in [[(.74,0),(.99,.19),(1.09,.63),(.86,1.03)],[(.86,1.03),(.66,1.385),(.24,1.43),(0,1.56)]]:
            for k in range(33):
                if k==0 and len(profile)>1: continue
                u=k/32; weights=((1-u)**3,3*u*(1-u)**2,3*u*u*(1-u),u**3)
                profile.append(tuple(R*sum(w*p[j] for w,p in zip(weights,curve)) for j in (0,1)))
        P.append(lathe(profile,gold,160 if R>.1 else 64,(x,y,z)))
    B(0,0,0,1.32,1.051,.041,clay())
    B(0,0,.04,1.128,.811,.403,E)
    B(0,0,.429,1.152,.834,.028,D)
    B(0,0,.456,1.16,.84,.016,E)
    B(0,0,.04,.678,.888,.514,E)
    B(0,0,.04,.404,.996,.613,E)
    B(0,0,.645,.421,1.013,.018,D)
    P.append(cyl(.234,.185,(0,0,.602),clay('sand'),.011))
    P.append(cyl(.248,.073,(0,0,.74),paint('ink'),.005))
    bulb(0,0,.806,.303)
    P.append(cyl(.007,.083,(0,0,1.267),gold,.002))
    for s in (-1,1):
        for t in (-1,1):
            x,y=s*.539,t*.383
            octa(x,y,.039,.097,.413,E)
            octa(x,y,.438,.12,.029,D)
            octa(x,y,.464,.077,.351,E)
            octa(x,y,.805,.106,.035,E)
            octa(x,y,.838,.078,.108,E)
            octa(x,y,.941,.107,.019,D)
            bulb(x,y,.954,.057)
            x,y=s*.274,t*.358
            octa(x,y,.551,.073,.099,E)
            octa(x,y,.642,.084,.018,D)
            bulb(x,y,.659,.059)
    def window(x,y,z,w,h,angle=0,door=False):
        def pt(u,v,H):
            return (x+u*cos(angle)+v*sin(angle),y+u*sin(angle)-v*cos(angle),z+H)
        def strip(u,v,H,L,D,A,m,r=.0015):
            P.append(box((L,D,A),pt(u,v,H),m,r,2,(0,0,angle)))
        def arch(W,H,offset,depth,m):
            q=[(-W,0),(W,0)]
            for i in range(41):
                t=abs(i/20-1)
                q.append(((1 if i<20 else -1)*W*(1-(1-t)**1.6),H-W*.99*t))
            P.append(at(prism(q,depth,m,r=.0016,seg=2),pt(0,offset,0),(pi/2,0,angle)))
        arch(w/2+.012,h+.012,.001,.014,D)
        arch(w/2+.006,h+.006,.014,.007,E)
        arch(w/2,h,.019,.006,honey)
        arch(w/2-.008,h-.009,.024,.005,paint('#905D36') if door else pane)
        strip(0,.03,h-w*.54,w,.006,.006,honey)
        strip(0,.03,0,.006,.006,h-.006,honey)
        for f in (-1,1):
            strip(w*f*.239,.03,.005,.005,.005,h-.21*w,honey)
        strip(0,.02,-.009,w+.032,.046,.012,E)
        if door:
            for f in (-1,1):
                strip(f*.019,.036,.044,.005,.007,.034,gold)
        else:
            strip(0,.03,.02,w,.007,.005,honey)
    def crest(x,y,z,span,angle):
        count=max(3,round(span/.045))
        for j in range(count):
            u=span*((j+.5)/count-.5)
            q=[(-.008,0),(.008,0),(.008,.01),(.018,.018),(0,.044),(-.018,.018),(-.008,.01)]
            P.append(at(prism(q,.011,D,r=.002,seg=2),(x+u*cos(angle),y+u*sin(angle),z),(pi/2,0,angle)))
    for s in (-1,1):
        a=0 if s<0 else pi
        for t in (-1,1):
            x=t*.403
            window(x,s*.406,.075,.085,.141,a)
            window(x,s*.406,.273,.07,.125,a)
            window(t*.267,s*.446,.097,.084,.163,a)
            window(t*.267,s*.446,.307,.073,.176,a)
            for f in (-1,1):
                X=t*(.268+.06*f)
                octa(X,s*.443,.043,.018,.524,E)
                octa(X,s*.443,.553,.018,.088,E)
                P.append(cyl(.016,.049,(X,s*.443,.64),D,.002,top=.002))
            octa(t*.194,s*.494,.041,.023,.758,E)
            for h in (.23,.246,.525,.599,.664,.78):
                octa(t*.194,s*.494,h,.025,.011,D)
            P.append(cyl(.021,.07,(t*.194,s*.494,.795),D,.002,top=.002))
            crest(t*.399,s*.41,.467,.14,a)
            crest(t*.268,s*.445,.554,.127,a)
        # Framed central portal
        window(0,s*.50,.047,.133,.166,a,True)
        window(0,s*.50,.294,.221,.23,a)
        for f in (-1,1):
            B(f*.152,s*.506,.052,.009,.017,.519,D)
            for j in range(10):
                P.append(box((.018,.008,.018),(f*.151-.0127,s*.518,.084+j*.049),honey,.001,1,(0,pi/4,0)))

        B(0,s*.505,.57,.315,.016,.009,D)
        B(0,s*.509,.595,.401,.025,.012,D)
        B(0,s*.523,.23,.257,.068,.019,E)
        B(0,s*.543,.279,.248,.016,.009,D)
        for j in range(-6,7):
            B(j*.019,s*.542,.248,.006,.01,.031,D)
        crest(0,s*.493,.66,.36,a)
        for j in range(-2,3):
            window(.564*s,j*.124,.083,.084,.126,s*pi/2)
            window(.564*s,j*.124,.27,.068,.135,s*pi/2)
        crest(.568*s,0,.47,.61,s*pi/2)
    for z,h,m in [(.049,.015,D),(.222,.01,D),(.236,.012,E),(.25,.008,gold)]:
        B(0,0,z,1.148,.831,h,m)
        B(0,0,z,.689,.901,h,m)
    # Neck of dark recycled bottle bases. Two staggered rows of saucer rims.
    obsidian=mat('Bottle glass','#141C20',rough=.16,metal=.22,coat=.64)
    bottle=lathe([(0,0),(.011,0),(.012,.003),(.011,.007),(.008,.008),(.006,.006),(0,.006)],obsidian,64)
    P+=copies(bottle,[((.248*cos(a),.248*sin(a),.761+.027*j),(pi/2,0,a+pi/2),1) for j in range(2) for a in [(i+.5*j)*TAU/60 for i in range(60)]])
    retire(bottle)
    for z in (.733,.803): P.append(cyl(.255,.013,(0,0,z),gold,.003))
    # Stepped drum base and corner buttresses
    octa(0,0,.55,.306,.063,E)
    octa(0,0,.606,.287,.018,D)
    for side in (-1,1):
        for j in (-1.33,1.33):
            yy=j*.14
            octa(.577*side,yy,.049,.017,.427,E)
            P.append(cyl(.014,.064,(.577*side,yy,.47),D,.001,top=.002))
        for j in range(-3,4):
            B(side*.343,.081*j,.498,.008,.042,.042,paint('sand'))
    # Light wells behind the central drum
    for side in (-1,1):
        B(.416*side,0,.47,.139,.583,.024,clay('stone'))
        B(.416*side,0,.492,.115,.543,.01,glass('#41625E',night_glow=.52))
        for j in range(-4,5):
            B(.416*side,j*.059,.5,.119,.008,.007,E)
        for t in (-1,1):
            x,y=.539*side,.383*t
            octa(x,y,.781,.087,.029,D)
            octa(x,y,.83,.112,.009,gold)
            octa(x,y,.88,.107,.008,D)
            for j in range(8):
                a=j*pi/4
                for k in (-1,1):
                    r=.088
                    P.append(box((.008,.008,.05),(x+r*cos(a)-k*.023*sin(a),y+r*sin(a)+k*.023*cos(a),.835),D,.001,2,(0,0,a)))
                P.append(box((.052,.009,.081),(x+.071*cos(a),y+.071*sin(a),.857),pane,.003,2,(0,0,a+pi/2)))
                P.append(box((.019,.043,.046),(x+.079*cos(a),y+.079*sin(a),.774),E,.003,2,(0,0,a+pi/2)))
            for X,Y,Z in [(x,y,1.032),(.274*side,.358*t,.74)]:
                P.append(lathe([(0,0),(.015,0),(.015,.008),(.006,.016),(.009,.028),(.005,.035),(0,.061)],gold,64,(X,Y,Z)))
    # A gilded crescent and star in the plane of the principal facade
    moon=[(.033*cos(a),.033*sin(a)) for a in [2.34+4.744*j/48 for j in range(49)]]
    moon += [(.026*cos(a),.01+.026*sin(a)) for a in [.49-4.12*j/40 for j in range(41)]]
    P.append(at(prism(moon,.009,gold,r=.0012,seg=2),(0,.005,1.36),(pi/2,0,0)))
    P.append(at(prism([((.015 if j%2==0 else .007)*cos(j*pi/5+pi/2),(.015 if j%2==0 else .007)*sin(j*pi/5+pi/2)) for j in range(10)],.009,gold,r=.0008,seg=2),(0,.005,1.37),(pi/2,0,0)))
    B(0,0,0,.371,1.128,.017,clay('concrete'))
    B(0,0,.015,.333,1.086,.014,clay('stone'))
    B(0,0,.028,.291,1.061,.016,E)
    return [bake(P,'Masjid Sultan')]
REVIEW=dict(res=(792,792),samples=28,views=((-23,16),(38,26),(168,19),(-16,52)),close=[(15,9,.45,(.51,.26,.59))])
