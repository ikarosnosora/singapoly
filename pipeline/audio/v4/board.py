"""The box, tile contacts, weather and camera moves in the final picture."""
from session import v, dry, seed, textures, env, trim, R, P, np
from numpy import pi, sin, exp

def rain_shape(b):
    return v.line(b,(13.9,0),(14.16,.11),(14.72,.39),(15.35,1),
                  (16.94,.91),(17.5,1),(18.65,.48),(20,.29),(21.62,.09),(22,0))

def squall(c):
    # A low layer of bubbles in the puddles, discrete splashes close to
    # the lens. The first and last drops stay separate from the sheet.
    t=v.time(c.n/R)
    b=c.beat+t/v.B
    density=rain_shape(b)
    y=textures.bubbles(c.n/R,899,471,3530,.89)*density[:,None]*.52
    for side in (-1,1):
        sheet=v.air(t,1540,9100)+.33*v.air(t,9350,13700)
        y+=v.pan(.091*sheet*density*(.89+.09*v.air(t,8,49)),side*.87)
    for i in range(704):
        at=v.U(0,c.n-1800)
        if i==0:at=0
        elif i==1:at=c.n-2380
        elif v.U(0,1)>density[round(at)]**.62:continue
        u=v.time(.043)
        f=v.U(980,3430)
        air=v.puff(u,1470,9650,.0035)
        bubble=sin(v.bend(u,f,.58,.006))*exp(-u/.007)*v.fade(u,.0005,.007)
        g=(.93 if not i else .39) if i<2 else v.U(.22,.78)**1.58
        v.sumat(y,round(at),air+.61*bubble,g,v.U(-.92,.92))
    return y

def flats(c):
    # Rain striking the concrete behind the close droplets. One distant,
    # diffuse roll with no close crack or repeated thunder sample.
    t=v.time(c.n/R)
    u=t/t[-1]
    y=v.pan(v.air(t,87,294)*.38,0)
    for side in (-1,1):
        y+=v.pan(v.air(t,231,1010)*.31,side*.67)
    y*=rain_shape(c.beat+t/v.B)[:,None]
    roll=np.exp(-((u-.33)/.157)**2)*(.82+.17*v.air(t,3,9))
    y+=v.pan((v.air(t,39,116)+.24*v.air(t,117,227))*roll,-.23)
    v.space(y,.49,.29,65,1730)
    return y*v.fade(t,.031,.28)[:,None]

def wet(k):
    # Different board contacts share little fans of shallow water.
    base={'wetdie.0':'corner.0','wetdie.1':'v0762','wetsole':'v0752','wrapper':'v0790'}[k]
    x=dry(base)
    if k=='wrapper':x=v.filt(x,282,'high',order=3)
    seed('splash/'+k)
    water=textures.splatter(.144,182,741,3730,1.13,[(0,.44),(.015,1),(.043,.64),(.144,0)],610,9360)
    return v.mix((x,1,0),(v.norm(water),.49,.002),(v.puff(v.time(.067),720,4810,.013),.32,.001))

def brass(i):
    # Damped wooden core and a few high, irregular knocks of the rim.
    t=v.time(.232)
    y=v.mix((v.plate(284+12*i,.172,.031,'wood',1.1),.84,0),
            (v.thump(107+7*i,.19,1.61),1,.001),
            (v.plate(925,.21,.034,'brass',1.003),.54,.001),
            (v.puff(t,413,2180,.012),.42,0))
    for j,q in enumerate((.026,.048,.071,.116,.173)):
        if i==1 and j>0:break
        v.sumat(y,round(R*q),v.plate(v.U(1420,1790),.051,.01,'pot'),.32*.69**j,.18*(-1)**j)
    return y

def air_move(c):
    t=v.time(c.n/R)
    u=t/t[-1]
    k=c.key
    pressure=v.air(t,148,716)
    edge=v.air(t,840,4330)
    if k=='skim':
        y=v.pan(pressure+.45*edge,.42*np.cos(pi*u))
        y+=1.73*textures.grains(13,.57,1.8,c.n/R,(.024,.102),156,(.8,1.37),(356,8910))
        return y*v.fade(t,.029,.21)[:,None]*env(y,[(0,.28),(.7,1),(1.44,.64),(3,.12)])
    if k=='window':
        return sum(v.pan((v.air(t,193,864)+.41*edge)*v.fade(t,.023,.108),s*(.21+.72*u)) for s in (-1,1))
    if k=='mist':
        y=v.pan(.31*edge+pressure,.35-.62*u)
        return y*v.fade(t,.046,.19)[:,None]*env(y,[(0,.41),(.19,1),(.75,.37),(c.length,.04)])
    if k=='trace':return (.79*pressure+.37*edge)*v.fade(t,.036,.11)*exp(-t/.113)
    if k=='halo':
        a=np.clip((u*c.length)/.358,0,1)
        ring=sin(pi*a)**1.12+v.line(u,(0,.04),(.44,.13),(.62,.081),(1,0))
        return sum(v.pan((v.air(t,190,910)+.34*v.air(t,1040,3710))*ring,
                         .42*(1-a)+s*.88*np.sqrt(a)) for s in (-1,1))
    if k=='cornerair':
        y=v.pan(pressure+.45*edge,-.83*np.tanh(5*(u-.45)))
        return y*((.41+sin(pi*u)**1.72)*v.fade(t,.029,.096))[:,None]
    if k=='tumble':
        x=(pressure+.59*edge)*(.31+.69*sin(v.phase(13+7*u))**2)
        return v.pan(x*v.fade(t,.015,.071),.85-.64*u)
    if k in ('falling','tipover','bluewash'):
        y=(pressure+.33*edge)*(.23+u)*v.fade(t,.011,.018)
        if k=='falling':y+=.32*sin(v.phase(1270-772*u))*v.fade(t,.017,.044)
        return y
    # Compression, then air. Give each launch a contact at its foot.
    x=v.pan((pressure+.29*edge)*v.fade(t,.02,.045),-.47+.89*u)
    if k=='crossing':
        x+=1.81*textures.grains(13,.57,1.8,c.n/R,(.028,.091),162,(.7,1.4),(411,7610))
        x*=env(x,[(0,.16),(.75*c.length,1),(c.length,.18)])
    else:x*=np.exp(-u[:,None]*1.93)
    v.sumat(x,0,v.puff(t,236,1820,.017),1.21)
    v.sumat(x,0,v.plate(355,.044,.009,'wood',.98),.72)
    return x

MOVES={'skim','window','mist','trace','halo','cornerair','tumble','falling','tipover','bluewash','launch','crossing'}
SOUNDS=MOVES|{'wetdie','wetsole','wrapper','squall','flats','temple','rebound','setbox','knock',
              'brass','toecap','spring','feather','lean'}

def make(c):
    k,_,idx=c.key.partition('.')
    if k in MOVES:
        seed(k+'/'+c.section+'/'+str(c.beat))
        return air_move(c)
    if k=='squall':return squall(c)
    if k=='flats':return flats(c)
    if k in ('wetdie','wetsole','wrapper'):return trim(wet(c.key),c.n,.087)
    if k=='knock':return v.mix((v.plate(199,.094,.022,'block'),1,0),(v.puff(v.time(.072),200,965,.012),.62,0))
    if k=='setbox':
        return v.mix((v.thump(127,.134,1.55),.82,0),(v.paper(.75),.47,.003),
                     (v.plate(243,.113,.028,'block'),.71,.001))
    if k=='temple':
        return v.mix((v.plate(317,.147,.032,'wood'),.88,0),(v.plate(957,.14,.025,'pot'),.43,.001),
                     (v.thump(155,.127,1.42),.59,0))
    if k=='rebound':return v.mix((v.plate(387,.102,.014,'wood'),.96,0),(v.thump(174,.094,1.4),.69,0))
    if k=='brass':return brass(int(idx))
    if k=='toecap':return v.mix((v.plate(217,.09,.018,'wood'),.76,0),(v.puff(v.time(.067),280,3280,.01),.77,.001))
    if k=='spring':return v.mix((v.plate(391,.13,.026,'wood',.88),.68,0),(v.paper(1.23),.74,.001))
    if k in ('feather','lean'):
        return v.mix((v.rustle(.119),.78,0),(v.puff(v.time(.09),860,3460,.023,.002),.56,.001))
    raise KeyError(c.key)
