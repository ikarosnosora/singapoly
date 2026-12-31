from pathlib import Path
import sys
dest=Path(__file__).resolve().parent
sys.path.insert(0,str(dest.parent/'v10'))
from mend import *
proofs=dest/"proofs"
proofs.mkdir(exist_ok=True)
sys.path.insert(0,str(dest.parent/"v10"))
from verify import phone,loud,peak,onsets
def pair(name,x,y):
    lu=[loud(z) for z in (x,y)]
    a,b=[z*amp(min(lu)-u) for z,u in zip((x,y),lu)]
    print(name,lu,loud(a)-loud(b))
    for z in (a,b):
        z*=env(np.arange(len(z))/R,0,.012,len(z)/R-.012,len(z)/R)[:,None]
    z=np.vstack([a,v.bus(24000),b])
    write(proofs/(name+'.wav'),z*min(1,.92/abs(z).max()))
def hand():
    start,end=mc.at('I',6.5),mc.at('I',35.36)
    y=v.bus(end-start)
    m=SimpleNamespace(y={'music':{slice(start,end):y}},mark=lambda *a:None)
    guitar=alter(score.nylon,('midi,d):','midi,d,k0):'),
        ('v.U(.139,.204)','v.U(.155,.245)'),
        ('(.81 if thumb else .58)*v.U(.86,1.09)','[.64,.49,.70,.54,.67,.58,.47,.62][k0%8]*v.U(.92,1.06)'),
        ('k**1.53','k**1.24'),
        ('1+.093*k*k','1+1.3*(k-1)+.29*(k-1)**2'),
        ('.043,1.006','[.105,.082,.115,.092][k0%4],1.006'),
        ('443,3680','680,5520'),('t/.016','t/.010'),
        ('tone+.07*k','tone+.16*k+.17*np.sin(k*2.71)'),
        ('t/.038','t/.017'),
        ('.21*body+.035*noise','.56*body+[.146,.098,.128,.089,.143][k0%5]*noise'),
        ('.005 if thumb else .0035','[.0021,.0037,.0017,.0029,.004][k0%5]'))
    count=0
    def play(bus,i,p,d,g,pan):
        nonlocal count
        count+=1
        j=count-25
        state=v.gen.bit_generator.state
        orig=score.nylon(p,d)
        if 0<=j<20:
            after=v.gen.bit_generator.state
            v.gen.bit_generator.state=state
            note=guitar(p,2.04*v.B if j==4 else d,j)
            v.gen.bit_generator.state=after
            note*=amp(np.clip(level(orig)-level(note),-2,3)+(-1.5 if j==4 else 0))
            i+=48*[4,-3,6,-5,7,-2,3,-6,2,-4,6,-3,4,-2,5,-4,3,-5,6,-2][j]
        else:note=orig
        v.sumat(bus,i,note,g,pan)
    phrases.play=play
    fn=alter(phrases.album,('v.sumat(y,round(b*P),nylon(pitch,d*v.B),g','play(y,round(b*P),pitch,d*v.B,g'))
    fn(m)
    return start+2*P,y*amp(.709266406093446)
def trial():
    i,x=album(False)
    _,y=hand()
    m=read('music','v10')
    z=read('music')[i:i+len(x)]+y-x
    t=(i+np.arange(len(z)))/R
    w=env(t,96.84,96.867,106.70,106.87)+env(t,107.29,107.36,109.72,109.88)
    d=w[:,None]*(z-m[i:i+len(x)])
    
    mix=read('mix','v10')[i:i+len(x)]
    for a,b,label in [(0,5.6,'theme'),(5.6,13.2,'answer')]:
        sl=slice(sec(a),sec(b))
        pair(label,mix[sl],(mix+d)[sl])
    pair('solo',m[i:i+sec(6)],m[i:i+sec(6)]+d[:sec(6)])
def soles():
    bank=init()
    a,b=sec(57.6),sec(75)
    ev=[c for c in cues if c.section=='F' and a<=c.i<sec(72.31) and c.lane in ('music','run','dry','room','card')]
    gain=historical(music(a,b,ev,False,bank),read('music')[a:b])
    full=fxprint(a,b,ev,True)
    bare=fxprint(a,b,[c for c in ev if c.i not in (3371200,3460800) or c.lane!='run'],True)
    np.save(proofs/'feet.npy',np.stack([((full-bare)*gain)[i-a:i-a+7200] for i in (3371200,3460800)]))
if __name__=='__main__' and 'sources' in sys.argv:trial();soles()



def make():
    m,f,r,l=[read(k,'v10') for k in names]
    windows=[]
    def ride(track,label,i,times,gain,source=None):
        a,b,c,d=times
        lo=i+sec(a);hi=i+sec(d)
        t=(np.arange(lo,hi)-i)/R
        y=track[lo:hi]
        w=amp(gain*env(t,a,b,c,d))[:,None]-1
        y+=w*(y if source is None else source[lo-i:hi-i])
        windows.append((label,'music' if track is m else 'sfx',lo,hi))
    for i in (1232000,1276800):
        ride(m,'backbeat',i,(-.006,0,.05,.115),-1.75)
        ride(f,'buckle',i,(.010,.020,.058,.100),1)
    ride(m,'Jewel return',0,(95.38,95.41,95.50,95.67),6)
    for i,y in zip((3371200,3460800),np.load(proofs/'feet.npy')):
        ride(m,'stride space',i,(-.012,.003,.049,.096),-2.55)
        ride(f,'tread',i,(.001,.007,.044,.083),3.55,y)
    mix=np.zeros_like(m)
    for k,x in zip(names,[m,f,r,l]):
        write(dest/(k+'.wav'),x)
        mix+=read(k,'v10b')
    write(dest/'mix.wav',mix)
    with (dest/'windows.csv').open('w') as file:
        csv.writer(file).writerows([('edit','stem','first','end_exclusive'),*sorted(windows,key=lambda row:row[2])])
    old=read('mix','v10')
    for label,start,end in [('bag',25.36,27.34),('sprint',69.82,72.62),('Jewel',94.73,96.24)]:
        q=slice(sec(start),sec(end))
        pair(label,old[q],mix[q])
        pair(label+'-phone',phone(old[q]),phone(mix[q]))
        print(label,'TP',peak(mix[q]))
    for folder in ['v10','v10b']:
        e,b=[phone(read(k,folder)) for k in ['sfx','music']]
        for i in [3371200,3460800]:
            q=slice(i,i+3360)
            print(folder,i,'phone effects over band',level(e[q])-level(b[q]))
if __name__=='__main__' and 'mix' in sys.argv:make()


