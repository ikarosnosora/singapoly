"""A slice of Pasir Panjang terminal: two quay cranes over a container yard. Sea side is -y. z = 0 is the SEA, like the boats; the yard stands at z = DECK, so the ship and the cranes fit together as they are.
What makes it that port (refs/web/port/03, 05, 04, 06):
 1. giant A-frame quay cranes in PSA yellow and sage green: four box legs, portal beams, a long horizontal boom far over the water, apex with stays
 2. one boom lowered and working, one raised almost upright - the skyline seen from Sentosa
 3. white machinery house at the back of the girder, glass operator cab under the trolley, yellow spreader with a box hanging on ropes
 4. zigzag stairs up the leg, walkways with railings, cable reel, bogies on crane rails
 5. stacks of corrugated boxes in brick red, blue, teal, orange; lanes between them, trucks, a rubber-tyred yard gantry
 6. quay edge with rubber fenders, bollards, yellow line, tall light mast"""
from south_parts import *
from boats import container, stack, BOX, BOXC, tyre
DECK = .120         # height of the quay above the water
HZ = .665            # height of the boom hinge
LX, LY = .135, .150  # half leg spacing along the quay and across it

def _bogies(L, st, body):
    dk = steel('#6F767E', rough=.45); rb = steel('#565C64', rough=.4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * LX, sy * LY; L += [box((.030, .026, .024), (x, y, .034), body, r=.004), box((.098, .020, .014), (x, y, .026), body, r=.004)]
            for k in (-1, 1):
                L.append(box((.042, .024, .013), (x + k * .028, y, .0125), dk, r=.003)); L += [at(cyl(.0085, .010, m=rb, r=.0015, seg=32), (x + k * .028 + q * .0115, y + .005, .0095), (math.pi / 2, 0, 0)) for q in (-1, 1)]
            L.append(box((.006, .014, .012), (x + sx * .058, y, .014), paint('mustard'), r=.002))
def _fence(L, P, m, h=.022, gap=.034, closed=False): L += railing(P, h, m, gap, .0011, 1, closed=closed)
def _stairs(L, x, y, z0, z1, m, run=.075, rise=.056):
    """zigzag flights beside a leg, climbing along y"""
    n = max(1, round((z1 - z0) / rise)); h = (z1 - z0) / n
    for i in range(n):
        d = 1 if i % 2 == 0 else -1; a = Vector((x + (.0085 if i % 2 else -.0085), y - d * run / 2, z0 + i * h)); b = Vector((a.x, y + d * run / 2, z0 + (i + 1) * h))
        for s in (-.0075, .0075): e = Vector((s, 0, 0)); L.append(bar(a + e, b + e, .0018, .0045, m, r=.0005, seg=1)); L.append(rod(a + e + Vector((0, 0, .020)), b + e + Vector((0, 0, .020)), .0008, m, seg=6)); L += [rod(a.lerp(b, t) + e, a.lerp(b, t) + e + Vector((0, 0, .020)), .0007, m, seg=6) for t in (0, .33, .66, 1)]
        L += [box((.014, .0060, .0014), a.lerp(b, (k + .5) / 8), m, r=0) for k in range(8)]; L.append(box((.036, .018, .0025), (x, y + d * (run / 2 + .009), z0 + (i + 1) * h - .001), m, r=.0008, seg=1)); q = y + d * (run / 2 + .017); L.append(rod((x - .017, q, z0 + (i + 1) * h + .020), (x + .017, q, z0 + (i + 1) * h + .020), .0008, m, seg=6)); L += [rod((x + s, q, z0 + (i + 1) * h), (x + s, q, z0 + (i + 1) * h + .020), .0007, m, seg=6) for s in (-.017, .017)]
def _girders(L, y0, y1, z, body, dk, walk=True):
    """twin box girders with ties, trolley rails and outside walkways"""
    for s in (-1, 1): L.append(bar((s * .050, y0, z), (s * .050, y1, z), .017, .034, body, r=.003)); L.append(bar((s * .039, y0, z + .0185), (s * .039, y1, z + .0185), .0035, .004, dk, r=.0008)); L.append(bar((s * .050, y0, z - .019), (s * .050, y1, z - .019), .022, .004, body, r=.001))
    n = max(2, round(abs(y1 - y0) / .085))
    for i in range(n + 1): y = lerp(y0, y1, i / n); L.append(bar((-.050, y, z + .012), (.050, y, z + .012), .007, .007, body, r=.0015))
    for i in range(n):
        ya, yb = lerp(y0, y1, i / n), lerp(y0, y1, (i + 1) / n); L.append(bar((-.046, ya, z + .012), (.046, yb, z + .012), .0035, .0035, body, r=.0008))
    if walk:
        for s in (-1, 1): L.append(bar((s * .068, y0, z - .004), (s * .068, y1, z - .004), .018, .0025, dk, r=.0006)); _fence(L, [(s * .076, y0, z - .003), (s * .076, y1, z - .003)], dk)
def crane(c='#D6A23C', raised=0., trolley=-.40, hoist=.30, load='#A8483A', name='quay-crane'):
    """returns [frame, boom, trolley, spreader-with-box]. Origin of the frame: on the ground between the four legs. raised = boom angle in degrees; trolley = its y; hoist = height of the box bottom. boom turns around its own origin (the hinge), trolley slides along y, the spreader along z"""
    body = paint(c, rough=.42, coat=.25, var=.04); st = steel('#8E959C', rough=.45); dk = steel('#6A7178', rough=.45); wh = paint('white', rough=.4); gl = glass(var=.05); red = lamp('red', night_glow=14); L = []; _bogies(L, st, body); zt = HZ - .012
    for sy in (-1, 1):      # sill beams, legs, top cross beams
        L.append(bar((-LX - .008, sy * LY, .062), (LX + .008, sy * LY, .062), .022, .026, body, r=.004))
        for sx in (-1, 1): L.append(sweep([(sx * LX, sy * LY, lerp(.058, zt - .02, k / 8)) for k in range(9)], rrect(.022, .028, .004), body, up=(0, 1, 0), scale=lambda t: (1, 1 + .16 * math.sin(math.pi * t)), name='leg'))
        L.append(bar((-LX - .010, sy * LY, zt - .030), (LX + .010, sy * LY, zt - .030), .024, .036, body, r=.004))
        for sx in (-1, 1): L.append(bar((sx * LX, sy * LY, .30 - .012), (sx * .02, sy * LY, .30 + .10 if False else .275), .010, .012, body, r=.002)) if False else None; L.append(box((.034, .034, .012), (sx * LX, sy * LY, .072), body, r=.003))
    for sx in (-1, 1):      # portal beams and braces in the side frames
        L.append(bar((sx * LX, -LY, .285), (sx * LX, LY, .285), .020, .032, body, r=.004)); L += [bar((sx * LX, -LY, .30), (sx * LX, .0, zt - .040), .011, .013, body, r=.002), bar((sx * LX, LY, .30), (sx * LX, .0, zt - .040), .011, .013, body, r=.002), bar((sx * LX, -LY - .004, zt - .030), (sx * LX, LY + .004, zt - .030), .017, .024, body, r=.003)]
        L += [bar((sx * LX, sy * LY, .240), (sx * LX, sy * (LY - .055), .275), .009, .010, body, r=.002) for sy in (-1, 1)]; L += [box((.006, .040, .040), (sx * (LX + .0115), sy * LY, .266), body, r=.002) for sy in (-1, 1)]
        _fence(L, [(sx * (LX + .010), -LY + .02, .302), (sx * (LX + .010), LY - .02, .302)], st)
    L += [bar((-LX, LY, .30), (LX, LY, .30), .014, .018, body, r=.003), bar((-LX, LY, .30), (0, LY, zt - .045), .009, .010, body, r=.002), bar((LX, LY, .30), (0, LY, zt - .045), .009, .010, body, r=.002)]
    for sy in (-1, 1): L += [bar((s * .050, sy * LY, zt - .014), (s * .050, sy * LY, zt - .006), .024, .026, body, r=.002) for s in (-1, 1)]
    yh = -LY - .030; yb = .400; XB = .110; _girders(L, yh + .006, yb, HZ + .004, body, st); L.append(bar((-XB - .008, yb, HZ + .004), (XB + .008, yb, HZ + .004), .014, .034, body, r=.003)); L += [box((.010, .024, .022), (s * XB, yb - .004, HZ + .016), body, r=.002) for s in (-1, 1)]; L += [bar((s * .058, yb - .070, HZ), (s * XB, yb - .008, HZ), .010, .014, body, r=.002) for s in (-1, 1)]; _fence(L, [(-.076, yb + .002, HZ), (.076, yb + .002, HZ)], st)
    # apex frame with back stays
    ap = Vector((0, -LY + .012, HZ + .315))
    for s in (-1, 1): L += [bar((s * .064, -LY, HZ + .008), (s * .026, ap.y, ap.z), .015, .018, body, r=.003, up=(0, 1, 0)), bar((s * .054, LY, HZ + .018), (s * .024, ap.y + .008, ap.z - .012), .011, .013, body, r=.002, up=(0, 1, 0)), bar((s * XB, yb - .004, HZ + .030), (s * .030, ap.y + .010, ap.z - .002), .0055, .0070, body, r=.0015, up=(0, 1, 0))]; L.append(cyl(.012, .010, (s * .024, ap.y + .000, ap.z - .006), dk, r=.002, seg=32))
    for f in (.30, .62): L.append(bar((-lerp(.064, .026, f), lerp(-LY, ap.y, f), lerp(HZ, ap.z, f)), (lerp(.064, .026, f), lerp(-LY, ap.y, f), lerp(HZ, ap.z, f)), .008, .010, body, r=.002))
    L += [box((.072, .030, .014), (0, ap.y, ap.z - .008), body, r=.003), box((.080, .040, .003), (0, ap.y, ap.z + .005), st, r=.001)]; _fence(L, [(-.040, ap.y - .020, ap.z + .007), (.040, ap.y - .020, ap.z + .007), (.040, ap.y + .020, ap.z + .007), (-.040, ap.y + .020, ap.z + .007)], st, .018, .020, True); L += [rod((0, ap.y, ap.z + .006), (0, ap.y, ap.z + .042), .0015, st, seg=8), blob(.0046, red, sub=2, rough=0, loc=(0, ap.y, ap.z + .045))]
    # machinery house: white, ribbed, with door, vents, roof rail
    my, mz = .247, HZ + .026; L += [box((.130, .170, .074), (0, my, mz), wh, r=.005, seg=3), box((.138, .180, .005), (0, my, mz + .073), wh, r=.002)] + [box((.0025, .004, .066), (s * .0655, my - .075 + .0215 * i, mz + .003), wh, r=.0008, seg=1) for i in range(8) for s in (-1, 1)] + [box((.004, .0025, .066), (-.0525 + .0175 * i, my + s * .0855, mz + .003), wh, r=.0008, seg=1) for i in range(7) for s in (-1, 1)]; L += [box((.022, .0024, .046), (.026, my - .0862, mz + .004), body, r=.001), box((.028, .003, .022), (-.026, my - .0862, mz + .032), dk, r=.001)] + [box((.028, .0035, .0018), (-.026, my - .0874, mz + .035 + .0045 * k), wh, r=0, rot=(.5, 0, 0)) for k in range(4)] + [cyl(.011, .010, (x, my + .02, mz + .077), st, r=.002, seg=32) for x in (-.034, .034)] + [box((.030, .024, .010), (0, my - .045, mz + .077), st, r=.002)]
    L += [box((.0024, .022, .046), (s * .0660, my - .046, mz + .004), body, r=.001) for s in (-1, 1)] + [box((.0030, .030, .018), (s * .0662, my + .036, mz + .034), glass(var=.05), r=.001) for s in (-1, 1)]
    _fence(L, [(-.063, my - .084, mz + .078), (.063, my - .084, mz + .078), (.063, my + .084, mz + .078), (-.063, my + .084, mz + .078)], st, .017, .034, True); L += [box((.018, .200, .003), (s * .077, my, HZ - .004), st, r=.0008) for s in (-1, 1)]
    dot = lamp('#F6E3C2', glow_k=.12, night_glow=75); L += [blob(.0026, dot, sub=1, rough=0, loc=(s * .0700, my - .080 + .032 * i, mz + .0745)) for i in range(6) for s in (-1, 1)] + [blob(.0026, dot, sub=1, rough=0, loc=(s * .0765, yh + .03 + .062 * i, HZ - .0052)) for i in range(9) for s in (-1, 1) if not my - .11 < yh + .03 + .062 * i < my + .11]
    # stairs on the landside leg, cable reel, flood lights
    YS = LY - .036; _stairs(L, LX + .032, YS, .085, zt - .030, st); sx_, sy_, sz_ = LX + .032, YS - .0375 - .0135, .085      # landing on the sill beam and a ladder down to the quay
    L += [box((.036, .028, .0025), (sx_, sy_, sz_ - .001), st, r=.0008, seg=1), bar((LX, LY - .004, .068), (LX, sy_ - .010, .078), .008, .010, body, r=.002), bar((LX - .004, sy_ - .008, .079), (sx_ + .016, sy_ - .008, .079), .006, .008, body, r=.0015), bar((LX - .004, sy_ + .008, .079), (sx_ + .016, sy_ + .008, .079), .006, .008, body, r=.0015)]; _fence(L, [(sx_ - .017, sy_ + .013, sz_), (sx_ - .017, sy_ - .013, sz_), (sx_ - .008, sy_ - .013, sz_)], st, .020, .013); _fence(L, [(sx_ + .017, sy_ + .013, sz_), (sx_ + .017, sy_ - .013, sz_), (sx_ + .008, sy_ - .013, sz_)], st, .020, .013)
    L += [rod((sx_ + d, sy_ - .0155, .002), (sx_ + d, sy_ - .0155, sz_ + .020), .0013, st, seg=10) for d in (-.0075, .0075)] + [rod((sx_ - .0075, sy_ - .0155, .012 + .0095 * k), (sx_ + .0075, sy_ - .0155, .012 + .0095 * k), .0009, st, seg=8) for k in range(8)] + [bar((sx_ + d, sy_ - .0155, .040), (sx_ + d, sy_ - .008, .076), .0022, .0022, st, r=.0005) for d in (-.0075, .0075)]; L.append(box((.060, .10, .003), (LX + .010, LY - .030, zt - .031), st, r=.001))
    r0 = tyre(.036, .013, body); L += [at(r0, (-LX - .024, LY - .052, .130), (0, math.pi / 2, 0)), at(cyl(.022, .010, m=rubber(), r=.002, seg=48), (-LX - .029, LY - .052, .130), (0, math.pi / 2, 0)), bar((-LX - .010, LY - .052, .130), (-LX - .010, LY - .010, .130), .008, .010, dk, r=.002)] + [rod((-LX - .0165, LY - .052, .130), (-LX - .0165, LY - .052 + .034 * math.cos(a), .130 + .034 * math.sin(a)), .0012, dk, seg=6) for a in [k / 8 * TAU for k in range(8)]]
    fl_ = lamp('#FFBE6E', glow_k=.45, night_glow=1500)
    def flood(p, tilt, rz):       # floodlight head: box on a yoke, lens facing down and outward
        q = [box((.018, .013, .008), (0, 0, 0), dk, r=.002), box((.0150, .0100, .0014), (0, 0, -.0011), fl_, r=.0005, seg=1), box((.004, .016, .010), (0, 0, .004), dk, r=.001)]; M = Matrix.Translation(p) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X'); bpy.context.view_layer.update()
        for o in q: o.matrix_world = M @ o.matrix_world
        L.extend(q)
    for x in (-.10, 0, .10): flood((x, -LY - .018, zt - .055), .55, 0); flood((x, LY + .018, zt - .055), .55, math.pi)
    for sx in (-1, 1):
        for y in (-.075, .075): flood((sx * (LX + .012), y, .262), .35, sx * math.pi / 2)
    L += [box((.012, .012, .020), (s * LX, -LY - .020, .20), lamp('mustard', night_glow=10), r=.003) for s in (-1, 1)]
    # boom, built around the hinge
    B = []; R0 = .54; _girders(B, 0, -R0, 0, body, st); B += [bar((-.060, -R0, 0), (.060, -R0, 0), .016, .036, body, r=.003), box((.130, .022, .003), (0, -R0 - .010, -.004), st, r=.001)]; _fence(B, [(-.064, -R0 - .020, -.002), (.064, -R0 - .020, -.002)], st); B += [blob(.0046, red, sub=2, rough=0, loc=(s * .055, -R0, .024)) for s in (-1, 1)] + [blob(.0026, dot, sub=1, rough=0, loc=(s * .0765, -.03 - .048 * i, -.0052)) for i in range(11) for s in (-1, 1)]; J = (.215, .470)
    for y in J: B += [bar((-.058, -y, .020), (.058, -y, .020), .012, .012, body, r=.002)] + [box((.007, .022, .026), (s * .050, -y, .014), body, r=.002) for s in (-1, 1)]
    for s in (-1, 1): B.append(rod((s * .066, 0, 0), (s * .036, 0, 0), .011, dk, seg=32, r=.002))
    boom = bake(B, f'{name}-boom'); boom.location = (0, yh, HZ + .004); th = math.radians(raised); boom.rotation_euler = (-th, 0, 0)
    for y in J:      # stays: straight when lowered, folded in the middle when the boom is up
        for s in (-1, 1):
            q = Vector((s * .050, yh - y * math.cos(th) + .034 * math.sin(th) * 0, HZ + .004 + y * math.sin(th) + .034 * math.cos(th))); q = Vector((s * .050, yh - y * math.cos(th) + .034 * math.sin(th), HZ + .004 + y * math.sin(th) + .034 * math.cos(th))); p = Vector((s * .024, ap.y, ap.z - .002))
            if raised < 10: L.append(bar(p, q, .0048, .0085, body, r=.0015)); m = p.lerp(q, .5); L.append(box((.008, .014, .012), m - Vector((0, 0, .006)), body, r=.002))
            else: L0 = math.hypot(yh - y - ap.y, HZ - ap.z); d = (q - p); g = math.sqrt(max(0, L0 ** 2 - d.length ** 2)) / 2; m = p.lerp(q, .5) + Vector((0, .10 if False else -.25 * 0 + g * .62 * .5, -g * .35)); L += [bar(p, m, .0048, .0085, body, r=.0015), bar(m, q, .0048, .0085, body, r=.0015)]
    fr = bake([o for o in L if o], f'{name}-frame')
    # trolley with the glass cab, headblock, ropes, spreader, box
    T = [box((.090, .058, .010), (0, 0, .018), body, r=.002), box((.094, .012, .016), (0, .024, .012), dk, r=.002), box((.094, .012, .016), (0, -.024, .012), dk, r=.002)] + [rod((-.020, y, .032), (.020, y, .032), .0085, st, seg=32, r=.001) for y in (-.014, .014)] + [at(cyl(.006, .006, m=dk, r=.001, seg=24), (s * .042, y, .021), (0, math.pi / 2, 0)) for s in (-1, .86) for y in (-.022, .022)]
    T += [box((.030, .036, .036), (.026, .050, -.040), gl, r=.005, seg=3), box((.032, .038, .005), (.026, .050, -.005), wh, r=.0015), box((.032, .038, .005), (.026, .050, -.043), wh, r=.0015)] + [box((.0028, .0028, .036), (.026 + sx * .0145, .050 + sy * .0175, -.040), wh, r=.0006, seg=1) for sx in (-1, 1) for sy in (-1, 1)] + [bar((.026 + s * .010, .046, -.002), (.026 + s * .010, .030, .020), .005, .005, dk, r=.001) for s in (-1, 1)]; tr = bake(T, f'{name}-trolley'); tr.location = (0, trolley, HZ + .004)
    S = []; yw = paint('mustard', rough=.4); h = BOX[2]; bx = container(load); bx.rotation_euler.z = 0; S.append(bx); S += [box((BOX[0] - .006, .014, .008), (0, 0, h + .003), yw, r=.002), box((.070, .034, .012), (0, 0, h + .010), yw, r=.003), box((.056, .026, .010), (0, 0, h + .022), dk, r=.003)] + [box((.010, BOX[1], .009), (s * (BOX[0] / 2 - .006), 0, h + .001), yw, r=.002) for s in (-1, 1)]
    top = HZ + .030 - hoist; S += [rod((sx * .022, sy * .010, h + .030), (sx * .020, sy * .014, top), .0011, rubber(), seg=8) for sx in (-1, 1) for sy in (-1, 1)] + [at(cyl(.007, .006, m=st, r=.001, seg=24), (sx * .022 - .003, sy * .010, h + .034), (0, math.pi / 2, 0)) for sx in (-1, 1) for sy in (-1, 1)]; sp = bake(S, f'{name}-spreader'); sp.location = (0, trolley, hoist); return [fr, boom, tr, sp]
def truck(cab='white', load=None, name='terminal-truck'):
    """yard tractor and trailer, .30 long, heading +x"""
    L = []; w = paint(cab, rough=.32, coat=.6); dk = steel('#4F555C', rough=.5); gl = glass(var=0); rb = rubber(); st = steel(); z0 = .012
    L += [box((.215, .020, .009), (-.040, 0, z0 + .008), dk, r=.002), box((.215, .046, .004), (-.040, 0, z0 + .016), dk, r=.001)] + [box((.004, .046, .009), (x, 0, z0 + .018), dk, r=.001) for x in (-.146, .066)]
    cb = loft([[(x, y * sx, z) for x, y in rrect(.050, .046, .009, 5)] if False else [(.108 + x * kx + dx, y * ky, z) for x, y in rrect(.050, .046, .010, 5)] for z, kx, ky, dx, sx in ((z0 + .004, .97, .97, 0, 1), (z0 + .008, 1, 1, 0, 1), (z0 + .030, 1, 1, 0, 1), (z0 + .054, .86, .94, -.003, 1), (z0 + .058, .80, .88, -.003, 1), (z0 + .059, .5, .5, -.003, 1))], w, name='cab', sm=50); L.append(cb)
    L += [box((.003, .036, .019), (.1312, 0, z0 + .029), gl, r=.003, rot=(0, -.13, 0))] + [box((.026, .003, .018), (.106, s * .0222, z0 + .030), gl, r=.003, rot=(s * .05, 0, 0)) for s in (-1, 1)] + [box((.004, .040, .006), (.1335, 0, z0 + .004), dk, r=.0015)] + [blob(.0040, lamp('window_warm', night_glow=12), sub=2, rough=0, loc=(.1328, s * .016, z0 + .017)) for s in (-1, 1)] + [box((.030, .042, .012), (.074, 0, z0 + .003), dk, r=.003), blob(.0042, lamp('mustard', night_glow=10), sub=2, rough=0, loc=(.100, 0, z0 + .062)), rod((.076, .016, z0 + .014), (.076, .016, z0 + .062), .0022, st, seg=12)] + [box((.003, .006, .010), (.126, s * .029, z0 + .034), dk, r=.001) for s in (-1, 1)]
    for x in (.112, .060, -.095, -.118): L += [at(o, (x, s * .0195, .0125), (math.pi / 2, 0, 0)) for s in (-1, 1) for o in (tyre(.0125, .010, rb), cyl(.0072, .0085, m=st, r=.001, seg=24, loc=(0, 0, 0)))]
    if load: b = container(load); b.location = (-.040, 0, z0 + .0205); L.append(b)
    return bake(L, name)
def yard_gantry(c='#BE8A52', w=.27, h=.30, l=.15, ty=-.045):
    """rubber-tyred gantry that straddles the stacks; beam along y, drives along x"""
    L = []; b = paint(c, rough=.42, coat=.25); st = steel('#8E959C', rough=.45); dk = steel('#5E656C', rough=.5); wh = paint('white'); rb = rubber()
    for sy in (-1, 1):
        L += [bar((-l / 2, sy * w / 2, .036), (l / 2, sy * w / 2, .036), .014, .015, b, r=.003)]
        for sx in (-1, 1): x = sx * l / 2; L += [bar((x, sy * w / 2, .034), (x * .80, sy * w / 2, h), .013, .015, b, r=.0025, up=(0, 1, 0)), box((.034, .012, .010), (x, sy * w / 2, .020), dk, r=.002)] + [at(o, (x + q * .0125, sy * w / 2, .0125), (math.pi / 2, 0, 0)) for q in (-1, 1) for o in (tyre(.0125, .011, rb), cyl(.007, .010, m=st, r=.001, seg=24))]
        L.append(bar((-l * .4, sy * w / 2, h * .60), (l * .4, sy * w / 2, h * .60), .008, .010, b, r=.002)); L += [box((.045, .012, .024), (0, sy * (w / 2 + .004), .046), wh, r=.003)] if sy > 0 else []
    for sx in (-1, 1): L.append(bar((sx * l * .40, -w / 2 - .012, h), (sx * l * .40, w / 2 + .012, h), .012, .022, b, r=.003)); _fence(L, [(sx * l * .40 + sx * .008, -w / 2, h + .010), (sx * l * .40 + sx * .008, w / 2, h + .010)], st, .017, .03)
    L += [bar((-l * .4, s * (w / 2 + .010), h), (l * .4, s * (w / 2 + .010), h), .010, .016, b, r=.002) for s in (-1, 1)]; L += [box((l * .80, .052, .010), (0, ty, h + .012), st, r=.002), box((.040, .036, .020), (-.02, ty, h + .020), wh, r=.003), box((.026, .026, .026), (l * .26, ty + .040, h - .034), glass(var=0), r=.004), box((.028, .028, .004), (l * .26, ty + .040, h - .009), wh, r=.001)] + [rod((sx * .03, ty + sy * .012, h + .012), (sx * .03, ty + sy * .010, h * .66 + .020), .0009, rb, seg=6) for sx in (-1, 1) for sy in (-1, 1)] + [box((BOX[0] - .01, .012, .007), (0, ty, h * .66 + .004), paint('mustard'), r=.002), box((.060, .030, .010), (0, ty, h * .66 + .010), paint('mustard'), r=.002)] + [box((.009, BOX[1], .008), (s * (BOX[0] / 2 - .006), ty, h * .66 + .002), paint('mustard'), r=.002) for s in (-1, 1)]; L += [q for sx in (-1, 1) for y in (-w * .30, w * .34) for q in (box((.014, .018, .007), (sx * l * .40, y, h - .018), dk, r=.0015), box((.010, .015, .0014), (sx * l * .40, y, h - .0190), lamp('#FFBE6E', glow_k=.45, night_glow=1500), r=.0004, seg=1))]; return bake(L, 'yard-gantry')
def light_mast(h=.86):
    st = steel('#9BA2A8', rough=.4); L = [cyl(.022, .014, (0, 0, 0), clay('concrete'), r=.004, seg=48), cyl(.0095, h, (0, 0, .010), st, r=.001, seg=32, top=.0045), lathe([(.004, h - .004), (.026, h - .002), (.026, h + .003), (.004, h + .005)], st, 40)]
    for i in range(8): a = i / 8 * TAU; c = Vector((.028 * math.cos(a), .028 * math.sin(a), h + .001)); L += [at(box((.017, .014, .008), m=st, r=.002), c, (0, .5, a)), at(box((.0145, .0115, .0016), m=lamp('#FFBE6E', glow_k=.45, night_glow=1900), r=.0005, seg=1), c + Vector((-.0014 * math.cos(a), -.0014 * math.sin(a), -.0024)), (0, .5, a))]
    return bake(L, 'light-mast')
X0, X1, Y0, Y1 = -.90, .90, -.335, .560
def quay():
    """slab, coping, rails, lanes, fenders, bollards"""
    L = []; cc = clay('#C6BFB2', var=.05); cp = clay('#AFA798'); wh = paint('white', rough=.6, coat=0); yl = paint('mustard', rough=.6, coat=0); st = steel('#8E959C', rough=.4); rb = rubber(); bk = paint('#2B2C30', rough=.6, coat=0); asp = clay('#8F8F90', bump=.2, bump_scale=70)
    L.append(box((X1 - X0, Y1 - Y0, .178), ((X0 + X1) / 2, (Y0 + Y1) / 2, -.180), cp, r=.008, seg=4)); nx, ny = 12, 6; gy = (Y1 - Y0 - .05) / ny; gx = (X1 - X0 - .012) / nx
    L += [box((gx - .003, gy - .003, .008), (X0 + .006 + gx * (i + .5), Y0 + .044 + gy * (j + .5), -.007), cc, r=.0016, seg=1, name='slab') for i in range(nx) for j in range(ny)]; L.append(box((X1 - X0, .044, .016), (0, Y0 + .022, -.008), cp, r=.004)); L.append(box((X1 - X0 - .01, .010, .0016), (0, Y0 + .012, .0074), yl, r=0))
    for y in (-LY - .035, LY - .035): L += [box((X1 - X0 - .006, .018, .0016), (0, y, .0002), bk, r=0), bar((X0 + .003, y, .0025), (X1 - .003, y, .0025), .005, .005, st, r=.0012)]
    L.append(box((X1 - X0 - .008, .086, .0022), (0, -.040, .0002), asp, r=0)); L.append(box((X1 - X0 - .008, .080, .0022), (0, .355, .0002), asp, r=0))
    for y in (-.040,): L += [box((.045, .0035, .0010), (X0 + .06 + .098 * i, y, .0024), wh, r=0) for i in range(18)]
    for y in (.312, .398): L.append(box((X1 - X0 - .01, .0035, .0012), (0, y, .0022), yl, r=0))
    for i in range(9):
        x = X0 + .10 + .20 * i; L += [box((.030, .014, .085), (x, Y0 - .007, -.112), rb, r=.004), box((.044, .008, .070), (x, Y0 - .017, -.104), rubber('#3A3D44'), r=.004)] + [box((.046, .004, .003), (x, Y0 - .0215, -.090 + .018 * k), rb, r=.001, seg=1) for k in range(3)]; bx = x + .10
        if bx < X1 - .02: L += [lathe([(0, 0), (.0095, 0), (.0095, .003), (.0055, .006), (.0055, .013), (.0098, .016), (.0092, .021), (0, .023)], paint('#2F3238', rough=.4), 40, (bx, Y0 + .030, .008))]
    L.append(box((X1 - X0 + .003, Y1 - Y0 + .003, .040), ((X0 + X1) / 2, (Y0 + Y1) / 2, -.150), clay('#7F796C'), r=.003))
    for x in (-.70, .10, .70): L += [rod((x + d, Y0 - .006, -.150), (x + d, Y0 - .006, .010), .0022, paint('mustard'), seg=10) for d in (-.012, .012)] + [rod((x - .012, Y0 - .006, -.136 + .015 * k), (x + .012, Y0 - .006, -.136 + .015 * k), .0016, paint('mustard'), seg=8) for k in range(10)]
    L += [box((.0105, .010, .0014), (X0 + .012 + .021 * i, Y0 + .0025, .0072), bk if i % 2 else yl, r=0) for i in range(int((X1 - X0 - .02) / .021))]; return bake(L, 'port-quay')
def build():
    O = [quay()]; a = crane('#D6A23C', 0., -.42, .30, '#506A7E', 'crane-yellow'); b = crane('#6E9A8C', 78., .02, .20, '#BC9566', 'crane-green')
    for q, x in ((a, -.46), (b, .30)):
        for o in q: o.location.x += x; o.location.y -= .035
    O += a + b; cx, cy, cz = BOX; cells = []; rnd = random.Random(21)
    for bx0, n in ((-.775, 4), (.13, 4)):
        for row, y in enumerate((.165, .218, .271, .452, .505)):
            for i in range(n):
                hh = [3, 4, 3, 2, 3][row] - (rnd.random() < .35) + (rnd.random() < .2); hh = max(1, min(4, hh)); hh = (0 if row == 0 else min(hh, 2)) if bx0 > 0 and i == 3 and row < 3 else hh      # the gantry's lane and what it is working on
                if row == 4 and i == (0 if bx0 < 0 else 3): hh = 0      # room for the light masts
                cells += [(bx0 + i * (cx + .006), y, .0012 + k * (cz + .0008)) for k in range(hh)]
    O.append(bake(stack(cells, 'yard', 9), 'yard-containers')); g = yard_gantry(w=.2425, ty=-.0445); g.location = (.748, .2888, .001); O.append(g)
    for c, ld, x, y, r in (('white', '#99594A', -.50, -.040, 0), ('coral', None, .16, -.040, math.pi), ('white', '#5F817B', -.28, .355, 0), ('butter', '#D9D2C3', .66, .355, math.pi)): t = truck(c, ld); t.location = (x, y, .0024); t.rotation_euler.z = r; O.append(t)
    for x, y in ((-.850, .528), (.850, .528)): m = light_mast(); m.location = (x, y, 0); O.append(m)
    for o in O: o.location.z += DECK
    return O
PART = os.environ.get('PART', '')
REVIEW = dict(views=((-34, 16), (34, 20), (150, 22), (0, 58)), close=[(-30, 10, .34, (.27, .40, .42)), (32, 16, .32, (.62, .55, .52)), (-24, 24, .30, (.30, .72, .16)), (30, 12, .30, (.60, .40, .13))])
if PART == 'draft': REVIEW = dict(REVIEW, views=((-34, 16), (0, 58)), res=(800, 600), samples=20, night=False)
