"""Shot-independent glass passes. Pure numpy + OpenCV, no Blender/CUDA import.

    from fx import lens
    wet_bgr = lens.apply(clean_bgr, frame60-184, "duck")
    forward_bgr = lens.apply(clean_bgr, 2*frame30, "6")
    dissolve_bgr = lens.apply(pool_bgr, frame60, "pool", next_bgr)

Frames count from the shot, excluding handles. Never feed the forward result to
the reverse edit. The original image is neither modified nor sent anywhere.
All frames are independently seekable. The legacy 6/pool sets store 8x16
tiles. GL2 sets store surfaces for plate-dependent lighting in fx.glass.
Read nominal maps with passes(). Film coordinates are upright 1080x1920.
Smaller proof plates sample the same bake. All colour arrays are display-referred uint8 BGR.
"""
from pathlib import Path
import os, struct, zlib
import numpy as np
import cv2
from . import glass as optics

ROOT = Path(__file__).resolve().parents[2]
BASE = Path(os.environ.get('LENS_CACHE') or (os.path.join(os.environ['SIM_CACHE'], 'lens') if os.environ.get('SIM_CACHE') else ROOT/'assets/v2/lens'))
W, H = 1080, 1920
RANGES = {'6':(92,189),'pool':(33,89),**optics.RANGES}
N = (W//8)*(H//16)
CHANNELS = ('mask','thickness','blur','fresnel','highlight','matte')


def _decode(frame, name, base):
    raw = (Path(base)/name/f'{frame:04d}.wet').read_bytes()
    magic, f, after = struct.unpack_from('<4sHB',raw)
    if magic != b'WET1' or f!=frame:
        raise ValueError('Wrong lens pass or frame')
    d = np.frombuffer(zlib.decompress(raw[7:]),'u1')
    tiles = np.flatnonzero(np.unpackbits(d[:N//8]))
    n = len(tiles)
    a = d[N//8:N//8+n*512].reshape(4,n,16,8).transpose(1,2,3,0).copy().view('<i2')
    b = d[N//8+n*512:].reshape(6,n,16,8).transpose(1,2,3,0).copy()
    np.cumsum(a,axis=2,out=a,dtype='i2')
    np.cumsum(b,axis=2,out=b,dtype='u1')
    x = (tiles%135)[:,None]*8 + np.arange(128)%8
    y = (tiles//135)[:,None]*16 + np.arange(128)//8
    return y,x,a.reshape(n,128,2),b.reshape(n,128,6),after


def passes(frame, name='6', base=BASE):
    """Dense linear maps. Signed xy offsets in px. Blur in film pixels.
    Thickness in solver height units. Mask, Fresnel, highlight and the
    incoming picture's matte are in [0,1]. Completely dry handles are legal.
    """
    if name in optics.RANGES:
        return optics.passes(frame,name,base)
    first,last = RANGES[name]
    xy = np.zeros((H,W,2),'f')
    aux = np.zeros((H,W,6),'u1')
    if first<=frame<=last:
        y,x,a,b,m = _decode(frame,name,base)
        aux[:,:,5] = m
        xy[y,x] = a.astype('f')/32
        aux[y,x] = b
    elif name=='pool' and frame>last:
        aux[:,:,5] = 255
    return dict(offset=xy, **{k:aux[:,:,i].astype('f')*(scale/255)
                for i,(k,scale) in enumerate(zip(CHANNELS,(1,44,32,1,1,1)))})


def _remap(image,x,y,scale=1):
    return cv2.remap(image,(x+.5)/scale-.5,(y+.5)/scale-.5,cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REFLECT_101)


def _transmit(image,x,y,blur):
    # Mip levels keep strongly minified stripes out of the rim.
    direct = _remap(image,x,y).astype('f')
    for divisor, end in ((4,2.4),(16,9.5),(48,28)):
        if divisor==48 and blur.max()<9.5: break
        small = cv2.resize(image,(W//divisor,H//divisor),interpolation=cv2.INTER_AREA)
        level = _remap(cv2.GaussianBlur(small,(5,5),.61),x,y,divisor)
        lo = {4:0,16:2.4,48:9.5}[divisor]
        direct += (level-direct)*np.clip((blur-lo)/(end-lo),0,1)[:,:,None]
    return direct


def apply(image, frame, name='6', incoming=None, base=BASE, *, strength=1.):
    """Omit incoming to keep the same image under the pool hit. GL2 strength
    defaults to 1 and can be reduced to 0 for a dry reference. A fully dry
    exposure is returned by reference, bit for bit.
    """
    if image.dtype!=np.uint8 or image.ndim!=3 or image.shape[-1]!=3:
        raise ValueError('expected uint8 BGR')
    if incoming is not None and (incoming.shape!=image.shape or incoming.dtype!=image.dtype):
        raise ValueError('both pictures must have the same dimensions and type')
    first,last = RANGES[name]
    if frame<first or frame>last:
        return incoming if (frame>last and name=='pool' and incoming is not None) else image
    if name in optics.RANGES:
        return optics.apply(image,frame,name,base,strength)
    y,x,a,b,after = _decode(frame,name,base)
    if incoming is None or name!='pool': incoming=image
    dry = incoming if after else image
    if not len(y): return dry
    h,w = image.shape[:2]
    if (w,h)!=(W,H):
        if abs(w/h-9/16)>.003: raise ValueError('plate must be upright 9:16')
        clean = cv2.resize(image,(W,H),interpolation=cv2.INTER_CUBIC)
        other = clean if image is incoming else cv2.resize(incoming,(W,H),interpolation=cv2.INTER_CUBIC)
    else: clean,other=image,incoming
    source = other if after else clean
    out = source.copy()
    # During the three-way overlap the new image arrives inside a fully
    # wet sheet. Mix the two optical samples at their glass coordinate.
    dx,dy = (a[:,:,k].astype('f')/32 for k in (0,1))
    sx,sy = x.astype('f')+dx,y.astype('f')+dy
    m,depth,blur,F,key,mix = (b[:,:,k].astype('f')/255 for k in range(6))
    wet = _transmit(source,sx,sy,blur*32)
    cross = not after and other is not clean and mix.max()>0
    if cross:
        wet += (_transmit(other,sx,sy,blur*32)-wet)*mix[:,:,None]
        plate = source[y,x].astype('f')
        plate += (other[y,x]-plate)*mix[:,:,None]
        out[y,x] = (plate+.5).astype('u1')
    # Low-frequency incident environment comes from this actual exposure,
    # including its current sky colour, horizon and dark lower hemisphere.
    sky = cv2.resize(source,(36,64),interpolation=cv2.INTER_AREA)
    if cross:
        sky = cv2.addWeighted(sky,1-float(mix.mean()),cv2.resize(other,(36,64),
                             interpolation=cv2.INTER_AREA),float(mix.mean()),0)
    reflection = _remap(sky,540-1.09*dx,960-1.78*dy,30).astype('f')
    sun = np.max(sky[:34],axis=(0,1)).astype('f')
    # Approximate linear-light energy mixing. The convex edge at grazing
    # incidence darkens, except where it reflects the bright sky.
    F = np.minimum(.86,F+.035*depth)
    transmission = (1-F)*(1-.11*depth)
    wet = np.sqrt(wet*wet*transmission[:,:,None] +
                  reflection*reflection*F[:,:,None] + (sun*sun)*(key*1.45)[:,:,None])
    # Finite pupil. Filter premultiplied radiance and coverage together.
    # This keeps thin glints, but prevents the original plate's sharp
    # contour from leaking into the inverted image at the same location.
    glass = np.zeros((H,W,4),'f')
    glass[y,x,:3] = wet*m[:,:,None]
    glass[y,x,3] = m
    glass = cv2.GaussianBlur(glass,(9,9),1.22)
    out = np.clip(out*(1-glass[:,:,3:])+glass[:,:,:3]+.5,0,255).astype('u1')
    if (w,h)==(W,H): return out
    delta = cv2.subtract(out,source,dtype=cv2.CV_16S)
    delta = cv2.resize(delta,(w,h),interpolation=cv2.INTER_AREA)
    return np.clip(dry+delta,0,255).astype('u1')


def forward(folder, frames, destination=None):
    """After film.encode for shot 6, write only 6-forward.mp4. Feed the same
    signed 30 Hz frame numbers including handles as film.make returned.
    The dry plate and its reverse remain byte-for-byte untouched.
    """
    import subprocess
    folder = Path(folder)
    dest = Path(destination or ROOT/'assets/v2/3d/6-forward.mp4')
    if dest.name in ('6.mp4','85.mp4'):
        raise ValueError('the reverse edit must have a clean master')
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp = dest.with_name('.'+dest.name)
    prefix = 'c' if (folder/'c0100.png').is_file() else 'f'
    cmd = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920',
           '-r','60','-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv',
           '-c:v','libx264','-threads','4','-preset','fast','-crf','12','-g','1',
           '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
           '-color_trc','bt709','-movflags','+faststart',str(tmp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in frames:
            path=folder/f'{prefix}{100+i:04d}.png'
            clean=cv2.imread(str(path))
            if clean is None or clean.shape!=(H,W,3):
                raise ValueError(f'expected a dressed upright 1080x1920 frame at {path}')
            for f in (2*i,2*i+1):
                proc.stdin.write(apply(clean,f).tobytes())
        proc.stdin.close()
    if proc.returncode: raise subprocess.CalledProcessError(proc.returncode,cmd)
    tmp.replace(dest)
    return dest
