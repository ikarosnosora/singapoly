from paths import HERE, FIX
import sys, os, json
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
os.makedirs(FIX, exist_ok=True)
import film, take_race as R, layout as L, itertools
from mathutils import Vector as V
BOX=dict(road=((.1,1.75),(3.85,4.72),(.19,.36)),path=((-1.95,-1.3),(3.86,4.42),(.19,.28)),dot=((-1.62,-1.56),(3.95,4.01),(.2,.26))); out={}
for k in range(256,374):
    e,fw,r,u,l=R.lens_axes(k/14); s=l/36*1920; o={}
    for n,b in BOX.items():
        P=[]
        for c in itertools.product(*b):
            d=V(c)-e; z=d.dot(fw); P.append([round(540+d.dot(r)/z*s,1),round(960-d.dot(u)/z*s,1)] if z>.05 else None)
        o[n]=P
    out[k]=o
json.dump(out,open(FIX+'roi.json','w')); print('OK',out[300],out[325])
