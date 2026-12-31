import sys,os,cv2,numpy as np,subprocess
from paths import HERE, FIX as D
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from fx import lens,glass
v=subprocess.run(['ffmpeg','-v','error','-ss',str(92/30-.002),'-i',os.environ.get('A2_FILM', D+'A2.mp4'),'-frames:v','36','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+full_chroma_inp','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE).stdout; F=np.frombuffer(v,'u1').reshape(-1,1920,1080,3)
def both(p):
    c=F[(p-372)//2]; glass.WARM=True; n=lens.apply(c,p-372,'duck'); glass.WARM=False; return n,lens.apply(c,p-372,'duck')
if __name__=='__main__':
    R=[]
    for p in (376,378,382,386,392,400):
        n,o=both(p); f=cv2.imread(f'{D}duck/{p}.png'); print(p,'old vs film %.2f'%np.abs(o.astype(int)-f).mean(),'new-old %.2f'%np.abs(n.astype(int)-o).mean()); R.append(np.concatenate([o[200:1300],n[200:1300]]))
    cv2.imwrite(D+'duck2.jpg',cv2.resize(np.concatenate(R[1:5],1),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),[1,90])
