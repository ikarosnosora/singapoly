"""Singapore Flyer. 28 dark, round-ended panoramic cabins on the OUTSIDE,
axial cabin bearings, two white Warren trusses, fine crossing radial cables,
a wide barrel hub, twin splayed masts with guy stays, three circular promenades.
Animate wheel.rotation_euler[1] only. Each cabin inherits the orbit and has
a driver on its own local Y rotation which exactly cancels the wheel angle.
"""
from kit import *
from math import pi,cos,sin,sqrt

H=1.957
ORBIT=1.503
COUNT=28
STEP=TAU/COUNT

def polar(a,r,y=0):
    return (sin(a)*r,y,cos(a)*r)

def bar(a,b,r,m):
    return tube([a,b],r,m,smooth_path=False,seg=16)

def barrel(r,length,y,z,m,edge=.008):
    o=cyl(r,length,(0,y-length/2,z),m,edge,64)
    o.rotation_euler.x=-pi/2
    return o

def cabin():
    dark=glass('#214B58',night_glow=.38,glow='#FFC878',var=.07,rough=.15)
    enamel=paint('#354852')
    trim=mat('Capsule extrusions','#A9B7B3',.29,.68)
    O=[barrel(.079,.316,0,0,dark,.027)]
    for s in [-1,1]:
        # Glazed axial end, side window frames, door and sill.
        for r,length,y,m in [(.081,.007,.128,enamel),(.083,.014,.091,enamel),(.081,.005,.033,trim)]:
            O.append(barrel(r,length,s*y,0,m,.002))
        for z in [-.045,.051]:
            x=s*sqrt(.079**2-z**2)
            O.append(bar((x,-.137,z),(x,.137,z),.0038,enamel))
        O.append(box((.084,.255,.013),(0,0,.063 if s>0 else -.078),enamel,.006))
        O.append(box((.062,.239,.006),(0,0,.075 if s>0 else -.081),trim,.002))
        O.append(tube([(.059*sin(i*TAU/64),s*.157,.059*cos(i*TAU/64)) for i in range(64)],.004,trim,True,smooth_path=False))
        O.append(box((.091,.006,.009),(0,s*.158,-.035),enamel,.004))
        O.append(box((.053,.005,.004),(0,s*.162,-.033),lamp('#FDC891',glow_k=.12,night_glow=2.3),.001))
        # Narrow entrance jambs on the sides and a bronze push bar.
        O.append(box((.006,.009,.091),(s*.078,0,-.044),enamel,.002))
        for d in [-1,1]:
            O.append(box((.005,.004,.023),(s*.082,d*.008,-.023),trim,.001))
        O.append(box((.093,.007,.005),(0,s*.158,.038),enamel,.002))
        for d in [-1,1]:
            O.append(box((.004,.006,.077),(d*.031,s*.158,-.036),enamel,.001))
        O.append(box((.061,.013,.013),(0,s*.092,.077),enamel,.004))
        for j in range(3):
            O.append(box((.045,.004,.003),(0,s*(.044+j*.012),.081),enamel,.001))
    return bake(O,'Capsule')

def wheel_body(white,steel):
    O=[]
    for sign in [-1,1]:
        for radius in [1.338,1.405]:
            O.append(tube([polar(i*TAU/448,radius,sign*.091) for i in range(448)],.012,white,True,seg=24,smooth_path=False))
        for i in range(COUNT):
            a=i*STEP
            O.append(bar(polar(a,.08,sign*.224),polar(a,1.338,sign*.091),.0023,steel))
            O.append(bar(polar(a,1.338,sign*.091),polar(a,ORBIT,sign*.091),.012,white))
        for i in range(COUNT*2):
            a=i*STEP/2
            r=1.338 if i%2 else 1.405
            other=1.405 if i%2 else 1.338
            O.append(bar(polar(a,r,.091*sign),polar(a+STEP/2,other,.091*sign),.006,white))
            O.append(bar(polar(a,1.338,.091*sign),polar(a+STEP/2,1.338,-.091*sign),.0038,white))
            O.append(bar(polar(a+STEP*.25,.078,sign*.214),polar(a,1.338,.091*sign),.00195,steel))
            O.append(blob(.009,lamp('#ACAEFF',glow_k=.05,night_glow=4),sub=2,rough=0,loc=polar(a,1.406,sign*.103)))
        O.append(tube([polar(i*TAU/448,1.34,sign*.102) for i in range(448)],.0029,lamp('#959DF7',glow_k=.11,night_glow=3),True,smooth_path=False))
        for i in range(COUNT):
            a=i*STEP
            O.append(bar(polar(a,1.405,.091*sign),polar(a,1.405,0),.009,white))
            O.append(bar(polar(a,1.338,sign*.091),polar(a,1.338,0),.007,white))
            for d in [-1,1]:
                O.append(bar(polar(a+d*.018,1.405,.091*sign),polar(a,1.47,.091*sign),.0075,white))
        O.append(barrel(.094,.027,sign*.222,0,white))
        O.append(barrel(.082,.014,sign*.244,0,steel))
    # Broad collars and packing at the hub.
    for y in [-.153,.153]:
        O.append(barrel(.075,.032,y,0,steel))
    wheel=bake(O,'wheel')
    wheel.location.z=H
    return wheel

def attach(wheel):
    source=cabin()
    cabins=copies(source,[(polar(i*STEP,ORBIT),0,1) for i in range(COUNT)])
    retire(source)
    for i,o in enumerate(cabins):
        o.name='Flyer capsule %02d'%(i+1)
        o.parent=wheel
        driver=o.driver_add('rotation_euler',1).driver
        v=driver.variables.new()
        v.name='spin'
        v.type='SINGLE_PROP'
        v.targets[0].id=wheel
        v.targets[0].data_path='rotation_euler[1]'
        driver.expression='-spin'
    for angle in [1.17,pi,TAU+.22,0]:
        wheel.rotation_euler.y=angle
        bpy.context.view_layer.update()
        for i,o in enumerate(cabins):
            target=Vector(polar(i*STEP+angle,ORBIT))+Vector((0,0,H))
            assert (o.matrix_world.translation-target).length<1e-5
            assert (o.matrix_world.to_3x3()@Vector((0,0,1))-Vector((0,0,1))).length<1e-5
    print('Flyer verified: 28 level cabins at four rotation angles',flush=True)

def supports(white,steel):
    O=[barrel(.069,.805,0,H,white)]
    for sign in [-1,1]:
        O.append(bar((0,sign*.477,.274),(0,sign*.351,H),.052,white))
        for d in [-1,1]:
            for j in [-1,0,1]:
                x=d*(.714+.019*j)
                y=sign*(.408-.012*j)
                O.append(bar((x,y,.326),(0,sign*(.365+.019*j),H-.045),.0045,steel))
                O.append(cyl(.017,.042,(x,y,.332),steel,.004))
        O.append(cyl(.082,.061,(0,sign*.475,.331),white,.011))
        O.append(barrel(.082,.021,sign*.419,H,steel))
        O.append(barrel(.06,.029,sign*.431,H,white))
        for j in range(12):
            a=j*TAU/12
            O.append(blob(.008,steel,rough=0,sub=2,loc=(.072*cos(a),sign*.43,H+.072*sin(a))))
        O.append(barrel(.104,.108,sign*.36,H,white))
    bake(O,'Fixed masts')

def terminal(white):
    trim=mat('Champagne trim','#BDAC90',.34,.52)
    light=lamp('#FFCF91',glow_k=.1,night_glow=2)
    window=glass('#3A636B',night_glow=.68)
    O=[cyl(.92,.044,(0,0,0),clay('stone'),.018,128)]
    for i in range(3):
        z=.042+.096*i
        O.append(cyl(.785-.017*i,.078,(0,0,z),window,.009,128))
        O.append(cyl(.872+.012*i,.024,(0,0,z+.074),white,.01,128))
        r=.785-.017*i
        for k in range(52):
            a=k*TAU/52
            O.append(box((.022,.012,.076),(r*cos(a),r*sin(a),z),white,.003,2,rot=(0,0,a)))
            if k%2==0:
                O.append(box((.019,.024,.08),((r+.061)*cos(a),(r+.061)*sin(a),z),trim,.005,2,rot=(0,0,a)))
        for radius,offset,m in [(r+.087+.029*i,.085,trim),(r+.054,.075,light)]:
            O.append(tube([(radius*cos(k*TAU/160),radius*sin(k*TAU/160),z+offset) for k in range(160)],.005,m,True,smooth_path=False))
    for s in [-1,1]:
        O.append(box((.476,.146,.018),(0,s*.764,.128),white,.008))
        for k in range(5):
            x=(k-2)*.084
            O.append(box((.077,.026,.068),(x,s*.786,.043),glass('#274954'),.006))
            for d in [-1,1]:
                O.append(box((.004,.008,.024),(x+d*.009,s*.802,.061),trim,.001))
        for i in range(3):
            O.append(box((.54-i*.026,.073-.015*i,.007),(0,s*(.84-i*.0075),.043+i*.007),clay('sand'),.003))
        for x in [-.56,.56]:
            for k in range(7):
                a=s*(.49+.061*k)
                u=.78*cos(a)*(1 if x>0 else -1)
                v=.78*sin(a)
                O.append(blob(.038,leafy(['leaf_dark','sage','leaf'][k%3]),seed=k+1,sub=3,loc=(u,v,.35)))
        for x in [-.237,.237]:
            O.append(box((.743,.055,.026),(0,x,.333),trim,.008))
            O.append(box((.672,.044,.015),(0,x,.355),white,.006))
    for z in [.347,.388]:
        O.append(tube([(.866*cos(k*TAU/160),.866*sin(k*TAU/160),z) for k in range(160)],.0035,trim,True,smooth_path=False))
    for k in range(76):
        a=k*TAU/76
        O.append(bar((.866*cos(a),.866*sin(a),.334),(.866*cos(a),.866*sin(a),.388),.0035,trim))
    for s in [-1,1]:
        for x in [-.35,-.175,0,.175,.35]:
            O.append(box((.014,.014,.054),(x,s*.238,.366),trim,.004))
        O.append(box((.72,.012,.01),(0,s*.238,.415),white,.003))
    bake(O,'Station')

def build():
    white=mat('Pearl enamel','#F1EFE7',.31,.21,coat=.4)
    steel=mat('Steel cables','#667880',.36,.52)
    wheel=wheel_body(white,steel)
    attach(wheel)
    supports(white,steel)
    terminal(white)
    return alive()

REVIEW=dict(views=((-24,12),(58,19),(157,13),(-19,54)),close=[(-53,13,.251,(.817,.5,.85))],res=(960,950),samples=28)
