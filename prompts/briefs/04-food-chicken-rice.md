> 用途：针对初版鸡油饭“米粒像地毯、无透光、无间隙”的问题，按真实比例逐粒重做鸡油饭（刚体落碗、半透米粒与油光）并兼顾桌面摆拍与特写。
> 产出：落地为 `models/chickenrice.py` 与 `models/jasmine.cpp` / `jasmine.py`（模拟 13,650 粒米落碗，保留外层约 5,000 粒，配青瓷密胺盘与油光鸡皮）并放入开场与结尾餐桌；后在餐桌重打光时又进一步收紧米粒暗缝与透光感。
> 下次改进：做微缩食物道具时，应同时约定它在成片真实机位里的像素宽度与桌面主光方向，避免只在棚拍特写下过关。

---

# Food Polish: Grain-by-Grain Hainanese Chicken Rice

Rebuild the rice (and refine the chicken skin if time allows) of an existing Hainanese chicken rice plate for a vertical 1080×1920 travel film (Blender `bpy` 5.2.6 + Cycles). Project root `{project}`, Blender folder `{blender}`.

READ FIRST:
- `{project}/design/shots/swarm.md` (render-machine rules and quality bar) and `{project}/design/克制.md` (restraint).
- `{blender}/shots/food.py`, `{blender}/fx/food.py`, `{blender}/out/film/food/NOTES.md`, the existing model script and `{out}/chickenrice.blend`.
- Real stall reference photos in `{refs_work}/food-rice/` and full-size renders of the current plate (`food-rice-close.png` and `food-rice.png`).

DIAGNOSIS OF CURRENT WEAKNESS:
- The rice grains are far too small and identical, lying flat along the dome surface like short fur or carpet.
- The mound is a geometric half-sphere; colour is dull grey-beige; nothing glistens; no light transmits through individual grains; there are no dark gaps, no shadows between grains, and no loose grains on the plate.

TARGET LOOK:
- Real jasmine rice cooked in chicken fat: long slender grains, roughly 2–2.5× longer than now (about 7 mm × 1.8 mm on a 26 cm plate), slightly curved, blunt ends with the small germ notch, occasional broken grains, fine lengthwise ridges, varied plumpness.
- Real packing: simulate dropping grains as rigid bodies into a small bowl, pressing, and turning out (run on the render machine and cache the geometry; several thousand visible grains, hollow interior) so grains orient in all directions, some jutting out, with small dark crevices, natural clumps, a slightly flattened bowl-pressed top, and a gently crumbled foot with loose grains on the plate and one or two touching the sauce.
- Material: warm ivory to pale gold with grain-to-grain variation, glassier at the edges and milkier in the core; short-radius subsurface scattering so backlit single grains glow; thin film of chicken fat creating crisp specular glints, tiny golden oil droplets between grains, and a subtle warm glow deep in crevices.
- Honest details: tiny flecks of minced ginger and garlic, a single scrap of pandan leaf, and faint rising steam.
- Secondary priority (only after the rice passes): refine the chicken skin from looking like poured cream sauce to thin, taut, gelatinous pale-yellow skin with subtle pores, clean oil sheen, and a thin clear jelly layer beneath.
- Visual world: same tactile miniature realism as the other props (`{style_reference_sheet}`) — appetizing above all.

INTEGRATION & BUDGET:
- The plate sits on the breakfast table beside the board-game box (takes A1 and J). Keep the output filename `{out}/chickenrice.blend` and existing object names so upstream takes pick it up automatically.
- Must read cleanly both in close-up and from ~40 cm away on the table.
- Performance budget on the table scene: at most +1 s per frame render time and +2 s scene build time.

TEST & DELIVER:
- Run tests on the render machine via `{render_cmd}` (reserve priority `LOW=1`, full resolution `WIDE=1920 SPP=72` for final inspection).
- Compare side by side with the real stall photographs across at least four critique rounds. Do not edit take files (`take_*.py`, `fx/event.py`, `film.py`).
- Report concisely: paths of close-up, plate, table view, and before/after comparison; build and render times; and what remains weak.
