"""Only the holes in the approved print, plus the two camera moves and impact.

All time ranges here are absolute seconds, including the unobtrusive overlaps
on both sides. No full-length bed and no threshold-operated noise gate.
"""
from session import R, np, v, amp, pos, seed, raw, textures
import foley


def unit(x):
    return x / v.rms(x)


def excerpt(num, offset, n, band, speed=1.):
    # Include a filter handle before each cut so the recording is settled.
    src = raw(num)[0]
    i = round(offset*R)
    idx = i + np.arange(-2400, n)*speed
    assert idx[0] >= 0 and idx[-1] < len(src)
    crop = np.column_stack([np.interp(idx, np.arange(len(ch)), ch) for ch in src.T])
    x = v.filt(crop, band, order=3)
    if np.array_equal(x[:,0],x[:,1]):
        # Several phone files are dual mono. Small, unequal early returns
        # from the same take keep them centred when folded to one channel.
        signal = x[:,0].copy()
        for ear, taps in enumerate([[(617,.18),(1282,-.12),(1968,.08)],
                                    [(773,.17),(1067,-.13),(2188,.08)]]):
            for lag, gain in taps:
                x[lag:,ear] += gain*signal[:-lag]
    return unit(x[2400:])


def ramp(t, duration):
    return np.sin(np.pi/2*np.clip(t/duration, 0, 1))**2


# Short local bridges in the field track. Two sources with independent
# offsets form the street outside the flats and the air on the platform.
# The gain is the middle level before the raised-cosine handles.
# in, out, fade in/out, dBFS, source, source offset, filter, speed
BEDS = [
    (25.164,25.208,.022,.006,-57,10,1.05,(210,4100),1),   # quay into C
    (45.650,46.055,.071,.073,-47.5,7,8.38,(290,8200),1),
    (46.876,47.282,.096,.066,-50,7,5.84,(290,7400),1),
    (47.350,47.395,.015,.014,-58,8,.384,(310,4800),1),
    (51.746,52.160,.063,.070,-49,8,1.84,(130,2210),1),
    (52.446,53.555,.042,.107,-48.5,8,2.54,(130,2210),1),
    (53.997,54.364,.062,.062,-49.5,8,4.091,(130,2210),1),
    # Only the sub-ms seam between the crowd and the first spoken vowel.
    (74.018,74.036,.006,.006,-58,15,9.291,(180,3600),1),
    # The earlier medal return no longer covers the handoff to the train.
    (79.320,79.410,.042,.024,-54,18,1.21,(150,2500),1),
    # The two sides of the isolated water drop, and the iris into the falls.
    (88.701,89.105,.056,.064,-53,3,.88,(170,4700),.89),
    (90.614,90.951,.087,.064,-48,13,1.10,(180,3800),.72),
    (105.298,105.571,.083,.099,-51.5,18,.84,(106,1290),.91),
    (108.212,109.405,.075,.092,-56,18,.77,(106,1290),.91),
    (109.958,110.285,.076,.048,-51,18,1.56,(106,1290),.91),
    (110.313,110.354,.015,.016,-59,18,1.914,(106,1290),.91),
    (111.228,111.383,.070,.028,-51.5,10,.171,(206,3300),.82),
    (111.678,112.355,.076,.078,-48.5,10,.540,(206,3300),.82),
]


def bridges(field):
    for a,b,attack,release,level,num,offset,band,speed in BEDS:
        clip = field[round(a*R):round(b*R)]
        t = np.arange(len(clip))/R
        y = excerpt(num,offset,len(t),band,speed)
        if num == 432 and a > 50:
            # Quiet continuous high insect band, well behind the distant air.
            chirr = excerpt(432,offset,len(t),(3400,8800))
            y = unit(y+.105*chirr)
        if num == 481 and a > 110:
            water = excerpt(508,.67+(a-111.228)*.81,len(t),(310,4900),.81)
            y = unit(.58*y+.69*water)
        clip += y*(amp(level)*ramp(t,attack)*ramp(t[-1]-t,release))[:,None]


def platform(sfx, cues):
    # Recover the *same samples* of the platform fan and 100 Hz hum
    # under the PA freeze. Complement v4's two mute curves sample for
    # sample, dip the bed within the hold and recover it under the grip.
    c = next(c for c in cues if c.key=='platform' and c.section=='88-towel')
    rest = next(c for c in cues if c.section=='88-towel' and c.key=='all')
    p = v.pan(foley.custom(c),c.pan)*amp(c.gain)
    z = v.filt(np.tanh(v.filt(p,[31,16600])*1.19),14,'high')*.93
    k = rest.i-c.i
    start, stop = k-round(.023*R), k+rest.n+round(.006*R)
    t = (np.arange(start,stop)-k)/R
    complement = ramp(t+.023,.023)*ramp(1.006-t,.006)
    dip = amp(-6.6*ramp(t+.020,.094)*ramp(1.006-t,.082))
    sfx[c.i+start:c.i+stop] += z[start:stop]*(1.04055*complement*dip)[:,None]


def impact(sfx):
    # Fit the two surviving modes of the *printed* board, including bus
    # phase. Blend before the abrupt gate. No second strike or pitch reset.
    start = pos('E',4)
    y = sfx[start:round(53.38*R)]
    t = np.arange(len(y))/R
    modes = np.column_stack([fn(2*np.pi*f*t) for f in (71,71*2.06)
                             for fn in (np.cos,np.sin)])
    ref = (t >= .143) & (t < .196)
    coeff = np.linalg.lstsq(modes[ref], y[ref], rcond=None)[0]
    age = np.maximum(0, t-.186)
    decay = np.exp(-age[:,None]/[.077,.077,.054,.054])
    direct = (modes*decay) @ coeff
    # A softer, more diffuse return survives a little longer than the wood.
    seed('v5/board-return')
    room = np.zeros_like(y)
    room[:9600] = y[:9600]*ramp(.2-t[:9600],.042)[:,None]
    wet = room.copy()
    v.space(wet,1.09,1,118,3600)
    wet = v.filt(wet-room,[118,3300])
    wet *= amp(-34)/v.rms(wet[11520:15600])
    blend = ramp(t-.184,.029)[:,None]
    y += ((direct-y)*blend + wet*ramp(t-.184,.055)[:,None])*ramp(t[-1]-t,.13)[:,None]


def water(field):
    # The same rec-13 water heard inside the throat, lower and
    # narrower in the distance. Its upper spray opens across the black.
    y = field[round(85.9*R):round(86.4*R)]
    t = np.arange(len(y))/R
    body = excerpt(508,.745,len(y),(105,1290),.59)
    top = excerpt(508,1.280,len(y),(540,4180),.82)
    close = ramp(t-.075,.395)[:,None]
    seed('v5/pipe')
    eddies = textures.bubbles(len(y)/R,82,310,1620,1.15)
    wash = body+.66*close*top+.22*unit(eddies)*(.45+.55*close)
    mid = wash.mean(axis=1,keepdims=True)
    wash = mid + (wash-mid)*(.25+.71*close)
    gain = amp(np.interp(t,[0,.11,.255,.36,.436,.5],[-55,-48,-39,-33,-26,-25]))
    y += wash*(gain*ramp(t,.097)*ramp(t[-1]-t,.059))[:,None]


def pull(sfx):
    # Pull out of the small body of water into the broader air over the
    # tabletop. No pitched whistle. Hand over to the original lid at 114.30.
    y = sfx[round(113.7*R):round(114.36*R)]
    t = np.arange(len(y))/R
    air = excerpt(359,.52,len(y),(222,2050),.87)
    edge = excerpt(508,.78,len(y),(1260,5650),.66)
    u = ramp(t,.55)[:,None]
    body = air + (.4-.30*u)*edge
    mid = body.mean(axis=1,keepdims=True)
    wide = mid + (.23+.94*u)*(body-mid)
    gain = amp(np.interp(t,[0,.15,.298,.445,.565,.66],[-52,-42,-36.5,-39,-44,-49]))
    y += unit(wide)*(gain*ramp(t,.116)*ramp(t[-1]-t,.101))[:,None]


def apply(tracks, cues):
    bridges(tracks['field'])
    platform(tracks['sfx'],cues)
    impact(tracks['sfx'])
    water(tracks['field'])
    pull(tracks['sfx'])
