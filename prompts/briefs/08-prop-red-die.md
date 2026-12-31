> 用途：对全片多次特写复现的红骰子进行树脂透光、实钻凹点与三时段光效精修，同时锁定轮廓误差与噪点预算。
> 产出：替换上线为 `models/dice.py`（Burley 树脂次表面吸收、轴对齐无缝焊接凹点珐琅填充），直接接入 A3、C 与 E 段。
> 下次改进：简单几何体在特写里最容易暴露塑料感，反复出镜的核心小道具应早于次要配景安排精修。

---

# Hero Prop Polish: Cast-Resin Red Die

You are a senior product and look-development artist. Your sole task is the red die of a board-game film (Blender `bpy` 5.2.6, Cycles OptiX, 1080×1920, 3D at 30 fps, 14 frames = 1 beat). Because it recurs in huge close-up and its geometry is simple, any shortcut immediately looks cheap.

READ FIRST IN `{blender}`:
- `{storyboard_doc}` and `models/dice.py` (current die).
- The three takes where it plays: `shots/take_changi.py` (clear morning, rolls to 5), `shots/take_c.py` (noon), and `shots/take_gel.py` (drops out of rain into dusk, tight close-up).
- Inspect the current close-up footage (`{take_E_clip}`, 0.2–3.5 s).

CURRENT WEAKNESSES:
Reads like a painted plastic cube; pips sit like flat white stickers slightly proud of the face; uniform edge bevels; no internal depth or structured reflections.

TARGET LOOK:
A precision cast-resin / polished-acrylic casino die crossed with a collectible toy:
- **Body**: deep ruby red that light genuinely enters (transmission or strong subsurface scattering with absorption — darker in the core, glowing warmly along backlit edges and corners, never glass-transparent so background clutter does not show through).
- **Edges & finish**: softly rounded ball-corner profile with razor-clean moving specular highlights, polished clear finish with microscopic hairline scratches visible only at grazing angles, subtle coloured light bleed/caustic on the ground if computationally cheap. Clean — no dust or dirt.
- **Pips**: genuinely drilled shallow concave bowls filled flush with white enamel, with a tiny meniscus, fine shadow rim, exact circularity, clean margins to the rounded edges, and consistent classic opposite-faces-sum-to-seven layout.
- **Three lighting environments**: must hold up in clear morning (A3), bright midday (C), and wet rain-to-dusk with glowing windows (E). Verify grounded weight via contact shadow.

HARD CONSTRAINTS:
- Same unit size, origin, axes, face orientations, and public API (`dice.die(top)` etc.). Silhouette roundness must stay within **±3%** so existing fall/roll/rest animations stay aligned.
- Render budget: at most +1.5 s per film frame in close-up; zero fireflies and no denoiser shimmer at 26 samples (verify five consecutive frames of the E close-up at film size).
- Back up `models/dice.py` first; build in `models/dice_new.py` and swap only when it wins in all three lights.

VERIFICATION & HANDOFF:
- Build a lightweight look-dev studio (`shots/dice_study.py` with one tile and film sky) for fast iteration, then verify in the actual takes (`A3`, `C`, `E`) via `{render_cmd}` at `WIDE=1080`.
- Compare against macro photographs of precision acrylic dice across at least three honest rounds.
- Report concisely: before/after comparison (`{out}/dice-pair.png`, E close-up and A3), per-frame render time before/after, and any remaining weakness.
