"""Rooms, landings and the exposed service ends of the two housing blocks."""
import math
import random
from kit import mat, rgba
from facade_soup import Soup, frame

def plaster(m):
    # Break up vertical expanses of paint. Runoff follows the object through
    # all three rotations on the island. Keep the kit crevice and skin nodes.
    n,l = m.node_tree.nodes, m.node_tree.links
    if n.get('Runoff'): return
    b = n['Principled BSDF'].inputs
    t = n.new('ShaderNodeTexCoord')
    sc = n.new('ShaderNodeVectorMath')
    sc.operation = 'MULTIPLY'
    sc.inputs[1].default_value = (170,170,9)
    l.new(t.outputs['Object'],sc.inputs[0])
    rain = n.new('ShaderNodeTexNoise')
    rain.name = 'Runoff'
    rain.inputs['Scale'].default_value = 1
    rain.inputs['Detail'].default_value = 2
    l.new(sc.outputs[0],rain.inputs[0])
    r = n.new('ShaderNodeMapRange')
    for i,x in enumerate((.46,.745,1.,.849),1): r.inputs[i].default_value=x
    l.new(rain.outputs[0],r.inputs[0])
    h = n.new('ShaderNodeHueSaturation')
    l.new(r.outputs[0],h.inputs['Value'])
    l.new(b['Base Color'].links[0].from_socket,h.inputs['Color'])
    l.new(h.outputs[0],b['Base Color'])
    b['Roughness'].default_value=.75
    b['Specular IOR Level'].default_value=.24

def light_field(name, base, warmth, top, k):
    """Two vertex channels per room. U is colour temperature and V is
    falloff from the ceiling. Night still comes from the film's group."""
    m=mat('hdb-'+name,base,rough=.78,ao=0,spec=.17,glow=warmth,night_glow=k)
    n,l=m.node_tree.nodes,m.node_tree.links
    if n.get('Room values'): return m
    b=n['Principled BSDF'].inputs
    uv=n.new('ShaderNodeUVMap')
    uv.name='Room values'
    uv.uv_map='UVMap'
    parts=n.new('ShaderNodeSeparateXYZ')
    l.new(uv.outputs[0],parts.inputs[0])
    mix=n.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=rgba(warmth)
    mix.inputs[2].default_value=rgba(top)
    l.new(parts.outputs[0],mix.inputs[0])
    l.new(mix.outputs[0],b['Emission Color'])
    scale=n.new('ShaderNodeMath')
    if name=='inside': scale.name='rooms'  # shots/ride.sunset()
    scale.operation='MULTIPLY'
    l.new(parts.outputs[1],scale.inputs[0])
    l.new(b['Emission Strength'].links[0].from_socket,scale.inputs[1])
    l.new(scale.outputs[0],b['Emission Strength'])
    m.cycles.emission_sampling='NONE'
    return m

def materials(M):
    for m in (M['wall'], M['trim'], M['grey'], *M['pink'], *M['bow'], *M['tow']): plaster(m)
    M['room']=light_field('inside','#484640','#FFA35F','#D8F2FF',1.)
    M['wash']=light_field('corridor','#EADFCF','#FFD6A8','#ECF6FF',1.)
    M['reflection']=mat('hdb-smoked','#213D49',rough=.13,coat=.45,coat_rough=.08,ao=0,var=.36,metal=.26)
    M['pane']=mat('hdb-clear','#3B5962',rough=.12,coat=.6,metal=.34,alpha=.16,ao=0)
    M['lift']=mat('hdb-landing','#39505B',rough=.21,coat=.5,metal=.33,ao=0,glow='#F8E5BF',night_glow=.36)
    M['joint']=mat('hdb-caulk','#908579',rough=.84,spec=.15,ao=0)
    M['edge']=mat('hdb-reveal','#D5C9B7',rough=.83,spec=.2,ao=0)
    M['screen']=mat('hdb-television','#2A3947',rough=.25,ao=0,glow='#6EAFFF',night_glow=1.3)
    m=M['screen']
    if not m.node_tree.animation_data:
        power=m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].links[0].from_node
        power.name='rooms'
        power.inputs[1].driver_add('default_value').driver.expression='1.32+.23*sin(frame*.69)+.15*sin(frame*1.039)'
        m.cycles.emission_sampling='NONE'
    M['tube']=mat('hdb-fluorescent','#F0EBE1',rough=.54,ao=0,glow='#F1F6FF',night_glow=4.7)
    M['tube'].cycles.emission_sampling='NONE'

def field(s,fr,u0,u1,z0,z1,d,m,hue,values):
    s.poly([fr.p(a,b,d) for a,b in ((u0,z0),(u1,z0),(u1,z1),(u0,z1))],
           m,fr.n,uv=[(hue,v) for v in values])

class Housing(Soup):
    def __init__(self,seed,M):
        super().__init__(seed)
        self.detail=random.Random(seed+130)
        self.paint=M
        self.occupied=self.count=self.warm=0

    def window(self,fr,u0,u1,v0,v1,dep,wall,glass,ch=.003,split=1,bar=None,d=0.,sill=None,wob=.012,rows=1):
        if glass != self.paint['gl']:
            return super().window(fr,u0,u1,v0,v1,dep,wall,glass,ch,split,bar,d,sill,wob,rows)
        super().window(fr,u0,u1,v0,v1,dep,wall,glass,ch,0,None,d,sill)
        self.room(fr,u0,u1,v0,v1,d-dep,split)

    def room(s,fr,a,b,z,t,d,n):
        M=s.paint
        q=s.detail
        w,h=b-a,t-z
        lit=q.random()<.44
        s.count+=1
        s.occupied+=lit
        # Wobble the glass just as in the original library, retaining its
        # seeded cloth and potted plants. One light decision per room.
        for i in range(n):
            x,y=a+w*i/n,a+w*(i+1)/n
            s.poly([fr.p(u,v,d) for u,v in ((x,z),(y,z),(y,t),(x,t))],
                   M['pane' if lit else 'reflection'],fr.n,wob=.012)
            if i: s.plain(fr,M['al'],x-.0009,x+.0009,z,t,d+.0014)
        s.plain(fr,M['al'],a,b,t-.0013,t,d+.0010)
        if q.random()<.48: s.plain(fr,M['al'],a,b,t-.22*h,t-.22*h+.0011,d+.0016)
        if d>0:  # Exterior frame enclosing the depth of the sliding light
            for x in (a,b):
                s.poly([fr.p(x,z,0),fr.p(x,z,d),fr.p(x,t,d),fr.p(x,t,0)],M['edge'])
            s.poly([fr.p(a,t,0),fr.p(a,t,d),fr.p(b,t,d),fr.p(b,t,0)],M['trim'])
        if not lit: return
        far=d-min(w*.36,.014)
        # Approximately 2700–3200 K tungsten for six households in ten.
        # The remainder are soft white with a few daylight kitchens.
        temperature=q.random()
        s.warm+=temperature<.60
        hue=q.uniform(.004,.106) if temperature<.60 else q.uniform(.23,.39) if temperature<.87 else q.uniform(.73,.96)
        gain=q.uniform(.62,2.58)
        # Four returns make the side-on view parallax. A darker skirting
        # line, a half-drawn curtain and a small ceiling fixture sit inside.
        corners=[(a,z),(b,z),(b,t),(a,t)]
        for i,(x,y) in enumerate(corners):
            u,v=corners[(i+1)%4]
            k=[.14,.46,.88,.39][i]*gain
            s.poly([fr.p(x,y,d),fr.p(u,v,d),fr.p(u,v,far),fr.p(x,y,far)],
                   M['room'],uv=[(hue,k*f) for f in (.66,.66,1,1)])
        field(s,fr,a,b,z,t,far,M['room'],hue,[gain*f for f in (.28,.38,1.06,.82)])
        if q.random()<.80:
            side=q.choice((-1,1))
            end=a if side==1 else b
            width=w*q.uniform(.12,.53)
            for j in range(4):
                x=end+side*width*j/4
                k=(.22,.38,.26,.43)[j]*gain
                field(s,fr,x,x+side*width/4,z,t,d-.0017,M['room'],hue,[k*.58,k*.52,k,k*1.21])
        x=a+w*q.uniform(.32,.66)
        field(s,fr,x-w*.14,x+w*.14,t-h*.19,t-h*.092,d-.0026,M['room'],hue,[gain*3.7]*4)
        if q.random()<.055:
            s.plain(fr,M['screen'],a+w*.13,a+w*.59,z+h*.06,z+h*.4,far+.0007)
        elif q.random()<.43:
            s.plain(fr,M['dark'],a+w*.39,b,z,z+h*q.uniform(.09,.31),far+.0007)

    def done(self,name,loc):
        print('ROOMS',name,self.occupied,self.count,"warm",self.warm,flush=True)
        return super().done(name,loc)

def landing(s,fr,u,z,d,reach,width,level=1.):
    """A recessed fluorescent and its diffuse pool on the common wall."""
    M=s.paint
    a,b=max(0,u-width),min(fr.w,u+width)
    half=min(width*.19,.018)
    def pool(x,v):
        dx=(x-u)/width
        return level*(.06+.73*math.exp(-dx**2*4.4-(v/.036)**2))
    for i in range(8):
        x,y=a+i*(b-a)/8,a+(i+1)*(b-a)/8
        for t,r in ((-.055,-.023),(-.023,0)):
            field(s,fr,x,y,z+t,z+r,d+.00025,M['wash'],.87,
                  [pool(x,t),pool(y,t),pool(y,r),pool(x,r)])
    s.bar(fr,u-half-.002,u+half+.002,z-.002,z+.002,d+reach-.004,d+reach+.004,M['ink'],.0006)
    s.bar(fr,u-half,u+half,z-.005,z-.001,d+reach-.003,d+reach+.003,M['tube'],.0007)

def stack(s,fr,u,step,n,cap=0.):
    """Clamped drain with a distinct scupper at every floor."""
    M=s.paint
    s.rod(fr.p(u,max(-fr.o[2],-.082),.006),fr.p(u,step*n+cap,.006),.0032,M['pipe'],7)
    for j in range(n):
        v=j*step+.012
        s.rod(fr.p(u,v,.006),fr.p(u,v+.0035,.006),.0042,M['joint'],7,caps=False)
        s.bar(fr,u-.004,u+.004,v-.0008,v+.004,-.001,.004,M['edge'],.0004)

def chute(s,fr,x,step,n):
    M=s.paint
    s.bar(fr,x-.015,x+.015,-.078,step*n+.031,-.002,.018,M['edge'],.0014)
    s.bar(fr,x-.017,x+.017,step*n+.03,step*n+.037,-.002,.020,M['trim'],.0012)
    for i in range(n):
        a=step*i
        s.plain(fr,M['joint'],x-.014,x+.014,a,a+.0015,.0184)
        if i%3==0:
            s.plain(fr,M['ink'],x-.008,x+.008,a+.043,a+.052,.0184)
            for j in range(2): s.plain(fr,M['pipe'],x-.008,x+.008,a+.045+j*.003,a+.046+j*.003,.0189)
    s.bar(fr,x-.018,x+.018,-.11,-.064,0,.024,M['ink'],.001)
    for j in range(6): s.plain(fr,M['al'],x-.014,x+.014,-.104+j*.006,-.101+j*.006,.0243)

def side_wing(s,fr,step,n):
    M=s.paint
    # Service bays. Long, thin slab shadows are visible even past Jewel.
    stack(s,fr,.082,step,n)
    chute(s,fr,.145,step,n)
    for i in range(n):
        z=i*step
        s.plain(fr,M['joint'],0,fr.w,z,z+.0023,.0004)
        s.plain(fr,M['trim'],0,fr.w,z+.0023,z+.004,.00045)
        s.bar(fr,.012,.071,z+.022,z+.027,-.001,.012,M['trim'],.0009)
        s.bar(fr,.009,.074,z+.059,z+.062,-.001,.008,M['trim'],.0006)
        s.bar(fr,.094,.125,z+.024,z+.029,-.001,.009,M['edge'],.0006)
        if i%3==1:
            s.bar(fr,.004,.073,z+.001,z+.020,-.002,.002,M['pink'][1+i%2],.0007)
        else:
            s.bar(fr,.09,.125,z-.001,z+.002,-.001,.015,M['edge'],.0007)
    # Return to the end of the splayed gallery. Its lower half is
    # plaster, the upper half is recessed on the access floors.
    end=frame((.375,-.06),(.37,0),fr.o[2],fr.o[2]+fr.h)
    for i in range(n):
        z=i*step
        if i%3==1:
            s.bar(end,0,end.w,z-.01,z+.030,-.009,.001,M['pink'][1+i%3],.0015)
            s.bar(end,0,end.w,z+.030,z+.033,-.009,.004,M['trim'],.0008)
            s.bar(end,.002,.035,z+.065,z+.069,-.025,-.021,M['tube'],.0006)
        else:
            s.plain(end,M['wall'],0,end.w,z,z+step)
            s.plain(end,M['edge'],0,end.w,z,z+.0018,.0004)
            s.bar(end,.006,.052,z+.028,z+.057,0,.003,M['ink'],.0007)
            for k in range(5):
                v=z+.03+k*.005
                s.plain(end,M['al'],.006,.052,v,v+.002,.0034)
        s.bar(end,end.w-.005,end.w,z,z+step,-.008,.004,M['trim'],.0006)
    s.bar(end,.001,end.w-.001,fr.h,fr.h+.091,-.011,.001,M['pink'][2],.0018)

def lift_return(s,x,y,base,top,step,n):
    """Stacked borrowed lights in the stair-side return of the lift shaft."""
    M=s.paint
    fr=frame((x,y),(x,0),base,top)
    # Alternating dark fixed glass and the fronts of the access galleries.
    s.bar(fr,.012,.050,0,fr.h,-.002,.003,M['ink'],.0007)
    for a in (.009,.050):
        s.bar(fr,a,a+.004,0,fr.h,-.001,.008,M['edge'],.0008)
    for j in range(n):
        v=j*step
        acc=j%3==1
        s.plain(fr,M['reflection'],.013,.05,v+.005,v+step-.005,.0033)
        if acc:
            field(s,fr,.014,.049,v+.014,v+step-.009,.0037,M['wash'],.82,(.14,.12,.82,.96))
            s.plain(fr,M['tube'],.018,.042,v+step-.015,v+step-.010,.0040)
        else:
            s.plain(fr,M['lift'],.015,.032,v+.025,v+step-.012,.0037)
        s.bar(fr,.007,.055,v-.004,v+.005,.001,.009,M['grey'],.0009)
        s.plain(fr,M['al'],.031,.033,v+.006,v+step-.005,.0043)
        s.plain(fr,M['joint'],.056,.117,v,v+.0026,.0008)
        s.plain(fr,M['edge'],.056,.117,v+.0026,v+.0042,.0008)
        if acc:
            s.bar(fr,.054,.113,v+.060,v+.065,-.001,.018,M['trim'],.0007)
            s.bar(fr,.055,.106,v+.055,v+.060,.004,.013,M['tube'],.0008)
    for j in range(5):
        z=fr.h+.049+j*.008
        s.bar(fr,.02,.107,z,z+.004,.002,.006,M['ink'],.0006)
