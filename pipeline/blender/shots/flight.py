"""The path of the ride: out of the Merlion's mouth backwards, up into a banked turn, a crest in slow motion, the fall
through the flower and the water, round the Jewel and out of its door. H and the beginning of I read the same curves.

One clock for everything: u = beats after the splice H | I (H runs from u = -LAST to 0).   Plain numpy, no Blender: it can be
evaluated and measured anywhere.   python shots/flight.py [out.csv]   prints speed, turning and height of every 60 fps picture.

Every column is a curve of least jerk: near its knots, with place, speed AND acceleration without a corner anywhere."""
import math
import numpy as np

LAST = 14                    # beats of take H (10 at first; the turn and the crest got one bar more)
M = .56 / 65                 # board units per metre of the Jewel
EYE = (2.22, -2.34, .522)    # inner lip of the white flower
THROAT, ROOF = 76., 40.      # height of that lip above the garden, and of the spillway
YAW = 66.                    # north in the garden, measured from board north
AZ = 8.                      # compass of the jet
MOUTH = np.array([.4080891, -2.8503225, 3.1183064])
AXIS = np.array([math.cos(math.radians(AZ)), math.sin(math.radians(AZ)), 0.])
RIGHT = np.array([AXIS[1], -AXIS[0], 0.])
BELOW = np.array([EYE[0], EYE[1], EYE[2] - THROAT * M])
RATE = 56                    # samples per beat: four per 30 fps frame, so every 60 fps picture and the ends of its shutter lie on one

def least_jerk(grid, knots, tau, pins=()):
    """knots = (u, value[, weight]); pins = (from, to, function): there the curve IS the function. tau = beats it may round a knot"""
    n = len(grid); d = grid[1] - grid[0]; A = np.zeros((n, n)); b = np.zeros(n)
    for k in knots:
        w = k[2] if len(k) > 2 else 1.; x = (k[0] - grid[0]) / d; i = min(max(int(x), 0), n - 2); f = x - i
        for p, q in ((i, 1 - f), (i + 1, f)):
            b[p] += w * q * k[1]
            for r, s in ((i, 1 - f), (i + 1, f)): A[p, r] += w * q * s
    lam = tau ** 6 / .4 / d ** 5; c = np.array([-1., 3., -3., 1.])
    for i in range(n - 3): A[i:i + 4, i:i + 4] += lam * np.outer(c, c)
    for a, e, fn in pins:
        for i in np.flatnonzero((grid >= a - 1e-9) & (grid <= e + 1e-9)): A[i, i] += 1e9 * lam; b[i] += 1e9 * lam * fn(grid[i])
    return np.linalg.solve(A, b)

def smooth(x):
    x = np.clip(x, 0., 1.); return x * x * x * (10. + x * (6. * x - 15.))

class Curves:
    """samples on the grid; between them the cubic through four of them"""
    def __init__(s, grid, columns): s.g0, s.n, s.data = grid[0], len(grid), np.stack(columns, 1)
    def __call__(s, u):
        x = min(max((u - s.g0) * RATE, 1.), s.n - 2.00001); i = int(x); f = x - i; a, b, c, d = s.data[i - 1:i + 3]
        return b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))

# ---------- the fall: height above the flower's lip
LIP = -1.25                  # the lens passes the lip (H 12.75)
SINK = 27.2 * M              # board units per beat in the well: 27 m
PACE = 1.9                   # of what is left, per beat: the picture opens at an even rate all the way down to the lip
FULL, TOP = -1.56, 3.60      # the fall has its full pace; height of the crest. When the nose goes over follows from the two
def plunge(grid):
    a, b = -7., FULL - .4
    for _ in range(26): tip = (a + b) / 2; D = _plunge(grid, tip); a, b = (tip, b) if D[0] > TOP else (a, tip)
    return D
def _plunge(grid, TIP):
    """dD/du = -PACE S(u) (D + c), and in the well a steady sink. Solved backwards and forwards from the lip"""
    c = SINK / PACE; soft = .02; S = lambda u: float(smooth((u - TIP) / (FULL - TIP)))
    def rate(u, D):
        x = D / soft; p = soft * (math.log1p(math.exp(-abs(x))) + max(x, 0.)) if abs(x) < 50 else max(D, 0.)
        return -PACE * S(u) * (p + c)
    out = np.empty(len(grid)); d = grid[1] - grid[0]; k = int(np.argmin(abs(grid - LIP)))
    for way in (1, -1):
        D, i = 0., k
        while 0 <= i < len(grid):
            out[i] = D; u, h = grid[i], way * d
            a = rate(u, D); b = rate(u + h / 2, D + h / 2 * a); e = rate(u + h / 2, D + h / 2 * b); f = rate(u + h, D + h * e)
            D += h / 6 * (a + 2 * b + 2 * e + f); i += way
    return out

# ---------- the knots. H counts its own beats t = u + LAST, I counts u.   (beat, value)
H = lambda *k: [(t - LAST, *v) for t, *v in k]
ALONG = H((0., -.90), (.5, -.715), (.9, -.411), (1.16, -.149), (1.3, 0., 4), (1.54, .245), (1.9, .565), (2.38, .92), (2.85, 1.18), (3.3, 1.34), (3.8, 1.44), (4.5, 1.505), (5.5, 1.55),
          (6.5, 1.585), (7.5, 1.612), (8.5, 1.642), (9.5, 1.69), (10.3, 1.755), (11., 1.82), (11.6, 1.855))
ASIDE = H((.6, 0.), (1.3, 0., 4), (1.9, -.03), (2.4, -.07), (2.85, -.08), (3.3, -.02), (3.9, .16), (4.5, .30), (5.1, .30), (5.8, .16), (6.6, -.02), (7.5, -.12), (8.5, -.17), (9.5, -.21), (10.3, -.235))
RISE = H((.6, 0.), (1.3, 0., 4), (1.54, .025, 3), (1.9, .119), (2.38, .24), (2.85, .345), (3.3, .47), (3.8, .63), (4.3, .68), (4.8, .60), (5.3, .545), (5.8, .62), (6.4, .80), (7., .925), (7.7, .985), (8.4, 1.002), (9., 1.004))
HEAD = H((1.3, -172.), (1.9, -169.), (2.4, -166.), (2.85, -163.), (3.2, -158.), (3.7, -143.), (4.2, -118.), (4.7, -88.), (5.2, -59.), (5.7, -34.), (6.2, -16.), (6.7, -5.), (7.2, .5), (8., 3.), (9., 3.), (10., 0.),
         (11., -5.), (12., -9.), (12.75, -12.)) + [(0., -21.), (.29, -30.), (.65, -48.), (1., -73.), (1.32, -100.), (1.67, -130.), (2.04, -159.), (2.4, -182.), (2.76, -198.)]
NOD = H((1.3, 0.), (1.9, 2.), (2.4, -4.), (2.85, -10.), (3.3, -12.), (3.8, -6.), (4.3, -3.), (4.8, -9.), (5.3, -17.), (5.8, -21.), (6.4, -26.), (7.2, -36.), (8., -42.), (8.8, -47.), (9.6, -55.), (10.3, -67.),
        (11., -80.), (11.6, -88.)) + [(-.1, -88.), (.29, -79.), (.65, -62.), (1., -39.), (1.32, -15.), (1.67, 3.), (2.04, 9.), (2.4, 7.), (2.76, 3.8)]
BANK = H((1.3, 0.), (2.4, 1.), (3.2, 3.), (3.8, 11.), (4.4, 17.), (5., 17.), (5.6, 12.), (6.2, 5.), (6.8, 0.), (7.4, -2.), (8.2, -1.), (9., 0.), (10., 0.), (11., 0.), (12., 0.), (12.75, -2.), (13.15, -5.), (13.55, -7.)) \
     + [(0., -5.), (.29, -5.), (.65, -10.), (1., -20.), (1.32, -26.), (1.67, -24.), (2.04, -16.), (2.4, -7.), (2.76, -1.)]
LENS = H((0., 17.), (.5, 17.), (.9, 16.), (1.3, 15.), (1.9, 16.), (2.4, 17.5), (2.85, 18.3), (3.5, 18.), (4.5, 17.), (5.5, 17.), (6.5, 18.), (7.5, 19.), (8.5, 19.), (9.5, 18.), (10.5, 17.5), (11.5, 18.), (12.3, 18.5),
         (12.75, 18.5), (13.2, 18.)) + [(0., 17.5), (.4, 17.), (.8, 16.5), (1.2, 16.2), (1.6, 16.3), (2., 17.), (2.4, 18.5), (2.76, 19.7)]
RADIUS = [(-.45, .1), (0., 1.45), (.29, 5.2), (.65, 8.65), (1., 9.9), (1.32, 11.), (1.67, 12.5), (2.04, 15.8), (2.4, 21.8), (2.76, 29.6)]
DEEP = [(0., 42.), (.29, 33.4), (.65, 22.1), (1., 12.6), (1.32, 7.7), (1.67, 8.5), (2.04, 12.2), (2.4, 15.3), (2.76, 17.8)]
DOOR = 3.                    # from here on (I) the path is the one of before: the glass, the board

def build(door):
    """door(u) -> radius, angle, height (m), pitch, bank, lens: the rail of I as it was, which takes over at DOOR"""
    g = np.arange(round((-LAST - .5) * RATE), round((DOOR + .4) * RATE) + 1) / RATE; old = lambda k, add=0.: (DOOR, 9., lambda u: float(door(u)[k]) + add)
    hold = lambda b, v: (-99., b - LAST, lambda u: v); D = plunge(g); at = lambda q: (lambda u: float(np.interp(u, g, q)))
    side0 = float((np.array(EYE) - MOUTH) @ RIGHT); far0 = float((np.array(EYE) - MOUTH) @ AXIS); drop = EYE[2] - MOUTH[2]
    s = least_jerk(g, ALONG, .13, [(-1.95, 9., lambda u: far0)]); y = least_jerk(g, ASIDE, .22, [hold(.7, 0.), (-1.95, 9., lambda u: side0)])
    h = least_jerk(g, RISE, .17, [hold(.8, 0.), (-4.7, 9., lambda u: at(D)(u) + drop)])
    head = least_jerk(g, HEAD, .24, [hold(1.1, -172.), old(1, YAW - 180)]); nod = least_jerk(g, NOD, .22, [hold(1.1, 0.), (-1.9, -.62, lambda u: -90.), old(3)])
    bank = least_jerk(g, BANK, .22, [hold(1.2, 0.), old(4)]); lens = np.exp(least_jerk(g, [(k[0], math.log(k[1])) for k in LENS], .17, [(DOOR, 9., lambda u: math.log(door(u)[5]))]))
    r = least_jerk(g, RADIUS, .16, [(-99., -.62, lambda u: 0.), old(0)]); z = least_jerk(g, DEEP, .16, [(-99., -.5, lambda u: THROAT + at(D)(u) / M), old(2)])
    force = np.clip(least_jerk(g, FORCE, .22, [(-99., -LAST + .2, lambda u: .3), (DOOR - .05, 9., lambda u: 0.)]), 0., 1.)
    top = MOUTH[2] + h; low = BELOW[2] + M * z; phi = np.radians(head + 180)
    P = MOUTH[:2] + s[:, None] * AXIS[:2] + y[:, None] * RIGHT[:2] + (M * r)[:, None] * np.stack((np.cos(phi), np.sin(phi)), 1)
    return Curves(g, [P[:, 0], P[:, 1], np.where(g < -1., top, low), head, nod, bank, lens, s, y, h, force, _clock(g)])

# ---------- how hard it pulls: 0 at rest, 1 in the fall. It drives the shake and the shutter
FORCE = H((0., .3), (.6, .55), (1.3, .95), (1.9, .55), (2.5, .30), (3.2, .35), (4., .70), (4.8, .85), (5.6, .60), (6.4, .26), (7.2, .07), (8., .02), (9., .03), (9.8, .18), (10.6, .50), (11.4, .85), (12.2, 1.), (13., .85)) \
      + [(-.4, .85), (.2, .9), (.7, .75), (1.2, .7), (1.7, .5), (2.2, .25), (2.7, .07)]
def _clock(g):
    """the time of the bay (water, drops, wings): it runs with ours, at a quarter of our pace over the crest, and with ours again"""
    t = g + LAST; pace = 1 - .76 * smooth((t - 5.5) / 1.7) * (1 - smooth((t - 9.) / 1.7)); return t[0] + np.concatenate(([0.], np.cumsum((pace[1:] + pace[:-1]) / 2) / RATE))
# a few slow, smooth octaves (cycles per beat; the car's own weight, no jitter): side, nod, roll
WAVES = [((.61, 1.), (1.27, .55), (2.13, .26), (3.4, .10)), ((.73, 1.), (1.41, .5), (2.37, .24), (3.1, .10)), ((.47, 1.), (1.03, .5), (1.9, .2))]
SHAKE = .17, .20, .26        # degrees at full force, first octave
def shake(u, force): return [a * force * sum(k * math.sin(math.tau * (f * u + .37 * j + .61 * i)) for i, (f, k) in enumerate(w)) for j, (a, w) in enumerate(zip(SHAKE, WAVES))]

class Ride:
    """what the takes ask for"""
    def __init__(s, door): s.c = build(door)
    def pose(s, u):
        """place in the bay (board units; the Jewel stands under the museum there), compass, nod, bank, lens"""
        q = s.c(u); a, n, b = shake(u, q[10]); return (q[0], q[1], q[2]), q[3] + a, q[4] + n, q[5] + b, q[6]
    def rail(s, t): return s.c(t - LAST)[[7, 8, 9]]      # H: along the jet, beside it, above it
    def clock(s, t): return float(s.c(t - LAST)[11])      # H: the time of the bay at beat t
    def shutter(s, u): return (180. + 90. * float(s.c(u)[10])) / 720. if u < DOOR - .3 else .25 + .06 * float(smooth((u - DOOR + .3) / .3))      # in 30 fps frames: 180-270 degrees of a 60 fps picture; past the door the .31 of the old frames

if __name__ == '__main__':      # one row per picture of the 60 fps film, from the mouth to the board
    import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ride; R = ride.RIDE
    n = lambda u: np.array([*R.pose(u)[0], *R.pose(u)[1:]]); d = 1 / 28; out = ['picture,take,beat,x,y,z,height_over_flower,compass,nod,bank,lens,path_units_per_s,turn_deg_per_s,shutter_deg_of_60fps,world_clock_pace']
    def look(q): a, e = math.radians(q[3]), math.radians(q[4]); return np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    for i in range(0, round((LAST + 3.2) * 28)):
        u = i * d - LAST; p, q, r = n(u - d), n(u), n(u + d); v = np.linalg.norm(r[:3] - p[:3]) * 30; w = math.degrees(math.acos(min(1., look(p) @ look(r)))) * 30; c = R.clock
        pace = (c(u + LAST + d) - c(u + LAST - d)) / 2 / d if u < 0 else 1.; out.append(f"{i},{'H' if u < -1e-9 else 'I'},{u + LAST if u < -1e-9 else abs(u):.3f}," + ','.join(f'{x:.4f}' for x in q[:3]) + f',{q[2] - EYE[2]:.4f},' + ','.join(f'{x:.2f}' for x in q[3:]) + f',{v:.4f},{w:.1f},{R.shutter(u) * 720:.0f},{pace:.2f}')
    if len(sys.argv) > 1: open(sys.argv[1], 'w').write('\n'.join(out) + '\n')
    else: print('\n'.join(out))
