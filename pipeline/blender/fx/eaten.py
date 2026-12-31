"""Take J only. All measurements are local centimetres on the original china."""
from math import sin, cos, tau
import numpy as np
import kit as K
from fx import food as F
from models.kayatoast import puddle


def find(group, prefix):
    return next(o for o in group.children_recursive if o.name.startswith(prefix))


def blend(a,b,k):
    a,b=(np.array(K.lin(x)) if isinstance(x,str) else x for x in (a,b))
    return a+(b-a)*np.clip(k,0,1)[...,None]


def film(parent,name,rows,color,density,rough=.18,loop=False):
    """Pigment and depth vary across one surface. The lower skin sits in the glaze."""
    m=F.finish(name,'#FFFFFF',rough,.38,coat_rough=.085)
    tree=m.node_tree
    bs=tree.nodes['Principled BSDF']
    attr=tree.nodes.new('ShaderNodeVertexColor')
    attr.layer_name='Residue'
    mix=tree.nodes.new('ShaderNodeMixShader')
    clear=tree.nodes.new('ShaderNodeBsdfTransparent')
    wire=tree.links.new
    wire(attr.outputs['Color'],bs.inputs['Base Color'])
    wire(attr.outputs['Alpha'],mix.inputs[0])
    wire(clear.outputs[0],mix.inputs[1])
    wire(bs.outputs[0],mix.inputs[2])
    wire(mix.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    o=F.grid(name,parent,rows,m,loop=loop)
    layer=o.data.color_attributes.new(name='Residue',type='FLOAT_COLOR',domain='POINT')
    rgba=np.empty((*density.shape,4),'f')
    rgba[...,:3]=color
    rgba[...,3]=density.clip(0,1)
    layer.data.foreach_set('color',rgba.ravel())
    return o


def cup(c,coffee):
    # A horizontal meniscus. The concave outer edge climbs the porcelain.
    F.place(K.lathe([(0,1.355),(2.45,1.43),(3.24,2.25),(3.435,3.19),
                      (3.364,3.12),(3.21,3.09),(0,3.09)],coffee,192,name='Kopi • last sip'),c)
    a,v=np.meshgrid(np.arange(384)*tau/384,np.linspace(0,1,104))
    ripple=.042*np.sin(3*a)+.034*np.sin(11*a)+.017*np.cos(41*a)
    h=6.81+ripple-4.4*v
    r=3.22+(h-2.25)*.775/4.75-.013
    runs=np.exp(-((a-2.13+.02*np.sin(17*v))/.051)**2-(v/.46)**4)
    runs+=.7*np.exp(-((a-2.33)/.031)**2-(v/.24)**4)
    haze=.105+.022*np.sin(17*a+4*v)+.019*np.cos(31*a-8*v)+.014*np.cos(79*a+17*v)
    edge=np.exp(-v*(31+12*np.sin(14*a)))
    strength=(haze+.53*edge+.31*runs)*(1-.65*v)
    r-=.014*strength
    film(c,'Brew on porcelain',np.stack((r*np.cos(a),r*np.sin(a),h),-1),
         blend('#C78046','#76360F',edge+.34*runs),strength,.32,True)
    # A thin broken print following the roll of the lip.
    a,u=np.meshgrid(np.linspace(1.82,2.37,88),np.linspace(0,1,24))
    r=4.10+.21*u
    h=np.interp(r,[4.06,4.12,4.21,4.30,4.365],[7.36,7.45,7.48,7.46,7.39])+.006
    pigment=.38*np.sin(np.pi*u)*np.sin(np.pi*(a-1.82)/.55)**2*(.77+.23*np.cos(161*a))
    film(c,'Lip trace',np.stack((r*np.cos(a),r*np.sin(a),h),-1),K.lin('#A8582B'),pigment,.36)


def residue(parent,kind,center,angle,rx,ry):
    """A shallow irregular patch with thickness lost where the china wipes clean."""
    x,y=np.meshgrid(np.linspace(-1.25,1.25,173),np.linspace(-1.42,1.42,141))
    n=(.46*np.sin(8*x+3*y)*np.cos(7*y-2*x)+.32*np.cos(19*x-7*y)*np.sin(12*y+4*x)
       +.22*np.cos(31*x+11*y)*np.cos(24*y)+.16*np.sin(55*x-40*y))
    v=y+.27*np.cos(x*3)+.095*n
    d=1-x**4-v*v+.32*n
    rim=np.exp(-((d-.09)/.095)**2)
    mask=np.clip(d*7,0,1)
    if kind=='Pandan':
        torn=d-.45-.31*x+.6*n+.19*np.sin(21*v)
        mask=np.clip(torn*6,0,1)
        thick=mask*(.42-.31*x+.29*n)
        pigment=blend('#CDB650','#71711B',thick+.18*n)
        depth=.015*mask+.106*thick
        alpha=mask*(.3+thick)
    elif kind=='Egg':
        mask*=np.clip(.85+.24*np.sin(9*x+5*y)+.21*np.cos(7*y-5*x)+.18*n,0,1)
        lines=np.sin(39*v+1.7*x)+.45*np.sin(67*v+3*x)
        soy=np.clip(.32-.93*v+.51*n+.43*np.sin(11*v+3*x),0,1)**2
        gold=blend('#FFA717','#D36B0A',.16+.69*rim+.14*lines+.21*n)
        pigment=blend(gold,'#562003',soy)
        depth=mask*(.04+.011*lines+.016*n+.025*rim+.02*soy)
        alpha=mask*(.64+.12*lines+.22*rim+.28*soy+.14*n-.17*x)
    elif kind=='Albumen':
        pigment=K.lin('#FFFAE1')
        depth=mask*(.021+.012*n)
        alpha=mask*(.43+.24*n)
    else:
        oil=kind=='Oil'
        # Pooling stock has a smoother edge and broader variation than the torn kaya.
        n=.36*np.sin(5*x+2*y)+.21*np.sin(4*y-3*x)+.17*n
        d=1-x*x-(y+.31*np.cos(3*x))**2+.47*n
        mask=np.clip(d*4,0,1)
        rim=np.exp(-((d-.14)/.13)**2)
        pigment=blend('#F2DF93' if oil else '#CA8745','#652409',(.5+.5*n+.21*rim)*(not oil))
        depth=mask*(.037+.016*n+.018*rim)
        alpha=mask*((.16+.07*n) if oil else (.58+.32*n+.16*rim))
    rows=np.stack((rx*x,ry*y,depth-.003),-1)
    o=film(parent,kind,rows,pigment,alpha,.105 if kind=='Oil' else .16)
    o.location=center
    o.rotation_euler.z=angle


def rest(spoon,xy,angle,radius,depth):
    """Seat the lowest points of bowl and handle independently on the turned plate."""
    from mathutils import Euler
    bowl,handle=(next(o for o in spoon.children if name in o.name) for name in ('bowl','handle'))
    # Sample the long span between the neck and the tip, including the
    # contact with the rolled lip between two handle control sections.
    import bpy
    deps=bpy.context.evaluated_depsgraph_get()
    vertices={}
    for obj in (bowl,handle):
        mesh=obj.evaluated_get(deps).data
        xyz=np.array([tuple(v.co) for v in mesh.vertices])
        if obj==handle:
            i,j=np.array([tuple(e.vertices) for e in mesh.edges]).T
            xyz=np.vstack([xyz]+[xyz[i]*t+xyz[j]*(1-t) for t in np.arange(.1,1,.1)])
        vertices[obj]=xyz*spoon.scale.x
    def support(obj,pitch):
        turn=Euler((pitch,0,angle)).to_matrix()
        points=vertices[obj] @ np.asarray(turn).T
        r=np.hypot(points[:,0]+xy[0],points[:,1]+xy[1])/radius
        floor=depth*np.interp(r,[.62,.69,.74,.8,.92,.975,.99,1.01],[.44,.465,.51,.61,.92,1,1,0])
        return np.max(floor-points[:,2])
    lo,hi=-.25,.18
    for _ in range(14):
        pitch=(lo+hi)/2
        if support(handle,pitch)>support(bowl,pitch):
            lo=pitch
        else:
            hi=pitch
    spoon.location=(*xy,support(bowl,pitch)+.005)
    spoon.rotation_euler=(pitch,0,angle)


def breakfast(parts):
    c,e,t = (parts[k] for k in ('cup','eggs','toast'))
    mats = {m.name.split('.')[0]:m for group in parts.values()
            for o in group.children_recursive if o.type=='MESH' for m in o.data.materials if m}
    for group in parts.values():
        for o in group.children_recursive:
            if o.name.startswith(('Toast • top','Toast • lower','Egg • ','Eggs • fluid',
                                  'Eggs • pool','Soy • streak','Pepper','Kopi • body',
                                  'Kopi • condensed','Kopi • crema','Kopi • mirror')):
                for obj in (o,*o.children_recursive):
                    obj.hide_render = True
    coffee = mats['Kopi • Nanyang roast']
    cup(c,coffee)
    spoon=find(c,'Kopi • teaspoon')
    rest(spoon,(4.26,-2.34),2.05,7.32,1.48)
    rest(F.part(e,'eggspoon'),(.54,-.63),-2.73,6.65,2.02)
    puddle(c,'Kopi • saucer drop',(-3.06,-3.76,.666),(.30,.26),.099,coffee,3)
    puddle(find(c,'Kopi • teaspoon'),'Kopi • spoon residue',(.03,-.15,.081),(.52,.8),.085,coffee,9)
    yolk,soy=mats['Egg • golden centre'],mats['Egg • thick soy']
    z=.44*2.02
    residue(e,'Albumen',(-.46,.43,z),.81,3.14,2.04)
    residue(e,'Egg',(-.49,.31,z+.002),.91,2.86,1.48)
    puddle(e,'Soy bead',(1.86,.99,z-.004),(.29,.22),.077,soy,2)
    puddle(e,'Yolk bead',(-2.99,-1.71,z-.004),(.43,.34),.11,yolk,1)
    puddle(F.part(e,'eggspoon'),'Egg • spoon trace',(.26,-.18,.088),(.38,.83),.074,yolk,5)
    rng=np.random.default_rng(57)
    for group,mat,floor,n,scale in ((e,mats['Pepper • freshly ground'],z,29,.073),
                                    (t,mats['Toast • loose crumbs'],1.36*.44,38,.186)):
        for i in range(n):
            a=rng.uniform(0,tau)
            r=rng.uniform(1.35,3.74 if group==e else 5.63)
            size=scale*(.23+rng.random()**2)
            bit=F.place(K.blob(size,mat,i,.34,2,(1,.68,.71),name='Fleck'),group,
                        (r*cos(a),r*sin(a),floor),a)
            bit.location.z-=min(v.co.z for v in bit.data.vertices)+.002
    jam=mats['Kaya • pandan and coconut']
    z=.44*1.36
    residue(t,'Pandan',(-1.05,.18,z),-.49,2.58,1.04)
    for i,(x,y) in enumerate([(-2.81,.64),(-2.32,.93),(-1.86,.53),(-.94,-.15)]):
        F.place(K.blob(.117,mats['Toast • loose crumbs'],15+i,.36,2,(1,.67,.76),
                       name='Crumb in kaya'),t,(x,y,z+.105))
    # Torn corner with a browned heel, two cut faces and an uneven bite.
    heel=F.root('Toast • heel',t,(2.29,1.07,z),-.61)
    outline=[(-1.42,.87),(-1.34,.48),(-.89,.35),(-.72,.02),(-.4,.08),
             (-.24,-.29),(.08,-.6),(.37,-.87),(.71,-.75),(.83,-1.1),(1.17,-1.24),(1.2,.94)]
    rows=[[(x*s,y*s,h+.026*sin(i*5+h)) for i,(x,y) in enumerate(outline)]
          for s,h in ((.91,.006),(1,.09),(1.02,.63),(.94,.78))]
    piece=F.grid('Toast • corner',heel,rows,mats['Toast • loose crumbs'],True)
    piece.data.materials.append(mats['Toast • chestnut crust'])
    inside=F.mottled(F.finish('Torn bread','#FFDEA1',.69,.02,.12,.45,17),
                      [(.21,'#BE772E'),(.56,'#FAD591'),(.79,'#FFF0C0')],7,grain=(.32,.038))
    piece.data.materials.append(inside)
    for face in piece.data.polygons:
        if 12<=face.index<22: face.material_index=2
        if face.index%len(outline)>=10: face.material_index=1
        face.use_smooth=False
    bevel=piece.modifiers.new('Rolled crust','BEVEL')
    bevel.width=.09
    bevel.segments=3


def lunch(root):
    from models import jasmine
    plate=find(root,'Chicken rice • plate')
    keep={plate,*plate.children_recursive}
    for o in root.children_recursive:
        o.hide_render=o not in keep
    z=1.46*.44
    for prefix,x,y,h,angle in [('Cucumber • bias cut',4.66,-.56,0,-.72),
                                ('Coriander • fan',5.46,1.39,.054,2.31)]:
        item=find(root,prefix)
        F.place(item,plate,(x,y,z+h))
        item.rotation_euler=(0,0,angle)
        for obj in (item,*item.children_recursive):
            obj.hide_render=False
        if prefix.startswith('Coriander'):
            leaf=find(item,'Coriander • scalloped')
            leaf.modifiers.new('Leaf skin','SOLIDIFY').thickness=.018
    fat=find(root,'Rice • jasmine').data.materials[0]
    xy=np.array([(6.1,1.2),(6.54,.63),(6.92,-.26),(.66,2.16),
                 (3.1,-2.75),(3.78,-2.49),(4.73,-3.63),(5.88,-2.58),
                 (2.82,3.84),(3.13,3.45),(1.21,2.41),(1.36,5.52),
                 (4.13,3.07),(3.94,2.72),(1.77,1.54),(4.58,.01)])
    a=np.array([.4,-1.17,.61,.08,-.45,.83,.16,-.89,.19,.67,-1.25,.34,1.18,1.23,.07,-.36])
    rng=np.random.default_rng(17)
    rot=jasmine.frames(np.c_[np.cos(a),np.sin(a),0*a],rng.uniform(0,tau,len(a)))
    heights=np.full(len(a),z)
    heights[-1]+=.444
    grains=jasmine.kernels(plate,fat,np.c_[xy,heights],rot,rng.uniform(.59,.74,len(a)),
                    rng.uniform(.093,.109,len(a)),np.zeros(len(a),dtype=bool),rng,True)
    grains.name='Loose grains on celadon'
    residue(plate,'Oil',(2.36,2.43,z),-.27,3.08,1.58)
    residue(plate,'Dressing',(2.34,2.28,z+.002),-.21,1.93,.74)
    soy=F.finish('Rice • last dressing','#713315',.14,.64,.05)
    for x,y,r in [(5.7,.42,.16),(5.34,.62,.08),(2.48,1.32,.115),(2.36,1.13,.06)]:
        puddle(plate,'Soy pearl',(x,y,z-.003),(r,r*.86),.064,soy,x)
