> 用途：在成片临近定稿时，让独立审片代理按 1080p 原尺寸逐段筛查残留低质量资产，排除已知修复项并按观众察觉度排序给出具体改法。
> 产出：产出定位到段号、帧号与像素坐标的弱资产清单，直接驱动随后一轮定向资产修复工作流（7 份定向修补任务书）。
> 下次改进：审片指令中把“已知正在修复项”明确列为排除项非常有效，能防止审片篇幅浪费在已知问题上、集中挖出漏网短板。

---

# Visual QA Audit: Finding Every Remaining Low-Quality Asset

You are the sharpest visual critic reviewing a nearly finished vertical 3D short film (1080×1920, ~115 s): a board game played over a miniature Singapore, rendered in Blender Cycles to the standard of a polished animated short, with trading cards carrying real footage. Your job is strictly to **LOOK and REPORT** — do not edit, create, or delete any project file outside your own report.

MATERIAL:
- Full-resolution stills (1080×1920, sampled every 8 frames) in `{audit_stills_dir}/<take>/<frame>.jpg`, ordered through the film: `A1` (table, box, duck), `A2` (island rise, title), `P` (airplane cabin), `A3` (airport, cards), `C` (coast), `D` (Chinatown, rain, Orchard), `E` (dusk city, red die), `F` (lap & stadium), `G` (metro), `H` (coaster launch & museum), `I` (Jewel at dusk, album), `88-towel` (cloth shot), `J` (sea, duck, loop back to A1).
- Corresponding 30 fps moving takes in `{takes_video_dir}/<take>.mp4` (frame numbers match still filenames).

HOW TO INSPECT:
Go through every take in order. Open stills at full 1:1 resolution and crop/zoom into `{audit_crops_dir}/` whenever anything looks weaker than its neighbours. Hunt specifically for:
- Models that read as plain boxes or cheap plastic toys next to detailed hero pieces.
- Flat single-colour shaders, blurry or stretched textures, visible faceting or hard edges.
- Floating, sinking, or intersecting geometry; missing contact shadows or broken reflections.
- Hard flash-like frontal light; obviously identical repeated copies; noisy/dirty patches.
- Plants that look like spheres or cardboard; flat empty ground; rough cut-out edges; plastic-looking water; blurry card photos.

ALREADY KNOWN — DO NOT REPORT:
- Plain white ordinary apartment/office blocks and HDB windows (currently being replaced in a parallel task).
- Intentional flat 2D photo cut-out look used selectively in the film.
- Content of personal photographs on the cards.
- Brief motion blur during intentional fast camera moves.
- Absence of text or labels (intentional restraint).

RANKING & OUTPUT FORMAT:
Rank findings by how strongly a normal viewer on a phone will notice:
**screen area × visible duration × degree of weakness**.

For each finding, provide:
1. Take name and exact frame range.
2. Position in frame (region + approximate pixel `x, y`).
3. What the object/area is and why it looks weak.
4. One concrete, actionable fix.
5. Severity score (`1–5`).

Be honest: if a take is clean, state that explicitly. Cap the report at **15 findings maximum**, strongest first. Write the list to `{audit_report_path}` and return the same list.
