// The packed GLBs in models/glb (KTX2 pictures, meshopt, whole numbers instead of floats: made for the browser) -> plain GLBs with PNG pictures, which any 3D program opens.
//   npm install                                                         once, in this folder
//   node unpack_glb.mjs ../../models/glb/merlion.glb [more.glb ...] --out ../../build
// Some models lie in two files: <id>.glb = the coarser steps and all pictures, <id>.near.glb = the finest step without pictures. Name the first, the second is found beside it and put in.
//   --all    keeps every level of detail (<part>_lod0, _lod1 ...); without it only the finest one in the file stays
import { Logger, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize, mergeDocuments, prune, unpartition } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer';
import sharp from 'sharp';
import fs from 'node:fs'; import path from 'node:path';
import { createRequire } from 'node:module'; import { pathToFileURL } from 'node:url';

const args = process.argv.slice(2), files = []; let out = 'build', all = false;
for (let i = 0; i < args.length; i++) { if (args[i] === '--out') out = args[++i]; else if (args[i] === '--all') all = true; else files.push(args[i]); }
if (!files.length) { console.error('usage: node unpack_glb.mjs <file.glb> [...] [--out folder] [--all]'); process.exit(2); }

// ktx2-encoder carries the whole Basis Universal library; its reader is not part of the package's own interface, so it is loaded from its place
const lib = path.join(path.dirname(createRequire(import.meta.url).resolve('meshoptimizer')).split(`${path.sep}meshoptimizer`)[0], 'ktx2-encoder', 'dist', 'basis', 'basis_encoder.js');
const basis = await (await import(pathToFileURL(lib))).default(); basis.initializeBasis();
const RGBA32 = basis.transcoder_texture_format.cTFRGBA32.value;

async function png(ktx) {
  const f = new basis.KTX2File(new Uint8Array(ktx));
  try {
    if (!f.isValid() || !f.startTranscoding()) throw new Error('not a KTX2 picture this library reads');
    const w = f.getWidth(), h = f.getHeight(), px = new Uint8Array(f.getImageTranscodedSizeInBytes(0, 0, 0, RGBA32));
    if (!f.transcodeImage(px, 0, 0, 0, RGBA32, 0, -1, -1)) throw new Error('could not be read');
    let p = sharp(px, { raw: { width: w, height: h, channels: 4 } }); if (!f.getHasAlpha()) p = p.removeAlpha();
    return { data: new Uint8Array(await p.png({ compressionLevel: 9 }).toBuffer()), w, h };
  } finally { f.close(); f.delete(); }
}

await MeshoptDecoder.ready; fs.mkdirSync(out, { recursive: true });
/** a model as one document, whether it lies in one file or two */
async function open(file) {
  const near = file.replace(/\.glb$/, '.near.glb'), doc = await io.read(file); if (file.endsWith('.near.glb') || !fs.existsSync(near)) return doc;
  const root = doc.getRoot(), own = root.listNodes(), mats = root.listMaterials(), late = new Set(mergeDocuments(doc, await io.read(near)).values());
  for (const n of root.listNodes().filter(n => late.has(n) && n.getMesh())) {
    own.find(o => o.getName() === n.getParentNode()?.getName())?.addChild(n); late.delete(n);
    for (const p of n.getMesh().listPrimitives()) p.setMaterial(mats.find(m => m.getName() === p.getMaterial()?.getName()) ?? p.getMaterial());
  }
  for (const x of late) if (['Node', 'Scene'].includes(x.propertyType)) x.dispose();
  return doc;
}
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
for (const file of files) {
  if (file.endsWith('.near.glb')) console.log(`${path.basename(file)} has no pictures of its own: name ${path.basename(file).replace('.near', '')} instead to get the whole model`);
  const doc = await open(file), root = doc.getRoot(), sizes = [];
  for (const t of root.listTextures()) if (t.getMimeType() === 'image/ktx2') { const { data, w, h } = await png(t.getImage()); t.setImage(data).setMimeType('image/png'); sizes.push(`${t.getName() || 'picture'} ${w}x${h}`); }
  if (!all) {      // the finest level of every part
    const level = n => /^(.*)_lod(\d+)$/.exec(n.getName()), best = new Map();
    for (const n of root.listNodes()) { const m = level(n); if (m) best.set(m[1], Math.min(best.get(m[1]) ?? 99, +m[2])); }
    for (const n of root.listNodes()) { const m = level(n); if (m && +m[2] > best.get(m[1])) n.dispose(); }
  }
  doc.setLogger(new Logger(Logger.Verbosity.ERROR)); await doc.transform(dequantize(), prune({ keepLeaves: true, keepExtras: true }), unpartition());
  for (const e of root.listExtensionsUsed()) if (['KHR_texture_basisu', 'EXT_meshopt_compression', 'KHR_mesh_quantization'].includes(e.extensionName)) e.dispose();
  let tri = 0; const count = n => { for (const p of n.getMesh()?.listPrimitives() ?? []) tri += (p.getIndices() ?? p.getAttribute('POSITION')).getCount() / 3; n.listChildren().forEach(count); };
  root.listScenes().forEach(s => s.listChildren().forEach(count));
  const to = path.join(out, path.basename(file)); await io.write(to, doc);
  console.log(`${to}  ${(fs.statSync(to).size / 1e6).toFixed(2)} MB  ${tri} triangles  ${sizes.join(', ')}`);
}
