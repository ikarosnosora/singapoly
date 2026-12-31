"""Coastal water playback. Cache on the render machine with sim/shore.py.

Register before the first exposure. Delay bindings until then so that
the lawn pass has extended the tray and applied its sand finish.
"""
import os
from pathlib import Path
import time
import bpy
import numpy as np
from lawn import wire

ROOT = Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'jet/shore'))
SHOTS = {'13':'cable','22':'bend','26':'bend','36':'south',
         '38':'south','39':'south','45':'south','77':'sands'}


def points(me):
    out = np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',out.ravel())
    return out


def lookup(x,y,co):
    """Bind scene vertices once, including the extended sea in shot 13."""
    i = (co[:,0]-x[0])*(len(x)-1)/(x[-1]-x[0])
    j = (co[:,1]-y[0])*(len(y)-1)/(y[-1]-y[0])
    ids = np.flatnonzero((i>=0)&(j>=0)&(i<len(x)-1)&(j<len(y)-1)&(co[:,2]>-.45))
    u,v = i[ids],j[ids]
    a,b = u.astype('i'),v.astype('i')
    dx,dy = (u-a).astype('f'),(v-b).astype('f')
    def read(field):
        return ((1-dy)*((1-dx)*field[b,a]+dx*field[b,a+1])+
                dy*((1-dx)*field[b+1,a]+dx*field[b+1,a+1]))
    return ids,read


def shoreline(m,night):
    """Foam follows the zero of surface minus sand height. The second,
    fragmented line belongs to the incoming wave, not the beach."""
    tree = m.node_tree
    q = wire(m)
    output = next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    mix = output.inputs['Surface'].links[0].from_node
    def math(op,*args): return q('Math',op,*args)
    def ramp(value,a,b,u,v):
        return q('MapRange',None,value,a,b,u,v,interpolation_type='SMOOTHSTEP')
    def noise(scale):
        tx = q('TexNoise',None,q('TexCoord',out='Object'))
        tx.node.inputs['Scale'].default_value = scale
        tx.node.inputs['Detail'].default_value = 2.5
        return tx
    # island.height() slopes .32 through the contact. Interpolate
    # before thresholding, so a sub-grid strand can slide smoothly.
    d = q('Attribute',attribute_name='foam',out='Fac')
    z = q('SeparateXYZ',None,q('NewGeometry',out='Position'),out='Z')
    h = math('MULTIPLY_ADD',d,.32,z)
    margin = math('MULTIPLY_ADD',math('SUBTRACT',noise(22.),.5),.019,h)
    cover = ramp(noise(10.),.35,.59,.21,.84)
    lace = math('MULTIPLY',ramp(math('ABSOLUTE',margin),.001,.014,1.,0.),cover)
    crest = q('Attribute',attribute_name='crest',out='Fac')
    second = math('MULTIPLY',crest,ramp(noise(6.4),.46,.62,0.,.32))
    tree.links.new(math('MAXIMUM',lace,second),mix.inputs[0])
    # fx.night.tide has already aimed its short wind ripples and tuned
    # the roughness for the tower reflections above our long swell.
    if night: return
    for node in tree.nodes:
        if node.type=='BUMP': node.inputs['Strength'].default_value = .105
    tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .051


def wet_sand(m, shell=False):
    q = wire(m)
    wet = q('Attribute',attribute_name='wash',out='Fac')
    bs = m.node_tree.nodes['Principled BSDF'].inputs
    if shell:
        # Sentosa has its own sloping sand and a fixed tide mark shared
        # by its colour and roughness. Let that mark follow the swash.
        tone = bs['Roughness'].links[0].from_node
        old = tone.inputs[0].links[0].from_socket
        z = q('SeparateXYZ',None,q('NewGeometry',out='Position'),out='Z')
        exposed = q('MapRange',None,z,-.054,-.007,.0,.78,interpolation_type='SMOOTHSTEP')
        damp = q('Math','MULTIPLY',wet,exposed)
        for link in list(old.links):
            m.node_tree.links.new(damp,link.to_socket)
        # Fade the submerged end of the thin shell into the continuous
        # bank underneath it, including its shadow on that same bank.
        under = q('MapRange',None,z,-.036,-.007,1.,0.,interpolation_type='SMOOTHSTEP')
        out = next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
        surface = out.inputs['Surface']
        blend = q('MixShader',None,under,surface.links[0].from_socket,q('BsdfTransparent'))
        m.node_tree.links.new(blend,surface)
    elif bs['Base Color'].links:
        base = bs['Base Color'].links[0].from_socket
        gain = q('Math','MULTIPLY_ADD',wet,-.12,1.)
        dark = q('VectorMath','SCALE',base,gain)
        m.node_tree.links.new(dark,bs['Base Color'])
    bs['Coat IOR'].default_value = 1.333
    bs['Coat Roughness'].default_value = .125
    m.node_tree.links.new(q('Math','MULTIPLY',wet,.84),bs['Coat Weight'])


def sand_binding(bed,x,y,transform=None):
    land = points(bed)
    if transform is not None:
        matrix = np.asarray(transform,'f')
        land = land @ matrix[:3,:3].T+matrix[:3,3]
    beach = np.flatnonzero((land[:,2]>-.065)&(land[:,2]<.047))
    i,sample = lookup(x,y,land[beach])
    ground = beach[i]
    bed.attributes.new('wash','FLOAT','POINT')
    wet = np.zeros(len(land),'f')
    wet_sand(bed.materials[0],transform is not None)
    def apply(field):
        wet[ground] = sample(field)
        bed.attributes['wash'].data.foreach_set('value',wet)
        bed.update()
    return apply


def feather_shelf(bed):
    """Carry Sentosa's shallows beyond the old edge of the board.
    Use the same continuous ground and shader attributes to the horizon."""
    import island
    co = points(bed)
    y = co[:,1]
    cut = y < -7.93
    t = np.clip((-y[cut]-7.93)/.57,0,1)
    y[cut] -= 3.6*t*t+314*island.ss(.82,1.,t)**3
    a = island.ss(.06,.81,t)
    co[cut,2] = (1-a)*co[cut,2]-1.036*a
    x = co[:,0]
    x += np.sign(x)*168*island.ss(13.6,14.,abs(x))**4
    bpy.data.objects['sea-bed'].hide_render = True
    colors = np.empty((len(co),4),'f')
    layer = bed.attributes['shallows'].data
    layer.foreach_get('color',colors.ravel())
    colors[cut] = island.shallows(co[cut,2],-np.ones_like(t),np.ones_like(t))
    layer.foreach_set('color',colors.ravel())
    bed.vertices.foreach_set('co',co.ravel())
    bed.update()


def bind(folder,night):
    old = bpy.data.objects['water']
    sea = bpy.data.objects['sea'] if old.hide_render else old
    bed = bpy.data.objects['ground'].data
    me = sea.data
    co = points(me)
    if sea!=old:
        # coast.big_sea devotes sixty rows to 310 units of horizon.
        # Concentrate them near the bank to remove long stretched ridges.
        feather_shelf(bed)
        a = co[:,1]
        edge = -8.5
        ix = a<edge
        reach = edge-a.min()
        t = (edge-a[ix])/reach
        a[ix] = edge-reach*np.expm1(t*6.)/np.expm1(6.)
        # The last grid lines are metres apart. Let the material carry
        # those frequencies, avoiding long ridges pointing to the horizon.
        co[ix & (co[:,2]>-.5),2] = 0.
    with np.load(folder/'grid.npz') as grid:
        x,y,d,near = (grid[key] for key in ('x','y','d','near'))
    ids,read = lookup(x,y,co)
    # Preserve the original sea and the closed side walls everywhere
    # outside the local solve, and feather across the grid boundary.
    loop = np.minimum.reduce((co[ids,0]-x[0],x[-1]-co[ids,0],co[ids,1]-y[0],y[-1]-co[ids,1]))
    q = np.clip(loop/1.30,0,1)
    outer = co[ids,2]*(1-q*q*(3-2*q))
    detail = np.clip((co[ids,1]+15.)/6.,0.,1.) if sea!=old else 1.
    distance = np.empty(len(co),'f')
    me.attributes['foam'].data.foreach_get('value',distance)
    distance[ids] = read(d.astype('f'))
    me.attributes['foam'].data.foreach_set('value',distance)
    me.attributes.new('crest','FLOAT','POINT')
    crest = np.zeros(len(co),'f')
    shoreline(me.materials[0],night)
    sands = [sand_binding(bed,x,y)]
    if sea!=old and (isle:=bpy.data.objects.get('sentosa')):
        shell = isle.instance_collection.objects['sentosa-land']
        sands.append(sand_binding(shell.data,x,y,isle.matrix_world @ shell.matrix_local))
    field = np.zeros(d.shape,'f')
    def draw(f):
        with np.load(folder/f'{f:04}.npz') as animation:
            co[ids,2] = outer+read(animation['h'])*.00001*detail
            field.flat[near] = animation['roll']/255.
            crest[ids] = read(field)
            field.flat[near] = animation['damp']/255.
            for apply in sands: apply(field)
        me.vertices.foreach_set('co',co.ravel())
        me.attributes['crest'].data.foreach_set('value',crest)
        me.update()
    return draw


def install(S):
    from film import BEAT
    shot = S.cfg['n']
    if shot not in SHOTS: return
    folder = ROOT/SHOTS[shot]
    load = None
    def frame(t):
        nonlocal load
        clock = time.monotonic()
        if load is None: load = bind(folder,S.cfg['light']=='night')
        f = 0 if S.cfg['still'] else round(t*BEAT)+(42 if shot=='39' else 0)
        load(f)
        print('SHORE',shot,f,round(time.monotonic()-clock,3),flush=True)
    S.live(frame)


def beach(S, ground, water):
    """Finish the travelling takes only. The opening's FLIP launch,
    wakes and the separate cached tides keep their own foam shaders."""
    if S.cfg['n'] == 'F':
        import sand
        sand.spill(S,ground)
    if water.light.sunk is not None or S.cfg['n'] not in {'A3','C','D','E','F','H','I'}:
        return
    foam = next((n for n in water.tree.nodes if n.type=='MIX_SHADER'
                 and n.inputs[2].links and n.inputs[2].links[0].from_node.type=='BSDF_PRINCIPLED'
                 and n.inputs[2].links[0].from_node.inputs['Transmission Weight'].default_value==0.),None)
    if not foam: return
    # Keep the original rolling whitecaps as occasional thicker patches.
    # At the water's edge wet sand rises by .32 per board unit.
    w = water
    original = foam.inputs[0].links[0].from_socket
    _,_,d,drift = w.chart()
    # The river and the bay also use this water sheet, on the negative
    # side of the island distance field. Leave the interior water clear.
    gap = w.m('ABSOLUTE',w.mad(w.z,3.125,d))
    x,y,_ = w.xyz(w.p)
    phase = w.mad(x,3.1,w.mad(y,4.2,w.uniform('lap')))
    run = w.m('SINE',w.mad(drift,6.,phase))
    def texture(scale, detail):
        tex = w.q('TexNoise',None,w.p,noise_dimensions='2D')
        tex.node.inputs['Scale'].default_value = scale
        tex.node.inputs['Detail'].default_value = detail
        return tex
    curl = texture(15.,1.4)
    bubbles = texture(69.,1.)
    # A narrow continuous leading edge and a much more porous trailing
    # sheet. Perturb only the seaward edge so the line stays attached.
    width = w.mad(run,.004,w.mad(curl,.025,.005))
    width = w.m('MAXIMUM',.006,w.mad(bubbles,.013,w.add(width,-.0065)))
    lip = w.ramp(gap,.002,width,.77,.0)
    cells = w.ramp(bubbles,.34,.63,.18,.93)
    fringe = w.mul(cells,w.ramp(gap,width,w.mad(width,2.3,.017),1.,0.))
    lace = w.m('MAXIMUM',lip,w.mul(fringe,w.ramp(curl,.24,.69,.28,.92)))
    lace = w.m('MAXIMUM',lace,w.mul(original,.38))
    # The controlled shoulder keeps the far shore below a pixel.
    w.link(w.mul(lace,w.ramp(w.distance,7.,23.,1.,.40)),foam.inputs[0])
    bs = foam.inputs[2].links[0].from_node.inputs
    bs['Emission Color'].default_value = (.30,.58,1.,1.)
    import kit
    night = w.q('Group',node_tree=kit.night_group())
    w.link(w.ramp(night,.52,1.,0.,.105),bs['Emission Strength'])
