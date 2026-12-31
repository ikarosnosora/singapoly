"""The slot, the card and the moving point of view. No external samples."""
from session import v, seed, dry, env, trim, amp, np, PRINT, fold, P, F, R
from beds import automate
import board, ending, ride, picture
from numpy import pi, sin, exp

def crisp(x):
    return v.norm(x*v.fade(np.arange(len(x))/R,.00028,.004).reshape((-1,)+(1,)*(x.ndim-1))).astype('f')

def card(c):
    """A pack keeps its own pitch and thickness when cut.
    Normal card times from event.Card. The hinge of Pop stops after 200 ms."""
    key=c.key
    action,face=key.split('.')
    seed('board/'+('beach' if face=='pool' else face))
    f=v.U(198,295)
    rate=v.U(.82,1.16)
    way=v.U(-.38,.38)
    seed('board/'+key)
    def edge(duration,mode):
        t=v.time(duration)
        u=t/duration
        thick=v.air(t,167*rate,810*rate)
        fibre=v.air(t,950*rate,5180*rate)
        # Surface fibres catch irregularly near the end of the slot.
        teeth=.63+.31*sin(v.phase(rate*(62+98*(1-u))))+.11*v.air(t,19,175)
        slide=(.48*thick+.52*fibre)*teeth
        if mode=='down':slide=slide[::-1]
        return v.norm(slide*v.fade(t,.005,.018))
    def flutter(duration):
        t=v.time(duration)
        u=t/duration
        air=v.air(t,129,840)+.62*v.air(t,820,3940)+.1*v.air(t,4800,8400)
        air*=sin(pi*u)**1.6*(.65+.35*sin(pi*u*2.7)**2)
        return v.pan(v.norm(air),way*np.cos(pi*u))
    def bend(d):
        t=v.time(d)
        q=v.bend(t,f*.72,.47,.013)
        voice=sin(q+.25*sin(q*1.2))+.33*sin(2.39*q)+.13*sin(6.41*q)
        flap=.61+.39*np.cos(2*pi*rate*14*t)
        return (voice+.24*v.air(t,580,3600))*flap*exp(-t/.068)*v.fade(t,.001,.031)
    def slot():
        return v.mix((v.plate(f,.131,.027,'wood',1.08),.78,0),
                     (v.puff(v.time(.076),700,4900,.011),.55,.001),
                     (v.thump(.48*f,.12,1.39),.51,.002))
    if action=='up':
        stop=c.n/R or v.B
        y=v.mix((slot(),1,0),(edge(min(.123,.46*stop),'up'),.68,.013),
                (flutter(min(.293,.74*stop)),.46,.05),(v.rustle(.12),.29,min(.156,.43*stop)),
                (v.strike(f*1.62,.34,.36),.81,stop),
                (bend(.26),.6,stop+.004),(edge(.064,'up'),.17,stop+.061),
                (v.plate(f*1.84,.056,.012,'wood'),.13,stop+.110))
    elif action=='flick':
        y=v.mix((edge(.109,'up'),.88,0),(v.rustle(.13),.47,.003),(flutter(c.n/R-.023),.8,.023))
        y=v.pan(y,np.linspace(.05,.84,len(y)))
    elif action=='cut':
        # event.Card.order: draw over 0–.46, slide behind from .54–1.
        # The cut is friction between two paper surfaces. No aerial swish.
        t=np.arange(P)/R
        u=t/v.B
        side={'beach':.51,'pool':.03,'bell':.38}.get(face,.33)
        ease=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
        extension=ease(u/.46)**.8*(1-ease((u-.54)/.46)**1.15)
        speed=v.norm(abs(np.gradient(extension)))
        fibre=v.air(t,1280*rate,5950*rate)+.39*v.air(t,6040,9470)
        friction=v.air(t,383,1280)+.3*v.air(t,162,411)
        slip=sin(v.phase((42+speed*234)*rate))**6
        y=(.38*friction+.58*fibre)*(.66+.26*slip+.08*v.air(t,17,128))
        y*=speed**1.12*np.where(u<.5,1.,.34)*v.fade(t,.002,.015)
        draw=v.pan(v.norm(y),side*extension)
        tick=v.mix((v.plate(492*rate,.049,.008,'wood',1.015),.81,0),
                   (v.puff(v.time(.043),1080,4510,.004),.73,.001),
                   (v.thump(233,.059,1.37),.37,.002))
        y=v.mix((draw,1,0),(tick,.47,v.B))
    elif action=='down':
        stop=c.n/R or .75*v.B
        y=v.mix((flutter(min(.256,stop-.015)),.62,.012),(edge(.099,'down'),.51,stop-.106),
                (slot(),1,stop),(v.paper(.87*rate),.52,stop+.003))
        if c.section in ('C','D','F','I'):v.sumat(y,0,edge(.061,'up'),.39)
    elif action=='snap':
        y=v.mix((v.plate(f*1.39,.106,.016,'wood',1.13),.75,0),
                (v.paper(1.23*rate),.92,.002),(flutter(.162),.55,.013),
                (v.plate(f*1.23,.097,.016,'block'),.37,.20),
                (bend(.109),.38,.20))
    else: raise KeyError(key)
    return crisp(y)

def flight():
    # The frame of the near porthole passes just before beat 4. The
    # second window already fills the gate before the lens crosses it.
    t=v.time(v.B*12.23); a=t/v.B-1.5
    line=lambda *pairs:v.line(a,*pairs)
    pitch=line((-1.5,102),(.8,122),(3.86,126),(4.8,117),(6.2,107),(8.7,83))
    w=v.phase(pitch+.15*v.air(t,8,14))
    engine=sin(w)+.43*sin(1.998*w)+.34*sin(3.22*w)+.21*sin(6.15*w)
    core=v.pan(.45*engine+.83*v.air(t,56,320),line((-1.5,-.47),(3,.15),(4,0),(8,-.19)))
    outside=line((-1.5,0),(-.8,.13),(0,.35),(2,.86),(3.21,1),(3.88,.64),(4.01,.023),
                 (5.64,.021),(6.0,.76),(6.76,.86),(7.35,.79),(8.1,.12),(9.75,.038),(10.73,0))
    width=line((-1.5,.45),(2.8,.9),(3.21,.49),(3.94,.13),(5.58,.11),(6.24,.9),(8.5,.65))
    wind=v.bus(len(t))
    for side in (-1,1):
        y=.58*v.air(t,178,1040)+.32*v.air(t,1170,5610)+.103*v.air(t,5700,12100)
        v.sumat(wind,0,y,1,side*width)
    low=line((-1.5,0),(-.4,.22),(1.8,.9),(3.8,1),(4.05,.31),(5.58,.25),(6.7,.75),
             (7.35,.6),(8.1,.14),(9.75,.042),(10.73,0))
    return crisp(wind*outside[:,None]+core*low[:,None])

def approach(c):
    """Distant fan and wind. The mirror masks the high end first, then
    the bass. The main wheels reappear left of the card at touchdown."""
    t=v.time(c.n/R)
    beat=c.beat+t/v.B
    pan=v.line(beat,(1.2,.68),(2.1,.51),(4.48,-.27),(5.214,-.49),(6.3,-.7))
    clear=v.line(beat,(2.08,1),(2.32,0),(4.35,0),(4.82,1))
    power=v.line(beat,(1.2,0),(1.76,.83),(2.05,1),(4.6,.76),(5.3,.64),(6.3,0))
    w=v.phase(165+22*pan+.61*v.air(t,8,19))
    body=v.air(t,101,460)+.24*sin(w)+.12*sin(3.05*w)
    wake=.68*v.air(t,454,1420)+.21*v.air(t,1150,2970)
    return crisp(v.pan((body*(.27+.73*clear)+wake*(.065+.935*clear))*power,pan))

def tyre():
    t=v.time(.089)
    f=v.line(t,(0,1230),(.015,1600),(.037,1420),(.084,970))
    w=v.phase(f+37*v.air(t,44,170))
    y=.64*sin(w+.14*sin(2.7*w))+.42*v.air(t,920,2550)+.14*v.air(t,310,790)
    return crisp(v.filt(y,3120,'low')*v.fade(t,.007,.055)*exp(-t/.047))

def medal():
    # Clock and lion stop as one. One heavy attack, a beating pair
    # of brass modes and the ribbon stopping its high-frequency decay.
    t=v.time(1.23)
    metal=v.resonance(t,416,[(1,.73),(1.006,.26),(2.12,.32),(3.41,.22),(5.33,.13),(7.3,.05)],.43,1.009)
    metal*=v.fade(t,.0017,.39)*exp(-t/.53)
    y=v.mix((v.thump(62,.32,1.88),.79,0),(v.plate(181,.21,.06,'block'),.52,0),
            (v.strike(637,.47,.31),.61,.001),(metal,.56,.006),
            (v.plate(1043,.53,.118,'brass',1.01),.48,.009,.17),
            (v.rustle(.16),.17,.084,-.14))
    return crisp(np.tanh(.94*y))

def digits(c):
    """Fine escapement ticking faster and faster into the medal stop."""
    y=v.bus(c.n)
    count=round(c.length*10)
    for j in range(count):
        u=j/count
        i=round(c.n*(1.52*u-.52*u*u))
        t=v.time(.026)
        f=2110+135*(j%2)+v.U(-90,90)
        tick=v.resonance(t,f,[(1,1),(1.74,.36),(2.37,.16)],.0025,1.024)
        x=tick*v.fade(t,.0008,.006)+.78*v.puff(t,1050,7250,.0031,.0008)
        v.sumat(y,i,x,.59+.41*u,.07*(-1)**j)
    return crisp(y)

def puff(c):
    """The press. The outward ring has its own later picture cue."""
    t=v.time(c.n/R)
    body=sin(v.bend(t,114,1.64,.041))+.42*v.air(t,85,284)
    return crisp(body*v.fade(t,.032,.12)**2*exp(-t/.063))

def cloth(key):
    # Three scuffs, then a suspended step as the hem lifts.
    d=.21 if key!='cloth.3' else .39
    t=v.time(d)
    # Use each v3 pluck to drive the fabric, without letting a tuned
    # note through. Retain the dry attack underneath the cotton scuff.
    toe=dry(f'v{936+int(key[-1]):04d}')
    envelope=v.norm(v.filt(abs(toe),89,'low'))
    pressure=np.interp(t,np.arange(len(toe))/R,envelope,right=0)
    weave=v.air(t,304,1590)+.30*v.air(t,1710,5560)
    y=weave*(.39+.79*pressure)*(.8+.19*sin(v.bend(t,v.U(37,48),2.7,.032)))
    hit=v.norm(v.filt(toe,[1740,4850])*np.exp(-np.arange(len(toe))/(.012*R)))
    load=0 if key=='cloth.3' else 1
    return crisp(v.mix((v.norm(y*v.fade(t,.009,.091)*exp(-t/(.43*d))),1,0),
                       (hit,.17*load,0),(v.rustle(d),.31,.004),(v.puff(t,185,519,.038),.61,.015),
                       (v.plate(349,.083,.012,'wood'),.39*load,.001),
                       (v.plate(1328,.074,.011,'brass',1.008),.28*load,.002)))

def farewell(c):
    # Keep the closest pass at normal speed. Diffuse the far end of the
    # engine in the air as the little aeroplane recedes into the sunset.
    x=dry('v0934')
    n=round(.571*P)
    idx=np.interp(np.arange(c.n),[0,n,c.n-1],[0,n,len(x)-1])
    y=np.column_stack([np.interp(idx,np.arange(len(x)),ch) for ch in x.T])
    far=env(y,[(.86,0),(c.length,1)])
    return crisp((1-far)*y+far*v.filt(y,1150,'low'))

def shoe(c):
    # A brief upper-mid scuff projects the planted foot above the bass.
    # Vary the weight and sole on each stride, never the landing time.
    seed('runner/'+c.key+'/'+str(c.beat))
    x=dry(c.key)
    t=np.arange(len(x))/R
    if c.key in ('v0905','v0906','v0907'):
        # The last two tiles have a short blue pile. Lose the hard toe
        # click, leave a light brush after the weight goes down.
        y=v.filt(x,1840,'low')
        y+=v.filt(v.rustle(len(t)/R),[620,3060])*np.exp(-((t-.036)/.027)**2)[:,None]*.31
        return crisp(y)
    y=x+.43*v.filt(x,[700,4900])*exp(-t/.074)[:,None]
    y+=v.pan(v.puff(t,v.U(540,880),v.U(2800,5250),.022,.0017),0)*.59
    y+=v.filt(v.rustle(len(t)/R),[760,3610])*np.exp(-((t-.058)/.034)**2)[:,None]*.36
    return crisp(np.tanh(1.66*y))

def board_hit():
    # One broad slab touching the table. Low bending modes keep vibrating
    # after the bright crack has gone. No spring or second full impact.
    t=v.time(.232)
    w=v.bend(t,71,1.86,.016)
    body=sin(w)+.39*sin(2.06*w)+.26*sin(3.71*w)*exp(-t/.064)
    body*=exp(-t/.172)*v.fade(t,.0014,.073)
    x=v.mix((body,1.2,0),(v.plate(253,.186,.041,'block',1.24),.73,0),
            (v.plate(418,.154,.032,'wood',1.11),.52,.003),
            (v.norm(dry('v0763')),.59,0),
            (v.puff(t,691,7140,.016),.81,.001),(v.puff(t,318,1650,.031),.54,.002))
    return crisp(np.tanh(1.62*x))

def station_step(key):
    # Inside the carriage the landing is muffled through the glass.
    who,index=key.split('.')
    i=int(index)
    if who=='sole':
        y=v.mix((dry(f'v{(741,752,753,754,755,756,753)[i]:04d}'),1,0),
                (v.puff(v.time(.074),590,3870,.013),.38,0))
        inside=i>=5
    else:
        y=v.mix((dry(f'v{765+2*(i%2):04d}'),.68,0),
                (dry(f'strap.{i%3}'),.74,0))
        inside=i>=6
    if inside:y=v.filt(y,2200,'low')
    return crisp(trim(y,round(.122*R),.044))

def gate(c):
    # One pneumatic release, then two rollers moving apart or together.
    t=v.time(c.n/R)
    u=t/(c.n/R)
    opening=c.key=='gate.open'
    y=v.pan(v.puff(t,970,6800,.042,.006)*.55,0)
    for side in (-1,1):
        q=v.phase(114+76*sin(pi*u)+5*v.air(t,9,32))
        roller=v.air(t,115,514)*.27+.26*sin(q)+.12*sin(3.11*q)
        hiss=v.air(t,630,4020)*.11
        y+=v.pan((roller+hiss)*sin(pi*u)**.78,side*.49*(u if opening else 1-u))
    v.sumat(y,c.n-round(.026*R),v.plate(240,.026,.009,'block'),.64)
    return crisp(y)

def custom(c):
    k=c.key
    seed(k)
    if k=='tuck':
        # A soft, short compression of fur. No pitched slide or vocal layer.
        t=v.time(c.n/R)
        fur=v.filt(ending.cotton(c.n/R),[290,2450])
        body=v.filt(v.air(t,145,470),540,'low')
        rub=fur*(.56+.44*np.sin(pi*t/t[-1]))+.23*body
        return crisp(rub*v.fade(t,.024,.091)**2)
    if c.section in ('H','I') and k in ride.WATER:return crisp(ride.make(c))
    if k.partition('.')[0] in board.SOUNDS:return crisp(board.make(c))
    if k.startswith(('pack.','sole.')):return station_step(k)
    if k.startswith('gate.'):return gate(c)
    if k=='latch':
        return crisp(v.mix((v.plate(391,.086,.019,'block'),.97,0),
                           (v.plate(1168,.096,.023,'brass'),.42,.003),
                           (v.thump(105,.132,1.36),.89,.002)))
    if k=='slidebox':
        t=v.time(c.n/R)
        u=t/t[-1]
        air=v.air(t,174,980)*.52+v.air(t,1800,3710)*.17
        rail=sin(v.phase(411+440*u))*.18
        return crisp((air+rail)*(.16+u)*v.fade(t,.014,.017))
    if k=='nod':
        return crisp(v.mix((dry('strap.1'),.58,0),(ending.cotton(.116),1,.002)))
    if k=='veil':
        t=v.time(c.n/R)
        u=t/t[-1]
        x=v.air(t,74,225)+.23*v.air(t,246,591)+.22*sin(v.phase(114-44*u))
        return crisp(x*(1-u)**1.4*v.fade(t,.018,.094))
    if k=='push':
        t=v.time(c.n/R)
        return crisp((v.air(t,323,1120)+.38*v.air(t,1360,5150))*v.fade(t,.012,.021))
    if k=='silk':
        # Taut for a tenth of a beat, then the separate edge cue tears it.
        t=v.time(c.n/R)
        u=t/t[-1]
        weave=(.45*v.air(t,244,1760)+.24*v.air(t,2300,9800))*(.4+.6*u)
        strain=sin(v.phase(174+271*u**2))*(1-u)**.68
        return crisp(v.mix(((weave+strain)*v.fade(t,.001,.003),.79,0),
                           (v.thump(97,.139,1.67),.9,0),
                           (v.puff(t,710,5640,.009),.61,.001)))
    if k=='feltpair':
        y=v.mix((dry('v0906'),.81,0,-.2),(dry('v0905'),.77,.004,.2),
                (v.thump(127,.143,1.34),.61,.002),(ending.cotton(.14),.45,.003))
        return crisp(v.filt(y,2120,'low'))
    if k=='roar':
        y=v.people(c.n/R+.5)[round(.5*R):]
        y*=env(y,[(0,1),(.52,1.3),(1.76,.66),(3,.42),(c.length,.05)])
        return crisp(y*v.fade(np.arange(len(y))/R,.024,.07)[:,None])
    if k=='pair':
        # The forefeet touch within 6 ms, one beat after taking the tape.
        return crisp(v.mix((dry('v0901'),.73,0,-.16),(dry('v0902'),.64,.006,.16),
                           (v.thump(73,.245,1.86),1,.001),
                           (v.plate(209,.146,.046,'wood',1.23),.61,.001)))
    if k.startswith('toe.'):
        return crisp(v.mix((v.plate(362+19*int(k[-1]),.091,.014,'wood'),.7,0),
                           (v.rustle(.086),.24,.003),(v.puff(v.time(.074),457,2180,.013),.34,.003)))
    if k=='lightbox':
        # One blunt impact. The pane and the little metal catch buzz
        # immediately afterwards, with no pitched spring rebound.
        y=v.mix((v.thump(93,.192,1.65),1.11,0),
                (v.plate(214,.142,.039,'block',1.10),.86,.002),
                (v.puff(v.time(.11),359,1325,.029),.88,.003))
        for at,g in [(.007,.132),(.022,.096),(.031,.064),(.061,.045)]:
            b=v.plate(v.U(1620,1710),.088,.024,'pot',1.003)
            v.sumat(y,round(at*R),b,g,.21)
        return crisp(y)
    if k=='landing':
        return crisp(v.mix((ending.base(0),.85,0),(v.thump(132,.112,1.41),.61,.001)))
    if k.startswith('rock.'):return crisp(ending.base(int(k[-1])))
    if k=='flight': return flight()
    if k=='approach': return approach(c)
    if k=='tyre': return tyre()
    if k=='farewell': return farewell(c)
    if k=='cast': return crisp(v.wind(c.n/R,191,3030,way=-1))
    if k.startswith('wobble.'):
        return crisp(v.plate(502 if k.endswith('0') else 444,.062,.012,'block'))
    if k=='die_rest':return board_hit()
    if k=='stadiumair':
        t=v.time(c.n/R)
        return crisp(v.wind(c.n/R,158,3820,'bed')*v.fade(t,.127,.085)[:,None])
    if k=='brush':
        return crisp(v.mix((v.rustle(.131),.52,0),(v.wind(.093,452,4200),.73,0)))
    if c.section in ('G','88-towel','J') and k.split('.')[0] in ending.SOUNDS:
        return crisp(ending.make(c))
    if k=='aisle':
        left=v.wind(.122,227,2130)
        right=v.wind(.105,316,2150,way=-1)
        return crisp(v.mix((left,.83,0,-.74),(right,.7,.037,.74)))
    if k=='gold': return medal()
    if k=='digits':return digits(c)
    if k=='foil':
        t=v.time(c.n/R)
        u=t/t[-1]
        x=v.air(t,2990,7300)+.25*v.air(t,8100,13200)
        facets=.14+.86*sin(v.phase(42-29*u))**8
        return crisp(v.pan(x*facets*v.fade(t,.009,.083),-.31+.82*u))
    if k=='swing':
        t=v.time(c.n/R)
        y=v.pan((.24*v.air(t,334,1090)+.045*v.air(t,1720,4200))*v.fade(t,.009,.19),.38-.71*t/t[-1])
        v.sumat(y,0,v.plate(936,.14,.035,'brass',1.005),.76)
        return crisp(y)
    if k=='garden':
        # Exterior only. Two shrubs in a slow, uneven breeze.
        t=v.time(c.n/R)
        y=v.pan(v.air(t,170,518),.04)
        for side in (-1,1):
            leaf=v.air(t,780,3180)*(.27+.074*v.air(t,2,7))
            y+=v.pan(leaf,side*.71)
        y*=env(y,[(0,.84),(1.57,.53),(6,.4),(13,.56),(20,.44),(c.length,.68)])
        return crisp(y*v.fade(t,.024,.38)[:,None])
    if k.startswith('cloth.'):return trim(cloth(k),c.n,.018)
    if k=='roomtone':
        t=v.time(c.n/R)
        x=v.pan(v.air(t,130,640),0)+v.pan(.46*v.air(t,850,4200),-.58)
        return crisp(x*v.fade(t,.36,.87)[:,None])
    if k=='tap':return puff(c)
    if k=='spines':
        y=v.mix((v.thump(78,.267,1.76),1,0),(v.plate(163,.186,.038,'wood'),.74,.002),
                (v.fruit(v.hz(48),.17),.43,.001),(v.puff(v.time(.076),619,2831,.011),.47,0))
        for at in (.009,.021,.028,.055,.087):
            v.sumat(y,round(at*R),v.strike(v.U(501,1094),.19,.19),.28*exp(-at/.047),v.U(-.42,.42))
        return crisp(y)
    if k=='canvasbag':
        return crisp(v.mix((dry('v0742'),1,0),(v.rustle(.191),.61,.003),
                           (dry('v0740'),.48,.018),(v.thump(138,.14,1.55),.48,.006)))
    if k=='hen':
        t=v.time(.143)
        f=v.line(t,(0,490),(.027,677),(.059,498),(.115,315))
        w=v.phase(f+v.air(t,20,95)*18)
        a=(sin(w+.46*sin(w*2.11))+.58*sin(w*2.01)+.38*v.air(t,560,2800))*v.fade(t,.009,.051)
        return crisp(a*exp(-t/.064))
    if k=='spin':
        y=dry('v0786')
        u=np.linspace(0,1,c.n)
        z=np.interp((1-(1-u)**1.37)*(len(y)-1),np.arange(len(y)),y)
        return crisp(z*np.interp(u,[0,.23,.76,1],[.22,.67,.51,0]))
    if k=='car':
        # First the corner, then pressure across the entire lens. Keep
        # the wheels rolling at the pitch of the brakes' entry in G.
        t=v.time(c.n/R)
        b=t/v.B
        p=v.line(b,(0,.92),(.2,.64),(.9,.52),(c.length,.41))
        body=.52*v.air(t,74,419)+.34*sin(v.phase(206-11*b))
        nose=v.air(t,474,3510)*(.12+.39*exp(-((b-.19)/.14)**2))
        y=v.pan(body+nose,p)
        # The wall of air spreads over the glass while the motor stays
        # on the right, in the same position as the beginning of G.
        for side in (-1,1):
            y+=v.pan(.16*v.air(t,297,1680)*np.clip(b/.2,0,1),side*.81)
        y*=env(y,[(0,.35),(.2,1),(.43,.88),(.9,.8),(c.length,.19)])
        return crisp(y*v.fade(t,.018,.098)[:,None])
    if k=='incoming':
        t=v.time(c.n/R); b=t/v.B
        speed=np.clip(1-b/c.length,0,1)
        w=v.phase(69+127*speed**1.22)
        roll=.43*sin(w)+.19*sin(2.4*w)+v.air(t,74,419)*.44
        squeal=sin(v.phase(1020+197*speed+11*v.air(t,6,32)))
        brakes=.16*v.air(t,510,3410)+.102*squeal*sin(pi*speed)**2
        z=v.pan((roll+brakes)*v.fade(t,.052,.16)*(.46+speed),.52-1.1*(1-speed))
        for u in (.07,.153,.38,.519,.86):
            jolt=v.mix((v.thump(98,.11,1.3),1,0),(v.plate(392,.09,.017,'block'),.61,.001))
            v.sumat(z,round(c.n*u),jolt,.58-.28*u,.5-u)
        return crisp(z)
    if k.startswith('relay.'):
        return crisp(v.strike((681,624,558,369,610)[int(k[-1])],.19,.48))
    if k=='ambient':
        t=v.time(c.n/R)
        shape=v.fade(t,.22 if c.section=='A1' else .038,.27 if c.section=='A2' else .6)
        if c.section=='A2':
            phase=v.line((c.beat+t/v.B)*14,(192,0),(220,1),(250,2),(280,3))
            shape*=.52+.48*sin(.5*pi*phase)**2
        return crisp(v.wind(c.n/R,160,3840,'bed',-.3)*shape[:,None])
    if k=='wave':
        # 52 tiles, a single chasing light. The race steps are separate.
        y=v.bus(c.n)
        for j in range(52):
            t=(1-(1-j/51.6)**(1/1.7))
            x=dry(f'v{823+round(j*41/51):04d}')
            v.sumat(y,round(t*c.n),x,.45+.55*t,.59*sin(2*pi*j/52))
        return crisp(y)
    return trim(dry(k),c.n)

def focus(y,i,depth,hold=.054,release=.102):
    start=i-672
    t=np.arange(start-i,round(R*(hold+release)))/R
    shape=np.interp(t,[-.014,0,hold,hold+release],[0,1,1,0])
    y[start:start+len(t)]*=amp(-depth*sin(pi/2*shape)**2)[:,None]

def reveal(track,i,probe,limit=9):
    # Duck only the paper's presence band and only if it is masked.
    # Keep the bass line continuous under a crossing card or photograph.
    start=i-1152
    t=np.arange(-1152,8160)/R
    clip=track[start:start+len(t)]
    if not np.any(clip):return
    mid=v.sig.butter(2,[810,7800],fs=R,btype='band',output='sos')
    band=v.sig.sosfiltfilt(mid,clip,axis=0)
    level=lambda x:v.db(v.rms(x))
    overlap=level(band[1152:4032])-level(v.sig.sosfiltfilt(mid,probe[:2880],axis=0))
    cut=np.clip(overlap+3.,0,limit)
    if cut:
        u=np.interp(t,[-.024,0,.055,.17],[0,1,1,0])
        # A zero-phase EQ must not pre-ring into a printed silent hold.
        u[~np.any(clip,axis=1)]=0
        clip-=band*((1-amp(-cut))*sin(pi/2*u)**2)[:,None]

def render(cues,beds):
    y={k:v.bus(PRINT) for k in ('room','water','dry')}
    marks=[]
    for c in cues:
        if c.lane not in (*y,'card','run'): continue
        action=c.key.split('.')[0]
        targets=[]
        if c.lane=='run':
            x=shoe(c)
            lane='room'
            targets=[0]
            if c.beat<31:
                reveal(beds['music'],c.i,v.pan(x[:2880],c.pan)*amp(c.gain),8)
        elif c.lane=='card':
            x=card(c)
            lane='room'
            contact={'up':c.n or P,'cut':P,'down':c.n or round(.75*P),'snap':0,'flick':0}[action]
            targets=[contact]
            if action=='up' or action=='down' and c.section in ('C','D','F','I'): targets.insert(0,0)
            if action=='cut':
                j=round(.12*P)
                focus(beds['music'],c.i+j,1.75,.081,.087)
                reveal(beds['music'],c.i+j,v.pan(x[j:j+2880],c.pan)*amp(c.gain))
            for t in targets:
                depth={'flick':1.8,'snap':2.1,'up':1.75,'down':1.35,'cut':.7}[action]
                # The runner already clears the midrange at most hinges.
                focus(beds['music'],c.i+t,depth*(.45 if c.section=='F' else 1))
                if action not in ('down','cut'):
                    ref=v.pan(x[t:t+2880],c.pan)*amp(c.gain)
                    reveal(beds['music'],c.i+t,ref,3 if c.section=='F' else 9)
                    if c.section=='D':reveal(beds['field'],c.i+t,ref,5)
        else:
            lane=c.lane
            x=custom(c)
            punch={'tap':3.8,'ring':3.1,'spines':2.4,'canvasbag':2.1,
                   'v0741':1.75,'v0751':2.1,'wrapper':2.2,'bite':2.2,'v0908':2.7,'settle':2.3,
                   'v0783':3.6,'brass.0':2.7,'wetdie.0':2.1,'wetdie.1':2.1}
            if c.key in punch:focus(beds['music'],c.i,punch[c.key])
            if picture.required(c.section,c.key) or c.key in punch or action in ('float','sniff','pop','digits','gold','cloth','corner',
                                            'lightbox','landing','rock','pair','toe','sole','pack','latch',
                                            'nod','hem','snap','mouth','bead',
                                            'tyre','grip','unseat','base','heap','cavity','drop',
                                            'die_rest','relay','v0749','v0750','wobble') or c.key in (
                    'v0734','v0730','heave','fold','gel','v0919','v0922','v0935','v0773','v0774','v0775',
                    'reseat','lid','drift','stand'):
                targets=[0]
            if c.key=='float.0':targets.append(8*F)
        v.sumat(y[lane],c.i,x,amp(c.gain),c.pan)
        for t in targets:
            # The second pitch resolves the PA chime's cycle ambiguity.
            span=len(x) if c.key=='chime' else 5*F
            probe=v.pan(x[t:t+span],c.pan)
            marks.append((c,t,probe))
    z=fold(finish(y))
    automate(cues,{'sfx':z})
    return z,marks

def finish(y):
    """Apply the same acoustic returns and nonlinear bus to a take or a punch-in."""
    seed('rooms')
    v.space(y['room'],.21,.096,276,7710)
    v.space(y['water'],.47,.136,215,7000)
    z=y['dry']+y['room']+y['water']
    z=v.filt(np.tanh(v.filt(z,[31,16600])*1.19),14,'high').astype('f')*.93
    return z
