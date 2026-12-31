"""New water and market gestures for F. The only sources are local synthesis."""
from clock7 import np,v,R,P,rms,amp,sec,stereo,fade,seed,envelope,curve
from numpy import pi, sin, exp

STEPS=[sec(x) for x in (59.27,59.73,60.2,60.67)]
STEPS+=[sec(60.90)+j*(P//2) for j in range(18)]


def impacts(d,n,lo,hi):
    # Very short air pockets plus the unpitched rim of each impact.
    # Small cavities close quickly, with a little upward change of pitch.
    y=v.bus(sec(d))
    for j in range(n):
        hz=exp(v.U(np.log(lo),np.log(hi)))
        tau=np.clip(.0051*(1170/hz)**.65*v.U(.48,1.51),.0012,.016)
        t=v.time(5.2*tau)
        w=v.bend(t,hz,v.U(.71,.96),tau*.57)
        x=sin(w)+.16*sin(1.93*w)+.33*v.gen.normal(size=len(t))*exp(-t/(.37*tau))
        x*=fade(t,.00038,.002)*exp(-t/tau)
        v.sumat(y,round(v.U(0,len(y))),x,v.U(.13,1)**1.6,v.U(-.82,.82))
    return v.filt(y,[lo*.72,hi*1.28])*envelope(len(y),.003,.012)


def spray(d,wide):
    # A broad reflected sound below the spray, a narrow band of water
    # under pressure, an irregular bed of impacts further down.
    t=v.time(d)
    y=v.bus(len(t))
    for side in (-.74,.74):
        body=v.air(t,154,650)+.28*v.air(t,610,1430)
        rear=v.air(t,550,2370)+.38*v.air(t,2410,4240)
        slow=v.air(t,1.7,6.6)
        mod=np.clip(.84+.13*slow+.072*v.air(t,15,34),.28,1.19)
        y+=stereo(.34*body+.43*rear*mod,side)
    foam=impacts(d,round(d*470),434,3800)
    y+=rms(foam,-10.8)
    v.space(y,.63 if wide else .447,.347,196,4650)
    return v.filt(y,[145,4780])


def bay(m):
    seed('v7/merlion at night')
    t=v.time(1.6)
    y=spray(1.6,False)
    strength=curve(t,(0,.53),(.41,.67),(.91,.74),(1.24,1),(1.45,.74),(1.6,0))
    y=stereo(y*strength[:,None],-.34-.065*t)
    m.add(sec(58.10),rms(y*envelope(len(t),.216,.26),-35.8),
          '远处的狮口水柱','偏左，靠近一点，卡片遮住时淡出')

    seed('v7/tide')
    t=v.time(2.1)
    y=v.bus(len(t))
    for j,(q,d,p) in enumerate([(.004,.823,-.24),(.477,.797,.11),(1.155,.918,.31)]):
        u=v.time(d)
        low=v.air(u,80,281)+.41*v.air(u,315,759)
        fold=v.air(u,460,1860)*(.76+.16*v.air(u,6,19))
        lobe=curve(u/d,(0,0),(.18,.28),(.38,1),(.62,.36),(.9,.25),(1,0))
        lip=impacts(d,int(113*d),234,1870)
        foam=impacts(d,int(69*d),910,3800)
        water=stereo(low*.56+.44*fold,p+.2*sin(2*pi*u/d))
        water+=rms(lip,-6.8)+rms(foam,-12.7)*(u/d)[:,None]
        v.sumat(y,sec(q),water*lobe[:,None]*envelope(len(u),.084,.108),v.U(.79,1.03))
    m.add(sec(59.20),rms(y*envelope(len(y),.135,.253),-34.8),
          '岸边小浪','三道轻浪拍岸、回落，低处的水声')

    seed('v7/show')
    t=v.time(1.5)
    # The farther jets rise twice, overlapping the nearer shore.
    rise=.34+.51*exp(-((t-.39)/.26)**2)+.69*exp(-((t-1.018)/.28)**2)
    y=spray(1.5,True)
    y+=stereo(.39*v.air(t,1380,4510)*rise,.58)
    y=stereo(y*rise[:,None],.59-.083*t)
    m.add(sec(59.6),rms(y*envelope(len(y),.22,.31),-37.1),
          '远处的喷泉','右侧两次起落，水面反射')


def steps(m):
    for j,i in enumerate(STEPS):
        seed('v7/sole/'+str(j))
        # Dry forefoot is already in the print. The sole displaces a
        # small fan of water, and the falling drops hit at unequal times.
        d=v.U(.088,.127)
        t=v.time(d)
        centre=(-.18,.19)[j%2]
        y=v.bus(len(t))
        cap=v.air(t,763,3170)+.59*v.air(t,3280,7540)
        v.sumat(y,0,cap*fade(t,.0018,.038)*exp(-t/.011),.31,centre)
        for k in range(v.gen.integers(10,17)):
            s=v.U(.002,d-.017)
            hz=v.U(1100,5180)
            u=v.time(v.U(.013,.031))
            w=v.bend(u,hz,v.U(.63,.89),v.U(.0018,.004))
            bead=sin(w)+.16*sin(1.94*w)+.34*v.gen.normal(size=len(u))
            bead*=exp(-u/v.U(.0017,.0047))*fade(u,.00034,.0035)
            v.sumat(y,sec(s),bead,v.U(.22,.79)*(1-.52*s/d),centre+v.U(-.47,.47))
        y=v.filt(y,[551,8880])*envelope(len(t),.0007,.014)
        g=curve(i/R,(59.27,-32.3),(60.67,-32.9),(61.6,-33.2),(63,-36.8),(64.3,-43),(65,-51))
        m.add(i,rms(y,g+v.U(-1.32,.63)),f'鞋底水珠 {j+1:02d}','跟脚步，左右交替，渐干')


def murmur(d):
    # Overlapping glottal pulses through soft formants. No phonemes,
    # speech recordings or identifiable words enter this patch.
    t=v.time(d)
    x=v.bus(len(t))
    for j in range(43):
        f0=v.U(98,193) if j%3 else v.U(164,232)
        pitch=f0*(1+.051*sin(v.U(8,18)*t+v.U(0,6.28))+.016*v.air(t,3,21))
        w=v.phase(pitch)+v.U(0,2*pi)
        formant=v.U(337,693)
        mouth=v.U(960,1880)
        y=np.zeros(len(t))
        for k in range(1,14):
            a=.39*exp(-((k*pitch-formant)/170)**2)+.17*exp(-((k*pitch-mouth)/249)**2)
            y+=sin(k*w)*(.139/k+a)
        y+=.095*v.air(t,244,2310)
        centre=v.U(-.04,d+.04)
        syllable=exp(-((t-centre)/v.U(.071,.20))**2)
        x+=stereo(y*syllable*v.U(.3,1),v.U(-.83,.83))
    return v.filt(x,[156,2410])


def kitchen(m):
    seed('v7/hawker centre')
    d=.75
    t=v.time(d)
    x=rms(murmur(d),-14)
    dishes=v.bus(len(t))
    # Two nested bowls rattle. A deeper wok rings briefly when hit
    # by the ladle, then the steel slides over the curved rim.
    for offset,freq,g in [(.143,1163,.42),(.158,1411,.25),(.206,1082,.34),
                          (.325,438,.66),(.363,1138,.19),(.501,443,.39),(.538,938,.28)]:
        bowl=freq>900
        u=v.time(.165)
        modes=[(1,1),(1.89,.57),(2.81,.38),(4.64,.27),(5.19,.15)] if bowl else [
               (1,1),(1.095,.74),(2.32,.68),(2.8,.47),(4.71,.29),(7.2,.22)]
        ring=v.resonance(u,freq,modes,v.U(.019,.036) if bowl else .045,1.002)
        tip=.42*v.air(u,1730,7430)*exp(-u/.003)
        v.sumat(dishes,sec(offset),(ring+tip)*fade(u,.00051,.031),g,v.U(-.22,.31))
    u=v.time(.171)
    drag=(v.air(u,730,2810)+.74*v.air(u,2890,5530))*(.58+.23*v.air(u,18,125))
    v.sumat(dishes,sec(.35),drag*fade(u,.032,.085),.184,.16)
    x+=rms(dishes,-17.4)
    v.space(x,.425,.264,243,5540)
    pan=curve(t,(0,.89),(.236,.68),(.39,.53),(.55,.23),(.75,-.11))
    strength=curve(t,(0,.28),(.23,.89),(.363,1),(.52,.75),(.75,.12))
    y=stereo(x*strength[:,None],pan)
    m.add(sec(65.80),rms(y*envelope(len(y),.114,.157),-31.9),
          '掠过熟食中心','右侧人群低语、碗碟相碰、锅勺轻刮。无语词')
