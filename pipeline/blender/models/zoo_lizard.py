"""Malayan water monitor. The trunk is one continuous stroked mesh, with the
colour locked to the undeformed skin. Distance along the spine is measured
from the tip of the snout. Feet and their wet impressions share one contact
schedule. No scene handlers, simulations or external textures.
"""
import math
import numpy as np
from fx.zoo_b import (K, V, Sheets, sin, cos, pi, tau, rad, ease, bump, mix,
                      feather_mat, colour, joint, child, oval, hull, eye, spline)

# t is in 14-frame beats. A long glide, then the shorter steps of the climb.
def nose(t):
    return 1.119-.439*t+.138*ease(1.25,3.62,t)


def shore(y):
    return -.017*ease(.34,.49,y)-.156*ease(.47,.89,y)


def point(d,t):
    """The wave runs aft. The forebody leaves the water before the hind feet."""
    y=nose(t)+d
    k=ease(.89,.39,y)
    wobble=sin(tau*(.76*t-1.04*d))
    x=.052*sin(2.1*t-.25)+(.016+.153*ease(.46,1.50,d))*wobble
    x+=.042*ease(.0,.24,d)*cos(4.7*t-5*d)
    air=(.093+.052*ease(.36,.18,d)-.053*ease(.65,.93,d)-.031*ease(.84,1.49,d))
    swim=(-.091+.082*ease(.33,.16,d)+.054*ease(.49,.99,d))
    z=swim*(1-k)+air*k+.009*sin(t*7.1-6*d)*k+.019*bump(.80,1.40,2.15,t)*ease(.45,.16,d)
    return V((x,y,z))


def scales(name, freq):
    m=feather_mat(name,0,.045,.345,.36)
    tree=m.node_tree; n,l=tree.nodes,tree.links
    if 'scutes' in n: return m
    bs=n['Principled BSDF'].inputs
    tc=n.new('ShaderNodeTexCoord')
    stretch=n.new('ShaderNodeVectorMath'); stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=freq
    l.new(tc.outputs['Generated'],stretch.inputs[0])
    v=n.new('ShaderNodeTexVoronoi'); v.name='scutes'; v.feature='DISTANCE_TO_EDGE'
    l.new(stretch.outputs[0],v.inputs['Vector'])
    v.inputs['Scale'].default_value=1.
    v.inputs['Randomness'].default_value=.56
    ramp=n.new('ShaderNodeMapRange')
    ramp.inputs[1].default_value=.014; ramp.inputs[2].default_value=.151
    ramp.inputs[3].default_value=.46
    l.new(v.outputs['Distance'],ramp.inputs[0])
    mult=n.new('ShaderNodeMixRGB'); mult.blend_type='MULTIPLY'
    mult.inputs[0].default_value=.92
    l.new(n['vane'].outputs[0],mult.inputs[1]); l.new(ramp.outputs[0],mult.inputs[2])
    l.new(mult.outputs[0],bs['Base Color'])
    q=n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=.38; q.inputs['Distance'].default_value=.0024
    l.new(ramp.outputs[0],q.inputs['Height']); l.new(q.outputs[0],bs['Normal'])
    return m


def skin_colour(d,a):
    # Cream loop markings in broken transverse rows, then barred caudal scales.
    v=abs((a+pi)%tau-pi)
    olive=colour('#474830'); dark=colour('#292B25'); pale=colour('#EBBE6C')
    col=mix(dark,olive,.35+.32*sin(47*d+3*v)+.11*cos(128*d-17*v))
    if d<.736:
        u=(d-.225)*13.8+.195*sin(4*v)
        p=v*2.31
        R=math.hypot((u+.44*(round(p)%2)+.5)%1-.5, (p+.5)%1-.5)
        spots=ease(.31,.17,R)*(.90-.67*ease(.13,.02,R))*ease(1.80,1.43,v)
        col=mix(col,pale,spots)
    else:
        q=sin((d-.74)*47+(d-.74)**2*37+sin(4*v)*.39)
        col=mix(col,colour('#CA9959'),ease(.47,.95,q)*.94)
    return mix(col,colour('#D7B67E'),ease(1.76,2.3,v))


def skin(root):
    stations=spline([(.146,.041,.041),(.197,.068,.057),(.245,.064,.055),
                     (.312,.078,.069),(.374,.085,.076),(.476,.107,.085),
                     (.564,.099,.081),(.644,.086,.071),(.737,.060,.054),
                     (.844,.041,.041),(1.07,.027,.035),(1.31,.013,.018),
                     (1.483,.002,.003)],13)
    D,W,H=np.array(stations).T
    az=np.arange(64)*tau/64
    def coordinates(t):
        p=np.array([point(d,t) for d in D])
        d=np.gradient(p,axis=0); d=d/np.linalg.norm(d,axis=1)[:,None]
        side=np.column_stack((d[:,1],-d[:,0],D*0))
        side/=np.linalg.norm(side,axis=1)[:,None]
        up=np.cross(side,d)
        return (p[:,None,:]+side[:,None,:]*W[:,None,None]*np.sin(az)[None,:,None]+
                up[:,None,:]*H[:,None,None]*np.cos(az)[None,:,None])
    A=Sheets()
    for i,(p,d) in enumerate(zip(coordinates(0),D)):
        A.row(p,[skin_colour(d,a) for a in az],step=i,loop=True)
    trunk=A.finish(root,'trunk and swimming tail',scales('keeled scales',(31,172,27)))
    trunk.shape_key_add(name='Basis')
    keys=[]
    for f in range(-6,64,2):
        k=trunk.shape_key_add(name='wave %03d'%f,from_mix=False)
        k.data.foreach_set('co',coordinates(f/14).astype('f').ravel())
        keys.append((f,k))
    return trunk,keys


def skull(root):
    head=joint('wedge skull',root)
    profile=spline([(-.111,.002,.003,.005),(-.104,.005,.034,.023),
                    (-.078,.006,.050,.031),(-.024,.009,.062,.042),
                    (.013,.010,.072,.052),(.062,.003,.078,.061),
                    (.091,.000,.073,.057),(.113,-.004,.051,.041),(.133,-.006,.016,.018)],5)
    A=Sheets()
    for i,(y,z,w,h) in enumerate(profile):
        p=[]; shade=[]
        for j in range(60):
            a=j*tau/60
            x=w*math.copysign(abs(sin(a))**.83,sin(a))
            u=cos(a)
            p.append((x,y,z+h*math.copysign(abs(u)**.82,u)))
            c=mix(colour('#564F36'),colour('#2B322D'),ease(-.082,.04,y))
            c=mix(c,colour('#D7A566'),ease(.47,-.20,u))
            c=mix(c,colour('#EACB92'),ease(-.15,-.75,u))
            band=ease(.20,.10,abs(u-.245+.051*cos(y*52)))*ease(-.06,-.025,y)
            shade.append(mix(c,colour('#201F21'),band))
        A.row(p,shade,step=i,loop=True)
    A.finish(head,'mottled jaw',scales('head shields',(19,27,16)))
    ebony=K.mat('monitor seam','#282225',rough=.34)
    for s in (-1,1):
        eye(head,(s*.069,.003,.025),s,.0123,'#A57434',.22)
        oval(head,'nostril',(s*.039,-.086,.022),(.006,.009,.004),ebony,(.17,s*.68,0))
        oval(head,'ear opening',(s*.077,.066,.001),(.004,.009,.012),ebony)
        lip=[(s*.996*w,y,z-.20*h) for y,z,w,h in profile if y<.048]
        child(K.tube(lip,.0016,ebony,name='lip seam'),head)
    tongue=joint('tongue • taste',head,(0,-.105,-.002))
    T=Sheets()
    T.stem([(0,0,0),(0,-.04,-.002),(0,-.077,-.015),(0,-.102,-.024)],
           [.006,.005,.004,.0033],colour('#6E384E'))
    for s in (-1,1):
        T.stem([(0,-.093,-.021),(s*.006,-.115,-.026),(s*.015,-.137,-.023),(s*.022,-.15,-.021)],
               [.0033,.0028,.0019,.00045],colour('#412643'))
    T.finish(tongue,'forked tip',feather_mat('tongue',0,0,.24,.24))
    return head,tongue


def toes(foot,s,wet=False):
    A=Sheets()
    for j in range(-2,3):
        a=(j*.50+.33)*s
        d=V((sin(a),-cos(a),0))*(.058-.006*abs(j)-.004*j)
        p=V((0,0,.009))
        C=colour('#443D30')
        A.stem([p,p+d*.37,p+d*.73-V((0,0,.002)),p+d-V((0,0,.005))],[.009,.007,.005,.004],C,7)
        if not wet:
            A.stem([p+d*.91-V((0,0,.004)),p+d*1.10-V((0,0,.003)),p+d*1.23-V((0,0,.007))],
                   [.0041,.0029,.00041],colour('#27201B'))
    if wet:
        m=K.mat('wet track','#599597',rough=.082,coat=.81,coat_rough=.09,ao=0,alpha=.47)
        oval(foot,'palm',(0,-.008,.006),(.016,.018,.007),m)
        for x,y,r in ((.007,.016,.0052),(-.002,.022,.0026),(.024,-.016,.0024)):
            oval(foot,'dew',(s*x,y,.004),(r,r*1.15,r*1.38),m,level=2)
    else:
        m=feather_mat('toes',0,.03,.38,.22)
        oval(foot,'palm',(0,-.008,.010),(.019,.021,.010),K.mat('palm','#524837',rough=.34))
    A.finish(foot,'impression' if wet else 'digits',m)


def stride(s,front,t):
    """Each planted interval has a constant world-space foot target."""
    offset=(0 if (s>0)==front else .5)
    cycle=t/.875+offset
    n=math.floor(cycle)
    phase=cycle-n
    def anchor(index):
        mid=(index+.32-offset)*.875
        y=nose(mid)+(.274 if front else .668)
        x=.051*sin(2.1*mid-.25)+s*(.178 if front else .169)
        return V((x,y,shore(y)))
    p=anchor(n).lerp(anchor(n+1),ease(.59,1.,phase))
    k=bump(.59,.795,1.,phase)
    p+=V((s*.033*k,0,.053*k))
    return p


def leg(root,s,front):
    legmat=scales('granular forelegs',(10,10,23))
    def colour_leg(o):
        a=o.data.color_attributes.new('vane','FLOAT_COLOR','POINT')
        for i,v in enumerate(o.data.vertices):
            pale=.32*(sin(v.co.x*152+v.co.z*22)+cos(v.co.y*210+v.co.z*16))
            a.data[i].color=(*mix(colour('#393B2F'),colour('#C49955'),ease(.38,.68,pale)*.62),1.)
    limbs=[]
    for i,w in enumerate((.038 if front else .048,.027)):
        o=hull(root,'elbow' if i else 'upper leg',
               [(-.15,0,w*.16,w*.16),(0,0,w*.76,w*.74),(.39,0,w,w),
                (.88,0,w*.78,w*.73),(1.10,0,w*.27,w*.24)],legmat,seg=22)
        colour_leg(o)
        limbs.append(o)
    joint_ball=oval(root,'elbow scales',(0,0,0),(.030,.030,.030),legmat)
    colour_leg(joint_ball)
    foot=joint('plant',root); toes(foot,s)
    def move(t):
        d=.326 if front else .615
        h=point(d,t)+V((s*.058,0,.003))
        w=ease(.89,.62,h.y)
        p=stride(s,front,t)
        p=h.lerp(p,w)+V((s*.036,.162,-.043))*(1-w)
        elbow=h.lerp(p,.45)+V((s*(.041+.018*w),(.061 if front else -.074)*w,.025*w))
        for o,a,b in zip(limbs,[h,elbow],[elbow,p+V((0,0,.010))]):
            o.location=a
            o.scale.z=(b-a).length
            o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
        joint_ball.location=elbow
        foot.location=p
        foot.rotation_euler.z=s*(1.86*(1-w)+.05)
    return [*limbs,joint_ball,foot],move


def tracks(root):
    marks=[]
    for s in (-1,1):
        for front in (False,True):
            offset=0 if (s>0)==front else .5
            for n in range(2,6):
                t=(n+.32-offset)*.875
                p=stride(s,front,t)
                if not -.31<p.y<.295: continue
                o=joint('evaporating track',root,(p.x,p.y,.00046))
                o.rotation_euler.z=s*.05
                toes(o,s,True)
                marks.append((o,t+.187))
    return marks


def rig():
    root=joint('Varanus salvator')
    trunk,keys=skin(root); head,tongue=skull(root)
    legs=[leg(root,s,front) for s in (-1,1) for front in (False,True)]
    marks=tracks(root)
    def animate(t,action=None):
        if action=='swim': t=.13
        if action=='walk': t=3.56
        for f,k in keys: k.value=max(0,1-abs(t*14-f)/2)
        head.location=point(.11,t)
        head.rotation_euler=(-.07-.075*bump(.90,1.45,2.21,t),.022*cos(t*6),
                             -.12+.128*sin(t*3.8)-.24*ease(2.85,3.77,t))
        k=max(bump(.32,.53,.75,t),bump(2.20,2.37,2.59,t),bump(3.35,3.54,3.82,t))
        tongue.scale=(.82,max(.001,k),max(.001,k))
        tongue.rotation_euler.x=.109*sin(35*t)
        for _,move in legs: move(t)
        for o,start in marks:
            scale=ease(start-.026,start+.032,t)*(1-.23*ease(start,start+2,t))
            o.scale=(max(.0001,scale),max(.0001,scale),.139)
    animate(0.)
    return root,[trunk,head,tongue,*(o for group,_ in legs for o in group),*(o for o,_ in marks)],animate


def build():
    root,_,animate=rig(); animate(3.62)
    return [root,*root.children_recursive]
