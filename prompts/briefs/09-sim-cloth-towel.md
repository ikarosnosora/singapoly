> 用途：在带刺物体上用真实布料模拟薄棉布的披挂与运动，并逐帧烘焙以兼顾随机抽帧与动态模糊。
> 产出：落地为 `models/towel.py`（对比四种披挂方式后择优预烘焙成 `.npz` 缓存）与对应镜头脚本。
> 下次改进：布料烘焙与镜头节奏强耦合，任务书里把烘焙脚本写成独立可复现命令，方便后期调整拍数时重烘。

---

# Cloth Simulation: Thin Cotton Cloth Over a Spiky Object

You are a modeller and simulation artist with strong cloth-simulation craft, working on a miniature-Singapore board-game film (Blender `bpy` 5.2, Cycles). Project root `{project}`, Blender folder `{blender}`. Quality bar: studio short, tactile miniature seen close in low light under a single overhead lamp.

READ FIRST:
- `{project}/design/克制.md`, `{storyboard_doc}`, `{blender}/shots/README.md`, `{blender}/film.py`, `{blender}/models/pieces.py`, `{blender}/kit.py`.
- Inspect real plain-weave cotton reference photos in `{refs_work}/cloth/`.

NEW FILES ONLY:
- `{blender}/models/towel.py` (baked cloth vertex cache under `{out}/towel/`).
- `{blender}/shots/towel.py` defining shot `88-towel` (`light=None`, single overhead lamp). Do not modify shared files (`film.py`, `pieces.py`).

SPECIFICATION:
1. **Thin cotton fabric**: real aspect ratio of a thin, many-times-washed plain-weave cotton cloth — slightly off-white, selvedge on long sides, sewn hems on short sides, faint folding creases. Woven texture must hold up at film resolution (subject ~300 px tall), with slight translucency under the lamp and visible hem thickness. Not plastic, felt, or a heavy sheet.
2. **Collision body & draping**: drop via real cloth simulation onto a collision body built directly from the spiky object's surface support points. Spikes should register through the cotton as subtle rows of bumps catching the fabric while corners hang unevenly. Test at least three drape orientations (square, crooked corner-forward, and wrap-like) and pick the clearest silhouette in low light.
3. **Run-up & per-frame bake**: simulate the cloth against the animated collision body with a settling run-up, then bake per-frame vertices into a compact `.npz` cache so rendering is deterministic under random seeking (including pre/post handle frames) with accurate motion blur and zero solver dependency at render time. Zero jitter, zero spike poke-through, zero floor intersection.
4. **Lighting & budget**: the white cotton is the brightest element — preserve fold detail without clipping, keep blacks clean, and keep per-frame render time within budget under GPU queue and memory limits.

VERIFICATION & HANDOFF:
- Run tests via `{render_cmd}` (stills + full strip, respecting GPU queue and memory limits; no final renders).
- Inspect full-size stills and the strip frame by frame: natural cotton swing and settle? Clean silhouette in low light? Zero poke-through?
- Report: paths of best stills, strip, and preview video; exact 60 fps film frame numbers for motion cues; per-frame render time; and remaining weak spots.
