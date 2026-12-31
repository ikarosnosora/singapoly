"""Sky direction for the finished film. All coordinates are fractions
from the TOP LEFT of the portrait, at the camera's starting angle.
Each cloud = (centre x, base y, width, height, haze, lean to right).
Ordered far to near. Haze 0..1 is how much air lies in front of it.
The horizon sets the end of the gradient. Sun is the warm centre (x,y),
often just off frame. Its side also sets the key on the miniature for
unkeyed daylight shots. Wind is in picture widths per second before depth
falloff, negative for leftward drift. Seed defaults to the shot number.
For example, subtract .05 from the first coordinate to move one cloud
left by 54 pixels at film size. Time is in seconds, including handles.
"""
import ctypes, functools, hashlib, math, os, random, subprocess, tempfile
from pathlib import Path
import numpy as np

# Top, high, middle, low, horizon. Shadow, skylight, sunlit, transmitted.
PALETTE = {
    'dawn': ('74ADE4 B1C9F1 EDC5DF FF9393 FFDA9E', 'A280A7 E5ABC0 FFCC97 FFF4D1'),
    'morning': ('249DDA 4CC6EA 92E2F1 D2F0E6 FFF2C9', '948CAB DAD9E4 FFF2DC FFFFF5'),
    'day': ('1066BF 1A93DD 49BEF0 97E1F5 DFF6F8', '847FA3 D5D3E1 FFF7EC FFFFFC'),
    'dusk': ('7751A1 C15B99 F77A78 FF9E58 FFDF96', '813B70 CD6083 FFA646 FFEEAC'),
    'night': ('080E36 101A4E 1E306A 413D6D 87505A', '151B42 384B88 628AC3 A7C6EB'),
    'station': ('73C5E5 A6DFEB D7EEEB F7E8CA FFE7BC', 'ACADC4 E1DCEA FFF3D7 FFFFF0'),
    'late': ('060D29 0A1336 101C46 15234E 1E2A53', '101932 20294C 394979 495E8A'),
}

def sky(hour, horizon, sun, *banks, wind=.008, seed=None):
    return dict(hour=hour, horizon=horizon, sun=sun, banks=banks, wind=wind, seed=seed)

SHOTS = {
    '6': sky('dawn',.53,(.70,.419),
             (-.05,.504,.67,.083,.40,-.04), (1.01,.498,.46,.055,.48,.06),
             (.11,.365,.68,.222,.06,.09), (1.03,.335,.52,.11,.16,.06),
             (1.03,.101,.56,.057,.45,-.08)),
    '11': sky('morning',.492,(1.05,.33),
              (.13,.409,.68,.105,.38,-.05),(1.029,.391,.48,.119,.32,.04),
              (.024,.263,.743,.289,.035,.15),(.989,.081,.43,.073,.23,-.09)),
    '22': sky('day',.463,(-.35,.04),
              (.05,.398,.62,.129,.28,-.11), (1.015,.364,.58,.109,.14,-.05),
              (.924,.289,.87,.316,.021,-.115),(.08,.119,.34,.064,.06,.08)),
    '77': sky('day',.622,(1.19,.06),
              (-.09,.51,.74,.20,.32,-.07), (1.,.554,.85,.113,.28,.095),
              (.017,.273,.805,.315,.044,.085),(.986,.07,.514,.102,.14,.07)),
    '84': sky('dusk',.47,(.10,.358),
              (.925,.412,.79,.104,.44,-.05),(-.05,.333,.395,.075,.39,.06),
              (1.009,.213,.815,.248,.026,-.065),(.015,.078,.65,.082,.12,.05),wind=-.009),
    '45': sky('night',.451,(-.25,.05),
              (.01,.335,.65,.115,.62,.02), (1.,.292,.70,.159,.27,-.06),
              (.035,.03,.56,.096,.50,-.11),wind=.004),
    '12': sky('morning',.36,(1.04,.23), (1.03,.29,.83,.29,.10,-.06)),
    '13': sky('morning',.253,(-.05,.131),
              (.099,.193,.50,.061,.53,-.07),(.969,.197,.74,.214,.095,-.085),
              (.01,.051,.41,.058,.18,.04)),
    '21': sky('day',.35,(-.19,.12),(.05,.29,.75,.30,.12,.15)),
    '24': sky('day',.43,(-.12,.07),
              (.08,.374,.52,.121,.27,.06),(.86,.349,.69,.144,.28,-.11),
              (.014,.234,.80,.27,.05,-.125),(1.02,.118,.43,.095,.14,.04)),
    '26': sky('day',.458,(-.35,.04),
              (.02,.386,.54,.123,.3,-.06),(.85,.369,.62,.161,.25,.08),
              (.89,.259,.84,.296,.035,-.12),(-.015,.13,.45,.094,.10,-.02)),
    '29': sky('dusk',.446,(.92,.315),
              (.89,.367,.65,.099,.30,-.13),(.01,.397,.81,.189,.36,.05),
              (.095,.256,.81,.29,.02,.065),(.984,.097,.68,.111,.11,-.14)),
    '31': sky('day',.268,(-.27,.10),
              (-.045,.202,.485,.099,.35,.08),(.918,.201,.875,.248,.061,-.077)),
    '33': sky('day',.535,(1.05,.12),
              (-.147,.451,.62,.175,.49,.06),(1.032,.427,.585,.112,.39,.09),
              (.954,.256,.859,.272,.064,-.12),(.03,.096,.46,.085,.094,.025)),
    '36': sky('day',.467,(-.35,.14),
              (.101,.385,.629,.088,.44,-.073),(1.035,.363,.633,.144,.3,.07),
              (.001,.242,.775,.311,.05,.15),(1.003,.098,.565,.1,.135,-.096)),
    '38': sky('day',.456,(-.15,.04),
              (.994,.38,.639,.130,.33,.066),(-.055,.385,.862,.091,.505,-.064),
              (.003,.249,.855,.298,.06,.122),(.912,.082,.48,.093,.125,.048)),
    '60': sky('day',.383,(-.29,.04),
              (.14,.318,.64,.124,.3,.09),(.81,.324,.595,.078,.36,-.075),
              (.86,.253,.73,.272,.03,.065),(.065,.088,.47,.095,.16,-.1)),
    '75': sky('day',.54,(1.07,.05),
              (.08,.446,.62,.159,.29,.07),(1.01,.472,.62,.102,.44,-.075),
              (-.05,.304,.89,.311,.04,.14),(.94,.154,.48,.089,.08,-.047)),
    '79': sky('day',.41,(-.12,.06),(.08,.338,.49,.117,.21,.07),(.93,.32,.87,.328,.04,-.095)),
    '53': sky('dawn',.25,(.76,.17),(.09,.22,.72,.206,.19,.06),(.98,.129,.42,.066,.35,.05)),
    '43-on': sky('night',.265,(-.08,.07),(.99,.18,.71,.144,.41,-.08),seed=43),
    '68': sky('station',.32,(1.2,.19),(.045,.124,.52,.089,.44,.12),seed=68),
    '73': sky('late',.53,(.84,.16),(.96,.24,.75,.094,.85,.083),seed=73),
}
# 38/39 are one continuous take. Keep the two 43 views and the two
# station set-ups aligned. The towel scene plays inside a closed black box.
SHOTS['39'] = dict(SHOTS['38'],seed=38)
SHOTS['43-off'] = SHOTS['43-on']
SHOTS['70'] = SHOTS['72'] = SHOTS['68']
SHOTS['82'] = SHOTS['73']

def updrafts(seed, height, t):
    """One set of connected buoyant plumes rising at different speeds from
    a broken shelf. A taller formation has more levels of convection."""
    rng = random.Random(seed)
    r = rng.uniform
    peak = r(-.17,.17)
    balls = []
    # Horizontal base. Thin detached threads break away on its ends.
    for i in range(8):
        x = (i-3.5)*.116+r(-.026,.026)
        radius = min(.17,.58*height)*r(.66,1.18)*(1-1.1*abs(x))
        balls.append((x,r(.42,.85)*radius,r(-.08,.08),radius))
    for i in range(8):
        h = (i + .85)/8
        radius = min(.202,.44*height)*r(.69,1.09)*(1.17-.42*h)
        x = peak+(1-h)*r(-.25,.25)+.048*math.sin(h*8+seed)
        balls.append((x, radius*.61+h*(height-1.61*radius),r(-.075,.075),radius))
    for i in range(8):
        x,y,z,rad = balls[rng.randrange(5,16)]
        a = r(-2.8,2.8)
        radius = rad*r(.31,.77)
        balls.append((x+rad*math.sin(a),max(.42*radius,y+rad*math.cos(a)*.92),z-rad*r(.32,.81),radius))
    for x,y,z,rad in balls:
        lift = r(.003,.016)*t
        yield x, y*(1+lift), z, rad*(1+lift*.72)

@functools.lru_cache(None)
def renderer():
    """Build once per source change on the render host. No Python CUDA
    packages or pre-baked textures needed. Parallel lanes publish atomically."""
    src = Path(__file__).with_name('cumulus.cu')
    cache = src.parents[1]/'out'/'sky-cache'
    cache.mkdir(parents=True, exist_ok=True)
    path = cache/('cumulus-'+hashlib.sha256(src.read_bytes()).hexdigest()[:16]+'.so')
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=cache) as d:
            tmp = Path(d)/'sky.so'
            subprocess.run([os.environ.get('NVCC', '/usr/local/cuda/bin/nvcc'),'-O3','--use_fast_math','-arch=native',
                            '--shared','-Xcompiler=-fPIC',str(src),'-o',str(tmp)],check=True)
            os.replace(tmp,path)
    fn=ctypes.CDLL(str(path)).clouds
    fn.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p]
    fn.restype=ctypes.c_char_p
    return fn

def colors(key):
    return np.array([list(bytes.fromhex(a)) for a in key.split()],np.float32)/255

def render(n,w,h,t,dx=0.,dy=0.,zoom=1.):
    """Return float display RGB from the top down. Pan and tilt in frame
    fractions keep the banks on the horizon through a camera move."""
    import cv2
    from scipy.interpolate import PchipInterpolator
    shot=SHOTS[n]
    hour=shot['hour']
    seed=shot['seed'] or int(n.split('-')[0])
    dawn=hour=='dawn'
    warm=hour in ('dawn','dusk')
    night=hour in ('night','late')
    rng=random.Random(seed)
    px=lambda x: .5+(x-.5)*zoom+dx
    py=lambda y: .5+(y-.5)*zoom+dy
    sunx,suny=shot['sun']
    y=((np.arange(h,dtype='f4')+.5)/h)[:,None]
    x=((np.arange(w,dtype='f4')+.5)/w)[None,:]
    u=(y[:,0]-py(0))/(zoom*shot['horizon'])
    rows=PchipInterpolator([0,.255,.54,.78,1],colors(PALETTE[hour][0]))(u.clip(0,1)).astype('f4')
    a=np.ones((h,w,4),'f4')
    a[:,:,:3]=rows[:,None]
    d2=((x-px(sunx))**2+((y-py(suny))*h/w)**2)/(zoom*zoom)
    def haze(color,k):
        a[:,:,:3]+=(colors(color)-a[:,:,:3])*k[...,None]
    if warm:
        haze('FFBB64' if not dawn else 'FFD1A8',.65*np.exp(-d2*4))
        haze('FFF2BE',.78*np.exp(-d2*26))
        if dawn: haze('FFFEF1',.98*np.clip((.00155-d2)*2300,0,1))
    elif not night:
        haze('FFF5DC',.26*np.exp(-d2*2.95))
    else:
        haze('88B6F2',.13*np.exp(-d2*5))
    if n=='13':
        # Looking down the cable. Merge the last slice of warm air into
        # the coastal water, even where the sea ends behind the ships.
        v=np.clip((y-py(shot['horizon']-.043))/(zoom*.041),0,1)
        haze('A8D9DB',v*v*(3-2*v)*.78)
    if n=='6':
        # The same float image feeds the water's grazing-angle emission.
        # Over the horizon, a few long ribbons of peach and lilac reflected
        # between the troughs. Wave position follows the rising camera.
        level=py(shot['horizon'])
        band=((y-level)/zoom)
        horizon=np.clip(band/.053,0,1)
        haze('78B6D9',.94*horizon)
        haze('37789D',.8*np.clip((band-.06)/.22,0,1))
        ripple=np.random.default_rng(6).standard_normal((480,96),dtype='f4')
        waves=cv2.remap(ripple,np.broadcast_to((x-dx)*42,(h,w)).copy(),
                        np.broadcast_to(band*760+9*t,(h,w)).copy(),cv2.INTER_CUBIC,
                        borderMode=cv2.BORDER_WRAP)
        flare=np.exp(-((x-px(sunx))/(.065*zoom))**2)
        shine=np.clip(.56+waves*.64,0,1)*horizon
        haze('FFF5C8',flare*(.13*horizon+.84*shine))
    if hour=='night':
        for i in range(19):
            sx=px(rng.uniform(-.3,1.3))
            sy=py(rng.uniform(-.02,.27))
            radius=rng.uniform(1.3e5,4e5)
            strength=rng.uniform(.17,.49)
            X,Y=round(w*sx),round(h*sy)
            if -12<X<w+12 and -12<Y<h+12:
                # Evaluate only a small patch around each unresolved star.
                sl = np.s_[max(Y-12,0):Y+13,max(X-12,0):X+13]
                star=np.exp(-((x[:,sl[1]]-sx)**2+((y[sl[0]]-sy)*h/w)**2)*radius)
                part=a[sl][:,:,:3]
                part+=(colors('E3F4FF')-part)*(strength*star[...,None])
    # Feathering high over the sea, stretched by the stronger upper wind.
    # It moves with the same lens as the lower, much denser banks.
    if hour not in ('station','late','night'):
        field=np.random.default_rng(seed+205).standard_normal((128,128),dtype='f4')
        xx,yy=np.meshgrid((x.ravel()-px(0))/zoom-.002*t,(y.ravel()-py(0))/zoom)
        def breeze(u,v):
            return cv2.remap(field,u,v,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
        vv=yy+.085*xx+.018*breeze(xx*2.8,yy*4.4)+.003*breeze(xx*11,yy*20)
        threads=sum(k*breeze(xx*f,vv*f*6) for f,k in ((3,.54),(7,.27),(16,.13),(38,.08),(78,.04)))
        alpha=np.clip(threads-.13,0,1)*np.clip(.69-yy*1.45,0,1)
        haze('FFD5A4' if warm else 'F1F8FF',alpha*(.26 if warm else .20))
    # Distant, small cumulus half lost in warm humid air.
    far=[]
    if hour not in ('station','late'):
        xx=-.25
        while xx<1.3:
            width=rng.uniform(.21,.48)
            far.append((xx,shot['horizon']-rng.uniform(.018,.058),width,width*rng.uniform(.088,.191),rng.uniform(.57,.78),rng.uniform(-.15,.15)))
            xx+=width*rng.uniform(.66,1.04)
    banks=[]
    for i,(cx,base,width,tall,fog,lean) in enumerate([*far,*shot['banks']]):
        s=seed*157+13*i
        speed=shot['wind']*(1-fog)*(.52+width)
        height=tall*h/(width*w)
        banks.append([px(cx+speed*t),py(base),width*zoom,height,fog,(s*.618034)%1,lean,t,
                      *(u for cell in updrafts(s,height,t) for u in cell)])
    if banks:
        direct=np.array([1 if sunx>.5 else -1,(-.12 if dawn else .23) if warm else .66,
                         1.10 if warm else 1.6 if night else -.17],'f4')
        light=np.array([*(direct/np.linalg.norm(direct)),*colors(PALETTE[hour][1]).ravel(),warm,night],'f4')
        b=np.ascontiguousarray(banks,'f4')
        assert b.shape[1]==104
        # Distant banks melt in the haze. Keep the scalloping on the
        # sunward rim of the closer towers in the full-size negative.
        split=len(far)
        for distant,layer in [(True,b[:split]),(False,b[split:])]:
            if not len(layer): continue
            error=renderer()(a.ctypes.data,w,h,len(layer),layer.ctypes.data,light.ctypes.data)
            if error: raise RuntimeError(error.decode())
            if distant:
                a=cv2.GaussianBlur(a,(0,0),max(.7,w/315))
    # Modest lens diffusion. Soften sub-pixel erosion without melting the rims.
    return cv2.GaussianBlur(a[:,:,:3],(0,0),max(.55,w/1330))

if __name__=='__main__':
    import sys,time
    from PIL import Image
    out=Path('out/sky-study')
    out.mkdir(exist_ok=True)
    for n in sys.argv[1:]:
        start=time.monotonic()
        a=render(n,1080,1920,.88)
        print('SKY',n,time.monotonic()-start,flush=True)
        Image.fromarray((a[:1170]*255+.5).astype('uint8')).save(out/(n+'.jpg'),quality=97,subsampling=0)
