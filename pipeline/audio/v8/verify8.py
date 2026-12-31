"""Read back all four PCM tracks and verify the two-beat edit before publishing."""
import csv
from garden import (SRC,WORK,CUT,BACK,MUSIC,END,SHIFT,R,NAMES,N,P,F,SCALE,
                    TAKES,at,sec,pcm,np,sf,v,level,db,write,spots)
from measure import ffmeter, scan

EXIT = CUT + SHIFT


def compare():
    total = np.zeros((END,2),dtype='int32')
    for name in NAMES:
        path = WORK/(name+'.wav')
        with sf.SoundFile(path) as dst, sf.SoundFile(SRC/path.name) as src:
            assert (dst.frames,dst.samplerate,dst.channels,dst.subtype)==(END,R,2,'PCM_24')
            assert (src.frames,src.samplerate,src.channels,src.subtype)==(N,R,2,'PCM_24')
            def check_block(i,n):
                z = dst.read(n,dtype='int32')>>8
                assert np.array_equal(z,src.read(n,dtype='int32')>>8), (name,i)
                total[i:i+n] += z
            for i in range(0,CUT,R):
                check_block(i,min(R,CUT-i))
            x = dst.read(SHIFT,dtype='int32')>>8
            assert x.any()==(name in ('sfx','field'))
            total[CUT:EXIT] += x
            for i in range(EXIT,END,R):
                check_block(i,min(R,END-i))
            assert src.tell()==N and dst.tell()==END
        print(name,'unchanged',CUT,END-EXIT,'insert',SHIFT,flush=True)
    assert abs(total).max()<SCALE and total.any(axis=1).all()
    sf.write(WORK/'mix.wav',total<<8,R,subtype='PCM_24')
    assert np.array_equal(total,sf.read(WORK/'mix.wav',dtype='int32')[0]>>8)
    for j in (CUT,EXIT):
        # Both new splices preserve even the local waveform on either side.
        z = sum(pcm(k,CUT-48,CUT+48,SRC) for k in NAMES)
        assert np.array_equal(z,total[j-48:j+48]/SCALE)
    a = sec(45)
    music = pcm('music',a,MUSIC+P,WORK)
    stop = a+np.flatnonzero(music[:CUT-a].any(axis=1))[-1]+1
    start = CUT+np.flatnonzero(music[CUT-a:].any(axis=1))[0]
    assert MUSIC<=start<MUSIC+F and stop<CUT
    return stop,start


def table(name):
    with (SRC/name).open(encoding='utf8',newline='') as f:
        head,*data = csv.reader(f)
    return head,data


def seconds(i):
    return round(i/R,6)


def tables(mix):
    takes,starts = [],{}
    i = 0
    for key,beats in TAKES.items():
        starts[key] = i
        j = i + beats*P
        takes.append([key,beats,i//F,seconds(i),seconds(j)])
        i = j
    assert i==END
    assert [starts[k]//F for k in ('D','E','F','G','H','I','88-towel','J')]==[
            2464,3080,3472,4844,5236,5628,6720,7056]
    write(WORK,'takes.csv','take beats frame start_s end_s',takes)
    header,old = table('cues.csv')
    cues = []
    def record(key,stem,title,a,b,note):
        assert 0<=a<b<=END
        cues.append([key,round((a-starts[key])/P,6),stem,title,a,b,
                     seconds(a),seconds(b),round(level(mix[a:b]),2),note])
    for row in old:
        a,b = map(int,row[4:6])
        assert b<=CUT or a>=CUT
        if a>=CUT:
            a,b = a+SHIFT,b+SHIFT
        note = row[9].replace('57.12 秒','58.053333 秒')
        record(row[0],row[2],row[3],a,b,note)
    def garden(stem,title,a,b,note):
        record('D',stem,title,a,b,note)
    garden('music','猫探头 · 延长休止',CUT,EXIT,'两拍，原乐队休止保持到 D 17 拍')
    garden('field','花园',CUT,EXIT,'rec-08 池塘虫声、rec-07 草边远景')
    garden('field','阳台雨渐密',sec(48.05),sec(48.95),'rec-06 同一场雨，接回原雨幕')
    garden('sfx','阳台卡起',BACK,BACK+P,'原卡片声，第 16.5 拍起')
    garden('music','乐队回拍',MUSIC,MUSIC+P,'原第 15 拍移至第 17 拍')
    head,contacts = table('contacts.csv')
    head[head.index('v7c_sfx_rms')] = 'v8_sfx_rms'
    for row in contacts:
        a,b = int(row[3]),sec(float(row[2]))
        assert b<=CUT or a>=CUT
        if a>=CUT:
            row[1:3] = [seconds(a+SHIFT),seconds(b+SHIFT)]
            row[3:6] = [int(s)+SHIFT for s in row[3:6]]
    _,events = spots()
    for title,a,x in events:
        b = a+len(x)
        assert CUT<=a<b<=EXIT
        garden('sfx',title,a,b,'近处落在叶面，后面混入细雨')
        y = abs(x).max(axis=1)
        attack = int(np.flatnonzero(y>.01*y.max())[0])
        z = pcm('sfx',a,b,WORK)
        # As in v7c the reference is v6. It has no audio during
        # this new bar, so the delta is simply the v8 effects track.
        contacts.append([title,seconds(a),seconds(b),a,a+attack,a+int(y.argmax()),
                         round(level(x),3),-240,round(level(z),3),round(level(z),3)])
    write(WORK,'contacts.csv',' '.join(head),sorted(contacts,key=lambda r:int(r[3])))
    write(WORK,'cues.csv',' '.join(header),sorted(cues,key=lambda r:r[4]))


def floor_ms(x):
    best = np.inf
    for i in range(0,len(x),R):
        q = np.mean(x[i:i+R+47].astype('d')**2,axis=1)
        if len(q)<48:
            continue
        a = np.cumsum(np.r_[0.,q])
        best = min(best,(a[48:]-a[:-48]).min()/48)
    return float(db(np.sqrt(best)))


def check():
    stop,start = compare()
    mix = pcm('mix',0,END,WORK)
    assert scan(np.concatenate((mix[-32:],mix,mix[:32])))[1]==0
    lo = floor_ms(mix)
    assert lo>-90,lo
    tables(mix)
    lu = v.loud(mix)
    tp = float(db(v.peak(mix,8)))
    print('LUFS-I, dBTP x8, floor',lu,tp,lo,flush=True)
    ff,_ = ffmeter(WORK/'mix.wav')
    print('EBU R128',ff,flush=True)
    assert abs(lu+14)<.08 and abs(ff[0]+14)<.11 and abs(tp+1.94)<.002
    field = pcm('field',CUT,sec(49.25),WORK)
    windows = [(47.96,48.05),(48.05,48.10),(48.3,48.4),(48.5,48.6),
               (48.65,48.75),(48.85,48.95),(48.95,49.05),(49.10,49.20)]
    levels = []
    for a,b in windows:
        i,j = sec(a),sec(b)
        levels.append(f'| {a:.3f}–{b:.3f} | {level(field[i-CUT:j-CUT]):.1f} | {level(mix[i:j]):.1f} |')
    report = [
        '# SINGAPOLY · 竖屏声音 v8','',
        '四轨从第 0 帧以 0 dB 相加，视频原声静音。48 kHz、双声道、24 位 PCM。每轨 5,824,000 个采样帧，260 拍，7,280 帧，121.333333 秒。','',
        '## 花园多留两拍','',
        f'- v7c 的音乐从 {stop/R:.6f} 秒起已休止。把休止延长两拍，不补音符，不给猫配声。阳台卡在 {BACK/R:.6f} 秒弹起，乐队仍晚半拍，在 D 第 17 拍回到原节奏。首个非零采样在 {start/R:.6f} 秒。',
        '- 鞋声尾部和已经露出的雨声一起退下。沿用池塘实录 rec-08 的虫声，衬一层 rec-07 的草边空气。48.050 秒第一滴轻碰叶片，随后散点变密，rec-06 同场阳台雨渐入。48.950 秒已是连续雨幕，保留原有的后续渐强。',
        '- D 从 20 拍延至 22 拍。E 从 51.333333 秒开始，之后所有动作顺移 56 帧。海湾、熟食中心和飞鸟保留 v7c 提升量。','',
        '| 全片秒 | 现场轨 RMS dBFS | 总混 RMS dBFS |','|---|---:|---:|',*levels,'',
        '## 成品回读','',
        f'- 总混 {lu:.3f} LUFS-I，8 倍过采样真峰值 {tp:.3f} dBTP。FFmpeg EBU R128 回读 {ff[0]:.1f} LUFS、{ff[2]:.1f} dBTP，LRA {ff[1]:.1f} LU。未做全片增益或重新限幅。',
        f'- 每轨只插入区间 [{CUT:,}, {EXIT:,})，即 47.800000–48.733333 秒。去掉这 44,800 个采样帧后，四轨与 v7c 各自全部 {N:,} 帧相减为 0 LSB。插入区间的 music、album 全零。弹卡前两帧、首尾循环皆原样保留。',
        f'- 四轨整数求和与回读误差 0 LSB。新接头两侧各 48 个采样与旧接点一致。含循环无孤立尖峰，双声道同时归零的采样帧数为 0。最低滑动 1 毫秒立体声 RMS 为 {lo:.1f} dBFS。','',
        '[分段表](takes.csv) · [动作时间表](cues.csv) · [接触点](contacts.csv)。接触点中保留 v6 拟音比较基准，同步移时。新增两拍的基准补零，表内以 −240 dBFS 标记。'
    ]
    (WORK/'REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf8')
