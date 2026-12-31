"""The one layered card of the deck: the peacock (sentosa/19). events.py calls this for a clip whose entry in cards.json has
    "holo": "assets/v2/cards/holo/sentosa-19"          the two sheets, made once by holo_cut.py. Take the key out, or run with HOLO=0, and the card is flat again as all the others

Behind the window lies the garden, printed on foil. The bird is a sheet of its own, solid ink without any foil, a few millimetres above it; its crest stands over the gold rules when it lifts its head, tail and feet stay under the frame.
Everything that moves is taken from the four corners of the picture, frame by frame: they give the place of the lens over the card. In the film the card stands almost still (about one degree while it is up), so the turn away from its usual place is taken GAIN times;
the gain is measured from the table of the take itself, a new render needs nothing."""
import os
import cv2, numpy as np
from PIL import Image
LIN = np.array([(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in np.arange(256) / 255], 'f4')
EDGE = 42 / 1176        # the green border outside the picture, in widths of the picture (blender/fx/event_press.py: 42 of 1260)
ROUND = .30 / 6.3 * 1260 / 1176        # the corner of the die
RIM = .052      # how much of the sheet round the picture is drawn, in widths of the picture
BACK, FRONT = .040, .058     # how far the garden lies behind the frame and the bird before it, in widths of the picture (a card is 59 mm there: 2.4 and 3.4 mm)
NEAR, FAR = 1.056, 1.030      # what is nearer is bigger; the garden needs a little more than the window to move behind it
SWING = .17, .22        # radians the lens seems to go round the card while it stands; and the most it ever does
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def plane(quad, pw, ph, res):
    """picture corners on the screen (0-1) -> homography from the card (its middle, x right, y down) to the screen in pixels from the middle"""
    A = []; W, H = res
    for (x, y), (u, v) in zip(((-pw / 2, -ph / 2), (pw / 2, -ph / 2), (pw / 2, ph / 2), (-pw / 2, ph / 2)), quad): u, v = (u - .5) * W / 1000, (v - .5) * H / 1000; A += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    return np.linalg.svd(np.array(A))[2][-1].reshape(3, 3)
def eye(h, focal):
    """the lens over the card: tangents of the angle to the right and down, and how far away it is"""
    m = np.diag([1 / focal, 1 / focal, 1]) @ h; m = m * np.sign(m[2, 2]); a, b, t = m.T; s = np.linalg.norm(a); a, b, t = a / s, b / np.linalg.norm(b), t / s; e = -t; n = np.cross(a, b); z = abs(e @ n); return e @ a / z, e @ b / z, z
class Pose:
    """what a whole take says about one card: the lens, where it usually looks from, and the gain"""
    def __init__(s, table, card):
        s.res = table['res']; s.pw, s.ph = table['ratio'][card]; long = max(s.res) / 1000; Q = [q for r in table['frames'].values() for q in r if q['card'] == card]; P = [plane(s.mid(q), s.pw, s.ph, s.res) for q in Q]
        # the sides of the card stay square to each other: that gives the focal length, from the frames in which it folds up
        def bend(f): m = [np.diag([1 / f, 1 / f, 1]) @ h for h in P]; return sum((k[:, 0] @ k[:, 1] / np.linalg.norm(k[:, 0]) / np.linalg.norm(k[:, 1])) ** 2 for k in m)
        g = np.geomspace(.45, 4, 120) * long; e = [bend(f) for f in g]; f = g[int(np.argmin(e))]; g = np.linspace(f * .97, f * 1.03, 61); e2 = [bend(f) for f in g]; s.focal = g[int(np.argmin(e2))] if max(e) > 1e-4 and .5 < f / long < 3.6 else 35 / 36 * long
        E = np.array([eye(h, s.focal) for h in P]); up = E[np.hypot(E[:, 0], E[:, 1]) < .2]; s.rest = np.median(up, 0) if len(up) else np.array([0, 0, 4.])
        still = up[len(up) // 5:] if len(up) > 10 else up; span = np.ptp(still[:, 0]) if len(still) > 10 else 0.; s.gain = float(np.clip(SWING[0] / max(span, 1e-4), 2.5, 10)), 2.5
    def mid(s, q): Q = [x for x in q['quads'] if x]; return Q[len(Q) // 2]
    def at(s, q):
        e = eye(plane(s.mid(q), s.pw, s.ph, s.res), s.focal); return [SWING[1] * np.tanh((e[k] - s.rest[k]) * s.gain[k] / SWING[1]) for k in (0, 1)]
# ------------------------------------------------------------------ the foil
STOPS = np.array([(0, 0, 0, 0), (.14, .00, .10, .10), (.30, .01, .40, .27), (.44, .24, .80, .36), (.56, .95, .86, .38), (.68, 1., .62, .16), (.82, .42, .17, .09), (.92, .08, .03, .07), (1, 0, 0, 0)], 'f4')      # teal, emerald, leaf, pale gold, gold, copper: the inks of the back
def spectrum(x):
    x = np.clip(x, 0, 1); i = np.clip((x * 512).astype('i4'), 0, 511); T = np.linspace(0, 1, 512); t = np.stack([np.interp(T, STOPS[:, 0], STOPS[:, k]) for k in (1, 2, 3)], -1); k = np.hanning(61)[:, None]; k /= k.sum(); t = np.stack([np.convolve(np.pad(t[:, c], 30), k[:, 0], 'valid') for c in range(3)], -1).astype('f4'); return t[i]
class Foil:
    """one sheet of it, w x h pixels, x0 y0 = where the picture begins, w0 = its width in pixels"""
    def __init__(s, w, h, x0, y0, w0, h0, grain, seed=30):
        s.w, s.h = w, h; y, x = np.mgrid[:h, :w].astype('f4'); s.u, s.v = (x - x0 - w0 / 2) / w0, (y - y0 - h0 / 2) / w0; r = np.random.default_rng(seed)
        # the scales of the card's back, blind-stamped: every scale carries the light round its own eye
        p = 1 / 12.5; a, b = s.u / p, s.v / (p * .72); s.scale = np.zeros((h, w), 'f4'); top = np.full((h, w), 9., 'f4')
        for k in (0, 1, 2):      # each scale lies over the two behind it
            row = np.floor(b) + k; col = np.floor(a + .5 * (row % 2)) + .5 - .5 * (row % 2); dx, dy = a - col, (b - row) * .72; d = np.hypot(dx, dy * .92); inside = (d < .60) & (top > 8); top[inside] = d[inside]; s.scale[inside] = (np.cos(np.arctan2(dy, dx) * 1. - .9) * smooth(.04, .3, d))[inside]
        s.line = cv2.GaussianBlur(np.exp(-((top - .565) / .034) ** 2) + .5 * np.exp(-((top - .33) / .030) ** 2), (0, 0), .5); s.scale = cv2.GaussianBlur(s.scale, (0, 0), .7)
        # flakes: seeds on a loose grid, every one with its own tilt
        n, m = int(w / grain), int(h / grain); fx, fy = (np.meshgrid(np.arange(n), np.arange(m)) + r.random((2, m, n)) * .9) * grain; keep = r.random((m, n)) < .42; s.fx, s.fy = fx[keep], fy[keep]; N = len(s.fx); s.tilt = r.random(N).astype('f4'); size = grain * (.24 + .26 * r.random(N) ** 6); tone = r.random(N); s.hue = np.where(tone[:, None] < .5, np.float32([1., .80, .38]), np.where(tone[:, None] < .85, np.float32([.45, 1., .62]), np.float32([1., .98, .90]))).astype('f4'); s.power = (.25 + .75 * r.random(N) ** 3 + 1.2 * (r.random(N) > .985)).astype('f4')
        s.id = np.zeros((h, w), 'i4'); s.dot = np.zeros((h, w), 'f4'); k = int(np.ceil(grain * .9))
        for j in range(-k, k + 1):
            for i in range(-k, k + 1):
                px, py = np.round(s.fx).astype(int) + i, np.round(s.fy).astype(int) + j; ok = (px >= 0) & (py >= 0) & (px < w) & (py < h); g = np.exp(-((px - s.fx) ** 2 + (py - s.fy) ** 2) / (2 * size ** 2)).astype('f4'); X, Y, G, I = px[ok], py[ok], g[ok], np.where(ok)[0]; o = np.argsort(G); X, Y, G, I = X[o], Y[o], G[o], I[o]; new = G > s.dot[Y, X]; s.dot[Y[new], X[new]] = G[new]; s.id[Y[new], X[new]] = I[new]
        s.fu, s.fv = (s.fx - x0 - w0 / 2) / w0, (s.fy - y0 - h0 / 2) / w0
    def way(s, u, v, turn): return .74 * u + .67 * v * .82 + 2.45 * turn[0] - 1.5 * turn[1]      # along this the light runs over the card: the place on it, and the turn of the card
    def light(s, turn):
        """-> the band (rgb, linear), the flakes (rgb), and how bright the band is (0-1)"""
        q = s.way(s.u, s.v, turn); three = lambda q: spectrum((q + .24) / .48) + .26 * spectrum((q + .98) / .48) + .26 * spectrum((q - .50) / .48); env = three(q).max(-1); band = three(q + .13 * s.scale) * (.42 + 1.10 * smooth(-.35, 1., s.scale) + 1.3 * s.line)[..., None]
        g = s.way(s.fu, s.fv, turn); near = .10 + .90 * np.exp(-(g / .30) ** 2); z = (g * 7.5 + s.tilt) % 1.; z = np.minimum(z, 1 - z); f = np.exp(-(z / .055) ** 2) * near * s.power; return band, (f[:, None] * s.hue)[s.id] * s.dot[..., None], env
class Holo:
    def __init__(s, folder, clip, ratio, width, table, card):
        """clip = the entry of the clip (crop); width = pixels the picture is drawn with"""
        s.dir = folder; s.pose = Pose(table, card); e = clip; W, H = Image.open(f'{folder}/back-000.webp').size; cw = min(W, H * ratio) / e['close']; ch = cw / ratio; s.x, s.y = min(max(e['focus'][0] * W - cw / 2, 0), W - cw), min(max(e['focus'][1] * H - ch / 2, 0), H - ch); s.cw, s.ch = cw, ch
        s.w = round(width); s.h = round(s.w / ratio); s.m = round(s.w * RIM); s.size = (s.w + 2 * s.m, s.h + 2 * s.m); s.foil = Foil(*s.size, s.m, s.m, s.w, s.h, s.w / 250)
        y, x = np.mgrid[:s.size[1], :s.size[0]].astype('f4'); a, b = np.minimum(x - s.m, s.w + s.m - 1 - x) + .5, np.minimum(y - s.m, s.h + s.m - 1 - y) + .5; g, r = EDGE * s.w, ROUND * s.w; a, b = a + g, b + g; d = np.where((a < r) & (b < r), r - np.hypot(np.maximum(r - a, 0), np.maximum(r - b, 0)), np.minimum(a, b)); s.face = np.clip(d / 1.5, 0, 1)      # 1 on the card, 0 beside it
        s.pane = (d > (EDGE - .03) * s.w).astype('f4')      # the window and a little under its edge, as wide as the flat pictures are laid
        s.inset = smooth(1.5, 5., d); s.above = s.m + .030 * s.h      # the crest may stand over the rules above this line, and never over the cut of the card
    def sheet(s, a, zoom, shift, pivot=(.5, .5), fill=cv2.BORDER_REPLICATE):
        """a sheet of the clip's size into the card, zoom times bigger round the pivot and shifted (in widths of the picture)"""
        k = s.w / s.cw * zoom; px, py = pivot; T = np.float32([[k, 0, s.m + px * s.w * (1 - zoom) - (s.x + .5) * k + .5 + shift[0] * s.w - .5], [0, k, s.m + py * s.h * (1 - zoom) - (s.y + .5) * k + .5 + shift[1] * s.w - .5]]); return cv2.warpAffine(a, T, s.size, flags=cv2.INTER_CUBIC, borderMode=fill)
    def draw(s, i, q):
        """picture i of the clip, card as in the table's entry q -> what is seen in the window (linear rgb + 1), the crest over the frame (rgb x alpha, alpha), the foil on the frame (rgb, gain)"""
        t = s.pose.at(q); A = np.asarray(Image.open(f'{s.dir}/bird-{i:03d}.webp')); B = np.asarray(Image.open(f'{s.dir}/back-{i:03d}.webp').convert('RGB')); a = A[..., 3:].astype('f4') / 255; bird = np.dstack([LIN[A[..., :3]] * a, a])
        go = [-FRONT * t[0], -FRONT * t[1]]; bird = np.clip(s.sheet(bird, NEAR, go, (.55, .955)), 0, 1.); a = bird[..., 3]; ground = np.maximum(s.sheet(LIN[B], FAR, (BACK * t[0], BACK * t[1])), 0)
        blur = lambda x, r: cv2.GaussianBlur(x, (0, 0), r * s.w); mv = lambda x, u, v: cv2.warpAffine(x, np.float32([[1, 0, u * s.w], [0, 1, v * s.w]]), s.size, borderMode=cv2.BORDER_REPLICATE); shade = np.clip(.58 * mv(blur(a, .013), .013 - .4 * go[0], .019 - .4 * go[1]) + .24 * mv(blur(a, .034), .020, .034), 0, .72)[..., None]
        band, flakes, env = s.foil.light(t); k = ground @ np.float32([.25, .6, .15]); ink = np.sqrt(np.clip(.6 * k[..., None] + .4 * ground, 0, 1)); foil = band * (.10 + .90 * ink) * .55 + flakes * 2.2 * (.4 + .6 * np.sqrt(np.clip(k, 0, 1)))[..., None]
        base = ground * (.86 - .32 * env[..., None]) * (1 - shade) + foil * (1 - .75 * shade)
        y = np.arange(s.size[1], dtype='f4')[:, None]; crest = a * (y < s.above) * s.inset; low = np.where(y < s.above - 5, 1 - s.inset, 1.); a_ = (a * low)[..., None]; base = base * (1 - a_) + bird[..., :3] * low[..., None]; over = np.dstack([bird[..., :3] * (crest / np.maximum(a, 1e-4))[..., None], crest])
        rim = np.dstack([(band * .045 + flakes * .9) * (1 - shade) * s.face[..., None], (1.5 * env * (1 - shade[..., 0]) - .8 * shade[..., 0]) * s.face]); return (np.dstack([base, np.ones_like(a)]) * s.pane[..., None]).astype('f4'), over.astype('f4'), rim.astype('f4')
    def lay(s, x, plate, M, over, rim):
        """x = the plate with the window already filled (linear). The foil on the printed border, then the crest over it"""
        own = ours(plate, M)[..., None]; k = own * (1 - M[..., None].astype('f4') / 255); x = np.maximum(x + LIN[plate] * rim[..., 3:] * k + rim[..., :3] * k, 0); g = np.clip(over[..., 3:], 0, 1) * own; return x * (1 - g) + np.maximum(over[..., :3], 0) * own
def ours(plate, M):
    """where the printed border itself is seen, and not something that stands before the card: 0-1 from its two inks, green and gold, and every mixture of them"""
    p = plate.astype('f4') / 255; r, g, b = p[..., 0], p[..., 1], p[..., 2]; G, O = np.float32([.02, .25, .23]), np.float32([1., .84, .42]); d = O - G; t = np.clip(((p - G) @ d) / (d @ d), 0, 1); e = np.linalg.norm(p - G - t[..., None] * d, axis=-1); k = 1 - smooth(.20, .34, e); return cv2.GaussianBlur(np.maximum(k, M.astype('f4') / 255), (0, 0), .8)
