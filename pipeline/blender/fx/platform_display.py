"""An empty carriage, and the station's one announcement."""
import json, math, os

import numpy as np
from film import BEAT, bpy, Vector, Matrix, link, light
from kit import box, cyl, tube, mat
from station import _m as m

ON = 68
LINE = 'Announcement'

# One bit per lamp, 229 x 25, one number per row, top row first. The text of the film is not part of this project:
# put a list of 25 numbers into tex/platform/lamps.json. Without the file all lamps stay dark.
COLS = 229
LAMPS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tex', 'platform', 'lamps.json')
ROWS = json.load(open(LAMPS)) if os.path.isfile(LAMPS) else [0] * 25


def matrix(unit, parent):
    """A shallow convex lens for each diode. Amber scattered by the smoked
    faceplate is a separate, faint, continuous field under the emitters."""
    dots = np.array([list(f'{row:0{COLS}b}') for row in ROWS], dtype=np.uint8)
    h,w = dots.shape
    pitch = 874*unit/w
    # All unpowered lenses are identical so the letters cannot be read
    # in reflected light before the chime.
    polished = mat('LED • on', '#14151A', rough=.40, coat=.15, ao=0)
    dark = mat('LED • off', '#14151A', rough=.40, coat=.15, ao=0)
    led = polished.node_tree.nodes['Principled BSDF'].inputs
    led['Emission Color'].default_value = (1.,.298,.015,1)
    # Two concentric rings and a shallow dome. All the diodes share one mesh.
    yy,xx = np.indices((h,w))
    centres = np.stack([xx-(w-1)*.5,(h-1)*.5-yy,np.zeros_like(xx)],2).reshape(-1,3)
    n = 12
    t = np.arange(n)*math.tau/n
    dome = np.array([(r*math.cos(a),r*math.sin(a),z)
                     for r,z in ((.43,.03),(.375,.20)) for a in t]+[(0.,0.,.255)])
    pts = (centres[:,None,:]+dome)*pitch
    m4 = np.arange(n)
    quads = np.stack([m4,(m4+1)%n,(m4+1)%n+n,m4+n],1)
    tris = np.stack([m4+n,(m4+1)%n+n,0*m4+2*n],1)
    offset = np.arange(h*w)[:,None,None]*(2*n+1)
    me = bpy.data.meshes.new(LINE)
    me.from_pydata(pts.reshape(-1,3).tolist(),[],
                   (offset+quads).reshape(-1,4).tolist()+(offset+tris).reshape(-1,3).tolist())
    me.materials.append(dark)
    me.materials.append(polished)
    me.polygons.foreach_set('material_index', np.tile(np.repeat(dots.ravel(),n),2).astype('i'))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons),bool))
    me.update()
    array = link(bpy.data.objects.new('Amber • '+LINE,me))
    array.parent = parent
    array.visible_shadow = array.visible_diffuse = False

    # Small warm halo through the smoked glass. Leave solid black gutters.
    pad, sub = 4, 5
    field = np.zeros(((h+pad*2)*sub,(w+pad*2)*sub), 'f')
    field[2::sub,2::sub] = np.pad(dots[::-1],pad)
    for axis in (0,1):
        field = sum(np.roll(field,i,axis)*math.exp(-.5*(i/(.62*sub))**2)
                    for i in range(-12,13))
    height,width = field.shape
    glow = bpy.data.images.new('Amber scatter',width,height,alpha=False,float_buffer=True)
    pixels = field[...,None] * np.float32([1,.245,.008,0])
    pixels[...,3] = 1
    glow.pixels.foreach_set(pixels.ravel())
    glow.update()
    glass = mat('Smoked matrix glass','#090B10', rough=.29, coat=.26, ao=0)
    tree = glass.node_tree
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = glow
    pane = tree.nodes['Principled BSDF'].inputs
    tree.links.new(tex.outputs['Color'],pane['Emission Color'])
    dx,dy = .5*pitch*width/sub,.5*pitch*height/sub
    back = bpy.data.meshes.new('Dot field')
    back.from_pydata([(-dx,-dy,0),(dx,-dy,0),(dx,dy,0),(-dx,dy,0)],[],[(0,1,2,3)])
    back.materials.append(glass)
    back.uv_layers.new().data.foreach_set('uv',np.float32([0,0,1,0,1,1,0,1]))
    obj = link(bpy.data.objects.new('Faceplate',back))
    obj.parent = parent
    def switch(t):
        f = t*BEAT
        # Hard relay on. The lit sign leaves with the rest of the station.
        k = float(ON <= f < 136)
        led['Emission Strength'].default_value = 1.79*k
        pane['Emission Strength'].default_value = .059*k
    return switch


def straps(S):
    """Three loops under the near rail. Pivot around the pin at the rail,
    with a slight phase lag along the carriage."""
    web = mat('MRT tab','#998472',rough=.68,ao=0)
    resin = mat('MRT handle','#ADA598',rough=.36,coat=.21,ao=0)
    row = []
    for i,x in enumerate((.528,.599,.670)):
        r = S.track(link(bpy.data.objects.new('Loop pin',None)))
        r.location = m.W(x,.240,.706)
        r.scale = (m.U,)*3
        box((.009,.005,.098),(0,0,-.098),web,r=.001).parent = r
        box((.015,.009,.013),(0,0,-.102),resin,r=.003).parent = r
        tube([(-.003,0,-.100),(-.019,0,-.131),(-.018,0,-.135),(.018,0,-.135),
              (.019,0,-.131),(.003,0,-.100)],.0038,resin,cyclic=True,seg=10).parent = r
        row.append(r)
    def sway(f):
        # The tiny residual swing dies before the hand reaches the frame.
        k = m.K(f,(67,0),(75,1),(98,0))
        for i,r in enumerate(row):
            r.rotation_euler = (.045, k*.086*math.sin(.245*(f-69)-.27*i), .082*(i-1))
    return sway


def hang(S, eye, look):
    """Fixed to the building. At the stopped camera one unit below is one
    final pixel, measured at the middle of the board."""
    d = 2.84
    unit = .675*d/1080
    R = (look-eye).to_track_quat('-Z','Y').to_matrix()
    anchor = eye + R @ Vector((0,(960-280)*unit,-d))
    panel = link(bpy.data.objects.new('Platform indicator',None))
    panel.location = anchor
    panel.rotation_euler = (R @ Matrix.Rotation(.24,3,'X')).to_euler()
    metal = mat('Station • enamel','#1C2330', rough=.28, metal=.53,coat=.28,ao=0)
    trim = mat('Station • lip','#8992A1', rough=.36,metal=.62,ao=0)
    shadow = mat('Station • recess','#06080D',rough=.45,ao=0)
    def slab(name,w,h,z,t,r,surface):
        box((w*unit,h*unit,t*unit),(0,0,(z-t)*unit),surface,r=r*unit,seg=4,name=name).parent = panel
    slab('Back box',978,150,-9,91,10,metal)
    slab('Brushed reveal',966,140,-7,6,2.2,trim)
    slab('Inset',963,136,-2,7,3,shadow)
    slab('Matrix bed',934,118,-.3,3,1.2,metal)
    for side in (-1,1):
        # Rods run vertically up to the arched lining, independently of the
        # slight downward cant of the face.
        p = panel.matrix_basis @ Vector((side*351*unit,59*unit,-44*unit))
        cyl(.013,3.65,p,metal,r=.002,seg=16,name='Hanger')
        cyl(.026,.059,p,trim,r=.004,seg=24,name='Ferrule')
        for y in (-51,51):
            cyl(3.1*unit,3*unit,(side*473*unit,y*unit,-3*unit),trim,r=.001,seg=12,name='Screw').parent = panel
    S.live(matrix(unit,panel))
    wash = S.track(light('AREA',anchor+Vector((0,-.17,-.14)),m.W(.47,-.56,.26),
                         k=0,size=1.48,size_y=.085,color=(1,.32,.042)))
    rim = S.track(light('AREA',anchor+Vector((0,-.25,.18)),anchor,
                        k=0,size=1.5,size_y=.05,color=(1,.4,.085)))
    wash.visible_glossy = False
    sway = straps(S)
    def at(f):
        k = m.K(f,(ON-1,0),(ON,1),(133,1),(136,0))
        wash.data.energy = 6.3*k
        rim.data.energy = .45*k
        sway(f)
    return at
