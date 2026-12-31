"""Builds the whole model library from library.json: light files for the repository, full files for the release, the tables, the archives.

    python make_library.py full  --packed DIR --bake DIR --out FULL            finest step, pictures up to 2048
    python make_library.py light --packed DIR --light DIR --bake DIR --out ../../models/glb
    python make_library.py index --full FULL --out ../../models                catalog.json and MODELS.md, every number read from the files
    python make_library.py zip   --full FULL --blend BLEND --out RELEASE       one archive per group, one for the .blend files, manifest.json with sha256

--packed  the baked models as the browser loads them, finest version (<id>.glb, KTX2 and meshopt)
--light   the same at a tenth of the triangles; a model that is not there is thinned from --packed (library.json: thin)
--bake    folder with the original baked pictures, <id>/bake/color.png orm.png normal.png glow.png
A file that is newer than its source is left alone.  --only a,b,c   only these     --again   all of them
library.json: id, names, group, script; row = variants side by side, thin = triangles of the light file, still = without shape keys, swap = other pictures
"""
import argparse, array, glob, hashlib, json, os, struct, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
LIB = json.load(open(os.path.join(HERE, 'library.json'), encoding='utf8')); GROUPS = LIB['groups']


def unpack(source, out, m, *more):
    c = ['nice', '-n', '15', 'node', os.path.join(HERE, 'export_glb.mjs'), source, '--out', out, *more]
    if m.get('row'):
        c.append('--row')
    for name, file in m.get('swap', {}).items():
        c += ['--swap', f'{name}={os.path.join(HERE, "swap", file)}']
    r = subprocess.run(c, capture_output=True, text=True); print((r.stdout or r.stderr[-600:]).rstrip(), flush=True)
    return r.returncode == 0


def read(path):
    """what is in a .glb: triangles, those of them that are doubles or have no surface, outer box, pictures, animations, shape keys, extensions"""
    with open(path, 'rb') as f:
        f.read(12); n, = struct.unpack('<I', f.read(4)); f.read(4); g = json.loads(f.read(n)); f.read(8); start = f.tell(); A, N = g['accessors'], g['nodes']

        def size(i):      # width and height out of the picture's own head
            v = g['bufferViews'][g['images'][i]['bufferView']]; f.seek(start + v.get('byteOffset', 0)); b = f.read(v['byteLength'])
            if b[:4] == b'\x89PNG':
                return struct.unpack('>II', b[16:24])
            k = 2
            while k < len(b):
                if b[k + 1] in (0xC0, 0xC1, 0xC2):
                    h, w = struct.unpack('>HH', b[k + 5:k + 9]); return w, h
                k += 2 + struct.unpack('>H', b[k + 2:k + 4])[0]
            return 0, 0
        def values(i, kind):      # the numbers of an accessor, one after the other
            a = A[i]; v = g['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC3': 3}[a['type']]; w = array.array(kind).itemsize; stride = v.get('byteStride', n * w); f.seek(start + v.get('byteOffset', 0) + a.get('byteOffset', 0)); b = f.read(stride * a['count'])
            if stride != n * w:
                b = b''.join(b[k:k + n * w] for k in range(0, len(b), stride))
            return array.array(kind, b[:a['count'] * n * w])
        doubles, points, turned, todo = {}, {}, set(), [(k, False) for k in g['scenes'][g.get('scene', 0)]['nodes']]
        while todo:      # a part is turned if it or anything above it is
            k, t = todo.pop(); t = t or 'matrix' in N[k] or any(abs(v) > 1e-6 for v in N[k].get('rotation', (0, 0, 0, 1))[:3]); turned |= {k} if t else set(); todo += [(c, t) for c in N[k].get('children', [])]
        for k, nd in enumerate(N):
            if 'mesh' in nd:
                for p in g['meshes'][nd['mesh']]['primitives']:
                    if 'indices' in p and p['indices'] not in doubles:
                        I = values(p['indices'], {5123: 'H', 5125: 'I', 5121: 'B'}[A[p['indices']]['componentType']]); t = [tuple(sorted(I[j:j + 3])) for j in range(0, len(I), 3)]; doubles[p['indices']] = len(t) - len({q for q in t if q[0] != q[1] != q[2]})
                    if k in turned and p['attributes']['POSITION'] not in points:
                        points[p['attributes']['POSITION']] = values(p['attributes']['POSITION'], 'f')
        pictures = [dict(name=im.get('name', ''), size=list(size(i)), type=im['mimeType'].split('/')[1]) for i, im in enumerate(g.get('images', []))]

    def local(nd):
        if 'matrix' in nd:
            return [nd['matrix'][c * 4:c * 4 + 4] for c in range(4)]
        (x, y, z, w), s, t = nd.get('rotation', (0, 0, 0, 1)), nd.get('scale', (1, 1, 1)), nd.get('translation', (0, 0, 0))
        r = [[1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)], [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)], [2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)]]
        return [[v * s[c] for v in r[c]] + [0] for c in range(3)] + [[*t, 1]]
    mul = lambda a, b: [[sum(a[k][r] * b[c][k] for k in range(4)) for r in range(4)] for c in range(4)]
    lo, hi, tri, twice, keys = [1e9] * 3, [-1e9] * 3, 0, 0, []

    def walk(i, m):
        nonlocal tri, twice
        nd = N[i]; m = mul(m, local(nd))
        if 'mesh' in nd:
            me = g['meshes'][nd['mesh']]; keys.extend(k for k in me.get('extras', {}).get('targetNames', []) if k not in keys)
            for p in me['primitives']:
                a = A[p['attributes']['POSITION']]; tri += (A[p['indices']]['count'] if 'indices' in p else a['count']) // 3
                twice += doubles.get(p.get('indices'), 0); P = points.get(p['attributes']['POSITION'])      # the corners of its box are enough for a part that is not turned
                for q in ((P[c:c + 3] for c in range(0, len(P), 3)) if P else ([(a['max'] if c >> k & 1 else a['min'])[k] for k in range(3)] for c in range(8))):
                    for k in range(3):
                        v = m[0][k] * q[0] + m[1][k] * q[1] + m[2][k] * q[2] + m[3][k]; lo[k] = min(lo[k], v); hi[k] = max(hi[k], v)
        for c in nd.get('children', []):
            walk(c, m)
    for i in g['scenes'][g.get('scene', 0)]['nodes']:
        walk(i, [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
    return dict(triangles=tri, doubles=twice, size=[round(b - a, 3) for a, b in zip(lo, hi)], pictures=pictures, animations=[a.get('name', '') for a in g.get('animations', [])], shape_keys=keys, extensions=g.get('extensionsUsed', []), bytes=os.path.getsize(path))


def index(full, out):
    old = os.path.join(out, 'catalog.json'); before = {m['id']: m for m in json.load(open(old, encoding='utf8'))['models']} if os.path.exists(old) else {}; rows = []
    for m in LIB['models']:
        i = m['id']; a = os.path.join(out, 'glb', i + '.glb'); b = os.path.join(full, i + '.glb') if full else ''
        if not os.path.exists(a):
            print('no light file:', i); continue
        script = m.get('script'); script = script if script and os.path.exists(os.path.join(ROOT, 'pipeline', script)) else None
        r = dict(id=i, zh=m['zh'], en=m['en'], group=m['group'], file=f'glb/{i}.glb', preview=f'previews/{i}.jpg', script=f'pipeline/{script}' if script else None, light=read(a), full=read(b) if b and os.path.exists(b) else before.get(i, {}).get('full'))
        rows.append(r)
    for r in rows:
        for x in (r['light'], r['full'] or {}):
            x.pop('doubles', None)
    json.dump(dict(unit='board units, y up, front to +z, not metres', groups=GROUPS, models=rows), open(old, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    mb = lambda n: f'{n / 1e6:.1f}'; edge = lambda p: max((max(q['size']) for q in p), default=0); k = lambda n: f'{n:,}'
    L = ['# 模型清单', '', f'共 {len(rows)} 件，{len(GROUPS)} 组。表里的数字由 `pipeline/export/make_library.py index` 从文件里读出，机器可读的版本是 `catalog.json`。', '',
         '- **轻**：本仓库 `models/glb/<id>.glb`。**全**：Release 附件里的同名文件。', '- **贴图**：最长边的像素，和贴图张数（轻 / 全）。「顶点色」表示没有贴图，颜色存在顶点上。',
         '- **尺寸**：宽 × 高 × 深，单位是棋盘的单位，不是米。y 轴朝上，正面朝 +z。轻版本减面后尺寸可差几个百分点，见 `catalog.json`。', '- **动画**：文件里的动画名；「形变」是可以调的形状键。没写的就是没有。', '- **脚本**：影片里这件模型的建模脚本，在 `pipeline/` 下。「—」表示脚本没有收录。', '']
    for g in GROUPS:
        R = [r for r in rows if r['group'] == g['id']]
        if not R:
            continue
        L += [f'## {g["zh"]}', '', '| 预览 | 名称 | 三角面 轻 / 全 | 贴图 轻 / 全 | 动画 | 尺寸（全版本） | 文件 MB 轻 / 全 | 脚本 |', '|---|---|---|---|---|---|---|---|']
        for r in R:
            a, b = r['light'], r['full'] or {}; two = lambda f: f'{f(a)} / {f(b)}' if b else f(a)
            tex = lambda x: f'{edge(x["pictures"])}（{len(x["pictures"])} 张）' if x['pictures'] else '顶点色'
            keys = b.get('shape_keys') or a['shape_keys']; move = '、'.join([f'`{n}`' for n in (b.get('animations') or a['animations'])] + ([f'形变 {len(keys)} 个' + ('（只在全）' if b and not a['shape_keys'] else '')] if keys else []))
            sc = f'[`{r["script"].removeprefix("pipeline/blender/")}`](../{r["script"]})' if r['script'] else '—'
            L.append(f'| <img src="{r["preview"]}" width="120" alt="{r["zh"]}"> | {r["zh"]}<br>{r["en"]}<br>[`{r["id"]}`]({r["file"]}) | {two(lambda x: k(x["triangles"]))} | {two(tex)} | {move} | {" × ".join(f"{v:.2f}" for v in (b or a)["size"])} | {two(lambda x: mb(x["bytes"]))} | {sc} |')
        L.append('')
    open(os.path.join(out, 'MODELS.md'), 'w', encoding='utf8').write('\n'.join(L))
    print(len(rows), 'models; light', mb(sum(r['light']['bytes'] for r in rows)), 'MB, full', mb(sum((r['full'] or {}).get('bytes', 0) for r in rows)), 'MB')


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def archive(path, folder, files, squeeze):
    """a fixed date: the same files give the same archive"""
    with zipfile.ZipFile(path, 'w') as z:
        for f in files:
            e = zipfile.ZipInfo(f'{folder}/{os.path.basename(f)}', (2026, 12, 30, 0, 0, 0)); e.compress_type = zipfile.ZIP_DEFLATED if squeeze else zipfile.ZIP_STORED; e.external_attr = 0o644 << 16
            with z.open(e, 'w', force_zip64=True) as d, open(f, 'rb') as s:
                while b := s.read(1 << 20):
                    d.write(b)
    size = os.path.getsize(path); assert size < 1.9e9, path; print(os.path.basename(path), f'{size / 1e6:.0f} MB', len(files), 'files', flush=True)
    return dict(file=os.path.basename(path), bytes=size, sha256=digest(path), contents=[dict(file=f'{folder}/{os.path.basename(f)}', bytes=os.path.getsize(f), sha256=digest(f)) for f in files])


def pack(full, blend, out):
    os.makedirs(out, exist_ok=True); done = []; licence = [f for f in [os.path.join(ROOT, 'LICENSE-ASSETS')] if os.path.exists(f)]
    for n, g in enumerate(GROUPS, 1):
        files = [f for m in LIB['models'] if m['group'] == g['id'] and os.path.exists(f := os.path.join(full, m['id'] + '.glb'))]
        if files:
            done.append(archive(os.path.join(out, f'singapoly-models-{n}-{g["id"]}.zip'), g['id'], files + licence, True) | dict(group=g['zh']))
    if blend:      # these files are compressed already
        done.append(archive(os.path.join(out, 'singapoly-models-blend.zip'), 'blend', sorted(glob.glob(os.path.join(blend, '*.blend'))) + licence, False) | dict(group='Blender 源文件'))
    json.dump(dict(archives=done), open(os.path.join(out, 'manifest.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    open(os.path.join(out, 'SHA256SUMS'), 'w').write(''.join(f'{d["sha256"]}  {d["file"]}\n' for d in done)); print('all together', f'{sum(d["bytes"] for d in done) / 1e6:.0f} MB')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('step', choices=('full', 'light', 'index', 'zip'))
    for n in ('packed', 'light', 'bake', 'full', 'blend', 'out', 'only'):
        a.add_argument('--' + n)
    a.add_argument('--again', action='store_true'); o = a.parse_args(); only = set(o.only.split(',')) if o.only else None; bad = []
    if o.step == 'index':
        return index(o.full, o.out)
    if o.step == 'zip':
        return pack(o.full, o.blend, o.out)
    for m in LIB['models']:
        i = m['id']
        small, large, there = os.path.join(o.light or '', i + '.glb'), os.path.join(o.packed or '', i + '.glb'), os.path.join(o.out, i + '.glb'); own = o.step == 'light' and 'thin' not in m and os.path.exists(small)
        if only and i not in only or not o.again and os.path.exists(there) and os.path.getmtime(there) > os.path.getmtime(small if own else large):
            continue
        bake = ['--bake', o.bake] if o.bake else []
        if o.step == 'full':
            ok = unpack(large, o.out, m, *bake)
        elif own:
            ok = unpack(small, o.out, m, '--max', '1024', '--data', '512', '--quality', '82', '--short')
        else:
            ok = unpack(large, o.out, m, *bake, '--max', '1024', '--data', '512', '--quality', '82', '--short', '--triangles', str(m.get('thin', 0)), *(['--still'] if m.get('still') else []))
        if not ok:
            bad.append(i)
    print('DONE', 'failed: ' + ', '.join(bad) if bad else '')


if __name__ == '__main__':
    main()
