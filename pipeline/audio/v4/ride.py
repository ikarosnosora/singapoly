"""H–I. Movement in the direct water, the air and the reflections is independent.
Each cue supplies its own duration, so the arc can track changes to the camera."""
from session import v, np, R, textures

def spray(t,rate,pitch,band):
    return textures.grains(13,.57,1.8,len(t)/R,(.021,.096),rate,pitch,band)

def throat(t,u):
    # The reflected water narrows as the car accelerates away from it.
    p=u**1.72
    wall=np.sin(v.phase(73+36*p+3*v.air(t,6,22)))
    breath=v.air(t,55,156)+.41*v.air(t,191,463)
    y=v.pan((breath+.77*wall)*(.19+.79*p),0)
    wet=spray(t,166,(.43,.76),(185,1740))*1.72
    wet+=textures.bubbles(len(t)/R,104,213,1260,1.5)
    y+=wet*(1-p[:,None])+.74*p[:,None]*wet.mean(axis=1,keepdims=True)
    # Ratchet teeth pass at shortening intervals. The pawl comes back
    # quietly after the hit. Keep the room and all bass inside the lip.
    for q in (.06,.301,.485,.626,.736,.823,.894,.953):
        r=v.mix((v.plate(v.U(304,325),.068,.013,'block'),1,0),
                (v.plate(v.U(1220,1320),.043,.008,'pot'),.61,.001),
                (v.puff(v.time(.043),438,5280,.004),.68,.008))
        v.sumat(y,round(len(t)*q),r,1.05+q*.42,-.23+.29*q)
    v.space(y,.143,.43,103,1190)
    y+=v.pan(v.air(t,476,1990)*.42*p**2,0)
    return y*v.fade(t,.024,.011)[:,None]

def mouth(t,u):
    # A single front edge, splitting into a left and right sheet of spray.
    pop=np.sin(v.bend(t,359,2.27,.009))*np.exp(-t/.014)*v.fade(t,.0009,.02)
    a=v.pan(2.63*pop+1.81*v.puff(t,707,7410,.013,.001),0)
    for side in (-1,1):
        sheet=v.air(t,364,1620)*(1-u)+.48*v.air(t,1620,5890)+.17*v.air(t,6150,11900)
        a+=v.pan(sheet*v.fade(t,.051,.163)*np.exp(-3.15*u)*.66,
                 side*(.1+.86*np.minimum(1,u*6))*(1-.78*u))
    a+=2.16*spray(t,285,(.79,1.49),(419,10800))*np.exp(-u[:,None]*2.33)
    a+=.67*textures.bubbles(len(t)/R,135,562,3310,.93,-1.4)*(1-u[:,None])
    for q in [.19,.37,.52,.73,.88]:
        f=v.U(580,1850)
        b=v.time(.051)
        bead=v.resonance(b,f,[(1,.71),(2,.12)],.007,.74)*v.fade(b,.0009,.009)
        v.sumat(a,round(q*len(t)),bead,.44*(1-q*.62),v.U(-.85,.85))
    return v.filt(a,254,'high',order=3)*v.fade(t,.0008,.13)[:,None]

def turn(t,u):
    # The strongest bank coincides with the view across the towers.
    sweep=np.tanh(5.8*(u-.5))
    near=(.12+.88*np.sin(np.pi*u)**1.2)*v.fade(t,.026,.097)
    air=v.air(t,122,563)+.65*v.air(t,628,2560)+.24*v.air(t,2620,8490)*near
    idx=np.cumsum(1-.255*sweep)
    jet=np.interp(idx,np.arange(len(t)),air)
    return v.pan(jet*near*(1-.23*sweep),.97*sweep)

def bead(t,u):
    bead=np.sin(v.bend(t,1330,.61,.015))*np.exp(-t/.022)
    return (bead+.41*v.puff(t,908,4140,.008))*v.fade(t,.0014,.027)

def dive(t,u):
    # Each petal passes more quickly. The high band opens with speed.
    speed=u**1.21
    r=v.air(t,105,550)+v.air(t,650,2700)*speed+.32*v.air(t,2800,9700)*speed**2
    y=v.pan(r*(.075+speed),-.3*np.cos(np.pi*u))
    for i,q in enumerate((.18,.48,.69,.84,.94)):
        d=.234*(1.1-q*.82)
        x=v.wind(d,220+i*39,2140+1100*i,way=(-1)**i)
        v.sumat(y,round(len(t)*q),x,1.9*q,.51*(-1)**i)
    y+=spray(t,195,(.72,1.64),(349,8600))*speed[:,None]**3*2.4
    return y*v.fade(t,.034,.048)[:,None]

def iris(t,u):
    # A ring closes around the lens, stereo collapsing to a pinhole.
    b=v.air(t,112,553)+v.air(t,990,6930)*(1-u)
    p=v.bend(t,69,3.6,.097)
    x=v.pan((b+.79*np.sin(p))*np.exp(-2.43*u),.83*np.sin(2*np.pi*u)*(1-u))
    return (x+1.54*spray(t,255,(.37,.93),(157,4210))*(1-u[:,None])**2)*v.fade(t,.009,.14)[:,None]

def falls(t,u):
    # Start inside the roof, after the H/I picture join. The direct column
    # swings past the camera and slows, its diffuse return fills the hall.
    angle=v.line(u,(0,-.5),(.22,-1.23),(.41,-1.08),(.69,1.16),(.83,1.41),(1,2.82))
    near=v.line(u,(0,.34),(.09,.8),(.29,1),(.46,.77),(.57,1),(.8,.61),(1,.63))
    low=v.air(t,74,475)
    sprayline=spray(t,275,(.52,1.3),(255,9280))
    surface=v.air(t,518,4800)*.34+v.air(t,4940,11400)*.14+sprayline.mean(axis=1)*3
    y=v.pan(low*.43*near,.36*np.sin(angle))
    y+=v.pan(surface*near**1.36,.91*np.sin(angle))
    y+=.5*sprayline[:,::-1]*near[:,None]
    # A handful of near eddies breaks up the relatively constant pink bed.
    drops=textures.bubbles(len(t)/R,1020,291,4150,1.36)
    y+=v.pan(drops.mean(axis=1)*near*1.41,.71*np.sin(angle))
    y*=v.fade(t,.026,.018)[:,None]
    # Distinct gallery reflections stay in the room as we orbit the jet.
    hall=y.copy()
    for delay,g,side in [(.043,.25,.63),(.078,.19,-.58),(.107,.14,.12),(.152,.11,-.39)]:
        v.sumat(hall,round(delay*R),y[:,::-1],g,side)
    v.space(hall,2.78,.73,174,6790)
    return (.62*y+.57*hall)*v.fade(t,.006,.012)[:,None]

def teeth(t,u):
    y=v.bus(len(t))
    for side in (-1,1):
        hiss=v.air(t,731,3540)+.24*v.air(t,3910,8200)
        v.sumat(y,0,hiss*v.fade(t,.012,.089),.36,side*(.34+.61*u))
    return y

def jet(t,u):
    # Large centre jet against a widening band of finer spray.
    y=spray(t,261,(.86,1.55),(415,9660))
    y+=v.pan(.27*v.air(t,401,2600)+.17*v.air(t,3300,8470),.17-.36*u)
    return y*(np.exp(-1.8*u)*v.fade(t,.028,.097))[:,None]

def facade(t,u):
    return v.pan((v.air(t,232,700)+.24*v.air(t,972,4130))*v.fade(t,.027,.127),.26+.68*u)

def watergate(t,u):
    # The rim of the violet opening passes us, then there is real spray.
    hiss=v.air(t,578,3460)+.34*v.air(t,3520,8110)
    y=v.pan(hiss*v.fade(t,.011,.085),.81*np.sin(2*np.pi*u))
    return y+1.64*spray(t,217,(.77,1.42),(326,8060))

def glide(t,u):
    return v.pan((v.air(t,186,846)+.49*v.air(t,1570,4660))*v.fade(t,.024,.28),-.62+.78*u)

def shuttle(t,u):
    drone=v.phase(338-90*u+.98*v.air(t,8,48))
    wheels=v.air(t,313,1140)*(.43+.18*np.sin(v.phase(19+4*u)))
    rail=.16*v.air(t,1230,5690)+.4*np.sin(drone)+.14*np.sin(3*drone)
    return v.pan((wheels+rail)*v.fade(t,.033,.158),.62-.95*u)

def farfan(t,u):
    fan=v.phase(115+47*u)
    return (.61*np.sin(fan)+.19*np.sin(fan*3.1)+.38*v.air(t,210,840))*v.fade(t,.026,.249)

WATER={f.__name__:f for f in (throat,mouth,teeth,jet,turn,facade,bead,dive,iris,watergate,
                               falls,glide,shuttle,farfan)}

def make(c):
    t=v.time(c.n/R)
    return WATER[c.key](t,t/(c.n/R))
