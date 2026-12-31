"""Esplanade - Theatres on the Bay. Two unequal long shells fanning away from
the foyer, raked perimeter sills, a dark green diagrid behind staggered ranks
of folded aluminium sunshades, larger openings towards the eaves, paired
Y-shaped supports and a continuous low entrance canopy.
"""
from kit import *
from math import pi, sin, cos, sqrt

def louvres(parent,w,l,h,rows):
    # Each twelfth is a linked instance. In unit sphere coordinates the
    # latitude controls both the fold and the amount of exposed glazing.
    shell=mat('Satin aluminium','#E7E1CF',.35,.45,coat=.19,var=.05)
    grid=mat('Stainless glazing bars','#9CA9A0',.37,.55)
    O=[]
    sectors=12
    dt=pi/(2*rows)
    def sph(a,t,r):
        return Vector((cos(a)*sin(t)*r,sin(a)*sin(t)*r,cos(t)*r))
    count=0
    for j in range(1,rows):
        t=j*dt
        n=max(1,round(6*sin(t)))
        da=TAU/(n*sectors)
        for k in range(n):
            a=(k+.5*(j%2))*da
            open_factor=sin(t)**2
            top=sph(a,t-dt*.98,1.008)
            left=sph(a-da*(.488-.031*open_factor),t,1.011)
            right=sph(a+da*(.488-.031*open_factor),t,1.011)
            tip=sph(a,t+dt*(.97-.86*open_factor),1.018+.034*open_factor)
            # Two triangular wings meet at the raised ridge.
            o=mesh('Fold',[top,left,tip,right],[(0,1,2),(2,3,0)],shell,sm=0)
            solid=o.modifiers.new('Gauge','SOLIDIFY')
            solid.thickness=.0038
            solid.offset=0
            O.append(rounded(o,.00145,2,8))
            for sign in [-1,1]:
                O.append(tube([sph(a,t-dt,1.003),sph(a+sign*da/2,t,1.003)],.0023,grid,smooth_path=False))
            count+=1
    wedge=bake(O,'Folded aluminium, one sector')
    wedge['shades']=count
    instances=copies(wedge,[((0,0,0),i*TAU/sectors,1) for i in range(1,sectors)])
    for obj in [wedge]+instances:
        obj.parent=parent
        obj.matrix_parent_inverse=Matrix(((w,0,0,0),(0,l,0,0),(0,.054,h,.250),(0,0,0,1)))

def hall(x,y,w,l,h,angle):
    white=ceramic('ivory')
    glazing=glass('#2F646B',night_glow=.64)
    def plan(a,r=1):
        return (r*w*cos(a),r*l*sin(a))
    def pt(a,r=1,z=0):
        X,Y=plan(a,r)
        return X,Y,.250+.054*Y/l+z
    def circle(r,z):
        return [pt(i*TAU/128,r,z) for i in range(128)]
    O=[]
    O.append(rounded(loft([circle(1.022,-.037),circle(1.022,0)],white,name='Raked sill'),.012,4))
    O.append(rounded(loft([[(X,Y,.029) for X,Y,Z in circle(.87,0)],circle(.89,-.031)],glazing,name='Foyer glass'),.01,3))
    def skin(a,t):
        return pt(a,sin(t),h*cos(t))
    O.append(loft([[skin(i*TAU/128,max(.003,j*pi/112)) for i in range(128)] for j in range(57)],glazing,name='Glazed shell'))
    for k in range(64):
        a=k*TAU/64
        X,Y,z=pt(a,.876)
        O.append(tube([(X,Y,.04),pt(a,.896,-.032)],.0035,metal('#9CA7A7'),smooth_path=False))
    O.append(tube(circle(1.021,-.021),.004,metal('#CCB891'),True,smooth_path=False))
    O.append(tube(circle(1.003,-.035),.003,lamp('#FFD49A',glow_k=.1,night_glow=3),True,smooth_path=False))
    for i in range(16):
        a=i*TAU/16
        X,Y,z=pt(a,.955,-.037)
        knot=(X,Y,z*.48+.018)
        O.append(cyl(.022,.022,(X,Y,.042),clay('concrete'),.004))
        O.append(tube([(X,Y,.03),knot],.015,white,smooth_path=False))
        for sign in [-1,1]:
            O.append(tube([knot,pt(a+sign*pi/16,.98,-.026)],.012,white,smooth_path=False))
    parent=group([bake(O,'Shell and piers')], 'Hall',(x,y,0),(0,0,angle))

    louvres(parent,w,l,h,30 if x<0 else 27)

def entrance():
    O=[]
    bronze=metal('#C2905D')
    pale=ceramic('ivory')
    collar=paint('#92806E')
    for side in [-1,1]:
        for i in range(7):
            x=.05+(i-3)*.076
            O.append(box((.009,.019,.175),(x,side*.545+.01,.044),bronze,.003))
            if i in [1,3,5]:
                for sign in [-1,1]:
                    O.append(box((.069,.012,.117),(x+sign*.037,.01+side*.551,.044),glass('#234E57',night_glow=1.5),.003))
                    O.append(box((.006,.008,.036),(x+sign*.012,.01+side*.56,.078),bronze,.002))
                O.append(box((.102,.009,.013),(x,.01+side*.562,.18),lamp('#FFDA93'),.004))
        for sign in [-1,1]:
            O.append(cyl(.012,.182,(.05+sign*.24,.01+side*.581,.043),pale,.003))
        O.append(box((.518,.018,.012),(.05,.01+side*.55,.157),collar,.004))
        O.append(box((.631,.111,.016),(.05,.01+side*.591,.207),pale,.006))
        for i in range(3):
            O.append(box((.519-.028*i,.173-.034*i,.009),(.05,.01+side*(.632-.017*i),.042+.008*i),clay('sand'),.004))
    # Daylight lantern on top of the central concourse.
    for size,z,mt in [((.231,.827,.024),.26,bronze),((.209,.805,.025),.273,glass('#447A82'))]:
        O.append(box(size,(.05,.01,z),mt,.01,4))
    for i in range(15):
        O.append(box((.215,.007,.009),(.05,.01+.056*(i-7),.293),pale,.003))
    bake(O,'Doors and clerestory')

def build():
    entrance()
    hall(-.63,.01,.59,.751,.514,-.205)
    hall(.642,.056,.523,.679,.438,.205)
    box((.646,1.09,.211),(.05,.01,.02),glass('#325562'),.085,7)
    box((.70,1.21,.042),(.05,.01,.219),ceramic('white'),.02,6)
    plinth=[(x+.254*cos(a),y+.254*sin(a)) for i,(x,y) in enumerate([(.996,.52),(-.996,.52),(-.996,-.52),(.996,-.52)]) for a in [(i+j/24)*pi/2 for j in range(25)]]
    prism(plinth,.043,clay('stone'),r=.015,seg=4)
    return alive()

REVIEW=dict(views=((-16,14),(47,10),(156,30),(-9,63)),close=[(-17,10,.315,(.325,.217,.45))],samples=32)
