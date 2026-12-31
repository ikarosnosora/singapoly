> 用途：要求先交半页物理方案再动手，用频谱海面、波浪耦合与 GPU 局部 FLIP 槽替换塑料感公式水，并按微缩浴缸尺度做可随机抽帧的流体缓存。
> 产出：先交 `pipeline/blender/sim/plan.md` 与测试记录，在云端 GPU 上完成 216 万粒子、225×225×86 压力网格的 `sea6` 烘焙（预热后烘焙一次 17.9–25.6 秒，不含首次编译和碰撞体导出；显存峰值 3.27 GB），落地为 `fx/sea.py` 并用于 A2 与 J。
> 下次改进：先方案、再一小时内出粗模动效的节奏极稳；同时应尽早锁定开场拍数，避免因镜头时长变化而重烘两套缓存。

---

# Fluid Simulation: Miniature Sea, Duck Wake, and Island Breakthrough

You are the water simulation TD on a vertical 1080×1920 travel film (Blender `bpy` 5.2.6, Cycles/OptiX, 30 fps 3D): a board game over a miniature Singapore. Think through the physics first, then build.

PROBLEM:
The current water uses formula ripples and hand-built spray strands (`fx/duck.py`, `models/island.py`). Acceptable while still, it reads as plastic in motion — especially when the island erupts from below. Replace it with genuine physical fluid simulation: thin tearing sheets, varied droplets, transient foam, water draining off porous sand, wet sand darkening, and a real wake coupled to the floating bath duck.

SHOT & TIMING:
Dawn sea: a yellow rubber duck drifts slowly; subtle surface rings swell; it stops and looks down; the island rises beneath it, launching it upward; water cascades off sand and turf while the shoreline settles into gentle waves; the city rises. Keep exact 60 fps beat cues (ripple 56, stop 62, look 68–83, bump 84, lift-off 90, exit 100, city rise 112).
Build cleanly isolated modules — `{blender}/fx/sea.py` plus solver scripts in `{blender}/sim/` — and prove them in your own test shot `{blender}/shots/sea.py` (`sea-6`) without editing `fx/duck.py`, `shots/changi.py`, or `models/island.py`. Provide exact integration lines in your handoff.

PHASE 1 — HALF-PAGE PLAN (`{blender}/sim/plan.md`):
Design the solver stack for miniature scale before coding:
- Directional spectrum ocean (FFT / Tessendorf including capillary wavelengths for close-up miniature ripples) for the open sea.
- High-resolution GPU surface-wave solver with gravity-capillary dispersion for the duck's wake, incoming rings, and shore reflections (two-way heave coupling with the floating hull).
- Local 3D FLIP/APIC (or MLS-MPM) tank for the island breakthrough, driven by the animated terrain collider, with surface tension and narrow-band particles.
- Transient whitewater (spray, foam, bubbles) from air entrainment and crests; smooth anisotropic particle level-set meshing so sheets stay thin and glassy rather than lumpy.
- Seamless blend between the 3D tank and the open spectral sea; wetness and drying contact maps on sand, grass, tiles, and duck.
- Solver environment: GPU with 32 GB VRAM (e.g., Warp, Taichi, CuPy/CUDA, or Blender's built-in OpenVDB/Mantaflow); install any PyPI solver packages into an isolated `{sim_venv}` rather than Blender's venv. Cache compact per-frame meshes/VDBs to `{sim_cache}` so rendering stays solver-free and deterministic under random seeking.

AESTHETIC & SCALE:
- Miniature bath-toy scale: the sea feels centimetres deep. Surface tension dominates — quick round drops and thin glassy sheets, never stormy ocean surf.
- Clear turquoise water over sand, dark pink-reflected water at dawn, light transmitting through thin sheets, delicate fast-fading foam.
- Restraint (`design/克制.md` and `design/shots/竖屏.md`): beauty over volume; the rising water must never obscure the duck's lift-off. Zero popping, zero inter-frame flicker, zero visible simulation boundary. Must also read cleanly when played in reverse at double speed (used at the ending).

CONSTRAINTS & VERIFICATION:
- Run all simulation and rendering on the remote GPU (`{render_cmd}` / `{cloud_cmd}`), binding CPU threads (`taskset`, `OMP_NUM_THREADS=4`) and capping solver VRAM at ≤12 GB so concurrent render lanes stay healthy. Render-time budget: at most +10 s per film frame over the baseline.
- Study real slow-motion tabletop water footage (save references to `{refs_work}/water/`).
- Deliver a rough breakthrough clip quickly to verify silhouette and timing, then refine until photographic.
- Report: output paths, exact reproduction commands, integration diff, solver and per-frame render times, and known limitations.
