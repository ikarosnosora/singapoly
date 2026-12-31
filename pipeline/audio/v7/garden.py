"""Dry materials and the birds. All oscillators/noise are seeded per gesture."""
from clock7 import np,v,R,rms,amp,sec,stereo,fade,seed,envelope,curve
from numpy import pi, sin, exp

BIRDS=[46.98,47.02,47.06,47.06,47.16,47.19,47.27,47.30]


def sand(d,side,scrape=False):
    # Many tiny, damped collisions. After each bounce the heavy grains
    # land first. The finest grit travels farther and skitters to one side.
    t=v.time(d)
    y=v.bus(len(t))
    for j in range(103 if scrape else 142):
        q=v.U(0,.94)
        if not scrape:q=q**2.13
        hz=v.U(1780,7230)*(1+.20*q)
        u=v.time(v.U(.0024,.0081))
        tail=v.U(.00023,.00118)
        dry=sin(2*pi*u*hz)+.5*sin(2*pi*u*hz*1.56)
        dry+=.48*v.gen.normal(size=len(u))
        speck=dry*exp(-u/tail)*fade(u,.00017,.00098)
        angle=side+v.U(-.19,.19)*(.32+q)+(-q*.2 if scrape else 0)
        weight=v.U(.23,1)**2*(1 if scrape else 1-.49*q)
        v.sumat(y,int(q*len(t)),speck,weight,angle)
    grit=v.air(t,1480,6900)+.51*v.air(t,480,1930)
    if scrape:
        # Fine stick/slip over the ridges. No pitched rise.
        grit*=.69+.24*sin(v.phase(92+v.air(t,15,82)*25))
        weight=fade(t,.012,.054)
    else:
        weight=fade(t,.00075,.048)*exp(-t/.048)
    y+=stereo(grit*.071,side)
    return v.filt(y,[520,10950])*weight[:,None]


def die(m):
    for j,(s,p) in enumerate([(23.63,.26),(23.83,.08)]):
        seed('v7/sand/'+str(j))
        x=sand(.117,p)
        y=rms(x,-33.3)*(.5 if j else 1)
        m.add(sec(s),y,'沙粒散开 '+str(j+1),'第二跳与第一跳的有效值之比为 1:2')
    seed('v7/skid')
    m.add(sec(23.97),rms(sand(.122,-.04,True),-38.4),'轻擦过沙面','短促，稍向左')
    seed('v7/grass')
    t=v.time(.153)
    y=v.bus(len(t))
    for j in range(16):
        onset=v.U(0,.083)
        u=v.time(v.U(.022,.063))
        f=v.U(640,1710)
        blade=.22*sin(v.bend(u,f,1.28,.007))*exp(-u/.011)
        leaf=v.air(u,611,2490)+.53*v.air(u,2180,5470)+blade
        v.sumat(y,sec(onset),leaf*fade(u,.005,len(u)/R*.72),v.U(.28,.95),v.U(-.34,.11))
    y+=stereo(.37*v.air(t,260,1190)*fade(t,.013,.089),-.14)
    m.add(sec(24.13),rms(y*envelope(len(y),.005,.044),-38.5),'蹭草','草叶压下再回弹')


def wing(d,side,drift):
    # The pressure stroke leads. A few primaries clap, then air comes
    # back through the slots between feathers during the recovery.
    y=v.bus(sec(d))
    period=v.U(.122,.156)
    q=0.
    for j in range(5):
        if q>=d-.038:break
        t=v.time(.140)
        push=v.air(t,158,430)+.65*v.air(t,405,1030)
        push*=fade(t,.013,.094)*exp(-t/.039)
        quills=v.puff(t,700,3620,.014,.0023)
        for k in range(6):
            u=v.time(v.U(.009,.021))
            brush=v.air(u,v.U(1140,2200),v.U(3850,6950))*fade(u,.002,.007)
            i=sec(v.U(.001,.023))
            quills[i:i+len(u)]+=brush*v.U(.064,.171)
        back=v.air(t,485,2420)*np.exp(-((t-.082)/.021)**2)
        slip=v.air(t,1410,4930)*fade(t,.016,.072)*exp(-t/.045)
        flap=.72*push+1.08*quills+.151*back+.156*slip
        pan=np.clip(side+drift*q/d+v.U(-.035,.035),-.94,.94)
        v.sumat(y,sec(q),flap,exp(-q/.295)*v.U(.82,1.07),pan)
        q+=period*v.U(.92,1.08)
    return y*envelope(len(y),.001,.118)


def flock(m):
    for j,(s,p,drift,g) in enumerate(zip(BIRDS,
            [-.63,-.08,-.49,.12,.27,.39,.58,.75],
            [-.22,-.30,.09,-.22,.21,.37,.27,.12],
            [-44,-45,-45,-45.7,-46.4,-46.7,-46.3,-46.7])):
        seed('v7/wing/'+str(j))
        d=min(.475+.011*j,47.8-s)
        y=wing(d,p,drift)
        # Small diffuse garden reflection. Leave the shoe in front when
        # it hops at 47.20, then let the last birds taper into the rain.
        v.space(y,.179,.156,260,4820)
        t=s+np.arange(len(y))/R
        y=rms(y*envelope(len(y),.001,.064),g)
        y*=amp(-3.6*np.exp(-((t-47.213)/.047)**2))[:,None]
        m.add(sec(s),y,'振翅 '+str(j+1),f'从左到右，起飞声像 {p:+.2f}')


def coo():
    # Audition separately against the hen's half-beat stop.
    seed('v7/coo')
    y=v.bus(sec(1.30))
    for j,(q,d,hz,g) in enumerate([(.026,.219,379,.52),(.248,.459,331,1.),(.80,.325,308,.68)]):
        t=v.time(d)
        f=hz*curve(t/d,(0,.92),(.31,1.03),(.79,.98),(1,.84))
        w=v.phase(f+v.air(t,6,29)*2.2)
        voice=sin(w)+.16*sin(2*w)+.049*sin(3*w)+.068*v.air(t,235,840)
        v.sumat(y,sec(q),voice*fade(t,d*.28,d*.56),g,-.48)
    v.space(y,.39,.43,164,2640)
    return rms(y*envelope(len(y),.045,.124),-48.7)
