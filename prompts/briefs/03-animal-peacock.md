> 用途：否决卡通塑料版和金属棋子方案后，以三枚核心棋子同框对照为硬验收标准，重做微缩真实质感的蓝孔雀。
> 产出：落地为 `models/peacock.py`（支持 `rest`/`fan` 双姿态、头部与冠羽独立动画、无外部贴图）与三枚棋子同框审片镜头，确立全片“同一盒物件”资产验收标准，后接入长镜头 C。
> 下次改进：任何新增动物或道具从第一份任务书起就应强制附带与核心棋子并排同光的对照镜，省掉先试卡通和金属版本的返工。

---

# Animal Rebuild: Realistic Miniature Peacock Matching the Core Pieces

Make a blue peacock (*Pavo cristatus*) as a game piece in the exact visual world of the film's three core pieces. Project root `{project}`, Blender folder `{blender}`.

READ FIRST:
- `{project}/design/克制.md` (restraint) and `{project}/design/shots/swarm.md` (render workflow; use `LOW=1` for reserve-priority renders).
- `{blender}/models/pieces.py`, `{blender}/models/durian.py`, and `{blender}/fx/skin.py` (how the shoe, backpack, durian, and their round ivory-and-gold bases are constructed and shaded).
- Full-size reference frames of the approved visual bar: `{ref_still_coast}`, `{ref_still_rain}`, and `{ref_still_station}`.

CONTEXT:
The first animal set (`models/zoo_*.py`) did not match the quality or tactile finish of the three core pieces, and an alternative metal-token look was rejected. The target is the exact style of the core pieces: real objects made small, standing on a round ivory base with a brushed gold rim.
- What defines the core pieces: the shoe has knit, foam, scuffed rubber, and real thread laces; the backpack has denim weave, waxed leather, stitches, and brass; the durian has individual thorns with colour variation from tip to valley and a woody stem — no face. Rich fine detail close up, clean silhouette from afar, natural colours slightly cleaner than life, soft daylight.
- What failed in the old animals: smooth vinyl bodies, repeated identical scale/feather plates, glossy cartoon eyes, and toy proportions.

WHAT TO BUILD:
A real blue peacock shrunk to piece scale. Study multi-angle photographs of real birds first (store references and sources in `{refs_work}/peacock/`).
- True anatomy, proportions, and weight balanced on two scaly feet with claws.
- Small real dark eye with eyelids and wet catch-light; bare white facial skin with fine wrinkles; crest of thin shafts with fan tips.
- Neck feathers built as thousands of overlapping barbed feathers shifting from blue to green with viewing angle (thin-film or anisotropic coloured sheen driven by feather direction — no flat paint).
- Scalloped bronze-green back, barred wings, brown primaries, and a train of long loose feathers with separate barbs and eyespots, each slightly varied in size, twist, and spacing.
- Two poses: `rest` (carried train) and `fan` (displayed fan with real layering, gaps, and backlit translucency).
- Feathers built as geometry or instanced cards with clean alpha and normals, and curves for barbs near the lens. Soft edge against the sky, no plastic outline. Nothing cute added: no smile, no lashes. Someone viewing it should pause for a second wondering if it is real, just like the durian.

DELIVERABLES:
1. `{blender}/models/peacock.py`: `build(pose='rest'|'fan')` returning a piece on the shared round base in the same size class as the other pieces, instancing-friendly, build time under 5 s.
2. `{blender}/shots/peacock.py` rendering three 1080×1920 stills:
   - `peacock-line`: set, lighting, and camera matching the reference street shot, placing the peacock in one row beside the shoe, backpack, and durian on neighbouring tiles.
   - `peacock-close`: half-figure resting close-up.
   - `peacock-fan`: displayed fan from the front, slightly from below, against the sky.
3. Compare `peacock-line` side by side with the reference street shot: does it belong in the same box? Check detail density per centimetre, roughness range, and light response across several honest critique rounds.
4. A short motion test (2 beats at 30 fps): two brief head looks and a subtle breath through the neck feathers.

Edit only your new files; leave existing zoo files untouched. Report concisely: image paths, motion-test clip, build and render times, and what is still weak.
