from transfer import *
from budget import capacity
from finish import takes,starts
import time,tempfile,traceback
out=stash.parent
os.environ['HDR_AHEAD']='1'
def pending():
    for i in range(len(takes)):
        for a in range(starts[i],starts[i+1],120):
            b=min(a+120,starts[i+1])
            key=f'{a:04}-{b:04}'
            if not (out/'parts'/(key+'.json')).exists() and not (stash/key).exists():
                yield a,b,key
def room(): return shutil.disk_usage(stash).free/2**30
while True:
    try:
        work=list(pending())
        if not work: break
        if capacity(out)<850_000_000:
            time.sleep(15)
            continue
        idx=inventory(t for a,b,_ in work for t,f in required(a,b))
        index=stash/'remote.json'
        index.write_text(json.dumps(idx))
        os.environ['HDR_INDEX']=str(index)
        ready=[]
        for a,b,key in work:
            if all(locate(idx,t,f) is not None for t,f in required(a,b)):
                ready.append((a,b,key))
        if not ready:
            time.sleep(18)
            continue
        for a,b,key in ready[:4]:
            if capacity(out)<850_000_000: break
            with channel():
                if (out/'parts'/(key+'.json')).exists() or any((out/'parts').glob('batch-*/'+key+'-422.mp4')): continue
                print(time.ctime(),key,'download',round(room(),2))
                with tempfile.TemporaryDirectory(dir=stash) as folder:
                    root=Path(folder)/'plates'
                    root.mkdir()
                    download(root,a,b)
                    for t,f in required(a,b):
                        if not (root/t/(f+'.exr')).exists() or f+' ' not in (root/t/'view.txt').read_text(): raise RuntimeError('incomplete')
                    root.rename(stash/key)
                    print(time.ctime(),key,'cached',round(room(),2))
            time.sleep(2)
    except Exception:
        traceback.print_exc()
        time.sleep(50)
