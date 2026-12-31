"""Free surface FLIP. CUDA kernels use cell lengths and time in film frames.
The shallow active band sits on a moving, partly permeable height field.
A collocated mass transfer supplies provisional face velocities. Pressure
lives at cell centres. Use the average of the two projected faces for G2P.
"""
import numpy as np
import cupy as cp
from cupyx.scipy import ndimage as ndi
from waves import smooth, CAP, G, F

CUDA = r"""
#define ID int i = blockIdx.x*blockDim.x+threadIdx.x
#define GRID ID; if(i>=N*N*Z) return; int x=i%N, y=(i/N)%N, z=i/(N*N)
#define CELL(x,y,z) ((x)+N*((y)+N*(z)))
#define INSIDE (x>0 && x<N-1 && y>0 && y<N-1 && z>0 && z<Z-1)
#define W(X) ((X)?1.f:0.f)
__device__ float sat(float x){return fminf(fmaxf(x,0.f),1.f);}
__device__ float3 vec(float4 q){return make_float3(q.x,q.y,q.z);}
__device__ float3 operator+(float3 a,float3 b){return make_float3(a.x+b.x,a.y+b.y,a.z+b.z);}
__device__ float3 operator-(float3 a,float3 b){return make_float3(a.x-b.x,a.y-b.y,a.z-b.z);}
__device__ float3 operator*(float3 a,float b){return make_float3(a.x*b,a.y*b,a.z*b);}
__device__ float dot3(float3 a,float3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
__device__ float3 unit(float3 a){return a*rsqrtf(1.e-8f+dot3(a,a));}
__device__ float2 bed_at(float x,float y,const float2 *b){
    int j=int(x)+int(y)*N;
    float u=x-int(x),v=y-int(y);
    float2 a=b[j],c=b[j+1],d=b[j+N],e=b[j+1+N];
    return make_float2((a.x*(1-u)+c.x*u)*(1-v)+(d.x*(1-u)+e.x*u)*v,
                       (a.y*(1-u)+c.y*u)*(1-v)+(d.y*(1-u)+e.y*u)*v);
}
#define LOOP for(int a=0;a<=1;a++)for(int b=0;b<=1;b++)for(int c=0;c<=1;c++)
#define WEIGHT float s=(a?u:1-u)*(b?v:1-v)*(c?w:1-w); int j=CELL(x+a,y+b,z+c)

extern "C" __global__ void scatter(int n,const float4 *P,const float4 *V,float4 *grid){
    ID; if(i>=n)return;
    float4 p=P[i],q=V[i];
    if(p.w<=0)return;
    int x=int(p.x),y=int(p.y),z=int(p.z);
    float u=p.x-x,v=p.y-y,w=p.z-z;
    LOOP {
        WEIGHT;
        atomicAdd(&grid[j].w,s*p.w);
        atomicAdd(&grid[j].x,s*p.w*q.x);
        atomicAdd(&grid[j].y,s*p.w*q.y);
        atomicAdd(&grid[j].z,s*p.w*q.z);
    }
}
extern "C" __global__ void normalize_cells(float4 *grid,const float2 *floor,int *type,float *pressure,float *rho){
    GRID;
    float4 a=grid[i];
    float t=1.f/fmaxf(.00001f,a.w);
    grid[i]=make_float4(a.x*t,a.y*t,a.z*t,a.w);
    float h=floor[i%(N*N)].x;
    // -1 solid, 0 air, +1 liquid. A subcell film can slide without pressurising.
    int m=(!INSIDE||z<h-.05f)?-1:(a.w>1.95f?1:0);
    type[i]=m;
    if(m!=1)pressure[i]=0;
    rho[i]=m<0?1.f:sat(a.w*.132f);
}
__device__ float3 grad(const float *r,int i){
    return make_float3(r[i+1]-r[i-1],r[i+N]-r[i-N],r[i+N*N]-r[i-N*N])*.5f;
}
extern "C" __global__ void forces(const float4 *grid,const float *rho,float3 *vel,float dt,float grav,float tension){
    GRID;
    float3 a=vec(grid[i]);
    if(x>1&&y>1&&z>1&&x<N-2&&y<N-2&&z<Z-2 && grid[i].w>.01f){
        float3 g=grad(rho,i);
        // Continuum surface force, using smoothed density and outward curvature.
        if(dot3(g,g)>.002f){
            float k=-.5f*((unit(grad(rho,i+1)).x-unit(grad(rho,i-1)).x)
                         +(unit(grad(rho,i+N)).y-unit(grad(rho,i-N)).y)
                         +(unit(grad(rho,i+N*N)).z-unit(grad(rho,i-N*N)).z));
            a=a+g*(dt*tension*fmaxf(-1.f,fminf(k,1.f)));
        }
    }
    a.z-=grav*dt;
    vel[i]=a;
}
__device__ float face(int i,int j,int ax,const float3 *vel,const int *T,const float2 *floor){
    if(T[i]<0 || T[j]<0){
        if(ax!=2)return 0;
        return floor[i%(N*N)].y;
    }
    float a=((const float*)vel)[3*i+ax], b=((const float*)vel)[3*j+ax];
    return T[j]==0?a:.5f*(a+b);
}
extern "C" __global__ void divg(const float3 *vel,const int *T,const float2 *floor,
                                const float4 *grid,float2 *rhs,float dt){
    GRID; if(T[i]!=1)return;
    float div=0; int free=0;
    for(int a=0,d=1;a<3;a++,d*=N){
        div+=face(i,i+d,a,vel,T,floor)-face(i,i-d,a,vel,T,floor);
        free+=(T[i+d]>=0)+(T[i-d]>=0);
    }
    // A weak density correction prevents pile-up at rapidly advancing contact lines.
    div-=fmaxf(0.f, fminf(.15f,(grid[i].w/8.f-1.04f)))*.12f/dt;
    rhs[i]=make_float2(-div,1.f/fmaxf(1,free));
}
extern "C" __global__ void redblack(int parity,const int *T,float *p,const float2 *rhs){
    GRID; if(T[i]!=1 || ((x+y+z)&1)!=parity)return;
    float sum=p[i-1]+p[i+1]+p[i-N]+p[i+N]+p[i-N*N]+p[i+N*N];
    // p is the pressure impulse divided by cell size and density.
    p[i]=fmaxf(-.12f, p[i]+1.60f*((sum+rhs[i].x)*rhs[i].y-p[i]));
}
extern "C" __global__ void project(float3 *out,const float3 *vel,const float *p,const int *T,const float2 *floor){
    GRID; out[i]=vel[i]; if(T[i]!=1)return;
    for(int a=0,d=1;a<3;a++,d*=N){
        float lo=face(i,i-d,a,vel,T,floor)+(T[i-d]<0?0:p[i-d]-p[i]);
        float hi=face(i,i+d,a,vel,T,floor)+(T[i+d]<0?0:p[i]-p[i+d]);
        ((float*)out)[3*i+a]=(lo+hi)*.5f;
    }
}
extern "C" __global__ void gather(int n,float4 *P,float4 *V,const float4 *grid,const float3 *vel,
                    const float2 *floor,const float4 *boat,const float *pores,const float *adhesion,float dt,float s1,float phase){
    ID; if(i>=n)return;
    float4 p=P[i],q=V[i];
    if(p.w<=0)return;
    int x=int(p.x),y=int(p.y),z=int(p.z);
    float u=p.x-x,v=p.y-y,w=p.z-z;
    float3 now=make_float3(0,0,0),old=now;
    float density=0;
    LOOP {
        WEIGHT;
        old=old+vec(grid[j])*s;
        now=now+vel[j]*s;
        density+=grid[j].w*s;
    }
    float3 vv=now+(vec(q)-old)*(.955f-.05f*sat((density-6.f)*.5f));
    float3 a=vec(p);
    // Bilinear lower envelope of the animated vinyl. Project approaching
    // liquid in the moving frame. Within one capillary length the separation
    // velocity also tugs on the wet film, until the air gap breaks the bond.
    float bond=q.w;
    int k=x+y*N;
    if(phase<45.7f){
        float4 m=boat[k],n=boat[k+1],o=boat[k+N],r=boat[k+1+N];
        float ceiling=((1-u)*m.x+u*n.x)*(1-v)+((1-u)*o.x+u*r.x)*v;
        float gap=(ceiling-a.z)*DX;
        float gx=(1-v)*(n.x-m.x)+v*(r.x-o.x), gy=(1-u)*(o.x-m.x)+u*(r.x-n.x);
        float3 normal=unit(make_float3(gx,gy,-1));
        float3 wall=make_float3(m.y,m.z,m.w);
        if(gap<.060f){
            float relative=dot3(vv-wall,normal);
            if(gap<.007f && relative<0) vv=vv-normal*relative;
            if(gap<0)a=a+normal*(fminf(.035f,-gap)/DX);
            if(phase>43.25f && gap<.019f && gap>-.018f){
                // Film patches entrain neighbouring particles coherently.
                float stick=sat((.024f-gap)*49.f)*sat((phase-43.25f)*2.f);
                bond=fmaxf(bond,stick*adhesion[k]);
            }
        }
        if(phase>43.6f && bond>0){
            float tension=sat(1.43f-20.f*fabsf(gap));
            float transfer=sat(bond*dt*11.5f*tension);
            // Slip at the rapidly separating wall. Entrained film detaches
            // well before the toy reaches its theatrical launch speed.
            wall=wall*fminf(1.f,.56f/DX*rsqrtf(dot3(wall,wall)+1.e-6f));
            if(wall.z>vv.z)vv=vv+(wall-vv)*transfer;
            bond*=1.f-sat(dt*(.62f+2.7f*(1-tension)));
        }
    }
    // Slide on a bilinearly sampled moving sand bed. Weak absorption
    // removes residual volume on the porous, exposed plateau.
    if(a.x<2||a.y<2||a.x>N-3||a.y>N-3){P[i].w=0;return;}
    float2 b0=bed_at(a.x,a.y,floor);
    float hh=b0.x+.21f;
    if(a.z<hh+.35f){
        float gx=.5f*(bed_at(a.x+1,a.y,floor).x-bed_at(a.x-1,a.y,floor).x);
        float gy=.5f*(bed_at(a.x,a.y+1,floor).x-bed_at(a.x,a.y-1,floor).x);
        float3 normal=unit(make_float3(-gx,-gy,1));
        float rel=dot3(vv,normal)-normal.z*b0.y;
        if(rel<0)vv=vv-normal*rel;
        a.z=fmaxf(a.z,hh);
        if(hh*DX>s1+.015f){
            float damp=1.f-sat(dt*1.6f);
            vv.x*=damp; vv.y*=damp;
            p.w*=1.f-sat(dt*.72f*pores[k]);
        }
    }
    // Only carry the mobile fraction up on exposed grains. Pressure
    // fades with mobile mass. A partially soaked bed is not a piston.
    float depth=(a.z-hh)*DX;
    float soaking=sat((hh*DX-s1+.066f)*12.f)*sat(1.36f-depth*8.f);
    p.w*=1.f-sat(dt*soaking*pores[k]*(1.f-.78f*bond));
    // Absorbing boundary; outside this region the wave solve takes over.
    float r=fmaxf(fabsf(a.x-N/2),fabsf(a.y-N/2))*DX;
    vv=vv*(1.f-sat((r-1.86f)*2.f)*sat(9*dt));
    vv=vv*fminf(1.f, .455f/DX*rsqrtf(1.e-7f+dot3(vv,vv)));
    a=a+vv*dt;
    if(a.x<2||a.y<2||a.z<1||a.x>N-3||a.y>N-3||a.z>Z-2||p.w<.045f){P[i].w=0;return;}
    P[i]=make_float4(a.x,a.y,a.z,p.w);
    V[i]=make_float4(vv.x,vv.y,vv.z,bond);
}
"""

class Spray:
    """Sub-grid droplets shed by the fastest exiting FLIP markers.
    Their contact velocities are integrated forward with air drag, not
    resampled from the crest on each frame."""
    def __init__(self):
        self.random = np.random.default_rng(234)
        self.states = []

    def entrain(self,T,phase,count):
        p,v,rng = T.P,T.V,self.random
        # Only stretched, ascending, moderately sparse fluid can entrain.
        select = (p[:,3]>.24)&(v[:,2]*T.dx>.173)&(v[:,3]>.002)
        ids = cp.flatnonzero(select)
        if not ids.size: return
        ids=ids[cp.asarray(rng.choice(len(ids),min(len(ids),count),replace=False))]
        pos=p[ids,:3].get()*T.dx+np.asarray([-2.4,-2.4,T.base])
        vel=v[ids,:3].get()*T.dx
        r=.0045+.016*rng.random(len(ids))**2
        # Capillary recoil speed from the sheet's thickness. Redirect the
        # released energy outward around the wetted rim.
        normal=pos.copy()
        normal[:,2]=.20
        normal/=np.maximum(.01,np.linalg.norm(normal,axis=1,keepdims=True))
        direction=normal+.43*rng.normal(size=vel.shape)
        direction/=np.maximum(.01,np.linalg.norm(direction,axis=1,keepdims=True))
        vel+=direction*np.sqrt(2*CAP/(2*r))[:,None]*.87
        self.states.append([phase,pos,vel,r])

    def sample(self,f,surface,step):
        from scipy.ndimage import map_coordinates
        particles=[]
        for state in self.states:
            start,pos,vel,r=state
            n=max(1,round(12*(f-start)))
            dt=(f-start)/n
            for j in range(n):
                vel[:,2]-=G*dt
                vel/=1+(.00022*dt*np.linalg.norm(vel,axis=1)/np.maximum(.001,r))[:,None]
                pos+=vel*dt
            state[0]=f
            uv=(pos[:,:2].T[::-1]+2.4)/step
            height=map_coordinates(surface,uv,order=1,mode='nearest')
            radius=r*smooth(.0,.06,pos[:,2]-height)
            state[3]=np.where(pos[:,2]<height,0,r)
            particles.append(np.column_stack((pos,radius,vel))[radius>.0015])
        return np.concatenate(particles) if particles else np.empty((0,7))

class Tank:
    def __init__(self,B,h,bed):
        # One particle grid interval spans two reconstructed surface intervals.
        self.dx = B.dx*2
        self.n = B.n//2+1
        self.bottom = -.116
        self.nz = int(1.78/self.dx)+3
        self.base = self.bottom-2*self.dx
        self.boat = self.envelopes(B.data['hull'])
        self.core = B.core
        self.stepcount = 0
        self.spray = Spray()
        src = '#define N %d\n#define Z %d\n#define DX %.10ff\n'%(self.n,self.nz,self.dx)+CUDA
        self.kernel = cp.RawModule(code=src+KERNEL,options=('--use_fast_math',))
        shape = (self.nz,self.n,self.n)
        self.grid = cp.empty(shape+(4,),F)
        self.vel,self.proj = (cp.empty(shape+(3,),F) for _ in range(2))
        self.rhs = cp.empty(shape+(2,),F)
        self.rho,self.p = (cp.zeros(shape,F) for _ in range(2))
        self.T = cp.empty(shape,'i')
        self.old = bed[B.core][::2,::2]
        self.z0 = self.bottom
        # Staggered, jittered free surface. The first marker lies a quarter
        # cell underneath the displaced height field.
        rng = cp.random.RandomState(366)
        side = cp.arange(self.n,dtype=F)
        xx,yy = cp.meshgrid(side,side)
        def permeability(sigma):
            a = ndi.gaussian_filter(rng.standard_normal(xx.shape,dtype=F),sigma/self.dx)
            return a/a.std()
        rr = cp.hypot(xx-self.n//2,yy-self.n//2)*self.dx
        self.pores = (.58+.215*permeability(.127)+.14*permeability(.044)
                      +1.65*smooth(.60,1.53,rr)).clip(.14,3.7).astype(F)
        # Uneven dewetting of vinyl. A fraction of the contact line
        # remains pinned, with wet bridges stretching between those sites.
        self.adhesion = (.075+.925*smooth(-.31,1.05,
                           .85*permeability(.061)+.56*permeability(.027))).astype(F)
        self.retard = (1-.64*smooth(.57,1.22,rr)).astype(F)
        step = cp.arange(2.25,self.n-3,.5,dtype=F)
        X,Y = cp.meshgrid(step,step)
        H = ndi.map_coordinates(h[B.core],cp.stack([Y*2,X*2]),order=1)
        hull = ndi.map_coordinates(self.boat[0,:,:,0],cp.stack([Y,X]),order=1)*self.dx+self.base
        z = cp.minimum(H,hull)
        top = (z-self.base)/self.dx
        a = cp.stack([X,Y,top,cp.ones_like(X)],-1).reshape(-1,4)
        layers = []
        for layer in range(int(.32/self.dx*2)):
            b = a.copy()
            b[:,:3] += rng.uniform(-.083,.083,b[:,:3].shape).astype(F)
            b[:,2] -= layer*.5+.25
            layers.append(b[b[:,2]>2.08])
        self.P = cp.concatenate(layers,axis=0)
        self.V = cp.zeros_like(self.P)
        print('FLIP grid',shape,'markers',len(self.P),'dx',self.dx)
        self.count = int(np.prod(shape))

    def envelopes(self,raw):
        from scipy.ndimage import distance_transform_edt, gaussian_filter
        # Rasterise the actual underside, including rotation, squash, soft
        # tail key and changing beam. Fill only the spacing between samples.
        q = np.array(raw)
        q[:,:,:2] += 2.4
        q[:,:,2] -= self.base
        q /= self.dx
        velocity = np.gradient(q,.25,axis=0)
        samples = []
        for points,v in zip(q,velocity):
            ix,iy = np.rint(points[:,:2]).astype('i').T
            fine = np.full((self.n,self.n),1.e4,'f')
            np.minimum.at(fine,(iy,ix),points[:,2])
            delta,near = distance_transform_edt(fine>5000,return_indices=True)
            speed=np.zeros((self.n,self.n,3),'f')
            nearest=points[:,2]<=fine[iy,ix]+.01
            speed[iy[nearest],ix[nearest]]=v[nearest]
            field=np.dstack((fine[tuple(near)]+2.8*np.maximum(0,delta-.71),
                             speed[tuple(near)])).astype('f')
            field[:,:,0]=gaussian_filter(field[:,:,0],.64)
            samples.append(field)
        return cp.asarray(np.stack(samples))

    def run(self,name,n,*args):
        self.kernel.get_function(name)(((n+255)//256,), (256,),args)

    def splat(self):
        self.grid.fill(0)
        self.run('scatter',len(self.P),np.int32(len(self.P)),self.P,self.V,self.grid)

    def advance(self,f,bed):
        end = bed[self.core][::2,::2]
        # The camera move is many scale metres per second. Limit the normal
        # speed of the porous boundary, not its sampled surface position.
        nstep = max(6,int((.39 if f<=48 else .235)/self.dx/.78))
        dt = np.float32(1/nstep)
        for j in range(nstep):
            phase = f-1+(j+1)/nstep
            z = cp.maximum(self.bottom,self.old+(end-self.old)*((j+1)/nstep))
            speed = (cp.minimum(.292,cp.maximum(0,end-self.old))*self.retard *
                     smooth(self.bottom,self.bottom+.046,z))
            floor = cp.stack([(z-self.base)/self.dx,speed/self.dx],-1)
            self.splat()
            self.run('normalize_cells',self.count,self.grid,floor,self.T,self.p,self.rho)
            rho = ndi.gaussian_filter(self.rho,.75,truncate=2)
            self.run('forces',self.count,self.grid,rho,self.vel,dt,
                     np.float32(G/self.dx),np.float32(.54*CAP/self.dx**3))
            self.run('divg',self.count,self.vel,self.T,floor,self.grid,self.rhs,dt)
            for _ in range(12):
                for parity in (0,1):
                    self.run('redblack',self.count,np.int32(parity),self.T,self.p,self.rhs)
            self.run('project',self.count,self.proj,self.vel,self.p,self.T,floor)
            n = len(self.P)
            idx = min((phase-40)*4,len(self.boat)-1.001)
            a = int(idx)
            hull = self.boat[a]*(a+1-idx)+self.boat[a+1]*(idx-a)
            self.run('gather',n,np.int32(n),self.P,self.V,self.grid,self.proj,
                     floor,hull,self.pores,self.adhesion,dt,np.float32(-self.base),np.float32(phase))
            if f in (45,46) and j in (nstep//4,2*nstep//3):
                self.spray.entrain(self,phase,20 if f==45 else 9)
            self.stepcount += 1
        self.old = end
        self.splat()

# An anisotropic compact kernel flattens across the density gradient and
# widens along the sheet. Isolated tips are transferred as individual drops.
KERNEL = r"""
extern "C" __global__ void reconstruct(int n,const float4 *P,const float4 *V,const float *mass,
                                      float *surface,int start,int depth){
    ID; if(i>=n)return;
    float4 p=P[i]; if(p.w<=0)return;
    int x=int(p.x+.5f),y=int(p.y+.5f),z=int(p.z+.5f);
    if(x<2 || y<2 || z<2 || x>N-3 || y>N-3 || z>Z-3)return;
    int j=CELL(x,y,z);
    float3 g=grad(mass,j);
    float3 a=unit(g);
    float s=sat(dot3(g,g)*.5f);
    float u=p.x*2,v=p.y*2,w=p.z*2-start;
    x=int(u+.5f); y=int(v+.5f); z=int(w+.5f);
    if(z<-4||z>=depth+4)return;
    int m=N*2-1;
    // Ellipsoidal poly6 with integral one.
    float ra=3.9f+.38f*s, rb=3.9f-1.27f*s;
    float wt=1.56668147f/(ra*ra*rb)*p.w, ta=1.f/(ra*ra), tb=1.f/(rb*rb)-ta;
    for(int k=max(0,z-4);k<=min(depth-1,z+4);k++)
    for(int b=y-4;b<=y+4;b++)
    for(int c=x-4;c<=x+4;c++){
        float3 r=make_float3(c-u,b-v,k-w);
        float d=dot3(r,a);
        float l=1.f-dot3(r,r)*ta-d*d*tb;
        if(l>0)atomicAdd(&surface[c+m*(b+m*k)],wt*l*l*l);
    }
}
"""

def extract(T,B,f,h,bed):
    from skimage.measure import marching_cubes
    p,v = T.P,T.V
    d = B.dx
    plane = round((-T.base-.080)/d)
    depth = min(1.53,max(.38,float(cp.max(cp.where(p[:,3]>0,p[:,2],0)))*T.dx+T.base+.08))
    nz = int((depth-T.base)/d)-plane+1
    shape = (nz,B.n+1,B.n+1)
    mass = ndi.gaussian_filter(T.grid[...,3],.85)
    grid = cp.zeros(shape,F)
    T.run('reconstruct',len(p),np.int32(len(p)),p,v,mass,grid,np.int32(plane),np.int32(nz))
    grid = ndi.gaussian_filter(grid,.78,truncate=2.8)
    z = ((cp.arange(nz,dtype=F)+plane)*d+T.base)[:,None,None]
    r = B.radius[B.core]
    # Full overlap at the camera-facing shore. The marching-cubes boundary
    # is exactly one vertex per ocean lattice site after the last blend.
    presence = smooth(40,43,f)*(1-smooth(49,59,f))
    rng = cp.random.RandomState(657)
    grain = ndi.gaussian_filter(rng.standard_normal(r.shape,dtype=F),.092/d)
    grain = (.073*grain/grain.std()).clip(-.17,.17)
    mask = (1-smooth(.82,2.14,r+grain))*presence
    H,terrain = h[B.core],bed[B.core]
    # Fill the cut through the bottom of the active band, hide the join under
    # sand in emerged areas, and supply the sub-grid film at beach contacts.
    floor = cp.maximum(cp.minimum(B.open_height[B.core],terrain-.018),-.044)
    bulk = ((floor-z)/d).clip(-1.,1.)
    top = cp.maximum((grid-.335)*3.45,bulk)
    # Close the last layer under fast moving contact lines.
    top[0] = 1.
    top[-1] = -1.
    # First blend to a level surface in tank coordinates. Then translate the
    # transition region back by the exact height of the outer ocean.
    flat = (-z/d+.001).clip(-1.,1.)
    # Only merge implicit fields where sheets have already collapsed.
    # Blending two clipped SDFs directly produces a vertical wall at 50%.
    taper = smooth(0.,.28,mask)
    field = (taper*top+(1-taper)*flat).astype(F)
    verts,faces,_,_ = marching_cubes(field.get(),level=0,method='lewiner',allow_degenerate=False)
    points = cp.asarray(verts[:,::-1].copy())
    uv = cp.stack([points[:,1],points[:,0]])
    weight = ndi.map_coordinates(mask,uv,order=1,mode='nearest')
    points[:,:2] = points[:,:2]*d-2.4
    outer = ndi.map_coordinates(H,uv,order=1,mode='nearest')
    points[:,2] = ((points[:,2]+plane)*d + T.base)*weight + (1-weight)*outer
    points = points.get()
    faces = np.ascontiguousarray(faces,dtype='i')
    cross = np.cross(points[faces[:,1]]-points[faces[:,0]],points[faces[:,2]]-points[faces[:,0]])
    if cross[:,2].sum()<0: faces = faces[:,::-1].copy()
    # Trapped air tracer. Prefer fast surface compression/impact over a
    # constant white outline at a particular distance from the beach.
    xy = cp.stack([p[:,1]*2,p[:,0]*2])
    local = ndi.map_coordinates(terrain,xy,order=1,mode='nearest')
    world_z = p[:,2]*T.dx+T.base
    live = (p[:,3]>.05)
    landing = live & (world_z<cp.maximum(.04,local+.07)) & (v[:,2]*T.dx<-.071)
    stamp = cp.zeros_like(r)
    cp.add.at(stamp,tuple(xy[:,landing].astype('i')),1.)
    T.foam = cp.maximum(getattr(T,'foam',0.)*.76,ndi.gaussian_filter(stamp,1.95).clip(0,1))
    wet = cp.zeros_like(r)
    contact = live & (abs(world_z-local)<.04)
    cp.add.at(wet,tuple(xy[:,contact].astype('i')),p[contact,3])
    wet = ndi.gaussian_filter(wet,1.6).clip(0,1)*mask
    # Markers with no resolved sheet are kept as Lagrangian spray, with
    # stable per-marker radii and a short exposure elongation along the path.
    idx = cp.arange(len(p),dtype='i')
    uv3 = cp.concatenate([(p[:,2]*2-plane)[None],xy])
    density = ndi.map_coordinates(grid,uv3,order=1,mode='nearest')
    outside = world_z-cp.maximum(ndi.map_coordinates(B.open_height[B.core],xy,order=1,mode='nearest'),local)
    visible = live & (density<.32) & (outside>.04) & ((idx*89 % 1009)<4)
    ids = idx[visible]
    beads = (p[visible,:3]*T.dx+cp.asarray([-2.4,-2.4,T.base],F))
    size = smooth(.04,.11,outside[visible])*(1-smooth(.20,.32,density[visible]))
    size *= (1-smooth(1.55,2.15,cp.hypot(beads[:,0],beads[:,1])))*presence
    size *= .006+.012*((ids*661%1009)/1009)**2
    drops = cp.concatenate([beads,size[:,None],v[visible,:3]*T.dx],axis=1)
    drops = drops[size>.0015].get()
    drops = np.concatenate((drops,T.spray.sample(f,H.get(),d))).astype('f')
    # A 2D foam tracer must not project onto a second, overhanging sheet.
    gap = points[:,2]-ndi.map_coordinates(cp.maximum(terrain,B.open_height[B.core]),uv,order=1).get()
    trapped = (255*(1-smooth(.055,.18,gap))).astype('u1')
    return dict(vertices=points,faces=faces,drops=drops,trapped=trapped),wet,T.foam*mask*.29
