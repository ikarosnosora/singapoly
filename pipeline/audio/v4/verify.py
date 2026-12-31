"""Measure the delivered, unscaled, integer sum. The v3 meter is read-only."""
from session import np, sf, v, db, amp, R, N, F, P, START, END, pos, STEMS, recording
from measure import ffmeter, write, printed_offset, thirds, corr, lev, scan
from beds import source, draw
import picture

def level(x):
    return round(v.loud(x),2) if np.any(x) else None

def jump(x,i):
    d=abs(np.diff(x[i-241:i+241],axis=0)).max(axis=1)
    return float(d[240]/max(d[:240].max(),d[241:].max(),1.e-10))

def check_loop(work,tracks,cues,gain_db):
    # Rejoin the actual PCM first. Compare with a single uncut decode,
    # applying the field trim and constant master gain before quantization.
    n=round(.2*R)
    joined={key:np.concatenate([x[-n:],x[:n]]) for key,x in tracks.items()}
    c,=[c for c in cues if c.key=='breakfast']
    assert c.i<=N-n and c.i+c.n>=N+n
    reference=v.bus(c.n)
    v.sumat(reference,0,source(c),amp(c.gain)*1.1,c.pan)
    reference*=np.float32(amp(gain_db))
    uncut=reference[N-c.i-n:N-c.i+n]
    assert np.array_equal(np.rint(uncut*8388608),joined['field']*8388608)
    assert not np.any(tracks['field'][pos('88-towel'):c.i])
    assert not np.any(joined['music']) and np.any(joined['sfx'][n:])
    rows=[]
    for key,x in joined.items():
        ratio=jump(x,n)
        step=float(db(abs(x[n]-x[n-1]).max()))
        tp=float(db(v.peak(x,8)))
        left,right=lev(x[n-2400:n]),lev(x[n:n+2400])
        rows.append([key,*[round(a,4) for a in (lev(x[:n]),lev(x[n:]),left,right,step,ratio,tp)]])
        assert ratio<1.6 and tp<=-1.05
        if key in ('mix','field'):
            assert min(left,right)>-60 and abs(left-right)<3
    write(work,'loop.csv','track last200_rms first200_rms last50_rms first50_rms step_dbfs step_ratio true_peak8_dbtp',rows)
    print('Loop ±200 ms, field 0 LSB',rows[-1],flush=True)
    return rows[-1]

def check_picture(tracks,cues,album):
    # Independent from the beat-to-sample conversion in the cue reader.
    # Contacts for J are still supplied independently of hits.json.
    contacts={'J':{'cavity':8.55,'drop.0':15,'drop.1':17.4,'drop.2':19.8,
                   'drift':36,'lid':97,'v0935':107,'reseat':108}}
    for section,keys in contacts.items():
        for key,frame in keys.items():
            c,=[c for c in cues if c.section==section and c.key==key]
            assert c.i==pos(section)+round(frame*R/30),c
    for k,frame in [('incoming',73),('gate.open',176),('gate.shut',281),('slidebox',220)]:
        c,=[c for c in cues if c.section=='G' and c.key==k]
        assert c.i+c.n==pos('G')+frame*F,c
    for k,frame in [('jet',50),('turn',73),('facade',69),('watergate',139)]:
        c,=[c for c in cues if c.section=='H' and c.key==k]
        assert abs(c.i+c.n-pos('H')-frame*2*F)<12,c
    assert not any(c.key=='subtitle' for c in cues if c.section=='A2')
    assert not np.any(tracks['music'][pos('88-towel'):])
    assert not np.any(tracks['music'][pos('F',31):pos('H',1.286)])
    assert not np.any(tracks['music'][pos('H',5.214):pos('H',5.786)])
    assert not np.any(tracks['mix'][pos('G')+382*F:pos('H')])
    assert -60<lev(tracks['mix'][pos('G')+78*F:pos('G')+103*F])<-36
    assert not np.any(tracks['music'][pos('A3',13):pos('C')])
    assert not any(c.section=='H' and c.lane=='card' for c in cues)
    up,down=[c for c in cues if c.section=='I' and c.lane=='card']
    assert (up.key,down.key)==('up.album','down.album')
    assert up.i==album.start and down.i==album.cue.i+album.cue.n
    photos=np.array_split(tracks['music'][album.cue.i:down.i],album.count)
    assert all(np.any(x) for x in photos)
    x=tracks['album']
    assert not np.any(x[:up.i]) and not np.any(x[down.i+2*P:])
    if not album.files:assert not np.any(x)
    digits,=[c for c in cues if c.key=='digits']
    gold,=[c for c in cues if c.key=='gold']
    assert digits.i+digits.n==gold.i
    assert lev(tracks['sfx'][gold.i:gold.i+2880])>lev(tracks['sfx'][digits.i:gold.i])+6
    steps=[c for c in cues if c.section=='F' and c.lane=='run']
    assert [c.beat for c in steps]==[*range(5,9),*np.arange(8.5,21.5,.5),22,22.5,*np.arange(24.5,31,.5)]
    assert all(c.pan*(-1)**i<0 for i,c in enumerate(steps))
    assert [c.beat for c in steps if c.key in ('v0905','v0906','v0907')]==[30,30.5]
    left,right=tracks['mix'][pos('F',48.1):pos('F',48.2)].T
    assert lev(right)>lev(left)+3
    def balance(b):
        l,r=tracks['mix'][pos('F',b):pos('F',b+.12)].T
        return lev(r)-lev(l)
    assert abs(balance(48.88)-balance(49))<2
    def rms(section,frame,duration,stem='mix'):
        i=pos(section)+round(frame*R/30)
        return lev(tracks[stem][i:i+round(duration*R/30)])
    shoe,tyre=[rms('A3',i,1.8,'sfx') for i in (68,73)]
    plop,lap=[rms('J',i,d) for i,d in [(8.55,3.45),(36,9)]]
    assert tyre<shoe-6 and -75<lap<plop-12
    assert not np.any(tracks['mix'][pos('J',1.5):pos('J',2.5)])
    freeze=pos('88-towel')+85*2*F
    assert not np.any(tracks['mix'][freeze:freeze+R])
    for sec,a,b in [('D',10,10.5),('E',3.05,3.6),('88-towel',138/14,143/14)]:
        assert not np.any(tracks['mix'][pos(sec,a):pos(sec,b)])
    for k,frame in [('stretch',137),('snap',146),('toss',167)]:
        c,=[c for c in cues if c.section=='88-towel' and c.key==k]
        assert c.i+c.n==pos('88-towel')+2*frame*F,c
    assert not np.any(tracks['music'][pos('I',3.429):pos('I',6.5)])
    assert rms('88-towel',117,1)>rms('88-towel',68,4)
    return shoe,tyre,plop,lap

def check_contrasts(tracks,table):
    lu={row[0]:row[-1] for row in table}
    gap=lu['F']-lu['C']
    assert abs(gap-4)<.5, gap
    def section(s,a,b,key='mix'):
        return tracks[key][pos(s,a):pos(s,b)]
    # In the phone mix there must be air in the jump even when music stops.
    air=section('F',31,45.3).mean(axis=1)
    window=round(.08*R)
    floor=min(lev(air[i:i+window]) for i in range(0,len(air)-window,window//4))
    assert floor>-50, floor
    bass=[lev(v.filt(section('E',a,a+.39),[48,190])) for a in (4,10.5)]
    assert bass[0]>bass[1]+9, bass
    # Compare the impact with every 182 ms window of the whole mix.
    n=round(.182*R)
    lo=v.filt(tracks['mix'],[48,190])
    energy=np.r_[0,np.cumsum(np.mean(lo**2,axis=1))]
    del lo
    moving=energy[n:]-energy[:-n]
    peak=int(moving.argmax())
    assert abs(peak-pos('E',4))<F,peak
    outside=max(moving[:pos('E',4)-n].max(),moving[pos('E',4)+n:].max())
    margin=10*np.log10(moving[peak]/outside)
    # Check both the vertical arc and the direction of travel. Stereo
    # balance in the spray band is easier to verify without the score.
    arc=[lev(section('H',a,b)) for a,b in [(1.286,1.786),(5.214,5.786),(8,8.5)]]
    assert arc[1]+10<min(arc[0],arc[2]), arc
    low=[lev(v.filt(section('H',a,b),[48,174],order=3)) for a,b in [(.876,1.286),(1.286,1.696)]]
    assert low[0]-low[1]>8,low
    turn=[]
    for a,b in [(3.8,4.18),(4.74,5.11)]:
        left,right=section('H',a,b).T
        turn.append(lev(right)-lev(left))
    assert turn[0]<-4 and turn[1]>4,turn
    assert lev(section('H',5.38,5.59))>max(lev(section('H',5.225,5.34)),lev(section('H',5.72,5.78)))+15
    pan=[]
    for a,b in [(.5,1.32),(2.47,3.21)]:
        left,right=v.filt(section('I',a,b,'sfx'),[700,5000]).T
        pan.append(lev(right)-lev(left))
    assert pan[0]<-3 and pan[1]>3, pan
    glass=[lev(section('I',a,b)) for a,b in [(3.25,3.425),(3.429,3.604)]]
    assert glass[1]<glass[0]-12,glass
    rain=[lev(section('D',a,b,'field')) for a,b in [(13.9,14.3),(15.35,17.5),(20.8,22)]]
    assert max(rain[0],rain[2])+6<rain[1],rain
    return [f'按段响度 C 比 F 低 {gap:.2f} LU。E 骰子落定、能量胶前 182 ms 的 48–190 Hz RMS {bass[0]:.1f} / {bass[1]:.1f} dBFS。',
            f'全片 48–190 Hz 最重的 182 ms 在 E 骰子落定，窗口始于落点后 {(peak-pos("E",4))*1000/R:.1f} ms，强于其余不重叠窗口 {margin:.1f} dB。',
            f'F 第 5–30.5 拍左右脚交替 45 步，最后两步在蓝毡。31 触绸带，31.1 断开，32 双脚着地。第 31–45.3 拍单声道最弱 80 ms 窗为 {floor:.1f} dBFS（每 20 ms 检测）。',
            f'D 雨初起、盛时、尾声现场轨 RMS {rain[0]:.1f} / {rain[1]:.1f} / {rain[2]:.1f} dBFS。I 第 3.429 拍穿过玻璃前后总混 RMS {glass[0]:.1f} / {glass[1]:.1f} dBFS。',
            f'H 出狮口时 48–174 Hz 下降 {low[0]-low[1]:.1f} dB。转身先左强 {-turn[0]:.1f} dB，再右强 {turn[1]:.1f} dB。',
            f'H 喷出、弧顶、下坠末段 RMS {arc[0]:.1f} / {arc[1]:.1f} / {arc[2]:.1f} dBFS。I 瀑布拟音 700 Hz–5 kHz 先左强 {-pan[0]:.1f} dB，再右强 {pan[1]:.1f} dB。']

def target_checks(work,tracks,marks,stems):
    rows=[]
    for c,t,probe in marks:
        i=c.i+t
        lag,corr=printed_offset(tracks['sfx'],i,probe)
        env=np.abs(probe).max(axis=1)
        attack=int(np.argmax(env>=env.max()*.1))
        error=(lag+attack)/F
        def presence(x):
            return round(lev(v.filt(x[i:i+2880],[1100,6600])),2)
        rows.append([c.section,round(c.beat+t/P,6),c.key,i,round(i/F,4),lag,round(corr,4),
                     round(error,4),*[presence(tracks[k]) for k in stems]])
    write(work,'sync.csv','section beat key sample frame lag_samples corr attack_frames '+' '.join(k+'_mid' for k in stems),rows)
    worst=max(abs(x[7]) for x in rows)
    issues=[x for x in rows if abs(x[7])>1 or abs(x[5])>50]
    print('Attacks',len(rows),'worst',worst,'issues',issues,flush=True)
    assert not issues
    return len(rows),worst

def check(work,cues,marks,stats,album):
    print('PCM readback',flush=True)
    tracks={}
    total=v.bus(N).astype('i')
    stems=(*STEMS,'album')
    for name in stems:
        path=work/(name+'.wav')
        info=sf.info(path)
        assert (info.frames,info.channels,info.samplerate,info.subtype)==(N,2,R,'PCM_24')
        z=sf.read(path,dtype='float32')[0]
        assert np.isfinite(z).all()
        total+=(z*8388608).astype('i')
        tracks[name]=z
    assert abs(total).max()<8388608
    sf.write(work/'mix.wav',total<<8,R,subtype='PCM_24')
    mix=sf.read(work/'mix.wav',dtype='float32')[0]
    assert np.array_equal(total,(mix*8388608).astype('i'))
    del total
    tracks['mix']=mix
    lock,=[c for c in cues if c.lane=='lock']
    end=draw(cues)
    voice=recording(lock)
    for k in ('mix','field'):
        assert np.array_equal(tracks[k][lock.i:end],voice[:end-lock.i])
    for k in ('music','sfx'): assert not np.any(tracks[k][lock.i:end])
    j=pos('F',39.85)
    vowel=np.corrcoef(mix[end:j].ravel(),voice[end-lock.i:j-lock.i].ravel())[0,1]
    assert vowel>.95,vowel
    for c in cues:
        if c.lane=='rest':
            for name,x in tracks.items():
                if c.key in ('all',name): assert not np.any(x[c.i:c.i+c.n]),(c,name)
    loop=check_loop(work,tracks,cues,stats[0])
    shoe,tyre,plop,lap=check_picture(tracks,cues,album)
    # Pad with real neighbours so even the very first and last samples
    # are included in the isolated-spike check. Use only current cut times.
    _,spikes=scan(np.concatenate((mix[-32:],mix,mix[:32])))
    cuts=[pos(s) for s in list(START)[1:]]+[lock.i,end,lock.i+lock.n]
    jumps=[jump(mix,i) for i in cuts]+[loop[6]]
    for x in tracks.values(): assert max(jump(x,i) for i in cuts)<1.6
    print('Spikes',spikes,'worst cut',max(jumps),flush=True)
    assert spikes==0 and max(jumps)<1.6
    attack_count,top=picture.table(work,tracks,marks,cues,album)
    n,worst=target_checks(work,tracks,marks,stems)
    levels=[]
    spec=[]
    for name,x in tracks.items():
        lu=level(x)
        peak=float(db(v.peak(x)))
        levels.append((name,lu,round(peak,2),round(corr(x),3)))
        centres,band=thirds(x)
        spec.append(np.round(10*np.log10(np.maximum(band.mean(axis=0),1e-20)),2))
        print(levels[-1],flush=True)
        assert peak<=-1.05
    write(work,'spectrum.csv','Hz '+' '.join(tracks),zip(np.round(centres,1),*spec))
    table=[]
    for sec,at in START.items():
        j,k=at*P,END[sec]*P
        table.append([sec,at,END[sec],*[level(x[j:k]) for x in tracks.values()]])
    write(work,'sections.csv','take in_beat out_beat '+' '.join(tracks),table)
    contrasts=check_contrasts(tracks,table)
    pcm,curve=ffmeter(work/'mix.wav')
    write(work,'loudness.csv','end_s momentary short integrated',curve)
    peak8=float(db(v.peak(mix,8)))
    mono=v.loud(mix.mean(axis=1))+3.0103-v.loud(mix)
    print('Sum ×8',peak8,'mono',mono,'EBU',pcm,flush=True)
    assert abs(v.loud(mix)+14)<.05 and peak8<=-1.05 and mono>-.9
    assert abs(pcm[0]+14)<=.1 and pcm[-1]<=-1.1
    mode='实况原声已分轨' if np.any(tracks['album']) else ('照片无可用原声，第四轨静音' if album.files else '占位图，第四轨静音')
    report=['# SINGAPOLY · 长镜头版 v4','',
            f'共 {len(stems)} 条 WAV，从第 0 帧并放，原电平，不再叠加视频内声音。48 kHz，立体声，24 bit PCM。',
            f'每声道 {N:,} 样本，共 {N//F} 帧，{N/R:.3f} s，各轨按整数直接相加，回读差 0 LSB。','',
            '| 轨道 | LUFS-I | 真峰值 dBTP ×4 | 左右相关 |','|---|---:|---:|---:|',
            *[f'| {name} | {lu:.2f} | {tp:.2f} | {cc:.3f} |' if lu is not None else f'| {name} | 静音 | — | — |' for name,lu,tp,cc in levels],
            '',f'总混 ×8 真峰值 {peak8:.2f} dBTP，EBU R128 独立回读 {pcm[0]:.1f} LUFS、{pcm[-1]:.1f} dBTP、LRA {pcm[1]:.1f} LU。折成单声道 {mono:+.2f} LU。',
            f'共用增益 {stats[0]:+.2f} dB，最大限幅 {stats[1]:.2f} dB，限幅占时 {stats[2]:.2f}%。',
            f'镜 66 从 {lock.i/R:.3f} 秒至 {end/R:.3f} 秒，{end-lock.i:,} 个立体声采样和 rec-15 原声经对白均衡、调平后逐点相等。此处音乐、拟音为零。抽卡后尾字仍原速继续，39.4–39.85 拍总混与对白相关系数 {vowel:.3f}。',
            f'全片孤立尖峰 {spikes} 个。含循环点、段间与同期接缝的总混采样跳变最大为相邻 5 ms 的 {max(jumps):.3f} 倍。',
            f'[循环实测](loop.csv) 将最后和最前各 200 ms 直接相接。现场轨与 rec-02 一次连续处理后的 19,200 个立体声采样逐点相符，差 0 LSB。',
            f'循环点总混单步 {loop[5]:.2f} dBFS，邻域比 {loop[6]:.3f}，前后各 50 ms RMS {loop[3]:.2f} / {loop[4]:.2f} dBFS，整段 400 ms ×8 真峰值 {loop[7]:.2f} dBTP。',
            f'A3 鞋底和轮胎触地后各 60 ms 的拟音 RMS {shoe:.1f} / {tyre:.1f} dBFS。J 入水、鸭子初入画的总混 RMS {plop:.1f} / {lap:.1f} dBFS。站台屏亮提示后 1 秒、J 第 21–35 帧静音。',
            *contrasts,
            f'I 相册从 {album.cue.i/R:.3f} 秒起站定 {album.cue.length:g} 拍。共 {album.count} 张，每张 {album.cue.length/album.count:.3f} 拍。{mode}。',
            f'[画面逐项核对](hits.csv) 按 hits.json 及附加落点回读。{attack_count} 个起音，最大误差 {abs(top[0][8]):.3f} ms。静场、删去的声音和连续声中的亮暗变化分开标记。',
            '误差最大的五个起音依次为'+'，'.join(f'{r[0]} 第 {r[1]:g} 拍 {r[3]} {r[8]:+.3f} ms' for r in top)+'。',
            f'[起音表](sync.csv) 以 cue 的动作时刻为准，{n} 个触点互相关检查，含起音延迟最大误差 {worst:.3f} 帧。末 {len(stems)} 列是触点后 60 ms 在 1.1–6.6 kHz 的 RMS dBFS。',
            '该检查核对排声和落盘波形，样片核对范围见[制作记录](../../../audio/v4/README.md)。','',
            '[按段响度](sections.csv) · [100 ms 响度曲线](loudness.csv) · [三分之一倍频程](spectrum.csv) · [段内拍数编辑表](../../../audio/v4/cues.csv)']
    (work/'REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf8')
