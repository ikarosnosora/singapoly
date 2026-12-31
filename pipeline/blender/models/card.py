"""Two-sided die cut. 1 model unit = 1 cm. Only print separations live here.

A press shares the materials, die and bend shapes across an edition. Each card
gets its own shape weights. The camera-facing print is 18% neutral stock.
"""
from pathlib import Path
from math import pi, sin, cos
import bpy
import numpy as np
from kit import link, rgba

W, H, CORE, R = 6.3, 8.8, .030, .30
PAPER = .18
TEX = Path(__file__).resolve().parents[1] / 'tex' / 'cards'


class Ink:
    def __init__(self, name):
        self.material = m = bpy.data.materials.new(name)
        m.use_nodes = True
        self.tree = m.node_tree
        self.bsdf = self.tree.nodes['Principled BSDF'].inputs
        self.uv = self.node('ShaderNodeUVMap').outputs[0]

    def wire(self, sock, value):
        if isinstance(value,bpy.types.NodeSocket):
            self.tree.links.new(value,sock)
        else:
            sock.default_value = value

    def node(self, kind, *args, **kw):
        n = self.tree.nodes.new(kind)
        for k,v in kw.items():
            setattr(n,k,v)
        for i,x in enumerate(args):
            self.wire(n.inputs[i],x)
        return n

    def noise(self, scale):
        n = self.node('ShaderNodeTexNoise',self.uv)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 1.4
        return n.outputs[0]

    def op(self, op, *args):
        return self.node('ShaderNodeMath',*args,operation=op).outputs[0]

    def mul(self,a,b): return self.op('MULTIPLY',a,b)
    def add(self,a,b): return self.op('ADD',a,b)
    def mix(self,t,a,b): return self.node('ShaderNodeMixRGB',t,a,b).outputs[0]
    def set(self,**values):
        for k,v in values.items():
            self.wire(self.bsdf[k.replace('_',' ')],v)

    def print(self, name):
        im = bpy.data.images.load(str(TEX / (name + '.png')),check_existing=True)
        if name.endswith('foil'):
            im.colorspace_settings.name = 'Non-Color'
        return self.node('ShaderNodeTexImage',self.uv,image=im,extension='EXTEND').outputs[0]

    def aov(self,name,v):
        a = bpy.context.view_layer.aovs.add()
        a.name = name
        n = self.node('ShaderNodeOutputAOV',aov_name=name)
        self.wire(n.inputs['Color'],v)

    def surface(self,deck,slots):
        front = slots > 0
        race = deck == 'race'
        uv = self.node('ShaderNodeSeparateXYZ',self.uv).outputs
        # The moving-picture cards have no printed race frame. Only a fine
        # rolled gilt line inside the cut, disappearing into the rain cut.
        if front and not race:
            def inset(u,mm):
                return self.mul(mm,self.op('MINIMUM',u,self.op('SUBTRACT',1,u)))
            def squared(u,mm):
                q = self.op('MAXIMUM',0,self.op('SUBTRACT',3,inset(u,mm)))
                return self.mul(q,q)
            d = self.op('SUBTRACT',3,self.op('SQRT',self.add(squared(uv[0],63),squared(uv[1],88))))
            foil = self.op('LESS_THAN',self.op('ABSOLUTE',self.add(d,-.71)),.085)
        else:
            foil = self.print('front-foil' if front else 'back-'+deck+'-foil')
        grain = self.noise(420)
        stamp = self.op('MINIMUM',1.,self.mul(1.28,foil))
        hot = self.op('GREATER_THAN',foil,.66)
        # Alternating grating patches vary by a few nm. The broad spectral
        # bands move under rotation, with no animated texture coordinates.
        incoming = self.node('ShaderNodeNewGeometry').outputs['Incoming']
        tangent = self.node('ShaderNodeTangent',direction_type='UV_MAP').outputs[0]
        normal = self.node('ShaderNodeNewGeometry').outputs['Normal']
        bitan = self.node('ShaderNodeVectorMath',normal,tangent,operation='CROSS_PRODUCT').outputs[0]
        def dot(a):
            return self.node('ShaderNodeVectorMath',a,incoming,operation='DOT_PRODUCT').outputs['Value']
        u,v = dot(tangent),dot(bitan)
        line = self.add(self.mul(2.15,uv[0]),self.mul(1.2,uv[1]))
        phase = self.add(self.add(line,self.mul(2.72,u)), self.add(self.mul(1.08,v),self.mul(.54,grain)))
        lobe_node = self.node('ShaderNodeValToRGB',self.op('FRACT',phase))
        lobes = lobe_node.color_ramp
        lobes.elements.remove(lobes.elements[1])
        for i,c in enumerate(['#FFC679','#FE93C6','#849CFF','#59F3F1','#AAF499','#FFC679']):
            e = lobes.elements.new(i/5) if i else lobes.elements[0]
            e.color = rgba(c)
        spectrum = lobe_node.outputs[0]
        base = (PAPER,)*3+(1.,) if front else self.print('back-'+deck)
        gild = self.mix(.26 if race else .12,rgba('#F7C461'),spectrum)
        metallic = self.mix(hot,self.mix(.75 if race else .52,base,spectrum),gild)
        tint = self.mix(stamp,base,metallic)
        # A finer, translucent diffraction layer over the picture. Limited
        # to grazing angles and a slim moving lobe in the coated paper.
        ridge = self.op('POWER',self.add(.5,self.mul(.5,self.op('SINE',self.mul(2.54,phase)))),10.)
        prism = self.mul(self.mul(ridge,self.add(.1,grain)),.026 if race else .012)
        if race and not front:
            prism = self.add(prism,self.mul(.19,self.mul(ridge,stamp)))
        coat = self.add(.16,self.mul(.77,stamp))
        height = self.add(stamp,self.mul(.045,grain))
        bump = self.node('ShaderNodeBump')
        bump.inputs['Distance'].default_value = .002
        bump.inputs['Strength'].default_value = .55
        self.wire(bump.inputs['Height'],height)
        self.set(Base_Color=tint,Metallic=self.mul(.89,stamp),
                 Roughness=self.add(self.add(.32,self.mul(-.22,stamp)),self.mul(.085,grain)),
                 Specular_IOR_Level=.22 if front else .32, Coat_Weight=coat,
                 Coat_Roughness=self.add(.19,self.mul(-.12,stamp)),Normal=bump.outputs[0],
                 Coat_Normal=bump.outputs[0],Thin_Film_Thickness=self.mul(stamp,self.add(320,self.mul(160,grain))),
                 Thin_Film_IOR=1.46,Emission_Color=spectrum,Emission_Strength=prism)
        if front:
            # A separate prefiltered UV/coverage for each print. Crossing cards
            # cannot average different photographs into one invalid UV.
            idx = self.node('ShaderNodeObjectInfo').outputs['Object Index']
            uvw = self.node('ShaderNodeCombineXYZ',uv[0],uv[1],1.).outputs[0]
            for i in range(slots):
                on = self.op('COMPARE',idx,float(i+1),.1)
                self.aov(f'Print{i}',self.node('ShaderNodeVectorMath',uvw,on,operation='MULTIPLY').outputs[0])
            self.aov('Stamp',self.node('ShaderNodeCombineXYZ',u,v,stamp).outputs[0])
            self.aov('Moments',self.node('ShaderNodeCombineXYZ',self.mul(uv[0],uv[0]),
                     self.mul(uv[1],uv[1]),self.mul(uv[0],uv[1])).outputs[0])
        return self.material

    def edge(self):
        # Uncoated cut fibres and dark inner ply, a narrow line at grazing incidence.
        z = self.node('ShaderNodeSeparateXYZ',self.uv).outputs[1]
        core = self.op('LESS_THAN',self.op('ABSOLUTE',self.add(z,-.5)),.085)
        rough = self.noise(650)
        self.set(Base_Color=self.mix(core,self.mix(rough,rgba('#EFE0BE'),rgba('#FFF9EA')),rgba('#545369')),
                 Roughness=.77,Specular_IOR_Level=.17)
        return self.material


def outline(n):
    contour = []
    for i in range(4):
        a = pi*i/2
        x,y = (W/2-R)*(1 if i in (0,3) else -1),(H/2-R)*(1 if i<2 else -1)
        for j in range(n+1):
            b = a + pi/2*j/n
            contour.append([x + R*cos(b),y + R*sin(b)])
        p = np.array(contour[-1])
        end = p * ([-1,1] if i%2 == 0 else [1,-1])
        contour.extend(p+(end-p)*t for t in np.arange(1,3*n)/(3*n))
    return np.asarray(contour)


def die(materials,deck,hero):
    """A real raised stamp on the close cards. Sample the image more densely
    along changes in the foil mask. Rim topology is shared by both faces."""
    from scipy.spatial import Delaunay
    import cv2
    contour = outline(9 if hero else 4)
    n = len(contour)
    rim = np.arange(n)
    nxt = np.roll(rim,-1)
    vertices, triangles, indices, maps = [], [], [], []
    def tri(t,i,uv):
        triangles.append(t)
        indices.extend([i]*len(t))
        maps.append(uv)
    for i,sign in enumerate([1,-1]):
        grid = .16 if hero else .38
        y,x = np.mgrid[-H/2+.09:H/2:grid,-W/2+.09:W/2:grid]
        xy = np.vstack((contour,np.column_stack([x.ravel(),y.ravel()])))
        if hero:
            if i or deck=='race':
                name = 'back-'+deck+'-foil' if i else 'front-foil'
                stencil = cv2.imread(str(TEX/(name+'.png')),0)
            else:
                stencil = np.zeros((1760,1260),np.uint8)
                for x in (59,1200):
                    for y in (59,1700):
                        angle = (180 if x==59 else 270) if y==59 else (90 if x==59 else 0)
                        cv2.ellipse(stencil,(x,y),(46,46),0,angle,angle+90,255,3)
                for x in (13,1246): cv2.line(stencil,(x,59),(x,1700),255,3)
                for y in (13,1746): cv2.line(stencil,(59,y),(1200,y),255,3)
            z = cv2.resize(stencil,(420,587),interpolation=cv2.INTER_AREA)
            yy,xx = np.nonzero(cv2.dilate(z,None).astype(int)-cv2.erode(z,None)>46)
            pts = np.column_stack([sign*((xx+.5)/420-.5)*W,(.5-(yy+.5)/587)*H])
            pts = pts[np.linalg.norm(np.maximum(np.abs(pts)-[W/2-R,H/2-R],0),axis=1)<R-.01]
            xy = np.vstack((xy,pts))
        uv = xy/[W*sign,H]+.5
        z = np.full(len(xy),CORE/2)
        if hero:
            xx,yy = np.rint(uv*[1259,1759]).astype(int).T
            z += .0018*stencil[1759-yy,xx]/255.
        start = sum(map(len,vertices))
        vertices.append(np.column_stack((xy,z*sign)))
        t = Delaunay(xy).simplices
        if i: t = t[:,::-1]
        tri(t+start,i,uv[t])
    p = np.vstack(vertices)
    for a,b,c in [(rim,rim+start,nxt),(nxt,rim+start,nxt+start)]:
        t = np.column_stack([a,b,c])
        tri(t,2,np.stack([t%start/n,(t<start).astype(float)],axis=-1))
    t = np.vstack(triangles).astype('i4')
    me = bpy.data.meshes.new('Press • '+deck)
    me.vertices.add(len(p))
    me.vertices.foreach_set('co',p.astype('f4').ravel())
    me.loops.add(t.size)
    me.loops.foreach_set('vertex_index',t.ravel())
    me.polygons.add(len(t))
    me.polygons.foreach_set('loop_start',np.arange(0,t.size,3,dtype='i4'))
    for m in materials: me.materials.append(m)
    me.polygons.foreach_set('material_index',np.array(indices,'i4'))
    me.polygons.foreach_set('use_smooth',np.array(indices)!=2)
    me.update()
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.vstack(maps).astype('f4').ravel())
    # Split the cut from the silk. Avoid shading the whole border like a tube.
    edges = np.empty(len(me.edges)*2,dtype='i4')
    me.edges.foreach_get('vertices',edges)
    edges = edges.reshape(-1,2)
    edge = (edges<n).all(axis=1) | ((edges>=start)&(edges<start+n)).all(axis=1)
    me.edges.foreach_set('use_edge_sharp',edge)
    o = link(bpy.data.objects.new('Cut',me))
    o.shape_key_add(name='Basis')
    x,y = p[:,0]/(W/2),p[:,1]/(H/2)
    for key,offset in [('camber',.18*(x*x-.33)+.048*(y*y-.33)),('torsion',.145*x*y+.042*y*y)]:
        k = o.shape_key_add(name=key,from_mix=False)
        k.slider_min,k.slider_max = -3,3
        bent = p.copy()
        bent[:,2] += offset
        k.data.foreach_set('co',bent.astype('f4').ravel())
    return o


class Press:
    def __init__(self,deck,slots):
        self.deck = deck
        self.materials = [Ink('Silk').surface(deck,slots), Ink(deck).surface(deck,0),Ink('Pulp').edge()]
        self.master = {}

    def card(self,name,slot,hero=False):
        if hero not in self.master:
            o = self.master[hero] = die(self.materials,self.deck,hero)
        else:
            o = link(bpy.data.objects.new(name,self.master[hero].data.copy()))
        o.name = name
        o.pass_index = slot+1
        o.cycles.use_deform_motion = True
        return o


def flex(o,camber,twist):
    k = o.data.shape_keys.key_blocks
    k[1].value,k[2].value = camber,twist
