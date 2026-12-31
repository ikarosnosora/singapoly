"""富丽敦酒店。参考 fullerton 00、01、02、03、06，安德逊桥与河岸两个方向。
厚重花岗石基座，切角端塔，跨两层的多立克巨柱，出挑多道层檐，
整排天窗嵌在红瓦低坡屋面，退台白色阁楼和屋顶玻璃亭，临河入口雨棚。
"""
from kit import *
from math import pi,sin,cos,atan,hypot
def build():
    granite=mat('River granite','#C9C6BC',rough=.63,bump=.07,bump_scale=90)
    limestone=clay('#DCD9CE'); edge=ceramic('#EFECE1')
    tile=mat('Clay pantile','#B5573D',rough=.58,var=.065)
    bronze=metal('#675A42'); g=glass('#45606A',night_glow=1.36); O=[]
    def B(x,y,z,w,d,h,m,r=.004):
        O.append(box((w,d,h),(x,y,z),m,r,2))
    def slab(w,d,z,h,m,k=.094,r=.005):
        x=w/2; y=d/2
        O.append(prism([(-x+k,-y),(x-k,-y),(x,-y+k),(x,y-k),(x-k,y),(-x+k,y),(-x,y-k),(-x,-y+k)],h,m,(0,0,z),r,3))
    slab(1.93,1.088,0,.034,granite,.13,.011)
    slab(1.824,.932,.031,.117,granite)
    slab(1.84,.949,.142,.024,edge)
    slab(1.599,.785,.153,.356,limestone)
    for z,w,d,h,m in [(.479,1.819,.94,.019,granite),(.495,1.849,.971,.036,limestone),(.526,1.89,1.01,.024,edge),(.547,1.81,.93,.061,granite),(.603,1.847,.96,.014,edge)]:
        slab(w,d,z,h,m)
    for s in (-1,1):
        for t in (-1,1):
            x=.746*s; y=.369*t
            B(x,y,.14,.17,.197,.5,limestone)
            B(x,y,.624,.193,.212,.024,edge)
            B(x,y,.644,.153,.171,.062,granite)
            B(x,y,.704,.176,.194,.02,edge)
    def column():
        shaft=lathe([(0,0),(.046,0),(.047,.011),(.044,.017),(.037,.019),(.036,.026),(.034,.033),(.035,.086),(.034,.155),(.031,.266),(.031,.284),(.033,.288),(.034,.295),(.041,.303),(.044,.311),(.044,.317),(0,.317)],limestone,96)
        for v in shaft.data.vertices:
            if .032<v.co.z<.285:
                f=1-.038*(.5+.5*cos(math.atan2(v.co.y,v.co.x)*24))
                v.co.x*=f; v.co.y*=f
        return bake([shaft,box((.095,.095,.019),(0,0,.311),edge,.004),box((.1,.1,.015),(0,0,-.009),granite,.003)],'Doric order')
    col=column()
    for s in (-1,1):
        O.extend(copies(col,[((i*.151,s*.441,.165),) for i in range(-4,5)]+[((s*.856,i*.139,.165),) for i in range(-2,3)]))
    retire(col)
    # A shallow hipped roof transitioning into the setback attic
    def ring(w,d,z,k):
        x=w/2; y=d/2
        return [(X,Y,z) for X,Y in [(-x+k,-y),(x-k,-y),(x,-y+k),(x,y-k),(x-k,y),(-x+k,y),(-x,y-k),(-x,-y+k)]]
    O.append(rounded(loft([ring(1.79,.914,.608,.11),ring(1.79,.914,.632,.11),ring(1.456,.587,.723,.065)],tile),.004))
    slab(1.466,.597,.707,.095,edge,.062)
    slab(1.49,.621,.793,.015,limestone,.064)
    slab(1.421,.559,.807,.01,granite,.052)
    # The order rises across both full-height guest-room floors.
    # Build one window per size, then place it around the four elevations.
    def aperture(w,h,paired=True):
        P=[]
        def b(x,y,z,W,D,H,m,r=.002):
            P.append(box((W,D,H),(x,y,z),m,r,2))
        b(0,0,0,w+.015,.016,h+.009,granite)
        b(0,-.007,.004,w,.013,h,edge)
        b(0,-.014,.009,w-.012,.009,h-.012,g)
        b(0,-.021,.009,.004,.006,h-.013,edge,.001)
        b(0,-.021,h*.68,w-.01,.006,.004,edge,.001)
        if paired:
            for f in (-1,1):
                b(f*w*.255,-.021,.009,.003,.005,h-.013,edge,.001)
            b(0,-.009,h+.005,w+.026,.035,.009,edge)
            b(0,-.014,-.003,w+.023,.033,.011,edge)
            b(0,-.007,-.023,w+.002,.016,.017,granite)
        return bake(P,'Stone reveal')
    high=aperture(.088,.099); low=aperture(.088,.081,False)
    attic=aperture(.073,.053,False); slit=aperture(.055,.035,False)
    for j in range(4):
        a=j*pi/2
        def pt(x,y,z): return (x*cos(a)+y*sin(a),x*sin(a)-y*cos(a),z)
        def bar(x,y,z,w,d,h,m,r=.002):
            O.append(box((w,d,h),pt(x,y,z),m,r,2,(0,0,a)))
        def windows(src,n,pitch,y,z):
            O.extend(copies(src,[(pt((i-(n-1)/2)*pitch,y,z),a,1) for i in range(n)]))
        long=j%2==0
        n=8 if long else 4
        sep=.151 if long else .139
        windows(high,n,sep,.394 if long else .801,.201)
        windows(high,n,sep,.394 if long else .801,.35)
        if j==0:
            for k in range(-5,6):
                if abs(k)>1:
                    O.extend(copies(low,[(pt(k*.147,.467,.045),a,1)]))
                    continue
                x=k*.147
                bar(x,.468,.032,.145,.021,.102,bronze)
                for s in (-1,1):
                    bar(x+s*.033,.481,.037,.059,.011,.086,g)
                    bar(x+s*.012,.488,.068,.004,.007,.026,metal('gold'))
                bar(x,.485,.101,.137,.007,.006,bronze)
            for s in (-1,1):
                bar(s*.237,.487,.071,.02,.018,.035,lamp('window_warm'))
                bar(s*.237,.487,.106,.024,.02,.008,bronze)
        else:
            windows(low,11 if long else 5,.147,.467 if long else .912,.045)
        windows(attic,13 if long else 5,.1,.3 if long else .734,.73)
        windows(slit,15 if long else 7,.083,.468 if long else .908,.559)
        if long:
            for f in (-1,1):
                for z in (.205,.349,.518):
                    windows_at=pt(f*.747,.468,z)
                    O.extend(copies(high if z<.5 else attic,[(windows_at,a,1)]))
                for z in (.166,.317,.467,.578,.674):
                    bar(f*.747,.465,z,.17,.025,.011,edge)
        # Cornice dentils and amber cove lighting
        for i in range(-19 if long else -9,20 if long else 10):
            bar(i*.042,.484 if long else .925,.515,.02,.019,.016,edge)
        bar(0,.47 if long else .898,.474,1.57 if long else .65,.014,.007,lamp('#FFD58F',glow_k=.05,night_glow=4))
        # Rectangular dormers and runs of clay tiles
        slope=atan(.091/.164)
        eave=.457 if long else .895
        for k in range(-33 if long else -12,34 if long else 13):
            O.append(box((.01,.186,.009),pt(k*.02,eave-.082,.674),tile,.004,2,(slope,0,a)))
        for k in range(-5 if long else -1,6 if long else 2):
            x=k*.117
            for w,d,h,z,m in [(.079,.088,.012,.677,edge),(.067,.074,.013,.684,g)]:
                O.append(box((w,d,h),pt(x,eave-.083,z),m,.003,2,(slope,0,a)))
            O.append(box((.005,.067,.005),pt(x,eave-.077,.695),edge,.001,2,(slope,0,a)))
    for src in (high,low,attic,slit): retire(src)
    # River entrance with a deep glazed marquise and roof lantern
    B(0,-.5,.132,.762,.132,.014,bronze)
    B(0,-.503,.144,.75,.122,.01,glass('#62807D',night_glow=.5))
    for k in range(-4,5):
        B(k*.09,-.502,.151,.008,.128,.006,bronze)
        if k%2==0 and k: B(k*.09,-.527,.032,.012,.014,.102,bronze)
    B(0,-.524,.005,.825,.113,.014,granite)
    B(0,-.515,.016,.786,.097,.016,limestone)
    B(0,0,.812,.325,.196,.042,g)
    for k in range(-4,5):
        for s in (-1,1): B(.04*k,s*.098,.816,.007,.008,.042,edge)
    O.append(rounded(loft([ring(.358,.224,.852,.017),ring(.196,.058,.89,.008)],limestone),.005))
    for ob in O: ob.scale.z *= .96; ob.location.z *= .96; ob.location.y += .018
    return [bake(O,'Fullerton • Singapore River')]
REVIEW=dict(res=(816,710),samples=28,views=((-19,16),(32,25),(166,18),(6,58)),close=[(-20,13,.43,(.32,.15,.53))])
