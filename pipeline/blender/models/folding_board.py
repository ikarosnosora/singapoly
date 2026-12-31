"""Paper over a pair of grey boards. Dimensions and UVs are in carton units.
The entire illustration, including the brass rules, is one flat lithograph.
"""
from math import cos, pi
import numpy as np
import bpy
from kit import box, link, mat, mesh
import carton
import gamebox
import island
import layout

W, H = carton.IW - .28, carton.ID - .28
THICKNESS = .145


def artwork():
    from PIL import Image, ImageDraw
    px = 120
    w, h = round(px*W), round(px*H)
    # Several pulls of blue on the same plate, the far water palest.
    x = np.arange(w, dtype='f4')[None,:]/px - W/2
    y = H/2 - np.arange(h, dtype='f4')[:,None]/px
    depth = y + .49*np.sin(.65*x+.43*y) + .31*np.sin(1.17*x-.12*y)
    k = np.clip(.46 + .069*depth + .045*np.sin(x*.44-.31*y), 0, 1)
    k = .71*k + .29*np.floor(k*6)/6
    sea = np.empty((h,w,3),'uint8')
    for j,(a,b) in enumerate(zip((11,69,117),(52,187,184))):
        sea[:,:,j] = a + (b-a)*k
    paper = Image.fromarray(sea)
    ink = ImageDraw.Draw(paper, 'RGBA')
    def point(x, y):
        return round((W/2+x)*px), round((H/2-y)*px)
    def rect(x, y, a, b, r, color, rule=None):
        ink.rounded_rectangle((point(x-a/2,y+b/2),point(x+a/2,y-b/2)), round(r*px),
                              fill=color, outline=rule, width=round(.041*px))
    # Start at the Changi end and travel clockwise round the four rails.
    # On each blank ivory tile the inner 24% carries the enamel colour.
    navy, gold, ivory = '#103B55', '#E1B452', '#FBF6EA'
    margin, d, nx, ny = .315, 1.88, 15, 9
    a,b = W/2-margin, H/2-margin
    X,Y = a-d, b-d
    for offset,c in ((.315,navy),(.205,gold),(.153,navy)):
        rect(0,0,2*(a+offset),2*(b+offset),offset+.12,c)
    # Knock out the window in the border, retaining the original print.
    sea_image = Image.fromarray(sea)
    lo,hi = point(-X+.17,Y-.17),point(X-.17,-Y+.17)
    rect(0,0,2*X-.21,2*Y-.21,.09,gold)
    paper.paste(sea_image.crop((*lo,*hi)), lo)
    # Paired pen strokes, broken rather than running from edge to edge.
    for x0,y0,s,n in [(-8.7,2.52,1.1,3),(-3.2,3.56,.79,2),(5.7,3.28,1.,3),
                     (8.4,.72,.86,2),(-5.8,-1.45,.88,3),
                     (6.7,-4.04,.92,3),(1.36,1.14,.7,2)]:
        for row in range(2):
            pts = []
            for i in range(28*(n-row)+1):
                u = i/28
                pts.append(point(x0+s*(u+.45*row), y0+s*(.12*cos(2*pi*u)-.33*row)))
            ink.line(pts,fill=(205,249,230,125-40*row),width=round(.055*s*px),joint='curve')
    cells = []
    for s in (1,-1):
        cells.append((s*(a-d/2),s*(b-d/2),d,d,-s,0))
        cells.extend((s*(a-d/2),s*Y*(1-(2*i+1)/ny),d,2*Y/ny,-s,0) for i in range(ny))
        cells.append((s*(a-d/2),-s*(b-d/2),d,d,0,s))
        cells.extend((s*X*(1-(2*i+1)/nx),-s*(b-d/2),2*X/nx,d,0,s) for i in range(nx))
    assert len(cells) == layout.TILES
    for i,(cx,cy,tw,th,u,v) in enumerate(cells):
        tw -= .086
        th -= .086
        rect(cx,cy,tw,th,.078,ivory,gold)
        rect(cx+u*tw*.38,cy+v*th*.38,tw*(1-.76*abs(u)),th*(1-.76*abs(v)),
             .066,island.ENAMEL[i % len(island.ENAMEL)],gold)
    # Scuff the two shoulders of the fold and rub through at the corners.
    rng = np.random.default_rng(92)
    wear = np.exp(-((abs(x)-.055)/.033)**2)
    wear = np.maximum(wear, np.exp(-((W/2-abs(x))**2+(H/2-abs(y))**2)/.053))
    wear *= np.clip(1.65*rng.random(wear.shape, dtype='f4')-.56,0,1)
    stain = 1 - .46*np.exp(-(x/.035)**2)
    pixels = np.empty((h,w,4),'f4')
    rgb = np.asarray(paper)
    for j,c in enumerate((241,228,205)):
        pixels[:,:,j] = ((rgb[:,:,j]*(1-wear)+wear*c)*stain)/255
    pixels[:,:,3] = 1
    image = bpy.data.images.new('Board | lithograph', w, h, alpha=False)
    image.pixels.foreach_set(pixels[::-1].ravel())
    image.update()
    return image


def stock():
    m = gamebox.cloth('Board | printed linen', '#F6EBD6', pitch=.043, depth=.12, sheen=.035, slub=.052)
    n, wire = m.node_tree.nodes, m.node_tree.links.new
    bs = n['Principled BSDF'].inputs
    bs['Roughness'].default_value = .54
    bs['Coat Weight'].default_value = .17
    bs['Coat Roughness'].default_value = .36
    tex = n.new('ShaderNodeTexImage')
    tex.image = artwork()
    tex.extension = 'EXTEND'
    uv = n.new('ShaderNodeUVMap')
    uv.uv_map = 'Print'
    wire(uv.outputs[0],tex.inputs[0])
    old = next(q for q in n if q.type == 'RGB')
    for edge in list(old.outputs[0].links):
        wire(tex.outputs[0],edge.to_socket)
    return m


def board(base):
    mount = link(bpy.data.objects.new('Board | insert', None))
    mount.parent = base
    grey = mat('Board | grey card', '#948F85', rough=.88, bump=.17, bump_scale=68)
    for sign in (-1,1):
        leaf = box((W/2-.057,H-.02,THICKNESS-.012),(sign*(W/4+.019),0,-THICKNESS),
                   grey,r=.027,name='Board | leaf')
        leaf.parent = mount
    # Continuous paper hinge, two softly raised lips and a dark valley.
    profile = [(.018,-.031),(.036,.010),(.064,.036),(.10,.039),(.17,.018),
               (.26,.005),(.39,0),(W/2-.12,0),(W/2-.042,-.003),
               (W/2-.014,-.011),(W/2,-.031)]
    profile = [(-x,z) for x,z in reversed(profile)] + [(0,-.043)] + profile
    ys = [-H/2,-H/2+.014,-H/2+.044,-H/2+.12,H/2-.12,H/2-.044,H/2-.014,H/2]
    vertices, faces = [], []
    for x,z in profile:
        for j,y in enumerate(ys):
            i = len(vertices)
            if i>=len(ys) and j:
                faces.append((i-len(ys)-1,i-1,i,i-len(ys)))
            dz = max(0,.045-(H/2-abs(y)))
            vertices.append((x,y,z-14*dz*dz))
    paper = mesh('Board | paper hinge',vertices,faces,stock(),sm=180)
    if paper.data.polygons[len(faces)//3].normal.z < 0:
        paper.data.flip_normals()
    for name in ('Weave','Print'):
        layer = paper.data.uv_layers.new(name=name)
        for loop in paper.data.loops:
            x,y,_ = vertices[loop.vertex_index]
            layer.data[loop.index].uv = (x,y) if name=='Weave' else (.5+x/W,.5+y/H)
    paper.data.uv_layers['Weave'].active_render = True
    paper.parent = mount
    return mount
