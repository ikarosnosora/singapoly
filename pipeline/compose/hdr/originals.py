import functools,json,sys,subprocess as sp
from pathlib import Path
import numpy as np,cv2 as cv
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'compose'))
import events,album
cv.setNumThreads(1)
book=events.book() if Path(events.BOOK).is_file() else {}
table=json.loads((Path(__file__).parent/'rules.json').read_text())
rules=[[] for _ in range(7280)]
for rows in table.values():
    for start,end,*rule in rows:
        for n in range(start,end+1): rules[n].append(rule)
def mode(n,m): return any(r[0]==m for r in rules[n])
@functools.lru_cache(2)
def region(n):
    mask=np.zeros((1920,1080),'u1')
    for r in rules[n]:
        if r[0]!='free': continue
        if len(r)==1: mask.fill(255)
        elif r[1]=='hen':
            import hen
            q=hen.FR.get((n-2464)//2)
            if q:
                for name in ('card','shade'):
                    p=np.float32([s[name] for s in q['sub']]).reshape(-1,2)*(1080,1920)
                    cv.fillConvexPoly(mask,cv.convexHull(p.astype('i4')),255)
                mask=cv.dilate(mask,np.ones((35,35),'u1'))
        elif r[1]=='hand':
            import hand
            f=(n-6720)//2
            z=np.zeros((960,540,3),'u1')
            support=hand_print().put(z,f)
            mask=cv.resize(cv.dilate(cv.inRange(support,(0,0,0),(1,1,1))^255,np.ones((17,17),'u1')),(1080,1920))
        else: cv.fillPoly(mask,[np.int32(r[1])],255)
    return mask
@functools.lru_cache(1)
def hand_print():
    import hand
    return hand.Print(root/'assets/v2/3d/88-towel-hand.json')
@functools.lru_cache(64)
def info(name):
    path=root/book[name]['src']
    if not path.is_file(): raise ValueError('missing source')
    if path.suffix.lower() in ['.mov','.mp4','.webm']:
        w,h,fps=events.probe(str(path))
    else: h,w=cv.imread(str(path)).shape[:2]
    if h<=1080: raise ValueError(f'{h} lines')
    return path
class Movie(events.Clip):
    def __init__(self,name,ratio,width):
        self.e=dict({'start':0,'speed':1,'focus':[.5,.5],'close':1,'end':'hold'},**book[name])
        self.path=info(name)
        self.still=False
        w,h,self.fps=events.probe(str(self.path))
        self.F=range(int(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',self.path]).strip().strip(b',')))
        cw=min(w,h*ratio)/self.e['close']
        ch=cw/ratio
        x,y=[min(max(v*l-c/2,0),l-c) for v,l,c in zip(self.e['focus'],(w,h),(cw,ch))]
        self.cut=np.s_[round(y):round(y+ch),round(x):round(x+cw)]
        width=min(width,round(cw))
        self.size=width,round(width/ratio)
        self.m=max(2,round(width*.03))
        self.shape=h,w,3
        self.holo=None

    def at(self,t): return self.read(self.no(t))
    @functools.lru_cache(3)
    def read(self,i):
        if self.path.name=='album.mp4': im=page(i)
        else:
            buf=sp.check_output(['ffmpeg','-v','error','-threads','1','-filter_threads','1','-ss',str(max(0,i/self.fps-.001)),'-i',self.path,'-vf','scale=in_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+full_chroma_inp','-frames:v','1','-threads','1','-pix_fmt','rgb24','-f','rawvideo','-'])
            im=np.frombuffer(buf,'u1').reshape(self.shape)
        a=im[self.cut] if self.path.name!='album.mp4' else im
        if self.path.name!='album.mp4': a=cv.resize(a,self.size,interpolation=cv.INTER_AREA if a.shape[1]>self.size[0] else cv.INTER_CUBIC)
        return cv.copyMakeBorder(a,self.m,self.m,self.m,self.m,cv.BORDER_REPLICATE)
class Take(events.Take):
    def clip(self,i,name):
        key=(i,name)
        if key not in self.clips:
            if info(name).suffix.lower() not in ['.mov','.mp4','.webm']: return super().clip(i,name)
            a,b=self.t['ratio'][i]
            c=Movie(name,a/b,max(32,round(self.wide[key]*1.12)))
            if c.e.get('holo'):
                import holo
                folder=root/c.e['holo']
                if not all((folder/f'{kind}-{j:03d}.webp').is_file() for kind in ('bird','back') for j in c.F):
                    raise ValueError('missing hologram layers')
                c.holo=holo.Holo(str(folder),c.e,a/b,c.size[0]*1.4,self.t,i)
            self.clips[key]=c
        return self.clips[key]
@functools.lru_cache(2)
def setup(t):
    path=root/(f'blender/out/film/{t}/cards.json' if t.startswith('I-') else f'assets/v2/3d/{t}-cards.json')
    data=json.loads(path.read_text())
    if t.startswith('I-'): data['frames']={str(round(2*float(k))):v for k,v in data['frames'].items()}
    return Take(data,2160,3840)
log=[]
def cards(n,u,up,s,matte,t,k):
    if t=='I-60': t='I-60-cards'+('2' if k>=956 else '')
    if t=='H-60': t='H'
    try: take=setup(t)
    except Exception as e:
        log.append([n,t,str(e)])
        return up
    row=take.t['frames'].get(str(k),[])
    if not row: log.append([n,t,'no pin']); return up
    for channel in set(q['channel'] for q in row):
        a=matte[:,:,channel]
        if a.max()<5: continue
        names=sorted({q['clip'] for q in row if q['channel']==channel})
        try:
            for name in names: info(name)
            m=np.zeros_like(matte)
            m[:,:,channel]=a
            if getattr(take,'last',None)==(k,channel):
                result=take.saved
            else:
                result=take.put(cv.convertScaleAbs(s,alpha=255),m,k)
                take.last,take.saved=(k,channel),result
            small=cv.resize(result,(1080,1920),interpolation=cv.INTER_AREA)
            inside=cv.resize(a,(1080,1920),interpolation=cv.INTER_AREA)>230
            if inside.sum()<120: raise ValueError('small opening')
            offset=np.median(u[inside][::12].astype('f4')-small[inside][::12],axis=0).clip(-9,9)
            if abs(offset).max()>2:
                color=tuple(float(x) for x in offset)
                small=cv.add(small,color)
                result=cv.add(result,color)
            err=cv.absdiff(cv.GaussianBlur(small,(7,7),1.2),cv.GaussianBlur(u,(7,7),1.2))[inside]
            mae=round(float(err.mean()),2)
            if mae>6 or np.percentile(err,95)>19: raise ValueError(f'mismatch {mae}')
            cv.copyTo(result.astype('f4')/255,a,up)
            log.append([n,names,'original',mae])
        except Exception as e: log.append([n,names,str(e)])
    return up

album.W,album.H=2160,2880
@functools.lru_cache(1)
def photo(path,cut):
    if path.lower().endswith(album.VIDEO):
        data=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height:stream_side_data=rotation','-of','json',path]))['streams'][0]
        w,h=data['width'],data['height']
        if any(int(s.get('rotation',0))%180 for s in data.get('side_data_list',[])): w,h=h,w
        if h<=1080: raise ValueError('album source too small')
        cmd=['ffmpeg','-v','error','-threads','1','-filter_threads','1','-i',path,'-vf',f'fps=30,scale={w}:{h}:flags=lanczos','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-']
        with sp.Popen(cmd,stdout=sp.PIPE) as p:
            frames=[]
            while buf:=p.stdout.read(w*h*3): frames.append(np.frombuffer(buf,'u1').reshape(h,w,3))
            if p.wait(): raise ValueError('album decode')
        original=album.read
        try:
            album.read=lambda _:frames
            return album.Photo(path,cut)
        finally: album.read=original
    if path.lower().endswith('.heic'): raise ValueError('HEIC')
    return album.Photo(path,cut)
def page(i):
    photos,own=album.pictures()
    if not own: raise ValueError('album sources missing')
    spans=album.timing(len(photos))[2]
    t=i/30
    a=np.zeros((album.H,album.W,3),'f4')
    for j,(start,end) in enumerate(spans):
        if start<=t<end:
            path,cut=photos[j]
            q=photo(path,tuple(cut or []))
            w=min(1 if j==0 else (t-start)/album.FADE,1 if j==len(photos)-1 else (end-t)/album.FADE,1)
            a+=album.LIN[q.at(t-start,end-start)]*(w*w*(3-2*w))
    return (album.enc(a)*255+.5).astype('u1')
