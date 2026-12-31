import sys,subprocess as sp,numpy as np; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from finish import ff,tags,rawtags
W,H=640,640; p=[np.full((H,W),v,'<u2') for v in (431,381,543)]     # the yellow of the shoe: Y, Cb, Cr
raw=b''.join(a.tobytes() for a in p)*4
for name,opts in dict(master=['-vf',rawtags,'-c:v','libx265','-preset','ultrafast','-b:v','20M','-x265-params','log-level=error:colorprim=9:transfer=18:colormatrix=9:range=limited'],phone=['-vf',rawtags+',scale=in_range=tv:out_range=tv:flags=lanczos,format=p010le','-c:v','hevc_videotoolbox','-profile:v','main10','-b:v','20M'],before=['-vf','scale=in_range=tv:out_range=tv:flags=lanczos,format=p010le','-c:v','hevc_videotoolbox','-profile:v','main10','-b:v','20M'],before_master=['-c:v','libx265','-preset','ultrafast','-b:v','20M','-x265-params','log-level=error:colorprim=9:transfer=18:colormatrix=9:range=limited']).items():
    o=Path(__file__).with_name(f'tags-{name}.mp4'); sp.run(ff+['-y','-f','rawvideo','-pix_fmt','yuv444p10le','-s',f'{W}x{H}','-r','60','-i','-',*opts,*tags,o],input=raw,check=True)
    d=np.frombuffer(sp.check_output(ff+['-i',o,'-frames:v','1','-pix_fmt','yuv444p10le','-f','rawvideo','-']),'<u2').reshape(3,H,W); print(name,[round(float(x[100:500,100:500].mean()),1) for x in d],'want 431 381 543')
