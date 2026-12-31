"""Read-only adapter to the supplied, reorganised instrument library."""
import sys, types, inspect, hashlib
from pathlib import Path
import numpy as np
import scipy.signal as sig
here=Path(__file__).resolve().parent
src=here.parent
sys.path[:0]=[str(src/'v6'),str(src/'v5'),str(src)]
# Optional file I/O and metering are never called by the synthesis routines.
sys.modules['soundfile']=types.ModuleType('soundfile')
sys.modules['pyloudnorm']=types.SimpleNamespace(Meter=lambda r:None)
def load(name,file,edits):
    p=src/file
    m=types.ModuleType(name)
    m.__file__=str(p)
    sys.modules[name]=m
    s=p.read_text()
    for a,b in edits:
        assert a in s,a
        s=s.replace(a,b)
    exec(compile(s,str(p),'exec'),m.__dict__)
    return m
lib=load('library','library.py',[('f33c520cc697b02cd217edb5f6523253b6a7b194351800c1cd0578ebcf9661c0','3a1eef30ed96a9c4f7a67713b998ccfc0694bef0960c34b77b63d11b0c41a7cd')])
lib.SRC=here
v=lib.v
# Reserve the location take numbers without decoding or using them.
v.site=lambda *a,**kw:v.hit('field',0,'unused',np.zeros(1))
import session as s, score, foley as fx, beds, mixclock as mc, phrases, contacts
R,P,amp,db=48000,22400,v.amp,v.db
cues=[c for c in s.read() if c.section in ('A3','C','E','F')]
runs=[c.i for c in cues if c.lane=='run']
assert len(runs)==45 and runs[0]==2889600
def alter(fn,*pairs):
    code=inspect.getsource(fn)
    for a,b in pairs:
        assert a in code,a
        code=code.replace(a,b)
    local={}
    exec(code,fn.__globals__,local)
    return local[fn.__name__]
def init():
    # Capture the alternative noise print from exactly the same RNG state.
    orig=v.skin
    alt=alter(orig,('g*air(t,1050','0.566*g*air(t,1050'),('(.045+v*.013)','.035'))
    snares={}
    def skin(k,g=1):
        if k!='sn':return orig(k,g)
        state=v.gen.bit_generator.state
        a=orig(k,g)
        v.gen.bit_generator.state=state
        snares[a.astype('f').tobytes()]=alt(k,g).astype('f')
        return a
    v.skin=skin
    bank=lib.performances()
    v.skin=orig
    assert bank['v0741'][1]=='鞋先落' and bank['v0765'][1]=='急跳·包'
    return {k:snares[a.tobytes()] for k,(a,n,*_) in bank.items() if n=='sn'}
if __name__=='__main__':
    print(len(init()),runs)
    for b,r in score.original():
        if r['sound']=='sn' and (26<=b<33 or 40<=b<48):print(b,r['take'])


