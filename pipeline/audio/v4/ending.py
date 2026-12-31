"""Unscored platform and water. Start times and trim gains live in cues.csv."""
from session import v, textures, dry, R, np, trim
from numpy import exp, sin

def cotton(d):
    t=v.time(d)
    pressure=.69+.14*v.air(t,17,48)
    fibres=v.air(t,255,1180)+.28*v.air(t,1200,4520)
    return v.norm(pressure*fibres*v.fade(t,.009,.033))

def base(i):
    # The same wooden disc tips back along its brass rim twice. Less
    # surface area excites the body each time, leaving a little tile edge.
    return v.mix((v.plate(368,.096,.017,'wood',1.03),[1,.8,.54][i],0),
                 (v.plate(1184,.079,.011,'pot',1.006),.28,.0006),
                 (v.plate(2293,.084,.014,'brass',1.002),.135,.0013),
                 (v.puff(v.time(.025),651,5650,.004),.47,0))

def stretch(c):
    # Rubber under increasing load. Fibre tears in the twig interrupt
    # the uneven rubbing of the fingers. Kill both at full extension.
    t=v.time(c.n/R)
    u=t/t[-1]
    pitch=278+185*u**1.55+23*v.air(t,7,38)
    phase=v.phase(pitch)
    stick=np.maximum(0,sin(v.phase(31+27*u+7*v.air(t,9,38))))**1.7
    rub=sin(phase+.42*sin(2.07*phase))+.32*sin(3.14*phase)+.35*v.air(t,690,2710)
    y=v.pan(rub*(.11+.68*stick)*(.34+.6*u),.37*u)
    for q in (.11,.34,.55,.68,.81,.865,.948):
        twig=v.plate(v.U(575,1070),.043,.007,'wood',1.11)
        v.sumat(y,round(c.n*q),twig,v.U(.31,.67),-.12)
    return y*v.fade(t,.022,.011)[:,None]

def snap():
    # A leather-like crack just above a single short body impact.
    t=v.time(.094)
    whip=(v.air(t,630,2150)+.71*v.air(t,2410,10250))*np.exp(-t/.013)
    return v.mix((v.norm(whip*v.fade(t,.007,.021)),1,0),
                 (v.thump(126,.145,2.39),.96,.005),
                 (v.plate(349,.09,.015,'block',1.18),.51,.006))

def toss(c):
    # The rind whistles in the airflow. Modulate narrow-band noise so
    # there is a falling pitch without a clean, pitched slide whistle.
    t=v.time(c.n/R)
    u=t/t[-1]
    f=1320-891*u**1.46+17*v.air(t,7,39)
    w=v.phase(f)
    whistle=sin(w)*v.air(t,4,35)+np.cos(w)*v.air(t,5,29)
    air=v.air(t,119,783)+.39*v.air(t,792,3510)
    y=air*(.19+.71*exp(-u*6))+.46*whistle*v.fade(t,.048,.087)*(1-.64*u)
    side=v.line(u,(0,.33),(.22,-.37),(.83,.03),(1,.04))
    x=v.pan(y*v.fade(t,.019,.107),side)
    station=x.copy()
    v.space(station,.35,.48,230,3780)
    return x+(station-x)*(1-u[:,None])**2

def cavity():
    # A broad initial displacement and ONE closing air pocket, joined
    # under a thin crown of spray. Keep a midrange body for small speakers.
    t=v.time(.275)
    p=v.bend(t,235,.48,.026)
    throat=(sin(p)+.34*sin(1.98*p)+.11*sin(3.07*p))*exp(-t/.051)*v.fade(t,.003,.064)
    spray=textures.splatter(.216,125,550,2750,.69,
                              [(0,.08),(.036,.54),(.103,1),(.216,0)],340,6700)
    return v.mix((v.thump(82,.226,1.89),.90,0),(throat,1.04,.009),
                 (v.puff(t,280,3740,.025,.0009),.62,0),(spray,.49,.002))

def drop(i):
    t=v.time(.064)
    f=(768,1331,974)[i]
    y=sin(v.bend(t,f,.65,.009))*exp(-t/.011)*v.fade(t,.00075,.009)
    return y+.33*v.puff(t,925,6410,.009)

def water(c):
    # After the hold, collapse the stereo image and roll off air as we pull out.
    d=c.n/R
    t=v.time(d)
    y=textures.splatter(d,68,455,2100,.53,
                        [(0,.26),(.112,1),(.318,.32),(.57,.48),(1.1,.22),
                         (1.31,.16),(1.54,.51),(d,.13)],286,4800)
    y=v.pan(y,v.line(t,(0,.51),(.3,.27),(1.1,-.09),(d,0)))
    # Pull at 76, all the way out at 94. No reflection past lid contact.
    far=np.clip((t*30-40)/18,0,1)[:,None]
    mono=v.filt(y.mean(axis=1,keepdims=True),850,'low')
    return ((1-far)*y+far*mono*.17)*v.fade(t,.029,.158)[:,None]

SOUNDS={'platform','cotton','chime','grip','slip','unseat','base','hem','heap','stretch','snap','letgo','toss',
        'blue','cavity','drop','drift','lid','reseat'}

def make(c):
    k,_,idx=c.key.partition('.')
    if k=='chime':
        # Short electronic station PA, two level tones through one speaker.
        x=v.bus(c.n)
        for at,f in [(0,739.99),(.414,554.37)]:
            n=round(c.n*at)
            t=v.time((c.n-n)/R)
            w=2*np.pi*f*t
            bell=(sin(w)+.17*sin(2*w)+.05*sin(3*w))*exp(-t/.127)
            v.sumat(x,n,bell*v.fade(t,.009,.08),1)
        v.space(x,.252,.187,370,3900)
        return x*v.fade(v.time(c.n/R),.002,.055)[:,None]
    if k=='platform':
        t=v.time(c.n/R)
        return (.38*sin(2*np.pi*100*t)+v.air(t,107,397)
                +.16*v.air(t,760,3760))*v.fade(t,.16,.23)
    if k=='cotton':
        return cotton(c.n/R)*v.fade(v.time(c.n/R),.074,.28)
    if k=='grip':
        return v.mix((v.puff(v.time(.046),445,2230,.008),.62,0),
                     (v.plate(527,.044,.006,'wood'),.91,.0005),(cotton(.052),.49,.004))
    if k=='slip':
        t=v.time(c.n/R)
        return v.pan(cotton(c.n/R)*v.fade(t,.029,.039),np.linspace(.05,-.34,len(t)))
    if k=='unseat':
        # Very short release of pressure and a dry rim, no elastic rebound.
        t=v.time(.056)
        pulse=sin(v.bend(t,463,.74,.004))*exp(-t/.009)*v.fade(t,.0006,.008)
        return v.mix((pulse,1,0),(v.puff(t,675,3970,.004),.66,.0006),
                     (v.thump(189,.051,1.23),.54,.0013))
    if k=='base':return base(int(idx))
    if k=='hem':return v.filt(cotton(.063),2390,'low')
    if k=='heap':
        y=v.mix((cotton(.149),.78,0),(v.puff(v.time(.15),130,482,.034,.013),1,.011),
                (cotton(.119),.44,.079),(v.rustle(.13),.25,.046))
        return v.filt(y,1920,'low')
    if k=='stretch':return stretch(c)
    if k=='snap':return trim(snap(),c.n,.018)
    if k=='letgo':
        return v.mix((v.puff(v.time(.074),843,5120,.013),.86,0),
                     (v.plate(549,.063,.009,'wood'),.53,.001))
    if k=='toss':return toss(c)
    if k=='blue':
        t=v.time(c.n/R)
        u=t/t[-1]
        y=v.bus(c.n)
        for side in (-1,1):
            air=v.air(t,245,935)+.33*v.air(t,1050,5400)
            v.sumat(y,0,air,1,side*.91*u)
        return y*v.fade(t,.049,.24)[:,None]
    if k=='cavity':return cavity()
    if k=='drop':return drop(int(idx))
    if k=='drift':return water(c)
    if k=='reseat':
        return v.mix((v.plate(287,.104,.017,'wood'),.9,0),
                     (v.plate(1260,.28,.051,'pot'),.24,.006),(v.rustle(.086),.6,.001))
    if k=='lid':
        # Keep the paper at its original pitch. Fast slide, narrowing
        # gap and one corner catching, then the original box clasp (v0935).
        t=v.time(c.n/R)
        x=dry('lid')[-c.n:]*v.fade(t,.039,.017)[:,None]
        y=v.filt(v.rustle(c.n/R),[493,4640])
        return x+.63*y*v.fade(t,.052,.012)[:,None]
    raise KeyError(c.key)
