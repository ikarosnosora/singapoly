"""Build a continuous optical thickness map from the closing curl.
Project the actual cached surface onto the local image plane. Accumulate
the two depth extrema and differentiate each to recover entry/exit normals.
All spatial filters are applied to geometry, never to the city plates.
"""
import cv2 as cv
import numpy as np
from scipy.ndimage import map_coordinates
from pathlib import Path
def project(v):
    # Oblique view just above the mouth. Centred at the rolling front.
    x,y,z=v.T
    a=.39
    u=x+.84
    w=1.12-(z*np.cos(a)+y*np.sin(a))
    depth=y*np.cos(a)-z*np.sin(a)
    j=np.rint(u*140).astype('i')
    i=np.rint(w*140).astype('i')
    lo=np.ones((260,240),'f')*3
    hi=-lo.copy()
    np.minimum.at(lo,(i,j),depth)
    np.maximum.at(hi,(i,j),depth)
    lo=cv.erode(lo,np.ones((3,3),'uint8'))
    hi=cv.dilate(hi,np.ones((3,3),'uint8'))
    visible=hi>lo
    return np.stack([np.where(visible,lo,0),np.where(visible,hi,0),visible.astype('f')],2)
def build(path):
    maps=[]
    for k in range(40,59):
        with np.load(path/f'{k:03}.npz') as m:
            maps.append(project(m['v']))
    return np.stack(maps)
def field(bank,i,x,y):
    t=np.clip(2.8+(i+8)*1.08,0,len(bank)-1)
    weights=np.exp(-.5*((np.arange(len(bank))-t)/1.5)**2)
    env=np.tensordot((weights/weights.sum()).astype('f'),bank,axes=(0,0))
    # Sweep across the crest as it drops towards the foil.
    u=140*(.735+.54*x+.048*y-.006*(i+7))
    v=140*(.60+.51*y-.105*x+.013*(i+7))
    def sample(a):
        # One map cell covers 7.7 pixels. cv.remap rounds to 1/32 cell and
        # leaves a fine grid once the slopes are differentiated again.
        return np.dstack([map_coordinates(c,(v,u),order=3,mode='mirror') for c in cv.split(a)])
    def blur(a,s):
        return cv.GaussianBlur(a,(0,0),s)
    def phase(s):
        f=blur(env,s)
        a,b,m=cv.split(f)
        return (b-a+.12*(a+b))/(m+.10)*np.clip(m*2,0,1)
    z=phase(4.2)*.33+phase(10)*.67
    thick=blur(env[:,:,1]-env[:,:,0],6)
    dy,dx=np.gradient(z*140)
    # Snell deflection, n=1.38. Saturate rays near the critical angle.
    norm=np.sqrt(1+dx*dx+dy*dy)
    return sample(np.dstack([dx/norm,dy/norm,thick]))
