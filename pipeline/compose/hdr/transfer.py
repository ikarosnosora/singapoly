import json,os,re
from finish import base,layers,art
from pathlib import Path
import fcntl,contextlib,shutil

# Colon-separated render directories, local or mounted.
roots=[Path(d) for d in os.getenv('HDR_ROOTS', str(base.parents[1]/'blender/out/hdr')).split(os.pathsep) if d]
def required(start,end):
    return sorted({(t,f) for n in range(start,end) if not art.mode(n,'film') for t,f,w in layers(n)})
def matte(t,f):
    return t in ('P','A3','C','D','F','G','I') or (t=='I-60' and (340<=int(f[1:])<388 or 1156<=int(f[1:])<1276))
def inventory(names):
    names=set(names)
    result={}
    for i,root in enumerate(roots):
        for t in sorted(names):
            if not re.fullmatch('[A-Za-z0-9-]+', t): raise ValueError(t)
            if not (root/t).is_dir(): continue
            for path in (root/t).iterdir():
                if re.fullmatch(r'f[0-9]{4}(?:\.exr|-matte\.png)|view\.txt', path.name):
                    result.setdefault(t,{}).setdefault(path.name,[]).append(i)
    return result
def locate(index,t,f):
    entries=index.get(t,{})
    for s in entries.get(f+'.exr',[]):
        if s not in entries.get('view.txt',[]): continue
        if matte(t,f) and not entries.get(f+'-matte.png'): continue
        return s
    return None
def download(root,start,end):
    pairs=required(max(0,start-1),min(7280,end+1))
    index=json.loads(open(os.environ['HDR_INDEX']).read()) if 'HDR_INDEX' in os.environ else inventory(t for t,f in pairs)
    groups={}
    for t,f in pairs:
        s=locate(index,t,f)
        if s is None: continue
        groups.setdefault((t,s),[]).append(f+'.exr')
        if matte(t,f):
            choices=index[t][f+'-matte.png']
            groups.setdefault((t,s if s in choices else choices[0]),[]).append(f+'-matte.png')
    for (t,s),files in groups.items():
        target=root/t
        target.mkdir(parents=True,exist_ok=True)
        for name in files:
            if os.getenv('HDR_AHEAD'):
                from budget import capacity
                if capacity(stash.parent)<50_000_000: raise RuntimeError('download reserve')
            shutil.copyfile(roots[s]/t/name,target/name)
        view=target/'view.txt'
        keys={f[:5] for f in files if f.endswith('.exr')}
        records=[]
        if keys:
            records=[r for r in (roots[s]/t/'view.txt').read_text().splitlines() if r.split()[:1] and r.split()[0] in keys]
        with (target/'merged.txt').open('a') as stream: stream.write('\n'.join(records)+'\n')
        (target/'view.txt').write_text((target/'merged.txt').read_text())

stash=base/'night/stash'
stash.mkdir(exist_ok=True,parents=True)
@contextlib.contextmanager
def channel():
    with (stash/'lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        yield
def fetch(root,start,end):
    path=stash/f'{start:04}-{end:04}'
    if path.exists():
        path.rename(root)
        print('Using prefetched batch',path.name)
        return
    with channel():
        if path.exists():
            path.rename(root)
            print('Using prefetched batch',path.name)
        else: download(root,start,end)
