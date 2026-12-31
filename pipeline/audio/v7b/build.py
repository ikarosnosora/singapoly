"""Drop the shoe water layer alone. Run with python -B."""
import csv
import filecmp
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode=True
sys.path.insert(1,str(Path(__file__).resolve().parent.parent/'v7'))
from clock7 import (DEST as V7, Layers, R, N, NAMES, SCALE, amp, db, level,
                    np, sf, v, pcm, sec, write, print24)
from measure import ffmeter, scan
import bay

OUT=V7.parent/'v7b'
A,B=sec(58.1),sec(65.)
WATER='鞋底水珠 '


def table(name):
    with (V7/name).open(encoding='utf8') as f:
        header,*rows=csv.reader(f)
    return header,rows


def automation(track):
    # Reconstruct the original shared water fader including its response
    # to the old splashes. Reuse that exact fader on the remaining water,
    # so even the ambience underneath a removed droplet stays unchanged.
    factors=[]
    for i in range(A,B,R//2):
        a,b=i-128,min(i+R//2,B)+128
        bed=pcm('sfx',a,b)
        fx=track[a:b]-bed
        bed+=pcm('field',a,b)+pcm('music',a,b)
        def over(x):
            return v.sig.resample_poly(x,8,1,axis=0,window=('kaiser',9.2))[1024:-1024]
        d,z=over(fx),over(bed)
        margin=(amp(-2.035)-np.sign(d)*z)/np.maximum(abs(d),1e-9)
        factors.append(margin.reshape(-1,16).min(axis=1).clip(0,1))
    g=v.nd.minimum_filter1d(np.concatenate(factors),179,mode='nearest')
    for _ in range(2):
        g=v.nd.uniform_filter1d(g,73,mode='nearest')
    return g[:,None]


def remove(work,windows):
    layers=Layers()
    bay.bay(layers)
    water=layers.track[A:B].copy()
    bay.steps(layers)
    assert [(i,j) for i,j,label,*_ in layers.events if label.startswith(WATER)]==windows
    gain=automation(layers.track)
    bed=pcm('sfx',A,B)
    def printed(x):
        return np.rint((bed+(x-bed)*gain)*SCALE).astype('i')
    # Prove the old render is an exact match before removing anything.
    original=pcm('sfx',folder=V7)
    assert np.array_equal(printed(layers.track[A:B]),original[A:B]*SCALE)
    del layers
    clean=printed(water)
    for i,j in windows:
        original[i:j]=clean[i-A:j-A]/SCALE
    print24(work/'sfx.wav',original)
    assert np.array_equal(pcm('sfx',A,B,work)*SCALE,clean)
    # Once the ambient bay water has ended, the running shoes should
    # be identical to the approved dry v6 effects.
    assert np.array_equal(pcm('sfx',sec(61.3),B,work),pcm('sfx',sec(61.3),B))


def check(work,windows):
    allowed=np.zeros(N,bool)
    for i,j in windows:
        assert A<=i<j<=B and not allowed[i:j].any()
        allowed[i:j]=True
    mix=np.zeros((N,2),'i')
    for k in NAMES:
        p=work/(k+'.wav')
        info=sf.info(p)
        assert (info.samplerate,info.channels,info.subtype,info.frames)==(R,2,'PCM_24',N)
        if k!='sfx':
            assert filecmp.cmp(p,V7/p.name,shallow=False)
        with sf.SoundFile(p) as f:
            for i in range(0,N,R):
                mix[i:i+R]+=f.read(R,dtype='int32')>>8
    old=pcm('sfx',folder=V7)
    new=pcm('sfx',folder=work)
    changed=np.any(old!=new,axis=1)
    assert not changed[~allowed].any()
    assert all(changed[i:j].any() for i,j in windows)
    print('Each of 22 changed, allowed / changed / outside:',allowed.sum(),changed.sum(),
          changed[~allowed].sum(),flush=True)
    del old,new
    assert abs(mix).max()<SCALE and mix.any(axis=1).all()
    sf.write(work/'mix.wav',mix<<8,R,subtype='PCM_24')
    assert np.array_equal(mix,sf.read(work/'mix.wav',dtype='int32')[0]>>8)
    del mix
    m=pcm('mix',folder=work)
    assert scan(np.concatenate([m[-32:],m,m[:32]]))[1]==0
    lu=v.loud(m)
    tp=float(db(v.peak(m,8)))
    meter,_=ffmeter(work/'mix.wav')
    print('LUFS, dBTP, independent meter',lu,tp,meter,flush=True)
    assert abs(lu+14)<.08 and abs(meter[0]+14)<.11 and tp<-1.5 and meter[2]<-1.5
    return m,lu,tp,meter,int(changed.sum())


def tables(work,mix):
    head,cues=table('cues.csv')
    kept=[r for r in cues if not r[3].startswith(WATER)]
    assert len(cues)-len(kept)==22
    spans={}
    for r in kept:
        i,j=map(int,r[4:6])
        if i<B and j>A:
            r[8]=round(level(mix[i:j]),2)
            spans[r[3]]=(i,j)
    assert len(spans)==3
    write(work,'cues.csv',' '.join(head),kept)
    head,contacts=table('contacts.csv')
    keep=[r for r in contacts if not r[0].startswith(WATER)]
    assert len(contacts)-len(keep)==22
    for r in keep:
        if r[0] in spans:
            i,j=spans[r[0]]
            x=pcm('sfx',i,j,work)
            r[-2:]=[round(level(x),3),round(level(x-pcm('sfx',i,j)),3)]
    head[head.index('v7_sfx_rms')]='v7b_sfx_rms'
    write(work,'contacts.csv',' '.join(head),keep)


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    _,cues=table('cues.csv')
    windows=[(int(r[4]),int(r[5])) for r in cues if r[3].startswith(WATER)]
    assert len(windows)==22 and [i for i,j in windows]==bay.STEPS
    with tempfile.TemporaryDirectory(dir=OUT,prefix='.check-') as tmp:
        work=Path(tmp)
        for k in ('music','field','album'):
            shutil.copyfile(V7/(k+'.wav'),work/(k+'.wav'))
        remove(work,windows)
        mix,lu,tp,meter,count=check(work,windows)
        tables(work,mix)
        lines=['# SINGAPOLY · 竖屏声音 v7b','',
               'music.wav、sfx.wav、field.wav、album.wav 从第 0 帧按原电平相加。48 kHz、24 位 PCM、立体声，每声道 5,779,200 个样本，7,224 帧，120.400 秒。','',
               f'- 四轨整数和回读差 0 LSB。总混 {lu:.3f} LUFS-I，8 倍过采样真峰值 {tp:.3f} dBTP。FFmpeg EBU R128 独立回读 {meter[0]:.1f} LUFS、{meter[2]:.1f} dBTP，LRA {meter[1]:.1f} LU。无双声道同时归零的采样点，无孤立尖峰。',
               '- 仅移除 F 段 22 次鞋底溅水。保留原有脚步、偏左的狮口水柱、岸边小浪和右侧喷泉，沿用 v7 水声原有的逐样本增益。61.300–65.000 秒的音效与原干脚步版 v6 逐样本相同。',
               f'- 按 v7 动作表中每次溅水各自的起止样本核对，包括间隙。首个区间从 {windows[0][0]/R:.6f} 秒开始，最后一个在 {windows[-1][1]/R:.6f} 秒结束。22 个区间内共 {count:,} 个立体声采样点改变，区间外最大差值 0 LSB。其余三轨与 v7 逐字节相同。',
               '- [动作时间表](cues.csv) 和 [接触点](contacts.csv) 已删除 22 条溅水记录，按成品重新测量重叠的三处环境水声。接触点表延续 v7 的 v6 对照基准。']
        (work/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
        for name in ('music.wav','sfx.wav','field.wav','album.wav','cues.csv','contacts.csv','REPORT.md'):
            (work/name).replace(OUT/name)


if __name__=='__main__':
    build()
