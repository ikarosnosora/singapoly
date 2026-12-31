"""Original gestures for the vertical cut. All lengths here are *local* to a
sound. Cue positions, balance and placement live in cues.csv. A take's seed
depends only on its name, so moving one never changes another.
"""
from library import R, F, v, raw
import title
import numpy as np
import scipy.signal as sig
import zlib

t, env, unit, bp, noise, burst = v.time, v.fade, v.norm, v.filt, v.air, v.puff
blank, put, layer, pan = v.bus, v.sumat, v.mix, v.pan
pi, sin, exp = np.pi, np.sin, np.exp

def bubbles(d, count, lower, upper, decay=1, tilt=0):
    """Minnaert scale (~3.26/r in Hz for r in metres). Neck pinches off,
    the mode rises briefly as the bubble relaxes. Sub-millisecond attack."""
    out = blank(round(d*R))
    for j in range(count):
        at = v.U(0, d)
        radius = exp(v.U(np.log(3.26/upper),np.log(3.26/lower)))
        f = 3.26/radius
        tau = np.clip(.011*(715/f)**.62*v.U(.55,1.32)*decay,.0018,.048)
        u = t(tau*5)
        w = v.bend(u,f,v.U(.68,.95),tau*.88)
        y = (sin(w)+.12*sin(w*1.94))*env(u,.00044,.002)*exp(-u/tau)
        put(out,round(at*R),y,v.U(.12,1)**2*(1+at/d)**tilt,v.U(-.92,.92))
    return unit(out*env(t(d),.004,.012)[:,None])

def grains(num, start, end, d, window, density, speed, band):
    """Windowed slices of recorded water or crowd. Avoid preserving PA
    phrases. Keep each grain mono-compatible and decouple the two edges."""
    src = raw(num)[0][round(start*R):round(end*R)]
    src = bp(src,band,order=3)
    out = blank(round(d*R))
    for _ in range(round(d*density)):
        size = int(R*v.U(*window))
        rate = v.U(*speed)
        idx = v.U(0,len(src)-size*rate-1) + np.arange(size)*rate
        y = np.interp(idx,np.arange(len(src)),src[:,v.gen.integers(2)])
        y = y * np.hanning(size)
        put(out,round(v.U(0,d)*R),y,v.U(.35,1),v.U(-.91,.91))
    return unit(out*env(t(d),.016,.037)[:,None])

def splatter(d, density, lo, hi, speed, profile, low=270, high=10000):
    u = t(d)
    y = grains(13,.57,1.8,d,(.019,.098),density,(speed*.55,speed*1.37),(low,high))
    bed = pan(.32*noise(u,low,high),0) + pan(.14*noise(u,low,high),.7)
    air = unit(bed) * env(u,.014,.034)[:,None]
    x = .72*y+.45*air+.42*bubbles(d,round(density*1.61*d),lo,hi)
    return x*v.line(u,*profile)[:,None]

def sea(key):
    if key=='lapping':
        return splatter(1.175,84,435,2600,.54,[(0,0),(.23,.83),(.47,.56),(.67,1),(.94,.66),(1.17,0)],350,5600)
    if key=='paddle':
        d=v.U(.142,.235)
        return splatter(d,150,372,1750,.68,[(0,.4),(.021,1),(d,0)],360,6200)
    if key=='ripples':
        y = splatter(.144,165,620,2900,.81,[(0,1),(.12,.23),(.144,.04)])
        return layer((y[::-1],1,0),(y[:75*48],.36,.131))
    if key=='rubber':
        # A single tiny stick/slip during the flex, ending before the hold.
        u=t(.077)
        f=850+96*sin(pi*u/.077)+24*sin(214*u)+4*noise(u,40,114)
        w=v.phase(f)
        slip=.73+.25*sin(2*pi*93*u)+.08*sin(2*pi*151*u)
        return ((sin(w)+.29*sin(2.04*w)+.1*sin(3*w))*slip+
                .25*noise(u,680,3700))*env(u,.012,.027)
    if key=='heave':
        u=t(.56)
        body = v.thump(54,.61,2.22)
        keel = bp(noise(u,61,280),[60,185])*exp(-u/.16)*env(u,.0013,.029)
        return layer((body,.83,0),(keel,.44,.003),(v.plate(142,.38,.069,'block',1.4),.71,.009),
                     (burst(u,340,2140,.033),.45,0),(v.thump(83,.33,1.54),.38,.058))
    if key=='breaker':
        x = splatter(.617,234,180,2980,.84,[(0,.47),(.048,1),(.19,.88),(.61,0)],154,8200)
        return layer((x,.95,0),(burst(t(.29),170,1990,.071,.005),.61,0))
    if key=='lift':
        return layer((bubbles(.22,64,490,3900,1,-3),1,0),
                     (burst(t(.17),960,8100,.024,.001),.85,0))
    if key=='runoff':
        return splatter(1.63,176,398,4900,.99,[(0,.6),(.092,1),(.31,.69),(.47,.48),(.79,0)])[:48*F]
    if key=='ebb':
        return splatter(.6,127,210,2740,.7,[(0,.46),(.21,.58),(.47,1),(.545,.89),(.599,0)],124,5900)
    if key=='fall':
        u=t(8/60)
        return (.67*noise(u,635,2770)+.39*noise(u,240,710)+
                .68*sin(v.bend(u,375,2.24,.062)))*env(u,.027,.014)*(.19+5.2*u)
    if key=='bob':
        return splatter(.1,164,374,1170,.56,[(0,.53),(.018,1),(.1,0)],285,2860)
    if key=='plop':
        # One cavity, no repeat or pitched overshoot.
        u=t(.159)
        cavity = sin(v.bend(u,386,.52,.017))*exp(-u/.032)*env(u,.001,.013)
        return layer((cavity,.79,.004),(v.thump(114,.13,1.57),.72,0),
                     (burst(u,610,5800,.024,.0008),.74,0),(bubbles(.162,11,776,3100),.25,.014))
    if key=='jet':
        x=bp(raw(13)[0][round(.57*R):round(1.76*R)],[225,11500],order=3)
        return x*env(t(1.19),.019,.58)[:,None]
    if key=='spout':
        u=t(1.25)
        throat=noise(u,278,994)+.36*noise(u,820,2980)
        return throat*env(u,.012,.51)*v.line(u,(0,.91),(.31,1),(.49,.54),(1.25,0))
    if key=='pool':
        return splatter(4.2,128,360,5930,1.07,[(0,.84),(.112,1),(.46,.94),(.71,.66),
                              (1.58,.44),(2.9,.28),(3.76,.22),(4.2,0)])
    raise KeyError(key)

def island(key,i):
    if key=='rise':
        # One second from the breach to the stop. Accelerate the air itself,
        # and widen it progressively as the camera clears the buildings.
        u=t(1)
        path=np.cumsum(.55+4.7*u**2)*.97
        src=np.arange(int(path[-1])+2)
        x=blank(len(u))
        for side in (-1,1):
            air=noise(src,114,547)+.29*noise(src,605,1960)
            put(x,0,np.interp(path,src,air),.64,side*(.14+.72*u))
        pressure=noise(u,82,272)*(.91-.47*u)
        x+=pan(pressure,0)
        return x*(env(u,.036,.057)*v.line(u,(0,.31),(.25,.45),(.61,.84),(.84,.89),(.94,1),(1,.48)))[:,None]
    if key=='rimrun':
        # A connected scrape. Only the protruding corners catch, in a
        # single swing from left to right and round the back of the board.
        u=t(10/60)
        x=pan(.14*noise(u,1130,6410)*env(u,.002,.072),-.52*np.cos(8*pi*u))
        for k,a in enumerate((0,.049,.085,.114,.136,.152)):
            y=v.plate(971+136*k,.044,.006,'pot',1.02)
            put(x,round(R*a),y,1-.083*k,-.59*np.cos(8*pi*a))
        return x*env(u,.00016,.007)[:,None]
    if key=='leafrush':
        u=t(8/60)
        return (v.rustle(8/60)*.49+pan(noise(u,620,4230)*env(u,.008,.072),.48-7*u)*.2)
    if key=='pop':
        # Different lengths of wood, enamel edge and finger release. With
        # less and less space between pieces the tails damp more quickly.
        f=(374,481,420,584,731,675,862)[i]
        d=(.115,.134,.112,.078,.074,.063,.057)[i]
        u=t(d)
        shell=v.plate(f,d,d*.235,'wood',.78)
        lip=v.plate(f*2.46,d,d*.16,'pot',1.032)
        core=sin(v.bend(u,f*.56,.47,.008))*env(u,.0016,.009)*exp(-u/(d*.32))
        return layer((shell,.83,0),(lip,.41+.16*(i%2),.002),
                     (core,.51,.0007),(burst(u,715,6740,.005),.33,.001))
    if key=='settle':
        # All feet touch together. No second bounce, no large-room tail.
        d=6/60
        return layer((v.thump(81,d,1.76),.94,0),(v.plate(213,d,.023,'block'),.81,0),
                     (v.plate(1086,.071,.009,'pot'),.29,.001),(burst(t(d),260,4200,.011),.56,0))
    if key=='lid':
        # Air forced out through a narrowing gap and the dry drag of the
        # cardboard sidewalls. The established clasp supplies the whole hit.
        u=t(28/60)
        a=u/u[-1]
        x=pan(noise(u,132,519)*(.23+.77*a**2),0)
        for side in (-1,1):
            rub=noise(u,561,3100)*(.69+.31*noise(u,20,63))
            x+=pan(rub*(.18+.23*a**3+.25*exp(-u/.034)),side*(.52-.3*a))
        return x*env(u,.018,.022)[:,None]
    raise KeyError(key)

def submerge(outgoing):
    # 60 frames into 36. Lose the bright clatter and stereo spread below
    # the waterline. The last pocket closes just before the duck drops.
    v.create_rng(zlib.crc32(b'submerge'))
    x=sig.resample_poly(outgoing[::-1],3,5,axis=0)
    u=t(.6)
    a=(u/.6)[:,None]
    x=bp(x,6950,'low')*(1-a)**1.7+bp(x,740,'low')*(1.23*a)
    x=unit(x*(1-a)+x.mean(axis=1,keepdims=True)*a)
    throat=sin(v.bend(u,101,3.45,.19))+.52*noise(u,113,463)
    x+=pan(throat*exp(-((u-.523)/.054)**2),0)*.54
    return unit(x*env(u,.006,.035)[:,None]).astype('f')

def tongue(m):
    # One soft thumb stroke on a wooden lamella. Inharmonic overtones die
    # away first, with a trace of the cavity left under the fundamental.
    f=v.hz(m)
    u=t(.49)
    x=v.resonance(u,f,[(1,1),(2.01,.156),(3.87,.097),(5.91,.18),(9.43,.048)],.108,1.013)
    x+=.095*noise(u,920,3460)*exp(-u/.006)+.21*sin(2*pi*186*u)*exp(-u/.024)
    return np.tanh(x*1.13)*env(u,.0031,.061)

def downpour(key,i):
    if key=='drip':
        u=t(.074)
        if i in (1,2,4,5,6): # water letting go of the flap or strap
            f={5:703,6:843}.get(i,780)
            return layer((burst(u,430,3480,.009),.52,0),
                         (sin(v.bend(u,f,.49,.006))*exp(-u/.012)*env(u),.65,.001))
        drop=sin(v.bend(u,v.U(1220,1700),.69,.006))*exp(-u/.0091)*env(u)
        return layer((burst(u,980,7300,.006),.75,0),(drop,.54,.0035),
                     (v.plate(v.U(1650,2310),.061,.009,'pot',1.006),.41,.002),
                     (bubbles(.081,5,1140,3960),.24,.009))
    # Distributed impacts, with very different modal Q on the three surfaces.
    count,lo,hi,ring = {'china':(171,1260,2820,.012),'leaves':(275,610,2370,.004),
                        'canvas':(113,287,614,.007)}[key]
    out=blank(84*F)
    for _ in range(count):
        onset=v.U(0,1.39)
        f=v.U(lo,hi)
        u=t(.042)
        if key=='china':
            x=v.resonance(u,f,[(1,1),(1.57,.41),(2.91,.26)],ring,1.009)
            x=.41*x*env(u)+burst(u,2350,12740,.004)
        elif key=='leaves':
            x=burst(u,850,8900,.0039)+.32*burst(u,260,2110,.007)
        else:
            x=sin(v.bend(u,f,1.24,.004))*exp(-u/ring)*env(u)+.91*burst(u,620,3790,.006)
        put(out,round(R*onset),x,v.U(.18,1)**1.7,v.U(-.83,.83))
    return out*env(t(1.4),.012,.036)[:,None]

def bird(key,i):
    if key=='toes':
        return layer((v.claw(),.6,0),(v.claw(),.36,.011))
    if key=='pass':
        u=t(.285)
        move=np.tanh(10*(u-.141))
        x=noise(u,145,530)+.4*noise(u,820,3900)
        return pan(x*env(u,.093,.095),.35-.54*move)
    # The short clap is followed by a lower, longer air load. Several
    # differently sized feather tips hiss at slightly different times.
    near=key=='near'
    u=t(.097 if near else .073)
    membrane = burst(u,312,1870,.011)+.62*burst(u,1570,7850,.006)
    pressure = noise(u,v.U(82,160),540)*env(u,.018,.046)*exp(-u/.033)
    out=layer((membrane,.65,0),(pressure,.53 if near else .31,.004))
    for k in range(8):
        a=v.U(.002,.027)
        x=burst(t(.040),v.U(730,3420),v.U(5140,10200),v.U(.003,.012),.0018)
        put(out,round(a*R),x,.24,v.U(-.36,.36))
    return out

def packet(key,i):
    if key=='bite':
        return layer((v.strike(604,.5,.73),.84,0),(burst(t(.071),1730,10400,.008),.85,0),
                     (v.thump(140,.086),.39,.002))
    if key in ('tear','release'):
        second=key=='release'
        d=.126 if second else .095
        out=blank(round(d*R))
        # Uneven propagation along the crimp. Each bond excites both layers.
        onset=0
        while onset<d-.009:
            u=t(v.U(.009,.029))
            one=burst(u,v.U(690,2000),v.U(6700,12800),v.U(.0015,.0046),.00012)
            put(out,round(onset*R),one,v.U(.51,1.19),-.21+.47*onset/d)
            put(out,round((onset+.0013)*R),one,-.36,.17)
            onset+=v.U(.0013,.006)*(1.6-1.1*onset/d if second else .86+.54*onset/d)
        u=t(d)
        x=noise(u,710,3200)*env(u,.001,.014)*(.41+.59*abs(sin(v.bend(u,72,.54,.031))))
        put(out,0,x,.29)
        return out*env(u,.00021,.014)[:,None]
    if key=='catch':
        u=t(.053)
        return layer((v.plate(711,.051,.009,'block',1.08),.53,0),
                     (burst(u,580,5800,.007),.94,0),(burst(u,2130,7400,.005),.55,.012))
    if key=='fold':
        return layer((v.rustle(.148,True),.77,0),(v.strike(382,.2,.47),.41,0))
    if key in ('gel','thread'):
        long=key=='gel'
        d=26/60 if long else 6/60
        u=t(d)
        # Air pockets under load, heavily damped. Low throat and skin
        # separate slowly until the final cluster of tiny pinches.
        a=u/d
        x=bubbles(d,53 if long else 31,85 if long else 254,529 if long else 1350,.7)
        x=bp(x,[65,750 if long else 1700])
        weight=(.31+.69*sin(pi*a)**.66)*(.72+.28*sin(v.bend(u,8,.33,.15)))
        body=noise(u,62 if long else 158,267 if long else 502)
        x+=pan((.19*body+.06*noise(u,440,1230))*env(u,.007,.036),.03)
        skin=sin(v.bend(u,207 if long else 358,1.67,.009))*exp(-u/.024)*env(u,.002,.014)
        return x*weight[:,None]+pan(.31*skin,0)
    if key=='edge':
        u=t(.076)
        return (noise(u,490,2970)+.4*noise(u,3150,6400))*env(u,.003,.062)
    if key in ('face','leaf'):
        front=key=='face'
        duration=.32 if front else v.U(.051,.127)
        u=t(duration)
        flutter=sin(v.bend(u,v.U(28,55),.49,.036))**4
        edge=burst(u,v.U(750,1590),v.U(6110,9800),.009)
        stiffness=v.U(.84,1.17)
        sheet=noise(u,350*stiffness,4600*stiffness)*(.20+.80*flutter)*env(u,.006,duration*.69)
        body=sin(v.bend(u,191*stiffness,1.48,.012))*exp(-u/.029)*env(u)
        y=layer((sheet,.19,0),(body,.27,0),(edge,.67,0),(edge,.24,.013,-.28))
        if front:
            y=layer((y,.86,0),(v.paper(.89+i*.12),.79,0),
                    (v.rustle(.21),.23,.036),(v.strike(338,.72,.47),.33,.118))
        return y
    if key=='fan':
        y=v.wind(1,353,7640,'rise',way=0)
        return y+v.rustle(1)*np.linspace(.03,.65,len(y))[:,None]
    raise KeyError(key)

def stadium(key):
    if key=='confetti':
        # One throw. Paper unfolds on takeoff, turns over at +15 frames,
        # then thins away before the indoor cut at +28.
        d=28/60
        out=blank(round(d*R))
        put(out,0,burst(t(.069),1350,7100,.013),.62)
        for _ in range(74):
            s=v.U(0,d)
            u=t(v.U(.018,.047))
            x=noise(u,2260,10300)*env(u,.004,.017)*(.29+.71*sin(v.U(81,224)*u)**4)
            put(out,round(s*R),x,v.U(.18,.7),v.U(-.94,.91))
        u=t(d)
        out*=v.line(u,(0,.58),(.14,.52),(.25,1),(.30,.64),(d,0))[:,None]
        put(out,15*F,burst(t(.094),1650,9400,.022,.001),1.15,-.23)
        return out*env(u,.0005,.092)[:,None]
    d=8*v.B
    u=t(d)
    if key=='stand':
        out=grains(17,.45,1.85,d,(.058,.183),67,(.88,1.12),(270,5900))
        # A short tilted stadium response. The door opens over one beat.
        v.space(out,.8,.31,360,4000)
        open_=np.clip((u-.47)/.48,0,1)[:,None]
        out=bp(out,1140,'low')*(1-open_)+out*open_
        return out*v.line(u,(0,.056),(.4,.25),(.88,.75),(1.7,.61),(3.01,.89),(3.28,.25),(3.64,0),(d,0))[:,None]
    if key=='applause':
        d-=31/60
        out=blank(round(d*R))
        for _ in range(18):
            gap=v.U(.197,.382)
            start=v.U(0,1.92)
            p=v.U(-.93,.93)
            for j in range(v.gen.integers(3,9)):
                x=burst(t(.068),v.U(396,870),v.U(2500,6400),.0076)
                put(out,round(start*R),x,v.U(.3,1),p)
                put(out,round((start+v.U(.006,.017))*R),x,.41,p)
                start+=gap*v.U(.86,1.17)
        v.space(out,.57,.44,450,5440)
        return out*env(t(d),.56,.13)[:,None]
    raise KeyError(key)

def enamel(key):
    if key=='crack':
        u=t(.081)
        return layer((burst(u,1220,11200,.0061),.97,.0008),(v.thump(98,.218),.91,.002),
                     (burst(u,590,4950,.014),.69,.005,.27),
                     (v.plate(1832,.061,.011,'pot'),.34,.011,-.31))
    if key=='chips':
        y=blank(round(.393*R))
        for j in range(13):
            a=v.U(.003,.147)
            gap=v.U(.032,.104)
            p=v.U(-.81,.81)
            f=v.U(1240,3610)
            for k in range(3):
                put(y,round(a*R),v.plate(f,.035,.006,'pot',1.007),v.U(.42,.87)*.52**k,p)
                a+=gap
                gap*=.64
        return y*env(t(.393),.003,.046)[:,None]
    if key=='flex':
        u=t(1.4)
        y=blank(len(u))
        for f,w,tau in [(182,.61,.227),(516,.37,.284),(767,.32,.328),(985,.26,.265),
                        (1359,.14,.251),(2025,.12,.241),(3178,.09,.188)]:
            phase = 2*pi*f*u + sin(2*pi*11.46*u)*exp(-u/.18)*1.76
            put(y,0,(sin(phase)+.84*sin(phase*1.0041))*exp(-u/tau),w,v.U(-.54,.52))
        return y*env(u,.001,.49)[:,None]**2
    raise KeyError(key)

def inhale(i):
    d=(.066,.077)[i]
    u=t(d)
    # Two broad formants with a narrow nasal notch. No voiced oscillator.
    turbulence=noise(u,550,4790)
    b,a=sig.iirnotch(927,2.6,fs=R)
    x=.57*sig.lfilter(b,a,turbulence)+.67*noise(u,340,643)+.73*noise(u,1540,2110)
    x+=.46*noise(u,3270,6430)*np.minimum(1,u/.029)
    return x*env(u,.017,.020)*(.43+.57*sin(pi*u/d)**.8)

def contact(key,i):
    if key=='corner':
        return v.die((519,431,362)[i])
    if key=='underfoot':
        # The low end of the first illuminated tile grows inside the breath.
        u=t(12/60)
        x=v.resonance(u,v.hz(42),[(1,1),(2,.53),(3.01,.23),(4.1,.08)],.208,1.009)
        return (x+.14*noise(u,330,920))*env(u,.014,.062)
    if key=='strap':
        return layer((v.buckle(v.hz((67,63,65)[i]),.126),.47,.002),
                     (v.rustle(.106),.48,0),(burst(t(.11),235,1210,.011),.81,0))
    if key=='toe':
        # The sole rolls on to the asphalt at the following cut.
        return layer((v.plate(873,.062,.012,'pot'),.61,.001),
                     (burst(t(.066),310,1880,.012),.95,0))
    if key=='rest':
        return layer((v.thump(112,.118,1.33),.65,0),
                     (v.fruit(v.hz(48),.106),.39,.002),
                     (burst(t(.077),480,3360,.009),.53,0))
    raise KeyError(key)

def make(take):
    key,_,idx=take.partition('.')
    v.create_rng(zlib.crc32(take.encode('utf8')))
    if key=='map':return title.play(take).astype('f')
    i=int(idx or '0')
    if key=='key': x=tongue(i)
    elif key=='turn': x=title.turn()
    elif key=='float': x=title.inflatable(i,bubbles,grains)
    elif key in ('lens','coast','dropair','ring','squeak','wake','subtitle'): x=title.splash(key,bubbles,splatter)
    elif key in ('corner','underfoot','strap','toe','rest'): x=contact(key,i)
    elif key in ('rise','rimrun','leafrush','pop','settle','lid'): x=island(key,i)
    elif key in ('toes','wing','near','pass'): x=bird(key,i)
    elif key in ('china','leaves','canvas','drip'): x=downpour(key,i)
    elif key in ('bite','tear','catch','release','fold','gel','thread','face','leaf','fan','edge'): x=packet(key,i)
    elif key in ('confetti','stand','applause'): x=stadium(key)
    elif key in ('flex','crack','chips'): x=enamel(key)
    elif key=='sniff': x=inhale(i)
    else: x=sea(key)
    # Protect the last few samples of cropped grains. Attacks remain sub-ms.
    return unit(x*v.fade(np.arange(len(x))/R,.00018,.003).reshape((-1,)+(1,)*(x.ndim-1))).astype('f')
