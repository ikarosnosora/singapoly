> 用途：修正早餐桌的光源方向和材质，同时锁死首尾循环一致性。
> 产出：重构 `take_open.py` 的 `table_scene()` 与早餐质感，使 A1 首帧与 J 末帧共享同一桌面光影；最终成片尾首循环像素均差仅 0.76/255。
> 下次改进：首帧决定观众是否停留，主光方向与接触阴影应在开场第一轮就按静物摄影标准定稿，而不是在默认均匀漫反射下先赶动画。

---

# Lighting & Look-Dev: Photographic Kopitiam Breakfast Table (Loop Frame 0)

You are the lighting and material artist responsible for the first and last image of a vertical 1080×1920 travel film in Blender Cycles. Project root `{project}`, Blender folder `{blender}`.

THE FRAME:
A yellow breakfast table viewed from above: a 1990s-style board-game box (`SINGAPOLY`), a kopitiam breakfast set (kopi in a floral porcelain cup, kaya toast, soft-boiled eggs), and a plate of Hainanese chicken rice. This is frame 0 of the film, its cover state, and its final frame (the film loops seamlessly between take A1 and take J). Both takes share `table_scene()` in `shots/take_open.py`, with props in `fx/food.py` and `models/`, and light presets in `fx/skies.py` / `film.py`. Inspect `{opening_clip}`, `{ending_clip}`, and `{review_still}`.

PHYSICAL ROOT CAUSES OF WHY IT LOOKS FAKE TODAY (verify and expand):
1. **Unbelievable lighting**: uniform fill from every direction, no clear direction or time of day. Shadows turn into glowing orange-yellow halos around plates (over-saturated bounce / SSS / coloured fill) instead of darkening underneath; missing tight dark contact shadows under cup, plates, and box make everything look pasted on and floating. Even the 5 cm-tall box casts almost no shadow.
2. **Digital-looking box lid**: flat uniform colours, no paper grain, no satin varnish sheen, no light falloff across the surface, razor-sharp edges, glowing plastic-like red sidewalls, and printed shadows under the artwork while the physical box itself casts none.
3. **Featureless table**: reads as an empty colour gradient rather than a physical tabletop surface.
4. **Weak prop surfaces**: ceramics lack glaze, rim thickness, and crisp window reflections; metal spoons tint light blue; kopi shows a hard geometric wedge reflection; toast reads as textured brown block and butter as plastic; yolks lack wet gloss; rice reads as dull grey-brown straw; chicken skin looks matte; the melamine plate looks like a flat disc.

TARGET LOOK:
A photograph from a food or design magazine — late morning in a bright kopitiam:
- **Lighting**: one clear directional warm-white key light (large window from upper left). All shadows fall consistently to the lower right — crisp and dark right at contact, softening with distance, cooler and neutral in the shade. Minimal fill so forms read round. Optional gentle drift of window-bar or foliage shadows at the edge of frame (matching the film's rule: when the subject is still, subtle background motion keeps the frame alive). Keep the bright, joyful yellow palette — make it **real**, never dark or moody.
- **Surfaces**: painted or laminated tabletop with subtle micro-structure, faint wear, and soft sheen; 1990s printed-paper board-game box with paper grain beneath thin varnish, slightly rounded folded edges, real lid-to-base gap, and directional falloff; glazed porcelain with soft window reflections; glistening wet egg yolks; crisp toast with crumbs and melting butter; dark glossy kopi with thin foam ring; warm glistening translucent rice; glossy tender chicken skin; real stainless steel. Gentle edge depth of field permitted; keep the box sharp.

HARD CONSTRAINTS:
- Keep camera, composition, prop placement (zero interpenetration), set dimensions, box print artwork, lid motion, sea inside the box, steam, and timing intact.
- **Loop parity**: frame 0 of A1 and the final frame of J must match identically in lighting and surface state.
- **Sea-plate continuity**: lighting changes on the table must not break the visual match into the separately rendered sea plates when the camera dives into the open box (verify A1 beats 1.4–3.5).
- **Budget**: at most **+2.5 s per frame** at 1080×1920, 26 samples, zero flicker, zero fireflies.
- Back up edited files (`shots/take_open.py`, `fx/food.py`, breakfast models) before modifying; keep files runnable at all times for concurrent renders.

VERIFICATION & HANDOFF:
- Build a lightweight table-only study first via `{render_cmd}` to compare four lighting setups on one contact sheet, then test full `A1` and `J` frames at `WIDE=1080`.
- Judge at both 1080p and phone size across at least three rounds: photograph or computer?
- Deliver: full-resolution before/after pair (`{out}/table-pair.png`), loop-seam check (`J` last vs. `A1` first), per-frame render time before/after, and any remaining weak points.
