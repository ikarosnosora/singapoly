"""Reserve cast on the board. add returns a pure beat -> pose function.
Units are board units, feet at the origin, -Y forward. The caller owns the camera.
The library in out/ is optional. Build in memory so a fresh shot can use new poses.
"""
import importlib
import math
from math import cos, sin, pi, tau, radians as rad
import bpy
from mathutils import Vector as V
import kit as K


def ease(a, b, t):
    x = min(1., max(0., (t-a)/(b-a)))
    return x*x*(3-2*x)


def bump(a, b, c, t):
    return ease(a,b,t)*(1-ease(b,c,t))


def joint(name, parent=None, loc=(0,0,0)):
    obj = K.group([], name, loc)
    obj.empty_display_size = .025
    obj.parent = parent
    return obj


def child(obj, parent):
    obj.parent = parent
    return obj


def oval(parent, name, center, radii, surface, rot=(0,0,0), level=3):
    o = K.blob(1, surface, rough=0, sub=level, squash=radii, loc=center, name=name)
    o.rotation_euler = rot
    return child(o,parent)


def spline(points, count=4):
    p = [points[0], *points, points[-1]]
    return [tuple(b + .5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a)))
                  for a,b,c,d in zip(*p[i:i+4]))
            for i in range(len(points)-1) for t in (j/count for j in range(count))] + [points[-1]]


def hull(parent, name, profile, surface, axis='Z', seg=40, sub=4):
    """Stations are (height, y, x radius, y radius) or (y, z, x radius, z radius)."""
    rings=[]
    for d,h,w,r in spline(profile, sub):
        w,r=max(.0001,w),max(.0001,r)
        ring=[(w*sin(a), h-r*cos(a), d) if axis=='Z' else (w*sin(a), d, h+r*cos(a))
              for a in (tau*i/seg for i in range(seg))]
        rings.append(ring)
    return child(K.loft(rings,surface,name=name,sm=80),parent)


def colour(hexcode, k=1):
    return tuple(v*k for v in K.lin(hexcode))


def mix(a,b,k):
    return tuple(x*(1-k)+y*k for x,y in zip(a,b))


def feather_mat(name='plume', shift=0., metal=.13, rough=.41, coat=.06):
    """Two measured-at-an-angle colours per point, no temporal or screen-space noise."""
    m = K.mat('zooB '+name,'ivory',metal=metal,rough=rough,ao=0,coat=coat,
              coat_rough=.24, sheen=.055, spec=.38)
    n,l=m.node_tree.nodes,m.node_tree.links
    if 'vane' in n: return m
    v=n.new('ShaderNodeVertexColor'); v.name='vane'; v.layer_name='vane'
    out=v.outputs[0]
    if shift:
        f=n.new('ShaderNodeLayerWeight'); f.inputs['Blend'].default_value=.36
        r=n.new('ShaderNodeMapRange')
        r.inputs[1].default_value=.02
        r.inputs[2].default_value=.67
        r.inputs[4].default_value=shift
        l.new(f.outputs['Facing'],r.inputs[0])
        w=n.new('ShaderNodeVertexColor'); w.layer_name='flash'
        x=n.new('ShaderNodeMixRGB')
        l.new(r.outputs[0],x.inputs[0]); l.new(out,x.inputs[1]); l.new(w.outputs[0],x.inputs[2])
        out=x.outputs[0]
    l.new(out,n['Principled BSDF'].inputs['Base Color'])
    return m


class Sheets:
    """Batch a whole tract of overlapping feathers into a single coloured mesh."""
    def __init__(self):
        self.v=[]; self.f=[]; self.c=[]; self.d=[]

    def row(self, points, c, flash=None, step=0, loop=False):
        i=len(self.v); n=len(points)
        self.v.extend(points)
        self.c.extend(c)
        self.d.extend(c if flash is None else flash)
        if step:
            self.f.extend((i-n+j,i-n+(j+1)%n,i+(j+1)%n,i+j)
                          for j in range(n if loop else n-1))

    def stem(self, points, radii, col, n=7):
        P=list(map(V,points)); u=None
        for i,p in enumerate(P):
            z=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized()
            u=z.orthogonal().normalized() if u is None else (u-z*u.dot(z)).normalized()
            v=z.cross(u)
            self.row([p+radii[i]*(u*cos(a)+v*sin(a)) for a in (tau*j/n for j in range(n))],
                     [col]*n, step=i,loop=True)

    def plume(self, a, b, out, width, col, flash=None, cam=.16, lead=0., cut=0.):
        """A ribbed vane with a curved centre line and a soft, round trailing edge."""
        a,b,z=V(a),V(b),V(out).normalized()
        x=(b-a).cross(z).normalized()
        for i,(t,w) in enumerate(((0,.06),(.23,.63),(.51,.94),(.74,1),(.90,.84),(.979,.43),(1,.035))):
            p=a.lerp(b,t)+z*(cam*width*sin(pi*t))+x*(lead*width*t*t)
            v=[]; base=[]; edge=[]
            for s in (-1,-.54,-.08,0,.08,.54,1):
                v.append(p+x*(w*width*s)+z*(width*w*(.09-.20*abs(s)-cut*s*s)))
                k=(.68+.38*t)*(.86+.14*(1-abs(s))+.18*(s==0))
                base.append(tuple(f*k for f in col))
                edge.append(tuple(f*k for f in (flash or col)))
            self.row(v,base,edge,i)

    def finish(self, parent, name, surface):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        me.materials.append(surface)
        me.polygons.foreach_set('use_smooth',[True]*len(self.f))
        for key,cs in [('vane',self.c), ('flash',self.d)]:
            attr=me.color_attributes.new(key,'FLOAT_COLOR','POINT')
            attr.data.foreach_set('color',[x for c in cs for x in (*c,1.)])
        me.update()
        return child(K.link(bpy.data.objects.new(name,me)),parent)


def eye(parent, p, s, size, iris='#774326', turn=0):
    """Lateral cornea. The iris surrounds a recessed pupil under the same glossy cap."""
    pivot=joint('orbital rim',parent,p); pivot.rotation_euler.z=-s*turn
    for name,dx,w,r,c,rough in [
        ('rim',0,.40,1.13,'#25201C',.40),('iris',.13,.41,.94,iris,.26),
        ('pupil',.29,.34,.72,'#080811',.12)]:
        m=K.mat('zooB '+name,c,rough=rough,coat=.40,coat_rough=.08,ao=0)
        oval(pivot,name,(s*dx*size,0,0),(w*size,r*size,r*size),m,level=3)


def add(S, name, where=(0,0,0), scale=1., action=None):
    """Build and register just the moving controls. action may also be a beat remapping."""
    mod=importlib.import_module('models.zoo_'+name)
    root,controls,animate=mod.rig()
    K.at(root,where,scale=scale)
    S.track(*controls)
    def play(t):
        animate(action(t) if callable(action) else t, None if callable(action) else action)
    play.root=root
    play(0.)
    return play


def rail(top=.37):
    """The perch is flat across the crown, with a rolled edge for gripping toes."""
    timber=K.mat('kapur rail','#AA5733',rough=.37,coat=.22,coat_rough=.25,
                 bump=.065,bump_scale=67,ao=.18)
    bronze=K.metal('#B5874D',rough=.34)
    lacquer=K.paint('#155850',rough=.38)
    K.box((3.6,.104,.071),(0,0,top-.071),timber,.024,6,name='rail cap')
    K.box((3.57,.072,.041),(0,0,top-.104),lacquer,.01,4,name='rail')
    for x in (-.91,-.32,.32,.91):
        K.cyl(.030,top-.070,(x,0,-.013),lacquer,.004,24,name='rail post')
        K.cyl(.046,.040,(x,0,top-.136),bronze,.004,36,name='ferrule')
        K.cyl(.046,.027,(x,0,0),bronze,.004,36,name='foot')
    return top


def bank(start=.37, level=-.046):
    """Small sloping sand beach behind the track. Water extends over the slope."""
    sand=K.mat('shell sand','#EFC993',rough=.83,spec=.18,bump=.20,bump_scale=88)
    rings=[]
    for i in range(81):
        x=.055*(i-40); edge=.06*sin(6*x)+.04*sin(10*x)
        rings.append([(x,start-.03,-.093),(x,start-.008,-.004),
                      (x,start+.12+edge,-.021),(x,start+.26+edge,-.08),
                      (x,start+.52+edge,-.25),(x,3.15,-.31)])
    K.loft(rings,sand,closed=False,caps=False,name='sandbar')
    K.box((4.4,3.,.13),(0,1.71,-.42),K.clay('#55AFA2'),name='lagoon floor')
    water=K.mat('garden pool','#A0E8DE',rough=.075,trans=.78,ior=1.333,
                bump=.04,bump_scale=10,coat=.21,ao=0)
    grid=[[(i*.024,start+.016+.024*j,level+.0014*sin(.48*i+.68*j)+.0017*sin(.91*j-.17*i))
           for j in range(112)] for i in range(-88,89)]
    pool=K.loft(grid,water,closed=False,caps=False,name='pool surface')
    for i in range(28):
        side=1 if i%2 else -1
        x=side*(.35+.034*i+.052*cos(i*1.24))
        y=start+.107+.141*(1+sin(i*21.1))
        r=.033+.033*(1+cos(i*4.2))
        K.blob(r,K.clay(('#C8A889','#A98E7A','#EDCA99')[i%3]),seed=i,
               rough=.069,sub=3,squash=(1,.86,.57),loc=(x,y,-.05),name='tumbled stone')
    return pool
