"""Bake seekable numerical glass surfaces on CUDA, without any picture input.
    $SIM_PYTHON -u glass.py duck
Coordinates, velocities and radii below are in 1080x1920 pixels / 60 Hz tick.
A GL2 pass stores water heights, separating the convex caps from the film.
Lighting, focus, Snell refraction and the shutter are evaluated on the plate.
"""
import argparse
from dataclasses import dataclass
import json
from math import cos, exp, hypot, pi, sin, sqrt
import os
from pathlib import Path
import struct
import time
import zlib

os.environ['CUPY_GPU_MEMORY_LIMIT'] = '5000000000'
import numpy as np
import cupy as cp
from cupyx.scipy.ndimage import gaussian_filter

W, H = 720, 1280
LENGTH = dict(duck=108, mouth=78, falls=96)
SEEDS = dict(duck=412, mouth=173, falls=817)


@dataclass
class Bead:
    x: float
    y: float
    r: float
    u: float
    v: float
    birth: float
    phase: float
    release: float
    death: float
    walked: float = 0.
    shed: float = 0.


class Spray:
    """Track the drops on glass, including pinning, collection and satellites."""
    def __init__(self, mode):
        self.mode = mode
        self.rng = g = np.random.default_rng(SEEDS[mode])
        self.beads = []
        self.wakes = []
        self.merges = 0
        if mode == 'duck':
            # The front of the fan throws individual blobs ahead of the film.
            # Locations are where the spray would stop after impact drag.
            for x,y,r,release in [
                (83,841,46,21), (132,1040,24,45), (209,757,19,69),
                (351,833,35,12), (552,707,33,12), (613,612,14,28),
                (768,751,21,32), (912,630,52,24), (996,748,24,18),
                (877,1145,40,39), (955,1417,55,22), (260,1245,39,18),
                (484,1034,23,13), (684,1454,28,18), (735,991,35,19),
                (112,1410,31,35), (74,1580,16,56), (450,1645,40,15)]:
                self.impact(x,y,r,release)
            for _ in range(97):
                x = g.uniform(-25,1100)
                y = g.uniform(570,1690) - .12*x
                r = 3+g.random()**2.45*(15 if y<650 else 25)
                self.impact(x,y,r,g.uniform(10,57))
        elif mode == 'falls':
            for i in range(16):
                x = (i%4)*295+g.uniform(35,205)
                y = (i//4)*430+g.uniform(140,482)
                r = g.uniform(16,55) if i%3 else g.uniform(7,20)
                self.add(x,y,r,0,3,g.uniform(7,12),g.uniform(20,50),g.uniform(63,97))
        else:
            for _ in range(69):
                theta = g.uniform(0,2*pi)
                a = g.uniform(110,840)
                x,y = 540+a*cos(theta),990+a*sin(theta)
                r = 5+35*g.random()**2
                t = g.uniform(4,32)
                self.add(x,y,r,5*cos(theta),5*sin(theta),t,t+g.uniform(2,15),g.uniform(48,78))

    def impact(self,x,y,r,release):
        g = self.rng
        u,v = (x-320)*.09+g.uniform(-11,19), -g.uniform(69,137)
        birth = g.uniform(-.35,2.7)
        # Drag exponent of .49/tick. Advance in half frames.
        life = min(108, g.uniform(65,112) if abs(x-540)>245 else g.uniform(36,65))
        self.add(x-2.31*u,y-2.31*v,r,u,v,birth,release,life)

    def add(self,x,y,r,u,v,t,release,death):
        self.beads.append(Bead(x,y,r,u,v,t,self.rng.uniform(0,2*pi),release,death,
                               shed=self.rng.uniform(.6,2.4)*r))

    def step(self,t):
        dt = .5
        g = self.rng
        live,stored = [],[]
        for p in self.beads:
            if p.birth>t:
                stored.append(p)
                continue
            if t>=p.death or p.r<1.3:
                continue
            age = t-p.birth
            phase = p.phase
            mobile = max(0.,min(1.,(t-p.release)/5)) * min(1.,(p.r/31)**2)
            lateral = 3*sin(.012*p.y+phase)+1.6*cos(.033*p.y+3*phase)
            if self.mode=='mouth':
                # The slipstream accelerates the drops outwards from the jet.
                dist = max(48,hypot(p.x-540,p.y-990))
                k = (.09+.91*mobile**.45)*(1+min(1.,age/33))*4.5/dist
                ax,ay = k*(p.x-540),k*(p.y-990)+.52
            elif self.mode=='falls':
                ax = mobile*(2.3+.65*sin(t*.12))+.14*cos(.57*age+phase)
                ay = mobile*3.4+.35
            else:
                ax,ay = 0,4.3*mobile+.09
            x,y = p.x,p.y
            p.x += p.u*dt
            p.y += p.v*dt
            if p.y>2080 or p.y<-110 or p.x<-110 or p.x>1190:
                continue
            drag = .49 if t<p.release else .13
            p.u = p.u*exp(-max(.21,drag)*dt)+(ax+mobile*lateral*.68)*dt
            p.v = p.v*exp(-drag*dt)+ay*dt
            ds = hypot(p.x-x,p.y-y)
            if ds>2.3 and age>5 and p.r>12:
                # Unequal necks thin and snap, trapping pearls between dry gaps.
                p.walked += ds
                w = p.r*(.155+.052*sin(.052*y+phase)) * min(1.,ds/7)
                self.wakes.append((t,x,y,p.x,p.y,w,phase))
                if p.walked>p.shed:
                    p.walked = 0
                    p.shed = g.uniform(1.25,3.35)*p.r
                    r = w*g.uniform(.62,1.42)
                    # Deposit at the receding end, clear of the parent nose.
                    lag = 1.28*p.r/ds
                    bx,by = x-lag*(p.x-x),y-lag*(p.y-y)
                    stored.append(Bead(bx,by,r,0,0,t,phase,150,min(LENGTH[self.mode],t+g.uniform(14,42))))
                    p.r = max(0,p.r**3-r**3)**(1/3)
                p.r *= exp(-.00014*ds)
            for q in live:
                if abs(q.y-p.y)>p.r+q.r or hypot(p.x-q.x,p.y-q.y)>.85*(q.r+p.r):
                    continue
                # Coalesce by volume, carrying the momentum of both parents.
                m = p.r**3+q.r**3
                b = p.r**3/m
                for key in ('x','y','u','v'):
                    setattr(q,key,getattr(q,key)*(1-b)+getattr(p,key)*b)
                q.r = m**(1/3)
                q.release = min(q.release,p.release)
                q.death = max(q.death,p.death)
                self.merges += 1
                break
            else:
                live.append(p)
        self.beads = live+stored
        self.wakes = [q for q in self.wakes if t-q[0]<8]
        caps = []
        for p in live:
            age = t-p.birth
            tail = max(0,min(1.,(min(p.death,LENGTH[self.mode])-t)/21))
            r = p.r*min(1.,.26+age*.57)*tail**.82
            if r<1.45: continue
            speed = hypot(p.u,p.v)
            stretch = min(.84,.014*speed)
            # Damped quadrupolar oscillation after landing.
            pulse = (.20*exp(-age*.12)+.035)*sin(1.13*age+p.phase)
            a = max(.64,1+stretch+pulse)
            ux,uy = p.u/(speed+1e-6),p.v/(speed+1e-6)
            if speed<1.: ux,uy = 0.,1.
            caps.append((p.x,p.y,ux,uy,r/sqrt(a),r*a,p.phase,.55+.075*sin(p.phase*2),
                         min(1.,speed/20),t))
        for birth,x,y,x1,y1,w,phase in self.wakes:
            w *= max(0.,1-((t-birth)/(5+2*sin(phase+.054*y)))**1.45)
            w *= min(1.,(LENGTH[self.mode]-t)/8)
            if w<1.15: continue
            d = hypot(x1-x,y1-y)
            caps.append(((x+x1)*.5,(y+y1)*.5,(x1-x)/d,(y1-y)/d,w,w+.76*d,
                         phase,.32,.27,t))
        return np.asarray(caps,'f').reshape(-1,10)

CUDA = r"""
// 4/3 sample per image pixel. A pass integrates 2x2 samples before encoding.
#define W 1440
#define H 2560
__device__ float sat(float x){return fminf(fmaxf(x,0.f),1.f);}
__device__ float sq(float x){return x*x;}
__device__ float ss(float a,float b,float x){
    float t=sat((x-a)/(b-a)); return t*t*(3-2*t);
}
__device__ float hash2(int i,int j){
    unsigned k=(unsigned)i*34286629u+(unsigned)j*73140391u;
    k^=k>>16; k*=0x7feb352dU; k^=k>>15; k*=0x846ca68bU; k^=k>>16;
    return (float)k*4.656612873e-10f-1;
}
__device__ float n(float x,float y){
    int i=__float2int_rd(x),j=__float2int_rd(y);
    float a=ss(0,1,x-i),b=ss(0,1,y-j);
    return (1-b)*((1-a)*hash2(i,j)+a*hash2(i+1,j))+b*((1-a)*hash2(i,j+1)+a*hash2(i+1,j+1));
}
__device__ float wave(float x,float y,float s,float seed){
    return n((.88f*x+.475f*y)/s+seed,(.88f*y-.475f*x)/s-2*seed);
}
__device__ float cap(float x,float y,float u,float v,float w,float h){
    return (1-sqrtf(sq((x-u)/w)+sq((y-v)/h)))*w;
}
__device__ float join(float a,float b,float k){
    float w=sat(.5f+.5f*(a-b)/k); return a*w+b*(1-w)+k*w*(1-w);
}
// Lagrangian coordinates carried up the pane by the fan, or radially by the jet.
// advected pressure and thickness fluctuations have different drift speeds.
// distance in pixels; positive is wet. Weak spots open as the film drains.
extern "C" __global__ void film(float *fill,float *height,float t,int mode,float strength){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    float x=(i%W+.5f)*.75f,y=(i/W+.5f)*.75f;
    float a=x,b=y,d,drain=0,fall=0,sh=1;
    if(mode==0){
        float rise=1-powf(1-sat((t+.28f)/6.f),2.55f);
        float age=fmaxf(0,t-5.1f);
        fall=2.28f*age*age;
        a=x+(1-rise)*285-3.3f*age;
        b=y-(1-rise)*1260-fall;
        float stretch=ss(3,15,t);
        float u=a+36*wave(a+5*t,b,140,19)+13*wave(a,b-6*t,63,4)+.26f*(b-930)
                  +stretch*54*wave(a,b,215,6);
        float v=b+55*wave(a,b+7*t,179,22)+24*wave(a+4*t,b,77,10)+9*wave(a,b,32,3)
                  +stretch*(56*wave(a,b,113,7)+116*ss(0,350,fabsf(a-565)));
        // Thin leading tongues and the thicker rolled beads at their ends.
        float rim=996-.145f*u+65*sinf(.016f*u+.5f)+34*sinf(.028f*u);
        d=(v-rim)*.68f;
        d=join(d,cap(u,v,154,937,57,133),29);
        d=join(d,cap(u,v,328,926,41,207),23);
        d=join(d,cap(u,v,339,735,38,53),16);
        d=join(d,cap(u,v,465,972,29,137),30);
        d=join(d,cap(u,v,803,898,88,212),36);
        d=join(d,cap(u,v,866,754,30,164),30);
        d=join(d,cap(u,v,862,602,36,46),15);
        d=join(d,cap(u,v,1032,902,40,164),20);
        // At first the fan is narrow and strikes just left of centre.
        d=fminf(d,(305+rise*620)-fabsf(x-(361+198*rise))+54*wave(a,b,175,2));
        float middle=ss(467,103,fabsf(a-544))*ss(1830,1060,b);
        drain=ss(5,28,t)*2.24f+.98f*ss(5,13,t)*middle;
        sh=ss(29,17,t)*(1-.74f*ss(1180,1860,y)*ss(5,12,t));
        b+=age*9.1f;
        a-=age*4.2f*wave(a,b,370,21);
    } else if(mode==1){
        float u=x-534-10*sinf(t*.21f),v=y-1010-23*cosf(t*.13f);
        float r=sqrtf(u*u+v*v+900);
        // A finite jet cross-section removes the polar singularity on
        // the lens axis. Flow pressure falls away from the jet toe.
        float core=sqrtf(r*r+178*178);
        float j=u/core,k=v/core;
        float p=r-52*t;
        float angle=wave(j*221,k*221,70,3);
        float swirl=wave(r*.31f-12*t,r*.09f,101,53);
        float w=.115f*swirl+.058f*wave(u,v,213,4);
        // Advect streaks on expanding arcs without a seam in polar angle.
        a=424*(j+w*k)+p*.18f+17*wave(u,v-30*t,161,11);
        b=424*(k-w*j)+p*.27f+21*wave(u+18*t,v,168,28);
        float rays=wave(a,b,110,3)+.5f*wave(a,b,48,9);
        float lead=222+206*t-r+133*angle+92*rays;
        float tail=r-52*fmaxf(t-13,0)-45+151*angle+164*rays;
        d=fminf(lead,tail);
        d=fminf(d,145*(.36f+.36f*strength+rays+.32f*angle-1.28f*ss(12,36,t)));
        drain=.29f+.97f*ss(14,32,t);
        sh=ss(42,31,t)*(.21f+.82f*ss(80,512,r));
    } else {
        float lead=178+t*219;
        float gap=1860-65*ss(4,16,t);
        a=x+26*wave(x,y-73*t,189,20)+14*wave(x,y-106*t,86,9);
        b=(y-134*t)*.54f;
        float stripe=n(a/104+31,b/294)+.43f*n(a/41,b/128);
        d=fminf(lead-y+164*stripe+71*wave(a,b,114,11),
                y-(lead-gap)*.80f+243*stripe+112*wave(a,b,163,2));
        drain=.02f+1.82f*ss(7,24,t);
        sh=ss(29,19,t);
    }
    float u=a+31*wave(a,b,190,22)+12*wave(a,b,97,6);
    float v=b+46*wave(a,b,240,15)+21*wave(a,b,86,19);
    float flow=wave(u,v,232,42)+.48f*wave(u,v,118,8);
    float curl=wave(u,v,117,14)+.46f*wave(u,v,54,30);
    float veins=n(u/67+12,v/193)+.42f*n(u/28+3,v/81);
    float reservoir=1.06f+.64f*flow+.44f*curl+.39f*veins;
    // Bridge openings become long narrow streams. All scales fade together.
    d=fminf(d,96*(reservoir-drain)+31*ss(.3f,1.3f,drain)*veins);
    float h=27+12.5f*flow+7*curl+5*veins+1.52f*wave(u,v,42,13)+.54f*wave(u,v,19,9);
    // Thinning changes both the contact angle and the optical depth.
    // Let the lip roll over a different distance in each flow channel.
    float wide=ss(.22f,1.42f,drain);
    float width=25+31*ss(-.8f,.78f,curl-.33f*flow)+18*wide;
    float m=ss(-5,width,d);
    fill[i]=m;
    height[i]=m*sh*fmaxf(1.8f,h*(1-.59f*ss(.2f,1.8f,drain)))*strength;
}
// Surface tension on two scales. A retreating line concentrates the liquid
// only where appreciable volume survives; no constant-width edge term.
extern "C" __global__ void roundfilm(const float* fill,const float* area,
    const float* h,const float* local,float* surface){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    float m=fill[i],q=area[i],l=local[i];
    float neck=ss(0,.74f,q);
    float ridge=1.36f*(1-q)*ss(0,18,l);
    surface[i]=(.64f*h[i]+.36f*l*m)*(.23f+.77f*neck+ridge);
}
// Spherical-cap sag, a receding tail, three-fold perturbation of the
// contact patch. Work in the moving tangent frame to keep the nose round.
extern "C" __global__ void drops(float* out,const float* caps){
    const float *d=caps+10*blockIdx.x;
    float r=d[4],s=d[5],p=d[6],speed=d[8],t=d[9];
    int halfwidth=(int)ceilf(1.96f*fmaxf(r,s))+2;
    int w=2*halfwidth+1;
    for(int k=threadIdx.x;k<w*w;k+=blockDim.x){
        int ix=(int)(d[0]/.75f)+k%w-halfwidth,iy=(int)(d[1]/.75f)+k/w-halfwidth;
        if(ix<0||iy<0||ix>=W||iy>=H)continue;
        float x=(ix+.5f)*.75f-d[0],y=(iy+.5f)*.75f-d[1];
        float u=(x*d[3]-y*d[2])/r,v=(x*d[2]+y*d[3])/s;
        if(fabsf(u)>1.58f||fabsf(v)>1.64f) continue;
        float wobble=.074f*sinf(p+.24f*t);
        float a=u+(.09f+wobble)*v+.109f*sinf(v*2.6f+p)*v*v;
        float b=v+.124f*speed*v*v-.06f*sinf(3*u+p)*u*u;
        float c=1+(.064f+.13f*speed)*v+.046f*sinf(4*v+p)+.03f*cosf(5*u+2*p);
        float z=1-sq(a/c)-sq(b/(1+wobble));
        if(z<=0)continue;
        float h=r*d[7]*(sqrtf(z+.275f)-.5244044f)*1.656f;
        atomicMax((int*)(out+iy*W+ix),__float_as_int(h));
    }
}
extern "C" __global__ void pack(const float *film,const float *caps,unsigned short *buf){
    int i=blockDim.x*blockIdx.x+threadIdx.x;
    int k=2*(i%(W/2))+2*W*(i/(W/2));
    float f=.25f*(film[k]+film[k+1]+film[k+W]+film[k+W+1]);
    float c=.25f*(caps[k]+caps[k+1]+caps[k+W]+caps[k+W+1]);
    // Smooth union rounds the neck as beads emerge from the film.
    float h=fmaxf(f,c)+.26f*fminf(f,c)*expf(-.11f*fabsf(f-c));
    int q=__float2int_rn(fminf(32767.f,h*256));
    buf[i]=q+((q && c>f)?32768:0);
}
"""


def bake(name,dest,strength):
    start = time.monotonic()
    spray = Spray(name)
    raw = cp.RawModule(code=CUDA)
    film,roundfilm,drops,pack = (raw.get_function(k) for k in ('film','roundfilm','drops','pack'))
    grid = (4*W*H//256,)
    fill,h,body,caps = [cp.zeros((H*2,W*2),'f') for _ in range(4)]
    out = cp.empty((H,W),'u2')
    dest.mkdir(exist_ok=True,parents=True)
    summary = []
    for f in range(LENGTH[name]):
        for t in (f-.5,f):
            beads = spray.step(t)
        if f<dict(duck=31,mouth=42,falls=29)[name]:
            film(grid,(256,),(fill,h,np.float32(f),np.int32(list(LENGTH).index(name)),np.float32(strength)))
            area = gaussian_filter(fill,16,truncate=2.6,mode='nearest')
            local = gaussian_filter(h,7,truncate=2.8,mode='nearest')
            roundfilm(grid,(256,),(fill,area,h,local,body))
            gaussian_filter(body,5.2,output=body,truncate=3.,mode='nearest')
        else:
            body.fill(0)
        caps.fill(0)
        if len(beads):
            drops((len(beads),),(256,),(caps,cp.asarray(beads)))
            gaussian_filter(caps,1.84,output=caps,truncate=3.,mode='nearest')
        pack((W*H//256,),(256,),(body,caps,out))
        q = out.get()
        coverage = float(np.mean((q&32767)>128))
        q[:,1:] -= q[:,:-1]
        payload = q.view('u1').reshape(H,W,2).transpose(2,0,1).tobytes()
        data = struct.pack('<4sHHH',b'GL2\0',f,W,H)+zlib.compress(payload,3)
        tmp = dest/f'{f:04d}.tmp'
        tmp.write_bytes(data)
        tmp.replace(tmp.with_suffix('.wet'))
        summary.append(dict(frame=f,coverage=round(coverage,6),bytes=len(data)))
        if f<12 or f%5==0:
            print(f, '%.2f%%'%(coverage*100), len(beads),'caps',spray.merges,'merges',
                  '%.2fs'%(time.monotonic()-start))
    meta = dict(name=name,first=0,last=LENGTH[name]-1,fps=60,width=W,height=H,
                strength=strength,solver=[2*W,2*H],format='GL2',revision=2,frames=summary)
    (dest/'index.json').write_text(json.dumps(meta,indent=1)+'\n')
    print('DONE',name,round(time.monotonic()-start,2),'s',
          cp.get_default_memory_pool().total_bytes()//1000000,'MB device pool',
          sum(e['bytes'] for e in summary)//1000,'KB')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('name',choices=LENGTH)
    p.add_argument('--strength',type=float,default=1.)
    p.add_argument('--dest',type=Path,default=Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'lens')))
    args = p.parse_args()
    if not 0 < args.strength <= 2:
        p.error('strength must be in (0, 2]')
    bake(args.name,args.dest/args.name,args.strength)
