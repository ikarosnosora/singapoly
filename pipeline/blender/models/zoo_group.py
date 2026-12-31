"""Three African penguins. The one in front sets off in the other direction.
Their feet travel through the air one at a time between fixed footholds.
"""
from fx.zoo_b import (K, V, Sheets, sin, cos, pi, tau, rad, ease, bump, mix,
                      feather_mat, colour, joint, child, oval, hull, eye, spline)
from mathutils import Matrix
import random

INK=colour('#101720')
MILK=colour('#F8F2E2')


def satin():
    m=feather_mat('waterproof down',0.,.035,.40,.085)
    tree=m.node_tree
    if 'down' not in tree.nodes:
        noise=tree.nodes.new('ShaderNodeTexNoise'); noise.name='down'
        noise.inputs['Scale'].default_value=84; noise.inputs['Detail'].default_value=2.
        tc=tree.nodes.new('ShaderNodeTexCoord')
        tree.links.new(tc.outputs['Generated'],noise.inputs[0])
        bumpnode=tree.nodes.new('ShaderNodeBump'); bumpnode.inputs['Strength'].default_value=.18
        bumpnode.inputs['Distance'].default_value=.0012
        tree.links.new(noise.outputs['Fac'],bumpnode.inputs['Height'])
        tree.links.new(bumpnode.outputs[0],tree.nodes['Principled BSDF'].inputs['Normal'])
    return m


def breast(body,seed):
    A=Sheets(); rng=random.Random(118+seed)
    spots=[(rng.uniform(-.86,.86),rng.uniform(.105,.283),rng.uniform(.0032,.007))
           for _ in range([7,10,5][seed])]
    shape=spline([(.031,.042,.003,.003),(.045,.033,.060,.072),(.078,.021,.097,.104),
                  (.145,.009,.124,.129),(.219,.004,.123,.124),
                  (.298,.003,.106,.104),(.343,.002,.086,.087),
                  (.38,-.008,.069,.071),(.419,-.021,.064,.066),(.464,-.025,.045,.043),
                  (.482,-.029,.004,.004)],15)
    for i,(z,y,w,d) in enumerate(shape):
        p=[]; c=[]
        for j in range(192):
            a=j*tau/192
            p.append((w*sin(a),y-d*cos(a),z))
            # Continuous horseshoe band, split from the dark back by a white flank.
            v=abs((a+pi)%tau-pi)
            edge=1.52+.26*ease(.296,.385,z)-.48*ease(.119,.033,z)
            k=ease(edge-.04,edge+.04,v)
            c.append(mix(MILK,INK,k))
        A.row(p,c,step=i,loop=True)
    def surface(a,z):
        for (z0,*u),(z1,*v) in zip(shape,shape[1:]):
            if z0<=z<=z1:
                y,w,d=mix(u,v,(z-z0)/(z1-z0))
                return ((w+.00047)*sin(a),y-(d+.00047)*cos(a),z)
        raise ValueError(z)

    # The single band wraps from one flank to the other. Both edges follow
    # the body's curvature even at grazing angles in the middle of the turn.
    arc=spline([(0,.308),(.46,.304),(.84,.288),(1.12,.258),
                (1.21,.216),(1.24,.146),(1.224,.106),(1.20,.075)],9)
    path=[(-a,z) for a,z in arc[:0:-1]]+arc
    for i,(a,z) in enumerate(path):
        v,h=path[max(0,i-1)]
        w,k=path[min(len(path)-1,i+1)]
        da,dz=.11*(w-v),k-h
        r=.011*ease(.072,.144,z)/(da*da+dz*dz)**.5
        edge=[surface(a+u*r*dz/.11,z-u*r*da) for u in (-1,-.5,0,.5,1)]
        A.row(edge,[INK]*5,step=i)

    # Each freckle has a curved boundary independent of the body mesh spacing.
    for a,z,r in spots:
        for j,radius in enumerate((.001,.56,1.)):
            loop=[]
            for k in range(19):
                phi=tau*k/19
                height=z+r*radius*sin(phi)
                for (z0,*u),(z1,*v) in zip(shape,shape[1:]):
                    if z0<=height<=z1:
                        y,w,d=mix(u,v,(height-z0)/(z1-z0))
                        break
                t=a+r*radius*.83*cos(phi)/w
                loop.append(((w+.00042)*sin(t),y-(d+.00042)*cos(t),height))
            A.row(loop,[INK]*19,step=j,loop=True)
    A.finish(body,'spotted breast and single band',satin())
    oval(body,'tail',(0,.112,.093),(.047,.062,.022),
         K.mat('penguin tail','#12171E',rough=.43),(-.55,0,0))


def head(parent):
    h=joint('look',parent,(0,-.031,.448))
    A=Sheets()
    for i in range(111):
        v=(i/110-.5)*pi*.999
        p=[]; c=[]
        for j in range(216):
            a=tau*j/216
            w=abs((a+pi)%tau-pi)
            x=.083*sin(a)*cos(v); y=-.093*cos(a)*cos(v)
            p.append((x,y,.087*sin(v)))
            # White stripe runs above the orbit, down behind the ear, to the throat.
            if w<.92:
                dist=abs(v-.67+.10*(w-.92)**2)
            elif v>0:
                dist=.67*abs((((w-.92)/.81)**2+(v/.67)**2)**.5-1)
            else:
                dist=.83*abs(w-1.73-.35*v)
            mask=ease(.224,.158,dist)
            mask=max(mask,ease(-.54,-.76,v)*ease(1.74,1.55,w))
            pink=((w-.87)/.214)**2+((v-.235)/.116)**2
            co=mix(INK,MILK,mask)
            c.append(mix(co,colour('#CA8D82'),ease(1.30,.64,pink)))
        A.row(p,c,step=i,loop=True)
    A.finish(h,'cheek stripe',satin())
    for s in (-1,1): eye(h,(s*.064,-.056,.012),s,.0125,'#543728',.625)
    horn=K.mat('penguin bill','#282832',rough=.32,coat=.2,coat_rough=.15,bump=.042,bump_scale=159)
    hull(h,'hooked bill',[(-.171,-.020,.0008,.001),(-.165,-.013,.009,.009),
                          (-.15,-.005,.015,.013),(-.122,-.005,.021,.017),
                          (-.087,-.008,.030,.024),(-.060,-.009,.035,.028)],horn,'Y')
    hull(h,'lower bill',[(-.162,-.019,.002,.001),(-.145,-.019,.013,.005),
                         (-.11,-.023,.018,.009),(-.068,-.028,.029,.014)],horn,'Y')
    for s in (-1,1):
        oval(h,'narial slit',(s*.015,-.122,.006),(.002,.007,.0019),
             K.mat('penguin naris','#101118',rough=.48),(.12,s*.50,0),level=2)
    return h


def flipper(body,s):
    fin=joint('flipper',body,(s*.097,-.011,.319))
    surface=K.mat('paddle feathers','#141D29',rough=.41,sheen=.065,bump=.07,bump_scale=150)
    hull(fin,'paddle',[(-.247,.110,.001,.002),(-.227,.088,.008,.022),
                       (-.16,.045,.014,.038),(-.084,.018,.020,.050),
                       (-.03,.008,.022,.046),(.006,0,.022,.030),(.024,0,.006,.006)],surface,seg=32)
    a=Sheets()
    for row in range(4):
        for j in range(5):
            v=(j-2)/2
            d=.021+.037*row
            x=.023-.003*row-.005*v*v
            a.plume((s*x,.034*v+.22*d,-d),(s*(x+.001),.030*v+.32*d+.012,-d-.074),
                    (s,.22,.12),.011,colour('#1D2531',.83+.09*sin(j+row)),cam=.106)
    a.finish(fin,'short overlapping coverts',satin())
    return fin


def foot(base,s):
    f=joint('plant',base)
    skin=K.mat('penguin feet','#453741',rough=.39,bump=.061,bump_scale=153)
    oval(f,'heel',(0,.002,.032),(.023,.023,.040),skin,level=3)
    web=[(-.019,.017),(-.031,-.025),(-.044,-.067),(-.022,-.061),(0,-.081),
         (.018,-.062),(.039,-.066),(.026,-.020),(.017,.017)]
    child(K.prism(web,.012,skin,r=.005,name='web'),f)
    for j in (-1,0,1):
        x=j*.032; y=-.067+.012*abs(j)
        child(K.tube([(0,0,.018),(x*.42,y*.45,.014),(x,y,.008)],.0072,skin,name='digit'),f)
        oval(f,'nail',(x*1.13,y-.01,.006),(.005,.011,.0046),
             K.mat('penguin nail','#191621',rough=.36),(.11,0,j*.46),level=2)
    return f


def bird(root,i,place,scale,delay,turn):
    base=joint(('scout','sentinel','straggler')[i],root,place)
    base.scale=(scale,scale,scale)
    b=joint('balance',base)
    breast(b,i); h=head(b)
    feet={s:foot(base,s) for s in (-1,1)}
    fins={s:flipper(b,s) for s in (-1,1)}
    def station(s,yaw,forward):
        return V((0,-forward,0))+Matrix.Rotation(rad(yaw),3,'Z')@V((s*.053,0,0))
    def animate(t):
        t-=delay
        u=1 if turn>0 else -1
        # Two weight transfers. The lead foot can change heading before the other lifts.
        a=ease(.49,1.06,t); z=ease(1.13,1.64,t)
        rock=bump(.28,.71,1.17,t)-bump(1.04,1.39,1.82,t)
        anticipation=bump(.005,.15,.29,t)
        look=ease(.16,.46,t)+.08*bump(.36,.51,.70,t)
        k=(a+z)*.5
        b.location=(-u*.021*rock,-.055*k,.008*abs(rock)-.005*anticipation)
        b.rotation_euler=(rad(2.3*abs(rock)),rad(-u*4.5*rock),rad(turn*k))
        for s,f in feet.items():
            v=a if s==u else z
            f.location=station(s,0,0).lerp(station(s,turn,.055),v)+V((0,0,.026*sin(pi*v)))
            f.rotation_euler=(.22*sin(tau*v),0,rad(turn*v+s*9))
            fins[s].rotation_euler=(.046+s*rock*.124,-s*(.158+.127*abs(rock)+i*.022),0)
        tilt=(2,-6,4)[i]+(0,9,-6)[i]*look
        glance=(7,-10,13)[i]*(1-look)
        h.rotation_euler=(rad(tilt+4*anticipation),rad((3,-7,4)[i]*bump(.45,.78,1.32,t)),
                          rad(glance+turn*(look-k)+u*11*look-u*7*ease(2.10,2.43,t)))
    return [b,h,*feet.values(),*fins.values()],animate


def rig():
    root=joint('Spheniscus demersus')
    birds=[bird(root,i,*args) for i,args in enumerate([
        ((-.177,.225,0),1.065,.0,-44),
        ((.183,.195,0),.949,.23,-40),
        ((-.012,-.062,0),.796,.52,49)])]
    def animate(t,action=None):
        if action=='still': t=0.
        for _,pose in birds: pose(t)
    animate(0.)
    return root,[o for parts,_ in birds for o in parts],animate


def build():
    root,_,pose=rig(); pose(2.39)
    return [root,*root.children_recursive]
