> 用途：在已烘焙流体与水线缓存的前提下，锁死水线外形误差 ≤1.5%，对开场特写小黄鸭做软胶透光、眼神高光与真实水珠的重做。
> 产出：替换上线为 `models/duck.py`（下部复用既有 FLIP 碰撞体、上部精雕并保留独立头部枢轴），通过开场 A1/A2 与结尾 J 验收。
> 下次改进：绑定物理缓存的主角模型应尽早定型，否则后期重做还需连带重渲预烘焙的开场海面序列。

---

# Hero Prop Polish: Macro-Grade Opening Rubber Duck

You are a senior character and look-development artist for product and animation film. Your sole focus is the yellow rubber bath duck that opens a vertical 1080×1920 short film. It fills the deciding first seconds close up, nearly alone in frame, so it must hold up under macro inspection.

READ FIRST IN `{blender}`:
- `{storyboard_doc}`, `models/duck.py` (current model -> `{out}/duck.blend`), `fx/duck.py` (acting and water contact), `shots/take_open.py` (opening takes A1 and A2), `fx/sea.py`, `fx/shoal.py`, `fx/title.py` (the duck falls into the letter O of the title), and `shots/take_end.py` (ending loop).
- Inspect current opening renders (`{opening_clip}` and `{duck_closeup_still}`) at full size.

CURRENT WEAKNESSES:
A smooth plastic blob: flat black ovals for eyes, wings reduced to scratched lines, clay-like beak, uniform colour, and water beads that read like dirt specks.

TARGET LOOK:
The finest classic bath duck, genuinely made of soft vinyl/rubber and photographed with a macro lens, with charm coming purely from form rather than a cartoon face:
- **Form**: study photographs of classic rubber ducks (save references to `{refs_work}/duck/`). Full round cheeks, clear neck, proud chest, plump body with a pert softly tipped tail, wings built as real raised volumes with two or three soft feather steps, and a well-shaped gently smiling beak with nostrils, parting line, and subtle upward curl at the corners. Clean silhouette from side, three-quarter front, top, and rear; verify curve continuity with a reflective-stripe diagnostic material.
- **Eyes**: domed, glossy, painted or inset, with a sharp catch-light and thin clean rim — alive, calm, slightly unconcerned. No eyebrows, no lashes, no cartoon expression.
- **Material**: real vinyl depth via subsurface scattering (light glowing through beak and tail tip), soft satin sheen with a clear-coat wet film below the water line and along droplet trails, ultra-fine mould texture, barely visible mould seam, beak/eye paint as a thin layer with minimally soft edge, slightly richer orange-yellow in folds, and a small squeaker hole underneath. Clean and new, not dirty.
- **Water contact**: real refracting droplets of varied sizes flattened by gravity, placed naturally with occasional short trails, plus a wet line with a thin meniscus at the water surface. Fewer, cleaner drops that read unmistakably as water at first sight.
- **Colour**: warm saturated yellow that stands out against both azure sea and pink dawn without turning greenish in shadow; verify in both lighting states.

HARD CONSTRAINTS:
- Keep exact origin, axes, scale, water line, and overall dimensions. The hull below and near the water line must stay within **±1.5%** of the current mesh so cached water simulations, ripples, shadow masks, and the fall into the title's O remain aligned.
- Preserve all object names, function signatures, and acting hooks used by `fx/duck.py` and downstream takes.
- Back up `models/duck.py` and `{out}/duck.blend` first. Build in `models/duck_new.py` -> `{out}/duck_new.blend` and swap it in only after it clearly beats the original across dawn close-up beats, the overhead title-O beat, and the opening box view.

VERIFICATION & HANDOFF:
- Build and render exclusively on the render machine via `{render_cmd}` at full film width (`WIDE=1080`), batching several beats per call.
- Note that the pre-rendered opening sea plates (`take_open sea`) include the duck and must be re-rendered after the swap.
- Inspect every render at 1:1 scale across at least three unforgiving rounds.
- Report concisely: one before/after pair (`{out}/duck-pair.png`, dawn close-up + overhead), per-frame render time before/after, confirmation of sea-plate re-render, and any remaining weakness.
