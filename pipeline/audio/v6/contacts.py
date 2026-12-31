"""Events in the approved takes, and water on the camera housing."""
import json
from dataclasses import replace
from mixclock import (v, np, amp, R, F, P, ROOT, at, sec, rms, curve, seed,
                      textures, fade, envelope, stereo)
from session import read
from reprint import local

# Exposed pictures in the FILM at 60 Hz. The 8-picture head of the
# source file is not on the film clock. Duration comes from the GL2 bake.
GLASS = {'duck': ('A2',184-8), 'mouth': ('H',36), 'falls': ('I',7)}


def tuck(m):
    # Redo only the short overlap of the original cat and the earlier one.
    # Keep all the other rain, including the drip from the strap at 18.66.
    cues=[c for c in read() if c.section=='D' and c.beat<19.5]
    orig=next(c for c in cues if c.key=='tuck')
    new=replace(orig,beat=18.92)
    i,x,_=local(cues,'D')
    _,y,_=local([new if c==orig else c for c in cues],'D')
    a,b=new.i,orig.i+orig.n+sec(.115)
    ref=x[a-i:b-i]
    clip=m.y['sfx'][a:b]
    ok=abs(ref)>.035
    gain=np.median(clip[ok]/ref[ok])
    assert np.max(abs(clip-ref*gain)) < .000005
    difference=(y[a-i:b-i]-ref)*gain
    difference[-960:]*=np.cos(np.linspace(0,np.pi/2,960))[:,None]**2
    clip+=difference
    m.mark('sfx',a,a+new.n,'猫缩身','移动原布料摩擦，提前 0.10 拍，保留卡片和雨声')
    return new


def shoe(m):
    # The two card sounds in v5 were ordinary hinges. Keep them and
    # v0737 on takeoff. Add a single rounded contact from the seat.
    seed('bench pop')
    t=v.time(.145)
    body=np.sin(v.bend(t,454,.55,.014))*np.exp(-t/.032)
    skin=v.puff(t,770,3870,.013,.001)
    felt=v.filt(v.air(t,180,725),650,'low')*np.exp(-t/.043)
    p=body+.49*skin+.19*felt
    z=stereo(rms(p*fade(t,.0014,.049),-25),-.18)
    v.space(z,.108,.106,430,3810)
    m.add('sfx',at('A3',3.5),z,'黄鞋冒头','空凳，软弹一下，原起跳和落地不动')


def gel(m):
    seed('blue gel')
    t=v.time(.45)
    y=v.bus(len(t))
    # Dense gel traps air. The small resonances are short and staggered.
    for q,hz,p in [(0,1520,-.58),(.056,1910,.17),(.108,1240,.68),(.127,2180,-.34),
                   (.17,1730,.26),(.206,2420,-.66),(.264,1050,.39),(.35,1630,.53),
                   (.386,2130,-.25)]:
        u=v.time(.063)
        b=np.sin(v.bend(u,hz,.67,.009))*np.exp(-u/.012)*fade(u,.0015,.022)
        v.sumat(y,sec(q),b,v.U(.36,.78),p)
    y+=.22*textures.bubbles(.45,31,980,2900,.89)
    y=rms(y*envelope(len(y),.011,.026),-32)
    m.add('sfx',sec(56.80),y,'蓝胶气泡','小泡在胶里上浮')
    t=v.time(.137)
    p=v.bend(t,571,.39,.032)
    core=(np.sin(p)+.41*np.sin(1.99*p)+.20*np.sin(3*p))
    edge=.18*v.air(t,580,2640)*np.exp(-t/.021)
    b=(core+edge)*fade(t,.008,.059)*np.exp(-t/.036)
    m.add('sfx',sec(57.105),stereo(rms(b,-24.5),-.51+.96*np.minimum(1,t/.076)),
          '大泡掠镜','低声部在 57.12 秒经过中央')


def bead(hz,d=.073):
    t=v.time(d)
    q=v.bend(t,hz,.69,.005)
    glass=np.sin(q)+.21*np.sin(1.86*q)
    cap=v.puff(t,1640,6680,.008,.0009)
    wet=glass*np.exp(-t/.012)+.67*cap
    return wet*fade(t,.001,.021)


def glass(m,key):
    take,f=GLASS[key]
    i=at(take)+f*F
    data=json.loads((ROOT/'assets/v2/lens'/key/'index.json').read_text())
    assert data['fps']==60 and data['first']==0
    frames=data['frames']
    n=len(frames)*F
    t=np.arange(n)/R
    cover=np.interp(t*60,[r['frame'] for r in frames],[r['coverage'] for r in frames])
    seed('housing/'+key)
    # Water on a thin shell: a small close knock, pressure and dry, short
    # low-passed reflections. The hall and the open jet live on a wider bus.
    near=v.bus(n)
    if key=='duck':
        # The v5 slap is at 6.233333. Reinforce the same gesture and
        # keep the two earlier wet ticks on the measured wet edge.
        for delay,hz,side in [(0,2450,-.45),(.012,1730,-.12)]:
            v.sumat(near,sec(delay),bead(hz),.108,side)
        front=cap=2*F
        original=textures.make('lens')
        v.sumat(near,front,v.filt(original,[160,3200]),.176,-.07)
        drops=[(.266,-.64),(.367,.32),(.49,-.27),(.663,.62),(.819,.17),
               (1.006,-.72),(1.238,.45),(1.518,-.41),(1.72,.62)]
        sheet_end=.41
    elif key=='mouth':
        # First wet edge H 36/60. The thickest spray at H 1.36–1.43
        # hits just after the lens comes through the mouth at H 1.30.
        cap=round(1.36*P)-f*F
        front=0
        drops=[(.19,.18),(.255,-.21),(.39,.54),(.451,-.68),(.626,.81),
               (.802,-.89),(.941,.65),(1.165,-.83)]
        sheet_end=.52
    else:
        # I frame 7 is the leading edge of the curtain. It is only
        # 4.67 ms from edge to centre here, not 3 more frames.
        cap=round(.26*P)-f*F
        front=0
        drops=[(.177,-.49),(.281,-.14),(.34,.41),(.544,.61),(.75,-.39),
               (.899,-.26),(1.072,.38),(1.297,.24),(1.471,-.65)]
        sheet_end=.397
    u=v.time(.151)
    contact=v.thump(171,.151,1.62)+.58*v.puff(u,297,2530,.017,.002)
    if key!='duck':
        # A fine wet leading edge precedes the slap. The *external*
        # jet is gone by H 1.95 / I .31. Surface water then drains.
        v.sumat(near,0,bead(1940 if key=='mouth' else 1530),.083,-.07)
        if key=='falls':
            contact*=np.exp(-u/.017)
    v.sumat(near,cap,contact,.114 if key!='duck' else .095)
    for side in (-1,1):
        sheet=v.time(sheet_end)
        z=textures.grains(13,.58,1.79,sheet_end,(.022,.047),241,(.43,.91),(160,3080))
        wet=z.mean(axis=1)+.12*v.air(sheet,214,1130)
        if key=='mouth':
            pan=side*(.035+.91*(sheet/sheet_end)**.78)
        elif key=='falls':
            pan=side*(.67-.47*sheet/sheet_end)
        else:
            pan=side*(.33+.23*np.sin(sheet*12))-.085
        coat=(.12+cover[front:front+len(wet)]**.67)*fade(sheet,.017,.116)
        v.sumat(near,front,rms(wet,-29 if key!='duck' else -32)*coat,1,pan)
    for q,pan in drops:
        gain=amp(curve(q,(0,-17.5),(.43,-18.1),(.92,-20),(1.8,-25.5)))
        if key!='duck': gain*=.81
        v.sumat(near,sec(q),bead(v.U(1140,3130)),gain,pan)
    # Tiny sidewall reflections: no room carried on the housing itself.
    for lag,g in [(86,.092),(153,-.073)]:
        near[lag:]+=g*near[:-lag,::-1]
    # Momentarily take the edge off the outside world, in proportion
    # to the actual area covered by water, with no trigger at the edits.
    pressure=np.sqrt(cover)*fade(t,.035,.12)
    for k,loss in [('sfx',.47),('field',.26),('music',.18)]:
        z=m.y[k][i:i+n]
        if np.any(z):
            z+= (v.filt(z,1880,'low')-z)*(loss*pressure[:,None])
    near*=envelope(n,.0006,.036)
    title={'duck':'小鸭拍镜','mouth':'狮口向外甩水','falls':'瀑布从上淌下'}[key]
    m.add('sfx',i,near,title,f'保护壳近声，{len(frames)} 帧，按 GL2 覆盖率开合')
    end={'duck':i+cap+sec(.051),'mouth':at('H',1.43),'falls':at('I',.31)}[key]
    m.mark('sfx',i+cap,end,title+' · 拍水','近处水膜接触')
    m.mark('sfx',i+front,i+front+sec(sheet_end),title+' · 排水','薄水流散开')
    m.mark('sfx',i+sec(drops[0][0]),i+n,title+' · 余滴',f'{len(drops)} 滴')
