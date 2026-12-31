import subprocess,numpy as np,cv2,os,sys
from concurrent.futures import ThreadPoolExecutor
from paths import D as T, F as O
N=sys.argv[1]
def seq(p,a,n):
    r=subprocess.run(['ffmpeg','-nostdin','-v','error','-ss',f'{a/60-.002:.6f}','-i',p,'-frames:v',str(n),'-vf','scale=270:480:flags=area','-pix_fmt','bgr24','-f','rawvideo','-'],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(-1,480,270,3)
W=[('duck',358,80),('gel',3424,100),('road',3990,220),('water',7020,75),('table',7212,68)]
with ThreadPoolExecutor(3) as x: S=list(x.map(lambda w:(seq(N,w[1],w[2]),seq(O,w[1],w[2])),W))
for (n,a,c),(q,o) in zip(W,S):
    d=np.abs(np.diff(q.astype(int),axis=0)).mean((1,2,3)); e=np.abs(np.diff(o.astype(int),axis=0)).mean((1,2,3)); ch=np.abs(q.astype(int)-o).mean((1,2,3)); k=np.argsort(-(d-e))[:4]
    print(n,len(q),'changed',a+int(np.argmax(ch>.25)),'..',a+len(ch)-1-int(np.argmax(ch[::-1]>.25)),'steps greater than before:',[(a+int(i)+1,round(d[i],2),round(e[i],2)) for i in k])
    idx=np.linspace(0,len(q)-1,16).astype(int); cv2.imwrite(T+f'c-{n}.jpg',np.vstack([np.hstack(q[idx[:8]]),np.hstack(q[idx[8:]])]),[1,88])
