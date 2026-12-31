"""The breakfast-table set shared by A1 and J. All changes stay in these two
scenes, after loading the kitchen's close-up assets from their blend files."""
import math
import bpy
import numpy as np
from mathutils import Vector
import kit as K


class Surface:
    """Connect an object-space finish to an existing material, keeping its art."""
    def __init__(self,m):
        tree=m.node_tree
        self.nodes,self.links=tree.nodes,tree.links
        self.new,self.wire=tree.nodes.new,tree.links.new
        self.bs=self.nodes['Principled BSDF'].inputs
        self.xyz=self.new('ShaderNodeTexCoord').outputs['Object']

    def feed(self,socket,value):
        if hasattr(value,'links'):
            self.wire(value,socket)
        else:
            for link in list(socket.links):
                self.links.remove(link)
            socket.default_value=value

    def noise(self,frequency,detail=2.,coords=None):
        n=self.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value=frequency
        n.inputs['Detail'].default_value=detail
        self.wire(self.xyz if coords is None else coords,n.inputs[0])
        return n.outputs[0]

    def op(self,kind,*args):
        n=self.new('ShaderNodeMath')
        n.operation=kind
        for i,value in enumerate(args):
            self.feed(n.inputs[i],value)
        return n.outputs[0]

    def ramp(self,value,a,b,lo,hi):
        r=self.new('ShaderNodeMapRange')
        self.wire(value,r.inputs[0])
        for i,v in enumerate((a,b,lo,hi)):
            r.inputs[1+i].default_value=v
        return r.outputs[0]

    def mix(self,amount,left,right):
        m=self.new('ShaderNodeMixRGB')
        for socket,value in zip(m.inputs,(amount,left,right)):
            self.feed(socket,value)
        return m.outputs[0]

    def thin(self,rgb,amount):
        n=self.new('ShaderNodeVectorMath')
        n.operation='SCALE'
        self.feed(n.inputs[0],rgb)
        self.feed(n.inputs['Scale'],amount)
        return n.outputs[0]

    def tooth(self,height,amplitude,under=None):
        n=self.new('ShaderNodeBump')
        n.inputs['Strength'].default_value=.48
        n.inputs['Distance'].default_value=amplitude
        self.wire(height,n.inputs['Height'])
        if under is not None:
            self.wire(under,n.inputs['Normal'])
        return n.outputs[0]

    def colour(self,face,bounce):
        # Satin pigment stays saturated in the photograph. Limit the yellow
        # and scarlet bleeding across the porcelain on later bounces.
        d=self.new('ShaderNodeLightPath').outputs['Is Diffuse Ray']
        self.wire(self.mix(d,face,K.rgba(bounce)),self.bs['Base Color'])


def formica(m):
    """Yellow laminate. Tiny stippling under polished patches and fine scuffs."""
    s=Surface(m)
    bs=s.bs
    s.feed(bs['Emission Strength'],0.)
    s.feed(bs['Specular IOR Level'],.37)
    s.feed(bs['Coat Weight'],.32)
    s.feed(bs['Coat Roughness'],.244)
    tooth=s.noise(10.,2.4)
    cloud=s.noise(.55,4)
    marks=[]
    for angle in (.42,-.61):
        v=s.new('ShaderNodeMapping')
        v.inputs['Rotation'].default_value=(0,0,angle)
        s.wire(s.xyz,v.inputs[0])
        # Rotate first, then stretch the grain along a local scratch.
        v.vector_type='TEXTURE'
        v.inputs['Scale'].default_value=(1.7,.067,1.)
        marks.append(s.ramp(s.noise(1.,1.,v.outputs[0]),.68,.79,0.,1.))
    scuff=s.op('MAXIMUM',*marks)
    glaze=s.op('ADD',s.ramp(cloud,.21,.79,.34,.5),s.op('MULTIPLY',scuff,.23))
    s.feed(bs['Roughness'],glaze)
    normal=s.tooth(s.op('SUBTRACT',tooth,s.op('MULTIPLY',scuff,.19)),.008)
    s.feed(bs['Normal'],normal)
    s.feed(bs['Coat Normal'],normal)
    shade=s.op('ADD',s.ramp(tooth,.19,.81,.88,1.08),s.ramp(cloud,.2,.8,-.02,.031))
    face=s.thin(K.lin('#FFC426'),shade)
    s.colour(s.mix(s.op('MULTIPLY',scuff,.11),face,K.rgba('#FAE9B5')),'#B69A67')


def litho(m,top=False):
    """Uncoated fibres showing through the high spots of the varnished wrap."""
    import carton
    s=Surface(m)
    bs=s.bs
    grain=s.noise(9.5,2.4)
    board=s.noise(.72,2.)
    normal=s.tooth(board,.042)
    s.feed(bs['Normal'],s.tooth(grain,.008,normal))
    s.feed(bs['Coat Normal'],s.tooth(grain,.0045,normal))
    s.feed(bs['Roughness'],s.ramp(grain,.23,.77,.38,.51))
    s.feed(bs['Specular IOR Level'],.32)
    s.feed(bs['Coat Weight'],.32)
    s.feed(bs['Coat Roughness'],s.ramp(board,.22,.78,.19,.31))
    art=bs['Base Color'].links[0].from_socket
    ink=s.thin(art,s.ramp(grain,.18,.82,.885,1.041))
    pos=s.new('ShaderNodeSeparateXYZ')
    s.wire(s.xyz,pos.inputs[0])
    x,y,z=pos.outputs
    def edge(u,r):
        return s.op('SUBTRACT',r,s.op('ABSOLUTE',u))
    dx,dy=edge(x,carton.OW/2),edge(y,carton.OD/2)
    if top:
        dist=s.op('MINIMUM',dx,dy)
    else:
        height=carton.SHOULDER if m.name=='carton-tray' else carton.LID_H
        dist=s.op('MINIMUM',s.op('MAXIMUM',dx,dy),s.op('MINIMUM',z,edge(z,height)))
    # Fine exposed paper on the fold. A ragged edge, never a white outline.
    wear=s.op('MULTIPLY',s.ramp(dist,.008,.14,1.,0.),s.ramp(grain,.42,.71,0.,.68))
    face=s.mix(wear,ink,K.rgba('#E7D4AE'))
    if top:
        s.feed(bs['Base Color'],face)
    else:
        # Slightly brighter ink on the shaded side. Keep the whites of
        # the side label under the same varnish and preserve all its art.
        s.colour(s.thin(face,1.19),'#82403B')


def packaging(base,lid):
    import carton
    # The bright red outer paper stops a fraction before the shoulder.
    # The liner extends up behind it so the box still shuts light-tight.
    for v in base.data.vertices:
        if carton.SHOULDER-.06 < v.co.z <= carton.SHOULDER+.001:
            v.co.z-=.064
    # The paper turns around the board on a radius. Spread the existing
    # twelve-segment corner arcs without changing the print or box extents.
    for box in (base,lid):
        for v in box.data.vertices:
            x,y=v.co.xy
            dx=abs(x)-(carton.OW*.5-.12)
            dy=abs(y)-(carton.OD*.5-.12)
            r=math.hypot(dx,dy)
            if min(dx,dy)<-1.e-4 or r<.002:
                continue
            v.co.x-=math.copysign(.108*(1.-dx/r),x)
            v.co.y-=math.copysign(.108*(1.-dy/r),y)
        box.data.update()
    litho(bpy.data.materials['carton-tray'])
    for m in lid.data.materials:
        if m.name.startswith(('carton-long','carton-short','carton-top')):
            litho(m,m.name.startswith('carton-top'))


def bowl_glaze(m,rough,clear,shine):
    bs=m.node_tree.nodes['Principled BSDF'].inputs
    for name,value in [('Roughness',rough),('Coat Weight',clear),('Coat Roughness',shine)]:
        for link in list(bs[name].links):
            m.node_tree.links.remove(link)
        bs[name].default_value=value


def meal():
    """Glaze, wet food and stainless steel in the wide shot."""
    for m in bpy.data.materials:
        name=m.name
        # The imported food uses finish(..., ao=0). Keep the natural
        # interreflection and never tint occluded grain or cut faces.
        if name.startswith(('Porcelain •','Peony •','Saucer •','Melamine • celadon')):
            bowl_glaze(m,.246,.68,.096)
            if name.startswith('Porcelain • rice'):
                bs=m.node_tree.nodes['Principled BSDF'].inputs
                bs['Subsurface Weight'].default_value=.025
                next(n for n in m.node_tree.nodes if n.type=='RGB').outputs[0].default_value=K.rgba('#FDF8EE')
        elif name.startswith('Teaspoon •'):
            bowl_glaze(m,.124,.03,.15)
        elif name.startswith('Kopi • Nanyang'):
            bowl_glaze(m,.181,.21,.158)
            s=Surface(m)
            s.feed(s.bs['Subsurface Weight'],.025)
            s.feed(s.bs['IOR'],1.354)
            s.feed(s.bs['Base Color'],s.thin(s.bs['Base Color'].links[0].from_socket,.54))
            # The coffee has a faint ripple. Break up the long reflected edge.
            surface=s.tooth(s.noise(1.45,2.),.024)
            s.feed(s.bs['Normal'],surface)
            s.feed(s.bs['Coat Normal'],surface)
        elif name.startswith(('Cucumber • cool','Cucumber • seed','Cucumber • skin')):
            s=Surface(m)
            bowl_glaze(m,.138,.96,.064)
            skin=name.startswith('Cucumber • skin')
            s.feed(s.bs['Transmission Weight'],.061 if skin else .319)
            s.feed(s.bs['Subsurface Weight'],.28 if skin else .7)
            s.feed(s.bs['Subsurface Scale'],.092 if skin else .186)
            water=s.tooth(s.noise(4.32),.036)
            s.feed(s.bs['Coat Normal'],water)
            oil_film(m,.52,92.,water)
        elif name.startswith('Egg • golden'):
            bowl_glaze(m,.175,.72,.084)
        elif name.startswith(('Egg • just','Egg • loose','Egg • thick')):
            bowl_glaze(m,.196,.55,.105)
            if name.startswith('Egg • just'):
                bs=m.node_tree.nodes['Principled BSDF'].inputs
                bs['Transmission Weight'].default_value=.15
                bs['Subsurface Scale'].default_value=.126
        elif name.startswith('Butter • cold'):
            bowl_glaze(m,.32,.28,.131)
            s=Surface(m)
            s.feed(s.bs['Subsurface Weight'],.51)
            s.feed(s.bs['Subsurface Scale'],.12)
            s.feed(s.bs['Base Color'],s.mix(s.noise(1.67),K.rgba('#FFF4B4'),K.rgba('#FFCE55')))
        elif name.startswith('Toast • charcoal'):
            # Patchy heat and fine broken edges on the grill marks.
            ramp=next(n for n in m.node_tree.nodes if n.type=='VALTORGB')
            s=Surface(m)
            warmth=s.ramp(s.noise(.49),.21,.79,-.049,.062)
            # Weaken and interrupt the parallel grill marks where the slice
            # curled away from the iron. Preserve the baked pores underneath.
            shade=ramp.inputs[0].links[0].from_node
            if shade.type=='MATH' and shade.operation=='SUBTRACT':
                amount=s.ramp(s.noise(1.18,2.),.28,.72,.08,.9)
                s.wire(s.op('MULTIPLY',amount,shade.inputs[1].links[0].from_socket),shade.inputs[1])
            s.wire(s.op('ADD',warmth,ramp.inputs[0].links[0].from_socket),ramp.inputs[0])
        elif name.startswith('Rice • chicken fat'):
            starch(m)
        elif name.startswith('Rice • steamed centre'):
            s=Surface(m)
            s.feed(s.bs['Base Color'],K.rgba('#FFF9F0'))
            s.feed(s.bs['Emission Strength'],0.)
            s.nodes['Principled BSDF'].subsurface_method='RANDOM_WALK'
            s.feed(s.bs['Subsurface Weight'],1.)
            s.feed(s.bs['Transmission Weight'],.09)
            s.feed(s.bs['Subsurface Scale'],.22)
        elif name.startswith(('Chicken • poached skin','Chicken • white meat','Chicken • aspic')):
            s=Surface(m)
            bs=s.bs
            # The outer strip of a slice still has its golden skin. Across the
            # blade face pale strands run down the cut into the clear jelly.
            top=name.startswith('Chicken • poached')
            jelly=name.startswith('Chicken • aspic')
            fibre=s.new('ShaderNodeVectorMath')
            fibre.operation='MULTIPLY'
            s.wire(s.xyz,fibre.inputs[0])
            fibre.inputs[1].default_value=(1.,.203,.114) if top else (.129,.34,1.)
            fibrils=s.new('ShaderNodeVectorMath')
            fibrils.operation='ADD'
            s.wire(fibre.outputs[0],fibrils.inputs[0])
            s.wire(s.op('MULTIPLY',s.noise(1.34),.224),fibrils.inputs[1])
            strands=s.noise(11.3,2.9,fibrils.outputs[0])
            strands.node.inputs['Distortion'].default_value=.53
            tint=s.ramp(strands,.27,.61,0.,1.)
            meat=s.mix(tint,K.rgba('#F1DDBF'),K.rgba('#FFF6E0'))
            edge=s.new('ShaderNodeAttribute')
            edge.attribute_name='skin_edge'
            skin=s.ramp(edge.outputs['Fac'],.59,.82,0.,1.)
            film=s.mix(s.noise(2.),K.rgba('#F5D27C'),K.rgba('#FFEBB4'))
            s.feed(bs['Base Color'],s.mix(skin,meat,film) if not jelly else K.rgba('#FFF1DA'))
            normal=s.tooth(strands,.020 if top else .014)
            s.feed(bs['Normal'],normal)
            s.feed(bs['Coat Normal'],normal)
            bowl_glaze(m,.188,.94,.093)
            s.feed(bs['Coat Roughness'],s.op('MULTIPLY_ADD',skin,-.037,.108))
            s.feed(bs['Transmission Weight'],.32 if jelly else s.op('MULTIPLY_ADD',skin,.089,.064))
            s.feed(bs['Subsurface Weight'],.65 if top else .76)
            s.feed(bs['Subsurface Scale'],.062 if top else .126)
            s.feed(bs['Subsurface Radius'],(1.,.84,.76))
            s.wire(s.nodes['Principled BSDF'].outputs[0],s.nodes['Material Output'].inputs['Surface'])
            if not jelly:
                oil_film(m,.438,104.,normal)
        elif name.startswith('Dressing • pool'):
            # Shallow soy and clear stock. Keep the green dish visible through it.
            s=Surface(m)
            s.feed(s.bs['Base Color'],K.rgba('#C07B36'))
            s.nodes['Clear stock'].inputs[0].default_value=K.rgba('#FFE4AD')
            bowl_glaze(m,.09,1.,.054)
            gloss=s.new('ShaderNodeBsdfGlossy')
            gloss.inputs['Roughness'].default_value=.086
            s.wire(s.tooth(s.noise(.76),.076),gloss.inputs['Normal'])
            surface=s.nodes['Material Output'].inputs['Surface']
            clear=s.new('ShaderNodeMixShader')
            clear.inputs[0].default_value=.087
            s.wire(surface.links[0].from_socket,clear.inputs[1])
            s.wire(gloss.outputs[0],clear.inputs[2])
            s.wire(clear.outputs[0],surface)
            oil_film(m,.29,101.,gloss.inputs['Normal'].links[0].from_socket)

    for ob in list(bpy.context.scene.objects):
        if ob.hide_render or ob.type!='MESH':
            continue
        if ob.parent and ob.parent.name.startswith('Chicken • cut'):
            # Move the meat, skin and aspic together. Follow the original
            # cleaver lean to find the rear edge of every individual cut.
            from models.chickenrice import lean,section
            i=int(ob.parent.get('food_part')[3:])
            mesh=ob.data
            v=np.empty((len(mesh.vertices),3),dtype='f')
            mesh.vertices.foreach_get('co',v.ravel())
            x,y,z=v.T
            u=(y-lean(i)*z)/section(i)[6]
            if ob.name.startswith('Chicken • poached'):
                border=u+.096*np.sin(3.18*x+i)+.039*np.sin(12.3*x+i)
                mesh.attributes.new('skin_edge','FLOAT','POINT').data.foreach_set('value',border.astype('f'))
            h=np.clip(z*.88,0.,1.)
            y+=h*(.037*np.sin(4.22*x+i*7.3)+.013*np.cos(13*x+u+i))
            # Broad springy folds and fine, non-periodic knife marks.
            cuts=np.random.default_rng(511+i).normal(0.,.006,84)
            z+=h*(.055*np.cos(2.2*x+i*4.8)+.018*np.sin(x*6.3+i+.44*u)
                  +np.interp(x+.103*u,np.linspace(-3.7,3.7,len(cuts)),cuts))
            mesh.vertices.foreach_set('co',v.ravel())
            mesh.update()
        elif ob.name.startswith(('Cucumber • peel','Cucumber • knife face')):
            # Slightly thicker knife cut. Keep the foot seated on the dish.
            ob.scale.z*=1.21
        elif ob.name.startswith(('Cucumber • jelly','Cucumber • pale seeds','Cucumber • water drops')):
            ob.location.z+=.074
        if ob.name.startswith('Butter • slice'):
            # Let the visible cut soften and slump. The rear edge remains
            # wedged between bread and jam. The top and bottom stay seated.
            for v in ob.data.vertices:
                x,y,z=v.co
                k=max(0.,min(1.,-y+1.32))
                v.co.y-=k*(.078*math.sin(7*z)+.035*math.sin(3*x+z))
                v.co.z-=k*.089*(.5+.5*math.sin(2.8*x+.9))*(1.-min(1.,z/.5))
            ob.data.update()
        elif ob.name.startswith('Rice • jasmine') and ob.get('kernels'):
            short_grains(ob)
        elif ob.name.startswith('Rice • bowl mould'):
            ob.scale=(1.112,1.112,1.092)
        elif ob.name.startswith(('Rice • slivers','Rice • beads','Rice • jasmine')):
            ob.hide_render=True


def starch(m):
    """Cooked rice. Random walk through the centre, clearer at the tips."""
    s=Surface(m)
    bs=s.bs
    s.nodes['Principled BSDF'].subsurface_method='RANDOM_WALK'
    attr=s.new('ShaderNodeAttribute')
    attr.attribute_name='endosperm'
    xyz=s.new('ShaderNodeSeparateXYZ')
    s.wire(attr.outputs['Vector'],xyz.inputs[0])
    tip=s.op('POWER',s.op('ABSOLUTE',xyz.outputs[0]),3.)
    variation=s.new('ShaderNodeNewGeometry').outputs['Random Per Island']
    ivory=s.mix(variation,K.rgba('#FFF7EB'),K.rgba('#FFFDF7'))
    s.feed(bs['Base Color'],s.mix(tip,ivory,K.rgba('#FFFEFC')))
    s.feed(bs['IOR'],1.45)
    s.feed(bs['Subsurface Radius'],(1.,.909,.789))
    s.feed(bs['Subsurface Weight'],1.)
    s.feed(bs['Subsurface Scale'],.139)
    s.feed(bs['Transmission Weight'],s.op('MULTIPLY_ADD',tip,.185,.139))
    s.feed(bs['Emission Strength'],0.)
    bowl_glaze(m,.173,1.,.074)
    s.feed(bs['Coat IOR'],1.48)
    for channel in ('Normal','Coat Normal'):
        for link in list(bs[channel].links):
            s.links.remove(link)
    # Give the underside the warm diffuse limit of the starch on long
    # paths, before the film's fixed ray budget cuts off the bounce.
    path=s.new('ShaderNodeLightPath')
    inside=s.new('ShaderNodeBsdfDiffuse')
    inside.inputs[0].default_value=K.rgba('#FFF9EE')
    mix=s.new('ShaderNodeMixShader')
    s.wire(s.op('GREATER_THAN',path.outputs['Ray Depth'],1.),mix.inputs[0])
    # In a tight cluster of touching grains, paths that cross more than
    # one kernel lose the smooth forward component at the bounce limit.
    # Retain it as a broad lobe under the thinner outer skin.
    through=s.new('ShaderNodeBsdfTranslucent')
    through.inputs[0].default_value=K.rgba('#FFF5E4')
    scatter=s.new('ShaderNodeMixShader')
    scatter.inputs[0].default_value=.43
    s.wire(inside.outputs[0],scatter.inputs[1])
    s.wire(through.outputs[0],scatter.inputs[2])
    wrap=s.new('ShaderNodeMixShader')
    wrap.name='Forward scatter'
    wrap.inputs[0].default_value=.505
    s.wire(s.nodes['Principled BSDF'].outputs[0],wrap.inputs[1])
    s.wire(scatter.outputs[0],wrap.inputs[2])
    s.wire(wrap.outputs[0],mix.inputs[1])
    s.wire(inside.outputs[0],mix.inputs[2])
    # Approximate the forward-scattered component on direct shadow rays.
    # The two interfaces attenuate more strongly through the centre.
    clear=s.new('ShaderNodeBsdfTransparent')
    s.wire(s.mix(tip,(.903,.891,.866,1.),(.967,.949,.929,1.)),clear.inputs[0])
    clear.inputs[0].links[0].from_node.name='Attenuation'
    transmit=s.new('ShaderNodeMixShader')
    s.wire(path.outputs['Is Shadow Ray'],transmit.inputs[0])
    s.wire(mix.outputs[0],transmit.inputs[1])
    s.wire(clear.outputs[0],transmit.inputs[2])
    s.wire(transmit.outputs[0],s.nodes['Material Output'].inputs['Surface'])
    oil_film(m,.746,61.)


def short_grains(o):
    """Slightly curved ellipsoids, in settled pairs sharing a grain direction.
    Use a single indexed mesh. No chopped ends or triangular flat spots."""
    from models import jasmine
    from pathlib import Path
    cache=np.fromfile(Path(jasmine.__file__).with_suffix('.bin'),dtype='<f4').reshape(-1,10)
    rng=np.random.default_rng(224)
    rice=o.parent
    # Place whole cooked kernels beside one another at the settled sites.
    axis=cache[:,3:6]
    basis=jasmine.frames(axis,rng.uniform(0.,math.tau,len(axis)))
    flank=basis[:,:,1]*rng.uniform(.067,.085,(len(axis),1))
    points=np.vstack((cache[:,:3]*.1-flank,cache[:,:3]*.1+flank))
    axes=np.tile(axis,(2,1))+rng.normal(0.,.14,points.shape)
    points+=rng.uniform(-.078,.078,(len(points),1))*axes
    # A handful of grains fallen loose on the sloping well.
    xy=np.array([(4.54,2.27),(4.39,2.48),(4.92,2.11),(3.67,3.83),
                 (2.93,4.98),(3.04,4.72),(4.21,3.68),(2.15,4.63)])
    r=np.linalg.norm(xy+np.array(rice.location[:2]),axis=1)
    z=np.interp(r,[7.347,8.176,8.77,9.48,10.9],[.0024,.039,.105,.251,.704])
    angle=rng.uniform(0.,math.tau,len(xy))
    points=np.vstack((points,np.c_[xy,z]))
    axes=np.vstack((axes,np.c_[np.cos(angle),np.sin(angle),np.zeros_like(angle)]))
    axes/=np.linalg.norm(axes,axis=1,keepdims=True)
    n=len(points)
    rot=jasmine.frames(axes,rng.uniform(0.,math.tau,n))
    length=rng.uniform(.431,.594,(n,1,1))
    width=length/rng.uniform(5.75,7.06,(n,1,1))
    # Small bend, faint flattening where the hull opens up during cooking.
    sides=9
    a=np.arange(sides)*math.tau/sides
    u=np.linspace(-1.457,1.457,10)[None,:,None]
    x=np.sin(u)+0*a
    radius=np.cos(u)**.78*width*(1.+rng.uniform(-.074,.085,(n,1,1))*x)
    y=radius*np.cos(a)
    z=radius*np.sin(a)*rng.uniform(.92,1.,(n,1,1))+width*rng.uniform(.04,.52,(n,1,1))*(x*x-.25)
    verts=np.stack((x*.5*length,y,z),-1).reshape(n,-1,3)@rot.transpose(0,2,1)
    points[:-len(xy),2]=np.maximum(points[:-len(xy),2],-verts[:-len(xy),:,2].min(1))
    points[-len(xy):,2]-=verts[-len(xy):,:,2].min(1)+.005
    verts+=points[:,None,:]
    # Adjacent rings follow the grain axis, with a tiny round cap at each tip.
    j,i=np.mgrid[:u.size-1,:sides]
    p,q=j*sides+i,j*sides+(i+1)%sides
    ring=np.arange(sides)
    end=ring+sides*(u.size-1)
    idx=np.r_[np.stack((p,q,q+sides,p+sides),-1).ravel(),ring[::-1],end]
    loops=(idx[None,:]+(np.arange(n)*sides*u.size)[:,None]).ravel()
    counts=np.r_[np.full(i.size,4),sides,sides]
    starts=np.zeros(n*len(counts),dtype='i')
    np.cumsum(np.tile(counts,n)[:-1],out=starts[1:])
    me=bpy.data.meshes.new('Rice • whole jasmine')
    me.vertices.add(verts.size//3)
    me.vertices.foreach_set('co',verts.astype('f').ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index',loops.astype('i'))
    me.polygons.add(len(starts))
    me.polygons.foreach_set('loop_start',starts)
    me.polygons.foreach_set('use_smooth',np.ones(len(starts),dtype=bool))
    me.materials.append(o.data.materials[0])
    me.update(calc_edges=True)
    attr=np.zeros_like(verts,dtype='f')
    attr[:,:,0]=x.ravel()
    me.attributes.new('endosperm','FLOAT_VECTOR','POINT').data.foreach_set('vector',attr.ravel())
    o.data=me
    o['kernels']=n


def screen(x,y,z):
    # Horizontal axes of the first photograph, expressed in board units.
    a=math.radians(29)
    return Vector((x*math.cos(a)+y*math.sin(a),y*math.cos(a)-x*math.sin(a),z))


def casement():
    """The mullions and the darker room beside the panes in specular rays.
    The broad area light handles illumination, so none of this is sampled as
    a second light or projects a second set of shadows."""
    mats={}
    verts,faces,indices=[],[],[]
    def pane(x,y,z,w,h,grey,sloped=False):
        if grey not in mats:
            m=bpy.data.materials.new('Kopitiam • reflected room')
            m.use_nodes=True
            m.cycles.emission_sampling='NONE'
            nodes=m.node_tree.nodes
            e=nodes.new('ShaderNodeEmission')
            e.inputs[0].default_value=(.94,.978,1.,1)
            e.inputs[1].default_value=grey
            m.node_tree.links.new(e.outputs[0],nodes['Material Output'].inputs[0])
            mats[grey]=m
        i=len(verts)
        for u,v in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]:
            verts.append(screen(x+u*w,y+v*h,z+.12*v*h) if sloped else screen(x+u*w,y,z+v*h))
        faces.append((i,i+1,i+2,i+3))
        indices.append(list(mats).index(grey))
    # At the height of the coffee the mirror ray passes the far wall at
    # x=-8, z=34. Put the edge of the window on one side of the cup.
    pane(-8,73.,38,106,76,.083)
    for x in (-37.,-27.,-17.):
        for z in (23.,37.,51.):
            pane(x,72.,z,9.,12.7,2.4 if z<30 else 3.1)
    # The higher transom brushes the left edge of the varnish on opening.
    pane(-48.,72.,115.,27.,71.,5.4)
    # A high pane in the sloping transom, caught in the soft film of oil.
    pane(-33.,-12.,45.,15.,20.,6.4,sloped=True)
    # Narrow reflected dark/light bands across the spoon and the cup handle.
    pane(0,-53,23,124,46,.058)
    pane(-12,-52,22,12,38,1.63)
    pane(34,-52,22,5,38,3.3)
    o=K.mesh('Kopitiam • reflected window',verts,faces,sm=0)
    for m in mats.values():
        o.data.materials.append(m)
    for p,i in zip(o.data.polygons,indices):
        p.material_index=i
    o.visible_camera=o.visible_diffuse=o.visible_shadow=o.visible_transmission=False
    return o


def pullback(S,original,new,world,extras):
    """J starts in live water. Preserve its sky and all its original lamps
    through the duck. Let the room take over during the pull, before the
    plates enter the frame. take_end.falling owns the lamps' energy keys."""
    from fx.plop import PULL
    from film import BEAT
    tree=world.node_tree
    output=tree.nodes['World Output'].inputs['Surface']
    old=output.links[0].from_socket
    mix=tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(old,mix.inputs[1])
    tree.links.new(new,mix.inputs[2])
    tree.links.new(mix.outputs[0],output)
    scene=bpy.context.scene
    lamps={o:Vector(o.data.color) for o in scene.objects if o.type=='LIGHT'}
    for i in range(11):
        k=i/10
        k=k*k*(3-2*k)
        frame=100+PULL+i
        for light,tint in lamps.items():
            light.data.color=tint*((1-k) if light in original else k)
            light.data.keyframe_insert('color',frame=frame)
        mix.inputs[0].default_value=k
        mix.inputs[0].keyframe_insert('default_value',frame=frame)
    S.track(*extras)
    def show(t):
        j=t*BEAT
        for light in lamps:
            light.hide_render=j>=PULL+10 if light in original else j<=PULL
        for o in extras:
            o.hide_render=j<=PULL
    return show


def frond(light,root,angle,seed):
    """A few palm leaflets outside the window. Seen only by shadow rays."""
    rng=np.random.default_rng(seed)
    pts,faces=[],[]
    def local(x,y):
        a=math.radians(angle)
        return screen(x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a),0)
    for side in (-1,1):
        for i in range(9):
            along=i*1.68+rng.uniform(-.41,.41)
            length=rng.uniform(7.,11.)*(1.-i*.048)
            width=rng.uniform(.68,1.12)
            for j in range(11):
                q=j*.1
                x=along+length*q**1.22*.75
                y=.014*along**2+side*length*(q-.17*q*q)
                d=.03+width*math.sin(math.pi*q)**.7
                k=len(pts)
                pts.extend([local(x-d,y),local(x+d,y)])
                if j: faces.append((k-2,k-1,k+1,k))
    o=K.mesh('Kopitiam • outside foliage',pts,faces,sm=0)
    o.visible_camera=o.visible_diffuse=o.visible_glossy=o.visible_transmission=False
    o.location=screen(*root[:2],0)+light.location*(root[2]/light.location.z)
    return o


def install(S,paper,base,lid):
    """Build the breakfast photo. The sea plate is self-lit and unchanged."""
    from film import sun
    returning=S.cfg['n']=='J'
    if returning:
        sun('day')
    else:
        K.world()
    original={o for o in bpy.context.scene.objects if o.type=='LIGHT'}
    world=bpy.context.scene.world
    tree=world.node_tree
    sky=tree.nodes.new('ShaderNodeBackground')
    sky.inputs[0].default_value=(.798,.87,.985,1.)
    sky.inputs[1].default_value=.355
    key=K.light('SUN',screen(-12,6,11),k=2.7,size=11.5,color=(1,.94,.85))
    key.name='Kopitiam • morning sun'
    p=screen(-22,58,48)
    window=K.light('AREA',p,k=4.25*p.length_squared,size=38,size_y=37,color=(1.,.976,.935))
    window.name='Kopitiam • open window'
    window.visible_glossy=False
    # A little neutral light reflected from the wall facing the label.
    bounce=K.light('AREA',screen(4,-31,15),k=865,size=32,size_y=29,color=(1.,.947,.894))
    bounce.name='Kopitiam • wall bounce'
    bounce.visible_glossy=False
    room=casement()
    leaves=[frond(key,(-26.,46.,24.),-35,312),frond(key,(21.,-29.,30.),135,314)]
    # Light lost at the outer jamb. Keep the shadow away from the print.
    jamb=K.box((4.6,110,.1),screen(-20,26,0)+key.location*(35/key.location.z),
               r=0,rot=(0,0,math.radians(-59)),name='Kopitiam • jamb')
    jamb.visible_camera=jamb.visible_diffuse=jamb.visible_glossy=jamb.visible_transmission=False
    S.track(*leaves)
    if returning:
        show=pullback(S,original,sky.outputs[0],world,[room,jamb]+leaves)
    else:
        tree.links.new(sky.outputs[0],tree.nodes['World Output'].inputs['Surface'])
        show=None
    formica(paper.data.materials[0])
    packaging(base,lid)
    meal()

    def at(t,seconds):
        if show:
            show(t)
            seconds=min(0.,seconds+1./30.)
        for i,o in enumerate(leaves):
            o.rotation_euler.z=.037*math.sin(1.48*seconds+2.4*i)+.013*math.sin(2.71*seconds+i)
    return at


STEAM=.98      # optical depth of one sheet seen square on; J and A1 read the same number


def coffee_steam(cup):
    """Three thin sheets of steam rising from the actual coffee level, in
    the common A1/J clock. White light scattered in front of the table, so
    the veil pales the yellow instead of being lost in it. A sheet is
    denser where it turns its edge to the lens. View only, no noisy volume
    on the set."""
    from models.kayatoast import LEVEL
    from fx.food import grid
    m=bpy.data.materials.new('Kopi • rising steam')
    m.use_nodes=True
    m.cycles.emission_sampling='NONE'
    new,wire=m.node_tree.nodes.new,m.node_tree.links.new
    def op(kind,a,b):
        q=new('ShaderNodeMath')
        q.operation=kind
        for x,socket in zip((a,b),q.inputs):
            if hasattr(x,'links'): wire(x,socket)
            else: socket.default_value=x
        return q.outputs[0]
    mist=new('ShaderNodeEmission')
    mist.inputs[0].default_value=(.965,.98,1.,1.)
    mist.inputs[1].default_value=.93
    density=new('ShaderNodeAttribute')
    density.attribute_name='vapour'
    side=new('ShaderNodeVectorMath')
    side.operation='DOT_PRODUCT'
    eye=new('ShaderNodeNewGeometry').outputs
    wire(eye['Normal'],side.inputs[0])
    wire(eye['Incoming'],side.inputs[1])
    # The length of the ray inside a sheet of even thickness, and Beer's law.
    path=op('DIVIDE',1.,op('ADD',op('ABSOLUTE',side.outputs['Value'],0.),.36))
    tau=op('MULTIPLY',density.outputs['Fac'],path)
    veil=op('SUBTRACT',1.,op('EXPONENT',op('MULTIPLY',tau,-1.),0.))
    mix=new('ShaderNodeMixShader')
    wire(veil,mix.inputs[0])
    wire(new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
    wire(mist.outputs[0],mix.inputs[2])
    wire(mix.outputs[0],m.node_tree.nodes['Material Output'].inputs['Surface'])

    table=np.random.default_rng(38).random((64,64))
    def noise(u,v):
        i,j=np.floor(u).astype(int),np.floor(v).astype(int)
        a,b=u-i,v-j
        a,b=a*a*(3-2*a),b*b*(3-2*b)
        q=lambda di,dj:table[(i+di)%64,(j+dj)%64]
        return (q(0,0)*(1-a)+q(1,0)*a)*(1-b)+(q(0,1)*(1-a)+q(1,1)*a)*b
    h=np.linspace(0.,1.,132)[:,None]
    across=np.linspace(-1.,1.,45)[None,:]
    # Where it leaves the coffee, half width, height, lean, share, phase.
    sheets=((-.95,.30,.78,9.7,-.95,1.,0.),(.55,-.55,.62,8.3,-.15,.72,2.2),(1.35,.85,.46,6.7,-1.1,.5,4.1))
    fog=[]
    for _ in sheets:
        ob=grid('Kopi • wisp',cup,np.zeros((h.size,across.size,3)),m,loop=False)
        ob.visible_glossy=ob.visible_shadow=ob.visible_diffuse=ob.visible_transmission=False
        ob.data.attributes.new('vapour','FLOAT','POINT')
        fog.append(ob.data)
    def at(seconds):
        for j,(mesh,(x0,y0,width,high,lean,share,own)) in enumerate(zip(fog,sheets)):
            # Every fold and thread is carried up by the same slow draught.
            up=high*h-3.3*seconds
            loose=h**1.25
            sway=1.12*np.sin(.62*up+own)+.52*np.sin(1.31*up+1.9*own+.4*seconds)
            twist=.9*np.sin(.47*up+1.3*own)+.5*seconds
            half=width*(1.+1.35*h)*(1.+.22*h*np.sin(.83*up+2.3*own))
            fold=np.sin(2.3*across+.74*up+own)
            x=x0+.22*np.sin(.8*seconds+own)+loose*(sway+lean)+half*across*np.cos(.55*loose*np.sin(twist))
            y=y0-.55*across**2+loose*.55*np.cos(.62*up+own+.9)+half*(across*np.sin(.55*loose*np.sin(twist))+.62*loose*fold)
            z=LEVEL+.03+high*h+0*x
            mesh.vertices.foreach_set('co',np.stack((x,y,z),-1).astype('f').ravel())
            # Threads bend across the sheet as they are drawn out.
            bend=across+.34*np.sin(.71*up+1.7*own)+.21*np.sin(1.63*up+own)
            thread=noise(1.45*bend+7.3*j+20,.33*up+.7*bend+11*j+30)*.70+noise(3.3*bend+3.1*j+40,.58*up-1.1*bend+5*j+50)*.30
            thread=np.clip((thread-.22)/.52,0,1)**1.5
            rise=1.-np.exp(-(h/.24)**1.4)
            edge=np.clip(1-across**2,0,1)**1.35
            depth=STEAM*share*rise*(1.-h)**1.15*edge*(.22+.78*thread)
            mesh.attributes['vapour'].data.foreach_set('value',depth.astype('f').ravel())
            mesh.update()
    at(0.)
    return at


def oil_film(m,gain,focus,normal=None):
    """Integrate the reflected transom over the film of oil, analytically.
    The grains are only a few pixels across. A single glossy sample of the
    individual panes would blink in and out as the camera moves."""
    s=Surface(m)
    def vec(kind,*args):
        q=s.new('ShaderNodeVectorMath')
        q.operation=kind
        for i,x in enumerate(args):
            s.feed(q.inputs[i],x)
        return q.outputs['Value' if kind=='DOT_PRODUCT' else 'Vector']
    geometry=s.new('ShaderNodeNewGeometry').outputs
    pane=vec('SUBTRACT',screen(-33.,-12.,45.),geometry['Position'])
    half=vec('NORMALIZE',vec('ADD',vec('NORMALIZE',pane),geometry['Incoming']))
    facing=vec('DOT_PRODUCT',geometry['Normal'] if normal is None else normal,half)
    glint=s.op('POWER',s.op('MAXIMUM',facing,0.),focus)
    glint.node.name='Window focus'
    reflection=s.new('ShaderNodeEmission')
    reflection.inputs[0].default_value=(.94,.978,1.,1.)
    view=s.new('ShaderNodeLightPath').outputs['Is Camera Ray']
    strength=s.op('MULTIPLY',s.op('MULTIPLY',glint,view),gain)
    strength.node.name='Window reflection'
    s.wire(strength,reflection.inputs[1])
    surface=s.nodes['Material Output'].inputs['Surface']
    add=s.new('ShaderNodeAddShader')
    s.wire(surface.links[0].from_socket,add.inputs[0])
    s.wire(reflection.outputs[0],add.inputs[1])
    s.wire(add.outputs[0],surface)
    m.cycles.emission_sampling='NONE'
