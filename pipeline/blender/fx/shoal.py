"""The sand seen through the swimming duck's water, before the land rises.

The real ground is parked far below with a whole city on it. Intersect
the refracted camera ray with a shallow optical bed instead. The glass above
it keeps the existing reflections, the submerged vinyl and the FLIP wake.
"""
import numpy as np
import bpy

from fx.lagoon import Map

# Direction to the bright side of the box, per unit of depth in water.
SUN = (.19, .43, 0.)
SIZE, SPAN = 512, 2.6


class Shoal:
    def __init__(self, fill, glass, first):
        self.fill = fill
        self.glass = glass
        self.first = first
        self.f = first
        self.mask = Map('duck • shadow and waterline')

    @property
    def frame(self):
        return round(self.f - self.first)

    def radiance(self, w):
        """Share the lagoon's photon maps, projection and colour response."""
        q, v, mul, mad = w.q, w.v, w.mul, w.mad
        root = bpy.data.objects['duck • root']
        self.parts = []
        for obj in root.children_recursive:
            if obj.type != 'MESH': continue
            hull = obj.get('duck_part') == 'hull'
            if not hull and not obj.name.startswith(('Duck | head', 'Duck | upper bill')): continue
            p = np.empty((len(obj.data.vertices), 3), 'f')
            obj.data.vertices.foreach_get('co', p.ravel())
            self.parts.append((obj, hull, p[::5]))
        self.root = root
        self.buf = np.ones((SIZE, SIZE, 4), 'f')
        self.centre = q('CombineXYZ')
        self.sunny = q('Value')
        self.visible = q('Value')
        normal = q('NewGeometry', out='Normal')
        ray = v('REFRACT', w.scale(w.eye,-1.), normal, 1/1.333)
        slope = w.m('DIVIDE', 1., w.m('MAXIMUM', .5, mul(-1.,w.xyz(ray)[2])))
        down = w.scale(ray, slope)
        def hit(depth):
            return v('ADD', w.p, w.scale(down, w.add(depth,w.z)))
        # A sloping sandbank with broad blue channels and a pale sunlit lip.
        bottom = hit(.64)
        sand = q('TexNoise',None,bottom)
        sand.node.inputs['Scale'].default_value = .47
        sand.node.inputs['Detail'].default_value = 2.
        depth = w.ramp(sand,.26,.75,.40,1.01)
        depth = mad(self.sunny,-.115,depth)
        path = mul(depth,mad(slope,.45,.55))
        position = hit(depth)
        source = v('ADD',position,w.scale(SUN,depth))
        # Twice the scale of the close lagoon ripples. In the wide shot
        # there are still enough pixels across each pool of light.
        uv = w.scale(w.uv(source),.49)
        lumen = w.sample(1,uv)[0]
        flux = mad(mul(lumen,lumen),1/.38**2,-1.)
        focused = mad(flux,.48,1.)
        def mask(p):
            st = v('ADD',(.5,.5,0.),w.scale(v('SUBTRACT',p,self.centre),1/SPAN))
            tex = q('TexImage',None,st,extension='CLIP')
            self.mask.bind(tex.node)
            return w.xyz(tex)
        shadow = mask(source)[0]
        gain = mul(focused,mad(shadow,-.74,1.))
        # As on the island, red is the first colour lost from the sand.
        transmit = q('CombineXYZ',None,*[w.m('EXPONENT',mul(-k,path)) for k in (6.4,1.14,.91)])
        scatter = v('MULTIPLY',v('SUBTRACT',(1.,1.,1.),transmit),(.005,.091,.317))
        bed = v('MULTIPLY',transmit,(.94,.939,.83))
        light = v('ADD',scatter,w.scale(bed,mad(gain,.85,.15)))
        light = v('MULTIPLY',light,(.96,1.,1.14))
        # The immersed edge extinguishes the bottom light. A thin curved
        # meniscus picks up the bright sky, strongest on the sunward flank.
        _, shade, lip = mask(w.p)
        tilt = q('VectorMath','DOT_PRODUCT',normal,(.40,.92,0.),out='Value')
        glint = w.ramp(tilt,-.19,.26,.09,.72)
        edge = w.scale((.65,.95,1.),mul(lip,glint))
        light = w.scale(light,mad(shade,-.81,1.))
        light = w.scale(light,mad(w.ramp(tilt,-.13,.13),.22,.87))
        return v('ADD',light,edge)

    def bind(self, w):
        light = self.radiance(w)
        q, mul = w.q, w.mul
        # Retain the exact old fill at grazing incidence. The pitch and
        # ray angle both matter when the sky first comes into view.
        face = w.ramp(w.xyz(w.eye)[2],.12,.78)
        seen = mul(face,self.visible)
        strength = self.fill.inputs['Strength']
        colour = self.fill.inputs['Color']
        old = w.scale(colour.links[0].from_socket,strength.links[0].from_socket)
        camera = q('LightPath',out='Is Camera Ray')
        light = w.scale(light,camera)
        w.link(w.rgb(seen,old,light),colour)
        w.tree.links.remove(strength.links[0])
        strength.default_value = 1.
        # The sand terminates a steep camera ray. Outside the hull's
        # footprint there's no need to trace another ray through it into
        # the sunken city. Fade back to full glass well before the horizon.
        away = q('VectorMath','DISTANCE',w.p,self.centre,out='Value')
        clear = mul(w.ramp(away,.68,.98),w.ramp(w.xyz(w.eye)[2],.51,.73))
        overhead = mul(w.ramp(self.visible,.90,1.),camera)
        glass = self.glass.links[0].from_socket
        w.link(q('MixShader',None,mul(clear,overhead),glass,None),self.glass)

    def update(self):
        from fx.duck import ease
        f = self.f
        pitch = bpy.context.scene.camera.matrix_world.col[2].z
        self.sunny.default_value = 1-ease(-83,-36,f)
        self.visible.default_value = (1-ease(30,46,f))*(.055+.945*ease(.09,.77,pitch))
        if not self.visible.default_value and self.mask.current: return
        self.project()

    def project(self, to_water=None):
        # Project the posed head and body onto the receiving plane, retaining
        # their relative height. Sample at the refracted point, so waves bend
        # both the shadow and the light passing across it.
        import cv2
        def local(o):
            m = np.asarray(o.matrix_world)
            return m if to_water is None else to_water @ m
        centre = local(self.root)[:3,3]
        for s,x in zip(self.centre.node.inputs,centre): s.default_value = x
        shadow, contact = (np.zeros((SIZE,SIZE),'u1') for _ in range(2))
        def stamp(image, xy):
            if len(xy)<3: return
            pixels = (xy-centre[:2])*(SIZE/SPAN)+(SIZE-1)*.5
            poly = cv2.convexHull(np.rint(pixels*16).astype('i'))
            cv2.fillConvexPoly(image, poly, 255, lineType=cv2.LINE_AA, shift=4)
        for obj, hull, points in self.parts:
            M = local(obj)
            p = points @ M[:3,:3].T + M[:3,3]
            stamp(shadow, p[:,:2]-p[:,2:]*SUN[:2])
            if hull: stamp(contact, p[p[:,2]<.035,:2])
        self.buf[:,:,0] = cv2.GaussianBlur(shadow,(0,0),9.)/255.
        self.buf[:,:,1] = cv2.GaussianBlur(contact,(0,0),8.)/255.
        ring = cv2.dilate(contact,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))-contact
        self.buf[:,:,2] = cv2.GaussianBlur(ring,(0,0),2.1)/255.
        self.mask.upload(self.buf)
