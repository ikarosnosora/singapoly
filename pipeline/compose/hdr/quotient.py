from colour_check import *
import sys
out=base/'night'
film=Path(os.environ['FILM']).resolve()
folder=out/'ratios'
folder.mkdir(exist_ok=True,parents=True)
def frame(path,n,hdr):
    fmt='yuv444p10le' if hdr else 'rgb24'
    vf='scale=540:960:flags=area:in_range=tv:out_range=tv' if hdr else 'scale=540:960:flags=area:in_color_matrix=bt709:in_range=tv:out_range=pc'
    buf=sp.check_output(ff+['-ss',str(max(0,n/60-.002)),'-i',path,'-frames:v','1','-vf',vf,'-threads','1','-pix_fmt',fmt,'-f','rawvideo','-'])
    if hdr: a=linear709(np.frombuffer(buf,'<u2').reshape(3,960,540).astype('f4'))
    else:
        a=np.frombuffer(buf,'u1').reshape(960,540,3).astype('f4')/255
        a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
    return a@np.float32([.2126,.7152,.0722])
def ratio(key,n):
    y=frame(out/'parts'/(key+'-420.mp4'),n-int(key[:4]),True)
    u=frame(film,n,False)
    r=np.maximum(y,.015)/np.maximum(u,.015)
    q=np.uint8(np.clip(72+76*np.log2(r),0,255))
    v=cv.resize(q,(216,384),interpolation=cv.INTER_AREA)
    v=cv.copyMakeBorder(v,24,0,0,2,cv.BORDER_CONSTANT)
    cv.putText(v,str(n),(5,18),0,.52,230,1,cv.LINE_AA)
    return v
def make(key):
    a,b=map(int,key.split('-'))
    path=folder/(key+'.png')
    if not path.exists():
        assert cv.imwrite(str(path),np.hstack([ratio(key,a+(b-a)*i//6) for i in (1,3,5)]))
    i=next(i for i in range(len(takes)) if a<starts[i+1])
    rows=[cv.imread(str(p),0) for p in sorted(folder.glob('????-????.png')) if starts[i]<=int(p.name[:4])<starts[i+1]]
    cols=min(3,len(rows))
    rows.extend([np.zeros_like(rows[0])]*(-len(rows)%cols))
    assert cv.imwrite(str(folder/(takes[i]+'.jpg')),np.vstack([np.hstack(rows[j:j+cols]) for j in range(0,len(rows),cols)]))
    print('Ready',key,takes[i])
if __name__=='__main__':
    for p in sorted((out/'parts').glob('????-????.json')):
        if not (folder/(p.stem+'.png')).exists(): make(p.stem)
