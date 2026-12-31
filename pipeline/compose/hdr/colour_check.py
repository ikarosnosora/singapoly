from finish import *

def linear709(yuv):
    y=(yuv[0]-64.)/876
    cb=(yuv[1]-512.)/896
    cr=(yuv[2]-512.)/896
    r=y+1.4746*cr
    b=y+1.8814*cb
    g=(y-.2627*r-.0593*b)/.678
    v=np.clip(np.stack((r,g,b),-1),0,1).astype('f4')
    v=np.where(v<=.5,v*v/3,(np.exp((v-.55991073)/.17883277)+.28466892)/12)
    lum=v@np.float32([.2627,.678,.0593])
    v*=((1000/203)*lum**.2)[:,:,None]
    return cv.transform(v,np.float32([[1.66049,-.58764,-.07285],[-.12455,1.1329,-.00835],[-.01815,-.10058,1.11873]]))

def sample(yuv,with_std=False):
    x=linear709(yuv[:,2::4,2::4].astype('f4'))
    mean=cv.resize(x,(135,240),interpolation=cv.INTER_AREA)
    if not with_std: return mean
    std=np.sqrt(np.maximum(cv.resize(x*x,(135,240),interpolation=cv.INTER_AREA)-mean*mean,0)).max(2)
    return mean,std

def patches(path,film,n,index,reference=None):
    def read(file,i,fmt,filters):
        return sp.check_output(ff+['-ss',str(max(0,i/60-.002)),'-i',file,'-frames:v','1','-vf',filters,'-threads','1','-pix_fmt',fmt,'-f','rawvideo','-'])
    a=np.frombuffer(read(film,n,'rgb24','scale=in_color_matrix=bt709:in_range=tv:out_range=pc'),'u1').reshape(1920,1080,3).astype('f4')/255
    a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
    avg=cv.resize(a,(135,240),interpolation=cv.INTER_AREA)
    std=np.sqrt(np.maximum(cv.resize(a*a,(135,240),interpolation=cv.INTER_AREA)-avg*avg,0)).max(2)
    buf=read(path,index,'yuv444p10le','scale=in_range=tv:out_range=tv:flags=bilinear')
    out=sample(np.frombuffer(buf,'<u2').reshape(3,H,W))
    flat=np.ones_like(std,dtype=bool)
    if isinstance(reference,tuple):
        reference,ref_std=reference
        flat=ref_std<.03
    r,g,b=cv.split(avg)
    mx=avg.max(2)
    good=(std<.03)&(mx>.10)&(mx<.78)&(b<mx*.45)
    result={}
    for name,mask in [('green',g>1.45*r),('yellow',np.minimum(g,r)>.48*mx),('red',r>2.2*g)]:
        sel=good&mask
        if not sel.any(): continue
        def metric(x,y):
            return np.max(np.abs(x-y),axis=2)/np.maximum(y.max(2),.02)
        def chroma(rgb):
            return rgb/np.maximum(.02,rgb.max(2))[:,:,None]
        def score(values,where): return round(float(np.median(values[where])*100),2) if where.any() else None
        rec={'all':int(sel.sum()),'film_all_pct':score(metric(out,avg),sel),'film_chroma_pct':score(metric(chroma(out),chroma(avg)),sel)}
        if reference is not None:
            # A moved foreground object can put a sky pixel in a foliage sample.
            # Determine correspondence from the input before looking at the codec.
            level=reference.max(2)/np.maximum(mx,.01)
            matching=sel&flat&(level>.85)&(level<1.15)&(reference.argmax(2)==avg.argmax(2))
            rec['matched']=int(matching.sum())
            rec['film_chroma_all_pct']=rec['film_chroma_pct']
            rec['film_chroma_pct']=score(metric(chroma(out),chroma(avg)),matching)
            valid=sel&(reference.max(2)>.1)&(reference.max(2)<.9)
            rec['encode_pct']=score(metric(out,reference),valid)
            rec['encode_count']=int(valid.sum())
        rec['film_limit_exceeded']=rec['all']>=8 and rec['film_all_pct']>6
        if rec['film_limit_exceeded']: print('REVIEW linear film mismatch',n,name,rec['film_all_pct'])
        result[name]=rec
    return result
def enforce(record):
    for name,r in record.items():
        for field,num in [('film_chroma_pct','matched' if 'matched' in r else 'all'),('encode_pct','encode_count')]:
            if r.get(num,0)>=8 and r[field]>6: raise ValueError(f'Colour deviation {name}: {r}')
