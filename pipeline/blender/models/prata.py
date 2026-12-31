"""Two folded roti prata with fish curry. One ground root, front -Y, cm.
refs/claude/prata: Enaq for the gaping tear and the wet corner, Casuarina
for the folds and irregular contact with the hot plate.
"""
import numpy as np
from numpy import pi, cos, sin, sqrt, exp
from fx import food as F, food_2 as G
from fx.food_2 import TAU, xyz, smooth, tint, mix, ramp, fractal
import kit as K

BOWL=np.array((4.76,-5.96,.425))
LEVEL=2.72
# The overhanging piece passes the rim on a diagonal towards the diner.
DIRECTION=np.array((.623,-.782,0.))
CROSS=np.array((.782,.623,0.))
HINGE=BOWL-3.74*DIRECTION+[0,0,3.49]


def plate(root):
    steel=F.finish('Thali • satin stainless','#CCD3D1',.29,.112,metal=.939,
                   bump=.022,freq=48,coat_rough=.16)
    profile=[(0,.241),(7.85,.241),(8.09,.209),(8.26,.035),(8.4,0),(8.58,0),
             (8.79,.12),(9.12,.239),(10.04,.269),(10.5,.35),(10.81,.545),
             (11.62,1.281),(11.762,1.326),(11.94,1.289),(12,1.34),(11.976,1.431),
             (11.864,1.48),(11.706,1.473),(11.556,1.437),(10.726,.715),
             (10.47,.552),(10.21,.46),(9.94,.425),(0,.425)]
    F.place(K.lathe(profile,steel,176,name='Thali • turned steel',sm=71),root)
    bright=F.finish('Thali • rolled steel','#EBEBE8',.178,.12,metal=.975)
    F.ring(root,'Thali • rolled lip',11.887,1.398,.089,bright,176)
    F.ring(root,'Thali • fine step',10.71,.727,.028,bright,176)


def sheet(parent,name,top,bottom,mat,colour,under=None):
    """A closed leaf of dough with continuous UVs on both faces."""
    h,w=top.shape[:2]
    a=np.arange(h*w).reshape(h,w)
    k=a[:-1,:-1].ravel()
    front=np.c_[k,k+1,k+w+1,k+w]
    rim=np.r_[a[0,:-1],a[:-1,-1],a[-1,:0:-1],a[:0:-1,0]]
    q=np.roll(rim,-1)
    walls=np.c_[q,rim,rim+w*h,q+w*h]
    u,v=np.meshgrid(np.linspace(.01,.99,w),np.linspace(.008,.477,h))
    uv=np.c_[u.ravel(),v.ravel()]
    d=np.linspace(.02,.98,len(q)+1)
    low=np.c_[d,np.full_like(d,.485)]
    hi=low+[0,.023]
    edge=np.stack((low[1:],low[:-1],hi[:-1],hi[1:]),1)
    atlas=np.vstack([uv[front],uv[front[:,::-1]]+[0,.51],edge])
    dye=np.stack([colour,colour if under is None else under])
    return G.solid(parent,name,np.stack([top,bottom]),[front,front[:,::-1]+w*h,walls],
                   mat,dye,uv=atlas)


def bread_material():
    m=G.paint(F.finish('Prata • ghee and flour','#ECBD72',.433,.19,.172,.458,23,
                       scatter=.032,coat_rough=.203,spec=.348))
    tree=m.node_tree
    p=tree.nodes['Principled BSDF']
    if not p.inputs['Coat Normal'].is_linked:
        tree.links.new(p.inputs['Normal'].links[0].from_socket,p.inputs['Coat Normal'])
    return m


def skin(u,v,upper):
    """Dough before folding. The corner that was torn follows the grain."""
    seed=509 if upper else 813
    x0=6.98*u
    rag=fractal(x0,0,0,2.8,seed,5)
    rear=(8.18 if upper else 8.84)+(.87 if upper else -.72)*u-1.81*u**4
    front=(-4.37 if upper else -5.27)+2.14*smooth(-.45,.58,u)+1.5*u**6
    if upper:
        front+=.93*exp(-((u+.08)/.23)**2)+.47*rag+.17*sin(13*u)
    else:
        front+=.184*rag+.233*cos(u*8)
    y=front*(1-v)+rear*v
    x0=x0*(1-.205*(2*v-1)**6)
    x=x0+(-1.21 if upper else -.54)+(.92 if upper else -1.17)*(2*v-1)
    a=fractal(x,y,0,1.33,seed+33)
    x+=.284*a+.093*sin(1.67*y+seed)
    y+=.195*a+.104*sin(x*2.24)
    # Keep the soft bread clear of the bowl, with a little give at the rim.
    r=np.hypot(x-BOWL[0],y-BOWL[1])
    d=np.maximum(0,4.04-r)
    x+=d*(x-BOWL[0])/r
    y+=d*(y-BOWL[1])/r
    return x,y


def heights(x,y,upper):
    seed=33 if upper else 177
    wrinkle=fractal(x,y,0,1.35,seed)
    grain=fractal(x,y,0,5.37,seed+1)
    # Broad, partly unfolded ridges leading into the tear.
    r=np.hypot(x+1.05,(y-1.26)*1.09)
    theta=np.arctan2(y-1.26,x+1.05)
    fold=5.19*r+2*theta+1.18*wrinkle+.42*sin(y*2.1)
    crease=exp(-((1-cos(fold))/.215))
    loft=.179*wrinkle+.114*grain-.174*crease+.071*sin(fold)
    if upper:
        loft+=.24*exp(-((y+2.37)/1.58)**2)
    return loft,wrinkle,grain,crease


def toast(x,y,upper):
    rng=np.random.default_rng(357 if upper else 169)
    loft,d,g,crease=heights(x,y,upper)
    # Each air pocket has a browned shoulder, a flattened contact patch
    # and a light lip. Tiny carbon spots occur only where it touched iron.
    bubbles=np.zeros_like(x)
    colour=np.zeros_like(x)
    for _ in range(305):
        i=rng.integers(1,len(x)-1)
        j=rng.integers(1,x.shape[1]-1)
        w=.106+.782*rng.random()**2.22
        r=int(w*24)+3
        sl=np.s_[max(0,i-r):i+r,max(0,j-r):j+r]
        a,b=x[sl]-x[i,j],y[sl]-y[i,j]
        f=(a/w)**2+((b+.35*a)/(w*rng.uniform(.63,1.46)))**2
        p=exp(-f)
        bubbles[sl]+=min(w,.49)*rng.uniform(.173,.59)*p
        colour[sl]+=rng.uniform(.114,.671)*p-.12*exp(-((f-1.2)/.53)**2)
    fine=fractal(x,y,0,15.8,438 if upper else 728)
    contact=.299+.29*d+.227*g+.133*fine+.69*colour-.168*crease
    c=ramp(contact,(-.26,'#FFF2CD'),(.09,'#FADCA1'),(.271,'#EBB769'),
           (.46,'#D58634'),(.68,'#A44C14'),(.905,'#703010'),(1.14,'#411B0A'))
    return loft+np.minimum(bubbles,.412)+.043*fine,c


def folded(root,upper):
    part=F.root('Prata • torn' if upper else 'Prata • plain',root)
    mat=bread_material()
    u,v=np.meshgrid(np.linspace(-1,1,186),np.linspace(0,1,143))
    x,y=skin(u,v,upper)
    loft,c=toast(x,y,upper)
    edge=smooth(.825,1,abs(u))+.74*smooth(.835,1,v)
    # The second prata rests on the broad folds of the first one.
    base=.447+.026*fractal(x,y,0,.91,99)
    if upper:
        base=1.365+.48*heights(x,y,False)[0]-.23*edge
    rise=(1.073 if upper else .973)+loft-.247*edge
    rise=np.maximum(.54,rise)
    pale=mix(c,tint('#F5D399'),.67)
    # Set the two skins apart only at the torn edge. Behind the opening
    # the flatbread has a continuous body all the way to the folded seam.
    gap=smooth(.237,.091,v) if upper else .11*smooth(.173,0,v)
    bottom=xyz(x,y,base)
    face=xyz(x,y,base+rise)
    under=xyz(x+.023*u,y-.021,base+.073+(rise-.163)*gap)
    sheet(part,'Prata • blistered side',face,under,mat,c,pale)
    heel=xyz(x-.017*u,y+.017,base+.096+.041*gap)
    sheet(part,'Prata • griddle side',heel,bottom,mat,pale,c)
    # Air between layers opens unevenly. Use a denser stack where the
    # crust has split, with paper-thin ends curling back over each other.
    n=26 if upper else 6
    u,v=np.meshgrid(np.linspace(-1,1,127),np.linspace(0,.203 if upper else .086,11))
    x,y=skin(u,v,upper)
    g,_,_,_=heights(x,y,upper)
    lo=1.365+.48*heights(x,y,False)[0]-.23*smooth(.825,1,abs(u)) if upper else .447
    hi=np.maximum(.51,(1.013 if upper else .915)+g-.23*smooth(.825,1,abs(u)))
    rng=np.random.default_rng(221 if upper else 89)
    for index in range(n):
        k=(index+.5)/n
        t=fractal(x,y,k*5,2.45,465+index,3)
        curl=sin(x*3.12+1.62*y+.72*index)+.63*cos(x*5.46-1.2*index)
        start=smooth(.139,0,v)
        X=x+start*(.095*t+.086*sin(index+.87*x))
        Y=y+start*(.126*curl+.154*t+.113*cos(index*1.36))+.041
        Z=lo+.072+(hi-.111)*k+start*(.071*t+.053*curl)
        dz=.0119+.0054*abs(t) if upper else .023+.013*abs(t)
        dye=ramp(.73+.22*t+.094*curl-.252*start+.128*rng.random(),
                 (-.02,'#B9651A'),(.33,'#E5AA54'),(.56,'#F5D497'),(.84,'#FFF0C9'))
        sheet(part,'Prata • leaf %02d'%index,xyz(X,Y,Z+dz),xyz(X,Y,Z-dz),mat,dye)
    # Short patches of delamination, lifted and browned on the ridge.
    for i in range(13):
        u0=rng.uniform(-.81,.71)
        v0=rng.uniform(.16,.84)
        q,t=np.meshgrid(np.linspace(-.99,.99,23),np.linspace(0,1,7))
        U=u0+rng.uniform(.067,.175)*q
        V=v0+.04*sin(q*1.9+i)+.052*t*(1-q*q)
        X,Y=skin(U,V,upper)
        ix=np.clip(np.rint((U+1)*.5*(face.shape[1]-1)).astype(int),0,face.shape[1]-1)
        iy=np.clip(np.rint(V*(face.shape[0]-1)).astype(int),0,face.shape[0]-1)
        Z=face[iy,ix,2]-.026+.129*sin(2.23*t)*(1-q*q)
        sheet(part,'Prata • raised flake',xyz(X,Y,Z+.012),xyz(X,Y,Z-.013),
              mat,mix(c[iy,ix],tint('#FFDD9A'),.24))
    return part


def dipped(root):
    # The torn corner rests on the lip. Its far end softens and bows in.
    pivot=F.root('Prata • on rim',root,HINGE,np.arctan2(DIRECTION[1],DIRECTION[0]))
    mat=bread_material()
    u,v=np.meshgrid(np.linspace(-1,1,47),np.linspace(0,1,85))
    # Across the sheet is -Y in this frame. The second axis runs along X.
    x=-2.87+6.02*v+.17*fractal(u*2,v*3,0,3,177)
    y=-(1.98-1.41*v+.19*cos(v*11))*u
    z=-.019-.136*x*x+.082*sin(4*y+1.3*x)+.029*sin(11*x+5*y)
    z+=.176*u*u
    z-=.78*smooth(-.3,-2.65,x)
    z+=.128*smooth(1.48,2.94,x)
    lifted,c=toast(x,y,False)
    top=z+.495+.36*lifted
    mask=smooth(1.956+.13*lifted,2.76,x)
    amber=mix(c,tint('#C55209'),.83*mask)
    pale=mix(tint('#FADB99'),tint('#DD7214'),.9*mask)
    sheet(pivot,'Prata • corner crust',xyz(x,y,top),xyz(x,y,top-.086),mat,amber,pale)
    for i in range(10):
        k=i/10
        t=fractal(x,y,2*k,3,677+i,3)
        h=z+(top-.061-z)*k+.055*t
        Y=y*(1+.046*sin(i+x*4))+.07*t
        X=x+.113*t
        layer=mix(pale,amber,.17+.25*abs(t))
        sheet(pivot,'Prata • dipping fold',xyz(X,Y,h+.028),xyz(X,Y,h-.024),mat,layer)
    # Glaze the wet tip unevenly. A few islands of crisp flour remain.
    soak=F.mottled(F.finish('Prata • soaked in gravy','#C35709',.203,.51,.13,.196,12,
                            coat_rough=.097),[(.28,'#913007'),(.55,'#D66309'),(.74,'#EB9322')],4)
    keep=slice(-19,None)
    f=top[keep]+.036*(.3+sin(7*y[keep]+x[keep]))
    sheet(pivot,'Prata • absorbed curry',xyz(x[keep],y[keep],f),
          xyz(x[keep],y[keep],f-.06),soak,amber[keep])
    # The dry heel stays planted on the stack. Only the part past the
    # steel lip becomes flexible as the sauce soaks through the layers.
    for i,o in enumerate(pivot.children):
        G.moving(o,'dip'+str(i))
        p=np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',p.ravel())
        o.shape_key_add(name='Basis')
        key=o.shape_key_add(name='Soak')
        bend=smooth(.71,3.23,p[:,0])
        p[:,2]-=.537*bend
        p[:,0]-=.183*bend
        key.data.foreach_set('co',p.ravel())


def curry(root,rng):
    bowl=F.root('Fish curry • katori',root,BOWL)
    steel=F.finish('Katori • stainless steel','#DFE5E6',.213,.22,metal=.979)
    profile=[(0,.15),(1.76,.15),(1.98,.02),(2.12,0),(2.29,.042),
             (2.517,.21),(2.82,.51),(3.156,1.16),(3.513,2.29),
             (3.681,3.03),(3.77,3.174),(3.824,3.212),(3.838,3.269),
             (3.79,3.305),(3.67,3.296),(3.61,3.24),(3.567,3.11),
             (3.414,2.34),(3.055,1.19),(2.76,.6),(2.388,.282),(0,.249)]
    F.place(K.lathe(profile,steel,150,name='Katori • pressed steel',sm=72),bowl)
    F.ring(bowl,'Katori • returned edge',3.783,3.247,.073,steel,146)
    broth=G.paint(F.finish('Fish curry • tamarind and chilli','#B5450A',.222,.47,.273,.118,17,
                           coat_rough=.098,scatter=.079))
    a=np.arange(158)*TAU/158
    z=np.array([.286,.33,.68,1.24,2.31,LEVEL+.059])[:,None]
    r=np.array([.03,2.364,2.76,3.031,3.415,3.505])[:,None]
    base=xyz(r*cos(a),r*sin(a),z)
    r=np.linspace(3.49,.013,79)[:,None]
    x,y=r*cos(a),r*sin(a)
    n=fractal(x,y,0,2.3,144)
    grain=fractal(x,y,0,12,794,3)
    z=LEVEL+.061*exp((r-3.5)/.053)+.014*n+.012*grain
    c=ramp(.457+.242*n+.179*grain-.19*smooth(3.25,3.5,r),(.034,'#6E1A03'),
           (.22,'#9D2B03'),(.46,'#C84E05'),(.67,'#DE7111'),(.89,'#F6AA2F'))
    top=xyz(x,y,z)
    v=np.concatenate([base,top])
    liquid=G.moving(G.tube(bowl,'Fish curry • surface',v,broth,
                          np.concatenate([np.broadcast_to(tint('#9B3107'),base.shape),c])),'ripple')
    # One shallow pulse propagates as the bread sinks. Pin it at the steel.
    liquid.shape_key_add(name='Basis')
    dist=np.hypot(x+1.08,y-1.42)
    for i,centre in enumerate([.74,1.73,2.85]):
        key=liquid.shape_key_add(name='Wave %d'%i)
        q=v.copy()
        q[len(base):,:,2]+=.066*exp(-((dist-centre)/.52)**2)*cos(6.9*(dist-centre))*smooth(3.44,2.94,r)
        key.data.foreach_set('co',q.astype('f').ravel())
    oil=F.mottled(F.finish('Fish curry • red oil','#BA3405',.124,.63,.065,
                           coat_rough=.063,trans=.247,ior=1.441),
                  [(.21,'#942204'),(.45,'#BF3805'),(.74,'#EE7107')],3.01)
    # Islands of oil and the meniscus at the bowl, interrupted by spices.
    n=329
    a=rng.uniform(0,TAU,n)
    r=3.38*sqrt(rng.random(n))
    s=np.minimum(.021+.28*rng.random(n)**5,3.484-r)
    h=LEVEL+.009+.007*sin(a*5)
    F.ellipses('Fish curry • slicks',bowl,oil,xyz(r*cos(a),r*sin(a),h),
               xyz(s,.796*s,.014+.031*s),n=10,rings=4)
    F.ring(bowl,'Fish curry • chilli oil at rim',3.434,LEVEL+.013,.044,oil)
    seeds=F.finish('Fish curry • mustard','#431E0B',.317,.39)
    n=87
    a=rng.uniform(0,TAU,n)
    r=3.39*sqrt(rng.random(n))
    s=rng.uniform(.018,.049,n)
    F.ellipses('Fish curry • tempering',bowl,seeds,xyz(r*cos(a),r*sin(a),LEVEL+.004),
               xyz(s,s,.73*s),n=7,rings=4)
    leaf=F.mottled(F.finish('Fish curry • curry leaves','#4A5311',.253,.46,.134,.143,11),
                   [(.17,'#242908'),(.53,'#474F0F'),(.81,'#77821B')],4.5)
    for x,y,angle,scale in [(1.18,-1.47,-.46,.89),(-1.79,-1.52,1.45,.52),(.94,2.01,.46,.68)]:
        u,v=np.meshgrid(np.linspace(-.99,.99,13),np.linspace(-.99,.99,35))
        X=u*.46*(1-v*v)*scale
        Y=1.39*v*scale
        Z=.053+.069*abs(u)+.051*sin(6*v+.64*u)-.093*v*v
        p=xyz(X,Y,Z)
        col=np.broadcast_to(tint('#5A5B16'),p.shape)
        o=sheet(bowl,'Fish curry • floating leaf',p,p-[0,0,.019],leaf,col)
        o.location=(x,y,LEVEL)
        o.rotation_euler.z=angle
    # A flaked piece of fish just breaking the surface, stained by turmeric.
    fish=F.mottled(F.finish('Fish curry • fish','#DB8D34',.314,.39,.219,.413,22),
                   [(.19,'#A74108'),(.52,'#D58428'),(.82,'#F5CA74')],5,(2.4,.75,1.62))
    for j in range(6):
        o=K.blob(seed=278+j,rough=.142,sub=3,squash=(.203,.656-.026*j,.402),
                 m=fish,name='Fish curry • flaked fish')
        F.place(o,bowl,(1.27+.202*j,.48+.089*j,LEVEL-.237+.033*sin(j)),.461)
        o.rotation_euler.y=.485


def build():
    root=G.root('Prata • two plain with fish curry')
    rng=np.random.default_rng(914)
    plate(root)
    folded(root,False)
    folded(root,True)
    curry(root,rng)
    dipped(root)
    n=130
    a=rng.uniform(-2.79,-1.24,n)
    r=rng.uniform(5.74,9.54,n)
    s=.031+rng.random(n)**3*.173
    col=ramp(rng.random(n),(0,'#AC5819'),(.51,'#DE8D2F'),(1,'#FFDE9A'))
    G.shavings(root,'Prata • loose crisp flakes',xyz(r*cos(a),r*sin(a),.446+.55*s),
               xyz(1.355*s,.52*s,.34*s),bread_material(),rng,col)
    move(root,0)
    return G.finish(root)


def move(root,t):
    f=float(t)*14
    bend=float(.99*smooth(2,13,f)-.103*smooth(13,21,f))
    for tip in root.children_recursive:
        if tip.get('piece_part','').startswith('dip'):
            tip.data.shape_keys.key_blocks['Soak'].value=bend
    keys=F.part(root,'ripple').data.shape_keys.key_blocks
    for i,centre in enumerate((9,15,21)):
        keys[i+1].value=float(exp(-((f-centre)/3.81)**2))
