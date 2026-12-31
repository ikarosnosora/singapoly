"""Audit four integer stems and the sum which will be heard at unity gain."""
from dataclasses import replace
import csv
from mixclock import (at, BASE, OUT, START, LENGTHS, SHIFT, P, F, R, N, NAMES, np, sf,
                      read_pcm, v, db, sec, write, SCALE, level, stereo)
from measure import ffmeter, printed_offset, scan
from session import read
import foley
import extras

# Independent pre-H edit list. Include the old tuck's filter release.
WINDOWS={'music':[(6.20,8.)],
         'sfx':[(6.20,8.),(19.83333333,19.98),(49.896,50.20),(56.8,57.25)],
         'field':[(37.66,39.76)],'album':[]}


def compare(work):
    mix=np.zeros((N,2),'i')
    null=[]
    unchanged=[]
    for k in NAMES:
        path=work/(k+'.wav')
        info=sf.info(path)
        assert (info.frames,info.channels,info.samplerate,info.subtype)==(N,2,R,'PCM_24')
        new=sf.read(path,dtype='int32')[0]>>8
        old=sf.read(BASE/path.name,dtype='int32')[0]>>8
        mix+=new
        a,b=at('H'),at('88-towel')
        diff=new[:a]-old[:a]
        for left,right in WINDOWS[k]+extras.windows(k):
            diff[sec(left):sec(right)]=0
        tail=new[b:]-old[b-SHIFT:]
        null.append([k,abs(diff).max(),abs(tail).max(),abs(new[:9600]-old[:9600]).max()])
        assert max(null[-1][1:])==0, null[-1]
        # The last wet bead can ring for 96 frames from I frame 7.
        # No album or later action may be touched by the new master.
        ref=sf.read(OUT/'before-1155'/path.name,dtype='int32')[0]>>8
        end=at('I')+103*F if k=='sfx' else at('I',3.43)
        delta=abs(new-ref)
        if k=='album':
            assert not np.any(delta)
        else:
            assert np.any(delta[a:end])
        unchanged.append([k,a,end,delta[:a].max(),delta[end:].max(),
                          np.count_nonzero(np.any(delta,axis=1))])
        assert max(unchanged[-1][3:5])==0,unchanged[-1]
    assert abs(mix).max()<SCALE
    write(work,'null.csv','stem unchanged_before_H_lsb last_20_beats_lsb loop_first_200ms_lsb',null)
    write(work,'ride-null.csv','stem start_sample end_exclusive before_lsb after_lsb changed_stereo_samples',unchanged)
    sf.write(work/'mix.wav',mix<<8,R,subtype='PCM_24')
    assert np.array_equal(mix,sf.read(work/'mix.wav',dtype='int32')[0]>>8)
    return mix.astype('f')/SCALE


def verify_cues(work):
    fx=read_pcm(work,'sfx')
    c=replace(next(c for c in read() if c.key=='tuck'),beat=18.92)
    old=read_pcm(BASE,'sfx')
    # First wet edge above -60 dBFS and strongest changed sample. The
    # combined sfx track already contained water and starts much earlier.
    contacts_read=[]
    for label,a,b in [('拍镜',6.2,6.28),('黄鞋',19.83333333,19.98),
                      ('蓝胶',56.8,57.10),('大泡',57.10,57.15)]:
        i,j=sec(a),sec(b)
        change=abs(fx[i:j]-old[i:j]).max(axis=1)
        start=(i+np.flatnonzero(change>.001)[0])/R
        peak=(i+np.argmax(change))/R
        contacts_read.append([label,round(i/R,6),b,round(start,6),round(peak,6),
                              round(level(old[i:j]),2),round(level(fx[i:j]),2)])
    assert contacts_read[0][3]<6.217 and contacts_read[0][4]<6.28
    assert contacts_read[1][3]<19.85 and 57.105<contacts_read[-1][4]<57.15
    write(work,'contacts.csv','cue in_s out_s first_change_above_minus60_s peak_change_s v5_sfx_rms v6_sfx_rms',contacts_read)
    times=[]
    for version,x,b in [('v5',old,19.02),('v6',fx,18.92)]:
        z=stereo(foley.custom(c)[:5*F],c.pan)
        i=at('D',b)
        lag,r=printed_offset(x,i,z)
        lead=np.argmax(abs(z).max(axis=1)>=.1*abs(z).max())
        assert lag==0 and r>.14
        times.append([version,i,lag,lead,i+lag+lead,round((i+lag+lead)/R,8),round(r,5)])
    assert times[0][4]-times[1][4]==2240
    write(work,'tuck.csv','version start_sample lag_samples attack_delay_samples measured_sample seconds correlation',times)
    album=read_pcm(work,'album')
    assert not np.any(album[:at('I',5.5)]) and not np.any(album[at('I',34.5):])
    with (work/'photos.csv').open() as f:
        photos=list(csv.DictReader(f))
    assert len(photos)==7 and photos[-1]['audio_file']=='rec-17.mov'
    for row in photos:
        i,j=[sec(float(row[key])) for key in ('film_in_s','film_out_s')]
        assert np.any(album[i:j]) and -55<level(album[i:j])<-24
    music=read_pcm(work,'music')
    assert not np.any(music[at('88-towel'):])
    assert level(music[at('H',7.25):at('H',9.5)])>-40
    section=slice(at('I',6.5),at('I',34.5))
    balance=level(music[section])-level(album[section])
    assert 10<balance<26
    return times,balance,contacts_read


def ride_sync(work,events):
    # Independent picture references. Check whole contact intervals,
    # including the two frames on which the actual GL2 plates start.
    cut={title:(i,j) for i,j,_,_,_,title,_ in events}
    for title,s,a,b in [('狮口向外甩水','H',36/28,114/28),
                        ('狮口破水','H',1.30,1.95),
                        ('狮口向外甩水 · 拍水','H',1.36,1.43),
                        ('倾转','H',3.2,6.7),('俯冲加速','H',9.8,11.08),
                        ('穿水环','H',12.75,13.068),
                        ('樟宜瀑布','I',.07,3.43),
                        ('瀑布从上淌下','I',7/28,103/28),
                        ('瀑布从上淌下 · 拍水','I',.26,.31)]:
        assert cut[title]==(at(s,a),at(s,b)),(title,cut[title])
    for j,beat in enumerate([7.2,8.08,9.],1):
        assert cut['悬滴 '+str(j)][0]==at('H',beat)
    # Read the printed sfx back independently of its automation. Slide a
    # 10 ms stereo energy window by one sample throughout each gesture.
    rows=[]
    with sf.SoundFile(work/'sfx.wav') as f:
        for name,s,target,a,b in [('喷雾','H',1.395,1.30,1.95),('倾转','H',4.6,3.2,6.7),
                                  ('俯冲','H',11.08,9.8,11.74),('瀑布','I',.26,.20,.36),
                                  ('低掠','I',1.45,1.35,1.77)]:
            i,j=at(s,a),at(s,b)
            f.seek(i)
            x=f.read(j-i,dtype='float64')
            sums=np.r_[0,np.cumsum(np.mean(x*x,axis=1))]
            w=sec(.010)
            p=i+int(np.argmax(sums[w:]-sums[:-w]))+w//2
            error=(p-at(s,target))/F
            rows.append([name,s,target,round(at(s,target)/R,6),round((p-at(s))/P,5),
                         round(p/R,6),round(error,3)])
            print('Peak',rows[-1],flush=True)
            assert abs(error)<=1,rows[-1]
    write(work,'ride-sync.csv','cue take camera_beat camera_s peak_beat peak_s offset_frames',rows)
    return rows


def one_ms(x):
    floors=[]
    for ch in (*x.T,x.mean(axis=1)):
        p=v.nd.uniform_filter1d(ch.astype('d')**2,48,mode='wrap')
        floors.append(db(np.sqrt(max(0.,p.min()))))
    assert min(floors)>-90, floors
    return min(floors)


def check(work,events,trim):
    peaks=ride_sync(work,events)
    mix=compare(work)
    times,balance,contacts_read=verify_cues(work)
    zeros=np.count_nonzero(~np.any(mix,axis=1))
    floor=one_ms(mix)
    loop=np.concatenate((mix[-9600:],mix[:9600]))
    seam=db(abs(loop[9600]-loop[9599]).max())
    _,spikes=scan(np.concatenate((mix[-32:],mix,mix[:32])))
    assert spikes==0 and zeros==0
    print('Silent samples / isolated spikes / 1ms floor / seam',zeros,spikes,floor,seam,flush=True)
    lu=v.loud(mix)
    tp=float(db(v.peak(mix,8)))
    meter,series=ffmeter(work/'mix.wav')
    write(work,'loudness.csv','end_s momentary short integrated',series)
    print('LUFS-I / dBTP x8 / EBU R128',lu,tp,meter,flush=True)
    assert abs(lu+14)<.05 and abs(meter[0]+14)<=.1 and tp < -1.5 and meter[-1]<-1.5
    readout=[]
    for i,j,s,b,k,title,detail in sorted(events):
        readout.append([s,b,k,title,i,j,round(i/R,6),round(j/R,6),round(level(mix[i:j]),2),detail])
    write(work,'cues.csv','take beat stem cue in_sample end_exclusive start_s end_s mix_rms_dbfs detail',readout)
    takes=[[k,LENGTHS[k],i//F,round(i/R,6),round((i+LENGTHS[k]*P)/R,6)] for k,i in START.items()]
    write(work,'takes.csv','take beats frame start_s end_s',takes)
    motion=[]
    for name,a,b in [('出狮口',1.30,1.95),('转身',3.2,6.7),('弧顶',7.2,9.0),
                     ('下坠',9.8,12),('花口',12.75,14.07),('大厅',14.07,17.43),('出玻璃',17.43,18.5)]:
        i,j=at('H',a),at('H',b)
        motion.append([name,round(i/R,6),round(j/R,6),round(level(mix[i:j]),2)])
    assert motion[2][3]+9<min(motion[1][3],motion[3][3])
    write(work,'ride.csv','location in_s out_s rms_dbfs',motion)
    report(work,readout,lu,tp,meter,floor,seam,trim,times,balance,motion,contacts_read,peaks)


def report(work,rows,lu,tp,meter,floor,seam,trim,times,balance,motion,contacts_read,peaks):
    cues=[f'| {a:.4f}–{b:.4f} | {s} {beat:g} | {k} | {title} | {detail} |'
          for s,beat,k,title,i,j,a,b,rms,detail in rows]
    lines=[
        '# SINGAPOLY · 竖屏声音 v6','',
        'music.wav、sfx.wav、field.wav、album.wav 从第 0 帧以 0 dB 并放，视频原声静音。48 kHz 双声道 24 位 PCM，每声道 5,779,200 样本，258 拍，7,224 帧，120.400 秒。','',
        f'- 四轨整数和回读差 0 LSB。总混 {lu:.3f} LUFS-I，×8 真峰值 {tp:.3f} dBTP。FFmpeg EBU R128 回读 {meter[0]:.1f} LUFS、{meter[2]:.1f} dBTP，LRA {meter[1]:.1f} LU。',
        f'- 双声道同时为零的采样点 0 个，孤立尖峰 0 个。按 1 个样本滑动，左右和单声道最低 1 ms RMS {floor:.2f} dBFS。',
        f'- H 之前各处编辑区间外与 v5 相减为零。最后两段后移 268,800 个采样点，四轨逐样本不变。循环点前后各 200 ms 与原版相减差 0 LSB，接点单步 {seam:.2f} dBFS。',
        f'- [飞行](ride.csv) 取逐帧相机曲线，弧顶 {motion[2][3]:.1f} dBFS，下坠 {motion[3][3]:.1f} dBFS，世界时钟最低 0.24 倍。降 B 延音在 H 9.8 拍开始释放，低音乐器落在 10.5 拍，簧片在 11.08 拍跟上俯冲。',
        f'- 以 [原四轨](before-1155/) 为准，只在飞行段补偿 {trim:+.3f} dB。[逐样本相减](ride-null.csv) 确认 86.333333 秒前及 94.583333 秒后四轨均相同，整个相册轨差 0 LSB。音乐和环境至 94.467333 秒，音效保留最后一颗玻璃余滴。',
        f'- [近景动作](contacts.csv) 按音效轨与 v5 的差值测量。小鸭拍镜首次超过 −60 dBFS 在 {contacts_read[0][3]:.6f} 秒，最强变化在 {contacts_read[0][4]:.6f} 秒。鞋子弹起在 {contacts_read[1][3]:.6f} 秒，大气泡掠镜的峰值在 {contacts_read[3][4]:.6f} 秒。',
        f'- [猫缩身](tuck.csv) 开始于 49.896000 秒。取源声前 83 ms 的 10% 峰值为听感起点，互相关回读 {times[0][5]:.6f} → {times[1][5]:.6f} 秒，提前 2,240 样本。',
        f'- [七张照片](photos.csv) 的显示时间取自 timing(7)。相册站定 95.900000–108.966667 秒。前六张各 1.742222 秒，最后一张 2.613333 秒。原声按中帧及交叠放置，最后一张用 rec-17 的体育馆声。放映期间相册轨 RMS 低于吉他 {balance:.1f} dB。',
        '- 泳池、撞带与 Stadium 关门声保持 v5。孔雀卡保留原片室外声。黄鞋起跳和落地保留，原版没有独立镜子拟音。','',
        '## 飞行对位','',
        '狮口沾水从 H 第 8 帧移至第 36 帧，瀑布从 I 第 6 帧移至第 7 帧。这里均从段首第 0 帧开始计数，每秒 60 帧。穿过外部水幕后，镜头上的水仍继续流走。','',
        '[逐样本滑动 10 ms 窗口](ride-sync.csv)，从最终音效轨读取每个动作内能量最高的窗口中心。喷雾以 H 1.36–1.43 拍的中点为准。','',
        '| 动作 | 目标拍 | 画面秒 | 实测秒 | 偏差帧 |','|---|---|---|---|---|',
        *[f'| {name} | {s} {target:g} | {t:.6f} | {p:.6f} | {error:+.3f} |'
          for name,s,target,t,beat,p,error in peaks],'',
        '后续清单另含城中远车与列车、夜间喷泉、鸽群、骰子下的沙粒和终点带微动。','',
        '## 主要动作及声音','',
        '秒数从全片零点计，结束时刻不含在区间内。下表给出重排和新增声音及部分保留动作。','',
        '| 全片秒 | 段及拍 | 轨道 | 动作 | 内容 |','|---|---|---|---|---|',*cues,'',
        '[精确采样位置](cues.csv) · [各段起点](takes.csv) · [逐轨相减](null.csv) · [响度曲线](loudness.csv) · [制作与待定项](../../../audio/v6/README.md)']
    (work/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
