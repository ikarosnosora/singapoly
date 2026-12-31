from finish import *
import subprocess as sp
def main():
    w=list(csv.DictReader((dest/'windows.csv').open()))
    old=np.zeros((5824000,2))
    new=old.copy()
    rows=[]
    for k in names:
        x,y=read(k,'v10'),read(k,'v10b')
        old+=x
        new+=y
        ok=np.zeros(len(x),bool)
        slopes=[]
        for row in w:
            if row['stem']!=k:continue
            i,j=int(row['first']),int(row['end_exclusive'])
            ok[i:j]=True
        # Test the outer edges of each union. 
        for z in np.flatnonzero(np.diff(ok))+1:
            d=y[z-1:z+1]-x[z-1:z+1]
            slopes.append(abs(d[1]-d[0]).max())
        assert max(slopes,default=0)*8388608<=1
        # Check local slopes at all edit edges.
        for row in w:
            if row['stem']!=k:continue
            for z in (int(row['first']),int(row['end_exclusive'])):
                d=abs(np.diff(y[z-49:z+49],axis=0))
                assert d[48].max()<=max(.002,3*np.delete(d,48,axis=0).max())
        assert np.array_equal(x[~ok],y[~ok])
        print(k,'outside 0 LSB, largest added edge slope LSB',max(slopes,default=0)*8388608,'frames changed',np.any(x!=y,axis=1).sum())
        rows+=onsets(k,x,y)
        del x,y
    with (dest/'onsets.csv').open('w') as handle:
        csv.writer(handle).writerows([('stem','contact','nominal_sample','offset_samples','offset_ms','correlation'),*rows])
    print('onsets',len(rows),'max samples',max(abs(row[3]) for row in rows),'min correlation',min(row[-1] for row in rows))
    assert np.array_equal(new,read('mix','v10b'))
    assert np.array_equal(old[sec(106.87):sec(107.29)],new[sec(106.87):sec(107.29)])
    mono=np.repeat(new.mean(axis=1)[:,None],2,axis=1)
    print('mono',loud(mono),'RMS loss',level(new)-level(mono),'corr',np.corrcoef(new.T)[0,1])
    del mono
    print('PCM',loud(new),peak(new),'sum verified')
    for i in runs:
        if i not in [3371200,3460800]:
            assert np.array_equal(old[i:i+4800],new[i:i+4800])
    print("Other 43 strides unchanged through 100 ms")
    path=dest/'test.m4a'
    ff=['ffmpeg','-v','error','-y','-threads','1']
    sp.run(ff+['-i',str(dest/'mix.wav'),'-c:a','aac','-b:a','192k','-threads','1',str(path)],check=True)
    au=np.frombuffer(sp.check_output(ff+['-i',str(path),'-f','f32le','-']),'<f4').reshape(-1,2)
    assert au.shape==new.shape
    lu,tp=loud(au),peak(au)
    print('AAC',lu,tp,'seam',db(abs(au[-1]-au[0]).max()))
    assert abs(lu+14)<=.3 and tp<=-1.5
    path.unlink()
if __name__=='__main__':main()

