"""One continuous external sound perspective from H through the Jewel."""
from mixclock import (v, np, R, P, ROOT, at, sec, rms, amp, curve,
                      seed, fade, envelope, stereo, textures)
import ride
import foley
from session import read
from dataclasses import replace

LIP=12.75
ROOF=.07
EXIT=3.43
LION=1.30
BANK=(3.2,4.6,6.7)
CREST=(7.2,8.08,9.)
NOSE=9.8
FAST=11.08
LOW=1.45


def wind_pressure(m):
    # In this stretch the only effect is cam wind. Give its short
    # pressure maximum at the fastest picture one dB of emphasis.
    i=at('H',FAST)
    radius=round(.32*P)
    t=np.arange(-radius,radius)/P
    m.y['sfx'][i-radius:i+radius]*=amp(1.1*np.exp(-(t/.08)**2))[:,None]


def pass_by(m):
    data=np.genfromtxt(ROOT/'blender/out/film/ride60/curve.csv',delimiter=',',
                       names=True,dtype=None,encoding='utf8')
    assert np.array_equal(data['picture'],np.arange(len(data))) and data['take'][392]=='I'
    n=at('I',EXIT)-at('H')
    b=np.arange(n)/P
    def col(k):
        return np.interp(b*28,data['picture'],data[k])
    speed=col('path_units_per_s')
    turn=col('turn_deg_per_s')
    bank=col('bank')
    height=col('height_over_flower')
    pace=col('world_clock_pace')
    # Interpolate the camera, integrate the clock. This retimes the water
    # itself. The slow crest is not a volume change on a full-speed jet.
    progress=np.cumsum(pace)-pace[0]
    def slow(x):
        return np.column_stack([np.interp(progress,np.arange(len(s)),s) for s in x.T])
    seed('flight/wind')
    t=np.arange(n)/R
    # Wind over the camera: separate translation, rotation and left/right
    # pressure on the bank. Pan follows the horizon through the turn.
    low=v.air(t,93,542)
    edge=v.air(t,570,3240)
    spray=v.air(t,3640,9280)
    u=np.minimum(1,speed/4.94)
    angle=np.tanh((b-BANK[1])*1.55)
    bank_pan=angle*np.clip(bank/16,-1,1)
    force=(.017+.88*u**.81+.46*np.minimum(1,turn/132)**1.33)
    force*=pace**.56*curve(b,(0,0),(1.18,.24),(1.78,.86),(3,1),
                          (CREST[0],.86),(CREST[1],.57),(CREST[2],.79),(NOSE,.86),
                          (10.53,1.22),(FAST,1.51),(11.77,1.18),(LIP,.85),
                          (14+ROOF,.51),(16.9,.45),(14+EXIT,0))
    wind=stereo((low+edge*(.27+.72*u)+spray*(.07+.19*u))*force,.58*bank_pan)
    for side in (-1,1):
        s=v.air(t,270,2210)+.23*v.air(t,2820,6200)
        wind+=stereo(s*force*(.20+.17*np.clip(side*bank/20,-1,1)),side*.83)
    wind*=amp(-23.0)*envelope(n,.20,.065)
    m.add('sfx',at('H'),wind,'随镜风','逐帧跟路径速度、横滚、角速度和时间倍率')
    m.mark('sfx',at('H',NOSE),at('H',FAST),'俯冲加速','机头压下，风压在 H 11.08 达到最大')
    # The reflected edge of the pass crosses from left to right.
    seed('flight/bank')
    mask=curve(b,(BANK[0],0),(3.99,.78),(BANK[1],1),(5.4,.71),(BANK[2],0))
    wash=v.air(t,225,1430)+.27*v.air(t,1600,6470)
    angle=np.tanh((b-BANK[1])*2.65)
    sweep=np.interp(np.cumsum(1-.19*angle),np.arange(n),wash)
    sweep=stereo(sweep*mask*np.maximum(0,bank/17.9)**.72,.94*angle)
    a,z=round(BANK[0]*P),round(BANK[2]*P)
    m.add('sfx',at('H')+a,amp(-22.5)*sweep[a:z], '倾转','贴近的一股风左入右出，H 4.60 过中线')
    # World sound slows separately from the listener and recedes with height.
    seed('flight/bay')
    sea=textures.grains(13,.60,1.76,n/R,(.060,.165),90,(.68,1.04),(145,7060))
    air=textures.grains(3,.38,2.38,n/R,(.071,.135),74,(.75,1.1),(126,5320))
    view=slow(rms(sea,-33)+rms(air,-34.6))
    far=(.38+.59*pace)*curve(height,(0,.94),(2.56,1),(3.61,.51))
    view*=far[:,None]*envelope(n,.15,.071)
    m.add('field',at('H'),view,'远处海风与水雾','rec-03、rec-13，世界时钟在弧顶降至 0.24 倍')

    # The curvature at the crest leaves only a little air around each drop.
    seed('flight/crest')
    for j,(q,hz,pan,g) in enumerate([(CREST[0],2360,-.37,-35.6),(CREST[1],1860,.31,-38.1),
                                      (CREST[2],2010,-.09,-38.4)]):
        a=round(q*P)
        u=(progress[a:a+sec(.455)]-progress[a])/R
        # One close liquid contact followed by tiny detached satellites.
        # Resample the entire contact, including its real spray, with the
        # world. Keep a short cavity, not a pitch sweep across the crest.
        size=.269
        t=v.time(size)
        spray=textures.grains(13,.61,1.76,size,(.014,.036),305,(.79,1.16),(1250,13400))
        cap=rms(spray,-17)*np.exp(-t/.024)[:,None]
        p=v.bend(t,hz,.9,.002)
        cap+=stereo(.33*np.sin(p)*np.exp(-t/.006)*fade(t,.0007,.01))
        scatter=textures.bubbles(size,18,1720,4860,1.2)
        cap+=scatter*np.exp(-t/.04)[:,None]*.46
        drop=np.column_stack([np.interp(u,t,ch,right=0) for ch in cap.T])
        x=stereo(rms(drop*envelope(len(drop),.003,.10),g),pan)
        v.space(x,.399,.29,420,3550)
        m.add('sfx',at('H')+a,x,'悬滴 '+str(j+1),'随画面时钟放慢的单滴')
    return data


def water(m):
    def gesture(label,section,beat,beats,key,gain,pan=0,shape=()):
        seed('v6/'+key)
        n=round(beats*P)
        t=np.arange(n)/R
        x=ride.WATER[key](t,t/(n/R))
        if shape:
            x*=curve(beat+t/v.B,*shape)[:,None]
        y=rms(stereo(x,pan),gain)
        m.add('sfx',at(section,beat),y,label,key)
    gesture('喉管倒退','H',0,LION,'throat',-20.7)
    # The short loud spray and the distant jet behind it are independent.
    # Keep the directed spray strongest at H 1.36–1.43, not on the lip.
    gesture('狮口破水','H',LION,1.95-LION,'mouth',-16.6,
            shape=((LION,.16),(1.333,.31),(1.36,.97),(1.43,1.17),(1.68,.66),(1.95,0)))
    gesture('掠过狮牙','H',1.36,.34,'teeth',-27.7)
    gesture('水柱退远','H',1.83,1.89,'jet',-26.8)
    # Compress the air against the rim, then open the space below it.
    seed('flight/well')
    t=v.time((14+ROOF-11.75)*v.B)
    u=11.75+t/v.B
    veil=textures.grains(13,.63,1.78,len(t)/R,(.028,.105),167,(.48,.86),(139,4220))
    core=stereo(v.air(t,73,269)+.32*v.air(t,258,1290),.12*np.sin((u-11.75)*3.5))
    wall=rms(core,-22)+rms(veil,-22)
    v.space(wall,.43,.29,155,3850)
    wall*=curve(u,(11.75,.04),(12.2,.33),(LIP,1),(13.14,.82),
                (13.58,.65),(14+ROOF,.82))[:,None]
    m.add('sfx',at('H',11.75),wall*envelope(len(t),.065,.015),'花口内壁','风收窄，穿过花心')
    gesture('过紫色边缘','H',LIP,1.15,'iris',-23)
    gesture('穿水环','H',LIP,.318,'watergate',-21,
            shape=((LIP,0),(12.768,1),(13.,1),(13.068,0)))
    # Only the tight core passes the housing at I .25–.31. Distant
    # reflections remain audible until the camera leaves the dome.
    gesture('樟宜瀑布','I',ROOF,EXIT-ROOF,'falls',-19.2,
            shape=((ROOF,.83),(.25,1.18),(.26,1.34),(.31,.87),(.8,1),
                   (LOW,1.10),(2.1,1),(3.20,.94),(EXIT,0)))
    gesture('低掠','I',LOW-.10,.84,'glide',-27,
            shape=((LOW-.10,0),(LOW,1),(LOW+.20,.61),(LOW+.74,0)))
    gesture('空中列车','I',2.50,.86,'shuttle',-25.1)
    # Replace the garden's middle with unlooped wind while retaining v5
    # paper motions before and after. Blend as uncorrelated field recordings.
    c=next(c for c in read() if c.key=='garden')
    g=foley.custom(replace(c,length=32))
    a=at('I',10.75)
    z=at('I',30.36)
    x=g[a-at('I',c.beat):z-at('I',c.beat)]
    y=m.y['sfx'][a:z]
    b=(np.arange(len(y))+a-at('I'))/P
    w=np.pi/2*curve(b,(10.75,0),(12,1),(29,1),(30.36,0))
    y[:]=y*np.cos(w)[:,None]+rms(x,-42.8)*np.sin(w)[:,None]
    m.mark('sfx',a,z,'相册背后的晚风','延长树叶声，前后接原声，未循环')
    m.mark('sfx',at('I',5.5),at('I',6.5),'相册起牌','保留原纸声')
    m.mark('sfx',at('I',34.5),at('I',35.25),'相册回槽','原声后移 12 拍')
