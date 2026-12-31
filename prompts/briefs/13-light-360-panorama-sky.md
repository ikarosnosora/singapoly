> 用途：因全片由 85 个固定机位重构为可自由旋转的长镜头，将旧版屏幕空间云天改为 360° 世界空间环绕全景云天并支持镜头内跨时段渐变。
> 产出：落地为 `fx/panorama.py`（12288 宽半浮点环绕云图、16 组云团、7 种时段、云端原子缓存及后期追加的 `SIDE` 侧光角表），统一驱动全片长镜头天光。
> 下次改进：第一版就应把“晴天太阳绝不落在镜头正后方（避免闪光灯平光）”写进 `SUN` 朝向规则，而非后期审片再外挂偏转表。

---

# World Lighting: 360° Panorama Sky and Seamless Time-of-Day Transitions

You are responsible for the sky and world lighting of a vertical 1080×1920 travel film in Blender `bpy` 5.2.6 + Cycles (a board game over a miniature Singapore). Project root `{project}`, Blender folder `{blender}`.

READ FIRST:
- `{project}/design/shots/swarm.md`, `{storyboard_doc}` (long takes where the camera flies and rotates freely), `{project}/design/克制.md`.
- `{blender}/film.py` (`Stage`, `make` sky wiring), `{blender}/fx/skies.py`, `{blender}/fx/sky.py` (existing painted cumulus built for fixed single-camera shots), and `{blender}/shots/changi.py` (reference lighting).

THE PROBLEM:
The film has shifted from 85 fixed shots to continuous long takes in which the camera orbits and travels across the whole island. Existing skies are composed in screen space for a single framing. We need the same painterly cumulus quality anchored in **360° world space** (horizon to zenith), allowing arbitrary camera rotation plus smooth time-of-day transitions inside a single take.

BUILD `{blender}/fx/panorama.py`:
Interface: `add(S, hours) -> fn(t) or None`, where `hours = [(beat, hour), ...]` and `hour` is one of `'dawn'`, `'morning'`, `'day'`, `'dusk'`, `'rain'`, `'night'`, `'late'`. `film.make` installs it once after scene build and invokes `fn(t)` per frame.

REQUIREMENTS:
1. **360° seamless painted sky per hour**: render one high-resolution equirectangular strip per hour (e.g. ≥12288 × 3072 covering the visible vertical band, seamless horizontal wrap, half-float) using the existing volumetric cloud renderer. Compose 10–16 varied cloud banks around the compass with depth haze toward the horizon so every camera heading yields a strong vertical composition: generous quiet blue sky, roughly one hero cloud every 60°, shared condensation base height, and consistent sun direction per hour.
   - `dawn` / `dusk`: warm glow on the sun side, cooler rose-blue opposite.
   - `rain`: structured luminous overcast, never flat grey mud.
   - `night`: deep night palette, warm city horizon glow, sparse stars.
   - Cache panoramas on the render machine (`{out}/sky-cache`) with **atomic publish** so concurrent render lanes never read half-written files.
2. **Split ray-path lighting**:
   - Camera rays see the crisp panorama (sharp at 35 mm vertical).
   - Glossy reflections (water, glass, glazed ceramics) also reflect the panorama.
   - Diffuse lighting preserves the film's established brightness and warm colour response (`assemble.sun`, `sky.daylight`, `sky.apply`); verify against approved reference stills.
3. **Subtle cloud motion**: slow dome drift plus optional cheap two-layer parallax so skies feel alive during held moments.
4. **Intra-take time transitions**: smoothly cross-fade world panoramas between keyed beats while jointly interpolating sun direction, elevation, colour, intensity, area-light fill, world strength, `kit.set_night(level)` for city windows/lamps, and far horizon/sea tint so the board melts invisibly into the sky (no visible backdrop edge). Must handle multi-stage sweeps such as `morning -> day`, `day -> rain`, `rain -> dusk`, and `night -> dawn -> morning -> day`. Choose unwrapped sun azimuths so the sun sweeps plausibly without Euler jumps, and document them explicitly.
5. **Long-take scene-budget adaptation**: update `fx/lawn.py`, `fx/meadow.py`, and `fx/birds.py` (without breaking legacy shots) so dense camera sampling along island-wide paths stays within **6 GB VRAM**, **60 s scene build**, and **5 s per film frame** (thinning distant or briefly seen blades).

VERIFICATION & HANDOFF:
- Prove it with `{blender}/shots/panorama.py`: a full 360° camera sweep at tile height across multiple locations, plus a continuous `night -> dawn -> morning` sweep along the east coast.
- Write to a side file, verify, and swap atomically so concurrent take artists are never blocked by a broken sky module.
- Inspect every hour at 1:1 resolution against real tropical cumulus references.
- Report concisely: paths of one full-size still per hour and the sweep clip, exact sun azimuth/elevation table, build/render times, VRAM footprint, and remaining weaknesses.
