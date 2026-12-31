import fcntl,os,signal,sys,time,shutil,traceback
from transfer import stash
from finish import *
out=base/'night'
film=Path(os.environ['FILM']).resolve()
lock=(out/'lock').open('w')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
lock.write(str(os.getpid()))
lock.flush()
parts=out/'parts'
parts.mkdir(exist_ok=True)
stat=film.stat()
identity=[str(film),stat.st_size,stat.st_mtime_ns]
assert count(film)==7280
print(time.ctime(),'Source',identity)
jobs={f'{a:04}-{min(a+120,end):04}':a for first,end in zip(starts,starts[1:]) for a in range(first,end,120)}
def valid(key):
    try:
        state=json.loads((parts/(key+'.json')).read_text())
        return state.get('grade')=='source-2-422' and state['source']==identity and not state['fallback'] and all((parts/(key+'-'+f+'.mp4')).is_file() for f in ['422','420'])
    except (OSError,ValueError,KeyError): return False
def command(*args):
    return [sys.executable,'-u',base/'delivery.py',film,'--out',out,'--part','120','--strict',*args]
def quit_run(*args): raise SystemExit
signal.signal(signal.SIGTERM,quit_run)
signal.signal(signal.SIGINT,quit_run)
running={}
retry={}
try:
    while True:
        if film.stat().st_mtime_ns!=identity[2]: raise SystemExit('Film changed. Restart.')
        for key,p in list(running.items()):
            if p.poll() is None: continue
            del running[key]
            if p.returncode==0 and valid(key):
                print(time.ctime(),'Verified',key)
                print('Awaiting visual approval',key)
            else:
                retry[key]=time.time()+300
                print(time.ctime(),'Failed',key,p.returncode,'retaining plates')
        pending=[key for key in jobs if key not in running and not valid(key)]
        if not pending and not running and all((out/'approved'/key).is_file() for key in jobs): break
        ready=[key for key in pending if (stash/key).is_dir() and (jobs[key] not in (3200,3320) or (out/'sun-approved').exists()) and retry.get(key,0)<time.time()]
        for key in ready[:2-len(running)]:
            if shutil.disk_usage(out).free<7*2**30: break
            print(time.ctime(),'Building',key)
            running[key]=sp.Popen(command('--cache',stash/key,'--only',str(jobs[key]),'--parts-only','--retry'),start_new_session=True)
        time.sleep(2 if running else 12)
finally:
    for p in running.values():
        if p.poll() is None:
            os.killpg(p.pid,signal.SIGTERM)
            p.wait()
sp.run(command('--join-only'),check=True)
from complete import publish
publish(out,film)
print(time.ctime(),'Finished')
