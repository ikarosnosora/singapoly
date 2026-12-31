from finish import *
class Audit:
    def __init__(self,path,start,end):
        self.path,self.start,self.end=path,start,end
        self.records=[]
        self.images=[]
    def __call__(self,n,u,ref,diff,matte):
        if not self.start<=n<self.end: return
        r=g=b=diff
        d=cv.threshold(cv.max(cv.max(r,g),b),28,255,cv.THRESH_BINARY)[1]
        if art.mode(n,'free'): d[art.region(n)>0]=0
        if art.mode(n,'matte') and matte is not None:
            a=cv.resize(matte,(1080,1920),interpolation=cv.INTER_AREA)
            d[cv.dilate(cv.inRange(a,(0,0,0),(3,3,3))^255,np.ones((13,13),'u1'))>0]=0
        stats=cv.connectedComponentsWithStats(cv.morphologyEx(d,cv.MORPH_CLOSE,np.ones((9,9),'u1')))[2][1:]
        boxes=stats[stats[:,4]>=2400]
        if not len(boxes): return
        self.records.append([n,boxes.tolist()])
        thumb=cv.resize(u,(135,240),interpolation=cv.INTER_AREA)
        for x,y,w,h,_ in boxes:
            cv.rectangle(thumb,(x//8,y//8),((x+w)//8,(y+h)//8),(255,30,30),1)
        cv.putText(thumb,str(n),(3,18),0,.5,(255,255,0),1)
        self.images.append(thumb[:,:,::-1])
    def save(self):
        self.path.with_suffix('.json').write_text(json.dumps(self.records))
        if self.images:
            cols=min(10,len(self.images))
            self.images.extend([np.zeros_like(self.images[0])]*(-len(self.images)%cols))
            cv.imwrite(str(self.path.with_suffix('.jpg')),np.vstack([np.hstack(self.images[i:i+cols]) for i in range(0,len(self.images),cols)]))
        print('Audit',self.path,len(self.records),'flagged')
def check(path,n,fmt):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))['streams'][0]
    assert [info[k] for k in ('width','height','pix_fmt','color_space','color_transfer','color_primaries','avg_frame_rate','nb_frames')]==[2160,3840,fmt,'bt2020nc','arib-std-b67','bt2020','60/1',str(n)],info
    if fmt=='yuv422p10le': assert info['profile'] in ('Rext','Main 4:2:2 10'),info
    assert info['codec_tag_string']=='hvc1' and info['color_range']=='tv'
    sp.run(ff+['-xerror','-i',path,'-threads','1','-f','null','-'],check=True)
    print(path.name,int(info['bit_rate'])/1e6,'Mbit/s')

def check_colours(path,film,start,refs):
    from colour_check import patches,enforce
    rows={}
    for n,ref in refs.items():
        rows[n]=patches(path,film,n,n-start,ref)
        print('Patch check',path.name,n,rows[n])
        enforce(rows[n])
    return rows
