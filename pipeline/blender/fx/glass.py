"""Plate lighting and optics for GL2. The cache contains no colour or camera data."""
from functools import lru_cache
from pathlib import Path
import json
import struct
import zlib
import cv2
import numpy as np

RANGES = {'duck':(0,107),'mouth':(0,77),'falls':(0,95)}
W,H = 1080,1920


def _read(base,name,frame):
    raw = (Path(base)/name/f'{frame:04d}.wet').read_bytes()
    magic,f,w,h = struct.unpack_from('<4sHHH',raw)
    if magic!=b'GL2\0' or f!=frame or w*16!=h*9:
        raise ValueError('Wrong GL2 glass pass or frame')
    planes = np.frombuffer(zlib.decompress(raw[10:]),'u1').reshape(2,h,w)
    q = planes.transpose(1,2,0).copy().view('<u2').reshape(h,w)
    np.cumsum(q,dtype='u2',out=q,axis=1)
    depth,cap = (q&32767).astype('f')/256, (q>>15).astype('f')
    # In the initial duck bake the parent caps recaptured the smallest
    # satellites on the next tick. Pinned remnants of those tracks are
    # supplied as sparse geometry, shaded by exactly the same optics.
    trails = Path(base)/name/'trails.json'
    if name=='duck' and 19<=frame<=81 and trails.is_file():
        meta = json.loads((trails.parent/'index.json').read_text())
        if meta.get('revision',1)==1:
            for t,x,y,r,life in json.loads(trails.read_text())['drops']:
                a = frame-t
                if 0<=a<life:
                    rad = r*min(1.,.48+.48*a,(life-a)/7)
                    _satellite(depth,cap,x,y+.055*a,rad)
    return depth,cap


def _satellite(depth,cap,x,y,r):
    if r<1.4:
        return
    s = depth.shape[1]/W
    x0,x1 = max(0,int(s*(x-2*r))),int(s*(x+2*r))+1
    y0,y1 = max(0,int(s*(y-2*r))),int(s*(y+2*r))+1
    u = ((np.arange(x0,x1,dtype='f')+.5)/s-x)/r
    v = ((np.arange(y0,y1,dtype='f')[:,None]+.5)/s-y)/r
    z = np.maximum(0,1-(u+.15*v)**2-(v*.86)**2)
    sag = cv2.GaussianBlur(r*.52*z,(3,3),.63)
    region = np.s_[y0:y1,x0:x1]
    cap[region][sag>depth[region]] = 1
    np.maximum(depth[region],sag,out=depth[region])


def _smooth(lo,hi,x):
    a = np.clip((x-lo)/(hi-lo),0,1)
    return a*a*(3-2*a)


def _ship_lights(pic,frame,strength):
    # A2's dry plate contains bright, slanted amber shutter streaks on the
    # freighters. At impact their hulls disappear into the crest. Spread the
    # narrow highlights into the spray without blurring the horizon or sky.
    t = 2*(frame//2)
    scale = pic.shape[1]/W
    line = 880-12*t-.23*t*t
    y0,y1 = int((line-64)*scale),int((line+76)*scale)
    band = pic[y0:y1].astype('f')
    if not band.size:
        return pic
    b,g,r = cv2.split(band)
    amber = r-b
    sigma = max(.8,6*scale)
    peak = amber-cv2.GaussianBlur(amber,(0,0),sigma)
    select = ((r>208)&(r-g>20)&(g-b>15)&(peak>14)).astype('f')
    if select.sum()<130*scale*scale:
        return pic
    radius = 2*max(1,round(5*scale))+1
    select = cv2.dilate(select,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(radius,radius)))
    select = cv2.GaussianBlur(select,(0,0),max(.7,2.4*scale))
    haze = cv2.GaussianBlur(band,(0,0),sigma*1.4,sigmaY=sigma*.92)
    amount = min(1.,strength)*float(_smooth(26,17,frame))
    out = pic.copy()
    out[y0:y1] = np.rint(band+(haze-band)*(amount*select[:,:,None])).astype('u1')
    return out


def _light(pic):
    # A bright compact patch beats a large, slightly dimmer cloud. When
    # outside the frame its direction tends to that of the brightest sky.
    env = cv2.resize(pic,(72,128),interpolation=cv2.INTER_AREA)
    env = cv2.GaussianBlur(env,(5,5),1.05)
    luma = cv2.cvtColor(env,cv2.COLOR_BGR2GRAY).astype('f')
    score = luma - np.arange(128,dtype='f')[:,None]*.065
    weights = np.exp((score-score.max())/2.1)
    weights /= weights.sum()
    sun_x = float(weights.sum(0)@np.arange(72)+.5)*15
    sun_y = float(weights.sum(1)@np.arange(128)+.5)*15
    sun = np.sum(env*weights[:,:,None],axis=(0,1))
    return cv2.GaussianBlur(env,(11,11),2.4),sun_x,sun_y,sun


def _optics(h,bead,x,y,gx,gy,light,strength,name,frame):
    # Backtrace the camera ray from water (1.333) to air. For a slope g
    # sin(i)=g/sqrt(1+g^2); evaluate tan(asin(n sin i)-i) algebraically.
    # Limit the transmitted cone at grazing incidence, then let Fresnel and
    # partial pupil occlusion take over on the steep face of the meniscus.
    g2 = gx*gx+gy*gy
    slope = np.sqrt(g2+1e-8)
    cos_i = 1/np.sqrt(1+g2)
    cos_t = np.sqrt(np.maximum(.014,1-1.333**2*g2/(1+g2)))
    c = 1.333*cos_i
    bend = (c-cos_t)/(cos_t+c*g2)
    # At a bead the pupil sees a wider part of the scene, upside down.
    # Blend smoothly between the local incident direction and the optical
    # axis. Use a finite field of view rather than repeating the horizon.
    pupil = (.15+.32*_smooth(0,8,h))*bead
    f = (1760+445*bead)*strength
    dx = (540-x)*pupil+gx*bend*f
    dy = (960-y)*pupil+gy*bend*f
    fresnel = .0204+.9796*(1-cos_t)**5
    rim = _smooth(.56,1.38,slope)
    fresnel = np.minimum(.89,fresnel+.27*rim)
    mass = _smooth(.025,2.3,h)
    mask = (mass*(.48+.52*_smooth(.06,3.1,h)))*min(1.,strength)
    mask *= bead+(1-bead)*_smooth(.45,12,h)
    blur = 1.6+(1-bead)*(4.1+.17*h)+4.5*rim
    sx,sy = light
    # Half vector of the view and the concentrated source. Small local
    # curvature changes split the highlights across coalescing drops.
    ux,uy = (sx-x)/1270.,(sy-y)/1420.-.13
    il = 1/np.sqrt(.002+ux*ux+uy*uy)
    key_x,key_y = ux*il,uy*il
    incidence = -(gx*key_x+gy*key_y)/(slope+.001)
    tilt = .49+.19*bead+.085*np.sin(.08*h+.006*x-.002*y)
    tx,ty = tilt*key_x,tilt*key_y
    err = (gx+tx)**2+(gy+ty)**2
    glint = (6.2*np.exp(-err/.0056)+.49*np.exp(-err/.029))*_smooth(.18,.41,slope)
    glint *= (.70+.29*np.sin(.104*h+.007*x+.002*y))*(.42+.58*bead)
    # Short, brighter facets riding along the curved sun-facing crest.
    glint += (1-bead)*.59*np.exp(-((slope-.82)**2/.035+(1-incidence)**2/.015))
    if name=='duck':
        # At the lit lip the weak film and the dry plate converge. Isolated
        # convex heads still carry bright, sharply focused points of light.
        film = 1-bead
        mass = _smooth(4,25,h)
        weak = film*(1-mass)
        bright = _smooth(-.4,.7,incidence)
        mask *= 1-weak*(.33+.58*bright)
        fresnel *= 1-weak*.67
        rim *= 1-weak*.86
        glint *= 1-weak*.62
        late = float(_smooth(13,26,frame))
        clear = _smooth(300,130,np.abs(x-540))*late
        mask *= 1-.96*clear
        mask *= 1-late*(.035+.29*(1-_smooth(1,6,h)))
        glint *= 1-.52*late
        rim *= 1-.36*late
        fresnel *= 1-.26*late
    if name=='mouth':
        weak = (1-bead)*(1-_smooth(5,25,h))
        mask *= 1-.58*weak
        fresnel *= 1-.64*weak
        glint *= 1-.65*weak
        rim *= 1-.8*weak
    return dx,dy,mask,blur,fresnel,glint,incidence,rim


@lru_cache(maxsize=2)
def _pinning_map(h,w):
    # Nonuniform wetting binds a running drop unevenly. The pattern is
    # fixed on the glass. No random numbers depend on request order or time.
    g = np.random.default_rng(1129)
    v,u = np.indices((h,w),dtype='f')
    for rows,cols,dx,dy in ((20,13,5,8),(47,29,1.65,2.25)):
        field = g.standard_normal((rows,cols,2)).astype('f')
        field = cv2.resize(field,(w,h),interpolation=cv2.INTER_CUBIC)
        u += field[:,:,0]*(w/W*dx)
        v += field[:,:,1]*(h/H*dy)
    return cv2.convertMaps(u,v,cv2.CV_16SC2)


def _wide(a,sigma):
    # Large capillary footprints only need the low frequencies.
    h,w = a.shape
    small = cv2.resize(a,(w//5,h//5),interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(small,(0,0),sigma*w/(5*W)),(w,h),interpolation=cv2.INTER_CUBIC)


def _relax(depth,bead,late):
    """Retract the pointed rear of a running drop towards its centre of volume."""
    h,w = depth.shape
    scale = w/W
    _,labels,stats,_ = cv2.connectedComponentsWithStats(((depth>1.)&(bead>.5)).astype('u1'))
    for i,(left,top,bw,bh,area) in enumerate(stats[1:],1):
        # Blends at the boundary of the picture and as a drop disintegrates.
        # Tiny satellites and long broken threads keep their baked shapes.
        r = float(np.sqrt(area/np.pi))
        boundary = min(left,top,w-left-bw,h-top-bh)
        amount = float(late*_smooth(7,19,r/scale)*_smooth(0,1,boundary/r)
                       *_smooth(4,2.7,max(bw,bh)/r))
        if amount<.005:
            continue
        pad = int(r*.7)+1
        roi = np.s_[max(0,top-pad):top+bh+pad,max(0,left-pad):left+bw+pad]
        inside = labels[roi]==i
        z = depth[roi]
        mass = cv2.moments(z*inside)
        cx,cy = mass['m10']/mass['m00'],mass['m01']/mass['m00']
        y,x = np.indices(z.shape,dtype='f')
        x,y = (x-cx)/r,(y-cy)/r
        # Water pressure opposes elongation and retains a little shear.
        shear = np.clip(2*mass['mu11']/(mass['m00']*r*r),-.22,.22)
        stretch = np.clip(1+.28*(bh/bw-1),.86,1.24)
        q = np.clip(1-((x-shear*y)*stretch)**2-(y/stretch)**2,0,1)
        dome = (.53*r/scale)*(np.sqrt(.25+q)-.5)*1.618
        blend = .69*amount
        mixed = (1-blend)*z+blend*dome
        mixed = np.maximum(0,mixed-1.24*amount)
        take = inside | ((dome>0)&(labels[roi]==0))
        z[take] = mixed[take]
        bead[roi][take] = (mixed[take]>.1)
    return cv2.GaussianBlur(depth,(0,0),max(.7,2.25*late*scale))


def _surface(base,name,frame,shape):
    depth,bead = _read(base,name,frame)
    h,w = shape
    if (name=='duck' and frame<29) or (name=='falls' and frame<20):
        # The broad, slowly receding concave film has a smaller contact
        # angle than a cap. The unresolved film drains first at the foot
        # of the glass. Roll off its *height* before deriving the normals.
        hd,wd = depth.shape
        rows = np.arange(hd,dtype='f')[:,None]*(H/hd)
        drain = _smooth(1050,1810,rows)*float(_smooth(4,12,frame)) if name=='duck' else 0.
        wet = 1-cv2.GaussianBlur(bead,(0,0),3.5*wd/W)
        thick = cv2.GaussianBlur(depth,(0,0),(10 if name=='duck' else 7)*wd/W)
        # Broad folds preserve a smooth contact angle. The bulge under
        # a thick tongue rolls light over a wider area than a weak neck.
        shoulder = cv2.GaussianBlur(depth,(0,0),18*wd/W)
        bulge = _smooth(6,27,shoulder)
        depth += (thick-depth)*wet*(.50+.42*drain)
        depth += (shoulder-depth)*wet*(.16+.47*bulge)
        depth += wet*bulge*np.maximum(0,thick-shoulder)*.72
        depth *= 1-.86*drain*wet
    if name=='duck' and frame<18:
        # A convex fingertip has water close by but air on three sides.
        # Gather the remaining liquid there. In the intervening saddles
        # allow the surface to taper over a much wider footprint.
        near = _wide(_smooth(1,8,depth),19)
        far = _wide(_smooth(1,8,depth),74)
        head = _smooth(.015,.31,near-far)*_smooth(.8,.4,far)
        lip = _smooth(.96,.38,far)*_smooth(.025,.32,near)
        edge = wet*float(_smooth(18,12,frame))
        flat = _wide(depth,33)
        depth += edge*lip*(flat-depth)*(.77-.65*head)
        depth *= 1+edge*lip*(1.43*head-.50)
        bead = np.maximum(bead,.64*head*lip*edge)
    if name=='duck' and frame>13:
        # Relax the elongated rear contact angle as the sheet lets go.
        # Retain small satellite drops and the bulbous end of each runner.
        late = float(_smooth(13,25,frame))
        depth = _relax(depth,bead,late)
    if name=='mouth' and frame<36:
        # Let the radial rivulets feather across their width as the jet
        # accelerates. The steep pair of walls no longer images twice.
        broad = _wide(depth,17)
        wet = 1-cv2.GaussianBlur(bead,(0,0),2.7*depth.shape[1]/W)
        depth += (broad-depth)*wet*.67*float(_smooth(36,26,frame))
    maps = _pinning_map(*depth.shape)
    depth,bead = (cv2.remap(a,*maps,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
                  for a in (depth,bead))
    # Differentiate the native height grid before resampling. Differentiating
    # an enlarged height map would put interpolation ripples inside the lens.
    k = depth.shape[1]/(32.*W)
    gx = cv2.Scharr(depth,cv2.CV_32F,1,0,scale=k)
    gy = cv2.Scharr(depth,cv2.CV_32F,0,1,scale=k)
    bead = cv2.GaussianBlur(bead,(0,0),2.8*depth.shape[1]/W)
    depth,gx,gy,bead = (cv2.resize(a,(w,h),interpolation=cv2.INTER_LINEAR)
                        for a in (depth,gx,gy,bead))
    iy,ix = np.where(depth>.025)
    x,y = (ix.astype('f')+.5)*(W/w)-.5,(iy.astype('f')+.5)*(H/h)-.5
    return iy,ix,depth[iy,ix],bead[iy,ix],x,y,gx[iy,ix],gy[iy,ix]


def passes(frame,name,base,strength=1.):
    """Dense diagnostic maps use a nominal upper-right light without a plate."""
    maps = {k:np.zeros((H,W),'f') for k in ('mask','thickness','blur','fresnel','highlight','matte')}
    maps['offset'] = np.zeros((H,W,2),'f')
    if RANGES[name][0]<=frame<=RANGES[name][1]:
        iy,ix,h,b,x,y,gx,gy = _surface(base,name,frame,(H,W))
        dx,dy,m,blur,F,key,_,_ = _optics(h,b,x,y,gx,gy,(780,490),strength,name,frame)
        maps['offset'][iy,ix,0],maps['offset'][iy,ix,1] = dx,dy
        for k,v in zip(('mask','thickness','blur','fresnel','highlight'),(m,h,blur,F,key.clip(0,1))):
            maps[k][iy,ix] = v
    return maps


def _sample(pic,x,y):
    # Sample in rows because remap dimensions must be less than 32767.
    h,w = pic.shape[:2]
    n = x.size
    cols = min(n,2048)
    shape = ((n+cols-1)//cols,cols)
    def coord(a,s):
        return np.resize((a+.5)*s-.5,shape)
    return cv2.remap(pic,coord(x,w/W),coord(y,h/H),cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REFLECT_101).reshape(-1,3)[:n].astype('f')


def _pupil(layer,name,frame):
    h,w = layer.shape[:2]
    s = w/W
    # Integrate premultiplied light and coverage together. Fast fluid has a
    # short directional shutter; the pinned drops see only near-field focus.
    if name=='duck' and frame<6:
        length = (46,42,33,23,12,5)[frame]*s
        kernel = np.zeros((2*int(length/2)+3,2*int(length*.19)+3),'f')
        a,b = kernel.shape
        cv2.line(kernel,(1,a-2),(b-2,1),1.,2)
        layer = cv2.filter2D(layer,-1,kernel/kernel.sum())
    if name=='duck' and 7<=frame<19:
        length = max(1,int(16*s*_smooth(6,14,frame)*_smooth(19,14,frame)))
        layer = cv2.blur(layer,(1,length))
    if name=='falls' and frame<19:
        length = max(1,int(s*27*_smooth(19,8,frame)))
        layer = cv2.blur(layer,(1,length))
    if name=='mouth' and frame<36:
        y,x = np.indices((h,w),dtype='f')
        q = .028*float(_smooth(36,19,frame))
        # Factor 27 shutter samples into three 3-tap radial blurs. Five
        # widely spaced taps would print separate edges against the sky.
        for a in (1,3,9):
            dx,dy = (a*q/13)*(x-w*.5),(a*q/13)*(y-h*.52)
            plus = cv2.remap(layer,x+dx,y+dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            minus = cv2.remap(layer,x-dx,y-dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            layer = (plus+minus+layer)*(1/3)
        # The velocity of the jet varies across the pupil. Integrate a
        # short angular spread as well, so the two sides of a stream do
        # not resolve into parallel dark lines against the stone.
        spread = .039*float(_smooth(32,17,frame))
        if spread:
            for a in (1,3):
                dx,dy = (a*spread/4)*(y-h*.52),(a*spread/4)*(w*.5-x)
                plus = cv2.remap(layer,x+dx,y+dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
                minus = cv2.remap(layer,x-dx,y-dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
                layer = (plus+minus+2*layer)*.25
    focus = 1.52
    if name=='mouth':
        focus += 2.45*float(_smooth(35,22,frame))
    if name=='duck':
        focus += .54*float(_smooth(13,25,frame))
    return cv2.GaussianBlur(layer,(0,0),max(.54,s*focus))


# When the film (not the drops) has run off: first and last tick of its going. Without it single squiggles of rim stay behind.
WARM = True
RUNOFF = {'falls':(9,19),'mouth':(12,30),'duck':(26,60)}
LUM = np.array([.0722,.7152,.2126],'f')


def _clear(light,m,pic,fine,x,y,z,b,inc,rim,sun,name,frame):
    """Clear water: the edge is a thin light bead on the side of the lamp and hardly a shade on the other.
    Nothing gets darker than 84 to 92 % of the picture right behind it, whatever the wall reflects or bends in (the first splash of the duck excepted)."""
    first = light,m
    soft = cv2.GaussianBlur(fine,(0,0),2.2)
    behind = _sample(soft,x,y)
    # drops over open water belong to it: most of their colour comes from what surrounds them
    own = (.62 if name=='duck' and frame>10 else .30)*b
    Lb,Ll = behind@LUM+1e-3, light@LUM+1e-3
    local = behind*(Ll/Lb)[:,None]
    light = light+(local-light)*own[:,None]
    edge = np.clip(rim*1.35,0,1)
    least = (.84+.08*edge)*Lb
    if name=='duck' and WARM:
        # Against the evening sky a drop is a little lamp: it takes the colour of what glows behind it and is never greyer or darker than that.
        up = _smooth(105,185,Lb)*_smooth(-1,7,frame)
        warm = behind*(np.maximum(Ll,Lb)/Lb)[:,None]
        light = light+(warm-light)*(.66*up)[:,None]
        Ll = light@LUM+1e-3
        least = least+(1.01*Lb-least)*up+(.95*Lb-least)*(1-up)*_smooth(3,11,frame)
    t = np.clip((least-Ll)/np.maximum(Lb-Ll,1e-3),0,1)
    light = light+(behind-light)*t[:,None]
    # the bead is broken: it comes and goes along the edge
    n = .5+.5*np.sin(x*.021+1.7*np.sin(y*.013+frame*.05))*np.sin(y*.017-x*.009+2.1)
    bead = edge*_smooth(.42,.95,inc)*_smooth(.22,.80,n)*(.55+.45*b)
    glow = .5*behind+.5*np.maximum(sun,behind)
    light = light+np.maximum(glow*1.12-light,0)*(.62*bead)[:,None]
    # the shaded side of an edge is nearly not there
    m = m*(1-.55*edge*(1-_smooth(.35,.75,inc)))
    if name=='duck':      # the first splash keeps its body
        k = .40+.60*float(_smooth(8,16,frame))
        light,m = first[0]+(light-first[0])*k, first[1]+(m-first[1])*k
    a,e = RUNOFF[name]
    return light,m*(1-(1-b)*float(_smooth(a,e,frame)))


def apply(pic,frame,name,base,strength=1.):
    h,w = pic.shape[:2]
    if abs(w/h-9/16)>.003:
        raise ValueError('glass plate must be upright 9:16')
    if strength<=0:
        return pic
    # Do the optics at up to the native height resolution. The finite pupil
    # already removes detail finer than this. Dry picture pixels stay exact.
    width = min(720,w)
    height = round(width*16/9)
    iy,ix,z,b,x,y,gx,gy = _surface(base,name,frame,(height,width))
    if len(iy)==0:
        return pic
    if name=='duck' and frame<26:
        pic = _ship_lights(pic,frame,strength)
    env,sx,sy,sun = _light(pic)
    dx,dy,m,blur,F,key,inc,rim = _optics(z,b,x,y,gx,gy,(sx,sy),strength,name,frame)
    # Outside the available plate gradually resolve to broad reflected light.
    u,v = x+dx,y+dy
    over = np.maximum(np.abs(u-540)-540,np.abs(v-960)-960)
    outside = _smooth(0,320,over)
    u = u-np.sign(u-540)*np.maximum(np.abs(u-540)-540,0)*.72
    v = v-np.sign(v-960)*np.maximum(np.abs(v-960)-960,0)*.72
    fine = cv2.resize(pic,(360,640),interpolation=cv2.INTER_AREA)
    coarse = cv2.resize(fine,(90,160),interpolation=cv2.INTER_AREA)
    fine = cv2.GaussianBlur(fine,(5,5),.68)
    coarse = cv2.GaussianBlur(coarse,(7,7),1.06)
    direct = _sample(fine,u,v)
    direct += (_sample(coarse,u,v)-direct)*np.maximum(outside,_smooth(1,12,blur))[:,None]
    sky = _sample(env,540-670*gx,960-1060*gy)
    # Reflect sky and housing into the steep wall, weighting the shadowed
    # side more heavily. In the thin film this term vanishes with the slope.
    shadow = _smooth(.16,.92,np.sqrt(gx*gx+gy*gy))*(.23-.22*inc)
    transmit = (1-F)*(1-.14*_smooth(0,40,z))*(1-shadow)*(1-.28*rim)
    reflect = F*(.54+.42*inc)*(1-.37*rim)
    glow = (.105+.097*inc)*rim*(.55+.45*b) + key
    light = np.sqrt(direct*direct*transmit[:,None]+sky*sky*reflect[:,None]
                    +(sun*sun)*glow[:,None])
    light,m = _clear(light,m,pic,fine,x,y,z,b,inc,rim,sun,name,frame)
    layer = np.zeros((height,width,4),'f')
    layer[iy,ix,:3] = light*m[:,None]
    layer[iy,ix,3] = m
    layer = _pupil(layer,name,frame)
    if (width,height)!=(w,h):
        layer = cv2.resize(layer,(w,h),interpolation=cv2.INTER_LINEAR)
    return np.clip(pic*(1-layer[:,:,3:])+layer[:,:,:3]+.5,0,255).astype('u1')
