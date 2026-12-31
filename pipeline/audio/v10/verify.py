"""Measure delivered PCM, encode/decode serially and export level-matched excerpts."""
from mend import *
import subprocess as sp
out=here/'review'
out.mkdir(exist_ok=True)
def K(x):
    return sig.sosfilt([[1.53512485958697,-2.69169618940638,1.19839281085285,1,-1.69065929318241,.73248077421585],[1,-2,1,1,-1.99004745483398,.99007225036621]],x,axis=0)
def loud(x):
    e=np.sum(K(x)**2,axis=1)
    v=np.convolve(e[:len(e)//4800*4800].reshape(-1,4800).mean(axis=1),np.ones(4)/4,'valid')
    u=v[v>10**((-70+.691)/10)]
    return -.691+10*np.log10(u[u>np.mean(u)*.1].mean())
def phone(x):
    z=x.mean(axis=1)
    for n,f,k in [(4,250,'high'),(2,7600,'low')]:
        z=sig.sosfilt(sig.butter(n,f,k,fs=R,output='sos'),z)
    return np.repeat(z[:,None],2,axis=1)
def peak(x):
    p=0
    for i in range(0,len(x),R):
        l=max(i-128,0)
        a=sig.resample_poly(x[l:i+R+128],8,1,axis=0,window=('kaiser',9.2))
        p=max(p,abs(a[(i-l)*8:(i-l+R)*8]).max())
    return db(p)
def compare(old,new):
    sections=[('A1-bench',18.82,20.96),('A1-pack',25.21,27.52),('B5-shore',24.21,25.42),
              ('B4-rain',48.24,50.86),('B2-die',52.72,53.95),('B1-start',59.88,67.94),
              ('B1-finish',68.96,72.72),('A2-bell',75.69,77.91),('A3-falls',93.38,96.12),
              ('B3-theme',96.55,102.42),('B3-answer',102.42,110.14)]
    log=[]
    for label,a,b in sections:
        for mode in ('stereo','phone'):
            pair=[]
            for x in (old,new):
                y=x[sec(a):sec(b)].copy()
                if mode=='phone':y=phone(y)
                y*=env(np.arange(len(y))/R,0,.012,b-a-.012,b-a)[:,None]
                pair.append(y)
            lu=list(map(loud,pair))
            target=min(lu)
            matched=[y*amp(target-u) for y,u in zip(pair,lu)]
            z=np.vstack([matched[0],v.bus(R//2),matched[1]])
            z*=min(1,.91/abs(z).max())
            path=out/(label+'-'+mode+'.wav')
            write(path,z)
            rate,x=wavfile.read(path)
            n=len(y)
            assert not x[n:n+24000].any() and len(x)==2*n+24000
            error=loud(x[:n]/2**31)-loud(x[-n:]/2**31)
            assert abs(error)<.01
            log.append((path.name,a,b,*lu,error))
    with (out/'matches.csv').open('w') as handle:
        csv.writer(handle).writerows([('file','start_s','end_s','original_LUFS','revision_LUFS','matched_diff_LU'),*log])
def onsets(k,x,y):
    points=[]
    if k=='sfx':
        points=[(i,'run') for i in runs]+[(1232000+11200*j,'canvas') for j in range(7)]+[(952000,'pop'),(982400,'sole'),(2553600,'die'),(2558976,'corner'),(3470560,'toe'),(3473824,'tape')]
        points+=[(c.i,c.key) for c in cues if c.section=='F' and c.lane in ('dry','room','card') and 60<=c.i/R<=72.3]
    if k=='field':points=[(sec(76.596),'bell'),(sec(76.922),'bell')]
    if k=='music':
        points=[(i,'snare') for i in (940957,1232157,1276957)]
        points+=[(s.pos('F',5)+round((b-120)*P),r['sound']) for b,r in score.original() if 120<=b<146 and r['lane']=='dr']
    rows=[]
    for i,label in points:
        # Local waveform offset over the leading 8 ms, including 1 ms pre-roll.
        n=384
        a=x[i-48:i+n]
        b=y[i-48-96:i+n+96]
        corr=sum(sig.correlate(r,q,mode='valid') for q,r in zip(a.T,b.T))
        norm=np.sqrt(np.sum(a*a)*np.convolve(np.sum(b*b,axis=1),np.ones(len(a)),'valid'))
        c=corr/np.maximum(1e-15,norm)
        lag=int(np.argmax(c))-96
        if not np.any(a):continue
        assert abs(lag)<48,(label,i,lag)
        rows.append((k,label,i,lag,lag/48,c.max()))
    return rows
def main():
    w=list(csv.DictReader((here/'windows.csv').open()))
    old=np.zeros((5824000,2))
    new=old.copy()
    rows=[]
    for k in names:
        x,y=read(k),read(k,'v10')
        old+=x
        new+=y
        ok=np.zeros(len(x),bool)
        slopes=[]
        for row in w:
            if row['stem']!=k:continue
            i,j=int(row['first']),int(row['end_exclusive'])
            ok[i:j]=True
        # Test the outer edges of each union. The board mode fade sits inside its EQ.
        for z in np.flatnonzero(np.diff(ok))+1:
            d=y[z-1:z+1]-x[z-1:z+1]
            slopes.append(abs(d[1]-d[0]).max())
        assert max(slopes,default=0)*8388608<=1
        # Also check both internal boundaries of every automation against nearby slopes.
        for row in w:
            if row['stem']!=k:continue
            for z in (int(row['first']),int(row['end_exclusive'])):
                d=abs(np.diff(y[z-49:z+49],axis=0))
                assert d[48].max()<=max(.002,3*np.delete(d,48,axis=0).max())
        assert np.array_equal(x[~ok],y[~ok])
        print(k,'outside 0 LSB, largest added edge slope LSB',max(slopes,default=0)*8388608,'frames changed',np.any(x!=y,axis=1).sum())
        rows+=onsets(k,x,y)
        del x,y
    with (here/'onsets.csv').open('w') as handle:
        csv.writer(handle).writerows([('stem','contact','nominal_sample','offset_samples','offset_ms','correlation'),*rows])
    print('onsets',len(rows),'max samples',max(abs(row[3]) for row in rows),'min correlation',min(row[-1] for row in rows))
    assert np.array_equal(new,read('mix','v10'))
    assert np.array_equal(old[sec(106.87):sec(107.29)],new[sec(106.87):sec(107.29)])
    mono=np.repeat(new.mean(axis=1)[:,None],2,axis=1)
    print('mono',loud(mono),'RMS loss',level(new)-level(mono),'corr',np.corrcoef(new.T)[0,1])
    del mono
    print('PCM',loud(new),peak(new),'sum verified')
    compare(old,new)
    for i,j in [(60.2,63.94),(69.3,72.3),(53.2,53.45),(76.92,77.05),(94.43,95.36)]:
        print(i,'stereo and phone dBFS old/new',[(float(round(level(z),2)),float(round(level(phone(z)),2))) for z in (old[sec(i):sec(j)],new[sec(i):sec(j)])])
    for folder in ('v9','v10'):
        e,m=map(lambda k:phone(read(k,folder)),('sfx','music'))
        print(folder,'last 13 steps phone median',np.median([level(e[i:i+3360])-level(m[i:i+3360]) for i in runs[-13:]]))
    path=here/'test.m4a'
    ff=['ffmpeg','-v','error','-y','-threads','1']
    sp.run(ff+['-i',str(here/'mix.wav'),'-c:a','aac','-b:a','192k','-threads','1',str(path)],check=True)
    au=np.frombuffer(sp.check_output(ff+['-i',str(path),'-f','f32le','-']),'<f4').reshape(-1,2)
    assert au.shape==new.shape
    lu,tp=loud(au),peak(au)
    print('AAC',lu,tp,'seam',db(abs(au[-1]-au[0]).max()))
    assert abs(lu+14)<=.3 and tp<=-1.5
    path.unlink()
if __name__=='__main__':main()
