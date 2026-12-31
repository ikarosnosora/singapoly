import json, subprocess as sp
from pathlib import Path
import numpy as np
ff=["ffmpeg","-nostdin","-v","error","-threads","1"]
import sys
for file in sys.argv[1:]:
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',file]))['streams']
    print(file,[(k,info[0].get(k)) for k in 'profile codec_tag_string width height pix_fmt color_range color_space color_transfer color_primaries avg_frame_rate duration nb_frames bit_rate'.split()],[(k,info[1].get(k)) for k in 'codec_name start_time duration'.split()])
    data=Path(file).read_bytes()
    p=data.index(b'nclx')
    print('container',data[p:p+11].hex())
    assert data[p+4:p+11]==bytes.fromhex('00090012000900')
    pts=list(map(int,sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','packet=pts','-of','csv=p=0',file]).split()))
    assert sorted(pts)==list(range(0,int(info[0]['nb_frames'])*1000,1000))
    sp.run(ff+['-xerror','-i',file,'-map','0:v','-map','0:a','-threads','1','-f','null','-'],check=True)
    print('decoded OK')
if not Path('sample-mask.csv').is_file(): sys.exit(0)
d=np.loadtxt('sample-mask.csv',delimiter=',')
for i in [0,1]:
    v=d[d[:,2]==i]
    print('same',i,len(v),np.percentile(v[:,1],[50,95,100]),v[v[:,1].argmax()])
