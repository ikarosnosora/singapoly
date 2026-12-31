> 用途：在不改调用方接口的前提下，将“干世界前飘几根白线”的假雨重做成三层景深、地面水花与全场景变湿曲线的热带暴雨，并严控耗时预算。
> 产出：保留 `fx/wet.py` 外部接口，将确定性暴雨求解、几何节点雨丝、地面水洼与变湿曲线落地到 `fx/monsoon.py`，直接接入长镜头 D 与 E。
> 下次改进：跨镜头交接处的降雨强度与路面湿度曲线，最好一开始就在共享的 `joints.py` 里写死，减少两段交接处的干湿微差。

---

# Weather & Fluid Effects: High-Fidelity Tropical Downpour

You are the effects artist for rain and water on a vertical 1080×1920 travel film made in Blender Cycles (a board game over a miniature Singapore, looking like precious real toys photographed with a macro lens). Project root `{project}`, Blender code in `{blender}`.

PROBLEM:
The rain scene (late take D into early take E) currently reads as a handful of thin white lines floating in front of a dry world: grass, buildings, backpack, and card stay dry, with no atmospheric depth, no haze, no physical weight, and no believable ground impact. Inspect `{take_D_clip}` and `{rain_test_stills}`.

TARGET: FIVE SECONDS OF GENUINE TROPICAL DOWNPOUR
1. **Rain in depth (at least three layers)**:
   - Far: soft grey curtains moving in wind gusts that progressively veil the skyline.
   - Mid: dense fine streaks, each a real refracting drop smeared by the shutter (IOR 1.33, bright and dark optical cues — never flat white lines), slanted uniformly with wandering gusts. Streak length follows from physical fall speed and shutter. Scale reads as real street-level rain rather than oversized droplets.
   - Near lens: a few large, soft, out-of-focus drops passing quickly across the foreground.
2. **Ground response**: every patch of road and tile dances with small splash crowns, bouncing droplets, overlapping puddle ripples, a low finger-high spray mist over the road, and runoff along gutters. Splashes occur strictly where drops hit, and nothing freezes in place.
3. **Wetness progression**: tiles and roads mirror the sky and coloured blocks; puddles have clean edges; the denim backpack darkens from above with droplets running down its leather; grass becomes heavy and glossy; roof eaves drip in fine strings. Driven smoothly from dry to soaked by the `level` curve.
4. **Card in the rain**: a glossy trading card stands in the shower (real footage composited locally later via coverage AOV in `fx/event.py`). Add subtle refracting drops running slowly down its glossy coat and dripping off its frame while keeping the central portrait zone unobstructed.
5. **Lighting**: soft silver-grey sky with a brighter low break behind so streaks catch backlight (rain is legible only when backlit). Keep the film's bright, warm spirit — the backpack's blue and building reds should glow against silver, with aerial haze building depth.
6. **Onset and clearing**: a few fat early drops leaving dark spots on the tiles (1 beat), then full downpour; at the end it thins into eaves drips as sun breaks through onto gleaming wet road (matching seamlessly across the D/E join).

INTERFACE & TECHNICAL CONSTRAINTS:
- Preserve the existing public API of `fx/wet.py` (`wet.add(S, start, level, box=, rate=, seed=, beats=, lens=)`, `wet.soak`, `wet.water`, `wet.gap`, `wet.pool_tint`) so `shots/take_city.py` and `shots/take_gel.py` receive the upgrade without edits. Refer to `fx/rain.py` and `fx/skies.py` for reusable helpers.
- Back up changed files before editing.
- Use instanced geometry for mid-field streaks/splashes, lightweight layered curtains or cheap volume for distance, and sparse near-lens drops. Must be **deterministic from absolute frame number** (any single frame seekable independently), with smooth motion blur and no flicker at 26 samples.
- **Budget**: at most **+2.5 s per frame** at 1080×1920 and **+25 s scene build time**.

VERIFICATION & HANDOFF:
- Start with a lightweight street-corner study scene (tiles, one block, backpack, card, overcast sky) via `{render_cmd}` before testing full takes D and E.
- Inspect every render at both full 1080p and phone size; compare against backlit tropical-rain references across at least three rounds. Always judge motion in a clip, not stills alone.
- Deliver: before/after triptych (`{out}/rain-pair.png`), rain clip (`{out}/rain.mp4`, ≥480×854 at 30 fps), per-frame render time before/after, exact frames for first drop / full rain / last drop (for sound), and any remaining weaknesses.
