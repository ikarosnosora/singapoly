> 用途：将地标之间“白盒配平黄条”的普通背景楼重做成有凹窗、浅室内和差异化暖光的真实新加坡街区建筑，并锁死显存与帧时预算。
> 产出：落地为 `models/fabric.py`（结合 `facade_soup.py` 与程序化 8 列室内灯效图集，保持既有 `fab.*` 命名、位置、高度和实例化结构不变）。
> 下次改进：背景街区楼在搭城初期就应压低反照率（0.55–0.75）并加入浅室内结构，避免到成片审片阶段才连带重渲多段长镜头。

---

# Ordinary Buildings: Living Windows Instead of White Boxes

You are a master model maker working on a 3D travel film (Blender 5.2 Cycles, vertical 1080×1920, a board game over a miniature Singapore). Review of the dusk city showed that the ordinary buildings between the landmarks look low-fidelity: white boxes with flat yellow rectangles for windows, especially visible behind the game pieces at dusk and in the rain. Rebuild them cleanly without disturbing the city layout.

READ FIRST: `{project}/design/shots/swarm.md` (render-machine workflow and concurrency rules), `{project}/design/克制.md` (restraint), `{blender}/kit.py`, `{blender}/models/orkit.py`, `{blender}/models/facade_soup.py` (fast chamfered facade geometry used for the hero towers), `{blender}/models/fabric.py` (your target file), and `{blender}/assemble.py` (city assembly and how window lights come on at dusk and night).
Inspect `{review_sheet}` at full size: dusk views behind the die, shoe, and backpack; the rain street; and the dusk apartment block with flat yellow bands.

YOUR FILE: only the small buildings in `{blender}/models/fabric.py` — `block(...)` with its styles and the masters built from it (objects named `fab.*`). Back up the file first.

MUST STAY:
- Every public function called by other modules (`roads`, `greens`, `ribbon`, `road_dist`, `KEEP`, `build`, etc.).
- Object names (`fab.*`), every position, rotation, footprint, and total height (other scripts clear, hide, measure, and light them by name and size).
- Building count and linked duplicates. Nothing in the city layout moves.
- Overall mood: light, warm, precise miniature that never draws the eye away from the game pieces.

MUST CHANGE:
- Base the architecture on real ordinary Singapore buildings (gather reference photos into `{refs_work}/fabric/`): four-to-six-storey walk-up flats with balconies, 1960s–80s corner shop-and-office blocks with sunshade fins and AC ledges, small modern offices with curtain walls and planted terraces, low commercial podiums, and school-like blocks with open corridors.
- Build at least 8 clearly distinct masters distributed with a fixed seed so neighbours differ.
- Facade depth: windows set back in real reveals, frames and mullions, slab edges, parapets, drip lines, ledges with AC units, sunshades, stairs with ventilation blocks, ground-floor awnings, and real roof furniture (water tanks, lift houses, vents, solar panels, pipes, planters) — all soft-edged like a precise miniature.
- Materials: fine plaster with subtle wear and rain marks under ledges, tinted glass reflecting the sky, aluminium, terracotta, muted local pastels, varying roughness. No pure white: keep wall albedo around 0.55–0.75 so facades do not glare in sunlight.
- Dusk and night windows are the main goal: NO flat uniform yellow. Behind the glass, place shallow rooms (back wall, ceiling lamp, half-down blinds, curtains, shelves, plant silhouettes) as light geometry or a recessed atlas. About 35–50% of windows lit, each with its own colour temperature (2700–4200 K) and intensity (some dim, a few cool), brightest near the ceiling lamp and falling off downwards; unlit windows reflect the sky. By day almost no interior glow — dark glass with depth. Preserve the film's existing day-to-night window switching mechanism (`set_night` / material hooks); report if any hook needs a one-line update elsewhere, and do not edit other files yourself.
- Budget: near masters under ~60,000 triangles, shared across instances; far copies may use a lighter variant. The entire family must add no more than 1.5 GB VRAM and no more than 5% render time.

VERIFICATION:
- Render with the film's own lighting via `{render_cmd}` (never on the local laptop): test takes at dusk, rain, and night beats at full width (`WIDE=1920`).
- Compare old vs. new side by side at full size. Someone who knows Singapore should recognise the blocks, while the game pieces still read first. Do two or three rounds of self-critique.
- Work in a side copy (`models/fabric_new.py`) and swap into `models/fabric.py` atomically only once tests pass, because other render jobs read the live tree.

DELIVER:
- A side-by-side before/after contact sheet of all test beats.
- Per-frame render time (old vs. new) and VRAM impact.
- Any single-line hook needed in another file, and any remaining weak spots.
