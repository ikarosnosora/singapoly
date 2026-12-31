"""Verify only three narrow changes and regenerate the two delivery lists."""
import csv
import filecmp
from layers import (SRC,TEMP,CUTS,LABELS,NAMES,pcm,np,sf,sec,v,N,R,db,
                    level,write,SCALE)
from sound import measure
from measure import ffmeter,scan,printed_offset
from session import read
import foley
import json


def compare():
    total=np.zeros((N,2),dtype='int32')
    for k in NAMES:
        path=TEMP/(k+'.wav')
        info=sf.info(path)
        assert (info.frames,info.samplerate,info.channels,info.subtype)==(N,R,2,'PCM_24')
        if k!='sfx':
            assert filecmp.cmp(path,SRC/path.name,shallow=False),k
        with sf.SoundFile(path) as stream:
            for i in range(0,N,R):
                total[i:i+R]+=stream.read(R,dtype='int32')>>8
    assert abs(total).max()<SCALE and total.any(axis=1).all()
    sf.write(TEMP/'mix.wav',total<<8,R,subtype='PCM_24')
    assert np.array_equal(total,sf.read(TEMP/'mix.wav',dtype='int32')[0]>>8)
    del total
    changed=np.any(pcm('sfx',folder=TEMP)!=pcm('sfx',folder=SRC),axis=1)
    counts=[]
    for a,b in [(58.1,61.3),(65.8,66.55),(69.30,69.419)]:
        i,j=sec(a),sec(b)
        assert changed[i:j].any()
        counts.append(int(changed[i:j].sum()))
        changed[i:j]=False
    assert not changed.any()
    print('Changed within the three effects:',counts,'Outside:',changed.sum(),flush=True)
    return counts


def phone_test(mix,stats):
    rows=[]
    for k,(a,b) in enumerate(CUTS):
        i,j=sec(a),sec(b)
        old=np.load(TEMP/(str(k)+'.npy'))
        delta=pcm('sfx',i,j,TEMP)-pcm('sfx',i,j,SRC)
        before=measure(old,mix[i:j]-delta)
        after=measure(old+delta,mix[i:j])
        assert np.allclose(before+after,stats[k],atol=.002)
        assert after[1]-before[1]>5
        rows.append((LABELS[k],a,b,after[0]-before[0],after[1]-before[1],
                     level(mix[i:j]-delta),level(mix[i:j])))
        print('Readback',rows[-1],flush=True)
    # The original 119 ms flutter shares its onset with the shoe.
    # Verify their timing has not separated in the reprint.
    c=next(c for c in read() if c.section=='F' and c.key=='feather')
    probe=v.pan(foley.custom(c),c.pan)
    for folder in (SRC,TEMP):
        left=c.i-4800
        z=pcm('sfx',left,c.i+len(probe)+4800,folder)
        lag,r=printed_offset(z,4800,probe)
        print('Wing correlation and offset:',r,lag,flush=True)
        assert lag==0 and r>.28
    return rows


def load_table(name):
    with (SRC/name).open(encoding='utf-8') as f:
        head,*rows=csv.reader(f)
    return head,rows


def tables(mix):
    title='飞鸟掠过'
    head,cues=load_table('cues.csv')
    i,j=map(sec,CUTS[2])
    cues.append(['F',26.5,'sfx',title,i,j,i/R,j/R,0,'原羽声，鞋尖落地后突出第二下'])
    timings={}
    for row in cues:
        a,b=map(int,row[4:6])
        if any(sec(l)<=a and b<=sec(r) for l,r in CUTS):
            row[8]=round(level(mix[a:b]),2)
            timings[row[3]]=(a,b)
    assert len(timings)==5
    write(TEMP,'cues.csv',' '.join(head),sorted(cues,key=lambda z:int(z[4])))
    head,cols=load_table('contacts.csv')
    head[head.index('v7b_sfx_rms')]='v7c_sfx_rms'
    # As in v7b, source columns precede mix processing. The last three
    # columns compare the finished effects track with the v6 print.
    c=next(c for c in read() if c.section=='F' and c.key=='feather')
    x=v.pan(foley.custom(c),c.pan)*v.amp(c.gain)
    y=abs(x).max(axis=1)
    cols.append([title,i/R,j/R,i,i+int(np.flatnonzero(y>y.max()*.01)[0]),
                 i+int(y.argmax()),round(level(x),3),0,0,0])
    for row in cols:
        if row[0] in timings:
            a,b=timings[row[0]]
            base=pcm('sfx',a,b)
            final=pcm('sfx',a,b,TEMP)
            row[-3:]=[round(level(x),3) for x in (base,final,final-base)]
    write(TEMP,'contacts.csv',' '.join(head),sorted(cols,key=lambda z:int(z[3])))


def verify(stats):
    counts=compare()
    mix=pcm('mix',folder=TEMP)
    rows=phone_test(mix,stats)
    tables(mix)
    assert scan(np.concatenate((mix[-32:],mix,mix[:32])))[1]==0
    lu=v.loud(mix)
    tp=float(db(v.peak(mix,8)))
    del mix
    ff,_=ffmeter(TEMP/'mix.wav')
    print('LUFS-I / TP 8x / EBU',lu,tp,ff,flush=True)
    assert abs(lu+14)<.06 and abs(ff[0]+14)<.11 and tp<-1.5 and ff[2]<-1.5
    lines=['# SINGAPOLY · 竖屏声音 v7c','',
           '从第 0 帧按原电平叠加 music.wav、sfx.wav、field.wav、album.wav，视频原声静音。48 kHz、24 位双声道 PCM，每声道 5,779,200 个样本，7,224 帧，120.400 秒。','',
           f'- 四轨整数和回读误差 0 LSB。总混 {lu:.3f} LUFS-I，8 倍过采样真峰值 {tp:.3f} dBTP。FFmpeg EBU R128 独立回读 {ff[0]:.1f} LUFS、{ff[2]:.1f} dBTP，LRA {ff[1]:.1f} LU。无双声道同时归零的样本，无孤立尖峰。',
           '- 相对 v7b 仅提高海湾水声、熟食中心和原有飞鸟声。music、field、album 文件逐字节一致。音效轨在下列三段以外逐样本相减为零。未恢复鞋底溅水。','',
           '## 手机扬声器模拟','',
           '两版按同一固定增益折成单声道，串联两级 260 Hz 二阶高通，2.7 kHz 宽峰提升 2.5 dB，7.6 kHz 二阶低通。各段前后使用相同播放增益，未做分段响度归一。此为模拟试听，未用实体手机复核。','',
           '提升量针对独立效果在上述模拟中的 RMS，包含增益、均衡及局部峰值保护。成片两列为未模拟的双声道总混 RMS，单位 dBFS。','',
           '| 动作 | 全片秒 | 效果提升 | 1.5–5 kHz 提升 | v7b 成片 | v7c 成片 | 改动采样点 |',
           '|---|---|---:|---:|---:|---:|---:|',
           *[f'| {name} | {a:.3f}–{b:.3f} | {g:+.1f} dB | {band:+.1f} dB | {prev:.2f} | {final:.2f} | {n:,} |'
             for (name,a,b,g,band,prev,final),n in zip(rows,counts)],'',
           '- 海湾保留原来偏左的狮口水柱、岸边浪和偏右的喷泉。用 v7b 与 v6 的差值分离水声，避免抬高脚步和翻卡。',
           '- 熟食中心同样从原音效轨分离。把碗碟和锅勺声留在右侧经过的那一小段，保持原有节奏。',
           '- 飞鸟与鞋落地同在 69.300 秒。按原拟音和房间处理重建两次，取保留与静音羽声的差值，重点提升落脚后约 65 和 93 毫秒的羽声。模拟提升量以重建的独立羽声估算。',
           '- 三处增量单独控制峰值，未压低音乐。保留了 v7b 的循环接缝、终点带和其他镜头。','',
           '[动作时间表](cues.csv) 和 [接触点](contacts.csv) 已按新成品更新。接触点保留入混前的素材数据和 v6 比较基准，补列原有飞鸟动作。']
    (TEMP/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
