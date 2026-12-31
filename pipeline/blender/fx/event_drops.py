"""The same sliding water lenses on both sides of the coverage pass.
Only coordinates and radii leave Cycles. The image never comes here.
"""
from pathlib import Path
import json, math
import numpy as np
from lawn import ss
from film import BEAT,FPS

class Field:
    def __init__(self,settings):
        self.clip = settings['clip']
        rng = np.random.default_rng(settings['seed'])
        n = settings['count']
        x,z = rng.uniform(-.487,.487,n),rng.uniform(.032,.982,n)
        # The middle of the picture stays dry.
        edge = (z>.744)|(x<-.423)|(x>.463)|(z<.091)
        keep = edge|((x<-.29)&(z>.51))|((z>.69)&(rng.random(n)<.09))
        self.x,self.z = x[keep],z[keep]
        n = len(self.x)
        lo,hi = settings['minimum_radius'],settings['maximum_radius']
        self.r = (lo+(hi-lo)*rng.random(n)**2.8)*np.where(edge[keep],1.,.37)
        self.when = rng.uniform(-.05,1.38,n)
        self.mobile = (self.r>.008)&((self.x<-.43)|(self.x>.467)|(self.z>.83))
        self.delay = rng.uniform(.03,.45,n)
        self.travel = np.where(np.abs(self.x)>.43,.54,.105)*rng.uniform(.5,1.,n)

    def sample(self,c,t):
        elapsed = (t-c.at)*BEAT/FPS
        u = ss(self.when+self.delay,self.when+self.delay+.86,elapsed)*self.mobile
        r = self.r*ss(self.when,self.when+.14,elapsed)*ss(c.shut+.42,c.shut+.08,t)
        r *= 1.+.35*self.mobile
        x = c.w*self.x+.0029*np.sin(12*u)
        z = c.h*self.z-u*self.travel
        r *= ss(.01,.05,z)
        return x,z,r,r*(1.06+.63*np.sin(math.pi*u)),u

    def export(self,row,c,f):
        if row['clip']!=self.clip: return
        t = getattr(c,'clock',float)(f/BEAT)
        if not c.at+.30<t<c.shut+.42: return
        x,z,r,h,_ = self.sample(c,t)
        u = x/c.pw+.5
        v = 1.-(z-c.z0)/c.ph
        on = (r>.005)&((u<.09)|(u>.97)|(v<.24)|(v>.94))
        on &= (u>=0.)&(v>=0.)&(u<=1.)&(v<=1.)
        if on.any():
            row['drops'] = np.round(np.stack((u,v,r/c.pw,h/c.ph),1)[on],6).tolist()

def attach(stage):
    path = Path(__file__).with_name('drops')/(str(stage.cfg['n'])+'.json')
    if not path.exists(): return None
    field = Field(json.loads(path.read_text()))
    stage.card_water = field.export
    return field
