"""The film as long takes.
  takes.py draft     drafts/film-480p.mp4 from the 480p clips of every take that exists, in order, with the sound (black where a take is missing)
  takes.py small [h]  drafts/film-720p.mp4 from the finished takes, the same cut and sound as index.html, in a minute, for looking
  takes.py index     index.html: one video per take from assets/v2/takes/, plus the sound"""
import subprocess, sys, json
from pathlib import Path
P = Path(__file__).resolve().parents[1]; BEAT = 28 / 60
TAKES = [('A1', 7), ('A2', 22), ('P', 10), ('A3', 15), ('C', 34), ('D', 22), ('E', 14), ('F', 49), ('G', 14), ('H', 14), ('I', 39), ('88-towel', 12), ('J', 8)]      # beats. None = black
SOUND = P / 'assets/audio/final'      # music, sfx, field, album .wav, 121.33 s, for these lengths
def table():
    t = 0
    for n, b in TAKES: yield n, t, b; t += b
TOTAL = sum(b for _, b in TAKES)
def small(n):
    c = [q for q in (P / 'drafts' / f'{n}.mp4', P / 'blender/out/daily/view' / f'{n}.mp4') if q.exists()]; return max(c, key=lambda q: q.stat().st_mtime) if c else None
def stems():
    return ('music', 'sfx', 'field') + (('album',) if (SOUND / 'album.wav').is_file() else ())
def draft():
    i, f, miss = [], [], []
    for k, (n, t, b) in enumerate(table()):
        q = small(n) if n else None; d = b * BEAT
        if q: i += ['-i', str(q)]
        else: i += ['-f', 'lavfi', '-i', f'color=0x101010:s=480x854:r=30:d={d}']; n and miss.append(n)
        f.append(f'[{k}:v]scale=480:854,fps=30,tpad=stop_mode=clone:stop_duration=20,trim=0:{d:.6f},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[v{k}]')
    m = len(TAKES); a = [str(SOUND / f'{x}.wav') for x in stems()]
    g = ';'.join(f) + ';' + ''.join(f'[v{k}]' for k in range(m)) + f'concat=n={m}:v=1:a=0[v];' + ''.join(f'[{m + j}:a]' for j in range(len(a))) + f'amix=inputs={len(a)}:normalize=0[a]'
    to = P / 'drafts/film-480p.mp4'; subprocess.run(['ffmpeg', '-v', 'error', '-y', *i, *sum((['-i', x] for x in a), []), '-filter_complex', g, '-map', '[v]', '-map', '[a]', '-t', f'{TOTAL * BEAT:.6f}', '-c:v', 'libx264', '-crf', '21', '-preset', 'fast', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(to)], check=True); print(to, 'missing', miss)
def smaller(wide=720):
    I, f, e = [], [], []
    for k, (n, t, b) in enumerate(table()):
        d = b * BEAT; q = P / f'assets/v2/takes/{n}.mp4'; more = SOFT.get(n, 0); size = f'{wide}:{wide * 16 // 9}'
        if q.exists(): I += ['-i', str(q)]
        else: print('MISSING', n); I += ['-f', 'lavfi', '-i', f'color=black:s={wide}x{wide * 16 // 9}:r=30:d={d + 1}']
        f.append(f'[{k}:v]fps=30,trim=start_frame=4:end_frame={4 + round((d + more) * 30)},setpts=PTS-STARTPTS,scale={size}:flags=lanczos,fps=30,settb=1/30,format=yuv420p,setsar=1[v{k}]')
    last = 'v0'; at = TAKES[0][1] * BEAT                      # xfade only where SOFT says so, else a straight cut
    for k, (n, t, b) in list(enumerate(table()))[1:]:
        p = TAKES[k - 1][0]
        f.append(f'[{last}][v{k}]xfade=duration={SOFT[p]:.6f}:offset={t * BEAT:.6f}[x{k}]' if p in SOFT else f'[{last}][v{k}]concat=n=2:v=1:a=0,settb=1/30[x{k}]'); last = f'x{k}'
    a = [str(SOUND / f'{x}.wav') for x in stems()]; m = len(TAKES)
    g = ';'.join(f) + ';' + ''.join(f'[{m + j}:a]' for j in range(len(a))) + f'amix=inputs={len(a)}:normalize=0[a]'; to = P / f'drafts/film-{wide}p.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *I, *sum((['-i', x] for x in a), []), '-filter_complex', g, '-map', f'[{last}]', '-map', '[a]', '-t', f'{TOTAL * BEAT:.6f}', '-c:v', 'h264_videotoolbox', '-b:v', '7M', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(to)], check=True); print(to)
SOFT = {'A2': 2 / 30, 'A3': 2 / 30, 'C': 4 / 30, 'D': 2 / 30, 'F': 2 / 30}      # this take runs on into its handle while the next one comes in over it: the far sea differs by a hair on the two sides
def index():
    v = ''.join(f'      <video id="{"t" + n.replace("-", "") }" class="clip" src="assets/v2/takes/{n}.mp4" data-start="{t * BEAT:.6f}" data-duration="{b * BEAT + SOFT.get(n, 0):.6f}" data-media-start="0.141667" data-track-index="{3 if n in SOFT else 1}" muted playsinline></video>\n' for n, t, b in table() if n); d = TOTAL * BEAT
    au = ''.join(f'      <audio id="{x}" src="{SOUND.relative_to(P)}/{x}.wav" data-start="0" data-duration="{d:.6f}" data-track-index="{10 + j}" data-volume="1"></audio>\n' for j, x in enumerate(stems()))
    q = P / 'index.html'; s = (q if q.exists() else P / 'compose/head.html').read_text(); head = s[:s.index('  <body>')].replace("background: #000; }\n", "background: #000; }\n      video { position: absolute; inset: 0; width: 1080px; height: 1920px; object-fit: cover; }\n", 1) if 'object-fit: cover' not in s else s[:s.index('  <body>')]
    # the line in the white cloud between P and A3: compose/credit.json, empty = nothing there. Another platform = another text, `takes.py index`, render again
    import html, json; c = json.loads((P / 'compose/credit.json').read_text()); t0 = (next(t for n, t, b in table() if n == 'P') + 7.75) * BEAT; t1 = t0 + 2.35 * BEAT; cr = tw = ''
    if c['text']:
        cr = f'''      <style>@font-face {{ font-family: '{c['font']}'; src: url('assets/fonts/{c['font']}.ttf'); }}</style>\n      <div id="credit-clip" class="clip" data-start="{t0:.6f}" data-duration="{t1 - t0:.6f}" data-track-index="2" style="position:absolute;inset:0;z-index:5"><div id="credit" style="position:absolute;left:108px;right:108px;top:{c['y']}px;transform:none;margin-top:-{c['size']}px;text-align:center;font-family:'{c['font']}';font-size:{c['size']}px;line-height:1.5;letter-spacing:.04em;color:#17344c;opacity:0;white-space:pre-line">{html.escape(c['text'])}</div></div>\n'''
        tw = f'''      tl.to("#credit", {{ opacity: 1, duration: .28, ease: "sine.out" }}, {t0 + .03:.6f});\n      tl.to("#credit", {{ opacity: 0, duration: .2, ease: "sine.in" }}, {t1 - .23:.6f});\n'''
    for (n, _, _), (q, t, _) in zip(list(table()), list(table())[1:]):
        if n in SOFT: tw += f'''      tl.fromTo("#t{q}", {{ opacity: 0 }}, {{ opacity: 1, duration: {SOFT[n] - 1 / 60:.6f}, ease: "none", immediateRender: false }}, {t * BEAT:.6f});\n'''
    (P / 'index.html').write_text(head + f'''  <body>
    <!-- {TOTAL} beats at 128.571 BPM, 1 beat = 28 frames. One video per long take: compose/takes.py -->
    <div id="root" data-composition-id="main" data-start="0" data-duration="{d:.6f}" data-fps="60" data-width="1080" data-height="1920">
{v}{cr}{au}    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      tl.to({{}}, {{ duration: {d:.6f} }}, 0);
{tw}      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
'''); print('index.html', d)
if __name__ == '__main__': (P / 'drafts').mkdir(exist_ok=True); {'draft': draft, 'index': index, 'small': smaller}[sys.argv[1]](*map(int, sys.argv[2:]))
