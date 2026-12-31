"""Only the new quiet layers may yield to a previously printed peak."""
from clock7 import R,sec,amp,db,pcm,v,np


def guard(m):
    ceiling=amp(-2.035)
    edits=[]
    for a,b in [(23.63,24.283),(58.10,65.),(65.80,66.55)]:
        # Filter each padded block in both directions around the cut so
        # sub-sample peaks are measured in their actual mix context.
        i,j=sec(a),sec(b)
        factors=[]
        for l in range(i,j,R//2):
            r=min(l+R//2,j)
            x,y=l-128,r+128
            bed=pcm('sfx',x,y)
            delta=m.track[x:y]-bed
            bed+=pcm('field',x,y)+pcm('music',x,y)  # album is silent here
            def over(z):
                return v.sig.resample_poly(z,8,1,axis=0,window=('kaiser',9.2))[1024:-1024]
            z,d=over(bed),over(delta)
            # Solve for the largest contribution that will fit in *both*
            # channels, with the old mix held fixed.
            margin=(ceiling-np.sign(d)*z)/np.maximum(abs(d),1.e-9)
            factors.append(margin.reshape(-1,16).min(axis=1).clip(0.,1.))
        g=np.concatenate(factors)
        g=v.nd.minimum_filter1d(g,179,mode='nearest')
        for k in range(2):
            g=v.nd.uniform_filter1d(g,73,mode='nearest')
        old=pcm('sfx',i,j)
        new=m.track[i:j]
        new[:]=old+(new-old)*g[:,None]
        # Keep exactly the requested ratio between the two impacts even
        # if the first grain burst and the die happen to add in phase.
        if a==23.63:
            n=sec(.117)
            s=sec(.2)
            correct=.5*v.rms(new[:n]-old[:n])/v.rms(new[s:s+n]-old[s:s+n])
            new[s:s+n]=old[s:s+n]+correct*(new[s:s+n]-old[s:s+n])
        edits.append([a,round(float(-db(g.min())),3),round(float((g<.999).sum()*1000/R),3)])
    print('Local protection (start, max dB, ms affected)',edits,flush=True)
    return edits
