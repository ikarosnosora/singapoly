"""Shot 75. Blender playback of sim/jet.py. All cache positions are
in board space. Only the last requested frame is resident.
"""
import os
from pathlib import Path
import time
import bpy
import numpy as np
from kit import link, mat

CACHE = Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'jet'))
PHI = (1+np.sqrt(5))/2
UNIT = np.array([(-1,PHI,0),(1,PHI,0),(-1,-PHI,0),(1,-PHI,0),
                 (0,-1,PHI),(0,1,PHI),(0,-1,-PHI),(0,1,-PHI),
                 (PHI,0,-1),(PHI,0,1),(-PHI,0,-1),(-PHI,0,1)],'f')/np.float32(np.hypot(1,PHI))
ICO = np.array([(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),
                (1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),
                (3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),
                (4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)])


def mesh(name, co, faces, material, surface=False):
    me = bpy.data.meshes.new(name)
    me.vertices.add(co.size//3)
    me.vertices.foreach_set('co', np.ascontiguousarray(co,'f').ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set('vertex_index', np.ascontiguousarray(faces,'i').ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start', np.arange(0,faces.size,faces.shape[1],dtype='i'))
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    me.update(calc_edges=True)
    me.materials.append(material)
    obj = link(bpy.data.objects.new(name,me))
    if not surface:
        obj.visible_shadow = False
        obj.visible_diffuse = False
    return me


def write(me,co):
    me.vertices.foreach_set('co',np.ascontiguousarray(co,'f').ravel())
    me.update()


def particles(p):
    vel = p[:,3:6]
    r = p[:,6:7]
    speed = np.linalg.norm(vel,axis=1,keepdims=True)
    direction = vel/np.maximum(speed,1e-7)
    extra = (np.hypot(speed,r)-r)*direction
    return (p[:,None,:3]+r[:,:,None]*UNIT+
            (direction@UNIT.T)[:,:,None]*extra[:,None,:])


def liquid(name, trans, rough, light, clear=0.):
    """Glass for the first interface. Limit trapped paths in a dense
    aerated spray by giving deeper hits a diffuse multiple-scattering lobe."""
    m = mat('Fountain · '+name, '#FCFEFF', rough=rough, trans=trans, ior=1.333,
            ao=0, glow='#FFFAE8', glow_k=light, night_glow=light)
    n,L = m.node_tree.nodes,m.node_tree.links
    bsdf = n['Principled BSDF']
    lp = n.new('ShaderNodeLightPath')
    limit = n.new('ShaderNodeMath')
    limit.operation = 'LESS_THAN'
    limit.inputs[1].default_value = 4.
    L.new(lp.outputs['Ray Depth'],limit.inputs[0])
    w = n.new('ShaderNodeMath')
    w.operation = 'MULTIPLY'
    w.inputs[1].default_value = trans
    L.new(limit.outputs[0],w.inputs[0])
    L.new(w.outputs[0],bsdf.inputs['Transmission Weight'])
    if clear:
        mx = n.new('ShaderNodeMixShader')
        mx.inputs[0].default_value = clear
        L.new(bsdf.outputs[0],mx.inputs[1])
        L.new(n.new('ShaderNodeBsdfTransparent').outputs[0],mx.inputs[2])
        L.new(mx.outputs[0],n['Material Output'].inputs['Surface'])
    return m


def reflected_light(shape):
    h,w = shape
    receivers = []
    surfaces = {}
    for o in bpy.context.scene.objects:
        if o.name.split('.')[0] not in ('bastion','quay'): continue
        base = o.data.materials[0]
        if base not in surfaces:
            m = surfaces[base] = base.copy()
            n,L = m.node_tree.nodes,m.node_tree.links
            def project(axis,bias):
                q = n.new('ShaderNodeVectorMath')
                q.operation = 'DOT_PRODUCT'
                L.new(pos,q.inputs[0])
                q.inputs[1].default_value = axis
                plus = n.new('ShaderNodeMath')
                plus.operation = 'ADD'
                L.new(q.outputs['Value'],plus.inputs[0])
                plus.inputs[1].default_value = bias
                return plus.outputs[0]
            pos = n.new('ShaderNodeNewGeometry').outputs['Position']
            xyz = n.new('ShaderNodeCombineXYZ')
            L.new(project((-.694/2.8,.72/2.8,0),3.4/2.8),xyz.inputs[0])
            L.new(project((0,0,1/.26),0),xyz.inputs[1])
            tex = n.new('ShaderNodeTexImage')
            tex.extension = 'CLIP'
            receivers.append(tex)
            L.new(xyz.outputs[0],tex.inputs[0])
            bsdf = n['Principled BSDF']
            bsdf.inputs['Emission Color'].default_value = (.074,.121,.112,1)
            L.new(tex.outputs[0],bsdf.inputs['Emission Strength'])
        o.data.materials[0] = surfaces[base]
    pixels = np.ones((h,w,4),'f')
    def load(lit):
        # The persistent Cycles scene caches image IDs between shots.
        previous = receivers[0].image
        image = bpy.data.images.new('Bounce from the bay',width=w,height=h,float_buffer=True)
        image.colorspace_settings.name = 'Non-Color'
        pixels[:,:,:3] = lit[:,:,None]/255.
        image.pixels.foreach_set(pixels.ravel())
        image.update()
        for tex in receivers: tex.image = image
        if previous and not previous.users: bpy.data.images.remove(previous)
    return load


def basin():
    with np.load(CACHE/'grid.npz') as grid:
        x,y = grid['x'],grid['y']
    # Stretch only the far corners, over dry ground outside this inlet.
    x[0],x[-1],y[0],y[-1] = -170.,170.,-170.,170.
    X,Y = np.meshgrid(x,y)
    n = X.size
    j = np.arange(n).reshape(X.shape)
    rim = np.concatenate([j[0,:],j[1:,-1],j[-1,-2::-1],j[-2:0:-1,0]])
    top = np.stack([j[:-1,:-1],j[:-1,1:],j[1:,1:],j[1:,:-1]],-1).reshape(-1,4)
    bottom = np.arange(len(rim))+n
    sides = np.stack([rim,bottom,np.roll(bottom,-1),np.roll(rim,-1)],-1)
    # Cap below the sea bed, keeping the absorbing volume closed.
    cap = np.stack([bottom[::2],np.full(len(rim)//2,n+len(rim)),
                    np.roll(bottom,-2)[::2],bottom[1::2]],-1)
    co = np.zeros((n+len(rim)+1,3),'f')
    co[:n,0],co[:n,1] = X.ravel(),Y.ravel()
    co[n:-1] = co[rim]
    co[n:,2] = -1.30
    old = bpy.data.objects['water']
    old.hide_render = True
    m = old.data.materials[0].copy()
    n_,L = m.node_tree.nodes,m.node_tree.links
    g = n_['Principled BSDF']
    for q in n_:
        if q.type=='BUMP': q.inputs['Strength'].default_value = .07
    g.inputs['Roughness'].default_value = .066
    out = next(q for q in n_ if q.type=='OUTPUT_MATERIAL')
    mx = n_.new('ShaderNodeMixShader')
    attr = n_.new('ShaderNodeAttribute')
    attr.attribute_name = 'boil'
    # Foam spreads across the surface but must not stamp a solid shadow
    # on the tiled floor half a unit behind the actual impact.
    mask = n_.new('ShaderNodeMath')
    mask.operation = 'SUBTRACT'
    mask.use_clamp = True
    L.new(attr.outputs['Fac'],mask.inputs[0])
    L.new(n_.new('ShaderNodeLightPath').outputs['Is Shadow Ray'],mask.inputs[1])
    L.new(mask.outputs[0],mx.inputs[0])
    L.new(out.inputs[0].links[0].from_socket,mx.inputs[1])
    froth = n_.new('ShaderNodeBsdfPrincipled')
    froth.inputs['Base Color'].default_value = (.82,.96,1,1)
    froth.inputs['Roughness'].default_value = .33
    froth.inputs['IOR'].default_value = 1.333
    froth.inputs['Transmission Weight'].default_value = .15
    L.new(froth.outputs[0],mx.inputs[2])
    L.new(mx.outputs[0],out.inputs[0])
    me = mesh('Marina · waves',co,np.vstack([top,sides,cap]),m,True)
    a = me.attributes.new('foam','FLOAT','POINT')
    a.data.foreach_set('value',np.full(len(co),9.,'f'))
    me.attributes.new('boil','FLOAT','POINT')
    bubbles = np.zeros(len(co),'f')
    def load(z,boil):
        co[:n,2] = z.ravel()
        bubbles[:n] = boil.ravel()/255.
        me.attributes['boil'].data.foreach_set('value',bubbles)
        write(me,co)
    return load


def install(S):
    from film import BEAT
    if not (CACHE/'grid.npz').exists():
        raise FileNotFoundError('Bake sim/jet.py on the render machine first.')
    start = time.monotonic()
    load = basin()
    materials = dict(core=liquid('nozzle',.995,.033,0.),
                     lace=liquid('sheets',.96,.048,0.),
                     beads=liquid('drops',.84,.069,.015),
                     mist=liquid('haze',.25,.17,.22,.41),
                     kick=liquid('spindrift',.68,.095,.11),
                     air=liquid('bubbles',.26,.18,.08))
    elements = {}
    with np.load(CACHE/'0000.npz') as cache:
        caustic = reflected_light(cache['lit'].shape)
        for name,material in materials.items():
            data = cache[name]
            if name in ('core','lace'):
                j = np.arange(data.size//3).reshape(data.shape[:-1])
                k = np.roll(j,-1,axis=2)
                faces = np.stack((j[:,:-1],k[:,:-1],k[:,1:],j[:,1:]),-1).reshape(-1,4)
                ends = []
                for section in (j[:,0,::-1],j[:,-1]):
                    for i in range(1,section.shape[1]-1,2):
                        ends.append(section[:,[0,i,i+1,i+2]])
                faces = np.vstack([faces,*ends])
                coords = data
            else:
                faces = (12*np.arange(len(data))[:,None,None]+ICO).reshape(-1,3)
                coords = particles(data)
            elements[name] = mesh('Merlion · '+name,coords,faces,material)
    print('FOUNTAIN built',round(time.monotonic()-start,3),flush=True)
    def draw(t):
        f = round(t*BEAT)
        start = time.monotonic()
        with np.load(CACHE/f'{f:04}.npz') as cache:
            load(cache['z'],cache['boil'])
            caustic(cache['lit'])
            for name,me in elements.items():
                data = cache[name]
                write(me,data if name in ('core','lace') else particles(data))
        print('FOUNTAIN',f,round(time.monotonic()-start,3),flush=True)
    S.live(draw)


# H. The optical skin follows FLIP mass, including the overflow that
# ricochets from the lower teeth. All distances here are in the hero set.
H_CACHE=Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'merlion-h/v2'))

def _fresh(name,water,shadow=False):
    data=bpy.data.meshes.new(name)
    data.materials.append(water)
    o=link(bpy.data.objects.new(name,data))
    o.visible_shadow=shadow
    o.visible_diffuse=False
    return o


def _skin(o,p,tri,**attributes):
    m=o.data
    m.clear_geometry()
    m.vertices.add(len(p))
    m.vertices.foreach_set('co',np.ascontiguousarray(p,'f').ravel())
    m.loops.add(tri.size)
    m.loops.foreach_set('vertex_index',np.ascontiguousarray(tri,'i').ravel())
    m.polygons.add(len(tri))
    m.polygons.foreach_set('loop_start',np.arange(0,tri.size,tri.shape[1],dtype='i'))
    m.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
    for name,a in attributes.items():
        vector=a.ndim>1
        attr=m.attributes.get(name) or m.attributes.new(name,'FLOAT_VECTOR' if vector else 'FLOAT','POINT')
        attr.data.foreach_set('vector' if vector else 'value',np.ascontiguousarray(a,'f').ravel())
    m.update(calc_edges=True)


def _freshwater(throat=False):
    from fx.panorama import Graph
    m=mat('Fountain · '+('Throat' if throat else 'Breakers'),'#F9FDFE',rough=.036,
          trans=.96,ior=1.333,ao=0)
    tree=m.node_tree
    g=Graph(tree)
    bs=tree.nodes['Principled BSDF']
    put=lambda x,name:tree.links.new(x,bs.inputs[name])
    xyz=g.node('Attribute',attribute_name='advected',out='Vector')
    air=g.node('Attribute',attribute_name='aeration',out='Fac')
    fine=g.node('TexNoise',xyz,1.,2.6,.53)
    bump=g.node('Bump',.28,.0018 if throat else .0034)
    tree.links.new(fine,bump.node.inputs['Height'])
    put(bump,'Normal')
    # Restrict long internal paths. Subpixel bubbles return scattered
    # skylight before the rays reach the opposite face.
    gate=g.m('LESS_THAN',g.node('LightPath',out='Ray Depth'),6.)
    white=g.m('MULTIPLY',air,g.m('MULTIPLY_ADD',fine,1.04,.23))
    put(g.m('MULTIPLY',gate,g.m('SUBTRACT',.993,white)),'Transmission Weight')
    put(g.m('MULTIPLY_ADD',white,.131,.018),'Roughness')
    bs.inputs['Emission Color'].default_value=(.88,.969,1.,1.)
    if throat:
        # Broad blue-white reflections of the two tracking lamps on the
        # longitudinal creases. They fade toward the dark throat.
        reach=g.ramp(g.node('CameraData',out='View Distance'),.65,.10)
        glint=g.m('MULTIPLY',g.ramp(fine,.52,.72),reach)
        put(g.m('MULTIPLY_ADD',glint,.53,.017),'Emission Strength')
        bs.inputs['Emission Color'].default_value=(.53,.84,1.,1.)
    else:
        rim=g.node('Fresnel',1.333,bump)
        flash=g.m('MULTIPLY',g.ramp(fine,.5,.7),rim)
        put(g.m('MULTIPLY_ADD',flash,1.5,g.m('MULTIPLY_ADD',white,.1,.009)),'Emission Strength')
    shadow=g.m('MULTIPLY',g.node('LightPath',out='Is Shadow Ray'),.76)
    mx=g.node('MixShader',shadow,bs.outputs[0],g.node('BsdfTransparent'))
    tree.links.new(mx,tree.nodes['Material Output'].inputs['Surface'])
    return m


def _pearls(p,shutter=.31,n=12):
    # Closed latitudes with shared poles, stretched along each marker's
    # shutter displacement. The camera itself already has motion blur.
    k=7
    az=np.arange(n)*2*np.pi/n
    lat=np.arange(1,k)*np.pi/k
    x=np.outer(np.sin(lat),np.cos(az))
    y=np.outer(np.sin(lat),np.sin(az))
    z=np.cos(lat)[:,None]+np.zeros_like(y)
    sphere=np.vstack(([0,0,1],np.stack((x,y,z),-1).reshape(-1,3),[0,0,-1]))
    ring=1+np.arange((k-1)*n).reshape(-1,n)
    nxt=np.roll(ring,-1,axis=1)
    a,b=ring[:-1],nxt[:-1]
    start=np.zeros(n,int)
    idx=np.vstack((np.column_stack((start,ring[0],nxt[0])),
                   np.stack((a,a+n,b),-1).reshape(-1,3),np.stack((b,a+n,b+n),-1).reshape(-1,3),
                   np.column_stack((ring[-1],start+len(sphere)-1,nxt[-1]))))
    velocity=p[:,3:6]
    r=p[:,6:]
    v=np.linalg.norm(velocity,axis=1,keepdims=True)
    d=velocity/np.maximum(v,1e-8)
    # Concentrate most of the optical weight at mid-exposure.
    length=np.hypot(r,np.minimum(.344*v*shutter,5.3*r))
    dots=(d@sphere.T)[:,:,None]
    verts=p[:,None,:3]+r[:,None,:]*sphere+dots*((length-r)*d)[:,None,:]
    faces=idx[None]+np.arange(len(p))[:,None,None]*len(sphere)
    return verts.reshape(-1,3),faces.reshape(-1,3)


def _passage(mouth,axis,right,up):
    """Keep the same physical tunnel and lamps. Their secondary teal
    reflection travels down the glaze, including the remote end cap."""
    from fx.panorama import Graph
    parts=[]
    for name in ('Glazed passage','Dark throat','Dark throat.001'):
        obj=bpy.data.objects.get(name)
        if not obj:continue
        original=obj.data.materials[0]
        m=original.copy()
        g=Graph(m.node_tree)
        tc=g.v('SUBTRACT',g.node('TexCoord',out='Object'),tuple(mouth))
        dot=lambda vec:g.node('VectorMath',tc,tuple(vec),operation='DOT_PRODUCT',out='Value')
        x,z,s=dot(right),dot(up),dot(axis)
        u=g.node('Value',name='Teal light')
        phase=g.m('MULTIPLY_ADD',s,25.,u)
        r=g.v('LENGTH',g.node('CombineXYZ',x,z,0.)).node.outputs['Value']
        xyz=g.node('CombineXYZ',g.m('MULTIPLY',x,11.),g.m('MULTIPLY',z,14.),g.m('MULTIPLY',phase,.16))
        n=g.node('TexNoise',xyz,1.,2.,.5)
        swell=g.m('SINE',g.m('ADD',phase,g.m('MULTIPLY_ADD',r,65.,g.m('MULTIPLY',n,4.))))
        k=g.m('MULTIPLY_ADD',swell,.048,.116)
        if name.startswith('Dark throat'):
            k=g.m('MULTIPLY',k,g.m('MULTIPLY_ADD',g.ramp(r,0.,.138),.56,.45))
        else:k=g.m('MULTIPLY',k,g.ramp(s,-.085,-.72))
        light=g.node('Emission',(.018,.465,.647,1.),k)
        out=m.node_tree.nodes['Material Output'].inputs['Surface']
        combo=g.node('AddShader',out.links[0].from_socket,light)
        m.node_tree.links.new(combo,out)
        parts.append((obj,original,m,u))
    def show(f):
        for obj,original,m,u in parts:
            obj.data.materials[0]=original if f>62 else m
            # wet_mouth drives these values on the original each frame.
            # Keep the borrowed glaze seekable even after a reverse jump.
            for node in ('Out to sea','Backlight position','Scattered blue daylight'):
                q=original.node_tree.nodes.get(node)
                if q:m.node_tree.nodes[node].outputs[0].default_value=q.outputs[0].default_value
            u.default_value=-f*1.01
    return show


def _spray_glass(right,axis,up):
    """Clear beads, including the few crossing almost on the lens.
    The sun-side highlight shares the direction of the existing key."""
    from fx.panorama import Graph
    m=liquid('Sunlit droplets',.965,.022,.038,.058)
    tree=m.node_tree
    g=Graph(tree)
    normal=g.node('NewGeometry',out='Normal')
    key=tuple((right*.59+axis*.48+up*.65).normalized())
    angle=g.node('VectorMath',normal,key,operation='DOT_PRODUCT',out='Value')
    spot=g.m('MULTIPLY_ADD',g.ramp(angle,.91,.997),2.7,.027)
    edge=g.node('Fresnel',1.333,normal)
    bs=tree.nodes['Principled BSDF']
    tree.links.new(spot,bs.inputs['Emission Strength'])
    tree.links.new(g.mix(edge,(.98,1.,1.,1.),(.23,.33,.37,1.)),bs.inputs['Base Color'])
    return m


def pressure(S,mouth,axis,right,up,rail):
    """H only. Defer creation to the requested frame, leaving the later
    museum flight and the approved frame bake untouched."""
    from film import BEAT, tick
    basis=np.array([right,axis,up])
    world=lambda x:x@basis+np.array(mouth)
    original=[bpy.data.objects[q] for q in ('On the tongue','Water under the lens','Pearls in the air') if q in bpy.data.objects]
    new=[]
    passage=[]
    def update(t):
        f=tick(t)      # 31 or, between two pictures of the simulation, 31.5
        if not passage and f<=62:
            passage.append(_passage(mouth,axis,right,up))
        if passage:passage[0](f)
        if f>62:
            for o in new: o.hide_render=True
            return
        for o in original:o.hide_render=True
        if not new:
            new.extend((_fresh('Water · throat',_freshwater(True)),
                        _fresh('Water · nozzle',_freshwater(),True),
                        _fresh('Water · jet spray',_spray_glass(right,axis,up))))
        throat,core,spray=new
        throat.hide_render=f>19
        core.hide_render=spray.hide_render=f<16
        if not throat.hide_render:
            s,x=np.meshgrid(np.linspace(-1.795,-.091,275),np.linspace(-.15,.15,119))
            phase=s-.0945*f
            x=x*np.clip(.32+(-s-.12)*3.3,.32,1.)
            z=-np.clip(-s*.092+.012,.022,.091)
            z+=.0028*np.sin(98*x+11*phase+.44*np.sin(67*x-19*phase))
            z+=.0012*np.sin(198*x-16*phase+.51*np.cos(103*x+13*phase))
            a=np.arange(s.size).reshape(s.shape)[:-1,:-1]
            b=a+s.shape[1]
            faces=np.stack((a,b,b+1,a+1),-1).reshape(-1,4)
            p=np.stack((x,s,z),-1).reshape(-1,3)
            _skin(throat,world(p),faces,aeration=np.full(len(p),.036),
                  advected=np.stack((x*88,phase*6,z*47),-1).reshape(-1,3))
        if core.hide_render:return
        k=int(np.floor(f))
        with np.load(H_CACHE/f'{k:03d}.npz') as data:
            p=data['p']
            tri=data['tri']
            drops=data['drops']
            air=data['air']
        if f>k:
            # Between two solutions everything is in free flight: move the
            # drops by their own velocity and gravity, the skin with the jet
            # (its folds travel .0945 per frame, measured; the arc is .3 s^2).
            h=f-k
            drops=drops.copy()
            drops[:,:3]+=h*drops[:,3:6]
            drops[:,2]-=.5*.00536*h*h
            drops[:,5]-=.00536*h
            out=.0945*h*np.clip((p[:,1]+.10)/.10,0.,1.)
            p=p+np.stack((p[:,0]*.89*out/(np.maximum(p[:,1],0.)+.16),out,-.3*((p[:,1]+out)**2-p[:,1]**2)*(p[:,1]>0)),1)
        # Thin the chin spray by marker radius, a persistent property
        # of each airborne droplet. The larger near beads keep their path.
        keep=np.mod(drops[:,6]*84723.,1.)>.335
        drops[~keep,6]*=np.clip((drops[~keep,1]-.30)/.25,0.,1.)
        drops=drops[drops[:,6]>.00019]
        s0,x0,h=rail(t)[:3]
        if f<=27:
            # Keep the same sight line through the exceptionally low
            # entrance. Only sub-centimetre crests at the eye are affected.
            r=np.hypot(p[:,1]-s0,p[:,0]-x0)
            p[:,2]-=np.maximum(p[:,2]-h+.012,0)*np.exp(-(r/.055)**2)
            drops=drops[np.linalg.norm(drops[:,:3]-[x0,s0,h],axis=1)>.04]
        x,s,z=p.T
        flow=np.stack((x*96,(s-.0945*f)*13,(z+.3*s*s)*97),1)
        _skin(core,world(p),tri,aeration=air,advected=flow)
        verts,faces=_pearls(drops,S.cfg['shutter'](t) if S.cfg.get('shutter') else S.cfg.get('blur') or .31)
        _skin(spray,world(verts),faces)
    S.live(update)


def _board_skin(data, f, reach=1.36, drop=1.84):
    """Cluster below a screen pixel in the C fly-by. Use the same
    pressure solution. Remap only the throw to meet the board's lagoon."""
    p,tri,air=data['p'],data['tri'],data['air']
    near=p[:,1]<1.31
    cells=np.floor(p/[.008,.013,.008]).astype('i')
    key=cells[:,0]+256*(cells[:,1]+256*cells[:,2])
    _,ids=np.unique(key,return_inverse=True)
    ids=ids.ravel()
    n=np.bincount(ids)
    co=np.array([np.bincount(ids,weights=q)/n for q in p.T]).T
    trapped=np.bincount(ids,weights=air)/n
    faces=ids[tri[near[tri].all(axis=1)]]
    faces=faces[(faces[:,0]!=faces[:,1])&(faces[:,1]!=faces[:,2])&(faces[:,2]!=faces[:,0])]
    # Adjacent triangles may collapse onto the same three cells. Remove
    # duplicates and unused vertices before building the Blender mesh.
    a,b,c=np.sort(faces.astype(np.int64),axis=1).T
    _,keep=np.unique(a+len(co)*(b+len(co)*c),return_index=True)
    active,reverse=np.unique(faces[keep],return_inverse=True)
    co,trapped=co[active],trapped[active]
    faces=reverse.reshape(-1,3)
    # Resolve individual droplets only if they survive the macro defocus.
    spray=data['drops']
    spray=spray[(spray[:,6]>.0025)&(spray[:,1]<1.25)].astype(float)
    def remap(v):
        x,s,z=v.T
        h=np.maximum(s,0.)
        throw=.562*s+(reach-.562*1.25)*(h/1.25)**1.4
        dy=(z+.3*h**2)/1.78-drop*(throw.clip(0)/reach)**2
        return np.stack((x/1.78,throw,dy),1)
    spray[:,3:6]=remap(spray[:,:3]+spray[:,3:6])-remap(spray[:,:3])
    spray[:,:3]=remap(spray[:,:3])
    spray[:,6]*=1.09
    # Low secondary crown and splashes at the point of return, with a
    # continuous sequence of ballistic flights around the impact.
    rng=np.random.default_rng(766)
    a,seed,v,r,g=rng.random((5,134))
    a*=2*np.pi
    age=(f+seed*8.)%8.
    speed=.008+.016*v
    rise=.018+.046*r
    vx=speed*np.cos(a)
    vs=speed*np.sin(a)
    bounce=np.column_stack((vx*(age+1.),reach+vs*(age+1.),-drop+age*rise-.009*age**2,
                            vx,vs,rise-.018*age,.002+.007*g**3))
    bounce=bounce[bounce[:,2]>-drop]
    spray=np.vstack((spray,bounce))
    return remap(co),faces,trapped,spray


def board(S,first=48,last=70,zero=None):
    """C, and F at night. Call once after S.city(). The fly-by is limited to
    frames first..last including shutter and spray margins on both sides."""
    from film import BEAT
    statue=bpy.data.objects.get('merlion')
    if statue is None:return
    objects=[]
    def update(t):
        f=round(t*BEAT)
        if not first<=f<=last:
            for o in objects:o.hide_render=True
            return
        if not objects:
            objects.extend((_fresh('Bay · board jet',_freshwater(),True),
                            _fresh('Bay · board spray',liquid('Board spray',.61,.044,.23,.04))))
        core,mist=objects
        core.hide_render=mist.hide_render=False
        M=np.array(statue.matrix_world)
        vectors=np.array([[-1.,0,0],[0,-1.,0],[0,0,1.]])@M[:3,:3].T
        mouth=M[:3,3]+np.array([0.,.362,2.-226*.00162])@vectors
        world=lambda x:mouth+x@vectors
        seed=34+(f-(first if zero is None else zero))%29      # 34..62 is the steady stream of the cache; a longer look goes round, zero = where a round begins
        with np.load(H_CACHE/f'{seed:03d}.npz') as data:
            p,tri,air,drops=_board_skin(data,seed,drop=mouth[2]-.019)
        x,s,z=p.T
        flow=np.stack((x*139,(s-seed*.092)*18,(z+.984*s*s)*154),1)
        _skin(core,world(p),tri,aeration=np.clip(air+.12+.49*np.clip(s,0.,1.),.06,.73),advected=flow)
        verts,faces=_pearls(drops,S.cfg['blur'] or .31,n=8)
        _skin(mist,world(verts),faces)
    S.live(update)
