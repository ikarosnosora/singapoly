from transfer import *
import time
with channel():
    idx=inventory(['E'])
    print(time.ctime(),sorted(idx['E'])[-5:],flush=True)
    last=max(int(k[1:5]) for k in idx['E'] if k.endswith('.exr'))
    (base/'look-index.json').write_text(json.dumps(idx))
    os.environ['HDR_INDEX']=str(base/'look-index.json')
    download(base/'look',3280,3080+(last-99)*2)
    print(last,time.ctime())
