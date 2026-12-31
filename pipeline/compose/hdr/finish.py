import originals as art
import ctypes as ct, json, os, subprocess as sp, time
from pathlib import Path
import cv2 as cv, numpy as np
cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)
base=Path(__file__).resolve().parent
lib=ct.CDLL(str(base/'light.dylib'))
lib.init()
# raw pictures carry no colour tags: without this ffmpeg reads them as BT.601 and turns them into BT.2020 once more (green +20 %)
rawtags='setparams=range=tv:color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc'
def ptr(*args):
    for a in args:
        if a is not None: assert a.flags.c_contiguous
        yield None if a is None else ct.c_void_p(a.ctypes.data)
W,H=2160,3840
takes='A1 A2 P A3 C D E F G H I 88-towel J'.split()
starts=[28*i for i in (0,7,29,39,54,88,110,124,173,187,201,240,252,260)]
fade=dict(P=3,C=3,D=7,E=3,G=3)
ff=['ffmpeg','-nostdin','-v','error','-y','-threads','1','-filter_threads','1']
tags='-color_range tv -colorspace bt2020nc -color_primaries bt2020 -color_trc arib-std-b67 -tag:v hvc1 -movflags +write_colr -video_track_timescale 60000'.split()
def layers(n):
    i=next(i for i in range(len(takes)) if n<starts[i+1])
    t=takes[i]
    a=min(1,(n-starts[i])/fade[t]) if t in fade else 1
    for j,w in ((i-1,1-a),(i,a)):
        if w==0: continue
        t=takes[j]
        k=n-starts[j]
        fast=t=='H' or t=='I' and (k<188 or 956<=k<1076)
        yield t+('-60' if fast else ''),f'f{200+k if fast else 100+k//2:04}',w
def load(root,t,f,views):
    p=root/t
    if t not in views:
        v=p/'view.txt'
        views[t]={r[0]:list(map(float,r[1:])) for l in (v.read_text().splitlines() if v.exists() else []) if len(r:=l.split())==3}
    if f not in views[t] or not (p/(f+'.exr')).exists(): return
    exp,gamma=views[t][f]
    raw=sp.check_output(ff+['-i',p/(f+'.exr'),'-pix_fmt','gbrpf16le','-threads','1','-f','rawvideo','-'])
    assert len(raw)==W*H*6
    s=np.empty((H,W,3),'f4')
    e=np.empty_like(s)
    peak=np.empty((H,W),'f4')
    lib.render(ct.c_char_p(raw),*ptr(s,e),ct.c_float(2**exp),ct.c_float(gamma),*ptr(peak))
    reduced=cv.resize(np.minimum(peak,4),(270,480),interpolation=cv.INTER_AREA)
    h=cv.GaussianBlur(reduced,(85,3),14,sigmaY=.65)
    v=cv.GaussianBlur(reduced,(3,85),.65,sigmaY=14)
    local=cv.resize(cv.max(h,v),(W,H))
    lib.expand(*ptr(e,peak,local))
    k=int(f[1:])-100
    if t=='G' or (t=='A2' and 12<=k<=119) or (t=='E' and 106<=k<176):
        from source_grade import correct
        scene=np.frombuffer(raw,'<f2').reshape(3,H,W)[[2,0,1]].transpose(1,2,0).astype('f4')
        scene*=2**exp
        if gamma!=1: scene=np.maximum(scene,0)**(1/gamma)
        ref=np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
        correct(t,k,scene,ref,e)
    m=p/(f+'-matte.png')
    a=None
    if not m.exists() and t=='I-60':
        k=int(f[1:])-200
        if 140<=k<188 or 956<=k<1076:
            m=base.parents[1]/'blender/out/film'/('I-60-cards' if k<188 else 'I-60-cards2')/m.name
            if m.exists(): art.log.append([5628+k,'local 60 fps matte'])
    if m.exists():
        b=cv.imread(str(m))
        if b.shape[:2]==(1920,1080): b=cv.resize(b,(W,H),interpolation=cv.INTER_CUBIC)
        assert b.shape==s.shape
        a=cv.cvtColor(b,cv.COLOR_BGR2RGB)
        a=cv.threshold(a,3,255,cv.THRESH_TOZERO)[1]
    return s,e,a
def frames(film,start,end,root):
    cmd=ff+['-ss',str(max(0,start/60-.002)),'-i',film,'-frames:v',str(end-start),'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-pix_fmt','rgb24','-threads','1','-f','rawvideo','-']
    views={}
    prev=None
    with sp.Popen(cmd,stdout=sp.PIPE) as dec:
        for n in range(start,end):
            u=np.frombuffer(dec.stdout.read(1080*1920*3),'u1').reshape(1920,1080,3)
            key=list(layers(n))
            if art.mode(n,'film'): key=[]
            if key!=prev:
                prev=key
                plate=None
                for t,f,w in key:
                    data=load(root,t,f,views)
                    if data is None:
                        plate=None
                        break
                    if plate is None: plate=data
                    else:
                        plate=tuple(cv.addWeighted(x if x is not None else np.zeros_like(y),1-w,y if y is not None else np.zeros_like(x),w,0) if x is not None or y is not None else None for x,y in zip(plate,data))
                if plate:
                    small=cv.convertScaleAbs(cv.resize(plate[0],(1080,1920),interpolation=cv.INTER_AREA),alpha=255)
                    ref=cv.GaussianBlur(small,(9,9),1.6)
            if not plate:
                yield n,u,None,np.full((1920,1080),255,'u1')
                continue
            d=cv.absdiff(ref,cv.GaussianBlur(u,(9,9),1.6))
            r,g,b=cv.split(d)
            diff=cv.max(cv.max(r,g),b)
            m=np.clip((diff.astype('f4')-13)/16,0,1)
            m=cv.convertScaleAbs(m*m*(3-2*m),alpha=255)
            audit(n,u,ref,diff,plate[2])
            yield n,u,plate,m
        assert dec.wait()==0
def window(it):
    b=next(it)
    a=b
    for c in it:
        yield a,b,c
        a,b=b,c
    yield a,b,b
audit=lambda *args: None
def plain_scene(n,plate):
    if not plate or art.mode(n,'free'): return False
    if not art.mode(n,'matte'): return True
    return plate[2] is not None and not np.any(plate[2])
def process(a,b,c,proof):
    n,u,plate,m=b
    if not proof and plain_scene(n,plate):
        s,e,_=plate
        mask=np.zeros((H,W),'f4')
        yuv=np.empty((3,H,W),'u2')
        lib.compose(*ptr(s,e,s,mask,yuv,None,None))
        return yuv,mask,None,None
    up=cv.resize(u.astype('f4')/255,(W,H),interpolation=cv.INTER_LANCZOS4)
    if plate:
        s,e,matte=plate
        lo,hi=cv.min(a[3],c[3]),cv.max(a[3],c[3])
        mid=cv.min(hi,cv.max(lo,m))
        m=cv.addWeighted(m,.6,mid,.4,0)
        m=cv.morphologyEx(m,cv.MORPH_CLOSE,np.ones((7,7),'u1'))
        m=cv.GaussianBlur(cv.dilate(m,np.ones((3,3),'u1')),(11,11),2)
        if art.mode(n,'free'):
            m=cv.bitwise_and(m,art.region(n))
            mask=cv.resize(m,(W,H))
            if cv.countNonZero(mask): art.log.append([n,'free','film region',round(float(mask.mean()/255),6)])
        else: mask=np.zeros((H,W),'u1')
        if matte is not None and art.mode(n,'matte'):
            alpha=cv.max(cv.max(matte[:,:,0],matte[:,:,1]),matte[:,:,2])
            if cv.countNonZero(alpha):
                t,f,w=list(layers(n))[-1]
                k=int(f[1:])-(200 if t.endswith('-60') else 100)
                up=art.cards(n,u,up,s,matte,t,k)
                mask=cv.max(mask,alpha)
        elif matte is None and art.mode(n,'matte'):
            t,f,w=list(layers(n))[-1]
            if t!='H-60':
                mask=cv.resize(m,(W,H))
                art.log.append([n,'missing matte'])
        mask=mask.astype('f4')/255
    else:
        s=up
        e=np.zeros_like(s)
        mask=np.ones((H,W),'f4')
    yuv=np.empty((3,H,W),'u2')
    out=np.empty(s.shape,'u1') if proof else None
    light=np.empty((H,W),'f4') if proof else None
    lib.compose(*ptr(s,e,up,mask,yuv,out,light))
    return yuv,mask,out,light
def diagnostic(n,u,mask,out,light,plate,stem):
    d=cv.absdiff(cv.resize(out,(1080,1920),interpolation=cv.INTER_AREA),u)
    low=cv.resize(light,(1080,1920),interpolation=cv.INTER_AREA)<=203.01
    print(n,'below white MAE/p95',d[low].mean(),np.percentile(d[low],95),'peak channel',light.max(),'above white %',100*(light>203.01).mean(),'mask',mask.mean())
    if plate and plate[2] is not None:
        matte=plate[2].max(2)
        y=H//2
        edges=np.where(np.diff((matte[y]>127).astype(int))==1)[0]
        if len(edges):
            x=int(edges[0])
            print('edge',x,y,'matte',matte[y,x-4:x+6],'mask',np.rint(mask[y,x-4:x+6]*255))
            cv.imwrite(f'{stem}-{n}-edge.png',out[y-120:y+120,max(0,x-120):x+120,::-1])
    def tile(x):
        z=cv.resize(x,(306,544),interpolation=cv.INTER_AREA)
        return cv.cvtColor(z,cv.COLOR_GRAY2BGR) if z.ndim==2 else z[:,:,::-1]
    row=np.hstack([tile(u),tile(out),tile(cv.convertScaleAbs(mask,alpha=255)),tile(np.clip((light-203)*3,0,255).astype('u1'))])
    cv.putText(row,str(n),(8,531),cv.FONT_HERSHEY_SIMPLEX,.65,(255,255,255),2)
    return row
def count(path):
    return int(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',path]).strip().strip(b','))
def master(film,start,end,root,path,proof,masklog=None,refs=None):
    t=time.monotonic()
    cmd=ff+['-f','rawvideo','-pix_fmt','yuv444p10le','-s','2160x3840','-r','60','-i','-','-vf',rawtags+',scale=in_range=tv:out_range=tv:flags=lanczos,format=yuv422p10le','-pix_fmt','yuv422p10le','-c:v','libx265','-profile:v','main422-10','-preset','ultrafast','-b:v','150M','-threads','1','-x265-params','pools=none:frame-threads=1:wpp=0:log-level=error:keyint=120:bframes=0:rc-lookahead=0:colorprim=9:transfer=18:colormatrix=9:range=limited',*tags,path]
    rows=[]
    fallback=[]
    prev=None
    held=None
    delta=[]
    with sp.Popen(cmd,stdin=sp.PIPE) as enc:
        for a,b,c in window(frames(film,max(0,start-1),min(7280,end+1),root)):
            n,u,plate,_=b
            if not start<=n<end: continue
            if not plate and not art.mode(n,'film'): fallback.append(n)
            show=proof and n-start in (16,62,148,264)
            plain=not proof and not masklog and plain_scene(n,plate)
            if not (plain and held==n-1 and layers_same(n)):
                yuv,mask,out,light=process(a,b,c,show)
            held=n if plain else None
            if refs is not None and n in (start+(end-start)//4,start+3*(end-start)//4):
                from colour_check import sample
                refs[n]=sample(yuv,with_std=True)
            enc.stdin.write(memoryview(yuv).cast('B'))
            if show: rows.append(diagnostic(n,u,mask,out,light,plate,proof))
            if proof or masklog:
                if prev is not None: delta.append([n,cv.norm(mask,prev,cv.NORM_L1)/(W*H),layers_same(n)])
                prev=mask
            if (n-start+1)%20==0: print(n,round((time.monotonic()-t)/(n-start+1),3),'s/picture')
        enc.stdin.close()
        assert enc.wait()==0
    assert count(path)==end-start
    if rows:
        head=np.zeros((40,1224,3),'u1')
        for j,title in enumerate(['Film','Result / SDR','Film mask','Above white x3']):
            cv.putText(head,title,(306*j+10,28),cv.FONT_HERSHEY_SIMPLEX,.72,(245,245,245),1,cv.LINE_AA)
        cv.imwrite(str(proof)+'.jpg',np.vstack([head,*rows]),[cv.IMWRITE_JPEG_QUALITY,94])
        np.savetxt(str(proof)+'-mask.csv',delta,delimiter=',',fmt=['%d','%.8f','%d'])
    if masklog: np.savetxt(masklog,delta,delimiter=",",fmt=["%d","%.8f","%d"])
    print('Master seconds',time.monotonic()-t,'fallback',len(fallback))
    return fallback
def layers_same(n): return list(layers(n))==list(layers(n-1))
def phone(src,path):
    sp.run(ff+['-i',src,'-an','-vf',rawtags+',scale=in_range=tv:out_range=tv:flags=lanczos,format=p010le','-c:v','hevc_videotoolbox','-profile:v','main10','-b:v','78M','-g','120','-threads','1',*tags,path],check=True)
    assert count(src)==count(path)
