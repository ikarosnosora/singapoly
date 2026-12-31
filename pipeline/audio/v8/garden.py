"""D, second half of the garden. All positions are integer stereo sample frames."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(1, str(Path(__file__).resolve().parent.parent/'v7'))
from clock7 import (DEST, pcm, np, sf, v, R, F, N, P, sec, at, amp, db, level,
                    rms, stereo, write, SCALE, NAMES, print24, seed, curve)
from mixclock import LENGTHS

SRC = DEST.parent/'v7c'
OUT = DEST.parent/'v8'
WORK = OUT/'.work'
SHIFT = 2*P
END = N + SHIFT
CUT = sec(47.80)
CARD = at('D',14.5)
BACK = CARD + SHIFT
MUSIC = at('D',15) + SHIFT
SIZE = SHIFT
assert END == 260*P == 7280*F == 5824000
assert SHIFT == 44800 and CARD-CUT == 2*F and BACK == 2340800
TAKES = dict(LENGTHS, D=22)


def taper(t, a, b):
    return np.sin(np.clip((t-a)/(b-a),0,1)*np.pi/2)**2


def raw(num):
    # Use local phone recordings only, no decoding or cache writes.
    x,rate = sf.read(SRC.parent/'src'/f'rec-{num:02d}.wav')
    assert rate == R and x.shape[1] == 2
    return x


def ambience():
    # Continue the same 0432 insect band in phase. The initial printed
    # field also contains some of 0405. Let it recede under the shoe tail.
    t = np.arange(SIZE)/R
    xs = raw(8)[sec(.45):]
    insects = v.filt(xs,[1400,11000],order=3)
    insects = stereo(.68*insects + .32*insects.mean(1,keepdims=True),-.2)
    k = CUT-at('D',13.61)
    insects = insects[k:k+SIZE]*4.23
    xs = raw(6)
    wet = v.filt(xs,[79,15000])
    k = sec(2) + CUT-at('D',13.9)
    room = v.filt(raw(7)[sec(7.9):],[186,4700],order=3)
    room = rms(room[sec(.09):sec(.09)+SIZE],-47.8)
    early = wet[k:k+SIZE]*(.92 + 4.1*t[:,None])
    air = insects*amp(-12*taper(t,.007,.170))[:,None]
    air += room*taper(t,.005,.090)[:,None]
    air += early*(1-taper(t,.002,.129))[:,None]
    air *= (1-taper(t,.655,.895))[:,None]
    # Start the *next* rain wave earlier in the very same recording.
    # At the end of the pause it catches up to its original sample.
    sheet = wet[k-SHIFT:k-SHIFT+SIZE]
    rise = curve(t,(0,-48),(.245,-36),(.394,-26),(.550,-17),(.711,-10),
                 (.825,-6),(.903,-2.3),(t[-1],-.65))
    air += sheet*(taper(t,.24,.42)*amp(rise))[:,None]
    return air


def leaf(f, strength, pan, decay):
    # A bead meeting a broad leaf: fast wet contact, a much duller flex
    # of the leaf, then an uneven scatter. No continuous ringing pitch.
    u = v.time(.116)
    body = v.puff(u,315,1140,.0077*decay,.00054)
    spray = v.puff(u,1570,10100,.0039*decay,.00025)
    water = np.sin(v.bend(u,f,.66,.004))*np.exp(-u/(.007*decay))*v.fade(u,.00039,.004)
    flick = v.puff(u,1190,6350,.010*decay,.0013)
    y = stereo(.71*body+.60*spray+.68*water, pan)
    v.sumat(y,sec(v.U(.0041,.0093)),flick,.23,pan*.8)
    q = np.sin(v.bend(u,f*1.73,.73,.0045))*np.exp(-u/(.004*decay))*v.fade(u,.00041,.007)
    v.sumat(y,sec(.0044*decay),q,.23,pan*.55)
    v.sumat(y,sec(.014*decay),water,.12,pan*.72)
    v.space(y,.16,.18,370,6300)
    y *= v.fade(u,.00012,.038)[:,None]
    return v.norm(y)*amp(strength)


def spots():
    seed('v8/leaf')
    # Times are unswung real seconds. The first three contacts hang
    # separately, with staggered, much more distant hits between leaves.
    droplets = [
        (48.050, 1450, -20.7, -.32, 1.01),
        (48.241, 2110, -24.8,  .42, .82),
        (48.359, 1230, -21.7,  .12, 1.04),
        (48.391, 2730, -29.0, -.61, .75),
        (48.473, 1870, -23.0, -.38, .88),
        (48.525, 1330, -20.7,  .55, 1.06),
        (48.616, 2320, -22.4, -.68, .73),
    ]
    y = np.zeros((SIZE,2))
    events = []
    for n,(s,*args) in enumerate(droplets,1):
        a = sec(s)
        z = leaf(*args)
        v.sumat(y,a-CUT,z)
        events.append((f'叶面雨滴 {n}',a,z))
    for t in np.sort(.346-.346*v.gen.random(24)**.57):
        s = 48.755-t
        z = leaf(v.U(960,3520),v.U(-34,-25)-t*14,v.U(-.89,.89),v.U(.52,.91))
        v.sumat(y,sec(s)-CUT,z)
    return y,events


def attach(name, x, left, right):
    # The handles sit inside the inserted two beats. Both joins retain
    # the source samples and derivatives, including the 2-frame card lead.
    a = np.arange(SIZE)/R
    l = 1-taper(a,.001,left)
    r = 1-taper(a[::-1],.001,right)
    left_in = pcm(name,CUT,CUT+sec(left),SRC)
    right_in = pcm(name,CUT-sec(right),CUT,SRC)
    y = x*(1-l-r)[:,None]
    y[:len(left_in)] += left_in*l[:len(left_in),None]
    y[-len(right_in):] += right_in*r[-len(right_in):,None]
    return y


def inserts():
    drops,events = spots()
    return {'sfx':attach('sfx',drops,.031,.014),
            'field':attach('field',ambience(),.019,.148)},events
