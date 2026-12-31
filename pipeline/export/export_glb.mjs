#!/usr/bin/env node
// Browser models (KTX2 pictures, meshopt geometry, several LOD steps in one file) -> plain glTF 2.0 .glb that every program opens:
// float geometry at real size, JPEG or PNG pictures inside the file, one step of detail, nothing in extensionsRequired.
//
//   npm install            (once, in this folder)
//   node export_glb.mjs model.glb [more.glb ...] --out out/
//
//   --out DIR        where the files go (default ./plain)
//   --max N          longest side of a picture (default 2048)
//   --quality N      JPEG quality of the colour picture (default 92); normals get 2 more, roughness 4 less
//   --lod N          which step to keep, 0 = finest (default 0; a part without that step gives its next finer one)
//   --triangles N    thin the kept step down to about N triangles (default: leave it alone)
//   --bake DIR       folder with the original baked pictures, DIR/<id>/color.png orm.png normal.png glow.png; used in place of
//                    the compressed picture, but only if both show the same thing (measured, see `same`)
//   --night          leave lamps and lit windows on; without it they are off and the strength is kept in material.extras.night (night_color: their colour, if it is not white)
//   --data N         longest side of the roughness/metal picture, if it should be smaller than the others
//   --row            variants that all stand on the same spot (five palms, ten houses) are set side by side
//   --still          leave out shape keys
//   --short        texture coordinates as 16-bit numbers where they lie between 0 and 1 (plain glTF, a tenth smaller)
//   --swap NAME=FILE put another picture in place of the one called NAME (may be given more than once)
//   --log FILE       one JSON line per model: triangles, size, pictures, extensions
import { NodeIO, Logger, Primitive } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRTextureTransform } from '@gltf-transform/extensions';
import { mergeDocuments, uninstance, dequantize, prune, weld, compactPrimitive, dedup } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { pathToFileURL } from 'node:url';

const argv = process.argv.slice(2), files = [], opt = { out: 'plain', max: '2048', quality: '92', lod: '0', triangles: '0', bake: '', log: '', data: '0', night: false, row: false, still: false, short: false }, SWAP = new Map();
for (let i = 0; i < argv.length; i++) ['--night', '--row', '--still', '--short'].includes(argv[i]) ? opt[argv[i].slice(2)] = true : argv[i] === '--swap' ? SWAP.set(...argv[++i].split(/=(.*)/).slice(0, 2)) : argv[i].startsWith('--') ? opt[argv[i].slice(2)] = argv[++i] : files.push(argv[i]);
if (!files.length) { console.error('usage: node export_glb.mjs model.glb [...] --out DIR [--max 2048] [--lod 0] [--triangles N] [--bake DIR] [--night]'); process.exit(2); }
const MAX = +opt.max, Q = +opt.quality, LOD = +opt.lod, GOAL = +opt.triangles, DATA = +opt.data || MAX;

await MeshoptDecoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

// ---------------------------------------------------------------- KTX2: ktx2-encoder carries the whole Basis Universal library; its reader is not part of the package's own interface, so it is loaded from its place
let basis; async function transcoder() {
  if (basis) return basis; const near = createRequire(import.meta.url).resolve('meshoptimizer').split(`${path.sep}meshoptimizer`)[0];
  basis = await (await import(pathToFileURL(path.join(near, 'ktx2-encoder', 'dist', 'basis', 'basis_encoder.js')))).default(); basis.initializeBasis(); return basis;
}
async function ktx2(bytes) {
  const B = await transcoder(), f = new B.KTX2File(new Uint8Array(bytes)); if (!f.isValid()) throw new Error('not a KTX2 picture');
  const width = f.getWidth(), height = f.getHeight(); f.startTranscoding(); const RGBA32 = B.transcoder_texture_format.cTFRGBA32.value, out = new Uint8Array(f.getImageTranscodedSizeInBytes(0, 0, 0, RGBA32)), ok = f.transcodeImage(out, 0, 0, 0, RGBA32, 0, -1, -1); f.close(); f.delete();
  if (!ok) throw new Error('KTX2 picture could not be decoded'); return sharp(Buffer.from(out.buffer), { raw: { width, height, channels: 4 } });
}
// ---------------------------------------------------------------- pictures
const small = async s => (await s.clone().removeAlpha().resize(64, 64, { fit: 'fill', kernel: 'cubic' }).raw().toBuffer());
/** mean difference of two pictures at 64 x 64, 0..255 */
const same = async (a, b) => { const [x, y] = [await small(a), await small(b)]; let t = 0; for (let i = 0; i < x.length; i++) t += Math.abs(x[i] - y[i]); return t / x.length; };
const holes = async a => ((await a.stats()).channels[3]?.min ?? 255) < 250;
async function pictures(doc, id, told) {
  const use = new Map(), add = (t, what) => { if (t) use.set(t, (use.get(t) ?? new Set()).add(what)); };
  for (const m of doc.getRoot().listMaterials()) {
    if (id === 'platform' && m.getName() === 'station_face' && SWAP.has('platform_panel')) {
      m.setName('panel_face');
      m.getBaseColorTexture()?.setName('platform_panel');
      m.getEmissiveTexture()?.setName('platform_panel');
    }
    add(m.getBaseColorTexture(), m.getAlphaMode() === 'OPAQUE' ? 'color' : 'alpha'); add(m.getEmissiveTexture(), 'color'); add(m.getMetallicRoughnessTexture(), 'data'); add(m.getOcclusionTexture(), 'data'); add(m.getNormalTexture(), 'normal');
    for (const e of m.listExtensions()) for (const k of ['ClearcoatNormal', 'SheenColor', 'SheenRoughness', 'Clearcoat', 'ClearcoatRoughness', 'Specular', 'SpecularColor', 'Anisotropy']) add(e[`get${k}Texture`]?.(), /Normal/.test(k) ? 'normal' : /Color/.test(k) ? 'color' : k === 'Specular' ? 'alpha' : 'data');
  }
  for (const [t, set] of use) {
    if (SWAP.has(t.getName())) t.setImage(new Uint8Array(fs.readFileSync(SWAP.get(t.getName())))).setMimeType('image/png');
    const type = t.getMimeType(); let img = type === 'image/ktx2' ? await ktx2(t.getImage()) : sharp(Buffer.from(t.getImage())), from = type.split('/')[1]; const kind = /_(color|orm|normal|glow)$/.exec(t.getName())?.[1];
    img = sharp(await img.png({ compressionLevel: 1 }).toBuffer());
    if (opt.bake && kind && t.getName() === `${id}_${kind}`) { const f = path.join(opt.bake, id, kind + '.png'), g = fs.existsSync(f) ? f : path.join(opt.bake, id, 'bake', kind + '.png'); if (fs.existsSync(g)) { const src = sharp(g), d = await same(img, src); if (d < 3 && !(set.has('alpha') && await holes(img) && !await holes(src))) { img = sharp(g); from = 'bake'; } else if (d < 3) told.push(`${t.getName()}: the transparency was made after the baking, kept the picture in the file`); else told.push(`${t.getName()}: the baked picture differs by ${d.toFixed(1)}, kept the one in the file`); } }
    const { width: w, height: h } = await img.metadata(), k = Math.min(1, (set.has('data') && !set.has('color') ? DATA : MAX) / Math.max(w, h)), alpha = set.has('alpha') && await holes(img);
    img = img.toColourspace('srgb').resize(Math.max(1, Math.round(w * k)), Math.max(1, Math.round(h * k)), { kernel: 'lanczos3' });
    const q = set.has('normal') ? Math.min(Q + 2, 97) : set.has('data') && !set.has('color') ? Q - 4 : Q;
    const out = alpha ? await img.ensureAlpha().png({ compressionLevel: 9 }).toBuffer() : await img.removeAlpha().jpeg({ quality: q, chromaSubsampling: '4:4:4', mozjpeg: true }).toBuffer();
    t.setImage(new Uint8Array(out)).setMimeType(alpha ? 'image/png' : 'image/jpeg').setURI(''); told.maps.push([t.getName() || '?', [...set].join('+'), Math.round(w * k), from]);
  }
}
// ---------------------------------------------------------------- geometry
const own = a => a && a.clone();      // accessors may be shared between parts: whoever changes one takes a copy
function moved(p, m) {      // apply a 4x4 matrix to positions, its linear part to the offsets of morph shapes, the inverse transpose to normals
  const [a, b, c, , d, e, f, , g, h, i, , x, y, z] = m, det = a * (e * i - f * h) - d * (b * i - c * h) + g * (b * f - c * e), n = [(e * i - f * h), -(d * i - f * g), (d * h - e * g), -(b * i - c * h), (a * i - c * g), -(a * h - b * g), (b * f - c * e), -(a * f - c * d), (a * e - b * d)].map(v => v / det);
  const run = (s, t, kind) => { const src = s.getAttribute(kind); if (!src) return; const dst = own(src), v = [], out = new Float32Array(src.getCount() * (src.getElementSize())), k = src.getElementSize(); for (let j = 0; j < src.getCount(); j++) { src.getElement(j, v); let r; if (kind === 'POSITION') r = [a * v[0] + d * v[1] + g * v[2] + (t ? 0 : x), b * v[0] + e * v[1] + h * v[2] + (t ? 0 : y), c * v[0] + f * v[1] + i * v[2] + (t ? 0 : z)]; else { const M = kind === 'NORMAL' && !t ? [n[0], n[3], n[6], n[1], n[4], n[7], n[2], n[5], n[8]] : [a, b, c, d, e, f, g, h, i]; r = [M[0] * v[0] + M[3] * v[1] + M[6] * v[2], M[1] * v[0] + M[4] * v[1] + M[7] * v[2], M[2] * v[0] + M[5] * v[1] + M[8] * v[2]]; if (!t) { const l = Math.hypot(...r) || 1; r = r.map(q => q / l); } } for (let q = 0; q < 3; q++) out[j * k + q] = r[q]; if (k === 4) out[j * k + 3] = v[3]; } s.setAttribute(kind, dst.setNormalized(false).setArray(out)); };
  for (const k of ['POSITION', 'NORMAL', 'TANGENT']) run(p, false, k); for (const t of p.listTargets()) for (const k of ['POSITION', 'NORMAL', 'TANGENT']) run(t, true, k);
  if (det < 0) { const I = p.getIndices(), A = I.getArray().slice(); for (let j = 0; j < A.length; j += 3) [A[j], A[j + 1]] = [A[j + 1], A[j]]; p.setIndices(own(I).setArray(A)); }
}
const count = p => (p.getIndices() ?? p.getAttribute('POSITION')).getCount() / 3, meshes = doc => doc.getRoot().listNodes().filter(n => n.getMesh());
const identity = m => m.every((v, i) => Math.abs(v - (i % 5 ? 0 : 1)) < 1e-7);
/** fewer triangles, same points, same pictures; seams of the UV map are only closed where it would otherwise stay far too heavy */
function thin(p, want) {
  const pos = p.getAttribute('POSITION'), nor = p.getAttribute('NORMAL'), uv = p.getAttribute('TEXCOORD_0'), n = pos.getCount(), P = new Float32Array(n * 3), A = new Float32Array(n * 5), v = [];
  for (let i = 0; i < n; i++) { pos.getElement(i, v); P.set(v.slice(0, 3), i * 3); if (nor) { nor.getElement(i, v); A.set(v.slice(0, 3), i * 5); } if (uv) { uv.getElement(i, v); A.set(v.slice(0, 2), i * 5 + 3); } }
  const lock = new Uint8Array(n), first = new Map(); if (uv) for (let i = 0; i < n; i++) { const k = P[i * 3] + ',' + P[i * 3 + 1] + ',' + P[i * 3 + 2], j = first.get(k); if (j === undefined) first.set(k, i); else if (Math.hypot(A[i * 5 + 3] - A[j * 5 + 3], A[i * 5 + 4] - A[j * 5 + 4]) > 1e-4) lock[i] = lock[j] = 2; }
  const goal = Math.round(want) * 3, go = (I, L, w, e) => MeshoptSimplifier.simplifyWithAttributes(I, P, 3, A, 5, [.4, .4, .4, w, w], L, goal, e, ['Permissive', 'Prune', 'RegularizeLight'])[0];
  let out = go(new Uint32Array(p.getIndices().getArray()), lock, 1.5, .01); if (out.length > goal * 1.3) out = go(out, null, 8, .02);
  if (out.length < 3) return;      // nothing would be left of a small thing: it stays as it is
  p.setIndices(own(p.getIndices()).setArray(out)); compactPrimitive(p);
}
/** KHR_texture_transform -> into the UVs: each different transform of a material becomes its own UV set */
function uvs(doc, told) {
  const N = ['BaseColor', 'Emissive', 'MetallicRoughness', 'Occlusion', 'Normal'], prims = doc.getRoot().listMeshes().flatMap(m => m.listPrimitives());
  for (const m of doc.getRoot().listMaterials()) {
    const infos = N.filter(k => m[`get${k}Texture`]()).map(k => m[`get${k}TextureInfo`]()); for (const e of m.listExtensions()) for (const k of Object.getOwnPropertyNames(Object.getPrototypeOf(e))) if (/^get\w+TextureInfo$/.test(k) && e[k]()) infos.push(e[k]());
    if (!infos.some(i => i.getExtension('KHR_texture_transform'))) continue;
    const sets = [], key = i => { const t = i.getExtension('KHR_texture_transform'); return JSON.stringify(t ? [t.getTexCoord() ?? i.getTexCoord(), t.getOffset(), t.getRotation(), t.getScale()] : [i.getTexCoord(), [0, 0], 0, [1, 1]]); };
    for (const i of infos) { const k = key(i); if (!sets.includes(k)) sets.push(k); }
    for (const p of prims.filter(p => p.getMaterial() === m)) { const old = p.listSemantics().filter(s => s.startsWith('TEXCOORD_')).map(s => [s, p.getAttribute(s)]), get = Object.fromEntries(old); for (const [s] of old) p.setAttribute(s, null); sets.forEach((k, j) => { const [tc, o, r, s] = JSON.parse(k), src = get['TEXCOORD_' + tc]; if (!src) return; const n = src.getCount(), out = new Float32Array(n * 2), v = [], C = Math.cos(r), S = Math.sin(r); for (let q = 0; q < n; q++) { src.getElement(q, v); const u = v[0] * s[0], w = v[1] * s[1]; out[q * 2] = C * u + S * w + o[0]; out[q * 2 + 1] = -S * u + C * w + o[1]; } p.setAttribute('TEXCOORD_' + j, own(src).setNormalized(false).setArray(out)); }); }
    for (const i of infos) { const k = sets.indexOf(key(i)); i.setExtension('KHR_texture_transform', null).setTexCoord(k); } if (sets.length > 2) told.push(`${m.getName()}: ${sets.length} UV sets`);
  }
}
const box = doc => { const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], v = []; for (const n of meshes(doc)) { const m = n.getWorldMatrix(); for (const p of n.getMesh().listPrimitives()) { const a = p.getAttribute('POSITION'), I = p.getIndices(), used = I ? new Set(I.getArray()) : Array(a.getCount()).keys(); for (const i of used) { a.getElement(i, v); for (let j = 0; j < 3; j++) { const q = m[j] * v[0] + m[4 + j] * v[1] + m[8 + j] * v[2] + m[12 + j]; if (q < lo[j]) lo[j] = q; if (q > hi[j]) hi[j] = q; } } } } return [lo, hi].map(b => b.map(x => +x.toFixed(4))); };

fs.mkdirSync(opt.out, { recursive: true });
for (const file of files) {
  const id = path.basename(file).replace(/(\.near)?\.glb$/, ''), t0 = Date.now(), told = []; told.maps = [];
  const doc = await io.read(file), root = doc.getRoot(); doc.setLogger(new Logger(Logger.Verbosity.ERROR));
  const near = file.replace(/\.glb$/, '.near.glb'); if (LOD === 0 && fs.existsSync(near)) {      // the finest step lies in a second file, which names its materials but holds no pictures
    const own = root.listNodes(), mats = root.listMaterials(), late = new Set(mergeDocuments(doc, await io.read(near)).values());
    for (const n of root.listNodes().filter(n => late.has(n) && n.getMesh())) { own.find(o => o.getName() === n.getParentNode()?.getName())?.addChild(n); for (const p of n.getMesh().listPrimitives()) p.setMaterial(mats.find(m => m.getName() === p.getMaterial()?.getName()) ?? p.getMaterial()); late.delete(n); }
    for (const x of late) if (['Node', 'Scene', 'Material'].includes(x.propertyType) && !(x.propertyType === 'Material' && !mats.some(m => m.getName() === x.getName()))) x.dispose(); const [first, ...more] = root.listBuffers(); for (const a of root.listAccessors()) a.setBuffer(first); for (const b of more) b.dispose();
  }
  const many = new Set(root.listNodes().filter(n => n.getExtension('EXT_mesh_gpu_instancing')).map(n => n.getName().replace(/_lod\d$/, '')));
  await doc.transform(uninstance(), dequantize({ pattern: /.*/ }));
  // one step of detail: <part> > <part>_lod0, _lod1 ... -> <part> carries the mesh itself
  for (const part of root.listNodes()) {
    const steps = part.listChildren().filter(n => /_lod\d$/.test(n.getName())).sort((a, b) => a.getName() < b.getName() ? -1 : 1); if (!steps.length) continue;
    const keep = steps.filter(n => +n.getName().at(-1) <= LOD).at(-1) ?? steps[0]; for (const n of steps) if (n !== keep) { for (const c of n.listChildren()) c.dispose(); n.dispose(); }
    keep.setName(keep.getName().replace(/_lod\d$/, ''));
  }
  for (const n of root.listNodes()) { const k = n.listChildren(); if (many.has(n.getName()) && !n.getMesh() && k.length && !identity(n.getMatrix()) && k.every(c => c.getMesh())) { const up = n.getMatrix(); for (const c of k) { const b = c.getMatrix(), m = Array(16).fill(0); for (let x = 0; x < 4; x++) for (let y = 0; y < 4; y++) for (let z = 0; z < 4; z++) m[x * 4 + y] += up[z * 4 + y] * b[x * 4 + z]; c.setMatrix(m); } n.setMatrix([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); } }      // the size of a repeated part goes down to its copies
  // meshes used once: the node's own scale (left over from the packing) goes into the points; used many times: only the size does
  const home = new Map(); for (const n of meshes(doc)) home.set(n.getMesh(), (home.get(n.getMesh()) ?? []).concat(n));
  for (const [mesh, nodes] of home) {
    const n = nodes[0], fresh = doc.createMesh(n.getName()).setWeights(opt.still ? [] : mesh.getWeights()).setExtras(opt.still ? {} : mesh.getExtras()); for (const p of mesh.listPrimitives()) { const c = p.clone(); for (const t of c.listTargets()) { c.removeTarget(t); if (!opt.still) c.addTarget(t.clone()); } fresh.addPrimitive(c); }
    const still = !root.listAnimations().some(a => a.listChannels().some(c => nodes.includes(c.getTargetNode()) && c.getTargetPath() !== 'weights'));
    if (nodes.length === 1 && still && !n.listChildren().length) { for (const p of fresh.listPrimitives()) if (!identity(n.getMatrix())) moved(p, n.getMatrix()); n.setMatrix([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); }
    else if (still) { const s = n.getScale()[0]; if (nodes.every(q => q.getScale().every(x => Math.abs(Math.abs(x) - Math.abs(q.getScale()[0])) < 1e-5 * Math.abs(s))) && !nodes.some(q => q.listChildren().length)) { for (const p of fresh.listPrimitives()) moved(p, [s, 0, 0, 0, 0, s, 0, 0, 0, 0, s, 0, 0, 0, 0, 1]); for (const q of nodes) q.setScale(q.getScale().map(x => x / s)); } }
    for (const q of nodes) q.setMesh(fresh);
  }
  for (const m of root.listMeshes()) if (!m.listParents().some(p => p.propertyType === 'Node')) m.dispose();      // the coarser steps, and what stood for the parts before
  for (const part of root.listNodes()) {      // <part> > <part>: one node is enough
    const k = part.listChildren(), c = k.find(n => n.getMesh() && n.getName() === part.getName()); if (!c || part.getMesh() || c.listChildren().length || !identity(c.getMatrix())) continue;
    part.setMesh(c.getMesh()).setWeights(c.getWeights()); for (const a of root.listAnimations()) for (const ch of a.listChannels()) if (ch.getTargetNode() === c) ch.setTargetNode(part); c.dispose();
  }
  for (const part of root.listNodes().filter(n => n.getMesh() && !many.has(n.getName()))) {      // one part, several empty places at_<part>_01, _02 ...: put it there
    const places = root.listNodes().filter(n => !n.getMesh() && n.getName().replace(/_\d+$/, '') === 'at_' + part.getName() && /_\d+$/.test(n.getName())); if (!places.length) continue;
    for (const n of places) n.setMesh(part.getMesh()).setName(n.getName().slice(3)); part.dispose();
  }
  for (const n of root.listNodes()) if (!n.getMesh() && !n.listChildren().length && !root.listAnimations().some(a => a.listChannels().some(c => c.getTargetNode() === n))) n.dispose();      // empty places for water, steam, cameras
  if (opt.row) {
    const top = root.listScenes()[0].listChildren()[0], L = top.listChildren().filter(n => n.getMesh()), span = L.map(n => { let a = 1e9, b = -1e9; for (const p of n.getMesh().listPrimitives()) { const A = p.getAttribute('POSITION').getArray(); for (let i = 0; i < A.length; i += 3) { a = Math.min(a, A[i]); b = Math.max(b, A[i]); } } return [a, b]; });
    const gap = .15 * Math.max(...span.map(([a, b]) => b - a)); let x = -(span.reduce((t, [a, b]) => t + b - a, 0) + gap * (L.length - 1)) / 2; L.forEach((n, i) => { n.setTranslation([x - span[i][0], n.getTranslation()[1], n.getTranslation()[2]]); x += span[i][1] - span[i][0] + gap; });
  }
  for (const n of root.listNodes()) n.setName(n.getName().replace(/_instances$/, ''));
  for (const n of root.listNodes().filter(n => many.has(n.getName()) && !n.getMesh() && identity(n.getMatrix()))) { const up = n.getParentNode(); if (up?.getName() === n.getName()) { for (const c of n.listChildren()) up.addChild(c); n.dispose(); } }
  for (const n of root.listNodes()) { n.setName(n.getName().replace(/_lod\d(?=_|$)/, '')); n.getMesh()?.setName(n.getMesh().getName().replace(/_lod\d(?=_|$)/, '')); }
  { const seen = new Map(); for (const n of meshes(doc)) { const k = n.getName(), up = n.getParentNode()?.getName(); if (k === up || seen.has(k)) { const c = (seen.get(k) ?? 0) + 1; seen.set(k, c); n.setName(`${k}_${String(c).padStart(2, '0')}`); } else seen.set(k, 0); } }
  uvs(doc, told);
  // lamps
  for (const m of root.listMaterials()) { const night = m.getExtras()?.night, e = m.getExtension('KHR_materials_emissive_strength'); const tint = m.getEmissiveFactor(), kept = night === undefined ? {} : tint.every(v => v > .99) ? { night } : { night, night_color: tint.map(v => +v.toFixed(4)) }; if (night !== undefined && !opt.night) { m.setEmissiveFactor([0, 0, 0]).setExtension('KHR_materials_emissive_strength', null).setExtras(kept); } else { if (e && e.getEmissiveStrength() <= 1) m.setEmissiveFactor(m.getEmissiveFactor().map(v => v * e.getEmissiveStrength())).setExtension('KHR_materials_emissive_strength', null); m.setExtras(kept); } }
  for (const n of meshes(doc)) {      // shape keys: every one gets a name and starts at 0
    const m = n.getMesh(), k = m.listPrimitives()[0].listTargets().length; if (!k) continue; const old = Object.values(n.getExtras()).find(v => Array.isArray(v) && v.length === k && v.every(x => typeof x === 'string')) ?? m.getExtras().targetNames ?? [];
    const names = Array.from({ length: k }, (_, i) => old[i] || `${n.getName()}_${i + 1}`); m.setExtras({ targetNames: names }).setWeights(Array(k).fill(0));
    for (const p of m.listPrimitives()) p.listTargets().forEach((t, i) => t.setName(names[i]));      // the writer takes the names from here
  }
  for (const x of [root, ...root.listScenes(), ...root.listNodes(), ...root.listTextures(), ...root.listAnimations(), ...root.listMeshes().flatMap(m => m.listPrimitives())]) x.setExtras({});
  for (const m of root.listMeshes()) { const t = m.getExtras()?.targetNames; m.setExtras(t ? { targetNames: t } : {}); }
  const had = root.listExtensionsUsed().map(e => e.extensionName); for (const e of root.listExtensionsUsed()) if (/^(EXT_|KHR_mesh_quantization|KHR_texture_)/.test(e.extensionName)) e.dispose();
  const a = root.getAsset(); for (const k of Object.keys(a)) delete a[k]; a.version = '2.0'; a.generator = 'singapoly export_glb';
  { const used = new Set(meshes(doc).flatMap(n => n.getMesh().listPrimitives()).map(p => p.getMaterial())); for (const m of root.listMaterials()) if (!used.has(m)) m.dispose(); }
  await doc.transform(prune({ keepExtras: true, keepLeaves: false, keepAttributes: false, keepSolidTextures: true }), dedup());
  const total = () => meshes(doc).reduce((t, n) => t + n.getMesh().listPrimitives().reduce((s, p) => s + count(p), 0), 0), before = total();
  if (GOAL && before > GOAL * 1.05) {
    await doc.transform(weld()); const list = [...new Set(meshes(doc).flatMap(n => n.getMesh().listPrimitives()))];
    for (const p of list) { const n = count(p); if (n > 60) thin(p, Math.max(n * GOAL / before, 24)); } await doc.transform(prune({ keepExtras: true, keepAttributes: false, keepSolidTextures: true }));
  }
  for (const m of root.listMeshes()) for (const p of m.listPrimitives()) { compactPrimitive(p); const I = p.getIndices(), n = p.getAttribute('POSITION').getCount(); if (I) p.setIndices(own(I).setArray(n < 65535 ? new Uint16Array(I.getArray()) : new Uint32Array(I.getArray()))); }
  if (opt.short) { const done = new Set(); for (const m of root.listMeshes()) for (const p of m.listPrimitives()) for (const k of p.listSemantics().filter(k => k.startsWith('TEXCOORD_'))) { const a = p.getAttribute(k); if (done.has(a)) continue; done.add(a); const v = a.getArray(); if (v instanceof Float32Array && v.every(x => x >= 0 && x <= 1)) a.setArray(Uint16Array.from(v, x => Math.round(x * 65535))).setNormalized(true); } }
  await pictures(doc, id, told); await doc.transform(prune({ keepExtras: true, keepAttributes: true, keepSolidTextures: true }));
  const out = path.join(opt.out, id + '.glb'); await io.write(out, doc);
  const row = { id, triangles: Math.round(total()), from: Math.round(before), box: box(doc), bytes: fs.statSync(out).size, parts: meshes(doc).length, materials: root.listMaterials().length, pictures: told.maps, animations: root.listAnimations().map(a => a.getName()), shapes: [...new Set(root.listMeshes().flatMap(m => m.getExtras().targetNames ?? (m.listPrimitives().some(p => p.listTargets().length) ? [`${m.listPrimitives()[0].listTargets().length}`] : [])))], extensions: root.listExtensionsUsed().map(e => e.extensionName), had, notes: [...told], seconds: +((Date.now() - t0) / 1000).toFixed(1) };
  if (opt.log) fs.appendFileSync(opt.log, JSON.stringify(row) + '\n'); console.log(`${id}: ${row.triangles} triangles, ${(row.bytes / 1e6).toFixed(1)} MB, ${row.pictures.map(p => p[0].replace(id + '_', '') + ' ' + p[2] + (p[3] === 'bake' ? '*' : '')).join(', ')} (${row.seconds} s)${told.length ? '\n  ' + told.join('\n  ') : ''}`);
}
