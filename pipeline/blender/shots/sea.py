"""Shot 6 water proof. The rig is a private copy of duck.interlude
so both artists can work independently. All water comes from fx.sea.
./r sea-6 strip     ./r sea-6 test 0,2,3,3.14,3.21,3.29,3.43,3.71,4.3
"""
from math import sin, cos, radians as rad
import math
from mathutils import Vector, Euler
from film import BEAT, mixv
from kit import light
from fx.duck import (Toy, DRAFT, PRELUDE, course, coords, landfall, float_height,
                     float_yaw, ease, pose, delay_gardens)
import bpy
import numpy as np
from film import shot, finish, GLOW  # lawn.lay reads the caller's lighting schedule
import changi
import island
from fx import sea


@shot('swim', beats=5, light=None, name='sea-6')
def test_swim(S):
    # The city builder would also import every house, road, tree and tile.
    def beach(skip=()):
        S.objs = [island.ground(),island.water()] + island.tiles()
        return S.objs
    S.city = beach
    play = opening(S,getattr(changi,'city_rise',changi.rise),changi.LOW)
    play(0.)
    bpy.context.view_layer.update()
    S.cfg = dict(S.cfg, n='6')
    finish('dawn',stage=S)
    # Use the same scanned grass and beach. No need to plant a city.
    import lawn
    lawn.lay([(S.C.matrix_world.copy(), S.C.data.lens)],'6',S)
    # Skip the full city dressing in film.make for this proof.
    bpy.data.objects['ground'].name = 'beach'
    return play


def interlude(S, start_beat, low, water_fx=sea.Breakthrough):
    origin_eye,aim,lens = low
    direction = Vector(aim)-Vector(origin_eye)
    forward = direction.xy.to_3d().normalized()
    right = Vector((forward.y,-forward.x,0.))
    heading = math.atan2(right.y,right.x)
    # Approach the near beach along the sightline of shot 5.
    # Find the first stretch of lawn behind the beach, not an islet.
    # This keeps the launch under the toy through restagings of the crane.
    ground = bpy.data.objects['ground']
    v = coords(ground)
    shore = np.empty(len(v),'f4')
    ground.data.attributes['shore'].data.foreach_get('value',shore)
    rel = v[:,:2] - np.asarray(origin_eye[:2],'f4')
    lateral = rel[:,0]*right.x + rel[:,1]*right.y
    along = rel[:,0]*forward.x + rel[:,1]*forward.y
    beach = (abs(lateral)<.035) & (along>0) & (shore>.71) & (v[:,2]>.19)
    origin = Vector(origin_eye).xy.to_3d() + forward*float(along[beach].min())
    size = .54
    distance = size*2.22*lens/(36*.5625*.503)
    # Keep the waterline at about 72% to clear the ships during the hold.
    slope = direction.z / direction.xy.length
    h = (.216*36/lens - slope)/(1+.216*36/lens*slope)
    near_eye = origin-forward*distance + Vector((0,0,distance*h))
    toy = Toy(S)
    shore = landfall(S,ground,origin,start_beat)
    waves = water_fx(ground,bpy.data.objects['water'],toy,origin,right)
    # A low card warms the cheek and a kicker catches the crown.
    bounce = light('AREA',origin-right*2.7-forward*1.8+Vector((0,0,1.76)),
                   origin+Vector((0,0,.45)), k=12, size=2.6, color=(1.,.72,.48))
    edge = light('AREA',origin+right*.94+forward*1.4+Vector((0,0,1.95)),
                 origin+Vector((0,0,.51)), k=18, size=1.6, color=(1.,.70,.40))
    edge.visible_glossy = False
    S.track(bounce,edge)
    # The city's coastal shadow pass can see the duck at a different
    # position on a single-frame test. Keep the toy self-shadowing.
    shadows = [o for o in toy.root.children_recursive if o.visible_shadow]
    def live(t):
        for o in shadows: o.visible_shadow = True
        f = (t-start_beat)*BEAT
        waves(f)
        # On the push the toy covers a quarter of a frame per exposure.
        # A short shutter keeps the bill legible. Normal by the city cue.
        shutter = S.cfg['blur'] or .5
        action = ease(40,43,f)*(1-ease(47,54,f))
        bpy.context.scene.render.motion_blur_shutter = shutter*(1-.93*action)
    S.live(live)
    def at(t):
        f = (t-start_beat)*BEAT
        shore(f)
        # No tilt or change of lens at the join. Only the eye moves back.
        if f < 56:
            eye = Vector(mixv(near_eye,origin_eye,ease(43,56,f)))
            S.cam(eye, eye+direction, lens)
            S.C.data.clip_end = 5000
        bounce.data.energy = 74*(1-ease(45,58,f))
        edge.data.energy = 24*(1-ease(45,56,f))
        dx,dy = course(f)
        x,y = dx*size,dy*size
        z = size*(float_height(f)-DRAFT) + waves.heave(f)
        z += (.22-z)*ease(41,44,f)
        free = max(0.,min(f,58)-44)
        # Keep rising clear of the lens as it pulls back. A brief push
        # through the first airborne exposure precedes the ballistic arc.
        z += 1.475*free-.018*free**2-.902*ease(0,1,free)
        x += .136*free
        y += .205*free
        yaw = float_yaw(f) - 10*free
        pitch = 2.2*sin(min(f,29)*.235-.3) + pose(f,(28,0),(34,-3),(42,-3),(44,4)) + 25*free
        bank = 2.7*cos(.163*min(f,34)) + 9*free
        look = pose(f,(-3,1),(14,17),(27,-5),(29,-5),(34,24),(42,24),(46,0))
        dip = pose(f,(0,-1),(16,3),(27,0),(29,0),(34,-23),(42,-23),(45,5),(49,1))
        slope = pose(f,(0,1),(14,-2),(28,0),(34,11),(42,11),(46,0))
        give = pose(f,(28,0),(31,.27),(34,0),(42,0),(44,.88),(46,-.65),(49,0))
        squeeze = pose(f,(41,1),(43,.81),(44,.77),(45,1.115),(47,.965),(49,1))
        p = origin + right*x + forward*y + Vector((0,0,z))
        # Tumble around the centre of the toy, not the contact point.
        pivot = Vector((-.08,0.,.74))*size
        turn = Euler((rad(bank),rad(pitch),heading+rad(yaw)))
        p += (pivot-turn.to_matrix()@pivot)*ease(0,1,free)
        toy.act(p,size,heading+rad(yaw),pitch,bank,look,dip,slope,give,squeeze)
        if f>=56: toy.root.scale = (0.,0.,0.)
    return at


def opening(S, rise, low, city_time=None):
    """The proof keeps a four-beat lead. The integrated city can run its
    own clock. Only the callbacks created by rise use the city clock."""
    from functools import partial
    clock = city_time or (lambda t: t-PRELUDE)
    first = len(S.lives)
    ascent = rise(S)
    live = S.lives[first:]
    S.lives[first:] = [lambda t, fn=fn: fn(clock(t)) for fn in live]
    swim = interlude(S,0,low,water_fx=partial(sea.Breakthrough,city_time=city_time))
    delay_gardens(S)
    def at(t):
        ascent(clock(t))
        swim(t)
    return at
