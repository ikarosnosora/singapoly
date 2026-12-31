"""North-up turn and floating title. Play the existing instruments with new
note lengths. All offsets in this file are internal to individual sounds."""
from library import F, R, v
import numpy as np
from numpy import pi, exp, sin


def play(take):
    # map.instrument.pitch.length-in-frames
    _, instrument, pitch, frames = take.split('.')
    m, d = int(pitch), int(frames)/60
    if instrument=='lead':
        return v.mix((v.tines(m,d,'toy'),.68,0,-.14),
                     (v.plate(v.hz(m),d+.11,.105,'wood',1.013),.59,.002,.18))
    if instrument=='shoe': return v.shoe(v.hz(m),d+.05)
    if instrument=='buckle': return v.buckle(v.hz(m),d+.105)
    if instrument=='bass': return v.low(m,d)
    if instrument=='reed': return v.tape(m,d,.84)
    return v.tines(m,d,instrument)


def turn():
    # A continuous quarter orbit. At closest approach the narrow rush of
    # air crosses the middle and opens into two gentler, higher streams.
    u=v.time(1)
    move=np.tanh((u-.43)*4.7)
    press=v.air(u,74,305)*(.83-.51*u)
    edge=v.air(u,410,1890)*(.26+.13*move)
    x=v.pan(press+edge,move*.77)
    for side in (-1,1):
        y=v.air(u,147,612)*.31+v.air(u,812,4120)*.09
        x+=v.pan(y,side*(.39+.56*u))
    return x*(v.fade(u,.024,.18)*v.line(u,(0,.24),(.21,.72),(.43,1),(.64,.62),(1,.18)))[:,None]


def inflatable(i, bubbles, grains):
    # The air cavity opens low, overshoots, then reaches the pitched note.
    # A deeper shell shares the impulse. Water separates after the seam snaps.
    f=v.hz((*v.HEAD,70,67,65)[i])
    u=v.time(.18)
    stretch=v.U(.55,.71)
    w=v.phase(f*(1-stretch*exp(-u/.007)+.19*exp(-u/.016)-.034*sin(94*u)*exp(-u/.057)))
    skin=sin(w+.43*sin(w*2.02)*exp(-u/.027))+.23*sin(2.02*w+.36)+.12*sin(3.15*w)
    body=sin(v.bend(u,.5*f,1.44,.013))
    voice=(skin*exp(-u/.046)+.79*body*exp(-u/.023))*v.fade(u,.0014,.016)
    snap=v.puff(u,650,4650,.005)+.37*v.puff(u,2200,10100,.003)
    drops=grains(13,.57,1.8,.237,(.012,.042),210,(.67,1.22),(630,8400))
    # The surface starts moving four exposures before the letter sits.
    # The return is a soft slap of water, with no new pitched attack.
    slap=v.puff(u,430,5270,.016,.001)+.45*v.puff(u,146,680,.032,.002)
    return v.mix((voice,1,0),(snap,.47,0),(bubbles(.153,38,513,3190,.87,-2),.33,.007),
                 (drops*(exp(-v.time(.237)/.095)[:,None]),.46,.024),
                 (slap,.29 if i==8 else .19,8/60))


def splash(key, bubbles, splatter):
    if key=='lens':
        u=v.time(.226)
        front=v.puff(u,240,1980,.037,.001)+.65*v.puff(u,860,8100,.019)
        wash=splatter(.43,255,270,4190,.87,[(0,.44),(.036,1),(.17,.63),(.43,0)],210,7500)
        return v.mix((front,.79,0),(wash,1,.004),(v.thump(126,.14,1.46),.32,.003))
    if key=='coast':
        # One new continuous piece of sea, lapping under the stationary map.
        return splatter(228/60,106,287,2670,.61,
                        [(0,.29),(.6,.46),(1.1,.38),(1.76,.71),(1.94,.42),
                         (2.29,.89),(2.53,.62),(2.92,1),(3.36,.71),(3.66,.52),(3.8,0)],185,4410)
    if key=='dropair':
        # No slide whistle. A thin stream of air dies at the ring.
        u=v.time(18/60)
        x=v.air(u,535,2020)*.62+v.air(u,220,740)
        return v.pan(x*(.24+8.8*u**2)*v.fade(u,.017,.022),.14-u)
    if key=='ring':
        u=v.time(.231)
        cavity=sin(v.bend(u,354,.41,.016))*exp(-u/.046)*v.fade(u,.001,.009)
        flex=sin(v.bend(u,158,.71,.011))*exp(-u/.061)*v.fade(u,.002,.018)
        return v.mix((v.thump(95,.153,1.66),.59,0),(v.puff(u,530,6250,.024),.81,0),
                     (cavity,1,.003),(flex,.54,.011),(bubbles(.228,59,335,2910,.96,-2),.57,.006))
    if key=='squeak':
        u=v.time(.116)
        # Short two-pressure exhalation through the duck's reed.
        f=v.line(u,(0,790),(.023,1081),(.047,1040),(.082,943),(.116,705))
        w=v.phase(f+18*sin(186*u)+7*v.air(u,38,160))
        x=sin(w+.33*sin(2.03*w))+.32*sin(2*w)+.15*v.air(u,770,3200)
        return x*(1-.39*exp(-((u-.056)/.009)**2))*v.fade(u,.009,.046)
    if key=='wake':
        # The bow wave reaches P and L, then disperses. Keep their pitch
        # below the letters' original register and leave the melody alone.
        x=v.bus(30*F)
        for offset,p,f,g in [(0,-.42,156,.87),(2,.16,131,.67),(11,.51,117,.39)]:
            u=v.time(.227)
            wobble=sin(v.bend(u,f,1.46,.019))*exp(-u/.052)*v.fade(u,.004,.022)
            y=v.mix((wobble,.58,0),(v.puff(u,330,2140,.017,.001),.42,0),
                    (bubbles(.255,35,425,2960,.84,-1),.71,.001))
            v.sumat(x,offset*F,y,g,p)
        return x
    if key=='subtitle':
        return v.mix((v.puff(v.time(.14),920,3380,.034,.005),.51,0),
                     (bubbles(.18,21,960,2960,.72,-1),.78,.006))
    raise KeyError(key)
