> 用途：按开场俯拍桌面上仅约 300 像素宽的实际机位，重排咖椰吐司叠放角度与夹层反差，使其俯视半秒可辨。
> 产出：更新 `models/kayatoast.py` 的吐司叠放与夹层结构，保留 `toast` 组名不变，直接接入开场与结尾餐桌。
> 下次改进：所有摆在场景里的道具都应在第一轮就用成片真实机位和目标分辨率验收，而非仅用平视棚拍图判断。

---

# Food Staging: Overlapping Kaya Toast Readable at 300 px Top-Down

You are a senior food modeller (Blender `bpy` 5.2.6, Cycles OptiX). One narrow task: rebuild the kaya toast inside an existing kopitiam breakfast set so it reads immediately from the film's steep top-down camera.

FILES IN `{blender}`:
- `models/kayatoast.py` (builds cup, soft-boiled eggs, and toast -> `{out}/kayatoast.blend`; toast section starts at `Toast • side plate`).
- `fx/food.py` (how dishes are placed into takes) and `shots/take_open.py` (`breakfast()`).
- Reference views: `{opening_clip}` and `{opening_still}`. From the steep overhead angle of the opening table, the toast plate occupies only ~300 px across in the upper-right corner of the 1080×1920 frame, where the current flat layout is unreadable.

TARGET:
- Two toasted halves (as a kopitiam serves them) laid staggered and overlapping: the upper half rests across the lower one, rotated ~15–25° and tilted so the overhead camera sees both the crisp grilled brown top (with char lines) and the open long side displaying the layers: bread, glossy green-golden kaya jam swelling slightly at the cut, and a thick cold pale-yellow butter slab sticking out slightly and beginning to melt at one corner.
- Shift the top bread slice slightly back over its filling if needed so a generous band of kaya and butter faces the camera — that band is what makes it legible.
- Strong value contrast: dark toasted crust edges, light crumb, green-gold kaya, pale butter. Must read as kaya toast within half a second at 300 px wide from above.
- Real physical contact: upper slice resting honestly on the lower slice and plate (no floating or interpenetration), crumbs on the porcelain, soft contact shadows.
- Preserve existing tactile material level, plate geometry, scale on the table, and part naming (`toast` group, so `fx/food.part(..., 'toast')` continues working without breakage). Leave the kopi cup and soft-boiled eggs untouched.

WORKFLOW & VERIFICATION:
- Back up `models/kayatoast.py` and `{out}/kayatoast.blend` before editing.
- Build and render only on the render machine via `{render_cmd}`: rebuild the model, then render the actual opening table shot at film width (`WIDE=1080`) across several beats.
- Judge strictly inside the real overhead opening frame at 1:1 scale, not in a beauty close-up. Iterate two to three rounds.

REPORT:
- One before/after crop pair (`{out}/toast-pair.jpg`) taken from the actual opening table view, plus any remaining weak points.
