"""Drops that fly with the ride (take H). Every drop has its own place in the world, its own small speed and its own fall, on the clock of
the bay; the camera passes them. So nothing is painted on the picture: in the turn they stream by sideways, over the crest, where that clock runs
at a quarter, they hang and roll past the lens, and in the dive the open shutter draws them out into fine streaks."""
import math
import bpy
import numpy as np
from fx import jet
from kit import link

def ball(n, k):
    """closed latitudes with shared poles -> directions, triangles"""
    az = np.arange(n) * math.tau / n; lat = np.arange(1, k) * math.pi / k
    P = np.vstack(([0, 0, 1], np.stack((np.outer(np.sin(lat), np.cos(az)), np.outer(np.sin(lat), np.sin(az)), np.cos(lat)[:, None] + np.zeros((k - 1, n))), -1).reshape(-1, 3), [0, 0, -1]))
    r = 1 + np.arange((k - 1) * n).reshape(-1, n); q = np.roll(r, -1, axis=1); a, b = r[:-1], q[:-1]; o = np.zeros(n, int)
    return P, np.vstack((np.column_stack((o, r[0], q[0])), np.stack((a, a + n, b), -1).reshape(-1, 3), np.stack((b, a + n, b + n), -1).reshape(-1, 3), np.column_stack((r[-1], o + len(P) - 1, q[-1]))))

def step(a, b, x): x = np.clip((x - a) / (b - a), 0., 1.); return x * x * (3. - 2. * x)

class Drops:
    def __init__(s, name, eye, clock, t0, t1, n, size, depth, seed, form, water, crowd):
        """n drops met between the beats t0 and t1; size = smallest, largest radius; depth = nearest, farthest from the lens when they are met; crowd(t) = how many"""
        from ride import direction
        q = np.random.default_rng(seed); T = np.linspace(t0, t1, 400); w = np.array([crowd(t) for t in T]); w = np.cumsum(w) / w.sum(); t = np.interp((np.arange(n) + q.random(n)) / n, w, T)
        P, V = np.empty((n, 3)), np.empty((n, 3)); d = depth[0] * (depth[1] / depth[0]) ** q.random(n)
        for i, x in enumerate(t):
            p, h, e, b, lens = eye(x); f = np.array(direction(h, e)); r = np.cross(f, (0, 0, 1.)); r /= max(1e-6, np.linalg.norm(r)); u = np.cross(r, f); a, c = q.uniform(-1.25, 1.25, 2)
            P[i] = np.array(p) + d[i] * (f + r * a * 10.125 / lens + u * c * 18. / lens); V[i] = (np.array(eye(x + .05)[0]) - np.array(eye(x - .05)[0])) / max(.05, clock(x + .05) - clock(x - .05))
        speed = np.linalg.norm(V, axis=1, keepdims=True); V *= np.minimum(.5, .16 / np.maximum(speed, 1e-6)); s.V = V + q.normal(0, .045, (n, 3)) + [0, 0, .03]; s.P = P; s.at = np.array([clock(x) for x in t])
        s.r = size[0] + (size[1] - size[0]) * q.random(n) ** 3.2; s.phase = q.random((3, n)) * math.tau; s.beat = q.uniform(2.2, 4.4, n) * (size[0] + .5 * (size[1] - size[0])) / (s.r + .3 * size[1]); s.eye, s.clock = eye, clock; s.t0, s.t1 = t0, t1
        s.dirs, tri = ball(*form); F = (tri[None] + np.arange(n)[:, None, None] * len(s.dirs)).reshape(-1, 3); s.me = jet.mesh(name, np.zeros((n * len(s.dirs), 3)), F, water); s.o = bpy.data.objects[name]
        z = q.normal(size=(n, 3)); s.axis = z / np.linalg.norm(z, axis=1, keepdims=True); s.shape = q.uniform(.10, .27, n)
    def live(s, t):
        s.o.hide_render = not s.t0 - 1.2 < t < s.t1 + .4
        if s.o.hide_render: return
        a = s.clock(t) - s.at; p = s.P + s.V * a[:, None]; p[:, 2] -= .055 * a * a; near = np.linalg.norm(p - np.array(s.eye(t)[0]), axis=1)
        r = s.r * step(-1.15, -.75, a) * (1. - step(.75, 1.15, a)) * step(.045, .10, near)      # never a wall of water before the lens
        # a drop that has just torn off swings between a loaf and an egg
        k = s.shape[:, None] * np.sin(s.beat * s.clock(t) + s.phase[0])[:, None] * (1.5 * (s.axis @ s.dirs.T) ** 2 - .5) + .35 * s.shape[:, None] * np.sin(1.63 * s.beat * s.clock(t) + s.phase[1])[:, None] * (s.axis @ s.dirs.T) ** 3
        jet.write(s.me, p[:, None, :] + (r[:, None] * (1. + k))[:, :, None] * s.dirs)

def along(S, eye, clock, t0, t1, frame):
    water = jet._spray_glass(*frame); crest = lambda t: math.exp(-((t - 7.7) / 1.3) ** 2)
    sets = [Drops('Spray of the flight', eye, clock, t0, t1, 900, (.0008, .0038), (.20, 1.6), 88, (10, 6), water, lambda t: .75 + .6 * crest(t)),
            Drops('Drops at the crest', eye, clock, 6., 10., 110, (.0032, .0150), (.22, 1.15), 1107, (28, 18), water, lambda t: .25 + crest(t))]
    # in the two fast stretches a little more of it, brighter and nearer: the open shutter turns these into the fine lines of the speed
    bright = jet.liquid('Flying water', .80, .04, .62, .08); fast = lambda t: .55 * math.exp(-((t - 4.7) / .8) ** 2) + math.exp(-((t - 11.2) / .75) ** 2)
    sets.append(Drops('Streaks', eye, clock, 3.3, t1, 330, (.0006, .0021), (.13, .75), 311, (8, 5), bright, fast))
    S.live(lambda t: [d.live(t) for d in sets])
