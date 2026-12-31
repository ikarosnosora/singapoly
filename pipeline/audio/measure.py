"""Read the PCM and the delivery codec back. All values in the report are
measured here. No network, playback devices, or picture renders are used."""
from library import R,F,N,START,STEMS,STEM,AUDIO,ROOT,v,db,performances
from build import MUSIC_HOLES,FX_HOLES,VOIDS,LIVE,pos
import csv
import json
import re
import subprocess
from itertools import combinations
import numpy as np
import scipy.fft as ft
import scipy.signal as sig
import soundfile as sf

def write(work,filename,header,rows):
    with (work/filename).open('w',newline='',encoding='utf8') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)

def ffmeter(path):
    data=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-nostats','-threads','1',
                         '-i',str(path),'-af','ebur128=peak=true','-f','null','-'],
                        capture_output=True,text=True,check=True).stderr
    summary=data.split('Summary:')[-1]
    values=[float(re.search(x+r':\s+(-?[\d.]+)',summary)[1]) for x in ('I','LRA','Peak')]
    curve=[[round(float(x),1) for x in tup] for tup in re.findall(
       r't:\s*([\d.]+)\s+TARGET:.*?M:\s*(\S+)\s+S:\s*(\S+)\s+I:\s*(\S+)',data)]
    return values,curve

def corr(x):
    return float(np.corrcoef(x.T)[0,1]) if np.any(x) else np.nan

def lev(x):
    return float(db(v.rms(x)))

def format_num(x):
    return f'{x:.2f}' if np.isfinite(x) and x> -200 else '—'

def scan(x):
    # The cut itself compared with the loudest neighbouring derivative,
    # excluding that sample. Then flag isolated one-sample outliers anywhere.
    jumps=[]
    for j in range(2,90):
        i=pos(j)
        diff=np.max(abs(np.diff(x[i-241:i+241],axis=0)),axis=1)
        peak=max(diff[:240].max(),diff[241:].max(),1e-9)
        jumps.append((j,float(diff[240]),float(diff[240]/peak)))
    spikes=0
    for i in range(1,len(x)-1,R):
        j=min(i+R,len(x)-1)
        for stereo in (0,1):
            z=x[i-1:j+1,stereo]
            a,b,c=z[:-2],z[1:-1],z[2:]
            suspect=np.flatnonzero((abs(b-a)>.12)&(abs(b-c)>.12)&(abs(a-c)<.04))
            for k in suspect:
                left=i+k
                around=x[max(0,left-16):left+17,stereo]
                if abs(b[k])>5*np.sqrt(max(0.,(np.sum(around**2)-b[k]**2)/(len(around)-1))):
                    spikes+=1
    return jumps,spikes

def thirds(x):
    # 8192 point Hann, hop 2400 (50 ms), integrated bin powers. The same
    # one-sided Parseval correction for both ears, mix and isolated stems.
    centres=1000*2.**(np.arange(-15,13)/3)
    edges=np.r_[centres*2**(-1/6),centres[-1]*2**(1/6)]
    n=8192
    win=np.hanning(n).astype('f')
    idx=np.searchsorted(ft.rfftfreq(n,1/R),edges)
    slices=np.lib.stride_tricks.sliding_window_view(x,n,axis=0)[::2400]
    out=[]
    for i in range(0,len(slices),48):
        z=ft.rfft(slices[i:i+48]*win,axis=-1,workers=1)
        power=np.mean(abs(z)**2,axis=1)*2/(n*np.sum(win**2))
        out.append(np.add.reduceat(power,idx,axis=-1)[:,:-1])
    return centres,np.concatenate(out)

def spectrum(work,parts,mix,reference):
    labels=(*STEMS,'mix','v2')
    levels=[]
    for x in [*parts,mix,reference]:
        centres,power=thirds(x)
        levels.append(power)
    totals=[10*np.log10(np.maximum(np.mean(p,axis=0),1.e-20)) for p in levels]
    write(work,'spectrum.csv','Hz '+' '.join(labels),[
       [round(f,1),*[round(float(z[i]),2) for z in totals]] for i,f in enumerate(centres)])
    pairs=[]
    table=[]
    # Proxy for masking: both stems active and within 6 dB of one another.
    # Express denominators as *co-active* cells, never count digital silence.
    for a,b in combinations(range(3),2):
        A,B=[10*np.log10(np.maximum(levels[q],1e-20)) for q in (a,b)]
        both=(A>-50)&(B>-50)
        same=both&(abs(A-B)<=6)
        pairs.append((labels[a],labels[b],int(both.sum()),100*same.sum()/max(1,both.sum())))
        for i,f in enumerate(centres):
            count=both[:,i].sum()
            table.append([labels[a],labels[b],round(f,1),count,same[:,i].sum(),
                          round(100*same[:,i].sum()/count,2) if count else '',
                          int(np.sum((A[:,i]-B[:,i]>6)&both[:,i])),
                          int(np.sum((B[:,i]-A[:,i]>6)&both[:,i]))])
    write(work,'masking.csv','A B Hz active_cells within_6dB pct A_over_by_6dB B_over_by_6dB',table)
    groups=[]
    for lo,hi in [(28,90),(90,289),(289,900),(900,2900),(2900,9000),(9000,18000)]:
        k=(centres>=lo)&(centres<hi)
        groups.append((lo,hi,*[10*np.log10(p[:,k].sum(axis=1).mean()) for p in levels[-2:]]))
    return groups,pairs

def shots(work,parts,mix,jumps):
    table=[]
    for n in range(1,90):
        i,j=pos(n),pos(n+1)
        x=mix[i:j]
        lu=[v.loud(z[i:j]) for z in [mix,*parts]]
        mono=v.loud(x.mean(axis=1))+3.0103-lu[0] if np.isfinite(lu[0]) else np.nan
        table.append([n,i//F,j//F,*lu,lev(x),float(db(abs(x).max())),corr(x),mono,
                      float(db(jumps[n-2][1])) if n>1 else -240])
    write(work,'shots.csv','shot in_frame out_excl mix_LUFS music_LUFS sfx_LUFS field_LUFS RMS_dBFS peak_dBFS corr mono_delta_LU cut_difference_dBFS',
          [r[:3]+[format_num(x) for x in r[3:]] for r in table])
    return table

# Beds, sustained swells and moves through space have no sync transient at
# the start of the clip. Check the field recording's internal actions below.
BEDS={'v0001','lapping','v0743','v0758','v0785','china','leaves','canvas','fan',
      'v0865','stand','applause','v0904','v0928','v0929','v0934'}

# Independent picture targets, in local 60 fps frames. A layer already
# aligned to another one (e.g. the pouch and foil) still gets its own test.
# blender/fx/title.py gives 30 fps landings. The outgoing wave in
# models/title_water.py starts spreading four exposures before each one.
LETTER_LAND=(210,216,220,226,230,236,242,248,252)
MARKS={
    6:{'heave':84,'lift':90,'lens':94,'settle':160,'turn':164,
       **{f'float.{j}':land-8 for j,land in enumerate(LETTER_LAND)},
       'map.lead.60.11':252,'dropair':262,'ring':280,'squeak':283,'wake':290,'subtitle':308},
    7:{'v0735':0},
    11:{'v0741':-4,'v0742':0,'v0744':63,'v0745':68,'v0747':108,'v0748':112},
    12:{'v0749':0,'v0750':16,'v0751':28},
    21:{'v0762':0,'v0763':26},
    22:{'v0764':-4,'v0765':0,'v0768':7,'v0766':24,'v0767':28},
    24:{'v0770':0,'v0771':18,'v0772':27},
    35:{'drip.5':0,'drip.0':12,'drip.1':19,'drip.2':36,'drip.4':58,'drip.3':63,'drip.6':80},
    36:{'corner.0':8,'corner.1':18,'corner.2':23},
    38:{'v0787':27,'v0788':48,'v0789':66},
    39:{'v0790':0,'v0791':1},
    41:{'bite':2,'catch':9,'release':14,'fold':22,'gel':28,'thread':48},
    43:{'v0820':28,'v0821':56,'underfoot':92},
    45:{**{f'v{881+j:04d}':14*j for j in range(8)},'toe':110,
        'v0889':21,'strap.0':44,'strap.1':66,'rest.0':58,'v0891':65},
    60:{'v0901':0,'strap.2':15,'v0902':28,'v0903':28,'confetti':28},
    70:{'v0919':28},
    72:{'v0922':15,'v0923':16},
    73:{'v0925':24},
    82:{'v0930':35},
    84:{'v0932':14,'v0933':20,'rest.1':28},
    85:{'submerge':0,'fall':36,'plop':44,'lid':56},
    86:{'v0935':0}
}

def printed_offset(z,i,probe,music=False):
    # Match a phase-corrected attack in a six-frame search. Normalize for
    # the varying level of the rest of the effects in that same window.
    ref=v.filt(v.filt(probe,[29,15800] if music else [31,16600]),14,'high')
    search=3*F
    x=z[i-search:i+search+len(ref)].astype(float)
    x,ref=[np.diff(a,axis=0) for a in (x,ref)]
    xy=sum(sig.correlate(a,b,'valid',method='fft') for a,b in zip(x.T,ref.T))
    power=np.r_[0,np.cumsum(np.sum(x*x,axis=1))]
    energy=power[len(ref):]-power[:-len(ref)]
    match=xy/np.sqrt(np.maximum(energy,1.e-18)*np.sum(ref**2))
    best=np.argmax(match)
    return int(best)-search,float(match[best])

def hits(work,parts,events):
    records=[]
    matched=[]
    attacks=[]
    pending={(n,take) for n,targets in MARKS.items() for take in targets}
    def verify(n,f,take,z,i,probe,onset,music=False):
        shift,c=printed_offset(z,i,probe,music)
        target=MARKS.get(n,{}).get(take,f)
        error=(i+shift+onset-pos(n,target))/F
        matched.append([n,f,take,shift,round(c,4),round((onset+shift)/F,5),target,round(error,5)])
        assert abs(shift)<=F and abs(error)<=1,matched[-1]
        pending.discard((n,take))
    for row,i,n,onset,crest,probe in sorted(events,key=lambda e:e[1]):
        stem=STEM[row['lane']]
        z=parts[STEMS.index(stem)]
        j=min(i+n,len(z))
        assert np.any(z[i:j]),row
        if stem!='field' and row['take'] not in BEDS:
            assert onset<=F,(row,onset/F)
            attacks.append(onset/F)
            if probe is not None:
                shot,take=int(row['shot']),row['take']
                verify(shot,float(row['frame']),take,z,i,probe,onset,stem=='music')
                # v2's enamel() prints two actual contact transients within
                # a single take. Test them independently, without retriggering.
                if take=='v0919':
                    sign=performances()[take][0]
                    for sec,target in [(.122,35),(.264,44)]:
                        off=round(sec*R)
                        verify(70,target,'rebound.'+str(target),z,i+off,sign[off:off+4*F],0)
                if take.startswith('float.'):
                    target=LETTER_LAND[int(take[-1])]
                    verify(6,target,'slap.'+take[-1],z,i+8*F,probe[8*F:12*F],0)
                if take=='confetti':
                    assert 42<=28+crest/F<=44
                    verify(60,43,'streamers.apex',z,i+15*F,probe[15*F:19*F],0)
        records.append([row['shot'],row['frame'],row['sound'],row['take'],stem,i,round(i/F,5),
                        round(onset/F,5),round(crest/F,5),round(lev(z[i:min(j,i+2*F)]),2)])
    write(work,'hits.csv','shot local_frame sound take stem start_sample film_frame dry_onset_delay_frames dry_peak_delay_frames stem_first_2f_dBFS',records)
    assert not pending,pending
    write(work,'sync.csv','shot local_frame take lag_samples correlation onset_delay_frames target_frame target_error_frames',matched)
    return records,attacks,matched

def spectrograms(work):
    # Identical scales, top = exact PCM sum, bottom = isolated effects.
    for shot,start,end in [(6,336,780),(85,5460,5640)]:
        graph=(f'showspectrumpic=s={(end-start)*(4 if shot==6 else 6)}x320:color=viridis:stop=12000:'
               'scale=log:drange=80:limit=-12:legend=1')
        args=['ffmpeg','-nostdin','-v','error','-y','-filter_complex_threads','1']
        for src in ('mix.wav','sfx.wav'):
            args+=['-threads','1','-ss',str(start/60),'-t',str((end-start)/60),'-i',str(work/src)]
        args+=['-filter_complex',f'[0:a]{graph}[a];[1:a]{graph}[b];[a][b]vstack',
               '-frames:v','1','-threads','1',str(work/f'spectrogram-{shot}.png')]
        subprocess.run(args,check=True)

def check(work,events,stats):
    print('Readback, cuts, stem isolation and stereo',flush=True)
    names=(*STEMS,'mix')
    waves=[]
    for name in names:
        path=work/(name+'.wav')
        info=sf.info(path)
        assert (info.channels,info.frames,info.samplerate,info.subtype)==(2,N,R,'PCM_24')
        x=sf.read(path,dtype='float32')[0]
        assert not np.any(x[[0,-1]]) and np.isfinite(x).all()
        waves.append(x)
    music,fx,field,mix=waves
    parts=waves[:3]
    # Binary32 can represent all signed 24-bit PCM samples exactly. The
    # integer sum stays within the exact integer range even before cancellation.
    assert np.array_equal(sum((x*8388608).astype('i') for x in parts),(mix*8388608).astype('i'))
    for a,b in VOIDS: assert all(not np.any(x[a:b]) for x in waves)
    for a,b in MUSIC_HOLES: assert not np.any(music[a:b])
    for a,b in FX_HOLES: assert not np.any(fx[a:b])
    for a,b in LIVE: assert np.array_equal(field[a:b],mix[a:b])
    assert not np.any(field[pos(86):])
    assert not np.any(fx[pos(32):pos(32,24.92)])
    assert not np.any(music[pos(86):])
    tail=N-56*F
    assert np.any(mix[tail:]) and np.max(abs(mix[-480:]))<.001
    ref=sf.read(ROOT/'audio/v2/mix.wav',dtype='float32')[0]
    thumb=mix[pos(66):pos(67)]
    assert len(thumb)==134400 and np.array_equal(thumb,ref[140*22400:146*22400])
    approved=sf.read(AUDIO/'v3-51bars/field.wav',start=4032*F,frames=len(thumb),dtype='float32')[0]
    assert np.array_equal(thumb,approved)
    previous=sf.read(AUDIO/'v3-50bars/field.wav',start=3920*F,frames=len(thumb),dtype='float32')[0]
    assert np.array_equal(thumb,previous)
    assert not np.any(music[pos(66):pos(67)]) and not np.any(fx[pos(66):pos(67)])
    assert not np.any(mix[pos(66)-1:pos(66)+1])
    assert sum(r[0]['take']=='rubber' for r in events)==1
    assert sum(r[0]['sound'].startswith('拇指·G5') for r in events)==4
    assert sum(r[0]['sound'].startswith('亮格 ') for r in events)==42
    assert sum(r[0]['sound'].startswith('五点·第') for r in events)==5
    jumps,spikes=scan(mix)
    worst=max(jumps,key=lambda r:r[2])
    assert not spikes and worst[2]<1.6
    table=shots(work,parts,mix,jumps)
    records,attacks,matched=hits(work,parts,events)
    spectrograms(work)
    groups,pairs=spectrum(work,parts,mix,ref)
    pcm,curve=ffmeter(work/'mix.wav')
    aac,_=ffmeter(work/'声音.m4a')
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(work/'声音.m4a')]))['streams'][0]
    assert probe['time_base']=='1/48000' and int(probe['duration_ts'])==N and float(probe['start_time'])==0
    assert [r[0] for r in curve]==[i/10 for i in range(1,N//4800+1)]
    # FFmpeg's sliding sum can round negative in the last few quantization
    # steps of a fade. Recompute that ungated block in double precision,
    # retaining 400 ms of filter history. Only digital zero gets -inf.
    for row in curve:
        if not np.isfinite(row[1]):
            end=round(row[0]*R)
            if not np.any(mix[max(0,end-19200):end]):
                row[1]=-np.inf
            else:
                v.loud(mix[end-38400:end].astype(float))
                row[1]=round(float(v.meter.blockwise_loudness[-1]),1)
                assert np.isfinite(row[1]) and row[1]<-100,row
    for reading in (pcm,aac):
        assert abs(reading[0]+14)<=.1 and reading[2]<=-1.5,reading
    write(work,'loudness.csv','end_seconds frame_end_excl momentary_400ms short_term_3s integrated_to_date',
          [[t,round(t*60),m,s,i] for t,m,s,i in curve])
    print('4× / 8× intersample checks',flush=True)
    stereo_corr=corr(mix)
    mono=v.loud(mix.mean(axis=1))+3.0103-v.loud(mix)
    peak4=float(db(v.peak(mix,4)))
    peak8=float(db(v.peak(mix,8)))
    assert max(peak4,peak8)<=-1.5 and abs(v.loud(mix)+14)<.04 and mono>-.9
    checks=[]
    for name,x in zip(names,waves):
        checks.append((name,v.loud(x),lev(x),float(db(abs(x).max())),
                       float(db(v.peak(x,4))) if name!='mix' else peak4,corr(x)))
    assert max(r[4] for r in checks)<=-1.5
    print('Mix',checks[-1],'AAC',aac,'8×',peak8,flush=True)
    def line(s): report.append(s)
    report=[]
    line(f"""# SINGAPOLY · 竖版声音 v3

从第 0 帧并放三条 WAV，各 0 dB。每条 48 kHz、双声道、24 bit PCM，每声道 {N:,} 样本。52 小节 × 4 拍 × 28 帧，加片尾 56 帧，合计 {N//F:,} 帧，{N/R:.6f} 秒。每帧 800 样本，零起算，出点不含。三轨逐样本整数相加与测量母带相差 **0 LSB**。剪片用 WAV，听样用「声音.m4a」。

## 总混

- 综合 **{v.loud(mix):.3f} LUFS**，真峰 **{peak8:.2f} dBTP**（8 倍上采样）。FFmpeg EBU R128 独立读回 {pcm[0]:.1f} LUFS、{pcm[2]:.1f} dBTP、LRA {pcm[1]:.1f} LU。AAC 解码复测 {aac[0]:.1f} LUFS、{aac[2]:.1f} dBTP、LRA {aac[1]:.1f} LU，容器起点 0，播放时长 {int(probe['duration_ts']):,} 样本。静场用 PCM 验证，AAC 有编码窗。
- 三轨共用立体声前瞻限幅。总增益 {stats['trim']:+.2f} dB，最大衰减 {stats['reduction']:.2f} dB，{stats['limited']:.2f}% 的时间衰减超过 0.026 dB。峰值与综合响度差 {peak8-v.loud(mix):.2f} dB，样本峰与均方根差 {checks[-1][3]-checks[-1][2]:.2f} dB。
- 左右相关 {stereo_corr:+.3f}。折成单声道再复制到双声道，综合变化 {mono:+.2f} LU，单镜最低 {np.nanmin([r[10] for r in table]):+.2f} LU。
- 88 个切口逐一比较相邻采样差与两侧 5 ms 内的最大采样差。最大比值 {worst[2]:.3f}（镜 {worst[0]} 入点），全片孤立尖峰 {spikes} 个。尖峰定义为前后两跳均大于 0.12 满幅、两邻点之差低于 0.04、中心幅度高于两侧各 16 样本 RMS 的 5 倍。
- [响度曲线数据](loudness.csv) 每 100 ms 一点，400 ms 瞬时、3 s 短时。同目录的 HTML 留在 50 小节旧版。[shots.csv](shots.csv) 逐镜列出电平、相关、折叠损失和切点。短镜单独计门限，不能相加求全片响度。

| 轨 | LUFS-I | RMS dBFS | 样本峰 dBFS | 真峰 dBTP ×4 | 相关 |
|---|---:|---:|---:|---:|---:|""")
    for name,lu,rms,pk,tp,c in checks:
        line(f'| {name} | {lu:.2f} | {rms:.2f} | {pk:.2f} | {tp:.2f} | {c:+.3f} |')
    delta=R//50
    i=pos(66)
    line(f"""
## 镜 66

第 **{i//F} 帧**、{i:,} 样本、{i/R:.6f} s 进入，至第 {pos(67)//F} 帧。前后 20 ms 分别为 {lev(mix[i-delta:i]):.2f} 和 {lev(mix[i:i+delta]):.2f} dBFS RMS。镜 65、66 分别为 {table[64][3]:.2f}、{table[65][3]:.2f} LUFS。接缝两侧各一个采样均为 0。

六拍 134,400 个双声道样本与 50、51 小节两份备份的现场轨及 v2 同期逐点相等。音乐、拟音、混响全部为 0。rec-15.MOV 的 8.47–11.27 s 原速播放，不配第五声。原拍摄现场有扩声，沿用 v2 的高通和稳态背景衰减。发布前仍需片主确认这句人声。

## 声画对点

[编辑表](../../../audio/cues.csv) 是唯一的排声入口。[测量明细](hits.csv) 含 {len(records)} 个声音，取每个干声峰值的 10% 为起音，列出起音、峰值距排入帧的差值和成品对应轨前两帧 RMS。持续氛围、长音渐入、掠过和实录不以片段起点作打点。{len(attacks)} 个有明确起音的声音，最迟 {max(attacks):.5f} 帧。另将全片拟音起音、片头主旋律与声内动作共 {len(matched)} 处逐个与落盘的对应轨做[互相关复核](sync.csv)，在前后 3 帧内搜索，波形最大偏移 {max(abs(m[3]) for m in matched)} 个采样。加上起音，绝对偏差最大 {max(abs(m[7]) for m in matched):.5f} 帧。以下为 60 fps 动作点。按新版帧表和动画脚本对位，未做锁画试听。

| 镜 | 动作 | 镜内帧 | 全片帧 | 起音延迟（帧） |
|---|---|---:|---:|---:|""")
    featured={'key.63','key.65','v0730','v0731','key.67','ripples','rubber','heave','lift','runoff','v0016','v0019','v0735',
              'rise','rimrun','leafrush','settle','submerge','ebb','fall','bob','lid','tear',
              'wing.0','near.0','near.1','near.2','v0769','v0941','v0943','v0944','drip.0','drip.3',
              'bite','catch','release','fold','gel','thread','face.0','face.1','leaf.28',
              'wing.12','wing.16','wing.20','confetti','v0908','v0919','crack','spout','plop',
              'v0935','v0732','v0733','v0936','v0937','v0938','v0939','sniff.0','sniff.1','v0940'}
    for shot,frame,sound,take,stem,samp,f,onset,crest,rms in records:
        if take.startswith('pop.') or take in featured or take in MARKS.get(int(shot),{}):
            line(f'| {shot} | {sound} | {frame} | {f:g} | {onset:.3f} |')
    line('\n录音动作另取现场轨 1.95–10.4 kHz，每 2.5 ms 计一次 RMS，目标前后约一帧内找最大上升沿。\n')
    line('| 镜 | 预计镜内帧 | 测得镜内帧 | 偏差（帧） |')
    line('|---|---:|---:|---:|')
    for n,target in [(16,28),(81,13.575),(81,33.24)]:
        x=v.filt(field[pos(n):pos(n+1)],[1950,10400],order=3)
        z=x[:len(x)//120*120].reshape(-1,120,2)
        e=db((z**2).mean(axis=(1,2))**.5)
        j=round(target*F/120)
        actual=(np.argmax(np.diff(e[j-8:j+9]))-7+j)*120/F
        assert abs(actual-target)<=1,(n,target,actual)
        line(f'| {n} | {target:g} | {actual:.2f} | {actual-target:+.3f} |')
    line(f"""
- 镜 6 内 68–83 帧全静，84 帧顶起，90 帧离水，94 帧水拍镜头。112、140 帧是引子，160 帧城落稳。164–224 帧一阵风越过岛。字母在 202、208、212、218、222、228、234、240、244 帧破水，分别提前四格 30 fps 曝光，八帧后轻拍海面。SINGA / POLY 的音高沿用主题前六音再回落。
- **252 帧（全片 {START[6]+252} 帧，{pos(6,252)/R:.3f} 秒）主题首次完整奏出**。C、F 之后让一格给 280 帧的落水，283 帧鸭子轻响，290 帧水推向两旁。G、降 B、D、降 E 收回，308 帧小字只带一线水。336 帧长音上留海面，364 帧起收向 7 的相纸（全片 {START[7]} 帧）。
- 16 的同期重响在第 {START[16]+28} 帧。81 的两声真钟取自原片 0.35625、0.684 秒，对应第 {round(START[81]+13.575)}、{round(START[81]+33.24)} 帧。23 的鸡爪在 {START[23]+50} 帧。25 从原片 5.05 秒入。
- 阳台雨越过 34 的切口。35 瓷面 12、63，包盖 19、58，带子 0、36、80。36 骰子 8、18、23 三触，转动余音到 37 首帧止。
- 41 在 2 帧起撕，9 帧卡住，14–21 帧撕穿，22 帧断开。28 帧出胶，48 帧触镜，54 帧拟音收净。43 鞋下 92–104 帧低音接原来 42 音，112 帧起跑。
- 45 鞋尖最后一下在 110 帧，接实拍柏油。60 纸带随第二步 28 帧起，42–44 帧翻身。70 的两次回弹已在原搪瓷干声内，按原采样时刻复核。
- 85 的前 36 帧用镜 6 的上冲声和木片倒放收窄。36 帧鸭子下坠，44 帧（全片 {START[85]+44} 帧）落水，50 帧回弹，56 帧（{START[85]+56} 帧）全撤水声，接纸盒。86 首帧扣盖（{START[86]} 帧），黑场 {START[89]} 帧。

""")
    line('## 静场和尾音\n')
    line('所有轨逐样本为 0 的区间为 '+ '、'.join(f'[{a/F:g}, {b/F:g})' for a,b in sorted(VOIDS))+' 帧，另核过全部停乐区间。16、25、27、34、66、83 的总混与现场轨相等。')
    line(f"\n第 {tail//F} 帧起 100 ms 的铁皮 RMS 为 {lev(mix[tail:tail+4800]):.2f} dBFS，最后 100 ms 为 {lev(mix[-4800:]):.2f}，末 10 ms 为 {lev(mix[-480:]):.2f}，末样本为 0。")
    line(f"""
## 频谱与遮蔽

[5.60–13.00 秒](spectrogram-6.png) 和 [91.00–94.00 秒](spectrogram-85.png) 的频谱图。上半为三轨总和，下半为拟音。横轴从窗口起点计秒，纵轴 0–12 kHz。

参照同一部片已通过的 v2 母带，原值复测 {v.loud(ref):.2f} LUFS、左右相关 {corr(ref):+.3f}、峰均差 {float(db(abs(ref).max()))-lev(ref):.2f} dB。本次目标为 −14 LUFS、最高 −1.5 dBTP。本表比较原始电平，未做响度配平。未引入参考音乐。

| 三分之一倍频程中心频率范围（Hz） | v3 dBFS | v2 dBFS | 差 dB |
|---|---:|---:|---:|""")
    for lo,hi,a,b in groups:line(f'| {lo}–{hi} | {a:.2f} | {b:.2f} | {a-b:+.2f} |')
    line("""
8192 点 Hann 窗，每 50 ms 一窗。双声道分别积分后取均值。28 个三分之一倍频程的中心从 31.25 Hz 到 16 kHz。[频谱](spectrum.csv) 和 [遮蔽明细](masking.csv) 按频带列出。两轨同一时频格均高于 −50 dBFS 才计为同时活动，差不超过 6 dB 就标作可能竞争。此指标不能代替听感。

| 两轨 | 同时活动格数 | 可能竞争 |
|---|---:|---:|""")
    for a,b,count,pct in pairs:line(f'| {a} / {b} | {count} | {pct:.1f}% |')
    line("""
### 重点窗口

取成品各轨在同一窗口、同一频带的 RMS。纸边、振翅和落水看短窗，低音鼓不参与高频比较。雨和水柱刻意留在现场水声中。

| 镜 · 起始帧 | 时长 ms | 范围 Hz | 音乐 | 拟音 | 现场 |
|---|---:|---:|---:|---:|---:|""")
    for n,f,ms,lo,hi in [(6,112,55,850,5600),(6,136,40,700,6100),(6,147,40,700,6100),
                         (6,160,65,60,5200),(6,188,160,125,2550),(6,202,64,130,4400),
                         (6,222,64,140,3900),(6,244,64,130,4100),(6,252,175,80,6600),
                         (6,280,59,95,5100),(6,283,92,740,3100),(6,290,67,115,2800),
                         (6,350,320,350,4900),(7,0,40,1350,4200),(22,38,240,1200,5600),(33,5,41,750,14000),
                         (35,12,40,1800,7300),(41,2,90,1200,6900),(41,31,180,170,520),
                         (42,28,90,1400,5100),(42,62,700,1500,6700),(60,32,370,1530,7100),
                         (65,29,320,540,3050),(75,0,410,270,9000),(85,44,67,60,12000),
                         (85,56,90,270,4600),(86,0,60,70,7000)]:
        i=pos(n,f)
        levels=[format_num(lev(v.filt(x[i:i+ms*48],[lo,hi]))) for x in parts]
        line(f'| {n} · {f} | {ms} | {lo}–{hi} | '+' | '.join(levels)+' |')
    line('\n上述结果来自测量。尚待带画面戴耳机复听鸭子的轻响、雨里的近滴、体育场人群与冲线、现场说话和两声嗅。')
    (work/'REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf8')
