"""Read back v7, compare the printed integers, and measure the unity sum."""
import csv
import filecmp
from clock7 import (R,P,N,SCALE,START,NAMES,SOURCE,WORK,pcm,sec,level,db,write,v,np,sf)
from measure import ffmeter,scan


def output(work,events):
    # Read signed PCM in blocks. Every non-SFX WAV, including its header,
    # has to match the v6 file. No gain correction on these tracks.
    mix=np.zeros((N,2),dtype='int32')
    for k in NAMES:
        path=work/(k+'.wav')
        info=sf.info(path)
        assert (info.frames,info.samplerate,info.channels,info.subtype)==(N,R,2,'PCM_24')
        if k!='sfx':assert filecmp.cmp(SOURCE/path.name,path,shallow=False),k
        with sf.SoundFile(path) as f:
            for i in range(0,N,R):
                mix[i:i+R]+=f.read(R,dtype='int32')>>8
    assert abs(mix).max()<SCALE
    assert not np.any(~mix.any(axis=1))
    sf.write(work/'mix.wav',mix<<8,R,subtype='PCM_24')
    assert np.array_equal(mix,sf.read(work/'mix.wav',dtype='int32')[0]>>8)
    del mix
    # Independent permitted intervals, including the original ribbon
    # position and the sub-audible highpass return of the shifted effects.
    permitted=np.zeros(N,bool)
    for a,b in [(23.63,23.747),(23.83,23.947),(23.97,24.092),(24.13,24.283),
                (46.98,47.8),(58.10,61.30),(65.8,66.55),(71.370,71.690)]:
        permitted[sec(a):sec(b)]=True
    foot=[sec(59.27),sec(59.73),sec(60.20),sec(60.67)]+[sec(60.9)+11200*j for j in range(18)]
    assert [i for i,j,name,*_ in events if name.startswith('鞋底水珠')]==foot
    for i,j,title,*_ in events:
        if title.startswith('鞋底水珠'):
            assert j-i<=sec(.127) and j<=sec(65)
            permitted[i:j]=True
    assert [i for i,j,title,*_ in events if title.startswith('振翅')]==[
        sec(a) for a in (46.98,47.02,47.06,47.06,47.16,47.19,47.27,47.30)]
    x=pcm('sfx')
    y=pcm('sfx',folder=work)
    change=y-x
    assert not np.any(change[~permitted]),'Changes outside picture and filter returns'
    assert not np.any(change[sec(45.6):sec(46.9)])
    def grains(t):
        return level(change[sec(t):sec(t+.117)])
    ratio=grains(23.83)-grains(23.63)
    assert abs(ratio-20*np.log10(.5))<.0001
    for a,b,side in [(46.98,47.19,-1),(47.27,47.80,1),(58.10,59.18,-1),(65.8,66.42,1)]:
        u=change[sec(a):sec(b)]
        assert (level(u[:,1])-level(u[:,0]))*side>1
    return x,y,ratio


def cue_tables(work,events,x,y,mix):
    with (SOURCE/'cues.csv').open(encoding='utf-8') as f:
        head,*rows=csv.reader(f)
    points=[]
    for i,j,title,note,edge,top,source_level in sorted(events):
        s=next(s for s in reversed(START) if START[s]<=i)
        # The four passing beds fade up rather than striking the picture.
        attack=sec(.08) if j-i>=sec(.75) else 800
        assert np.any(y[i:j]!=x[i:j]) and edge-i<attack,title
        rows.append([s,round((i-START[s])/P,6),'sfx',title,i,j,round(i/R,6),
                     round(j/R,6),round(level(mix[i:j]),2),note])
        points.append([title,round(i/R,6),round(j/R,6),i,edge,top,source_level,
                       round(level(x[i:j]),3),round(level(y[i:j]),3),round(level(y[i:j]-x[i:j]),3)])
    write(work,'cues.csv',' '.join(head),sorted(rows,key=lambda z:int(z[4])))
    write(work,'contacts.csv','cue in_s out_s in_sample source_attack_1pct_sample source_peak_sample source_rms_dbfs v6_sfx_rms v7_sfx_rms sfx_delta_rms',points)


def check(events,tests,protection):
    work=WORK
    x,y,ratio=output(work,events)
    mix=pcm('mix',folder=work)
    cue_tables(work,events,x,y,mix)
    spans=[]
    for title,a,b in [('骰子与草地',23.63,24.283),('鸽群起飞',46.98,47.8),
                      ('狮口水柱、岸边与喷泉',58.1,61.3),('之后的跑鞋水珠',61.3,65.),
                      ('熟食中心',65.80,66.55),('终点带及滤波尾声',71.37,71.69)]:
        i,j=sec(a),sec(b)
        dx=y[i:j]-x[i:j]
        spans.append([title,a,b,level(mix[i:j]-dx),level(mix[i:j]),level(dx)])
    del x,y
    assert scan(np.concatenate([mix[-32:],mix,mix[:32]]))[1]==0
    lu=v.loud(mix)
    print('Levels, null test and timing passed. Integrated LUFS',lu,flush=True)
    tp=float(db(v.peak(mix,8)))
    del mix
    meter,_=ffmeter(work/'mix.wav')
    print('True peak 8x',tp,'EBU',meter,flush=True)
    assert abs(lu+14)<.08 and abs(meter[0]+14)<=.11 and tp<-1.5 and meter[-1]<-1.5
    assert [r[2]+r[3] for r in tests]==[sec(71.4),sec(71.370),3429440,sec(71.438)]
    touch=next(row[3] for row in events if row[2]=='鞋尖触带')
    wingrows=[row for row in events if row[2].startswith('振翅')]
    feet=[row for row in events if row[2].startswith('鞋底水珠')]
    lines=[
        '# SINGAPOLY · 竖屏声音 v7','',
        'music.wav、sfx.wav、field.wav 和 album.wav 从第 0 帧以 0 dB 直接相加。关闭视频自身的音轨。各轨均为 48 kHz、24 位 PCM、立体声，每声道 5,779,200 个样本。258 拍，7,224 帧，120.400 秒。','',
        f'- 总混 {lu:.3f} LUFS-I，8 倍过采样真峰值 {tp:.3f} dBTP。FFmpeg EBU R128 独立回读 {meter[0]:.1f} LUFS、{meter[2]:.1f} dBTP，LRA {meter[1]:.1f} LU。',
        '- 四轨相加后回读误差 0 LSB，无双声道同时归零的采样点，无孤立尖峰。music、field、album 三个文件与 v6 逐字节一致。sfx 编辑区间外逐样本相减为零，包括循环接缝、现场原声和飞行全段。',
        '- 所有新增声音均在本机合成。只让新声避开原片峰值，未改动整片增益。下表是成片双声道 RMS，单位 dBFS。差值一栏为音效相减后实测，终点带包括移除旧声和加入新声两部分。','',
        '| 动作 | 全片秒 | v6 | v7 | 差值轨 |','|---|---|---:|---:|---:|',
        *[f'| {title} | {a:.3f}–{b:.3f} | {old:.2f} | {new:.2f} | {delta:.2f} |'
          for title,a,b,old,new,delta in spans],'',
        '## 画面和听感','',
        f'- 23.630、23.830 秒沙粒散开，第二次比第一次低 {abs(ratio):.3f} dB，有效值减半。23.970 秒擦沙，24.130 秒蹭草，仍以骰子原来的敲击为主。',
        f'- 八只鸽子在 {"、".join(f"{r[0]/R:.2f}" for r in wingrows)} 秒从偏左和中央到右侧依次起飞，47.200 秒给鞋子让位，47.800 秒前散尽。对听后去掉了 45.6–46.9 秒的鸽叫，保留母鸡停步后的半拍。',
        '- 58.10–59.70 秒狮口水声偏左，靠近后消失在卡片后。59.20–61.30 秒岸边三道小浪，59.60–61.10 秒右侧喷泉起落。',
        f'- 鞋底溅水共 {len(feet)} 次，从 59.270、59.730、60.200、60.670、60.900 秒起，随后每 11,200 个采样点一次。最后一滴在 {feet[-1][1]/R:.3f} 秒前收完。',
        '- 65.800–66.550 秒熟食中心从右侧经过，碗碟轻碰、锅勺轻刮。人群由无语词的声音合成。','',
        '## 终点带','',
        f'保留原触带和断带的波形，只移动这两声。触带时音乐还未停止，{touch}。断带未衰减。纸屑、屏幕、看台和观众声仍在原位。用原拟音波形在两版成品中做互相关，偏差以各版调度点为基准。','',
        '| 动作 | 版本 | 位置（样本） | 实测秒 | 偏差（样本） | 相关系数 |','|---|---|---:|---:|---:|---:|',
        *[f'| {name} | {ver} | {pos} | {t:.6f} | {lag} | {r:.4f} |' for name,ver,pos,lag,t,r in tests],'',
        '## 新增声音的峰值控制','',
        '仅下列新层在与原有瞬态重合时短暂降低，保持原有敲击和音乐。','',
        '| 起始秒 | 最大衰减 dB | 累计作用 ms |','|---|---:|---:|',
        *[f'| {a:.3f} | {g:.2f} | {d:.2f} |' for a,g,d in protection],'',
        '[动作时间表](cues.csv) 保留 v6 记录并加入本轮动作。[本轮接触点](contacts.csv) 按原始单声部或立体声事件记录混入前的起音、峰值和电平，末三列为成品窗口实测，可能有其他动作重叠。区间包含起点，不含终点。']
    (work/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
