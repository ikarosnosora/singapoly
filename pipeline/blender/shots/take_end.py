"""J, the last eight beats. A splash, a pause and an entirely unconcerned duck.

One stage and one exposure per frame, even while the sea becomes the board.
Only the lid and the camera retrace A1. j is a 30 fps frame here. j=112 is
the first frame of A1 and is deliberately outside the cut.
"""
from math import cos, sin, exp, radians as rad
from mathutils import Vector
import bpy
import numpy as np
from film import BEAT, FPS, shot
import carton, changi
import take_open as opening
from fx import duck, hand, plop
from fx.plop import ARRIVE, PULL, WIDE, CLOSED, END

LEVEL = carton.H - .22 + opening.WINDOW
SIDE = Vector((cos(rad(10)), -sin(rad(10)), 0.))
AHEAD = Vector((-SIDE.y, SIDE.x, 0.))
AIM = Vector((.90, -1.98, LEVEL))
DIRECTION = AHEAD*sin(rad(6)) - Vector((0,0,cos(rad(6))))
EYE = AIM - DIRECTION*5.06
HIT = 8.55


def clock(t):
    # The tray waits for the camera. Only then does the lid retrace A1.
    j = t*BEAT
    if j <= WIDE: return opening.A2_
    if j >= CLOSED: return opening.A1_ + j-END
    beat = opening.curve([(WIDE,9.),(96,4.56),(98,3.94),(101,3.56),
                          (104,3.23),(106,3.055),(CLOSED,2.965)],j)
    return opening.A1_ + float(beat)*BEAT


def lens_clock(j):
    if j <= PULL: return opening.A2_
    if j >= END: return opening.A1_ + j-END
    # Eighteen frames for the pull, with just the tail of the glide left
    # as the box closes. No reversal of the steam or printed lid bounce.
    beat = opening.curve([(PULL,9.),(80,8.1),(85,4.76),(90,1.21),(WIDE,.56),
                          (100,.41),(107,.23),(110,.105),(111,.014),(END,0.)],j)
    return opening.A1_ + float(beat)*BEAT


def flight(j):
    """Continue the shared arc exactly through the handover. Below the
    surface the fruit keeps sinking while drag arrests the spin."""
    x,y,width,R = hand.air(min(j,3))
    d = .62*.86*30/(20.25*width)
    if j > 3:
        a = j-3
        u = min(a,HIT-3)
        v = .018*d/width
        fall = DIRECTION - (AHEAD*cos(rad(6))+Vector((0,0,sin(rad(6)))))*.054
        depth = (LEVEL-EYE.z)/fall.z
        d += u*(v+(depth-d-v*(HIT-3))*u/(HIT-3)**2)
        y += .020*u*(1-.62*u/(HIT-3))
        drag = max(0,j-HIT)
        d += .42*(1-exp(-drag*1.25))+.087*drag
        R = hand.air(min(j,HIT)+1.8*(1-exp(-drag/1.8)))[3]
    return Vector(((x-.5)*.675*d, (.5-y)*1.2*d, -d)), R


def falling(S, fruit):
    # Keep the exact flight lights and radial backdrop of the preceding
    # exposure. The streaks give way to the caustics behind the same piece.
    daylight = [(S.track(o),o.data.energy) for o in bpy.context.scene.objects if o.type=='LIGHT']
    first = len(S.tracked)
    sky = hand.blue(S,fruit)  # also applies the shared blossom mark to the bare fruit
    screen, *lights = S.tracked[first:]
    drift = S.lives.pop()
    fade = next(n for n in screen.data.materials[0].node_tree.nodes if n.type=='MIX_SHADER')
    scene = bpy.context.scene
    sky_gain = scene.world.node_tree.nodes['Background'].inputs['Strength']
    day = sky_gain.default_value
    def streaks(t):
        j = t*BEAT
        drift((hand.END+j)/BEAT)
        fade.inputs[0].default_value *= 1-hand.ease(j,.1,6.25)
        # The station behind the piece was dark. Let the table's diffuse
        # daylight come up with the blue rather than flashing at the cut.
        sky_gain.default_value = .010+(day-.010)*hand.ease(j,.5,8)
        swim = hand.ease(j,30,36)*(1-hand.ease(j,43,52))
        pull = hand.ease(j,PULL,81)*(1-hand.ease(j,89,WIDE))
        close = hand.ease(j,WIDE,97)*(1-hand.ease(j,CLOSED,110))
        scene.render.motion_blur_shutter = .5-.16*swim-.26*pull-.39*close
    S.live(streaks)
    def at(j):
        c = S.C
        sky(c,hand.END+j)
        screen.location.z -= .86*hand.ease(j,3,6)
        screen.hide_render = j>=7
        k = hand.ease(j,1,8)
        for lamp in lights:
            lamp.data.energy *= 1-k
            lamp.hide_render = j>8
        # Open up the fill on the table as the camera leaves the water.
        for lamp,power in daylight: lamp.data.energy = power*k*(.72+.28*hand.ease(j,PULL,WIDE))
        p, turn = flight(min(j,22))
        basis = c.rotation_euler.to_matrix()
        R = basis @ turn
        centre = c.location + basis @ p
        fruit.rotation_euler = R.to_euler()
        fruit.location = centre-R@(.86*hand.PIVOT)
        fruit.scale = (.86,)*3 if j<21 else (0.,)*3
    return at


def swimmer(toy, j, attention, bob):
    # Match the pose and tangent of the A1 duck at the close end of the
    # return. The small extra bank comes from the last outgoing swell.
    dt = ARRIVE-j
    # Keep the first glimpse at frame 36 and arrive with the original
    # drift speed. Only the swim between those two cues gets longer.
    u = min(1.,max(0.,dt/(ARRIVE-36)))
    travel = dt*(1-(1-20/(ARRIVE-36))*u*(2-u))
    f = opening.A2_ + travel
    x,y = opening.course(f)
    size = opening.SIZE * opening.BOX
    slip = 1.85*(max(0.,min(32.,travel))/19.5)**1.52
    rock = exp(-((j-39)/4.1)**2)
    z = size*(duck.float_height(f)-duck.DRAFT)+.042*rock*sin((j-37)*.87)
    z += opening.BOX*np.interp(f,*bob)
    p = Vector((*opening.DUCK,LEVEL+z)) + SIDE*(x*size+slip) + AHEAD*(y*size+.22*slip)
    yaw = rad(duck.float_yaw(f)-10-4*rock)
    pitch = 2.2*sin(f*.235-.3) + 2.6*rock*sin((j-38)*.81)
    roll = 2.7*cos(.163*f)+5.1*rock*cos((j-38)*.81)
    toy.act(p,size,yaw,pitch,roll,1,-1,1)
    # Arrive at the exact glance of the A0 plate, then turn back with
    # its reversed tangent. The head stays still through the little roll.
    attention(f-37*(1-hand.ease(j,39,ARRIVE)))
    if j>=CLOSED: toy.root.scale = (0.,)*3


@shot(203, beats=8, light=None, name='J')
def return_home(S):
    table = opening.table_scene(S,clock,eaten=True,steam_time=lambda t:(BEAT*t-END)/FPS)
    table(0.)
    tray = bpy.data.objects['carton-base']
    lid = bpy.data.objects['carton-lid']
    toy = duck.Toy(S)
    attention = opening.attention(S)
    with np.load(opening.TANK+'/layout.npz') as layout:
        height = layout['bob']
        bob = (np.arange(len(height))+int(layout['first']),height)
    fruit = S.piece('durian',base=False)
    toss = falling(S,fruit)
    impact = EYE + DIRECTION.to_track_quat('-Z','Y').to_matrix() @ flight(HIT)[0]
    impact.z = LEVEL
    water = plop.Sea(S,toy,impact,HIT,opening.BOX)
    # Once the lid is down, keep exactly A1's emissive window under it.
    # Even hidden by the lid it affects how Cycles samples the other lights.
    pane, show = opening.window(S,S.insert)
    S.track(pane)
    def closed(t):
        j = round(t*BEAT)
        if j >= CLOSED:
            show(opening.A1_+j-END,1.)
    S.live(closed)
    def at(t):
        j = t*BEAT
        table(t)
        # A1 kicks the tray upwards on opening. Before this lid lands the
        # tray must stay on the table, clear of the live water above it.
        tray.location.z = 0.
        pane.hide_render = j < CLOSED
        if CLOSED <= j <= CLOSED+2:
            # The far rim taps once and settles. A1's own impulse at
            # beat two belongs to the opening only.
            bounce = changi.hop_arc((j-CLOSED)/2)
            changi.seat(lid,.075*bounce,-.20*bounce,.13*bounce)
        if j<ARRIVE:
            # The camera turns gently to A1's final bearing as we pick up
            # the duck. The insert stays below the falling piece until then.
            k = hand.ease(j,30,ARRIVE)
            eye,target,lens = opening.box_look(opening.A2_,LEVEL)
            pos = EYE.lerp(Vector(eye),k)
            direction = DIRECTION.lerp((Vector(target)-Vector(eye)).normalized(),k)
            S.cam(pos,pos+direction,30+(lens-30)*k)
            S.insert.location.z -= 1.09*(1-hand.ease(j,26,49))
        else:
            flight_view = S.C.matrix_basis.copy()
            S.cam(*opening.box_look(lens_clock(j),LEVEL))
            if WIDE < j < 102:
                # In A1 the lid leaves past a moving lens. Bring it back
                # past this lens too, then transfer it to the tray in world
                # space. Otherwise the wide shot reveals the airborne lid
                # halfway down the picture as soon as hide_render turns off.
                transfer = S.C.matrix_basis @ flight_view.inverted()
                weight = 1-hand.ease(j,96,102)
                lid.location = lid.location.lerp(transfer @ lid.location,weight)
                spin = transfer.to_quaternion()
                current = lid.rotation_euler.to_quaternion()
                lid.rotation_euler = current.slerp(spin @ current,weight).to_euler()
        toss(j)
        swimmer(toy,j,attention,bob)
        water.pose(j)
    return at
