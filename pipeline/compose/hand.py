#!/usr/bin/env python3
"""Finish the last train shot, on the Mac only.

hand.py 88-towel --test          test-*.png and hand.json after film.py 88-towel test ...
hand.py 88-towel --sling         last five beats after python -m fx.hand sling
hand.py 88-towel --daily         out/daily/view -> drafts/88-towel.mp4
hand.py 88-towel                 assets/v2/3d -> assets/v2/takes, with both handles
hand.py 88-towel --check         out/film/end-plates -> end-check.mp4 and end-check.jpg
                                 after python -m fx.hand join also compares the cut to J
"""
import argparse
import json
import os
from pathlib import Path
import re
import cv2
import numpy as np
from PIL import Image

import events

ROOT = Path(events.R)
OUT = Path(events.B)
ART = ROOT/'blender'/'tex'/'hand'
NAME = '88-towel'
N = 12*14

# The throw, frames 142 to 153. Up to the release the grip stays on the stalk of
# the rendered plate, so the plate itself never has to change. The forearm
# swings from an elbow outside the picture on the right; the wrist gives way
# to the weight, then snaps; the fingers open as the stalk leaves them.
# frame, forearm angle, wrist relative to the forearm, fingers (0 fist, 1 open)
FREE, OUTSIDE = 146, 154
SWING = ((142,-52,0,0),(143,-50,-4,0),(144,-44,-9,0),(145,-35,-15,0),(145.9,-27,-17,0),
         (146,-26,-15,.12),(146.5,-18,6,.66),(147,-14,24,1),(148,-12,31,1),(149,-15,25,.90),
         (150,-20,13,.74),(151,-25,3,.58),(152,-28,-3,.48),(154,-31,-7,.38))
# where the wrist goes once the hand is empty: a little further, over the top, home
AWAY = ((147,.618,.176),(148,.642,.145),(149,.704,.114),(150,.800,.080),
        (151,.922,.045),(152,1.067,.008),(153,1.232,-.030),(154,1.415,-.070))


def glide(keys, t):
    """Smooth keys: Hermite with the mean slope, flat at a turn."""
    k = np.asarray(keys,'f8')
    x,y = k[:,0],k[:,1:]
    h = np.diff(x)[:,None]
    d = np.diff(y,axis=0)/h
    m = np.vstack((d[:1],(h[1:]*d[:-1]+h[:-1]*d[1:])/(h[1:]+h[:-1]),d[-1:]))
    i = int(np.clip(np.searchsorted(x,t,'right')-1,0,len(x)-2))
    u = np.clip((t-x[i])/h[i,0],0,1)
    return ((2*u**3-3*u*u+1)*y[i] + (u**3-2*u*u+u)*h[i]*m[i]
            + (3*u*u-2*u**3)*y[i+1] + (u**3-u*u)*h[i]*m[i+1])


def smooth(x, a, b):
    u = np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)


def disc(k):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))


class Fingers:
    """The same photograph with the fist coming open: every finger is cut
    along its own creases, turned about its knuckle and drawn out. The thumb,
    hidden in the fist, is a broader finger from behind the hand."""
    PAD,LOW = 210,170      # room to the left for the straight fingers, below for the thumb
    # outline, knuckle, tip, reach of the open finger, turn, width at the tip
    CUT = (([(262,84),(205,98),(150,117),(100,135),(74,149),(64,170),(70,190),(84,205),(96,211),
             (118,209),(150,202),(180,197),(191,186),(262,176)],(226,132),(67,172),236,20,.78),
           ([(262,176),(191,190),(172,214),(140,230),(108,242),(84,254),(64,280),(63,300),(74,320),
             (98,333),(130,315),(160,303),(173,291),(262,262)],(214,238),(65,293),290,14,.78),
           ([(262,268),(175,291),(160,304),(130,316),(99,334),(84,360),(80,372),(87,392),(115,415),
             (145,404),(179,394),(262,366)],(222,330),(82,372),302,2,.78),
           ([(268,372),(179,396),(140,406),(115,416),(94,430),(80,455),(82,476),(98,494),(133,509),
             (165,516),(200,508),(268,486)],(236,438),(81,470),282,-13,.78))

    def __init__(self, rgba):
        a = rgba[...,3:4].astype('f4')/255
        self.shut = np.dstack([events.LIN[rgba[...,2::-1]]*a,a]).astype('f4')
        self.shut = np.pad(self.shut,((0,self.LOW),(0,0),(0,0)))
        h,w = self.shut.shape[:2]
        self.w = 760
        y,x = np.mgrid[:h,-self.PAD:self.w].astype('f4')
        self.grid = np.stack((x,y),2)
        def mask(pts, soft, steps=8):
            # Round the outline through its points.
            p = np.array(pts,'f8')
            u = np.linspace(0,1,steps,endpoint=False)[:,None,None]
            a,b,c,d = (np.roll(p,k,0) for k in (1,0,-1,-2))
            p = .5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3)
            p = p.transpose(1,0,2).reshape(-1,2)
            m = np.zeros((h*4,w*4),'u1')
            cv2.fillPoly(m,[np.int32(np.round(p*4))],255,cv2.LINE_AA)
            m = cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA).astype('f4')/255
            return cv2.GaussianBlur(m,(0,0),soft)[...,None]
        # The back of the hand ends in the webs. The roots of the fingers lie over it.
        back = mask([(w,-9),(230,-9),(200,99),(178,130),(180,170),(191,187),(176,212),(152,240),
                     (150,275),(173,291),(150,320),(150,370),(178,394),(162,425),(170,480),
                     (198,509),(240,530),(w,570)],.8,1)
        self.back = self.place(self.shut*back,self.grid)
        self.cut = []
        root = np.arange(w,dtype='f4')[None,:,None]
        for pts,*rest in self.CUT:
            m = mask(pts,.8)*(1-smooth(root,205,250))
            self.cut.append((self.shut*m,*rest))
        # A thumb of the same skin, darker, on the far side of the palm.
        fourth = self.cut[3]
        shade = np.float32([.70,.62,.56,1])
        self.thumb = (fourth[0]*shade,(236,438),(81,470))

    def place(self, art, at):
        return cv2.remap(art,at[...,0],at[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)

    def finger(self, art, knuckle, tip, reach, turn, taper, o, to=None, wide=1.):
        k,t = np.float32(knuckle),np.float32(tip)
        own = float(np.hypot(*(t-k)))
        ax = (t-k)/own
        reach = own+(reach-own)*o
        c,s = np.cos(np.radians(turn*o)),np.sin(np.radians(turn*o))
        d = np.float32((ax[0]*c-ax[1]*s, ax[0]*s+ax[1]*c))
        q = self.grid-(k if to is None else np.float32(to))
        along = q@d
        off = q@np.float32((-d[1],d[0]))
        # Nothing stretches at the knuckle nor at the very tip.
        u = np.clip(along/reach,0,1)
        gain = reach-own
        src = along-gain*(u*u*(3-2*u))
        narrow = wide*(1-(1-taper)*o*smooth(along,.15*reach,.95*reach))
        off = off/narrow
        at = k+src[...,None]*ax+off[...,None]*np.float32((-ax[1],ax[0]))
        return self.place(art,at)

    def __call__(self, o):
        """Premultiplied linear picture, PAD wider on the left and LOW below."""
        shut = np.pad(self.shut,((0,0),(self.PAD,0),(0,0)))
        if o <= 0:
            return shut
        art,k,t = self.thumb
        out = self.finger(art,k,t,250,-46,.86,o,to=(346,418),wide=1.05)
        for layer in (self.back,*(self.finger(*c,o) for c in self.cut)):
            out = layer+out*(1-layer[...,3:])
        full = shut
        full[:,:self.PAD+self.w-120] = out[:,:self.PAD+self.w-120]
        if o < .2:
            m = smooth(o,0,.2)
            full = full*m+np.pad(self.shut,((0,0),(self.PAD,0),(0,0)))*(1-m)
        return full


class Print:
    def __init__(self, path):
        book = json.loads(path.read_text())
        self.frames = book['frames']
        # During the cut-over an already running ten-beat render may finish
        # first. Its own two sets of handles identify the matching exposure.
        self.length = len(self.frames)-2*book['handle']
        if self.length not in (140, N):
            raise ValueError('Incomplete station hand track')
        self.step = book['step']
        self.tests = book.get('tests')
        if not (ART/'fist.png').is_file(): raise SystemExit(f'{ART}/fist.png is missing: a private photograph of a hand, not part of this project. Without it copy the plate:  cp assets/v2/3d/88-towel.mp4 assets/v2/takes/')
        meta = json.loads((ART/'fist.json').read_text())
        if book['art'] != meta:
            raise ValueError('The cut-out changed since the shadow was rendered.')
        self.grip = np.array(meta['grip'])
        rgba = cv2.imread(str(ART/'fist.png'), cv2.IMREAD_UNCHANGED)
        h,w = rgba.shape[:2]
        assert [w,h] == meta['size']
        a = rgba[...,3:4].astype('f4')/255
        self.layer = self.expose(events.LIN[rgba[...,2::-1]]*a,a)
        self.fingers = Fingers(rgba)
        self.stages = {}

    @staticmethod
    def expose(rgb, a, left=0):
        # Light the print in linear RGB. A warm pool over the knuckles falls
        # away into the dark sleeve side of the station. Preserve the dark watch.
        h,w = a.shape[:2]
        y,x = np.ogrid[:h,-left:w-left]
        key = np.exp(-((x-280)/820)**2 - ((y-134)/490)**2)[...,None]
        light = np.float32([.21,.19,.18]) + np.float32([.72,.59,.43])*key
        # The same fine edge as the standees. Blur premultiplied light, so the
        # matte never carries a rim of the background from the photograph.
        edge = cv2.dilate(a,disc(5))[...,None]
        # The paper edge stands in the same dim light as the hand: it never glows.
        return np.dstack([rgb*light+(edge-a)*light*np.float32([.40,.38,.33]), edge]).astype('f4')

    WRIST = np.array([545.,212.])     # just in front of the watch
    ROOM = 330                        # above and below, for the bent hand

    def bent(self, bend, opened):
        """The print with the hand turned at the wrist, forearm and watch as they were."""
        o = round(float(np.clip(opened,0,1))*120)/120
        if o not in self.stages:
            pic = self.fingers(o)
            self.stages = {}          # the last one is enough, they come in order
            self.stages[o] = np.pad(self.expose(pic[...,:3],pic[...,3:],Fingers.PAD),
                                    ((self.ROOM,self.ROOM-Fingers.LOW),(0,0),(0,0)))
        art = self.stages[o]
        reach = 760+Fingers.PAD       # the arm beyond is straight
        y,x = np.mgrid[:art.shape[0],:reach].astype('f4')
        cx,cy = self.WRIST+(Fingers.PAD,self.ROOM)
        x,y = x-cx,y-cy
        b = np.radians(bend)
        s = b*(1-smooth(x*np.cos(b/2)+y*np.sin(b/2),-105,55))
        c,s = np.cos(s),np.sin(s)
        out = art.copy()
        out[:,:reach] = cv2.remap(art,np.float32(cx+x*c+y*s),np.float32(cy-x*s+y*c),cv2.INTER_LINEAR)
        return out

    def throw(self, f, ratio):
        """Wrist x and y, forearm angle, wrist bend, fingers and scale at one instant.
        Widths and heights of the picture, degrees, and widths to a pixel of the print."""
        turn = glide(SWING,f)
        def wrist(j):
            """From the stalk in the plate, which the renderer moves in straight lines."""
            i = min(int(np.floor(j)),FREE-1)
            a,b = (np.asarray(self.frames[str(k)])[4] for k in (i,i+1))
            x,y,_,scale,_ = a+(b-a)*(j-i)
            angle = np.radians(glide(SWING,j)[:2].sum())
            c,s = np.cos(angle),np.sin(angle)
            dx,dy = (self.grip-self.WRIST)*scale
            return x-(c*dx-s*dy), y-(s*dx+c*dy)*ratio, scale
        x,y,scale = wrist(min(f,FREE))
        if f > FREE:
            # Leave with the speed of the last quarter frame on the stalk.
            before = wrist(FREE-.5)[:2]
            x,y = glide(((FREE-.5,*before),(FREE,x,y),*AWAY),f)
        return (x,y,*turn,scale)

    def swing(self, plate, f):
        h,w = plate.shape[:2]
        # A new drawing of the hand for every pixel or so its fingers turn at the wrist.
        turn = np.abs(np.diff([self.throw(t,w/h)[3:5] for t in np.linspace(f-.25,f+.25,9)],axis=0)).sum(0)
        n = max(8,int(np.ceil(w*(turn[0]*.0075+turn[1]*.13)/1.3)))
        samples = np.array([self.throw(t,w/h) for t in np.linspace(f-.25,f+.25,n+1)])
        origin = self.WRIST+(Fingers.PAD,self.ROOM)
        light = np.zeros((h,w,4),'f4')
        for a,b in zip(samples,samples[1:]):
            _,_,_,bend,fingers,_ = (a+b)/2
            art = self.bent(bend,fingers)
            # Travel of the wrist and of the far finger tips.
            move = np.hypot(*((b-a)[:2]*(w,h)))+np.radians(abs(b-a)[2:4].sum())*560*a[5]*w
            count = max(1,int(np.ceil(move/1.1)))
            for u in (np.arange(count)+.5)/count:
                x,y,angle,_,_,scale = a*(1-u)+b*u
                M = cv2.getRotationMatrix2D(tuple(origin),-angle,scale*w)
                M[:,2] += (x*w-.5,y*h-.5)-origin
                light += cv2.warpAffine(art,M,(w,h),flags=cv2.INTER_LINEAR)/count
        return light/n

    def put(self, plate, f):
        if f < 95 or f >= (OUTSIDE if self.length == N else 139):
            return plate
        h,w = plate.shape[:2]
        samples = np.asarray(self.frames[str(f)])
        # The wrist can reverse within a single exposure. Integrate travel
        # along the shutter path, including the arc of the watch and changes
        # of scale, so it stays smooth even when both endpoints coincide.
        delta = np.diff(samples,axis=0)
        move = np.linalg.norm(delta[:,:2]*(w,h),axis=1).sum()
        arc = np.abs(np.deg2rad(delta[:,2]))*samples[:-1,3]
        move += 460*w*np.sum(arc+np.abs(delta[:,3]))
        count = max(12,min(460 if f >= 128 and self.length == N else 200,round(move)+6))
        if self.length == N and f > 141:
            light = self.swing(plate,f)
        else:
            light = np.zeros((h,w,4),'f4')
            for t in np.linspace(0, len(samples)-1, count):
                i = min(int(t),len(samples)-2)
                x,y,angle,scale,depth = samples[i]*(1-t+i)+samples[i+1]*(t-i)
                M = cv2.getRotationMatrix2D(tuple(self.grip),-angle,scale*w)
                M[:,2] += (x*w-.5,y*h-.5)-self.grip
                light += cv2.warpAffine(self.layer,M,(w,h),flags=cv2.INTER_LINEAR)
            light *= 1/count
        if not light[...,3].any():
            return plate
        light = cv2.GaussianBlur(light,(0,0),max(.48,.00072*w))
        alpha = np.clip(light[...,3:],0.,1.)
        out = events.LIN[plate]*(1-alpha)+light[...,:3]
        grain = np.random.default_rng(f).normal(0,.88,(h,w,1)).astype('f4')
        return np.uint8(np.clip(255*events.enc(out)+grain*alpha+.5,0,255))


def sheet(frames, path, cols=5):
    h,w = frames[0].shape[:2]
    dst = Image.new('RGB',(cols*w,(-(-len(frames)//cols))*h))
    for i,rgb in enumerate(frames):
        dst.paste(Image.fromarray(rgb),(i%cols*w,i//cols*h))
    dst.save(path,quality=95,subsampling=0)
    print(path)


def encode(frames, path, n, crf):
    tmp = path.with_suffix(f'.part{os.getpid()}.mp4')
    writer = None
    count = 0
    try:
        for rgb in frames:
            if writer is None:
                h,w = rgb.shape[:2]
                writer = events.writer(str(tmp),w,h,30,crf)
            writer.stdin.write(rgb.tobytes())
            count += 1
    finally:
        if writer:
            writer.stdin.close()
            if writer.wait():
                raise RuntimeError('ffmpeg failed')
    if count != n:
        tmp.unlink(missing_ok=True)
        raise ValueError(f'Expected {n} frames, got {count}. Check the duration of the source plate.')
    os.replace(tmp,path)
    print(path)


def rgb(p):
    return cv2.cvtColor(cv2.imread(str(p)),cv2.COLOR_BGR2RGB)


def lettering(img):
    """Measure the illuminated sign at film resolution, without the halo."""
    if img.shape[:2] != (1920,1080):
        return
    r,g,b = img[:380].transpose(2,0,1)
    mask = (r>145) & (g>50) & (b<115)
    y,x = np.where(mask)
    if not len(x):
        return 'Display dark'
    edges = np.rint(540+np.arange(-3,4)*30*874/229).astype(int)
    heights = []
    for left,right in zip(edges,edges[1:]):
        rows = np.where(mask[:,left:right])[0]
        heights.append(int(np.ptp(rows))+1 if len(rows) else 0)
    return (f'Display x {x.min()}–{x.max()}, y {y.min()}–{y.max()}, '
            f'width {np.ptp(x)+1} px, heights in px {heights}')


def tests():
    d = OUT/'film'/NAME
    hand = Print(d/'hand.json')
    frames = []
    files = sorted(p for p in d.glob('test-*.png') if re.fullmatch(r'test--?[\d.]+\.png',p.name))
    if hand.tests:
        files = [p for p in files if p.name in hand.tests]
    else:
        newest = max(p.stat().st_mtime for p in files)
        files = [p for p in files if p.stat().st_mtime >= newest-240]
    for p in files:
        f = hand.tests[p.name] if isinstance(hand.tests,dict) else round(float(p.stem[5:])*14)
        img = hand.put(rgb(p),f)
        if 67 <= f < 132 and (measure := lettering(img)):
            print(f,f'  {measure}')
        cv2.imwrite(str(p.with_name(p.stem+'-real.png')),img[...,::-1])
        frames.append(cv2.resize(img,(360,640),interpolation=cv2.INTER_AREA))
    sheet(frames,d.parent/(NAME+'-test-real.jpg'))


def sling():
    d = OUT/'film'/'sling'
    hand = Print(d/'hand.json')
    frames = [hand.put(rgb(d/f'{f:04d}.png'),f) for f in range(N-70,N)]
    encode(frames,d.parent/'sling.mp4',70,14)
    sheet(frames,d.parent/'sling.jpg',7)


def check():
    d = OUT/'film'/'end-plates'
    hand = Print(d/'hand.json')
    frames = [hand.put(rgb(d/f'{f:04d}.png'),f) for f in range(N)]
    assert all(im.shape == (854,480,3) for im in frames)
    encode(frames,d.parent/'end-check.mp4',N,15)
    encode(frames[-70:],d.parent/'sling-check.mp4',70,15)
    sheet(frames[::2],d.parent/'end-check.jpg',7)
    sheet(frames[-70:],d.parent/'sling-check.jpg',7)
    # Compare uncompressed exposures from the two different scenes. Print
    # the real cut in the contact sheet, keeping the handles for diagnostics.
    if all((d/f'J{j:02d}.png').exists() for j in range(3)):
        incoming = [rgb(d/f'J{j:02d}.png') for j in range(3)]
        sheet(frames[-3:]+incoming,d.parent/'end-join.jpg',3)
        cut = frames[-2:]+incoming
        names = [f'88 f{N-2}',f'88 f{N-1}','J f0','J f1','J f2']
        def mad(a,b):
            return np.abs(a.astype('i2')-b).mean()
        times = json.loads((d/'time.json').read_text())
        rows = [f'480 x 854, 30 fps, {N} frames',
                f'Mean {np.mean(times):.3f}s, median {np.median(times):.3f}s per frame',
                'Mean absolute RGB difference out of 255']
        rows += [f'{names[i]} -> {names[i+1]}  {mad(a,b):.3f}'
                 for i,(a,b) in enumerate(zip(cut,cut[1:]))]
        if (d/'J-1.png').exists():
            before = mad(frames[-1],rgb(d/'J-1.png'))
            rows.append(f'Same exposure, 88 f{N-1} vs J handle f-1  {before:.3f}')
        for j in range(3):
            same = rgb(d/f'{N+j:04d}.png')
            rows.append(f'Same exposure, 88 handle f{N+j} vs J f{j}  {mad(same,incoming[j]):.3f}')
        rows.append('Mean RGB of open sky at top left from the throw to J')
        for f,im in enumerate(frames[N-7:] + incoming[:1],N-7):
            r,g,b = im[:140,:130].mean((0,1))
            rows.append(f'f{f}  {r:.1f}  {g:.1f}  {b:.1f}')
        from takes import TAKES
        last = dict(TAKES)['I']*14-1
        white = d.parent/'I'/f'test-{last/14:.2f}-real.png'
        if white.exists():
            prev = rgb(white)
            h,w = prev.shape[:2]
            first = cv2.resize(frames[0],(w,h),interpolation=cv2.INTER_AREA)
            rows.append(f'Cloud to cotton, I f{last} vs 88 f0 at {w} x {h}  {mad(prev,first):.3f}')
        # Read the actual opening of the film-size plate. Old test stills can
        # survive a change in the lettering. These files have four handles.
        plate = ROOT/'assets'/'v2'/'3d'/(NAME+'.mp4')
        if plate.exists() and events.probe(str(plate))[:2] == (1080,1920):
            pair = events.film(str(plate),1080,1920,skip=4+67,n=2)
            for f,img in enumerate(pair,67):
                rows.append(f'1080 x 1920 plate f{f}  {lettering(img)}')
        print(*rows,sep='\n')
        (d.parent/'end-check.txt').write_text('\n'.join(rows)+'\n')


def movie(daily, out):
    d = OUT/'daily'/'view' if daily else ROOT/'assets'/'v2'/'3d'
    track = d/(NAME+'-hand.json')
    plate = d/(NAME+'.mp4')
    name = ROOT/'drafts' if daily else ROOT/'assets'/'v2'/'takes'
    dest = Path(out) if out else name/(NAME+'.mp4')
    hand = Print(track)
    w,h,fps = events.probe(str(plate))
    if fps != 30:
        raise ValueError(f'Expected a 30 fps plate, got {fps}')
    start = 0 if daily else -4
    def frames():
        for f,im in enumerate(events.film(str(plate),w,h),start):
            yield hand.put(im, f-f%hand.step)
    encode(frames(),dest,hand.length if daily else hand.length+8,18 if daily else 12)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('take',nargs='?',default=NAME,choices=[NAME])
    mode = ap.add_mutually_exclusive_group()
    for name in ('daily','check','test','sling'):
        mode.add_argument('--'+name,action='store_true')
    ap.add_argument('--out')
    args = ap.parse_args()
    if args.test: tests()
    elif args.sling: sling()
    elif args.check: check()
    else: movie(args.daily,args.out)
