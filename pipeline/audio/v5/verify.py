"""Read delivered PCM, compare v4 and v5 in integer space, then audit the sum."""
import csv
from session import OUT, F, P, R, N, np, sf, v, db, pos
from reprint import BASE, NAMES, SCALE, take
from measure import write, ffmeter, printed_offset, scan
from timer import find_bell
import foley

# Independent allowed edit boundaries in seconds, inclusive of fades.
# One mask per stem. A moved effect cannot excuse edits in a different stem.
ALLOWED = {
    'music': [(49.499,49.670),(49.709,50.020),(50.059,50.230)],
    'sfx': [(49.513333333,50.400),(52.450,53.380),(77.56,79.68),
            (108.277,109.306),(113.700,114.360)],
    'field': [(25.164,25.208),(45.650,46.055),(46.876,47.282),(47.350,47.395),
              (51.746,52.160),(52.446,53.555),(53.997,54.364),(74.018,74.036),
              (79.320,79.410),(85.900,86.400),(88.701,89.105),(90.614,90.951),
              (105.298,105.571),(108.212,109.405),(109.958,110.285),(110.313,110.354),
              (111.228,111.383),(111.678,112.355)],
    'album': [],
}
REQUESTED = [(45.75,45.95),(46.95,47.20),(51.85,52.05),(52.50,53.40),
             (54.10,54.30),(86.15,86.30),(90.70,90.85),(105.35,105.45),
             (108.30,109.30),(110.05,110.20),(111.80,112.25)]
EXTRA = [(25.18,25.20),(47.365,47.375),(74.022,74.032),(79.36,79.39),
         (88.76,88.84),(88.98,89.04),(110.327,110.337),(111.31,111.35)]


def rms(x):
    return float(db(v.rms(x)))


def level(x):
    return '−∞' if x<=-220 else f'{x:.1f}'


def span(x,a,b):
    return x[round(a*R):round(b*R)]


def compare(work):
    sums = [np.zeros((N,2),dtype='i') for _ in range(2)]
    bounds, checks = [], []
    for k in NAMES:
        old,new = [(take(folder,k)*SCALE).astype('i') for folder in (BASE,work)]
        sums[0] += old
        sums[1] += new
        diff = new-old
        allowed = np.zeros(N,bool)
        for a,b in ALLOWED[k]:
            i,j = round(a*R),round(b*R)
            allowed[i:j] = True
            indices = np.flatnonzero(np.any(diff[i:j],axis=1))
            assert len(indices), (k,a,b)
            bounds.append([k,a,b,i+indices[0],i+indices[-1]+1,len(indices),
                           round(rms(diff[i:j]/SCALE),3)])
        diff[allowed] = 0
        largest = abs(diff).max()
        checks.append([k,N-allowed.sum(),np.count_nonzero(diff),largest])
        assert largest==0 and not allowed[:9600].any() and not allowed[-9600:].any()
    write(work,'edits.csv','stem allow_in_s allow_out_s first_changed_sample out_exclusive changed_pairs delta_rms_dBFS',bounds)
    write(work,'null.csv','stem outside_stereo_samples nonzero_outside max_abs_lsb',checks)
    for x in sums:
        assert abs(x).max()<SCALE
    sf.write(work/'mix.wav',sums[1]<<8,R,subtype='PCM_24')
    assert np.array_equal(sf.read(work/'mix.wav',dtype='int32')[0]>>8,sums[1])
    print('Null test',checks,flush=True)
    return [x.astype('f')/SCALE for x in sums]


def floor(x):
    # For each millisecond and 10 ms window use a hop of ONE sample,
    # including windows that cross the loop. Compute on both ears and mono.
    out = []
    for size in (48,480):
        for ch in (*x.T,x.mean(axis=1)):
            power = v.nd.uniform_filter1d(ch.astype('d')**2,size,mode='wrap')
            out.append(float(db(np.sqrt(max(0.,power.min())))))
    return out


def pauses(x,y,intervals):
    rows = []
    for a,b in intervals:
        def point(z):
            clip = span(z,a,b)
            power = np.mean(clip.astype('d')**2,axis=1)
            p = np.r_[0,np.cumsum(power)]
            quiet = np.sqrt(max(0.,(p[48:]-p[:-48]).min()/48))
            return rms(clip),float(db(quiet)),np.count_nonzero(~np.any(clip,axis=1))
        old,new = point(x),point(y)
        rows.append(f'| {a:.3f}–{b:.3f} | {level(old[0])} → {level(new[0])} | '
                    f'{level(old[1])} → {level(new[1])} | {old[2]} → {new[2]} |')
    return rows


def sync(work,old,new):
    with (OUT/'movie.csv').open() as f:
        meta = next(csv.DictReader(f))
    target = int(meta['picture_sample'])
    assert target == 4682*F
    rows = []
    for folder,cues in [(BASE,old),(work,new)]:
        fx = take(folder,'sfx')
        version = 'v4' if folder==BASE else 'v5'
        for c in cues:
            if c.key not in ('gold','digits','tuck','down.rain'):
                continue
            x = foley.card(c) if c.lane=='card' else foley.custom(c)
            for t in ([0,c.n] if c.lane=='card' else [0]):
                ref = v.pan(x[t:t+5*F],c.pan)
                lag,r = printed_offset(fx,c.i+t,ref)
                lead = int(np.flatnonzero(np.max(abs(ref),axis=1)>=.1*abs(ref).max())[0])
                at = c.i+t+lag+lead
                assert lag==0 and r>.1, (c,lag,r)
                if c.key=='gold':
                    onset,confidence = find_bell(span(fx,77.75,78.63),round(77.75*R),ref)
                    assert onset==at and confidence>.95
                    assert at==(int(meta['attack_sample']) if folder==BASE else target)
                rows.append([version,c.section,c.key,round(c.beat+t/P,9),c.i+t,lag,lead,at,
                             round(at/R,8),round(r,6),round(rms(ref)+db(10**(c.gain/20)),2)])
    write(work,'sync.csv','version take sound beat cue_sample lag_samples lead_samples attack_sample attack_s corr source_83ms_dbfs',rows)
    for key in ['down.rain','gold']:
        a,b = [[row[7] for row in rows if row[0]==version and row[2]==key] for version in ('v4','v5')]
        assert np.array_equal(np.subtract(a,b),[10080,10080] if key=='down.rain' else [13576])
    assert next(c.i+c.n for c in new if c.key=='digits')==target-8
    return rows


def check(work,old,new):
    before,after = compare(work)
    marks = sync(work,old,new)
    print('Attacks',marks,flush=True)
    silent = [np.count_nonzero(~np.any(z,axis=1)) for z in (before,after)]
    mins = floor(after)
    assert silent[1]==0 and min(mins)>-90, (silent,mins)
    _,spikes = scan(np.concatenate([after[-32:],after,after[:32]]))
    assert spikes==0
    joined = np.concatenate([after[-9600:],after[:9600]])
    step = db(abs(joined[9600]-joined[9599]).max())
    assert np.array_equal(joined,np.concatenate([before[-9600:],before[:9600]]))
    seam = db(v.peak(joined,8))
    print('1/10 ms floors',mins,'silent',silent,'loop',step,seam,flush=True)
    loud = [v.loud(z) for z in (before,after)]
    peak = [float(db(v.peak(z,8))) for z in (before,after)]
    ebu,curve = ffmeter(work/'mix.wav')
    write(work,'loudness.csv','end_s momentary short integrated',curve)
    print('LUFS',loud,'peak x8',peak,'EBU',ebu,flush=True)
    assert abs(loud[1]+14)<.05 and peak[1]<=-2 and ebu[2]<=-2
    assert abs(ebu[0]+14)<=.1
    # The four relays are all before the water. Lid and loop remain exact.
    for a,b in [(85.2,85.9),(114.36,114.8),(0,.2)]:
        assert np.array_equal(span(before,a,b),span(after,a,b))
    def levels(a,b):
        return ' → '.join(level(rms(span(z,a,b))) for z in (before,after))
    def hits(key):
        return [row[8] for row in marks if row[2]==key]
    card = hits('down.rain')
    gold = hits('gold')
    cat = hits('tuck')[0]
    t = [52.45,52.50,52.55,52.65,52.75,53.05,53.35,85.90,86.10,86.20,86.28,86.33,113.80,114.00,114.20,114.60]
    data = [(a,a+.05,rms(span(before,a,a+.05)),rms(span(after,a,a+.05))) for a in t]
    write(work,'shape.csv','start_s end_s v4_rms_dBFS v5_rms_dBFS',
          [(a,round(b,3),level(x),level(y)) for a,b,x,y in data])
    header = ['| 全片秒 | 区间 RMS | 最低 1 ms RMS | 双声道同为零的样本数 |','|---|---:|---:|---:|']
    report = ['# SINGAPOLY · 竖屏声音 v5','',
        'music、sfx、field、album 四条 WAV 从第 0 帧按 0 dB 相加，视频原声静音。48 kHz 立体声 PCM 24 位，每声道 5,510,400 样本，6,888 帧，114.800 秒。整数和回读差 0 LSB。album 与 v4 一样为零。','',
        '下列数字均为 v4 → v5。响度用 LUFS-I，峰值用 dBTP，其他电平为 dBFS。','',
        f'- 总混响度 {loud[0]:.3f} → {loud[1]:.3f}，×8 真峰值 {peak[0]:.3f} → {peak[1]:.3f}。FFmpeg EBU R128 独立回读 {ebu[0]:.1f} LUFS、{ebu[-1]:.1f} dBTP，LRA {ebu[1]:.1f} LU。',
        f'- 逐采样滑动，全片最低 1 ms RMS 左 / 右 / 单声道为 {mins[0]:.2f} / {mins[1]:.2f} / {mins[2]:.2f}。10 ms 分别为 {mins[3]:.2f} / {mins[4]:.2f} / {mins[5]:.2f}。双声道同时为零 {silent[0]:,} → {silent[1]} 个采样点。孤立尖峰 {spikes} 个。',
        f'- [逐轨相减](null.csv) 按有符号 24 位 PCM 比较。[修改范围](edits.csv) 包含两侧交叠和旧音尾。每轨范围外均为 0 LSB，album 整轨为 0 LSB。',
        f'- 循环前后各 200 ms 四轨逐样本不变。接点单步 {step:.2f} → {step:.2f}，跨缝 400 ms 真峰值 {seam:.2f} → {seam:.2f}。','',
        '## 逐处核对','',
        f'1. 骰子落定后最初 180 ms 为 {levels(52.266666667,52.446666667)}。用原撞击的两个振动频率接尾，52.50、52.65、53.05 秒起各 50 ms 为 {levels(52.5,52.55)}、{levels(52.65,52.70)}、{levels(53.05,53.1)}。夜景留有 rec-08 草虫声。',
        '2. 静场按下表检查。−∞ 表示全零。短窗每次滑一个采样点，区间电平包括原有动作。','',
        *header,*pauses(before,after,REQUESTED),'',
        '另列全片扫描发现的低谷和奖牌提前后露出的进车接头。74.02 秒只在对白起点前后极短交叠，保留原始语句及时间。','',
        *header,*pauses(before,after,EXTRA),'',
        f'3. 关灯 85.20–85.90 秒差 0 LSB。rec-13 水声从 85.90 秒渐入，86.10、86.20、86.28 秒起各 50 ms 为 {levels(86.1,86.15)}、{levels(86.2,86.25)}、{levels(86.28,86.33)}。',
        f'4. 拉远 113.70–114.30 秒为 {levels(113.7,114.3)}，114.30 秒接原滑盖，114.36 秒起差 0 LSB。扣盖仍在 114.633333 秒。',
        f'5. [参考成片逐帧](timer.png) 从第 4650 帧起每行 6 帧，帧号从 0 起。[末位数字首次定格](clock.csv)，78.033333 秒。[成片 AAC](movie.csv) 与 v4 同步。叮起音 {gold[0]:.8f} → {gold[1]:.8f} 秒，延迟 +282.833 → 0.000 ms，提前 13,576 样本。计时细响随之收住。',
        f'6. 阳台收牌 18.55 → 18.10 拍，落格 19.30 → 18.85 拍。实测起音 {card[0]:.6f} → {card[2]:.6f} 秒、{card[1]:.6f} → {card[3]:.6f} 秒，均提前 10,080 样本。两次音乐让位一起移动。猫缩身原无拟音，现为 19.02–19.32 拍（140 ms），实测起音 {cat:.6f} 秒。雨、背包带滴水、鞋跳不移。','',
        '[起音明细](sync.csv) 以源声头 83 ms 峰值的 10% 为起音，用分轨互相关实测。另见[短窗电平](shape.csv)、[响度曲线](loudness.csv)和[制作与复听说明](../../../audio/v5/README.md)。']
    (work/'REPORT.md').write_text('\n'.join(report)+'\n')
