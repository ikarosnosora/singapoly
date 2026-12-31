from finish import *
import argparse, tempfile
from transfer import fetch
import finish
from inspect_part import Audit,check,check_colours
def join(parts,film,start,end,out):
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        listing=Path(d)/'list.txt'
        listing.write_text(''.join("file '"+str(p.resolve()).replace("'","'\\''")+"'\nduration %.9f\n"%(length/60) for p,length in parts))
        tmp=Path(d)/'mux.mp4'
        mix=Path(os.environ['HDR_MIX']) if os.getenv('HDR_MIX') else None
        soundtrack=mix if mix and out.parent==base/'night' and start==0 and end==7280 else film
        codec=['-c:a','aac','-b:a','320k','-threads:a','1'] if soundtrack==mix else ['-c:a','copy']
        sp.run(ff+['-f','concat','-safe','0','-i',listing,'-ss',str(start/60),'-t',str((end-start)/60),'-i',soundtrack,'-map','0:v:0','-map','1:a:0','-c:v','copy',*codec,*tags,tmp],check=True)
        assert count(tmp)==end-start
        tmp.replace(out)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('film',type=Path)
    p.add_argument('--cache',type=Path,default=base/'cache')
    p.add_argument('--fetch',action='store_true')
    p.add_argument('--out',type=Path,default=base/'output')
    p.add_argument('--part',type=int,default=180)
    p.add_argument('--take',choices=takes)
    p.add_argument('--only',type=int)
    p.add_argument('--sample',action='store_true')
    p.add_argument('--retry',action='store_true')
    p.add_argument('--parts-only',action='store_true')
    p.add_argument('--join-only',action='store_true')
    p.add_argument('--strict',action='store_true')
    args=p.parse_args()
    assert args.part>0
    out=args.out.resolve()
    parts=out/'parts'
    parts.mkdir(exist_ok=True,parents=True)
    audits=out/'audit'
    audits.mkdir(exist_ok=True)
    film=args.film.resolve()
    stat=film.stat()
    identity=[str(film),stat.st_size,stat.st_mtime_ns]
    jobs=[]
    for i,t in enumerate(takes):
        if args.take and t!=args.take: continue
        for s in range(starts[i],starts[i+1],args.part):
            jobs.append((s,min(s+args.part,starts[i+1])))
    if args.only is not None: jobs=[j for j in jobs if j[0]==args.only]
    if args.sample: jobs=[(2472,2772)]
    a,b=jobs[0][0],jobs[-1][1]
    name='sample' if args.sample else args.take or 'film'
    lists={'422':[],'420':[]}
    missing=[]
    for s,end in jobs:
        key=f'{s:04}-{end:04}'
        meta=parts/(key+'.json')
        state=json.loads(meta.read_text()) if meta.exists() else {}
        paths={k:parts/(key+'-'+k+'.mp4') for k in lists}
        valid=state.get('grade')=='source-2-422' and state.get('source')==identity and all(x.exists() and count(x)==end-s for x in paths.values())
        if not valid or (args.retry and state['fallback']):
            if args.join_only: raise ValueError('Missing or obsolete part '+key)
            print('Building',key)
            with tempfile.TemporaryDirectory(dir=parts,prefix="batch-") as folder:
                root=args.cache
                if args.fetch:
                    root=Path(folder)/'exr'
                    fetch(root,s,end)
                high,low=[Path(folder)/x.name for x in paths.values()]
                art.log.clear()
                finish.audit=Audit(audits/(takes[next(i for i in range(len(takes)) if s<starts[i+1])]+'-'+key),s,end)
                refs={}
                fallback=master(film,s,end,root,high,out/name if args.sample else None,refs=refs)
                finish.audit.save()
                if args.strict and fallback: raise RuntimeError(f'Missing plates {fallback[:10]}')
                phone(high,low)
                check(high,end-s,'yuv422p10le')
                check(low,end-s,'yuv420p10le')
                tests={p.name:check_colours(p,film,s,refs) for p in (high,low)}
                state={'grade':'source-2-422','colour':tests,'source':identity,'fallback':fallback,'cards':art.log.copy()}
                meta.unlink(missing_ok=True)
                high.replace(paths['422'])
                low.replace(paths['420'])
                if out==base/'night':
                    os.environ["FILM"]=str(film)
                    from quotient import make
                    make(key)
                meta.write_text(json.dumps(state))
        missing+=state['fallback']
        for k in paths: lists[k].append((paths[k],end-s))
    print('Fallback pictures',len(missing),'of',b-a)
    if not args.parts_only:
        for k in lists: join(lists[k],film,a,b,out/(name+'-'+k+'.mp4'))
if __name__=='__main__': main()
