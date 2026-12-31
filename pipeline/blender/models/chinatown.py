"""牛车水，宝塔街。参考 Chinatown 00、01、06、12、15 和 shophouse 01、05、07。
两排窄开间南洋店屋，连续五脚基和粗柱脚，二三层交错的粉彩灰塑立面，
落地百叶窗配扇形气窗，花砖裙墙，陶筒瓦双坡山墙，街上悬垂的多排红灯笼，
伞下小贩和路边盆栽。单栋 shophouse(variant) 朝 -Y，中心在地面。
"""
from kit import *
from math import pi, sin, cos, atan, hypot
W=.664
# Plaster, shutter enamel, contrasting trim, upper floors, bays, fanlight rise, shutter type
HOUSES=[
 ('#7ABFB9','#A33E32','butter',1,3,.054,0),
 ('butter','jade','blush',2,3,.031,1),
 ('blush','#366A7C','mint',1,2,.065,2),
 ('#8AB6CE','wood_dark','peach',2,3,0,0),
 ('#F3C28C','#255963','coral',1,3,.065,1),
 ('#EAA499','jade','butter',1,2,.043,1),
 ('mint','#A6463A','peach',1,3,0,2),
 ('#DAC4DF','#51577E','butter',2,2,.068,0),
 ('#F3DBA2','#37828B','blush',1,3,.028,2),
 ('#80B6C7','#974735','mint',1,3,.048,1)]
def shophouse(variant):
    i=variant%10
    c,d,t,n,bays,rise,style=HOUSES[i]
    wall,trim,wood,accent=ceramic(c),ceramic('white'),paint(d),paint(t)
    roof=mat('Fired tile',('terracotta','brick','#CB724F')[i%3],rough=.59,var=.09)
    parts=[]
    def B(x,y,z,w,l,h,m,r=.004,a=0):
        parts.append(box((w,l,h),(x,y,z),m,r,2,(a,0,0)))
    B(0,0,0,W,.6,.03,clay())
    B(0,.083,.025,W-.004,.434,.34,wall)
    for s in (-1,1):
        x=s*.294
        B(x,-.26,.025,.056,.066,.317,wall)
        for z,h,w in [(.028,.085,.072),(.108,.015,.076),(.288,.023,.075),(.305,.028,.088)]:
            B(x,-.26,z,w,w,h,trim)
    B(0,0,.319,W-.003,.60,.377*n+.028,wall)
    # Shops recessed under a continuous open sidewalk
    pane=glass()
    B(0,-.138,.03,.50,.014,.25,wood)
    for k in range(-2,3):
        B(k*.096,-.148,.074,.082,.009,.174,pane)
        B(k*.096,-.15,.255,.082,.01,.036,glass('#326066'))
        B(k*.096,-.153,.205,.08,.01,.006,accent)
    B(.026,-.161,.12,.006,.01,.037,metal())
    # Secondary frontage facing out onto the board
    B(0,.302,.032,.58,.018,.253,trim)
    for k in (-1,0,1):
        x=k*.18
        B(x,.313,.047,.156,.015,.225,wood)
        B(x,.324,.091,.132,.01,.165,pane)
        for l in (-1,0,1): B(x+.037*l,.329,.09,.006,.012,.164,wood)
        B(x,.331,.204,.137,.01,.008,wood)
    B(0,.336,.295,.634,.108,.022,paint(('jade','brick','teal')[i%3]),.006,-.28)
    for k in range(-10,11):
        B(k*.03,.378,.263,.029,.023,.027,trim if k%2 else wood,.006)
    # Blade signs and scalloped cloth valance
    B(.231,-.333,.31,.012,.132,.013,metal('wood_dark'))
    B(.231,-.368,.166,.02,.085,.145,wood)
    B(.231,-.368,.176,.023,.068,.122,lamp('#FFD58B',glow_k=.1,night_glow=2))
    B(0,-.313,.312,.542,.107,.018,wood,.005,.27)
    for k in range(-7,8):
        B(k*.035,-.359,.275,.035,.016,.032,trim if k%2 else wood,.007)
    ends=([1] if i in (4,5) else [-1] if i in (0,9) else [])
    for j in range(n):
        z=.328+.377*j
        B(0,0,z,W,.65,.024,trim)
        B(0,0,z+.026,W-.004,.62,.012,accent)
        # Each street corner wraps onto the return wall.
        for side in [0,2]+ends:
            face=[]
            def block(x,y,h,w,l,H,m,r=.002,seg=1,angle=0):
                face.append(box((w,l,H),(x,y,h),m,r,seg,(angle,0,0)))
            def arc(x,h,w,H,depth,m,y):
                pts=[(x+w*cos(pi*k/24),h+H*sin(pi*k/24)) for k in range(25)]
                face.append(at(prism(pts,depth,m,r=.001,seg=2),(0,y,0),(pi/2,0,0)))
            N=bays if side==0 else 3
            pitch=.55/N
            R=rise if not side else .032
            for k in range(N):
                x=(k-(N-1)/2)*pitch
                w=pitch*(.71 if not side else .63)
                h=z+.322-R
                sill=z+(.08 if not side else .095)
                H=h-sill
                block(x,0,sill-.012,w+.026,.026,H+.024,trim,.003,2)
                if R:
                    arc(x,h,w/2+.013,R+.013,.024,trim,.011)
                    arc(x,h,w/2,R,.016,pane,-.003)
                    for a in (pi/4,pi/2,3*pi/4):
                        face.append(tube([(x,-.021,h),(x+w/2*cos(a),-.021,h+R*sin(a))],.0026,trim,smooth_path=False,seg=4))
                else:
                    block(x,-.014,h-.037,w,.01,.034,pane)
                    for f in (-1,0,1): block(x+f*w/4,-.02,h-.038,.005,.007,.036,trim)
                    H-=.045
                block(x,-.012,sill,w,.012,H,pane)
                block(x,-.024,sill-.012,w+.037,.032,.013,trim,.003,2)
                block(x,-.021,sill+H-.004,w+.01,.018,.01,wood)
                block(x,-.022,sill,.007,.012,H,wood)
                openleaf=(style==1 or (style==2 and k==1)) and side!=2
                for f in (-1,1):
                    X=x+f*w*(.452 if openleaf else .26)
                    width=w*(.26 if openleaf else .455)
                    block(X,-.023,sill,width,.011,H-.006,wood)
                    if side!=2:
                        for l in range(8 if not side else 5):
                            block(X,-.031,sill+H*(.31+.08*l),width*.85,.009,.009,wood,.0015,1,-.32)
                        block(X,-.029,sill+.01,width*.74,.005,H*.20,accent if style==2 else wood)
                if openleaf:
                    for l in (1,2,3): block(x,-.021,sill+H*l/4,w*.7,.007,.005,wood)
                # patterned majolica skirt
                if side!=2:
                    for l in (-1,0,1):
                        X=x+l*.036
                        block(X,-.009,z+.037,.034,.012,.029,trim)
                        face.append(box((.016,.006,.016),(X-.0057,-.017,z+.046),wood if l else accent,.001,1,(0,pi/4,0)))
            for k in range(N+1):
                x=(k-N/2)*pitch
                block(x,-.009,z+.044,.022,.026,.263,trim)
                block(x,-.012,z+.287,.043,.037,.025,accent)
                block(x,-.021,z+.301,.05,.03,.012,trim)
                if side!=2:
                    for l in (-1,1):
                        face.append(box((.012,.011,.022),(x+l*.009,-.034,z+.282),trim,.004,2,(0,-l*.52,0)))
            M=Matrix.Rotation(side*pi/2,4,'Z')@Matrix.Translation((0,-(.30 if side in (0,2) else .332),0))
            for o in face:
                o.matrix_world=M@Matrix.LocRotScale(o.location,o.rotation_euler,o.scale)
            parts.extend(face)
    for side in ends:
        for y in (-.027,.183):
            B(side*.334,y,.073,.022,.162,.201,trim)
            B(side*.347,y,.083,.012,.138,.18,pane)
            for k in (-1,0,1): B(side*.355,y+k*.038,.082,.011,.009,.18,wood)
            B(side*.355,y,.21,.012,.14,.01,wood)
        B(side*.334,.081,.031,.026,.434,.034,accent)
    top=.345+.377*n
    B(0,0,top-.015,W,.646,.026,trim)
    G=prism([(-.30,0),(.3,0),(0,.146)],W-.007,wall,r=.004)
    parts.append(at(G,(-W/2+.0035,0,top),(pi/2,0,pi/2)))
    for s in (-1,1):
        B(0,s*.165,top+.068,W-.002,.372,.025,roof,.006,-s*atan(.4867))
        for k in range(21):
            B((k-10)*.0315,s*.165,top+.089,.018,.375,.013,roof,.006,-s*atan(.4867))
        for side in (-1,1):
            B(side*.322,s*.164,top+.074,.019,.378,.043,trim,.005,-s*atan(.4867))
    B(0,0,top+.159,W,.046,.035,roof,.012)
    return bake(parts,'Pagoda Street %02d'%i)
def build():
    O=[]
    for i in range(10):
        s=1 if i<5 else -1
        O.append(at(shophouse(i),((i%5-2)*W,s*.89,.025),(0,0,0 if s>0 else pi)))
    O.append(box((3.39,2.42,.026),m=clay('#C7AA95'),r=.012))
    silk=lamp('#DE2318',glow_k=.20,night_glow=2.15)
    brass=metal('#F5B748')
    silk2=paint('#EE8129')
    # Ribbed lantern paper stretched between two crimped collars
    skin=lathe([(0,-.054)]+[(.065*cos(a),.058*sin(a)) for a in [-1.22+i*2.44/20 for i in range(21)]]+[(0,.054)],silk,72)
    for v in skin.data.vertices:
        a=math.atan2(v.co.y,v.co.x)
        f=1-.04*(.5+.5*cos(12*a))**3
        v.co.x*=f; v.co.y*=f
    P=[skin]
    for sign in (-1,1):
        P.append(lathe([(0,-.006),(.021,-.006),(.024,-.003),(.024,.003),(.021,.006),(0,.006)],brass,64,(0,0,sign*.056)))
    P.extend([lathe([(0,-.08),(.005,-.08),(.005,.086),(0,.086)],brass,64),
              lathe([(0,-.112),(.009,-.112),(.01,-.11),(.005,-.077),(0,-.077)],silk2,64)])
    for k in range(6):
        a=k*pi/3
        P.append(tube([(.0635*cos(t)*cos(a),.0635*cos(t)*sin(a),.058*sin(t)) for t in [-1.24+j*.155 for j in range(17)]],.0011,silk2,seg=4,smooth_path=False))
    L=bake(P,'Scarlet silk')
    wires=[]
    for i in range(9):
        x=(i-4)*.379
        h=.55+.065*(i%2)
        O+=copies(L,[((x,j*.218,h+.024*j*j),) for j in range(-2,3)])
        wires.append(tube([(x,j*.0545,h+.085+.0015*j*j) for j in range(-11,12)],.003,metal('ink'),seg=4))
        for sign in (-1,1):
            wires.append(box((.012,.028,h-.39),(x,sign*.58,.676),metal("ink"),.003,2))
    retire(L)
    O.append(bake(wires,'Festoon cables'))
    pavers=[]
    for j in range(-6,7):
        for i in range(-8,9):
            x=i*.195+(.0975 if j%2 else 0)
            if x>1.6: continue
            pavers.append(box((.193,.089,.009),(x,j*.091,.024),clay('#B68B76' if abs(j)<5 else '#DFCBB2',var=.12),.002,1))
        if j%2:
            for s in (-1,1):
                pavers.append(box((.095,.089,.009),(s*1.609,j*.091,.024),clay('#B68B76' if abs(j)<5 else '#DFCBB2',var=.12),.002,1))
    O.append(bake(pavers,'Paving'))
    # Hawker tables with fruit trays and fluted cloth parasols
    timber=mat('Teak','wood',rough=.48,var=.13)
    P=[box((.295,.145,.022),(0,0,.151),timber,.007),cyl(.009,.329,(0,0,0),brass,.002)]
    for f in (-1,1):
        for g in (-1,1):
            P.append(box((.022,.023,.152),(f*.12,g*.052,0),paint('wood_dark'),.004))
        P.append(box((.127,.127,.026),(.071*f,0,.174),clay('butter'),.005))
        for a in range(3):
            for b in range(3):
                P.append(blob(.021,paint('mustard' if f==1 else 'coral'),rough=.02,sub=2,loc=(.071*f+.038*(a-1),.038*(b-1),.21)))
    cloth=mat('Crimson canvas','#C42022',rough=.63,sheen=.26)
    rings=[]
    for r,z in ((.001,.387),(.05,.378),(.116,.351),(.176,.312),(.175,.29),(.17,.29),(.17,.309),(.11,.345),(.048,.37),(.001,.378)):
        R=[]
        for j in range(120):
            a=j*TAU/120; f=(1-cos(a*10))*.5; d=r*(1-.035*f)
            R.append((d*cos(a),d*sin(a),z-(.012 if z==.29 else .005*r/.176)*f))
        rings.append(R)
    P.append(loft(rings,cloth))
    P.append(cyl(.013,.018,(0,0,.38),brass,.004))
    for j in range(10):
        a=j*TAU/10
        P.append(tube([(r*cos(a),r*sin(a),z) for r,z in ((0,.388),(.05,.38),(.12,.352),(.176,.314))],.002,paint('coral'),seg=4))
    stall=bake(P,'Fruit stall')
    O+=copies(stall,[((x,y,.033),0,1) for x,y in [(-1.39,.33),(-.88,-.33),(-.24,.33),(.28,-.33),(.93,.33),(1.35,-.33)]])
    retire(stall)
    P=[cyl(.037,.095,(0,0,0),ceramic('brick'),.005,top=.053),cyl(.057,.021,(0,0,.079),ceramic('terracotta'),.004)]
    for j in range(11):
        a=j*2.4
        v=blob(.05,leafy(['leaf','leaf_dark','leaf_lime'][j%3]),sub=2,rough=.04,squash=(.33,.16,1.18),loc=(.029*cos(a),.029*sin(a),.132+.016*sin(3*a)))
        v.rotation_euler=(0,.64+.42*cos(4*a),a); P.append(v)
    plant=bake(P,'Potted ginger')
    O+=copies(plant,[((x,s*.479,.033),x,1.12 if abs(x)>1.5 else .87) for s in (-1,1) for x in (-1.59,-.65,.64,1.59)])
    retire(plant)
    return O
REVIEW=dict(res=(920,920),samples=36,views=((69,33),(-61,37),(160,23),(8,64)),close=[(78,7,.36,(.84,.51,.31))])
