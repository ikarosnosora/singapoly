"""Copy complete render batches between mounted directories. Keep the source."""
import os,sys,re,hashlib,json,subprocess as sp,tempfile,shutil,fcntl
from pathlib import Path
src,store=(Path(arg).resolve() for arg in sys.argv[1:])
if src==store: raise ValueError('Choose separate render directories')
store.mkdir(parents=True,exist_ok=True)
lock=(store/'relay.lock').open('w')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
names=['C','H-60','A2','P','J','88-towel','I-60','I','A1','D','G','F','E','A3']
def checksum(p):
    with p.open('rb') as f: return [p.stat().st_size,hashlib.file_digest(f,'sha256').hexdigest()]
def scan():
    batches={}
    for t in names:
        folder=src/t
        if not (folder/'view.txt').exists(): continue
        views={r[0]:r for l in (folder/'view.txt').read_text().splitlines() if len(r:=l.split())==3}
        files=set(os.listdir(folder))
        for f in sorted(views):
            if not re.fullmatch('f[0-9]{4}',f) or f+'.exr' not in files: continue
            if t in ['C','P','I','G','D','A3','F'] and f+'-matte.png' not in files: continue
            batches.setdefault(t,[]).append(f)
    return batches
def validate(key):
    t,file=key.split('/')
    assert t in names and re.fullmatch(r'f[0-9]{4}(?:\.exr|-matte\.png)',file)
def relay(batch):
    with tempfile.TemporaryDirectory(dir=store) as folder:
        tmp=Path(folder)
        data={'files':{},'views':{}}
        for t,frames in batch.items():
            views={r[0]:r for l in (src/t/'view.txt').read_text().splitlines() if len(r:=l.split())==3}
            (tmp/t).mkdir()
            for f in frames:
                data['views'][t+'/'+f]=views[f]
                for ext in ['.exr','-matte.png']:
                    key=t+'/'+f+ext
                    validate(key)
                    if ext!='.exr' and not (src/key).exists(): continue
                    data['files'][key]=checksum(src/key)
                    shutil.copyfile(src/key,tmp/key)
        for key,expected in data['files'].items():
            validate(key)
            assert checksum(tmp/key)==expected
            sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-filter_threads','1','-i',tmp/key,'-frames:v','1','-threads','1','-f','null','-'],check=True,timeout=40)
        for key in sorted(data['files']):
            final=store/key
            final.parent.mkdir(exist_ok=True)
            if not final.exists(): os.link(tmp/key,final)
            assert checksum(final)==data['files'][key],key
        for key,row in data['views'].items():
            validate(key+'.exr')
            t,f=key.split('/')
            assert row[0]==f and len(row)==3
            path=store/t/'view.txt'
            if not path.exists() or ' '.join(row) not in path.read_text().splitlines():
                with path.open('a') as out: out.write(' '.join(row)+'\n')
            assert ' '.join(row) in path.read_text().splitlines()
        return data['files']

for t,frames in scan().items():
    for start in range(0,len(frames),32):
        ack=relay({t:frames[start:start+32]})
        print(t,'verified',len(ack),'files')
