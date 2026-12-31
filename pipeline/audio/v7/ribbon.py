"""Retiming the two ribbon takes without disturbing the screen and stadium."""
from clock7 import at,sec,amp,db,level,pcm,stereo,v,np,R,F
from session import read
import foley
from measure import printed_offset

MOVE={'silk':(71.370,'鞋尖触带'),'edge':(71.438,'绸带断开')}
LEFT,RIGHT=sec(71.370),sec(71.690)


def ribbon(m):
    # Same dry waveforms and room returns as v6. Include the other
    # simultaneous effects before the saturator, including the roar.
    # A very faint return from the preceding footstep stays in the print.
    a,b=at('F',30.64),at('F',32)
    lanes={k:v.bus(b-a) for k in ('dry','room','water')}
    shifted=lanes['dry'].copy()
    originals={}
    for c in read():
        if not a<=c.i<b or c.lane not in (*lanes,'card'):continue
        lane='room' if c.lane=='card' else c.lane
        x=foley.card(c) if c.lane=='card' else foley.custom(c)
        v.sumat(lanes[lane],c.i-a,x,amp(c.gain),c.pan)
        if lane=='dry':
            dest=sec(MOVE[c.key][0]) if c.key in MOVE else c.i
            v.sumat(shifted,dest-a,x,amp(c.gain),c.pan)
            if c.key in MOVE:originals[c.key]=(c,stereo(x,c.pan))
    def cook(dry):
        return foley.finish(dict(room=lanes['room'].copy(),water=lanes['water'].copy(),dry=dry))
    src=slice(LEFT-a,RIGHT-a)
    old=cook(lanes['dry'])[src]
    new=cook(shifted)[src]
    ref=m.track[LEFT:RIGHT]
    # Recover the previous master envelope locally using a 2 ms stereo
    # least-squares fit. It varies through the music stop and silk impact.
    def smooth(x):
        return v.nd.uniform_filter1d(x.astype('d').sum(axis=1),97,mode='nearest')
    gain=(smooth(old*ref)/np.maximum(smooth(old*old),1e-10))[:,None]
    error=level(ref-old*gain)
    assert error<-73, error
    print('v6 reconstruction error dBFS',round(error,2),flush=True)
    # At the earlier contact the music is still up. Fit just the moved
    # contact to the remaining headroom, leaving both the score and the
    # approved tear alone. Do this after modelling the nonlinear sum.
    silk,x=originals['silk']
    without=shifted.copy()
    v.sumat(without,LEFT-a,x,-amp(silk.gain))
    touch=(new-cook(without)[src])*gain
    diff=(new-old)*gain
    diff[-sec(.044):]*=np.cos(np.linspace(0,np.pi/2,sec(.044)))[:,None]**2
    z=ref+diff
    other=pcm('music',LEFT,RIGHT)+pcm('field',LEFT,RIGHT)+pcm('album',LEFT,RIGHT)
    t=np.arange(len(touch))/R
    shape=np.cos(np.pi/2*np.clip((t-.015)/.021,0,1))**2
    active=touch*shape[:,None]
    def peak(y):
        return v.peak((y+other)[:sec(.046)],8)
    untrimmed=peak(z)
    lo,hi=0.,1.
    if untrimmed>amp(-2.03):
        for _ in range(13):
            mid=(lo+hi)*.5
            if peak(z-(1-mid)*active)>amp(-2.03):hi=mid
            else:lo=mid
        z-=(1-lo)*active
    else:
        lo=1.
    print('Touch, raw and adjusted dBTP, leading gain dB',db(untrimmed),db(peak(z)),db(lo),flush=True)
    assert peak(z)<amp(-1.9)
    ref[:]=z
    for key,(s,label) in MOVE.items():
        c,x=originals[key]
        i=sec(s)
        note=f'原声提前 {(c.i-i)/R*1000:.3f} ms'
        if key=='silk':note+=f'，触带最初 15 ms 降 {abs(db(lo)):.2f} dB，至 36 ms 恢复'
        m.record(i,len(x),label,note,x*amp(c.gain))
    return originals


def alignment(work,originals):
    stats=[]
    for key,(c,x) in originals.items():
        t,label=MOVE[key]
        for version,centre,track in [('v6',c.i,pcm('sfx',LEFT-4800,RIGHT)),
                                     ('v7',sec(t),pcm('sfx',LEFT-4800,RIGHT,work))]:
            shift,r=printed_offset(track,centre-LEFT+4800,x[:5*F])
            stats.append([label,version,centre,shift,(centre+shift)/R,round(r,4)])
            print('Ribbon match',stats[-1],flush=True)
            assert shift==0 and r>.4
    return stats
