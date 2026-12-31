from finish import *
from inspect_part import check
import collections,itertools,csv
moments=[32,300,436,752,912,1040,1232,1568,1916,2300,2540,2884,3324,3434,3518,3900,4412,4930,5312,5456,5728,6102,6900,7240]
def thumbs(path,hdr):
    from colour_check import linear709
    size=(288,512)
    scale='scale=288:512:flags=area:in_range=tv:'+('out_range=tv' if hdr else 'in_color_matrix=bt709:out_range=pc')
    select='select='+ '+'.join('eq(n\\,'+str(i)+')' for i in moments)
    cmd=ff+['-i',path,'-an','-vf',select+','+scale,'-fps_mode','passthrough','-pix_fmt','yuv444p10le' if hdr else 'rgb24','-threads','1','-f','rawvideo','-']
    frames=[]
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        while buf:=p.stdout.read(288*512*(6 if hdr else 3)):
            if hdr:
                a=linear709(np.frombuffer(buf,'<u2').reshape(3,512,288).astype('f4'))
                peak=np.maximum(a.max(2),.85)
                a*=((1-.15*np.exp(-((peak-.85)/.15)))/peak)[:,:,None]
                a=np.where(a<.0031308,12.92*a,1.055*np.maximum(a,0)**(1/2.4)-.055)
                a=np.clip(a*255+.5,0,255).astype('u1')
            else: a=np.frombuffer(buf,'u1').reshape(512,288,3)
            frames.append(a[:,:,::-1])
        assert p.wait()==0
    assert len(frames)==len(moments),len(frames)
    return frames
def sheet(film,phone,path):
    a,b=thumbs(film,False),thumbs(phone,True)
    grid=np.full((6*560,4*600,3),22,'u1')
    for i,(n,u,v) in enumerate(zip(moments,a,b)):
        y,x=560*(i//4),600*(i%4)
        grid[y+36:y+548,x+10:x+298]=u
        grid[y+36:y+548,x+302:x+590]=v
        for dx,label in [(10,f'{n:04}   /   FILM'),(302,'4K HLG   /   SDR preview')]:
            cv.putText(grid,label,(x+dx,y+25),0,.58,(225,225,225),1,cv.LINE_AA)
    assert cv.imwrite(str(path),grid,[cv.IMWRITE_JPEG_QUALITY,95])
def report(out):
    rows=[]
    deviations=[]
    for n in range(7280):
        if art.mode(n,'film'): rows.append([n,'whole','planned film',''])
    for path in sorted((out/'parts').glob('????-????.json')):
        data=json.loads(path.read_text())
        for pathkey,tests in data.get('colour',{}).items():
            for n,colours in tests.items():
                for name,r in colours.items():
                    if r.get('film_limit_exceeded'):
                        deviations.append([pathkey,n,name,r['all'],r['film_all_pct'],r['film_chroma_pct'],r.get('encode_pct')])
        for n in data['fallback']: rows.append([n,'whole','missing plate',''])
        for row in data['cards']:
            n,name,*rest=row
            if isinstance(name,list): name=', '.join(name)
            rows.append([n,name,*(rest+['',''])[:2]])
    with (out/'colour-review.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['file','frame','colour','patches','linear_pct','chroma_pct','encoder_pct'])
        w.writerows(deviations)
    rows.sort()
    with (out/'sources.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['picture','subject','decision','error or coverage'])
        w.writerows(rows)
    groups=collections.defaultdict(set)
    for n,name,decision,_ in rows:
        if decision=='original': continue
        groups[name,decision.split(' ')[0] if decision.startswith('mismatch') else decision].add(n)
    lines=['# Film pixels and exceptions','','Inclusive film picture ranges. See sources.csv for each measurement.','']
    for (name,reason),values in groups.items():
        ranges=[]
        for _,g in itertools.groupby(enumerate(sorted(values)),lambda pair:pair[1]-pair[0]):
            frames=[v for i,v in g]
            ranges.append(str(frames[0]) if len(frames)==1 else f'{frames[0]}–{frames[-1]}')
        lines.append(f'- {name} ({reason})  '+', '.join(ranges))
    (out/'fallback.md').write_text('\n'.join(lines)+'\n')
def publish(out,film):
    from concurrent.futures import ThreadPoolExecutor
    report(out)
    files={}
    with ThreadPoolExecutor(max_workers=3) as pool:
        checks={fmt:pool.submit(check,out/f'film-{fmt}.mp4',7280,'yuv'+fmt+'p10le') for fmt in ('422','420')}
        preview=pool.submit(sheet,film,out/'film-420.mp4',out/'comparison.jpg')
        for result in [*checks.values(),preview]: result.result()
    for fmt,label in [('422','-母版-422'),('420','')]:
        src=out/f'film-{fmt}.mp4'
        audio=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_streams','-of','json',src]))['streams'][0]
        assert audio['codec_name']=='aac' and audio['sample_rate']=='48000' and audio['channels']==2 and abs(int(audio['duration_ts'])-5824000)<=1,audio
        print('Audio',audio['duration_ts'],audio['bit_rate'])
        pts=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts','-of','csv=p=0',src])
        assert sorted(map(int,pts.split()))==list(range(0,7280000,1000))
        files[src]=film.parent/('SINGAPOLY-竖屏-4K-HDR'+label+'.mp4')
    for src,dest in files.items():
        if dest.exists() and not dest.samefile(src): raise FileExistsError(dest)
    for src,dest in files.items():
        if not dest.exists(): os.link(src,dest)
        print('Published',dest)
