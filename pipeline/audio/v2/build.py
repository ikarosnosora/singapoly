"""SINGAPOLY • 50 bars + 56 frames of ring-out. Run python audio/v2/build.py.
All score positions are in beats from zero, source trims and synthesis in seconds.
No sample libraries. Only the explicitly named phone recordings are opened.
"""
import os
for var in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[var]='1'
from pathlib import Path
import json, subprocess, functools, bisect
import numpy as np
import scipy.signal as sig
import scipy.ndimage as nd
import soundfile as sf
import pyloudnorm as pyln

OUT=Path(__file__).resolve().parent
SRC=Path(os.getenv('SINGAPOLY_SRC','recordings'))
R=48000
P=22400
B=P/R
FPS=60
SPF=R//FPS
SCORE=200*P
TAIL=56*SPF
N=SCORE+TAIL
pi=np.pi
sin=np.sin
exp=np.exp
db=lambda x:20*np.log10(np.maximum(x,1e-12))
amp=lambda d:10**(d/20)
rms=lambda x:np.sqrt(np.mean(x*x))
hz=lambda m:440*2**((m-69)/12)
def pos(bar,beat=1): return (bar-1)*4+beat-1
def grid(b): return int(round(b*P))
def create_rng(seed):
    global gen,U
    gen=np.random.default_rng(seed)
    U=gen.uniform

# One count per shot. Check all cut positions against the signed-off board.
lengths=[
    6,2,1,1,2,6,2,1,2,1,6,2,
    2,2,4,2,1,3,1,1, 2,2,2,2,4,2,3,1,
    2,4,1,3,1,6,3, 3,2,3,2,2,2,4,6,2,4,
    2,1,1,1,1,1,1,2,1,1,1,1,1,1,2,1,1,1,1,2,6,3,
    3,3,3,1,2,2,2, 1,2,2,2,2,2,3,2,3, 4,3,1,2,5,1]
cuts=list(map(int,np.cumsum([0]+lengths)))
assert len(cuts)==90 and cuts[-1]*P==SCORE and cuts[65]==140
cuts[-1]+=TAIL//P   # only the out point of shot 89 moves
assert cuts[-1]*P==N==4524800
def at(n,q=0): return cuts[n-1]+q
def bus(n=N):return np.zeros((n,2),'f')
def time(d):return np.arange(round(d*R))/R
def fade(t,a=.0006,r=.007):
    return np.sin(.5*pi*np.minimum(1,t/a))*np.sin(.5*pi*np.minimum(1,(t[-1]-t)/r))
def norm(x):return x/(np.max(abs(x))+1e-12)
def phase(f):return np.cumsum(f)*(2*pi/R)
def bend(t,f,ratio,tau):return 2*pi*f*(t+(ratio-1)*tau*(1-exp(-t/tau)))
def filt(x,fr,mode='band',order=2):
    return sig.sosfilt(sig.butter(order,fr,mode,fs=R,output='sos'),x,axis=0)
def air(t,l,h):
    x=filt(gen.normal(size=len(t)),[l,h])
    return x/(rms(x)+1e-12)
def puff(t,l,h,tau,a=.0004):
    return norm(air(t,l,h)*exp(-t/tau)*fade(t,a,.004))
def pan(y,p):
    if np.ndim(y)==1:y=y[:,None]
    return y*np.sqrt(1+np.asarray(p)[...,None]*np.array([-1.,1.]))
def sumat(dst,s,y,g=1,p=0):
    n=min(len(y),len(dst)-s)
    if n>0:
        if np.ndim(p):p=p[:n]
        dst[s:s+n]+=g*pan(y[:n],p)
def mix(*layers):
    """Layers of (waveform, gain, delay in s[, pan])."""
    y=bus(max(round(z[2]*R)+len(z[0]) for z in layers))
    for a,g,d,*p in layers:sumat(y,round(d*R),a,g,*p)
    return y
def line(t,*points):return np.interp(t,*zip(*points))
def duck(x,a,b,pre=.006):
    i,j=grid(a),grid(b)
    l=min(i,round(pre*R))
    if l:x[i-l:i]*=np.linspace(1,0,l)[:,None]
    x[i:j]=0
def space(x,d,wet,lo,hi):
    # A few reflections at different walls and a short diffuse tail.
    t=time(d)
    y=bus(len(x))
    for k in range(2):
        h=air(t,lo,hi)*exp(-6.8*t/d)*np.clip((t-.014)/.027,0,1)
        h/=np.linalg.norm(h)
        for i,g in enumerate([.61,-.32,.28,.25,-.2]):
            h[round((.009+U(.001,.006)+.0108*i)*R)]+=g
        src=.8*x[:,k]+.2*x[:,1-k]
        y[:,k]=sig.oaconvolve(src,h.astype('f'))[:len(x)]
    x+=y*wet
def resonance(t,f,modes,damp,b=1):
    y=0
    for k,v in modes:
        if f*k<17600:
            y+=v*sin(bend(t,k*f,b,.008)+U(-.43,.43))*exp(-t*(.89+.11*k)/damp)
    return y
def plate(f,d,tau,kind='wood',b=1.075):
    t=time(d)
    modes={'wood':[(1,1),(2.68,.34),(4.09,.43),(6.8,.16),(9.23,.12)],
           'pot':[(1,1),(1.47,.49),(2.724,.39),(3.132,.31),(4.75,.28),(7.24,.12)],
           'brass':[(1,1),(1.005,.39),(1.998,.31),(2.42,.22),(4.45,.16),(5.43,.14)],
           'block':[(1,1),(1.86,.48),(3.17,.46),(4.24,.35),(7.95,.14),(10.03,.13)]}[kind]
    return norm((resonance(t,f,modes,tau,b)+.22*air(t,1250,8150)*exp(-t/.004))*fade(t))
def shoe(f,d=.19):
    t=time(d)
    w=phase(f*(1-.58*exp(-t/.015)+.135*exp(-t/.042)))
    return norm((sin(w+.91*sin(2*w)*exp(-t/.012))+.22*sin(2*w-.38)+.08*air(t,750,4700)*exp(-t/.023))*exp(-t/.043)*fade(t,.001))
def fruit(f,d=.28):
    # Short, nasal, downward-twanging gourd. Its off-beat is left unquantized.
    t=time(d)
    w=phase(f*(1+.71*exp(-t/.024)-.048*sin(2*pi*8*t)*exp(-t/.12)))
    x=sin(w+1.58*exp(-t/.068)*sin(w*2.01))+.52*sin(w*2.006)+.19*sin(w*3.26)*exp(-t/.038)
    x+=.18*air(t,820,3100)*exp(-t/.027)
    return norm(np.tanh(x*1.37)*exp(-t/.092)*fade(t,.0009))
def buckle(f,d=.39):
    return mix((plate(f,d,d*.27,'brass',1.011),1,0,-.12),
               (plate(f*2.16,.086,.019,'pot'),.37,.013,.23))
def whistle(d,start,end):
    t=time(d); w=phase(start*(end/start)**(t/d))
    return norm((sin(w)+.14*sin(w*2))*fade(t,.012,d*.51))
def stamp(i):
    m,r=divmod(i,P*4)
    beat,off=divmod(r,P)
    return {'sample':i,'t':round(i/R,9),'frame60':int((i+SPF//2)//SPF),
            'beat':f'{m+1}.{beat+1}','offset_samples':off}
def log(b,name,stem='mark',n=None,dur=None,**more):
    i=grid(b)
    if not n:n=bisect.bisect_right(cuts,b)
    data=dict(shot=n,name=name,track=stem,**stamp(i))
    if dur is not None:data.update(end_sample=min(N,grid(b+dur)),dur=round((min(N,grid(b+dur))-i)/R,9))
    cues.append({**data,**more})
def hit(track,b,name,y,g=1,p=0,n=None,**extra):
    sumat(tracks[track],grid(b),y,g,p)
    stem='music' if track in ('dr','bass','comp','solo') else track
    log(b,name,stem,n,len(y)/P,**extra)
def fx(n,q,name,y,g=1,p=0):
    hit('sfx',at(n,q),name,y,g,p,n)

@functools.lru_cache(2)
def raw(num):
    suffix='MOV' if num in (6,7,8,14,15) else 'mov'
    path=SRC/f'rec-{num:02d}.{suffix}'
    data=subprocess.check_output(['ffmpeg','-nostdin','-loglevel','error','-threads','1','-i',str(path),
        '-map','0:a:0','-vn','-ac','2','-ar',str(R),'-f','f32le','-'])
    return np.frombuffer(data,'<f4').reshape(-1,2).astype('d'),path.name
def suppress(x,strength):
    # Estimate the PA/room floor per frequency. Same smooth gain for both ears.
    f,t,z=sig.stft(x.T,R,nperseg=1920,noverlap=1680)
    mag=np.mean(abs(z),axis=0)
    base=np.percentile(mag,38,axis=1,keepdims=True)
    mask=1-strength*np.minimum(1,(1.6*base/(mag+1e-10))**1.5)
    z*=nd.gaussian_filter(mask,(1.12,2.1))
    return sig.istft(z,R,nperseg=1920,noverlap=1680)[1].T[:len(x)]
def site(n,num,start,beats,name,target=None,lo=70,hi=13100,q=0,attack=.018,tail=.055,
         gain=0,special=None,curve=None):
    src,fn=raw(num)
    i=round(start*R); size=grid(beats)
    x=src[i:i+size].copy()
    assert len(x)==size, (n,fn,len(x),size)
    x=filt(x,[lo,hi],order=3)
    if special=='pa':
        x=suppress(x,.60)
    if special=='shout':x=suppress(x,.53)
    if special in ('bell','crowd'):
        for f,a in ((1580,.38),(2794,.72),(3430,.61),(3715,.63)):
            b,c=sig.iirnotch(f,12,fs=R)
            x+=a*(sig.lfilter(b,c,x,axis=0)-x)
    edits={}
    if num==7:
        # The stereo bird track loses its centre on phone speakers.
        x=.42*x+.58*x.mean(1,keepdims=True)
        if n==25:
            # Close breath at 6.36 s, then a thin squeak. Cut before both,
            # filling only the tail with the same filtered, quiet roadside.
            a,b=round(6.23*R)-i,round(6.35*R)-i
            donor=round(5.58*R)-i
            bed=x[donor:donor+size-a].copy()
            bed*=rms(x[a:b])/rms(bed[:b-a])
            angle=np.linspace(0,pi/2,b-a)[:,None]
            x[a:b]=np.cos(angle)*x[a:b]+sin(angle)*bed[:b-a]
            x[b:]=bed[b-a:]
            edits['ambience_patch']=dict(src_in=5.58,src_out=round((i+donor+len(bed))/R,9),
                                           replace_from=6.23,crossfade_end=6.35)
    if special=='insect':
        x=.68*x+.32*x.mean(1,keepdims=True)
    t=np.arange(size)/R
    if target is not None:x*=amp(target)/(rms(x)+1e-10)
    x*=fade(t,attack,tail)[:,None]
    if curve:x*=amp(line(t,*curve))[:,None]
    hit('field',at(n,q),name,x,amp(gain),n=n,file=fn,src_in=round(i/R,9),src_out=round((i+size)/R,9),
        hp=lo,lp=hi,trim_db=gain,**edits)
def location():
    # rec-01 is 2.84 s. Overlap a second pass of its middle, never let the live-photo tail squeak through.
    site(2,1,.03,5.26,'舷窗内',lo=45,hi=4800,gain=-10,tail=.21)
    site(6,1,1.02,2.16,'机舱续至第一批楼',lo=45,hi=4800,q=-1.16,gain=-10,attack=.20,tail=.012)
    site(14,3,.2,2.7,'绳索过渡到实风',-32,105,7100,tail=.31)
    site(16,4,1.32375-B,2,'头盔重响',-19,106,11200,attack=.05,tail=.12,
         curve=[(0,-10),(.345,-9),(.46,0),(.59,0),(.78,-5)])
    log(at(16,1),'实录重响落点',n=16)
    site(23,7,3.657,2,'草边的鸟鸣',-30,5000,12700,tail=.018)
    site(25,7,5.05,4,'空路·原鸡和远鸟',-35,3370,11800,attack=.01,tail=.105)
    site(27,8,.45,3,'虫鸣',-37,1400,11000,special='insect',tail=.009)
    site(29,11,0,6,'老巴刹·远处人群',-35,220,4300,tail=.18)
    site(30,9,0,1.3/B,'夜市',-31,155,6100,tail=.15)
    site(32,12,.60,1.48,'攀爬架下',-29,165,6800,tail=.07)
    # Continue the 2.8 s sync take over the still with an overlapping section from earlier.
    site(34,6,3.05,6.42,'阳台的雨',lo=72,hi=16000,gain=8,attack=.015,tail=.18)
    site(35,6,1.66,3,'同一场雨·瓷面',lo=72,hi=16000,gain=8,attack=.19,tail=.022)
    site(65,14,6.45,.40/B,'计时垫现场',-6.4,187,5160,q=1.035,attack=.008,tail=.106,gain=-9,special='shout')
    site(66,15,8.47,6,'走回来·六拍同期',-24,114,10200,attack=.0016,tail=.148,special='pa',
         curve=[(0,-2.1),(.75,-1.7),(.94,0),(2.36,0),(2.67,-5),(2.727,-18)])
    log(at(66)+1.43/B,'现场动作·无配音',n=66)
    log(at(66)+1.70/B,'现场动作二',n=66)
    site(74,18,1.27,2,'车厢实声推亮',-23,65,10400,attack=.021,tail=.012,
         curve=[(0,-6),(.65,0),(.925,4)])
    site(76,10,.61,3,'户外水边',-32,340,10900,tail=.20)
    site(80,13,.55,2,'花心落水',-23,200,13200,attack=.009,tail=.085)
    site(81,16,.13,2.02/B,'两声实钟',-20,175,10700,tail=.39,special='bell',
         curve=[(0,0),(1.25,0),(1.58,-6),(2,-18)])
    for k,t in enumerate([.35625,.684]):
        log(at(81)+(t-.13)/B,['钟槌轻触','钟体主击'][k],n=81)
    site(83,17,.45,3,'合影·现场人群',-26,175,6600,attack=.035,tail=.155,special='crowd')


# ---------------- Original score, voices and kit ----------------
def low(m,length,glide=0):
    t=time(length+.035)
    f=hz(m)
    # Picked electric bass, wound string against a round sub oscillator.
    p=phase(f*(1+.08*exp(-t/.012))*2**(glide*np.clip((t-length+.066)/.076,0,1)**2/12))
    x=sin(p)
    for h in range(2,18):
        a=sin(.82*h)*(.26+.74*exp(-t*(h+1)/.46))/h**.69
        x+=a*sin(h*p*(1+.000023*h**2)+.29*h)
    x+=.08*air(t,650,2900)*exp(-t/.009)
    return norm((np.tanh(1.45*x)+.42*sin(p))*fade(t,.002,.041)*(.66+.34*exp(-t/.17)))
def tines(m,d,tone='key'):
    # Paired tines and a loose hammer, with a soft, drifting sustain.
    t=time(d+.105)
    f=hz(m)
    k={'key':.72,'toy':1.71,'dusk':.33,'stab':1.35}[tone]
    a=exp(-t/(.046 if tone=='stab' else .19))
    drift=U(0,2*pi)
    w=2*pi*f*(t+.000127*sin(t*11.4+drift)+.00016*(1-exp(-t/.02)))
    x=sin(w+k*(.07+.68*a)*sin(2.003*w))
    x+=.44*sin(w*2.0008+.8+k*a*sin(w))*(.24+.76*a)
    x+=.18*k*sin(3.982*w+.11)*a+.27*sin(1.0053*w)*(.8-.3*a)
    x+=.17*k*sin(6.047*w)*exp(-t/.045)+.09*k*air(t,800,4300)*exp(-t/.007)
    if tone=='toy':
        x+=.44*sin(2.46*w)*exp(-t/.044)+.32*sin(5.34*w)*exp(-t/.022)
    env=fade(t,.027 if tone=='dusk' else .0015,.11)
    env*=.34+.66*exp(-t/(.085 if tone=='stab' else .49))
    return norm(np.tanh(x*.93)*env)
def tape(m,d,bright=1):
    # Palm-muted, formant-coloured chord stabs, tape scrape in the first 40 ms.
    t=time(d+.055);f=hz(m)
    ph=phase(f*(1-.031*exp(-t/.011)+.0024*sin(t*24+U(0,6))))
    y=0
    e=exp(-t/.093)
    for k in range(1,min(int(12000/f),24)):
        q=f*k
        weight=.42+1.25*exp(-((q-685-312*e)/475)**2)+bright*exp(-((q-1820)/1130)**2)
        y+=weight*np.cos(k*.66)*sin(k*ph+.17*k)*(.54+.46*exp(-k*t/.64))/(k**.93)
    y+=air(t,920,5000)*exp(-t/.013)*.086
    return norm(np.tanh(1.85*y)*(.58+.42*e)*fade(t,.005,.061))
def skin(kind,v=1):
    if kind=='kick':
        t=time(.371); w=bend(t,51,2.32,.034)+2*pi*1.8*(1-exp(-t/.0042))
        x=sin(w)+.32*sin(1.94*w)*exp(-t/.061)+.17*sin(3*w)*exp(-t/.028)
        x+=.31*air(t,770,2800)*exp(-t/.004)+.16*air(t,91,210)*exp(-t/.081)
        return norm(np.tanh(x*1.56)*exp(-(t/.153)**1.54)*fade(t,.00033))
    if kind=='sn':
        t=time(.31); w=bend(t,185*U(.979,1.029),1.48,.013)
        s=sin(w)+.51*sin(1.625*w+.34)+.22*sin(w*2.52)
        x=s*exp(-t/.054)+.81*air(t,500,1750)*exp(-t/.036)
        for delay,g in [(0,.85),(.006,.41),(.019,.63)]:
            u=np.maximum(t-delay,0)
            x+=g*air(t,1050,9700 if v>.4 else 6100)*exp(-u/(.045+v*.013))*(1-exp(-u/.0012))
        x+=.74*air(t,2600,10800)*exp(-t/.003)
        return norm(np.tanh(x*.99)*fade(t,.00041))
    if kind=='rim':
        t=time(.098)
        return norm(plate(398*U(.94,1.07),.098,.015,'block',1.19)+.81*puff(t,580,5800,.009))
    if kind=='shell':
        return plate(U(187,230),.135,.033,'wood',1.62)
    d={'hat':.095,'open':.265,'crash':1.31,'brush':.145}[kind]
    t=time(d)
    if kind=='brush':
        return norm(air(t,3500,12700)*fade(t,.034,.089)*(.65+.35*sin(91*t)))
    metal=np.prod([np.sign(sin(2*pi*U(.96,1.04)*f*t)) for f in [731,1085,2717,3611]],axis=0)
    x=.52*filt(metal,5000,'high')+.52*air(t,6200,15200)+.23*air(t,3660,8800)
    if kind=='crash':
        x+=.33*air(t,1400,8800)
        for f in [1260,1830,2310,3170,4665,7210]:
            x+=.07*sin(bend(t,f,1.011,.09))
    return norm(np.tanh(1.1*x)*exp(-t/d*(3.87 if kind=='crash' else 5.4))*fade(t,.00056,.012))

def drum(b,kind,v=1,p=0):
    g={'kick':.74,'sn':.389,'rim':.26,'shell':.25,'hat':.12,'open':.14,'brush':.108,'crash':.175}[kind]
    if kind=='kick':kicks.append((grid(b),v))
    hit('dr',b,kind,skin(kind,v),g*v,p)
def bass(b,m,l,v=1,slide=0):
    hit('bass',b,'电贝司',low(m,B*l,slide),.464*v,midi=m)
def note(b,m,l=.47,v=1,kind='lead',p=0):
    d=B*l
    if kind=='lead':
        x=mix((tines(m,d,'toy'),.68,0,-.14),(plate(hz(m),d+.11,.105,'wood',1.013),.59,.002,.18))
    elif kind=='buckle':x=buckle(hz(m),d+.105)
    elif kind=='gourd':x=fruit(hz(m),d+.08)
    elif kind=='shoe':x=shoe(hz(m),d+.05)
    elif kind=='reed':x=tape(m,d)
    elif kind=='bronze':x=plate(hz(m),d+.15,.15,'brass',1.008)
    else:x=tines(m,d,kind)
    hit('solo',b,kind,x,v*.225,p,midi=m)
# Voicings deliberately leave the bottom to the bass player.
voicings={
 'Cm9':[51,58,62,67], 'Eb6':[55,60,65,70], 'Fm9':[56,63,67,72],
 'Ab':[55,60,63,70], 'G7':[53,59,63,68], 'Gm':[53,58,62,69],
 'Bb':[53,60,62,67], 'F13':[51,57,62,67], 'Db':[53,60,63,68],
 'Csus':[55,58,65,67], 'Eb9':[55,58,62,65], 'Bbsus':[53,56,60,63],
 'Ab6':[53,58,60,63], 'Fm':[53,56,60,63]}
def chord(b,key,l,v=1,voice='key'):
    notes=voicings[key]
    for j,m in enumerate(notes):
        x=tape(m,l*B,.86) if voice=='tape' else tines(m,l*B,voice)
        hit('comp',b+j*.005,key+'·'+voice,x,v*.098*(1 if j<3 else .83),[-.41,.38,-.24,.48][j],midi=m)
def pocket(bar,ks,sns,hats,ghosts=(),v=1,rim=False):
    b=pos(bar)
    for j in ks:drum(b+j/4,'kick',v*(1 if j%4==0 else .81))
    for j in sns:drum(b+j/4+.007,'rim' if rim else 'sn',v*(.58 if bar in (30,31) and j==12 else 1),.038)
    for j in ghosts:drum(b+j/4+.017,'sn',.24*v,U(-.32,.32))
    for j,ch in enumerate(hats):
        if ch=='-':continue
        name={'x':'hat','X':'hat','o':'open','s':'brush','r':'rim','w':'shell'}[ch]
        swing=(.014 if bar>=29 else .030) if j%2 else .004
        drum(b+j/4+swing,name,v*{'x':.47,'X':.86,'o':.94,'r':.62,'s':.77,'w':.65}[ch]*U(.88,1.1),
             .23 if name=='hat' else -.38 if name in ['open','brush'] else .46)
def linebass(bar,phrase,v=1):
    for j,m,len16,*tail in phrase:
        bass(pos(bar)+j/4,m,len16/4,v*(.78 if m>=43 else 1),*tail)
HEAD=[60,65,67,70,74,75]       # Sea, shore, houses, towers, glass, lion
def theme(b,step,scene):
    full=scene=='home'; rev=scene=='tide'
    for j,m in enumerate(HEAD[::-1] if rev else HEAD):
        z=b+j*step
        v=[.87,.91,.79,1,.83,1.13][j]*(.84 if rev else 1)
        note(z,m,step*.71,v,'lead',-.11)
        if not rev:
            note(z+.012,m-12,step*.65,.56*v,'shoe',-.36)
            note(z+.021,m,step*.9,.41*v,'buckle',.43)
        if full:
            note(z+.063,[48,53,51,55,58,60][j],step*.91,1.35,'gourd',.06)
        if scene=='sea' and j in (1,3,5):
            note(z+.28,m-12,.53,.45,'bronze',.41)
        if scene=='bay' and j in (2,4):
            note(z+.49,[55,58][j//2-1],.46,.51,'key',.38)
        log(z,{'sea':'生长','bay':'两枚','home':'三枚','tide':'沉下'}[scene]+f'·{j+1}',midi=m)


def score():
    create_rng(90205)
    # Only one note comes out of the motor, its top partial becomes C4.
    t=time(B*4)
    p=phase(hz(48)*2**(line(t/B,(0,-5),(.87,-5),(1.96,0),(4,0))/12))
    x=(sin(p)+.58*sin(2*p+.16*sin(3*p))+.17*sin(3.008*p)+.21*sin(2.0045*p)
       +.086*air(t,255,1700))*fade(t,.37,.078)
    hit('solo',8,'舷窗长音',x,.092)
    log(9,'抬高');log(10,'停在 C')
    theme(12,1,'sea')
    for b,k,d in [(12,'Csus',1.42),(13.56,'Fm9',1.92),(15.5,'Bb',1.25),(17,'Eb9',1.31)]:
        chord(b,k,d,.78,'dusk')
    linebass(4,[(0,36,5),(6,41,4),(11,34,4)])
    pocket(4,[4,10],[12],'----x-X-w-x-s-X-',v=.81)
    pocket(5,[0,4,10],[12],'x-X--sX-x-r-x-w-',v=.87)
    linebass(5,[(0,34,3),(4,39,5),(10,46,1.8),(14,38,1.7)])
    chord(18.5,'Eb6',.38,.78,'stab')
    pocket(6,[0,7,10],[4,12],'x-Xrx--wX-sx--o-',v=.73,rim=True)
    linebass(6,[(0,36,5),(7,43,2),(10,46,1.5),(13,34,2.9)])
    for b,k in [(20.65,'Cm9'),(22.54,'Bbsus')]:chord(b,k,.28,.87,'tape')
    drum(24,'kick',.78);bass(24,39,.8,.88);chord(24,'Eb9',.55,.78)
    # Sentinel pauses: no underscore to the bird, the roll or the five steps.
    pocket(9,[0,3,7,10],[4,12],'X-xso-xrX-xwX-ox',[9,15],.92)
    linebass(9,[(0,41,2.7),(3,48,2),(7,39,2.7),(10,41,3),(14,36,1.5)])
    chord(32,'Fm9',1.23,.76);chord(33.73,'Fm9',.31,.82,'tape')
    chord(34.52,'F13',.48,.85,'stab')
    pocket(10,[0,10],[8],'--X---s---X---x-',v=.78)
    linebass(10,[(0,34,6),(7,41,2),(10,38,3),(14,39,1.9)],.9)
    chord(36,'Bb',2.2,.82,'key');chord(38.5,'Eb6',1.22,.73)
    for b,m,d in [(32,75,.64),(32.84,74,.26),(33.26,72,.39),(34,67,.62),
                  (34.68,65,.29),(35.52,67,.42),(36,70,1.2),(37.56,65,.62),(38.5,67,1)]:
        note(b,m,d,.97,'lead')
    for b,m in [(33.55,53),(35.03,55),(37.08,58),(39.29,51)]:
        note(b,m,.29,.72,'gourd',.23)
    # The wheel stops exactly 0.7 s after the arms start.
    for b,k in [(44.5,'kick'),(44.51,'crash'),(45,'sn'),(45.75,'kick'),(46.5,'kick'),(47,'sn')]:
        drum(b,k,.92)
    for b,m,l in [(44.5,39,.8),(45.75,46,.38),(46.5,36,.35),(47,43,.39)]:
        bass(b,m,l)
    chord(44.5,'Eb9',.91,1.15,'tape');chord(46,'Cm9',.43);chord(47,'Cm9',.38)
    for b,m in [(44.5,75),(45,79),(45.75,75),(46,72),(47,67)]:
        note(b,m,.32,1,'lead')
    for b,m in [(50,36),(51,38)]:
        bass(b,m,.76,1.1);drum(b,'kick',1.1)
        chord(b,'Csus' if b==50 else 'G7',.41,.96,'tape')
        note(b+.58,m+12,.31,.8,'gourd')
    # Dirt kick, then lose one instrument with each stop in town.
    pocket(17,[4,10],[4,12],'----o-r-x-X-x--s',v=.88)
    linebass(17,[(4,41,3),(10,36,4),(15,38,1.3)],.94)
    chord(65,'Fm9',.5,.96,'tape')
    chord(66.5,'Cm9',1.1,.63)
    for b,m in [(66,60),(66.76,63),(67.5,55),(70.25,51)]:
        note(b,m,.39,.9,'gourd',-.2)
    pocket(18,[0,8],[4],'--s---x----w----',v=.59,rim=True)
    bass(68,39,1.56,.76);chord(68,'Eb6',2.17,.68,'dusk')
    bass(70,34,.67,.63)
    for b,m in [(72,32),(76,36)]:
        bass(b,m,.69,.92);drum(b,'kick',.66)
    # 25.1–2 remains empty. The foil is the pickup to a one-bar drum solo on paper.
    for i in range(8):
        drum(98+i/4,'shell' if i%3 else 'sn',.19+i*.046,(-1)**i*.31)
    bass(98,31,1.93,.71,5)
    for j,b in enumerate([100,101,102,102.5,103,103.25,103.5,103.75]):
        drum(b,'kick' if j in (0,2,4) else 'sn',.96 if j<5 else .74)
        note(b,[48,51,55,58,60,63,65,67][j],.29,.99,'reed',.21)
    chord(100,'Cm9',1.8,.78,'dusk');chord(102,'Bbsus',1.67,.93,'key')
    bass(100,36,1.6,1.12);bass(102,34,1.8,1,5)
    # Running: begin in low register, let daylight change the harmony at 31.
    pocket(29,[0,6,8,11],[4,12],'X-X-x-owX-Xrx-os',[7,14],1.02)
    pocket(30,[0,3,6,10,14],[4,12],'Xsx-X-oxX-X--sXx',[9],1.01)
    linebass(29,[(0,36,5.6),(6,43,1.8),(8,36,2.7),(11,48,2.5),(14,34,1.9)])
    linebass(30,[(0,32,2),(3,39,2.6),(6,44,2),(9,39,1.4),(11,32,2),(14,34,2,5)])
    for b,key in [(112,'Cm9'),(116,'Ab')]:
        chord(b,key,3.64,.89,'dusk')
        for q in [.76,1.5,2.73]:chord(b+q,key,.26,.89,'tape')
    pocket(31,[0,6,9,14],[4,12],'X-xrX-xso-xxX-xs',[7,11],1.04)
    linebass(31,[(0,39,4.9),(6,46,2),(9,39,2.7),(12,38,1.75),(14,36,2)])
    chord(120,'Eb6',2.13,.95,'key');chord(122.25,'Bb',1.42,.85)
    drum(122,'crash',1.16,-.36)
    for j,m in enumerate(HEAD):
        z=120+j*.5
        note(z,m,.44,1.18);note(z+.008,m-12,.39,.61,'reed',.25)
    # One sustained upper structure on a new bass, open out at the wheel.
    bass(124,32,2.91,.97)
    chord(124,'Ab',2.94,1.24,'dusk')
    note(124,75,2.75,.91,'key',-.24)
    note(126,79,.98,.88,'bronze',.3)
    chord(126,'Ab6',.91,.65,'key')
    for j in range(4):
        drum(127+j/4,'sn' if j%2 else 'kick',[.79,.44,.72,.75][j])
        drum(127+j/4,'hat',1 if j==0 else .68,-.32)
    bass(127,34,.91);chord(127,'Bbsus',.74,1.04,'tape')
    pocket(33,[0,3,6,8,11,14],[4,15],'XxXsx-XxXrXw--ox',[7,9,10],1.08)
    linebass(33,[(0,36,2.8),(3,43,2.6),(6,48,1.5),(8,36,2.8),(11,34,1),(14,36,2)])
    for j,m in [(0,75),(2,74),(3,72),(6,67),(8,65),(9,67),(10,70),(11,72),(14,75)]:
        note(128+j/4,m,.28,1.07)
        note(128+j/4,m-12,.24,.71,'reed',.19)
    chord(128,'Cm9',1.54,.96,'key');chord(130,'Fm9',.83,1,'tape')
    pocket(34,[0,5,8,10,14],[4,12],'XxXsx-Xxo-xrX-Xx',[3,7,15],1.09)
    linebass(34,[(0,41,4.7),(5,48,2),(8,34,1.8),(10,41,3),(14,34,1.9)])
    for z,key in [(132,'Fm9'),(134,'Bbsus'),(136,'Bb')]:
        chord(z,key,1.85,1.05,'key');chord(z+.5,key,.42,.93,'tape')
    for b,m,d in [(132,65,.68),(132.76,67,.4),(133.5,70,.42),(134,72,.81),
                  (135,75,.63),(135.74,72,.26),(136,74,1.56)]:
        note(b,m,d,1.02);note(b,m-12,d,.86,'reed',.21)
    bass(136,34,1.91,1.18,5)
    drum(136,'kick',1);drum(137.5,'kick',.81)
    roll=[0,.25,.5,.75,1,1.16667,1.33333,1.5,1.625,1.75,1.875]
    for j,q in enumerate(roll):
        drum(136+q,'sn',(.28+.054*j)*(.81 if j%2 else 1),.28*(-1)**j)
    # A held chord straight through the picture cut. No tail into 36.1.
    for b,k,v in [(138,'kick',1.23),(138,'crash',1.33),(138.75,'kick',.94),
                  (139,'sn',1.25),(139,'kick',1.14),(139.5,'open',1.21),(139.75,'kick',1.17)]:
        drum(b,k,v)
    bass(138,39,.73,1.22);bass(138.75,46,.23);bass(139,39,1.34,1.22)
    chord(138,'Eb6',2.3,1.08,'tape');chord(139,'Eb9',1.3,.94,'key')
    for m in [63,70,75]:note(138,m,2.21,.77,'reed',.27*sin(m))
    note(139,79,1.24,1.07,'lead',-.18)
    # Re-enter through the bottom of the medal. The station itself is completely dry.
    bass(148,36,.76,.71)
    theme(168,1,'bay')
    for b,k,m in [(168,'Ab',32),(170,'Bb',34),(172,'Eb9',39)]:
        chord(b,k,1.8,.94,'dusk');bass(b,m,1.45,.87)
        drum(b,'kick',.8);drum(b+.55,'brush',.74,.35)
        drum(b+1,'rim',.81);drum(b+1.51,'hat',.78,-.37)
    chord(174,'Eb6',1.49,.71,'dusk')
    drum(180,'sn',.48,.07)
    # The missing gourd joins as it wedges itself into the gap.
    theme(184.5,.5,'home')
    bass(184.5,36,1.3,.87);bass(186,34,.89,.79);bass(187,39,1.43,.97)
    chord(184.5,'Fm9',1.26,.9);chord(186,'Bb',.82,.83);chord(187,'Eb6',1.52,.98)
    for b,k in [(184.5,'kick'),(185,'rim'),(185.5,'brush'),(186,'kick'),(186.5,'open'),(187,'sn')]:
        drum(b,k,.78)
    theme(188,.5,'tide')
    chord(188.67,'Cm9',2,.79,'dusk');bass(189,36,1.76,.72)
    # The four thumbs are four instances of one synthesized sample, always centre.
    thumb=plate(hz(79),.245,.060,'wood',1.005)
    for n in [48,52,55,59]:
        hit('solo',at(n),'拇指·G5',thumb,.54,n=n,midi=79)


# ---------------- Board, paper, skin, metal, wind ----------------
def thump(f=90,d=.283,ratio=2.4):
    t=time(d);w=bend(t,f,ratio,d*.043)
    x=sin(w)+.43*sin(1.482*w)*exp(-t/.025)+.46*air(t,68,350)
    return norm(np.tanh(1.11*x)*exp(-t/(d*.214))*fade(t))
def strike(f=324,base=.34,h=.43):
    t=time(.167)
    return mix((plate(f,.16,.023,'block',1.27),.65,0),
               (puff(t,375,3510,.017),.73,0),(puff(t,2200,12900,.006),h,.0013),
               (thump(.45*f,.141,1.36),base,.0041))
def step(clay=False):
    # Heel, sole flex, toe. Tiny displaced grit instead of a single noise transient.
    t=time(.134)
    heel=U(72,115); gap=U(.018,.043)
    grains=bus(len(t))
    for _ in range(26 if not clay else 7):
        s=U(.002,.085)
        sumat(grains,round(s*R),puff(time(.014),U(700,1750),U(3100,8700),.0029),
              U(.076,.23)*exp(-s/.062),U(-.24,.24))
    return mix((thump(heel,.165,1.39),.65,0),
               (thump(heel*1.47,.107,1.2),.38,gap),
               (puff(t,170,835,.024,.002),.51,.003),
               (puff(t,970,4650,.029,.008),.21 if clay else .26,gap),
               (grains,.57,.006),
               (plate(U(855,1130),.078,.014,'pot'),.27 if clay else .032,.006))
def paper(f=1):
    t=time(.152/f)
    x=(.43+.57*abs(sin(bend(t,38*f,2.5,.019))))*air(t,470*f,5500*f)*fade(t,.008,.046)*exp(-t/.058)
    return mix((strike(492*f,.44,.64),.39,0), (norm(x),.86,0),
               (strike(241*f,.61,.44),.49,.020/f),(puff(t,1860,9200,.013),.41,.032/f),
               (puff(t,570,5900,.026,.011),.41,.058/f),(claw(),.18,.084/f))
def photo_drop():
    # Bring out the stiff edge, leave the body of the paper intact. Same energy.
    x=paper()
    edge=sig.sosfiltfilt(sig.butter(2,[1350,4200],fs=R,btype='band',output='sos'),x,axis=0)
    y=x+.55*edge*exp(-np.arange(len(x))[:,None]/(.047*R))
    return y*(rms(x)/rms(y))
def rustle(d,film=False):
    y=bus(round(d*R));t=time(d)
    sumat(y,0,air(t,1010,9700 if film else 6400)*fade(t,.015,.033),.065)
    for j in range(round(d*(188 if film else 97))):
        s=U(0,d);q=U(.54,1.19)
        dr=U(.005,.037)
        z=puff(time(dr),1770*q if film else 670*q,11700*q if film else 8190*q,dr*.17,.00017)
        sumat(y,round(s*R),z,U(.14,.75),U(-.61,.61))
    return y*fade(t,.001,.007)[:,None]
def wind(d,f1=135,f2=4900,mode='pass',way=1):
    t=time(d);a=t/d
    s={'pass':sin(pi*a)**2,'rise':a**1.45,'drop':(1-a)**1.56,'bed':np.ones_like(t)}[mode]
    ans=bus(len(t))
    for sign in (-1,1):
        x=air(t,f1,f1*4)+(.16+.33*s)*air(t,f1*3,f2)
        x*=s*fade(t,.022,.049)*(.88+.12*sin(2*pi*U(4,8)*t))
        sumat(ans,0,x,.21,sign*.31+way*.51*(2*a-1))
    return ans
def flyby(d,direction):
    t=time(d);u=t/d
    distance=np.sqrt(1+((u-.55)*4.9)**2)
    wave=t-.082*distance
    power=(1/distance**2)*fade(t,.17,.22)
    x=.69*air(t,62,260)+.52*air(t,227,1380)+.21*air(t,1510,6700)
    for f,v in [(96,.47),(172,.28),(342,.21),(512,.118),(985,.07),(1772,.05)]:
        x+=v*sin(2*pi*f*wave+U(0,2*pi))
    return pan(norm(x*power),np.tanh(4*(u-.5))*.86*direction)
def rolling(d,fn=205,n=14):
    y=bus(round(d*R))
    for j in range(n):
        a=j/n;f=fn*U(.78,1.23)
        sumat(y,round(d*R*a**1.11),strike(f,.45,.27),U(.21,.55),U(-.18,.18))
    t=time(d)
    sumat(y,0,air(t,115,535)*(.3+.7*abs(sin(47*t))),.119)
    return y*fade(t,.009,.033)[:,None]
def friction(d,f1,f2,sharp=False):
    t=time(d)
    p=phase(f1*(f2/f1)**(t/d)*(1+.066*sin(t*71)+.022*sin(t*150)))
    x=sin(p+.6*sin(p*2.12))*np.maximum(0,sin(t*100)*.26+.55)+.19*sin(p*3.13)
    x+=(.34 if sharp else .85)*air(t,590,4650)
    return norm(x*fade(t,.018,.029)*sin(pi*t/d)**.53)
def claw():
    t=time(.04)
    return mix((puff(t,610,6650,.006),.91,0),(plate(U(620,789),.04,.009,'block'),.54,.004),
               (puff(t,940,7200,.004),.54,.018),(thump(210,.052),.21,.002))
def shake():
    t=time(.189)
    return norm((air(t,4700,12500)+.56*air(t,1850,6300))*fade(t,.028,.105)*exp(-t/.087))
def die(f):
    return mix((strike(f,.69,.84),.91,0),(plate(f*2.33,.14,.023,'pot'),.43,.002),
               (thump(f*.27,.129),.48,.004))
def spin():
    t=time(3*B);a=t/(3*B)
    w=phase(161+330*(1-a)**1.57);contact=phase(11+32*(1-a)**2)
    x=(sin(w)+.31*sin(1.76*w)+.25*sin(2.87*w))*.46
    x+=.61*air(t,164,1210)+.24*air(t,921,5750)
    return norm(x*(.26+.74*np.maximum(0,sin(contact))**3)*(.78+.22*sin(.5*pi*a))*fade(t,.005,.013))
def breath(d,rise=False):
    t=time(d);a=t/d
    q=air(t,350,1590)+.59*air(t,2000,4730)+.21*air(t,4750,9800)
    x=q*(.66+.34*sin(12*t))*(a**.8 if rise else (1-a)**.64)
    throat=air(t,229,463)+.45*air(t,510,927)
    x+=throat*(.73+.33*sin(21*t))*sin(pi*a)**1.1
    return norm(x*fade(t,.061,.082))
def whoop(d,f):
    t=time(d);u=t/d
    w=phase(f*(.71+.37*sin(pi*u)**.8+.014*sin(2*pi*5.7*t)+.006*sin(2*pi*31*t)))
    x=sin(w)+.27*sin(2*w+.27)+.14*sin(3*w-.11)+.06*sin(4*w)
    return (x+.15*air(t,370,2600))*sin(pi*u)**1.39
def people(d):
    # A crowd made from independently gliding, vowel-filtered pulse trains.
    t=time(d);y=bus(len(t))
    for j in range(46):
        length=U(.32,1.04);u=time(length)
        f=U(146,367)*(1+.23*sin(pi*u/length)+.037*sin(31*u))
        w=phase(f)
        a=U(505,890);b=U(1070,2020)
        x=np.zeros_like(w)
        for k in range(1,11):
            x+=sin(w*k)*(.36*exp(-((k*f-a)/206)**2)+.21*exp(-((k*f-b)/360)**2)+.12/k)
        x+=.108*air(u,255,2650)
        sumat(y,round(U(0,d*.86)*R),norm(x*fade(u,length*.34,length*.37)),U(.07,.19),U(-.94,.94))
    for p in [-.73,.73]:sumat(y,0,air(t,320,3970),.046,p)
    for j in range(max(4,round(3*d))):
        q=U(.14,d-.22)
        sumat(y,round(q*R),whoop(U(.28,.61),U(310,596)),U(.078,.166),U(-.79,.79))
    space(y,.65,.51,240,4900)
    return norm(y*fade(t,.11,.016)[:,None])
def enamel(d):
    t=time(d)
    # Two loosely riveted plates ring at different rates.
    y=bus(len(t))
    for f,v,tau in [(98,.97,.24),(192,.71,.31),(273,.62,.28),(407,.55,.25),(638,.31,.33),
                    (899,.36,.31),(1132,.25,.44),(1481,.23,.36),(1764,.35,.25),
                    (2340,.28,.26),(3015,.21,.22),(4176,.11,.15),(6145,.17,.111)]:
        w=bend(t,f,1.03,.021)+.46*sin(2*pi*13*t)
        x=sin(w+U(-.4,.4))+.53*sin(w*U(1.001,1.015))
        sumat(y,0,x*exp(-t/tau)*fade(t,.00025,.031),v,U(-.38,.38))
    # Broad, sliding bands of spring steel and a second contact at the base.
    for j in range(33):
        f=U(295,6010)
        x=sin(bend(t,f,U(.971,1.074),.047)+U(-3,3))
        sumat(y,0,x*exp(-t/U(.056,.19))*fade(t),U(.20,.52),U(-.71,.71))
    sumat(y,0,puff(t,610,13200,.067),3.53)
    sumat(y,round(.021*R),strike(344),1.68)
    sumat(y,round(.055*R),strike(707),1.13)
    sumat(y,0,thump(56,.358),2.35)
    for s,f in [(.122,421),(.264,322)]:
        sumat(y,round(s*R),plate(f,.16,.043,'pot',1.11),1.92 if s<.2 else 1.47)
        sumat(y,round(s*R),puff(time(.077),800,4800,.011),1.82 if s<.2 else 1.41)
    return np.tanh(y*.55)*fade(t,.00041,.033)[:,None]
def cards(first,shut):
    # Only the edges touch the board. The flex of the paper peaks as it
    # passes edge-on. A separate seed keeps the rest of the foley identical.
    create_rng(31033)
    def flex(frames,edge):
        d=frames/FPS
        t=time(d)
        env=.21+.79*np.exp(-((t-edge/FPS)/.047)**2)
        return rustle(d)*(env*fade(t,.009,.037))[:,None]
    rise=flex(14,10)*.64
    sumat(rise,0,first)
    fx(31,14/28,'孔雀背翻面',rise,.43,-.23)
    log(2040/28,'第一张牌立起',n=31)
    log(2044/28,'第一张牌正面',n=32)
    log(2049/28,'第一张牌停稳',n=32)
    fx(32,69/28,'牌合拢',flex(14,9),.19,.10)
    # Clear the following pickup without losing the impact at frame 2127.
    contact=shut[:6*SPF]*fade(time(6/FPS),.0002,.069)[:,None]**2
    fx(32,83/28,'牌合上',contact,.56,.22)
    second=flex(23,13)*.76
    sumat(second,0,first)
    fx(33,5/28,'第二张牌翻面',filt(second,3800,'low'),.31,-.10)
    log(2146/28,'第二张牌立起',n=33)
    log(2156/28,'第二张牌铺满',n=33)
def foley():
    create_rng(42050)
    # The two knocks are the same performances when the box is closed again.
    knock=mix((thump(103,.26,1.58),.89,0),(strike(278,.32,.19),.72,.001),
              (plate(146,.209,.057,'block'),.49,.007),(puff(time(.14),950,3950,.026),.27,.006))
    lid=mix((paper(.82),.69,0),(thump(61,.46),.83,0),(wind(.71,80,3600),.54,.015))
    for n,q in [(1,2),(87,0)]:
        fx(n,q,'盒内·轻',knock,.427,.11)
        fx(n,q+1,'盒内·重',knock,.826,-.04)
    fx(1,4,'盖子掀起',lid,.93)
    fx(7,0,'桥上相纸',photo_drop(),.67,-.21)
    fx(7,.5,'过桥一步',step(),.62)
    fx(8,-4/28,'黄鞋·弹出',shoe(hz(72)),.43,-.23)
    fx(9,0,'长椅相纸',paper(1.14),.72,.21)
    fx(9,1,'皮扣翻开',strike(566,.21,.82),.29,.23)
    fx(10,0,'牛仔包·铜扣',buckle(hz(70)),.36,.28)
    fx(11,-4/28,'鞋先落',step(True),.49,-.32)
    fx(11,0,'包落',strike(266),.53,.34)
    fx(11,.84,'掠过樟宜',flyby(2.15*B,1),.46)
    fx(11,2.25,'榴莲·滚入',rolling(.313),.27)
    fx(11,2.42,'榴莲·梗立起',fruit(hz(51),.232),.21)
    bird=mix((whistle(.089,1850,2450),.72,0),(whistle(.139,2490,1410),1,.075))
    fx(11,3.21,'机场一声鸟',bird,.106,-.43)
    fx(11,4-4/28,'鞋让位',shoe(hz(65)),.27,-.51)
    fx(11,4,'包让位',buckle(hz(67),.174),.218,.46)
    for j,q in enumerate([0,.56,1]):
        fx(12,q,f'五点·骰面 {j+1}',die([438,567,379][j]),[.64,.42,.69][j],.19-.17*j)
    for j in range(5):
        fx(12,1.15+j*.17,f'五点·第 {j+1} 步',step(True),.45-.037*j,-.45+.217*j)
    # Cable splices and wheel rumble.
    wheel=rolling(B*2.86,294,11)*.66
    t=time(2.86*B)
    wheel+=pan((.213*air(t,130,690)+.074*sin(2*pi*139*t)+.043*air(t,880,3700))*fade(t,.017,.226),.18)
    fx(13,0,'钢缆接头',wheel,.41,np.linspace(-.3,.49,len(wheel)))
    fx(15,.53,'红车擦过',wind(1.16,83,6690),.45)
    t=time(B*2.5);a=t/t[-1];w=phase(9+52*a**1.7)
    road=(air(t,108,717)+.33*air(t,930,4400))*(.56+.44*sin(w)**8)
    fx(17,0,'滑车轮子',norm(road*fade(t,.038,.012)*(.39+.61*a)),.54,.19-.45*a)
    log(at(18,1.5),'双臂到顶·断轮声')
    fx(19,0,'沙锤·左',shake(),.31,-.57)
    fx(20,0,'沙锤·右',shake(),.32,.57)
    fx(21,0,'二点·骰面 1',die(474),.69,.06)
    fx(21,.94,'二点·骰面 2',die(356),.59,-.13)
    for j in range(2):
        fx(22,j-4/28,'急跳·鞋',step(True),.44,-.34)
        fx(22,j,'急跳·包',strike(319),.45,.33)
    fx(22,.25,'榴莲贴地追',rolling(1.72*B,211,25),.42)
    fx(23,50/28,'趾尖落地',claw(),.37,.15)
    fx(24,0,'鞋底急刹',friction(.302,1162,419,True),.39,-.19)
    fx(24,.63,'追尾·包碰鞋',mix((thump(98),.83,0),(strike(264),.73,0)),.83,.06)
    fx(24,.97,'追尾·榴莲碰包',mix((fruit(130),.65,0),(puff(time(.195),210,1950,.049),.78,0)),.62,.26)
    for j,q in enumerate([.14,.73,1.34]):
        fx(26,q,'鸡脚',claw(),[.21,.19,.14][j],-.39+j*.41)
    for q in [0,.41]:
        fx(28,q,'刨开枯叶',rustle(.234),.65,-.26+.9*q)
    for q,f in [(0,438),(.52,492),(1.44,300)]:
        fx(29,q,'纸灯笼轻碰',mix((strike(f),.48,0),(paper(1.21),.47,.007)),.23,.29*sin(q*3))
    fx(29,.25,'榴莲入街',rolling(.461,183,9),.29)
    fx(30,1.5,'叶尖抖',rustle(.18),.43,.09)
    fx(30,2,'跳上木桌',mix((strike(248),.74,.001),(fruit(hz(51)),.55,0)),.68,-.15)
    first=paper(.96)
    t=time(.53)
    creak=friction(.53,384,502,True)*(.38+.62*np.maximum(0,sin(phase(9+36*t)))**.4)
    creak+=.12*plate(670,.53,.091,'brass',1.032)
    fx(32,.89,'攀爬架',creak,.138,.17)
    shut=paper(.89)
    t=time(.459)
    # Same thunder, swelling behind the turn instead of covering its pickup.
    thunder=norm((air(t,37,128)+.39*air(t,117,340))*fade(t,.053,.227))
    fx(33,0,'远雷',thunder*fade(t,.308,.009),.24)
    # The rain remains the only source. Accentuate its upper transients on the board.
    rain=tracks['field'][grid(at(35)):grid(at(36))]
    rain+=.45*filt(rain,[4500,11800]).astype('f')*np.linspace(0,1,len(rain))[:,None]
    log(at(35),'雨声变脆',n=35)


    fx(36,0,'骰子落定·骰角减速',spin(),.48)
    for q,d,g,f in [(.96,.18,.28,307),(1.70,.13,.21,371),(2.36,.095,.118,352)]:
        fx(38,q,'鞋底后蹭',friction(d,f,f*.74),g*.88,-.14)
    t=time(.938)
    foil=rustle(.938,True)*exp(-t[:,None]/.264)
    fx(39,0,'能量胶落地',mix((thump(47,.816,4.1),1,0),(strike(154,.51,.47),.99,.002),
        (wind(.469,59,2150,'drop'),.81,0),(plate(97,.51,.119,'block',1.7),.68,.003)),1.32)
    fx(39,.038,'膜响',foil,.91,.31)
    t=time(2*B);a=t/t[-1]
    tear=rustle(2*B,True)*(.47+.64*exp(-t[:,None]/.36))
    rip=phase(74+13*sin(t*49)+34*a)
    tear+=pan(.179*air(t,659,4350)*(.32+.68*abs(sin(rip)))*fade(t,.002,.048),0)
    fx(41,0,'撕膜·从左到右',tear,.65,-.76+1.52*a)
    fx(41,0,'撕口崩开',strike(593,.65,.88),.72,-.61)
    # The two face cards have room to be read. The blue backs then tessellate faster.
    for j,q in enumerate([0,1]+[2+1.94*(1-(1-k/23)**1.55) for k in range(23)]):
        fx(42,q,['喷牌·夜跑','喷牌·黄线'][j] if j<2 else f'牌背 {j-1:02d}',
           paper(.81+.021*j+U(-.065,.065)),.86 if j<2 else U(.36,.56),.66*sin(j*2.18))
    fx(42,2,'纸风',wind(2*B,250,7900,'rise'),.52)
    for q,f in [(1,186),(2,122)]:
        fx(43,q,'拉闸',mix((strike(f,.61,.57),.92,0),(thump(.56*f,.18),.52,.031),
                           (strike(f*2.3),.52,.048)),.66,.22*(-1)**q)
    fx(43,3,'黑场·一口气',breath(B),.33)
    for j in range(42):
        # Smoothly accelerated sweep. Each tile has an individual transient.
        u=j/42
        q=4+2*(1-(1-u)**1.42)
        m=42+36*u
        fx(43,q,f'亮格 {j+1:02d}',plate(hz(m),.055,.012,'pot',1.028),.162+.054*u,.48*sin(2*pi*u))
    fx(44,0,'放行·合成人潮',people(2*B),.36)
    for j in range(15):
        fx(44,max(0,j*.116+U(-.05,.044)),'人群杂步',step(),U(.066,.178),U(-.72,.72))
    for j in range(8):
        fx(45,j*.5,f'瓷面脚步 {j+1}',step(True),.52 if j%2 else .63,.11*(-1)**j)
    fx(45,.07,'包抄近路',buckle(hz(70),.21),.219,.41)
    fx(45,.25,'榴莲勉强跟上',rolling(.81,195,13),.28,.28)
    fx(45,2.32,'泄气',mix((breath(.394),.65,0),(fruit(99,.236),.41,.006)),.43,.45)
    for j in range(8):
        hit('sfx',at(46,j*.5),'柏油脚步',step(),(.56-.027*j),-.13*(-1)**j)
    fx(47,0,'跑步呼气',breath(.399),.37,.17)
    for j in range(2):
        fx(60,j,'体育场入口',step(True),.44,-.16)
    fx(60,1,'包在门边',buckle(hz(67),.177),.24,.33)
    crowd=people(8*B)
    t=time(8*B);u=t/B
    amount=np.clip((u-1.2)/.86,0,1)[:,None]
    crowd=(1-amount)*filt(crowd,1200,'low')+amount*crowd
    fx(60,0,'从场内涌出·合成人群',crowd*line(u,(0,.11),(2,.81),(5,.73),(7,1.36),(8,1.28))[:,None],.49)
    log(at(61),'人群开高频')
    for j in range(3):fx(62,j/3,'蓝毯脚步',step(),.56,.06*(-1)**j)
    fx(65,1,'越过计时垫',mix((step(),1,0),(thump(68,.42),.76,0)),.86)
    # Metallic reward, then close and dry, no room. Plucks are foley including the tag.
    fx(67,.48,'奖牌稳住',buckle(hz(75),.68),.102)
    for q,d in [(.07,.34),(.99,.27)]:
        fx(68,q,'拖鞋底',friction(d,188,129),.251,-.23)
    for i,m in enumerate([48,51,55,58]):
        b=151+i
        hit('sfx',b,'踮脚拨弦',fruit(hz(m)),.268,.24)
        if i:hit('sfx',b,'盖章',mix((strike(255+24*i),.9,0),(thump(93,.15),.71,.005)),.57,-.43+i*.21)
    sign=enamel(3*B)
    fx(70,1,'搪瓷牌砸落',sign,.87)
    log(at(71),'搪瓷牌尾音')
    for q,f in [(0,886),(.31,672)]:
        fx(72,q,'车门提示',plate(f,.169,.072,'brass',1),.131,.26)
    fx(72,.53,'关门',strike(218),.49,.16)
    t=time(1.44*B);v=t/t[-1]
    train=(.38*air(t,60,310)+.29*air(t,312,1570)+.16*sin(bend(t,144,.6,.53)))*fade(t,.075,.32)
    hum=sin(phase(123+146*v**1.42))
    train+=.18*(hum+.37*sin(phase(309+291*v)))*fade(t,.097,.295)
    fx(72,.56,'车往左去',norm(train),.44,.32-1.18*v)
    t=time(2*B)
    fx(73,0,'日光灯',(sin(200*pi*t)+.26*sin(600*pi*t)+.14*air(t,850,4200))*fade(t,.043,.092),.018)
    fx(73,.84,'榴莲坐倒',mix((thump(145,.143),.51,0),(puff(time(.127),315,1840,.024),.88,0)),.19,-.17)
    # Leave a continuous thin water texture under the model and the two live waters.
    t=time(B*9);a=t/B
    for z in (-1,1):
        x=(air(t,330,1740)+.85*air(t,1780,9120))*(.92+.08*sin(21*t))*fade(t,.018,.126)
        x*=line(a,(0,1),(.97,1),(1.2,.77),(3,.54),(6,.34),(8,.26),(9,.12))
        fx(75,0,'水柱'+('左' if z<0 else '右'),x,.036,.65*z)
    fx(78,.22/B,'急推·吸气',breath(.31,True),.31)
    fx(79,0,'落到花心',wind(2*B,99,3710,'rise'),.43)
    fx(82,1.24,'站台滚出',rolling(.337,179,8),.34,np.linspace(-.21,.69,round(.337*R)))
    fx(84,.08,'滚回原位',rolling(.305,177,9),.51,.23)
    fx(84,.50,'撞向鞋',step(True),.62,-.38)
    fx(84,.73,'撞向包',strike(294),.55,.37)
    fx(84,2.13,'飞机飞走',flyby(1.855*B,-1),.31)
    fx(86,0,'盖子扣好',mix((strike(304),.83,0),(thump(111,.142),.41,.002),(strike(611),.31,.017)),.55)
    for q,m in [(0,48),(1,51),(2,55),(4,58)]:
        fx(88,q,'门缝踮脚',fruit(hz(m)),.198,.07)
    # Reuse the whole three-beat strike from 70. Leave both rebounds and the
    # original decay across frame 5600, then let the last partials die away.
    ring=fade(time(3*B),.00031,.56)
    ring[-round(.56*R):]**=2
    fx(89,0,'咣',sign*ring[:,None],.86)
    for n in [70,89]:
        for s in [.122,.264]:log(at(n,int(n==70))+s/B,'铁皮回弹',n=n)
    cards(first,shut)


# All hard mutes are AFTER filters, room and saturation, BEFORE shared limiting.
music_out=[(0,8),(25,32),(40,44.5),(48,50),(52,65),(77,98),(104,112),
           (140,148),(149,168),(176,180),(181,184.5),(191,cuts[-1])]
sfx_out=[(0,2),(40,42),(55.90,60),(62,65),(73,at(32,.89)),(77,86),(89,91),(96.53,98),
         (104,105),(140,146),(155,156),(174,180),(181,184),(191.57,192),(197,198)]
voids=[(0,2),(89,91),(104,105),(155,156),(191.57,192),(197,198)]
def combine():
    dr,ba,co,so,fx,field=[tracks[k] for k in ['dr','bass','comp','solo','sfx','field']]
    create_rng(24315)
    space(dr,.38,.134,195,7100);space(co,.69,.212,243,7000);space(so,.74,.214,310,7960)
    # Small sidewall echo only on the melody, set back from the attacks.
    reflected=filt(so,[450,4400])
    for q,g in [(.75,.089),(1.5,.043)]:
        sumat(so,grid(q),reflected[:,::-1],g)
    # Dry up the instrumental room on both holds in the race.
    duck(dr,124,127,.019);duck(dr,131,131.5,.009)
    side=np.ones(N,'f');t=time(.246)
    for i,v in kicks:
        shape=1-.68*min(1,v)*exp(-(t/.103)**1.67)*np.minimum(1,t/.0021)
        side[i:i+len(t)]=np.minimum(side[i:i+len(t)],shape)
    y=dr*.958+ba*side[:,None]*.98+co*(.73+.27*side[:,None])*1.08+so*1.18
    y[grid(112):grid(120)]*=np.linspace(.9,1,grid(8))[:,None]
    y[grid(127):grid(140)]*=np.linspace(1,1.10,grid(13))[:,None]
    # Finish past the crest of the roll. Part the middle just under the close voice.
    y[grid(138):grid(140)]*=1.095
    section=y[grid(139):grid(140)]
    section-=.275*filt(section,[540,3080])*fade(time(B),.021,.099)[:,None]
    y=filt(y,[29,15800])
    y=filt(np.tanh(y*1.26),14,'high').astype('f')*.921
    # One short dip for the photo, recovering well before the step at 518.
    i=grid(at(7))
    t=np.arange(-576,7200)/R
    dip=line(t,(-.012,0),(0,1),(.036,1),(.150,0))
    y[i-576:i+7200]*=amp(-2.2*sin(pi/2*dip)**2)[:,None]
    # Small wooden room except during the dry, close station sequence.
    orig=fx[grid(149):grid(168)].copy()
    space(fx,.319,.105,221,7850)
    fx[grid(149):grid(168)]=orig
    fx[:]=filt(np.tanh(filt(fx,[31,16600])*1.19),14,'high')*.93
    field*=1.1
    # Keep the dark crowd behind the gate centred in the phone downmix.
    audience=fx[grid(110):grid(112)]
    audience[:]=.77*audience+.23*audience.mean(1,keepdims=True)
    for a,b in music_out:duck(y,a,b,.00175 if a==140 else .012)
    for a,b in sfx_out:duck(fx,a,b,.00175 if a==140 else .006)
    for x in [y,fx,field]:
        x[-1080:]*=np.linspace(1,0,1080)[:,None]
    return [y,fx,field]
meter=pyln.Meter(R)
def loud(y):return float(meter.integrated_loudness(y))
def intersample(y,over=4):
    # Keep only one maximum per input sample, both ears linked. Discard
    # padded filter edges rather than counting artificial block boundaries.
    levels=np.empty(len(y),'f')
    for i in range(0,len(y),2*R):
        j=min(i+2*R,len(y));a=max(0,i-128)
        z=sig.resample_poly(y[a:j+128],over,1,axis=0,window=('kaiser',9.2))
        levels[i:j]=np.abs(z[(i-a)*over:(j-a)*over]).reshape(j-i,-1).max(axis=1)
    return levels
def peak(y,over=4):return intersample(y,over).max()
def master(parts):
    x=sum(parts)
    # Keep the approved gain, including the exact PCM of shot 66. Only pull
    # back the peaks locally, with the original lookahead and release.
    gain=np.float32(.6994491)
    sigmax=intersample(x)
    for z in parts:np.maximum(sigmax,abs(z).max(axis=1),out=sigmax)
    ahead=nd.maximum_filter1d(sigmax,2113,origin=650)
    lim=np.minimum(1,amp(-2.0)/(ahead*gain+1e-10))
    lim=nd.uniform_filter1d(nd.uniform_filter1d(lim,369),369)
    env=gain*lim[:,None]
    print('Shared trim / most GR / % affected',db(env.max()),db(lim.min()),100*np.mean(lim<.997),flush=True)
    for x in parts:x*=env
    return float(db(lim.min())),float(np.mean(lim<.997)*100)
def export(parts):
    # Sum rounded integers rather than independently rounding the fourth WAV.
    out=np.zeros((N,2),'i')
    for label,x in zip(['music','sfx','field'],parts):
        assert np.isfinite(x).all() and abs(x).max()<1
        q=np.rint(x*8388608).astype('i')
        sf.write(OUT/(label+'.wav'),q<<8,R,subtype='PCM_24')
        out+=q
    assert abs(out).max()<8388608
    sf.write(OUT/'mix.wav',out<<8,R,subtype='PCM_24')
def markers():
    for a,b,name in [
      (0,2,'首两拍全静'),(27,28,'鸟叫独留'),(40,42,'头盔同期'),(56,60,'鸡过马路'),
      (62,65,'虫鸣独留'),(77,86,'只下雨'),(89,91,'骰子落定·数字静音'),(96,98,'能量胶正面·仅残响'),
      (104,105,'深蓝铺满·停'),(124,127,'抽鼓'),(131,131.5,'拇指·抽鼓半拍'),
      (140,146,'冲线硬切·仅现场'),(155,156,'悬脚·全静'),(161,163,'空站台'),
      (181,184,'合影·只留现场'),(191,cuts[-1],'收盖·音乐退出'),(197,198,'抬头·全静')]:
        log(a,name,dur=b-a)
    for j in range(4):
        log(at(55,j/4),'第三次拇指连拍 '+str(j+1))
        log(at(58,j/4),'桥上连拍 '+str(j+1))
    for j in [49,56,63]:log(at(j,.5),'照片换步')
def write_cues():
    groups=[]
    for n,(a,b) in enumerate(zip(cuts,cuts[1:]),1):
        groups.append(dict(shot=n,**stamp(grid(a)),end_sample=grid(b),end_frame60=28*b,dur=round((b-a)*B,9)))
    events=sorted(cues,key=lambda e:e['sample'])
    for j,e in enumerate(events,1):
        e['id']=f"s{e['shot']:02d}_{j:04d}"
        if e['track'] in ('music','sfx'):
            for a,b in (music_out if e['track']=='music' else sfx_out):
                if e['sample']<grid(a)<e['end_sample']:
                    e['end_sample']=grid(a)
                    e['dur']=round((grid(a)-e['sample'])/R,9)
    # A shorter index for cutting. Stems, individual notes, chord voices and feet remain in cues.
    index=[e['id'] for e in events if e['track']!='music' or e['name']=='拇指·G5']
    data=dict(title='SINGAPOLY',bpm=60/B,beat=B,bar=B*4,bars=50,sample_rate=R,
              samples_per_beat=P,samples=N,duration=N/R,fps=FPS,frames=N//SPF,
              score_beats=SCORE//P,tail_frames=TAIL//SPF,
              guide='sample、frame60 从 0 起，帧取最近值。beat 从 1.1 起。结束点不包含。dur 为干声长度，不含房间反射。shot 指动作所属镜。',
              shots=groups,edit_ids=index,cues=events)
    (OUT/'cues.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def check():
    audios=[]
    for name in ['music','sfx','field','mix']:
        path=OUT/(name+'.wav')
        info=sf.info(path)
        assert (info.frames,info.channels,info.samplerate,info.subtype)==(N,2,R,'PCM_24')
        audios.append(sf.read(path,dtype='int32')[0]>>8)
        assert not audios[-1][[0,-1]].any()
    y,fx,f,x=audios
    assert np.array_equal(y+fx+f,x)
    for a,b in music_out:assert not np.any(y[grid(a):grid(b)])
    for a,b in voids:assert all(not np.any(z[grid(a):grid(b)]) for z in audios)
    assert not fx[2044*SPF:grid(at(32,.89))].any()
    assert not f[grid(191):].any()
    assert np.any(x[SCORE:]) and np.max(abs(x[-480:]))<8389
    for a,b in [(40,42),(56,60),(62,65),(77,86),(140,146),(181,184)]:
        assert np.array_equal(f[grid(a):grid(b)],x[grid(a):grid(b)])
    x=x.astype('f')/8388608
    m=x.mean(axis=1)
    lu=loud(x);tp=db(peak(x));tp8=db(peak(x,8));delta=loud(m)+3.0103-lu
    print('Final LUFS, dBTP 4x/8x, mono Δ LU, corr, sample peak',lu,tp,tp8,delta,np.corrcoef(x.T)[0,1],db(abs(x).max()))
    print('Bars', ' '.join(f'{loud(z):.1f}' for z in np.split(x[:SCORE],50)),flush=True)
    assert abs(lu+14)<.3 and max(tp,tp8)<=-1.8 and delta>-.95
    manifest=json.loads((OUT/'cues.json').read_text())
    events=manifest['cues']
    assert {e['shot'] for e in events}==set(range(1,90))
    assert manifest['frames']==5656 and manifest['samples']==manifest['shots'][-1]['end_sample']==N
    assert all(e['sample']==round(e['t']*R) and stamp(e['sample']).items()<=e.items() for e in events)
    assert all(e['sample']<e['end_sample']<=N and round(e['dur']*R)==e['end_sample']-e['sample']
               for e in events if 'end_sample' in e)
    assert all(np.any({'field':f,'music':y,'sfx':fx}[e['track']][e['sample']:e['end_sample']])
               for e in events if e['track']!='mark')
    by_name={e['name']:e for e in events}
    for name,start,end in [('桥上相纸',504,None),('草边的鸟鸣',1456,1512),('趾尖落地',1506,None),
                           ('空路·原鸡和远鸟',1568,1680),('孔雀背翻面',2030,2044),('牌合拢',2113,2127),
                           ('牌合上',2127,2133),('第二张牌翻面',2133,2156),('咣',5572,5656)]:
        assert by_name[name]['sample']==start*SPF
        if end:assert by_name[name]['end_sample']==end*SPF
    assert by_name['草边的鸟鸣']['src_in']==3.657 and by_name['空路·原鸡和远鸟']['src_in']==5.05
    assert [e['sample'] for e in events if e['name']=='拇指·G5']==[grid(i) for i in [119,123,127,131]]
    assert len([e for e in events if e['name'].startswith('亮格 ')])==42
    assert len([e for e in events if e['name'].startswith('五点·第')])==5
    assert all(e['file'].startswith('rec-') for e in events if 'file' in e)
def build():
    global cues,tracks,kicks
    cues=[];kicks=[];tracks={k:bus() for k in ['dr','bass','comp','solo','sfx','field']}
    print('Scoring…',flush=True);score()
    print('Location…',flush=True);location()
    print('Foley…',flush=True);foley()
    print('Mixing…',flush=True)
    markers();parts=combine();tracks.clear()
    master(parts);export(parts);write_cues()
    print('Events',len(cues),flush=True)
    check()
if __name__=='__main__':build()
