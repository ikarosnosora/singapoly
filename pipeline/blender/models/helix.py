"""Helix Bridge. A bowed walkway on splayed tubular trestles and rounded
pile caps, counter-wound stainless inner and outer chords, diagonal web,
suspended blue glass sails, glazed handrails and four round bay overlooks.
The deck is tangent to local X and the viewing platforms face -Y.
"""
from kit import *
from math import sin,cos,pi

SPAN=2.60
R=5.46
DECK=.259
STOPS=[.2,.4,.6,.8]

def bend(t):
    return SPAN*(t-.5)/R

def pt(t,y=0,z=0):
    a=bend(t)
    return ((R-y)*sin(a),R-(R-y)*cos(a)+.017,z)

def helix(t,s):
    a=pi/2+s*t*5*TAU+(.51*sin(pi*t)**.8 if s<0 and 0<t<1 else 0)
    r=.167 if s==1 else .137
    return pt(t,r*cos(a),DECK+.036+r*sin(a))

def ribbon(a,b,y1,y2,z,h,m,r):
    return rounded(loft([[pt(a+(b-a)*i/128,y,H) for y,H in [(y1,z),(y2,z),(y2,z+h),(y1,z+h)]] for i in range(129)],m),r,3)

def truss(steel,alloy):
    O=[]
    light=lamp('#B786FA',glow_k=.12,night_glow=8)
    def strut(a,b,r=.0035,m=alloy):
        O.append(tube([a,b],r,m,smooth_path=False))
    for i in range(11):
        t=i/10
        strut(helix(t,1),helix(t,-1),.006)
        for s in [-1,1]:
            if i in (0,10): continue
            for j in range(1,5):
                v=j*.01
                strut(helix(t+v*s,1),helix(t-v*s,-1))
                strut(helix(t+v*s,1),helix(t-(v+.01)*s,-1),.0024)
        if i<10:
            for s in [-1,1]:
                q=t+.05
                strut(helix(q,s),pt(q,-s*.106,DECK-.017),.007)
                for d in [-1,1]:
                    strut(helix(q,s),pt(q+d*.041,-s*.104,DECK-.022),.004)
    for t in (0,1):
        for s in [-1,1]:
            for k in [1,2,3,4]:
                u=k*.01
                q=u if t==0 else 1-u
                v=(-s if t==0 else s)
                strut(helix(q,s),pt(t,.144*v*sin(u*5*TAU),DECK+.036+.167*cos(u*5*TAU)),.0025)
    for i in range(101):
        t=i/100
        for s in [-1,1]:
            a=helix(t,s)
            d=Vector(helix(t+.001,s))-Vector(a)
            d.normalize()
            strut(Vector(a)-d*.008,Vector(a)+d*.008,.013 if s>0 else .011,steel)
            if i%2==0:
                O.append(blob(.0065,light,sub=2,rough=0,loc=(a[0],a[1],a[2]+.012)))
    bake(O,'Stays and light fittings')

def balustrades(steel,alloy):
    O=[]
    glassrail=mat('Low iron balustrade','#86B7BE',.13,coat=.65,alpha=.29,ao=0)
    glow=lamp('#FCBF7D',glow_k=.08,night_glow=4)
    def edging(path):
        O.append(loft([[(x,y,DECK+z) for z in [.006,.048]] for x,y in path],glassrail,closed=False))
        for z,r,m in [(.005,.003,alloy),(.032,.0017,steel),(.05,.0038,steel),(.044,.0015,glow)]:
            O.append(tube([(x,y,DECK+z) for x,y in path],r,m,smooth_path=False))
        for x,y in path[::4]:
            O.append(tube([(x,y,DECK),(x,y,DECK+.05)],.0029,alloy,smooth_path=False))
    def fence(a,b,s,n):
        edging([pt(a+(b-a)*i/(4*n),s*.102)[:2] for i in range(4*n+1)])
    fence(0,1,1,50)
    for i in range(5):
        fence(i*.2+(.024 if i else 0),(i+1)*.2-(.024 if i<4 else 0),-1,8)
    for t in STOPS:
        cx,cy,z=pt(t,-.237)
        path=[]
        for i in range(65):
            a=pi/2+.58+(TAU-1.16)*i/64+bend(t)
            path.append((cx+.111*cos(a),cy+.111*sin(a)))
        edging(path)
        for s in [-1,1]:
            start=Vector(pt(t+s*.024,-.102))
            end=Vector((*path[0 if s==-1 else -1],0))
            edging([start.lerp(end,k/4)[:2] for k in range(5)])
            O.append(tube([pt(t+s*.031,-.084,.172),pt(t+s*.023,-.284,DECK-.025)],.006,steel,smooth_path=False))
            O.append(tube([pt(t+s*.031,-.084,.172),pt(t+s*.031,-.084,DECK-.032)],.008,alloy,smooth_path=False))
    bake(O,'Viewing galleries')

def sails(steel,alloy):
    O=[]
    blue=mat('Sky film','#6BB7CA',.16,coat=.45,alpha=.57,trans=.18,ao=0,night_glow=.29,glow='#B078F6')
    for i in range(10):
        c=(i+.5)*.1
        sign=(-1)**i
        # Offset both eaves, making a succession of oblique lozenges.
        def node(u,v):
            t=c+.037*u+.011*v*sign
            return pt(t,v*.082,DECK+.14-.034*v*v-.012*u*u+.011*u*v*sign)
        roof=loft([[node(i/8,j/8) for j in range(-8,9)] for i in range(-8,9)],blue,closed=False)
        roof.modifiers.new('Laminate','SOLIDIFY').thickness=.002
        O.append(rounded(roof,.0007,2))
        for u in (-1,0,1):
            O.append(tube([node(u,j/8) for j in range(-8,9)],.0027,steel,smooth_path=False))
        for v in [-1,1]:
            O.append(tube([node(j/8,v) for j in range(-8,9)],.0027,alloy,smooth_path=False))
            for u in [-1,1]:
                t=c+.037*u+.011*v*sign
                O.append(tube([node(u,v),pt(t,v*.109,DECK-.012)],.003,alloy,smooth_path=False))
    bake(O,'Laminated sails')

def build():
    steel=mat('Duplex steel','#CED4D5',.26,.77,coat=.22)
    alloy=mat('Steel web','#93A5AA',.34,.62)
    paving=clay('#BCB4A9')
    O=[]
    for s in [-1,1]:
        O.append(tube([helix(i/640,s) for i in range(641)],.011 if s==1 else .009,steel,seg=24,smooth_path=False))
    ribbon(0,1,-.11,.11,DECK-.034,.027,alloy,.006)
    ribbon(0,1,-.106,.106,DECK-.009,.009,paving,.003)
    for t in STOPS:
        O.append(cyl(.116,.024,pt(t,-.237,DECK-.029),steel,.005,96))
        O.append(cyl(.111,.008,pt(t,-.237,DECK-.007),paving,.002,96))
        O.append(box((.135,.103,.0275),pt(t,-.15,DECK-.028),paving,.004,rot=(0,0,bend(t))))
    for t in [.10,.365,.635,.90]:
        O.append(box((.181,.379,.056),pt(t),clay('concrete'),.027,6,rot=(0,0,bend(t))))
        O.append(box((.165,.348,.009),pt(t,0,.052),alloy,.004,rot=(0,0,bend(t))))
        for s in [-1,1]:
            O.append(cyl(.032,.018,pt(t,s*.125,.059),steel,.004))
            for d in [-1,1]:
                O.append(box((.016,.052,.023),pt(t+d*.09/SPAN,s*.11,.009),paint('slate'),.006,rot=(0,0,bend(t))))
                O.append(tube([pt(t,s*.125,.047),pt(t+.043*d,s*.063,DECK-.032)],.014,steel,seg=20,smooth_path=False))
    for t in (0,1):
        for v in [-1,1]:
            arc=[pt(t,.144*v*sin(a),DECK+.036+.167*cos(a)) for a in [k*1.88/48 for k in range(49)]]
            O.append(tube(arc,.009,steel,seg=24,smooth_path=False))
            O.append(tube([arc[-1],pt(t,.10*v,DECK-.018)],.009,steel,smooth_path=False))
    for s in [-1,1]:
        ribbon(0,1,s*.079-.002,s*.079+.002,DECK-.002,.0026,alloy,.0005)
        for i in range(40):
            t=(i+.5)/40
            O.append(cyl(.006,.002,pt(t,s*.058,DECK-.001),lamp('#FFCF8D' if i%2 else '#90D8E8',glow_k=.16,night_glow=2),.0006))
    bake(O,'Helix and trestles')
    truss(steel,alloy)
    balustrades(steel,alloy)
    sails(steel,alloy)
    return alive()

REVIEW=dict(views=((-46,17),(49,10),(142,22),(-42,54)),close=[(-50,18,.38,(.323,.46,.61))],samples=26)
