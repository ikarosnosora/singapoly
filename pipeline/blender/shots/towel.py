"""From the cloud to cotton. See models/towel.py for the drape and fx/hand.py for the slip."""
from film import shot, light, BEAT
from station import _m as m
import towel

W = m.W
STOP = (.505, -.194)  # toe one more stride from the metal sill


def sneak(dur, f):
    """f in 30 fps plate frames. The plinth rocks on its rim, then inches across."""
    K = m.K
    start = (-.010, .055, .120, .180)
    if f < 42:
        i = max(0, int(f // 14))
        q = f - 14*i
        reach = K(q, (1, 0), (6.5, 1), (8, 1), (11, 0))
        take = K(q, (2, 0), (6.5, .32), (10.5, 1))
        load = K(q, (0, 0), (1.5, 1), (4, 0))
        plant = K(q, (8.5, 0), (10.5, 1), (13, 0))
        m.fruit(dur, start[i]+(start[i+1]-start[i])*take, -.30,
                tall=.91-.026*load+.026*reach-.046*plant, bank=-9*reach+2.5*load+3*plant,
                lean=5-6*load+10*reach-5*plant, pitch=3+reach,
                flick=-12-7*reach+4*plant, nod=3*reach, shift=.018*reach)
    elif f < 56:
        # Freeze through both sniffs. Look where the thing fell last time.
        up = K(f, (47, 0), (54, 1), (56, .96))
        m.fruit(dur, start[3], -.30, tall=.91+.115*up, pitch=3-16*up,
                lean=5-31*up, nod=-11*up, flick=-12-10*up)
    elif f < 64:
        m.fruit(dur, K(f, (56, start[3]), (64, m.HX)), -.30,
                tall=K(f, (56, 1.0204), (60, .91), (64, 1.05)),
                pitch=K(f, (56, -12.36), (62, 0)), lean=K(f, (56, -24.76), (62, 6), (64, 5)),
                bank=K(f, (59, 0), (64, -15)), nod=K(f, (56, -10.56), (64, -4)),
                flick=K(f, (56, -21.6), (64, 15)))
    else:
        m.hover(dur, f, 60)


def night(S, st, dur, cloth):
    m.dark(S, st, back='#000000', k=.05)
    st.switch(lambda i, f: 0.)
    m.dim(('fascia-line',), .5)
    m.tint('hall-', (.42, .47, .60))
    m.platform_finish()
    # A single warm, louvred fitting above the platform. A broad emitter
    # gives a tight line under the token and softens across the tiles.
    lamp = light('AREA', W(.53, -.19, 1.065), W(.36, -.55, .26),
                 k=24, size=1.86, size_y=1.19, color=(1., .845, .65))
    lamp.data.spread = m.rad(103)
    lamp.visible_glossy = False      # no white spot on the tiles
    # A little of the cool return grazes the underside of the vault.
    fill = light('AREA', W(.85, -1.28, .54), W(.44, -.15, .90),
                 k=16, size=3.15, color=(.53, .69, 1))
    fill.visible_glossy = False
    fill.data.specular_factor = 0
    # Raking fill picks up the underside of the cotton. The station's
    # actual floor and carriage also return diffuse light in Cycles.
    bounce = light('AREA', W(.045, -1.24, .53), W(.38, -.66, .43),
                   k=23, size=2.21, size_y=1.02, color=(1., .96, .88))
    bounce.visible_glossy = False
    targets = m.bpy.data.collections.new('Cotton bounce')
    for o in [cloth, *dur.children_recursive]:
        if o.type == 'MESH':
            targets.objects.link(o)
    bounce.light_linking.receiver_collection = targets
    cabin = light('AREA', W(.626, .143, .608), W(.657, .345, .326),
                  k=14, size=1.05, size_y=.39, color=(.66, .85, 1.))
    cabin.visible_glossy = False
    # Let the real door jambs cut this light as it crosses the threshold.
    door = light('AREA', W(.603, .118, .636), W(.44, -.51, .268),
                 k=9.4, size=.76, size_y=.52, color=(.49, .735, 1.))
    door.data.spread = m.rad(98)
    door.visible_glossy = False
    for o in [cloth, *dur.children_recursive]:
        o.visible_glossy = True


@shot('88-towel', beats=12, light=None, name='88-towel', samples=40)
def once_more(S):
    st = m.Station(S)
    st.open(1.)
    # The two friends left long ago. This is the next train, still empty.
    dur = S.piece('durian')
    cloth, wear = towel.dress(S)
    stage = m.stage(STOP, 23, dur, cloth)
    night(S, st, dur, cloth)

    from fx import hand
    action = hand.add(S, dur, cloth, stage, wear, sneak)
    st.panel()
    return action
