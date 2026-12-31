> 用途：将 H 与 I 前半段重构为无剪辑的“鱼尾狮嘴→艺术科学馆花心虫洞→星耀瀑布”过山车长镜头，约定最大侧倾角与四个清晰瞬间。
> 产出：落地为 `shots/take_bay.py`、`shots/ride.py` 与 `shots/flight.py`；后续按审片改为先倒退出狮口再 180° 转身，终版升至真 60 fps 并配合玻璃穹顶分层合成（`dome.py`）。
> 下次改进：高速穿行镜头用 30 fps 极易显抖，过山车段落最好从一开始就按真 60 fps 渲染并共用一条跨段相机曲线。

---

# Long Take Staging: Continuous Water-Coaster Ride Across Two Takes

You are the staging and camera-animation artist on a vertical 1080×1920 3D film (Blender `bpy`, Cycles, 3D at 30 fps, 14 frames = 1 beat). Project root `{project}`, Blender folder `{blender}`.
Your scope: take `H` (`shots/take_bay.py`, 8 beats) and take `I` (evening section of `shots/take_changi.py`, 15 beats), staged as **one uninterrupted ride without a cut**.

READ FIRST:
- `{project}/design/shots/swarm.md`, `{project}/design/克制.md`, `{storyboard_doc}`, `{blender}/shots/joints.py`.
- Both take files (`take_bay.py`, `take_changi.py`), `shots/jewel.py`, `models/jewel_inside.py`, the Merlion fountain setup, and the ArtScience Museum model.

CONCEPT:
A theme-park water ride where the viewer **is** the water — launched from the Merlion's mouth, arcing over Marina Bay, plunging into the centre of the ArtScience Museum as a seamless wormhole, and emerging directly out of Changi Jewel's indoor waterfall. No game pieces and no cards appear during the ride itself.

BEAT-BY-BEAT CHOREOGRAPHY:
- **H 0–1**: emerging from the black end of take G inside the Merlion's throat (build a dark, wet glazed tunnel inside the take module with rushing water); daylight ahead at the mouth grows rapidly as teeth/lip flash past.
- **~H 1**: burst into bright daylight through a rim of droplets; Marina Bay opens up as we fly along a true ballistic throw alongside the water jet, transitioning into loose droplets.
- **H 1–4**: weightless crest near the apex — nearly still — executing a banked roll to reveal the ArtScience Museum directly beneath: white lotus petals ringed by water with the round central oculus waiting below. Hold this promise of the drop cleanly (~0.6 beat) so the viewer reads it immediately.
- **H 4–6.5**: accelerating dive straight down into the centre as white petals rise past on all sides.
- **H 6.5–8 → I 0 (wormhole join)**: the oculus acts as a portal — inside it, falling water and Jewel's violet evening light are already visible; passing through a ring of water, we emerge directly from Jewel's roof opening alongside its Rain Vortex. **Identical camera velocity on both sides of H/I, zero white/black flash, zero cut.** Clear blue day of H transitions to evening dusk of I strictly inside the portal.
- **I 0–4.5**: plunge beside the waterfall into the coaster valley, banking half to three-quarters of a turn around the vortex (terraced forest, passing Skytrain timed into view, dusk light through the glass dome), decelerating smoothly out through the glass without intersecting a steel beam, settling beside the shoe and backpack on their tiles.
- **I 4.5–15**: quiet emotional landing — one calm trading card (`{duo_photo_card}`, open ~beats 6–10.5) while the two pieces only breathe; once the card folds shut, the toy airplane enters, flies into orange evening clouds while both pieces watch (~3 beats), and soft cloud closes across frame to white for the handoff to the ending.

COMFORT & CLARITY RULES:
- Banked horizon tilt must stay comfortable (never beyond ~50°); all accelerations and decelerations must be C2-smooth; lens tracks the velocity vector.
- Motion blur is active, yet the four anchor images — daylight mouth, crest over the lotus petals, violet-lit oculus, and indoor vortex with passing Skytrain — must remain sharp enough to read at a glance.
- Motion-versus-stillness rule: during high-speed camera motion, keep background distractions calm.

EXECUTION & VERIFICATION:
- Back up edited files before changing; leave the morning `A3` section of `take_changi.py` untouched. Do not modify shared model files (place new local geometry such as the throat inside your take module).
- Validate the spline cheaply first (numeric speed/curvature printout, wireframe or 200 px tests) before full renders via `{render_cmd}` (batch 20–30 beats per call; respect the render queue).
- Inspect neighbouring frames closely at the mouth exit, oculus portal, and H/I seam.
- Report in ≤15 lines: beat-by-beat visuals, exact 60 fps sound-hit frames (throat, burst, crest, drop start, portal, roof exit, Skytrain pass, glass exit, card open/close, airplane, white), film-size seconds per frame, and remaining weak spots.
