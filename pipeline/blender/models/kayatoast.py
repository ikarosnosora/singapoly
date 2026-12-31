"""Breakfast at the kopitiam. Local coordinates in centimetres, table surface at zero."""
from math import sin,cos,tau,pi,sqrt,radians
import numpy as np
import kit as K
from fx.food import (root, tag, place, finish, mottled, ring, plate, teaspoon,
                     steel, grid, ellipses)

REVIEW = dict(views=((-30,28),), close=((8,39,.2,(.5,.5,.83)),), night=False)
CUP = (-6.25,11.8,0.)
EGGS = (8.35,9.97,0.)
TOAST = (-.6,-4.3,0.)
LIP = 7.48
LEVEL = 6.99


def porcelain():
    return finish('Porcelain • rice white','#FFF7E1',.22,.54,.085,.018,18)


def stripe():
    return finish('Porcelain • green underglaze','#126657',.27,.52)


def furniture():
    table = root('Kopitiam • coffee table')
    stone = mottled(finish('Marble • clouded ivory','#E4DBCE',.32,.25,bump=.018,freq=5),
                     [(.24,'#EDE2D1'),(.45,'#F3EADA'),(.56,'#EAE5DB'),(.6,'#D6D3C9'),
                      (.616,'#C0BBB6'),(.64,'#E2DCD4'),(.82,'#F5EDE2')],.072,(1,2.7,1),detail=6,distortion=2.3)
    teak = mottled(finish('Bentwood • dark teak','#683219',.36,.25,bump=.07,freq=3),
                   [(.27,'#401D14'),(.51,'#814024'),(.73,'#472217')],.7,(2,2,.16))
    place(K.cyl(38,3.4,(0,0,-3.4),stone,.7,192,name='Marble • bullnose'),table)
    place(K.cyl(37.7,3,(0,0,-6.2),teak,.62,160,name='Teak • apron'),table)
    post = [(0,-75),(22,-75),(22,-74),(21,-73),(12,-71),(8,-68),(7,-60),(9,-57),
            (9,-55),(7,-54),(5,-30),(6,-25),(9,-23),(9,-21),(6,-19),(7,-16),
            (11,-11),(19,-8),(19,-6),(0,-6)]
    place(K.lathe(post,teak,name='Teak • pedestal'),table)
    chair = root('Bentwood • chair',table,(1,45,-31),-.21)
    place(K.cyl(18,3.4,(0,0,-3.4),teak,.9,96,name='Bentwood • seat'),chair)
    for x in (-1,1):
        for y in (-1,1):
            place(K.tube([(12*x,11*y,-2),(13*x,12*y,-20),(15*x,14*y,-42.5)],1.5,teak,name='Bentwood • leg'),chair)
    ring(chair,'Bentwood • footrest',17.8,-21,1.1,teak)
    for w,h in ((15,43),(9,32)):
        pts = [(-w,10,-1),(-w,13,23)] + [(w*sin(a),16,h-12+12*cos(a)) for a in np.linspace(-pi/2,pi/2,11)] + [(w,13,23),(w,10,-1)]
        place(K.tube(pts,1.48 if w==15 else .92,teak,name='Bentwood • continuous bow'),chair)


# The decal is laid directly on the conical portion of the porcelain.
def flowers(cup):
    red = finish('Peony • coral','#D64036',.25,.55)
    carmine = finish('Peony • petals','#A51D32',.26,.55)
    ochre = finish('Peony • saffron','#F5B744',.24,.54)
    leaf = finish('Peony • leaves','#16826A',.24,.5)
    dark = stripe()
    rng = np.random.default_rng(530)
    def on(x,z,d):
        r = 3.55 + .165*(z-2.15)+d
        return (r*sin(x/4),-r*cos(x/4),z)
    def petal(x,z,a,w,h,m,d=0,curve=0):
        rows=[]
        for t in np.linspace(.002,.998,13):
            rows.append([on(x+cos(a)*t*h-sin(a)*b,z+sin(a)*t*h+cos(a)*b,.009+d)
                         for b in (np.linspace(-1,1,6)*w*sin(t*pi)**.6*(.66+t*.52)+curve*sin(t*pi))])
        grid('Peony • brushstroke',cup,rows,m,loop=False)
    for start in (-.85, 10.9, -10.7):
        for side in (-1,1):
            for i in range(3):
                ax = .48*i+.52
                z = 3.95+.36*i
                petal(start+side*ax,z,(.2+i*.44) if side==1 else pi-(.2+i*.44),.225,1.15,leaf,.008,.1*side)
                petal(start+side*ax,z-.12,(-.95+i*.28) if side==1 else pi-(-.95+i*.28),.17,.86,dark,.012)
            petal(start,3.93,.46 if side==1 else pi-.46,.048,3.66,dark,.004,-.36*side)
            petal(start+side*2.81,5.23,1.37 if side==1 else 2.,.21,.58,red,.014)
        for size,num,col,depth in ((1.1,9,red,.022),(.67,7,carmine,.03),(.38,6,ochre,.037)):
            for t in range(num):
                a=t*tau/num+rng.uniform(-.08,.08)
                petal(start,4.18,a,size*.42,size*rng.uniform(.86,1.05),col,depth,.09)


def coffee():
    rng = np.random.default_rng(91)
    cup = tag(root('Kopi • porcelain service',xyz=CUP),'cup')
    white = porcelain()
    plate(cup,'Kopi • saucer',7.32,white,1.48,stripe())
    body = [(0,.82),(2.03,.82),(2.12,.68),(2.17,.645),(2.38,.645),(2.46,.69),
            (2.51,.94),(2.62,1.04),(2.98,1.24),(3.27,1.55),(3.46,1.88),(3.55,2.15),
            (4.35,7.0),(4.38,7.28),(4.365,7.39),(4.30,7.46),(4.21,LIP),(4.12,7.45),
            (4.06,7.36),(4.035,7.27),(3.995,7.),(3.22,2.25),(3.1,1.96),(2.88,1.71),
            (2.61,1.55),(2.29,1.42),(1.73,1.36),(0,1.36)]
    place(K.lathe(body,white,192,name='Kopi • thick porcelain wall',sm=63),cup)
    for R,Z,r in ((4.378,7.16,.074),(4.313,6.77,.032),(2.455,.78,.041)):
        ring(cup,'Kopi • green brush rim',R,Z,r,stripe())
    flowers(cup)
    pts = [(4.04,0,6.13),(4.66,0,6.69),(5.95,0,6.63),(6.48,0,5.92),
           (6.5,0,4.93),(5.93,0,3.8),(4.92,0,2.97),(3.96,0,2.64),(3.48,0,2.7)]
    place(K.tube(pts,.43,white,seg=24,name='Kopi • thumb loop'),cup)
    spoon=teaspoon(cup,'Kopi • teaspoon',steel())
    spoon.location=(-4.9,-2.5,1.054)
    spoon.rotation_euler=(-.14,-.06,-2.)
    spoon.scale=(.8,.8,.8)
    condensed = finish('Condensed milk • ivory','#F8DE9F',.15,.56,.32)
    place(K.lathe([(0,1.35),(2,1.35),(2.57,1.49),(3.08,1.94),(3.10,2.05),(2.84,1.99),(0,1.99)],
                  condensed,128,name='Kopi • condensed milk'),cup)
    kopi = mottled(finish('Kopi • Nanyang roast','#4D210E',.108,.47,.1,.024,7,coat_rough=.052),
                  [(.24,'#2D1006'),(.52,'#49220C'),(.71,'#652E13')],.47,distortion=2.2)
    body = place(K.lathe([(0,1.98),(3.17,1.98),(3.26,2.26),(4.025,LEVEL-.04),(0,LEVEL-.04)],
                          kopi,128,name='Kopi • body'),cup)
    tag(body,'brew')
    a = np.arange(144)[None,:]*tau/144
    r = np.linspace(4.03,.001,91)[:,None]
    # Winding is reversed in radius so that the surface faces the sky.
    surface = np.stack((r*np.cos(a),r*np.sin(a),LEVEL+0*a+.068*np.exp(-((r-4.02)/.065)**2)),2)
    tag(grid('Kopi • mirror',cup,surface,kopi),'coffee')
    foam = tag(root('Kopi • crema',cup,(0,0,LEVEL)),'foam')
    tawny = mottled(finish('Crema • caramel','#B57032',.29,.28,bump=.19,freq=24),
                    [(.30,'#7A3313'),(.49,'#BF783C'),(.67,'#EBB96F')],4)
    l = np.arange(260)*tau/260
    width = .21+.23*(.5+.5*np.sin(4*l+1))+.18*(.5+.5*np.cos(9*l))+.06*rng.normal(size=len(l))
    foamline = np.array([np.c_[r*np.cos(l),r*np.sin(l),z+0*l]
                         for r,z in ((4.04,.085),(3.93,.05),(4.-.74*width,.037),(4.-width,-.014))])
    tag(grid('Crema • ring',foam,foamline,tawny),'foamline')
    for j in range(2):
        bubbles = finish('Crema • microfoam' if j else 'Crema • bubbles',
                         '#FFE5AA' if j else '#753719',.18,.49,coat_rough=.048,var=.26)
        l = rng.integers(0,len(width),450)
        a = l*tau/len(width)
        r = 3.965-width[l]*rng.uniform(.08,1.33,len(l))
        size = .012+.082*rng.random(len(l))**3
        ellipses('Crema • bubbles',foam,bubbles,np.c_[r*np.cos(a),r*np.sin(a),.035+0*r],
                 np.c_[size,size,.61*size],n=8,rings=4)


def build():
    furniture()
    coffee()
    breakfast()
    eggs()
    return K.alive()


def bread_material(top):
    """Separate scales for open crumb, browned cell walls and charcoal from the bars."""
    m=finish('Toast • charcoal grill' if top else 'Toast • open crumb',
             '#BB7033' if top else '#E7B778',.74,.012,.23,.5,22,scatter=.025,spec=.27)
    tree = m.node_tree
    if tree.nodes.get('Crumb'):
        return m
    N,L=tree.nodes.new,tree.links.new
    p=tree.nodes['Principled BSDF']
    coord=N('ShaderNodeTexCoord').outputs['Object']
    def math_node(op,a,b):
        node=N('ShaderNodeMath')
        node.operation=op
        for j,v in enumerate((a,b)):
            if hasattr(v,'links'):
                L(v,node.inputs[j])
            else:
                node.inputs[j].default_value=v
        return node.outputs[0]
    def texture(scale):
        t=N('ShaderNodeTexNoise')
        L(coord,t.inputs[0])
        t.inputs['Scale'].default_value=scale
        t.inputs['Detail'].default_value=4.
        t.inputs['Roughness'].default_value=.7
        return t
    # Warped pore centres. Small dark pockets in pale ridges.
    vec=N('ShaderNodeVectorMath')
    vec.operation='SCALE'
    L(texture(6).outputs[1],vec.inputs[0])
    vec.inputs['Scale'].default_value=.16
    add=N('ShaderNodeVectorMath')
    add.operation='ADD'
    L(coord,add.inputs[0])
    L(vec.outputs[0],add.inputs[1])
    v=N('ShaderNodeTexVoronoi')
    v.name='Crumb'
    v.inputs['Scale'].default_value=6.8
    L(add.outputs[0],v.inputs[0])
    pores=math_node('MINIMUM',math_node('MULTIPLY',v.outputs[0],2.42),1.)
    mottling=math_node('ADD',math_node('MULTIPLY',texture(.83).outputs[0],.835),
                      math_node('MULTIPLY',texture(13).outputs[0],.36))
    colour=math_node('SUBTRACT',mottling,math_node('MULTIPLY',math_node('SUBTRACT',1.,pores),.325 if top else .259))
    if top:
        xyz=N('ShaderNodeSeparateXYZ')
        L(coord,xyz.inputs[0])
        along=math_node('ADD',xyz.outputs[0],math_node('MULTIPLY',xyz.outputs[1],.38))
        f=math_node('ADD',math_node('MULTIPLY',along,3.95),texture(2.6).outputs[0])
        char=math_node('POWER',math_node('MAXIMUM',math_node('SINE',f,0),0),4)
        colour=math_node('SUBTRACT',colour,math_node('MULTIPLY',char,.225))
    ramp=N('ShaderNodeValToRGB')
    e=ramp.color_ramp.elements
    e.remove(e[1])
    palette=['#250B04','#60230B','#AB4C10','#DD8328','#F5BA54','#FFE2A5'] if top else [
             '#8B4F1D','#CE8545','#E8AC65','#F3CC8B','#F9DCA8','#FFEDC8']
    for i,(x,c) in enumerate(zip([.21,.39,.5,.592,.71,.84],palette)):
        q=e.new(x) if i else e[0]
        q.position,q.color=x,K.rgba(c)
    L(colour,ramp.inputs[0])
    L(ramp.outputs[0],p.inputs['Base Color'])
    bump=N('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.69
    bump.inputs['Distance'].default_value=.040
    L(pores,bump.inputs['Height'])
    L(p.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    L(bump.outputs[0],p.inputs['Normal'])
    return m


def sandwich_layer(parent, name, side, dims, z, material, seed, bread=False):
    """A slab with a shared broken inner edge. Each of the six faces is a grid."""
    rng = np.random.default_rng(seed)
    w,d,h = dims
    nx,ny,nz = (63,65,10) if bread else (35,36,6)
    rows=[]
    # Rings with an inset bevel on either side, followed by successively smaller rings
    # over the face. Keep the grid resolution across the rough break.
    a=np.arange(nx)/nx
    b=np.arange(ny)/ny
    A=np.r_[a,1+0*b,1-a,0*b]
    B=np.r_[0*a,b,1+0*a,1-b]
    kaya='Kaya' in name
    bevel=.142 if bread else .163 if kaya else .082
    for j in range(-21,nz+22):
        e=max(0,-j,j-nz)
        k=max(.008,1-max(0,e-2)/19)
        r=bevel*(1-cos(min(e,2)*pi/4))
        x=(A-.5)*(w-2*r)*k+w*.5
        y=(B-.5)*(d-2*r)*k
        height=np.clip(j/nz,0,1)*(h-2*bevel)+bevel
        Z=height+np.sign(j-1)*bevel*sin(min(e,2)*pi/4)+np.zeros_like(x)
        t=side*x
        # Keep the saw cut common to the two breakaway pieces.
        if bread or kaya:
            join=.07*np.sin(3.8*y+.5)+.035*np.sin(9.1*y)+.021*np.sin(22*y+2.2*Z)
            t+=join*np.exp(-x*.95)
            edge=np.minimum(1,x)
            y+=edge*(.038*np.cos(3*t+seed)+.02*np.sin(t*7+seed))
            t+=.039*np.sin(4*y+seed)*edge
            Z+=.031*np.sin(1.73*t+seed-side)+.02*np.sin(2.2*y+t*.54)
        if bread:
            Z+=rng.uniform(-.023,.023,len(t))
            y+=rng.uniform(-.038,.038,len(t))*edge
            t+=rng.uniform(-.034,.034,len(t))*edge
        elif kaya:
            # Squeezed custard rolls over the front of the bread in uneven lobes.
            lip=np.exp(-2.8*(y+d*.5)**2)
            swell=.122+.076*np.sin(2.8*t+seed)+.043*np.sin(5.8*t+Z)
            y-=lip*swell
            Z+=.018*np.sin(6.2*t+y)-lip*swell*.36
        else:
            # A knife-cut pat has a straight edge with a slight curl at the tip.
            tip=np.exp(-2.4*((w-x)**2+(y+d*.5)**2))
            y+=.038*np.sin(1.6*t+seed)+.011*np.sin(5*t)+.09*tip
            Z+=.018*np.cos(2*y+t)-.13*tip
        row=np.c_[t,y,Z]
        rows.append(row if side>0 else row[::-1])
    o=grid(name,parent,rows,material,True)
    o.location.z=z
    if bread:
        o.data.materials.append(bread_material(False))
        o.data.materials.append(mottled(finish('Toast • chestnut crust','#8C370E',.68,.04,.12,.4,18),
                                        [(.24,'#441305'),(.49,'#87320A'),(.75,'#CE6517')],3.7))
        stride=len(A)
        labels=np.zeros(len(o.data.polygons),np.int32)
        rim=labels[stride*19:stride*(nz+23)].reshape(-1,stride)
        rim[:]=2
        # Toasted skin along both lips, open crumb through the cut, crust at the heel.
        cut=np.arange(-ny,nx)
        rim[3:-3,cut if side>0 else -2-cut]=1
        o.data.polygons.foreach_set('material_index',labels)
    return o


def breakfast():
    toast=tag(root('Toast • side plate',xyz=TOAST,turn=-.12),'toast')
    base=plate(toast,'Toast • porcelain',9.55,porcelain(),1.36,stripe())
    bread=bread_material(True)
    butter=finish('Butter • cold cut','#FFE481',.26,.30,.35,.055,14,scatter=.062)
    jam=mottled(finish('Kaya • pandan and coconut','#97922A',.157,.72,.23,.06,12,coat_rough=.064),
                [(.24,'#51460C'),(.49,'#80851A'),(.73,'#BAA834')],1.85,grain=(.09,.016))
    melt=finish('Butter • melted edge','#FFCD42',.12,.66,.27,.035,13,coat_rough=.055)
    rng=np.random.default_rng(139)
    # The plate itself turns 24 degrees on the table. Keep the two long cuts
    # across A1's sightline, with the lifted end over the other sandwich.
    # Heights and tilts fitted to the mesh. The lower piece sits on the
    # shallow curve of the china. The upper bridges its crust and the rim.
    a=radians(-65.6)
    for j,(x,y,z,roll,pitch,heading) in enumerate((
            (-2.46,-1.40,.82702,-1.622,1.593,20),
            ( 2.66, 1.37,2.52754,-7.588,13.2284,-2))):
        tier=root('Toast • lower' if j==0 else 'Toast • top',toast,(x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),z))
        tier.rotation_euler=(radians(roll),radians(pitch),a+radians(heading))
        tag(tier,'tier'+str(j))
        for side in (-1,1):
            half=root('Toast • left half' if side<0 else 'Toast • right half',tier,(side*.01,0,0))
            key='slice%d%+d'%(j,side)
            tag(half,key)
            seed=79+side+j*12
            sandwich_layer(half,'Toast • base',side,(4.85,5.48,.67),0,bread,seed,True)
            sandwich_layer(half,'Kaya • spread',side,(4.77,5.49,.382),.594,jam,seed+10)
            # Two thick pats, one projecting and one pulled back to show the kaya.
            proud=side==(-1,1)[j]
            front=-2.94 if proud else -2.45
            length=3.45 if proud else 3.99
            block=sandwich_layer(half,'Butter • slice',side,(length,4.64,.467),.912,butter,seed+7)
            block.location.xy=(side*.19,front+2.32)
            block.rotation_euler.z=side*(.085 if proud else -.033)
            tag(block,key+'butter')
            top=sandwich_layer(half,'Toast • crust',side,(4.84,5.12,.745),1.318,bread,seed+3,True)
            top.location.y=.69 if j else .49
            tag(top,key+'lid')
            corner=front+(.28 if proud else -.12)
            bead=place(K.blob(m=melt,rough=.066,squash=(.5,.245,.116),loc=(side*length,corner,.992),
                              sub=3,name='Butter • glistening bead'),half)
            if j:
                tag(bead,key+'melt')
            if proud:
                place(K.blob(m=melt,rough=.045,squash=(.168,.15,.203),loc=(side*(length+.18),corner-.23,.86),
                             sub=3,name='Butter • melting corner'),half)
    crumb=mottled(finish('Toast • loose crumbs','#C17527',.69,.02,.13,.35,15),
                  [(.25,'#672D0A'),(.51,'#BF6A21'),(.75,'#F7C579')],10,grain=(.28,.022))
    angles=a+rng.uniform(pi*1.38,pi*1.91,49)
    radius=rng.uniform(4.35,6.77,len(angles))
    r=.022+rng.random(len(angles))**4*.132
    scatter=ellipses('Toast • crumbs on china',toast,crumb,np.c_[radius*np.cos(angles),radius*np.sin(angles),base+r*.58],
                     np.c_[r,r*.62,r*.68],n=6,rings=4,power=.68)
    # Each fleck is chipped differently, including the larger crumbs in focus.
    v=np.empty(len(scatter.data.vertices)*3,dtype='f')
    scatter.data.vertices.foreach_get('co',v)
    chips=v.reshape(len(r),-1,3)
    chips+=rng.uniform(-.31,.31,chips.shape)*r[:,None,None]
    floor=np.interp(radius,9.55*np.array([.62,.69,.74]),1.36*np.array([.44,.465,.51]))
    chips[:,:,2]+=(floor-chips[:,:,2].min(axis=1))[:,None]
    scatter.data.vertices.foreach_set('co',v)
    scatter.data.update()
    # In a still all five flecks sit on the flat centre of the plate.
    # The shot takes control of them as it separates the two pieces.
    for j,(x,y) in enumerate(((.71,-4.75),(-1.74,-4.41),(-.35,-5.35),(.46,-5.31),(1.47,-4.24))):
        r=.172 if j==0 else rng.uniform(.045,.095)
        bit=place(K.blob(m=crumb,sub=2,rough=.28,rad=r,squash=(1,.85,.72),seed=j,
                         loc=(x,y,0),name='Toast • fleck'),toast)
        bit.location.z=base-min(v.co.z for v in bit.data.vertices)-.004
        tag(bit,'crumb'+str(j))


def puddle(parent, name, origin, radii, depth, m, seed, noise=.11, profile=.7):
    a=np.arange(144)*tau/144
    u=np.linspace(1.,.001,44)[:,None]
    ripple=.41*np.sin(3*a+seed)+.34*np.sin(5*a-.41*seed)+.18*np.cos(9*a+seed)+.15*np.sin(13*a+seed*2)
    r=u*(1.+noise*ripple)
    x,y=radii[0]*r*np.cos(a),radii[1]*r*np.sin(a)
    z=depth*(1-u**2)**profile*(1+noise*np.sin(x*4+y)*np.cos(y*3.5+seed)*.38)
    rows=np.stack((x,y,z),-1)
    rows=np.concatenate((rows[0:1]-[0,0,.12],rows),axis=0)
    return place(grid(name,parent,rows,m,True),parent,origin)


YOLK=(-1.32,-.48,1.378)


def eggs():
    egg=tag(root('Half-boiled eggs • saucer',xyz=EGGS,turn=.1),'eggs')
    white=porcelain()
    rim=finish('Saucer • cobalt','#1C4866',.24,.64)
    plate(egg,'Eggs • shallow dish',6.65,white,2.02,rim)
    alb=mottled(finish('Egg • just set white','#FFFBEE',.215,.39,.46,.036,9,scatter=.095,trans=.06),
                [(.24,'#DFC8A0'),(.41,'#F4EAD3'),(.58,'#FFF8E7'),(.77,'#FFFFFF')],1.9)
    jelly=finish('Egg • loose white','#F8F0D7',.132,.38,.3,.056,6,scatter=.087,trans=.19,ior=1.35)
    soy=mottled(finish('Egg • thick soy','#421504',.135,.46,.14,.015,6,coat_rough=.061),
                [(.28,'#260E08'),(.47,'#371306'),(.68,'#642306')],.95,distortion=.65)
    yolk=mottled(finish('Egg • golden centre','#FF960B',.145,.5,.43,.026,11,scatter=.093,coat_rough=.066),
                 [(.22,'#E56800'),(.46,'#FF8D04'),(.63,'#FFAB13'),(.82,'#FFBD37')],.54)
    puddle(egg,'Eggs • fluid albumen',(0,0,1.16),(5.46,5.22),.16,jelly,17,.066)
    puddle(egg,'Eggs • pool of soy',(.85,-1.38,1.248),(3.36,2.98),.139,soy,2,.27)
    for i,(x,y,z) in enumerate([YOLK,(1.52,1.28,1.373)]):
        white_part=puddle(egg,'Egg • trembling skirt',(x,y,1.235),(3.43,3.16),.301,alb,i*9+5,.149,.44)
        tag(white_part,'white'+str(i))
        crown=puddle(egg,'Egg • yolk',(x,y,z),(1.74,1.64),1.08,yolk,9+i,.039,.54)
        tag(crown,'yolk'+str(i))
    rng=np.random.default_rng(503)
    for x,y,rx,ry,a in [(-1.48,-3.22,.69,.194,.24),(1.84,-1.42,.88,.234,-.72),
                         (3.52,.94,.62,.18,.11),(-2.16,1.81,.74,.187,.48)]:
        drop=puddle(egg,'Soy • streak',(x,y,1.422),(rx,ry),.11,soy,rx*9,.17)
        drop.rotation_euler.z=a
    pepper=finish('Pepper • freshly ground','#775237',.61,.02,var=.66)
    P,D=[],[]
    for _ in range(210):
        x,y=rng.normal([.24,.07],[1.82,1.5])
        if x*x+y*y>3.81**2:
            continue
        d=min(((x-X)/1.74)**2+((y-Y)/1.64)**2 for X,Y,_ in (YOLK,(1.52,1.28,1.37)))
        if d<1.04 or d>2.58 or (x<-1. and y<-.72):
            continue
        z=1.235+.301*max(0,1-d/3.68)**.44
        r=rng.uniform(.012,.044)
        P.append((x,y,z+.012))
        D.append((r*1.31,r,r*.44))
    ellipses('Pepper • flecks',egg,pepper,P,D,n=5,rings=3,power=.71)
    spoon=tag(teaspoon(egg,'Eggs • spoon',steel()),'eggspoon')
    spoon.rotation_euler=(.19,.04,-.81)
    spoon.location=(3.48,-1.84,1.315)
    spoon.scale=(.84,)*3
