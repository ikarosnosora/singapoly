"""Run from blender: python models/towel.py peep
The other three cuts are studies (square, crooked, scarf). Bake once on CPU. The shot needs only the npz, no solver, callbacks or point cache.
Lengths here are durian-local (the plinth has diameter .62).
"""
import os
import sys
import math
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if __name__ == '__main__':
    sys.path.insert(0, ROOT)
    import film
    sys.modules['towel'] = sys.modules[__name__]
import bpy
from kit import link, OUT, rgba

DIR = os.path.join(OUT, 'towel')
FIRST, LAST = -5, 74
CUTS = {
    # loom width, length, angle off the stalk, across, along, bias
    'square':   (.825, 1.41,   3,  .015, .018, .02),
    'crooked':  (.825, 1.41,  33, -.032, .042, .11),
    'peep':     (.805, 1.38,  31, -.016, .014, .074),
    'scarf':    (.825, 1.41,  79, -.025, .055, -.07),
}
SCALE = .86


def colliders(dur, act):
    """Contact samples in a frame fixed to the platform, including squash & stretch.
    Thorn roots and tips are the artist's own support data used to seat the fruit.
    Offset spheres touch just beyond the points. The curved stalk has a sloped cut.
    """
    from station import _m as m
    p = m.parts(dur)
    body = p['body']
    feet = np.array(body['support']).reshape(-1, 6)
    root, tip = feet[:, :3], feet[:, 3:]
    axis = tip / np.linalg.norm(tip, axis=1)[:, None]
    origin = np.array(m.W(0., -.30))
    rings = np.array([v.co[:] for v in p['stem'].data.vertices]).reshape(-1, 80, 3)
    knuckle = rings[[1, 4, 8, 9, 10]].mean(axis=1)
    bevel = rings[14, ::8]
    cap = rings[16].mean(axis=0)
    stalk = np.vstack([knuckle, bevel + (.5*(cap-bevel)) - [.008, .004, .012], cap])
    radii = np.r_[np.full(len(tip), .035), np.full(len(tip), .055),
                  .061, .049, .042, .044, .042, np.full(len(bevel), .034), .015]
    def world(o, pts):
        mat = np.array(o.matrix_world)
        return (pts @ mat[:3, :3].T + mat[:3, 3] - origin) / SCALE
    # Rolling brass rim. A corner must pass outside it even on the low step.
    theta = np.arange(72)*math.tau/72
    rim = np.column_stack([.282*np.cos(theta),.282*np.sin(theta),.026+theta*0])
    radii = np.r_[radii, np.full(len(rim),.037)]
    rows = []
    for f in range(FIRST, LAST+1):
        act(dur, f)
        bpy.context.view_layer.update()
        stretch = 1 + body.data.shape_keys.key_blocks['Length'].value
        deform = np.array([stretch**-.43, stretch**-.43, stretch])
        base = root*deform
        ends = base + tip*(.82+.18*deform)
        skin = np.vstack([ends-.025*axis, base-.029*axis])
        rows.append(np.column_stack([np.vstack([world(body, skin), world(p['stem'], stalk), world(p['base'], rim)]), radii]))
    return np.array(rows), origin


# Position-based dynamics. Small, fixed steps, Gauss-Seidel constraints for the
# two thread directions, more compliant bias, and bending energy on triples.
# Compile only for a re-bake (clang ships with the local command-line tools).
SOLVER = r"""
#include <cmath>
#include <vector>
#include <algorithm>
using std::vector;
struct V {
    double x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(double k)const{return {x*k,y*k,z*k};}
    double norm2()const{return x*x+y*y+z*z;}
};
struct Ball {V pos; double r;};
struct Link {int i,j; double rest,k;};
struct Bend {int i,d; double k;};
struct Pair {int i,j;};
struct Contact {int i,j; V vel;};

extern "C" void fall(int w,int h,int frames,int nb,V* p,Ball* poses,V* cache,
                     double dx,double dy,int run,int sub,double gravity,double bend,int hold){
    bool relax = run==0;
    int n=w*h;
    vector<Link> links, limit;
    vector<Bend> bends;
    vector<V> prev(p,p+n),old(n);
    vector<Ball> balls(nb);
    vector<Pair> self;
    vector<Contact> hits;
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int i=x+y*w;
        if(x) links.push_back({i,i-1,dx,.97});
        if(y) links.push_back({i,i-w,dy,.97});
        for(int d:{4,11}){
            if(x>=d)limit.push_back({i,i-d,dx*d,.68});
            if(y>=d)limit.push_back({i,i-d*w,dy*d,.68});
        }
        double diag=hypot(dx,dy);
        if(x && y) links.push_back({i,i-w-1,diag,.33});
        if(x+1<w && y) links.push_back({i,i-w+1,diag,.33});
        if(x && x+1<w) bends.push_back({i,1,bend*((y<2||y>=h-2)?2.6:1.)});
        if(y && y+1<h) bends.push_back({i,w,bend*((x<2||x>=w-2)?1.7:1.)});
    }
    double dt=1./(30*sub),gap=.86*std::min(dx,dy);
    constexpr int H=65536;
    vector<int> head(H),next(n);
    auto hash=[](int a,int b,int c){return (a+43*b+2153*c)&(H-1);};
    auto nearby=[&](V a,double r,auto fn){
        for(int z=floor((a.z-r)*20);z<=floor((a.z+r)*20);z++)
        for(int y=floor((a.y-r)*20);y<=floor((a.y+r)*20);y++)
        for(int x=floor((a.x-r)*20);x<=floor((a.x+r)*20);x++)
            for(int i=head[hash(x,y,z)];i>=0;i=next[i])fn(i);
    };
    for(int f=-run;f<frames;f++){
        // Intentional stop-motion hold. The simulation clock is stopped too,
        // so there is no snap when the fruit starts moving again.
        if(f>hold && f<=hold+5){
            std::copy(p,p+n,cache+f*n);
            std::copy(p,p+n,prev.begin());
            continue;
        }
        Ball* a=poses+std::max(f-1,0)*nb;
        Ball* b=poses+std::max(f,0)*nb;
        if(relax){
            // Reapply non-penetration and the rest metric after filtering.
            std::copy(cache+f*n,cache+(f+1)*n,p);
            a=b;
        }
        for(int s=1;s<=sub;s++){
            // Verlet, with air drag. Increase damping while the towel settles.
            double drag=relax?0.:exp(-dt*(f<0?12:10));
            std::fill(head.begin(),head.end(),-1);
            for(int i=0;i<n;i++){
                old[i]=p[i];
                p[i]=p[i]+(p[i]-prev[i])*drag;
                p[i].z-=gravity*dt*dt;
                auto q=p[i];
                int k=hash(floor(q.x*20),floor(q.y*20),floor(q.z*20));
                next[i]=head[k];head[k]=i;
            }
            hits.clear(); self.clear();
            for(int j=0;j<nb;j++){
                V dv=(b[j].pos-a[j].pos)*(1./sub);
                balls[j]={a[j].pos+dv*s,a[j].r};
                double r=a[j].r+.009;
                nearby(balls[j].pos,r,[&](int i){
                    if((balls[j].pos-p[i]).norm2()<r*r)hits.push_back({i,j,dv});
                });
            }
            for(int j=0;j<n;j++){
                nearby(p[j],gap,[&](int i){
                    if(i<j && (p[j]-p[i]).norm2()<gap*gap &&
                       (abs(i/w-j/w)>1 || abs(i%w-j%w)>1))self.push_back({i,j});
                });
            }
            for(int k=0;k<6;k++){
                for(auto q:limit){
                    V &a=p[q.i],&b=p[q.j],v=b-a;
                    double d=v.norm2();
                    if(d<=q.rest*q.rest)continue;
                    v=v*(q.k*.5*(1-q.rest/sqrt(d)));
                    a=a+v; b=b-v;
                }
                for(auto q:bends){
                    V &a=p[q.i-q.d],&c=p[q.i],&b=p[q.i+q.d];
                    V v=(a+b-c*2.)*(q.k/6);
                    a=a-v; b=b-v; c=c+v*2.;
                }
                for(int l=0,m=links.size();l<m;l++){
                    auto q=links[k%2?m-1-l:l];
                    V &a=p[q.i],&b=p[q.j],v=b-a;
                    double r=sqrt(v.norm2()+1e-18);
                    v=v*(q.k*.5*(1-q.rest/r));
                    a=a+v; b=b-v;
                }
                for(auto q:self){
                    V &a=p[q.i],&b=p[q.j],v=b-a;
                    double r=sqrt(v.norm2()+1e-18);
                    if(r<gap){v=v*(.5*(1-gap/r));a=a+v;b=b-v;}
                }
                for(auto q:hits){
                    Ball ball=balls[q.j];
                    V &x=p[q.i],v=x-ball.pos;
                    if(v.norm2()>ball.r*ball.r)continue;
                    double d=sqrt(v.norm2()+1e-18);
                    V n=v*(1./d);
                    x=ball.pos+n*ball.r;
                    if(relax)continue;
                    // Static friction then sliding; subtract the velocity of the
                    // individual thorn, not the velocity of the whole character.
                    V slip=x-old[q.i]-q.vel;
                    slip=slip-n*(slip.x*n.x+slip.y*n.y+slip.z*n.z);
                    double len=sqrt(slip.norm2()+1e-18);
                    x=x-slip*std::min(.94,1.2*(ball.r-d)/len);
                }
            }
            for(int i=0;i<n;i++)p[i].z=std::max(.009,p[i].z);
            prev.swap(old);
        }
        if(f>=0)std::copy(p,p+n,cache+f*n);
    }
}
"""


def simulate(cut, obs):
    import ctypes, tempfile, subprocess
    width, length, angle, across, along, bias = CUTS[cut]
    w, h = 43, 73
    dx, dy = width/(w-1), length/(h-1)
    y, x = np.mgrid[-.5:.5:h*1j, -.5:.5:w*1j]
    a = math.radians(angle)
    u, v = x*width+across, y*length+along
    z = .57 + bias*x + .021*np.sin(16*x+.7*y) + .012*np.cos(13*y-1.5*x)
    z += .005*np.sin(31*x+7*y+.5)*np.sin(21*y-2*x)
    grid = np.stack([u*math.cos(a)-v*math.sin(a), v*math.cos(a)+u*math.sin(a), z], 2)
    center = obs[:, :(len(obs[0])-16-72)//2, :3].mean(axis=1)[:,None,None,:]
    grid += center[0]
    cache = np.empty((len(obs), h, w, 3))
    with tempfile.TemporaryDirectory() as td:
        mac = sys.platform == 'darwin'
        lib = os.path.join(td, 'cotton.dylib' if mac else 'cotton.so')
        subprocess.run(['clang++', '-O3', '-std=c++17', *(['-dynamiclib'] if mac else ['-shared', '-fPIC']), '-x', 'c++',
                        '-', '-o', lib], input=SOLVER, text=True, check=True)
        fall = ctypes.CDLL(lib).fall
        fall.argtypes = [ctypes.c_int]*4 + [np.ctypeslib.ndpointer(np.float64, flags='C_CONTIGUOUS')]*3 + [
            ctypes.c_double, ctypes.c_double, ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_int]
        fall.restype = None
        args = w, h, len(obs), obs.shape[1], grid, obs, cache, dx, dy
        hold = 42-FIRST
        fall(*args, 34, 16, 42., .095, hold)
        # Damp rapid creases in the moving fruit's frame. Preserve motion at
        # the stalk and never reach through the hold to the following action.
        rel = cache - center
        amount = np.clip((.45-rel[:,:,:,2:])/.21,.16,1.)
        for a,b in ((0,hold+1),(hold+5,len(obs))):
            v = np.pad(rel[a:b],((2,2),(0,0),(0,0),(0,0)),mode='edge')
            smooth = (v[:-4]+v[4:]+4*(v[1:-3]+v[3:-1])+6*v[2:-2])/16
            cache[a:b] += amount[a:b]*(smooth-rel[a:b])
        # One quasi-static solve per sampled frame. No gravity or time step.
        fall(*args, 0, 7, 0., .053, hold)
    return cache


def bake(cut, obs, origin):
    import time
    start = time.time()
    c = simulate(cut, obs)
    print(cut, '%.2fs' % (time.time()-start), flush=True)
    for f in (0, 42, 47, 54, 64):
        v = c[f-FIRST]
        print(f, 'min', round(v[:,:,2].min(),3), 'center', v[len(v)//2,len(v[0])//2].round(3),
              'hem', v[0,::10,2].round(3))
    assert np.isfinite(c).all() and c[...,2].min() > 0
    assert np.all(c[42-FIRST:48-FIRST] == c[42-FIRST])
    np.savez_compressed(os.path.join(DIR,cut+'.npz'), verts=(c*SCALE+origin).astype('f'))


def weave():
    """UV swatch. R = both dyes on either side of .5, G = yarn height,
    B = cotton value. Only sample the vermilion imprint from the local reference.
    Both ends read from the hem, including the right-to-left 祝君早安.
    """
    from PIL import Image
    w, h = 1024, 1760
    rng = np.random.default_rng(96)
    def noise(n):
        field = rng.normal(size=(round(n*h/w),n)).astype('f')
        return np.array(Image.fromarray(field).resize((w,h), Image.Resampling.BICUBIC))
    y, x = np.mgrid[:h,:w].astype('f')/w
    slub = .48*noise(18)+.28*noise(70)+.42*noise(218)
    end = np.minimum(y,(h-1)/w-y)
    edge = np.minimum(x,(w-1)/w-x)
    # A denser band of warp at the selvage. Alternating yarn goes over, under.
    warp = (x*161 + .10*slub + .11*np.sin(27*y) + 1.2*np.tanh(65*(x-.033))
            + 1.2*np.tanh(65*(x-.967)))*math.pi
    weft = (y*153 + .10*noise(38) + .06*slub)*math.pi
    a,b = np.cos(warp), np.cos(weft)
    thread = np.maximum(a*a+.23*a*b, b*b-.23*a*b)
    cotton = .73+.17*thread+.065*slub+.045*noise(480)+.015*noise(5)
    relief = .25+.42*thread+.065*noise(400)+.078*slub
    # Two old fold lines, the return and two rows of short lock stitches.
    def ridge(d,r):
        return np.exp(-(d/r)**2)
    for d in [x-.49+.004*np.sin(11*y), y-.86+.006*np.cos(10*x)]:
        relief += .075*ridge(d,.009)-.043*ridge(d+.011,.005)
        cotton -= .039*ridge(d+.011,.005)
    for d,along in [(end-.021,x),(edge-.008,y)]:
        cotton -= .095*ridge(d,.003)
        relief += .19*ridge(d+.005,.004) - .19*ridge(d,.002)
        relief += .22*ridge(d,.0017)*np.maximum(np.sin(640*along),0)
    # the print of the film came from a photograph of a real towel, which is not part of this project: a picture of your own, or plain cotton
    print_ = os.path.join(ROOT, 'tex', 'towel', 'print.jpg')
    photo = Image.open(print_).convert('RGB') if os.path.isfile(print_) else Image.new('RGB', (1032, 470), 'white')
    ref = np.asarray(photo.crop((175,285,1032,470)).resize((w,221)),dtype='f')
    ink = np.clip((ref[:,:,0]-ref[:,:,1]-10)/130,0,1)
    dye = np.zeros((h,w),'f')
    dye[74:295] = ink[::-1]
    dye[-295:-74] = ink[:,::-1]
    dye -= np.clip(1.7-abs(edge-.022+.0004*slub)/.003,0,1)
    dye *= np.clip(.97+.11*slub+.10*(thread-.75),.72,1.)
    swatch = np.stack([.5+.5*dye,relief,cotton],axis=2)
    Image.fromarray(np.uint8(np.clip(swatch*255+.5,0,255)[::-1])).save(os.path.join(DIR,'cotton.png'))


def material():
    import kit
    mat = kit.mat('96 • cotton', '#F5F0DF', rough=.84, sheen=.12, spec=.2, ao=0)
    tree = mat.node_tree
    wire = tree.links.new
    add = tree.nodes.new
    tex = add('ShaderNodeTexImage')
    tex.image = kit.picture(os.path.join(DIR,'cotton.png'), (.5, .6, .92, 1.))
    tex.image.colorspace_settings.name = 'Non-Color'
    tex.extension = 'EXTEND'
    uv = add('ShaderNodeUVMap')
    wire(uv.outputs[0],tex.inputs[0])
    rgb = add('ShaderNodeSeparateColor')
    wire(tex.outputs[0],rgb.inputs[0])
    colors = add('ShaderNodeValToRGB')
    ramp = colors.color_ramp.elements
    ramp[0].color, ramp[1].color = rgba('#24345E'), rgba('#B22022')
    ramp.new(.495).color = rgba('#F6F1E3')
    ramp.new(.505).color = rgba('#F6F1E3')
    wire(rgb.outputs[0],colors.inputs[0])
    yarn = add('ShaderNodeVectorMath')
    yarn.operation = 'SCALE'
    wire(colors.outputs[0],yarn.inputs[0])
    wire(rgb.outputs[2],yarn.inputs['Scale'])
    bs = tree.nodes.get('Principled BSDF')
    wire(yarn.outputs[0],bs.inputs['Base Color'])
    bump = add('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .48
    bump.inputs['Distance'].default_value = .0016
    wire(rgb.outputs[1],bump.inputs['Height'])
    wire(bump.outputs[0],bs.inputs['Normal'])
    back = add('ShaderNodeBsdfTranslucent')
    wire(yarn.outputs[0],back.inputs[0])
    mix = add('ShaderNodeMixShader')
    mix.inputs[0].default_value = .15
    wire(bs.outputs[0],mix.inputs[1])
    wire(back.outputs[0],mix.inputs[2])
    wire(mix.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
    return mat


def make_hem(grid):
    """Turn the short ends back on themselves; extra cloth at the stitched hems."""
    def end(sign):
        row = grid[:,0] if sign==1 else grid[:,-1]
        other = grid[:,1] if sign==1 else grid[:,-2]
        tangent = np.gradient(row,axis=1)
        N = np.cross(tangent, (other-row)*sign)
        N /= np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1.e-7)
        hem = np.stack([other-.0038*N, row*.76+other*.24-.004*N, row-.003*N],1)
        return hem if sign==1 else hem[:,::-1]
    return np.concatenate([end(1),grid,end(-1)],1)


def dress(S, cut=None):
    """Using relative shape keys lets Cycles sample the moving hem during the
    shutter interval. film.make keys these values at the same time as the fruit.
    """
    cut = cut or os.getenv('TOWEL_CUT','peep')
    data = np.load(os.path.join(DIR,cut+'.npz'))['verts']
    n, h, w, _ = data.shape
    v = np.linspace(0,1,h)
    fold = np.array([0,.24,1])/(h-1)
    v = np.r_[fold[::-1],v,1-fold]
    u = np.linspace(0,1,w)
    uv = np.stack(np.meshgrid(u,v),2).reshape(-1,2)
    geo = make_hem(data).reshape(n,-1,3)
    quads = [(j,j+1,j+1+w,j+w) for i in range(len(v)-1) for j in range(i*w,i*w+w-1)]
    me = bpy.data.meshes.new('Hand towel')
    me.from_pydata(geo[0].tolist(),[],quads)
    me.update()
    layer = me.uv_layers.new()
    layer.data.foreach_set('uv',uv[np.ravel(quads)].astype('f').ravel())
    me.polygons.foreach_set('use_smooth',np.ones(len(quads),bool))
    me.materials.append(material())
    o = S.track(link(bpy.data.objects.new('Good Morning',me)))
    sub = o.modifiers.new('Cotton','SUBSURF')
    sub.levels = sub.render_levels = 2
    sub.uv_smooth = 'PRESERVE_BOUNDARIES'
    o.shape_key_add(name='Basis')
    keys = []
    for i,coords in enumerate(geo[1:],1):
        key = o.shape_key_add(name=str(FIRST+i), from_mix=False)
        key.data.foreach_set('co',coords.ravel())
        keys.append(key)
    o.cycles.use_deform_motion = True
    def at(f):
        f = max(FIRST,min(LAST,f))
        for i,key in enumerate(keys, FIRST+1):
            key.value = max(0.,1-abs(f-i))
    return o, at


if __name__ in ('towel', '__main__'):
    # film.make imports by basename, with models/ before shots/.
    from shots import towel as _shots

if __name__ == '__main__':
    from film import Stage, reset
    os.makedirs(DIR, exist_ok=True)
    reset()
    weave()
    fruit = Stage({}).piece('durian')
    obs, origin = colliders(fruit, _shots.sneak)
    for cut in sys.argv[1:] or ['peep']:
        bake(cut, obs, origin)
