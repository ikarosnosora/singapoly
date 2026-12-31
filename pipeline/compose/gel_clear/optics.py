"""Clear crossing. Usage: python optics.py proof1080 board1080 output day v4/cache [frame offsets]."""
from surface_field import build, field
import cv2 as cv, numpy as np, sys, time
from pathlib import Path
cv.setNumThreads(3)
E,F,out=map(Path,sys.argv[1:4])
day,cache=map(Path,sys.argv[4:6])
bank=build(cache)
out.mkdir(exist_ok=True,parents=True)
def read(p):
    return cv.imread(str(p))[:,:,::-1].astype('f')/255
def write(i,p):
    cv.imwrite(str(out/f'{i:03}.png'),np.clip(p[:,:,::-1]*255+.5,0,255).astype('uint8'))
def smooth(a,b,x):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
def warp(im,x,y):
    return cv.remap(im,x.astype('f'),y.astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
def soft(im,s):
    if s<.28: return im
    if s<5: return cv.GaussianBlur(im,(0,0),s)
    h,w=im.shape[:2]
    k=max(2,int(s/3))
    return cv.resize(soft(cv.resize(im,(max(1,w//k),max(1,h//k)),interpolation=cv.INTER_AREA),s/k),(w,h),interpolation=cv.INTER_CUBIC)
def rgb(*a): return np.array(a,'f')
def mix(a,b,f): return a+(b-a)*f
H,W=read(E/'E191.png').shape[:2]
scale=W/480
yy,xx=np.indices((H,W),dtype='f')
x=(xx-W*.5)/W
y=(yy-H*.5)/W
rng=np.random.default_rng(340)
# Find separated pools of light. Follow each into the reveal using local optical flow.
def gray(i):
    p=cv.imread(str(F/f'F{i:03}.png'),0)
    return cv.resize(p,(480,854),interpolation=cv.INTER_AREA)
def lamps():
    g=gray(10)
    m=soft(g.astype('f'),1.35)
    m[:80]=m[-80:]=0
    pts=[]
    for i in range(13):
        j,k=np.unravel_index(m.argmax(),m.shape)
        pts.append((k,j))
        cv.circle(m,(k,j),51,0,-1)
    track={10:np.array(pts,'f')}
    for step in (1,-1):
        a=g
        for i in range(10+step,21 if step==1 else -1,step):
            b=gray(i)
            last=track[i-step]
            q,ok,_=cv.calcOpticalFlowPyrLK(a,b,last,None,winSize=(31,31),maxLevel=2)
            track[i]=np.where(ok.astype(bool)&(np.linalg.norm(q-last,axis=1)<14)[:,None],q,last)
            a=b
    return track
track=lamps()
# persistent depth, centre in lens space, radius, strain, orientation
seeds=[]
for i in range(245):
    z=rng.uniform(.46,2.4)
    u,v=rng.uniform([-.83,-1.32],[.83,1.32])
    if i%3==0: u=.24*np.sin(v*4)+rng.normal(0,.16)
    seeds.append((z,u*z,v*z, .0019+.019*rng.random()**4,rng.uniform(.92,1.08),rng.uniform(-.3,.3)))
seeds.extend([(.87,-.086,-.152,.034,1.03,-.12),(1.28,.153,.21,.044,.96,.12),
              (1.44,-.226,.064,.027,1.04,.16),(.74,.097,.082,.041,1.,-.23)])
seeds.sort(reverse=True)
def lens(p,X,Y,R,aspect,phi,blur,weight,cold):
    if R<.48 or weight<.005: return
    pad=R*1.32+blur*3+2
    l,r=max(0,int(X-pad)),min(W,int(X+pad+1))
    t,b=max(0,int(Y-pad)),min(H,int(Y+pad+1))
    if r<=l or b<=t: return
    crop=np.s_[t:b,l:r]
    u=(xx[crop]-X)/R
    v=(yy[crop]-Y)/R
    a=(u+phi*v)*aspect
    d=np.hypot(a,v)
    rim=smooth(1+.52/R,1-.52/R,d)
    # Critical angle for air in syrup. Beyond it the environment reflects.
    tir=smooth(.69,.77,d)

    # One inverted view of the moving scene in each bubble.
    r=np.maximum(.05,np.hypot(a,v))
    magnify=.59*W*(1.+.26*r*r)
    ref=warp(world,.5*W+.15*(X-.5*W)-a*magnify,.5*H+.15*(Y-.5*H)-v*magnify*1.38)
    shade=np.clip(-.52*u-.84*v,-1,1)
    tint=mix(rgb(1,.76,.47),rgb(.48,.72,1.),cold)
    refl=(.09+.6*np.maximum(0,-shade)**3)[...,None]*tint
    surface=mix(ref*.86,refl,tir[...,None])
    light=np.exp(-((d-.90)/.068)**2)*(.20+.94*abs(shade)**3)
    light+=2.7*np.exp(-((a+.38)**2+(v+.60)**2)/.024)
    light+=1.3*np.exp(-((a-.46)**2+(v-.69)**2)/.012)
    surface+=light[...,None]*mix(tint,rgb(1,1,1),.62)
    diffuse=soft((surface-p[crop])*rim[...,None],blur)
    p[crop]+=weight*diffuse
def sample(plate,U,V,dx,dy,split):
    # Camera coordinates in units of image width. The clean E has overscan.
    h,w=plate.shape[:2]
    X=w*.5+W*(U+dx)
    Y=h*.5+W*(V+dy)
    result=warp(plate,X,Y)
    for channel,sign in ((0,1),(2,-1)):
        result[:,:,channel]=warp(plate[:,:,channel],X+sign*split*dx,Y+sign*split*dy)
    return result

def frame(i):
    global world
    if i < -7: return read(E/f'E{196+i:03}.png')
    if i>=16: return read(F/f'F{i:03}.png')
    cold=smooth(-4,6,i)
    # The same optical path bends both sides of the transition.
    nx,ny,h=cv.split(field(bank,i,x,y))
    peak=np.exp(-((i-.5)/2.08)**2)
    calm=1-smooth(2,15,i)
    gain=(.050+.061*peak)*calm
    # Fold the sunlit horizon up at the crown of the island.
    crown=y+.42+.29*h+.057*nx-.048*ny+.14*x*x+.035*x
    flow=(.56*nx+.44*ny)+.92*(h-.18)
    crease=crown+.065*flow-.027*i
    rib=np.exp(-(crease/.052)**2)
    dx=gain*(nx+.23*ny)+.033*calm*(x-.13)*np.sin(5*y+i*.21)
    dy=gain*(ny-.21*nx+.48*rib)+.034*calm*np.sin(5*x+i*.21+2*y)+.092*calm*smooth(-7,1,i)*np.exp(-((x-.035)/.31)**2)
    split=scale*7*calm
    # Refract the sun toward the warm window cluster through a long lobe.
    X,Y=x+dx,y+dy
    ca=smooth(-7,-1,i)
    glint=np.exp(-((X-.087)/.32)**2-((Y+.387)/.38)**2)*ca
    back=read(day/f'E{196+min(i,-1):03}.png')
    # At infinity the rotation is locked. Use one clean sky to avoid
    # panorama tessellation at the macro camera's very short focus.
    rows=np.arange(len(back),dtype='f')/len(back)
    back=mix(read(day/'E189.png'),back,smooth(.354,.384,rows)[:,None,None])
    sun=sample(back,x,y,dx-.147*glint,dy-.036*glint,split)
    night=sample(read(F/f'F{max(0,i):03}.png'),x,y,dx,dy,split)
    # A branching front anchored to the reflected sun and a second
    # lobe moving back from the foreground. Thin optical seams only.
    first=np.hypot((X-.081)*.98,(Y+.392+.085*np.sin(6*X+i*.23))*1.32)
    second=np.hypot((X+.32)*1.45,(Y-.48)*.92)+.28
    third=np.hypot((X-.43)*1.3,(Y-.22)*1.1)+.41
    arrival=np.minimum(first,np.minimum(second,third))+.21*flow-.26*h+.041*np.sin(9*Y+6*X-i*.27)
    progress=(i+3.4)*.115
    delta=progress-arrival
    front=smooth(-.052,.052,delta)
    edge=np.exp(-(delta/.012)**2)
    # Dusk falls ahead of the local front while preserving hue and detail.
    rose=smooth(-6,1,i)
    deep=smooth(-2,6,i)
    grade=mix(rgb(1.,1.,1.),rgb(.82,.56,.69),rose)
    grade=mix(grade,rgb(.19,.25,.52),deep)
    sun=sun*grade+rgb(.004,.016,.058)*deep
    sun*=1-.21*smooth(-.28,0,delta)[:,:,None]
    # Rays graze the turning fold before the two optical paths exchange.
    side=np.exp(-(delta/.081)**2)
    revx=xx+W*.039*side*(.34+nx)
    revy=yy+W*.052*side*(.38+ny)
    sun=warp(sun,revx,revy)
    night=warp(night,2*xx-revx,2*yy-revy)
    p=mix(sun,night,front[:,:,None])
    # A single sun glint contracts onto the night light.
    a=smooth(-3,3,i)
    rr=(X+.060-.147*ca)**2+(Y+.423-.036*ca)**2
    intensity=smooth(-6,-2,i)*(1-smooth(0,4,i))
    p+=rgb(1.,.74,.35)*(intensity*(.87*np.exp(-rr/(.021-.016*a)**2)+.32*np.exp(-rr/.005)))[:,:,None]
    # Ray compression and a weaker second image in the rolled edge.
    jac=np.gradient(dx,axis=1)*W+np.gradient(dy,axis=0)*W
    caustic=np.clip(-jac-.14,0,2)*.097*calm
    if i<9:
        ghost=warp(p,xx-W*.046*ny,yy+W*.072*nx)
        p=mix(p,ghost,(.29*calm*rib+.19*edge)[:,:,None])
    p+=(caustic+.14*edge+.095*calm*rimline(crease))[:,:,None]*mix(rgb(1.,.78,.39),rgb(.52,.77,1.),cold)
    # Enter through the middle of the rolling head. Keep the near lip
    # and the Cycles bubbles at the periphery for the first two exposures.
    if i< -5:
        r=np.hypot(x*.98,(y+.15)*.72)
        open_=smooth(.44+.32*(i+7),.25+.28*(i+7),r+.094*flow+.047*nx)
        p=mix(read(E/f'E{196+i:03}.png'),p,open_[:,:,None])
    world=p.copy()
    t=(i+7)*.077
    for z,u0,v0,r0,ratio,phi in seeds:
        d=z-t
        if d<.095: continue
        X=W*(.5+(u0+.018*t)/d)
        Y=H*.5+W*(v0+.04*t)/d
        R=W*r0/d
        blur=scale*(.35+3.4*abs(1/d-1.25))
        weight=.98*smooth(-8,-4,i)*(1-smooth(3,13,i))*smooth(.095,.25,d)
        lens(p,X,Y,R,ratio,phi,blur,weight,cold)
    if -5<=i<16:
        for j,(X,Y) in enumerate(track[max(0,i)]):
            k=smooth(-2,4,i)
            fade=smooth(4+j%3,13+j%3,i)
            R=(4+j%5*1.85)*(1-fade)

            # Invert the displacement locally for the last reflected lamps.
            for _ in range(2):
                a,b=int(np.clip(Y*scale,0,H-1)),int(np.clip(X*scale,0,W-1))
                X,Y=track[max(0,i)][j]-480*np.array([dx[a,b],dy[a,b]])
            # Reflections leave the glass as the board resolves.
            drift=smooth(6,17,i)
            X+=(X-240)*drift*.55
            Y+=(Y-427)*drift*.55
            lens(p,(X+.38*R)*scale,(Y+.60*R)*scale,R*scale,1.,0.,scale*.63,k*(1-fade),cold)
            s=((xx-X*scale)**2+(yy-Y*scale)**2)/scale**2
            p+=((.50*np.exp(-s/3)+.14*np.exp(-s/130))*k*(1-fade))[...,None]*rgb(1,.82,.53)
    return p
def rimline(s):
    return np.exp(-((s-.042)/.009)**2)
for i in (map(int,sys.argv[6:]) if len(sys.argv)>6 else range(-20,21)):
    start=time.time()
    write(i+196,frame(i))
    print(i,round(time.time()-start,3),flush=True)
