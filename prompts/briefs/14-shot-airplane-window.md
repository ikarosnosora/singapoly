> 用途：设计并实现穿玩具飞机舷窗、越机舱、透对侧窗见实拍云海再入白云的无缝长镜头 P，并用 AOV 遮罩将实拍素材严格留在本机合成。
> 产出：落地为 `shots/take_plane.py`、`fx/plane.py` 与 `models/airliner_cabin.py`（C2 样条相机，首版即获通过）；后为预留片头停顿由 8 拍扩至 10 拍，并按审片将窗外实拍改为单一连贯画面。
> 下次改进：舷窗外实拍在极短曝光内不宜做多图叠化，单一干净画面配合真实视差比频繁切换更稳。

---

# Long Take Staging: Seamless Camera Pass Through a Toy Airplane Cabin

Build one continuous long take (`P`, 8 beats = 112 frames at 30 fps 3D + 4 handle frames each side) for a vertical 1080×1920 miniature-Singapore travel film in Blender `bpy` 5.2.6 + Cycles. Project root `{project}`, Blender folder `{blender}`.

READ FIRST:
- `{project}/design/shots/swarm.md`, `{storyboard_doc}`, `{project}/design/克制.md`.
- `{blender}/film.py`, `{blender}/shots/joints.py`, `{blender}/fx/event.py` (card/screen AOV system), `{blender}/models/airport.py` (existing plump livery-free airliner), and `{blender}/shots/changi.py`.

CHOREOGRAPHY (`shots/take_plane.py`, `name='P'`, plus `fx/plane.py`):
The film should feel like one continuous take from the floating title into the airport arrival via a perspective fly-through of the toy airplane's cabin:
- **0–2 beats**: starting from the agreed join `A2_P` in `joints.py`, the toy airliner rises into frame lit by sunrise; the camera swings smoothly alongside it.
- **2–3.2 beats**: glides beside the row of oval fuselage windows and picks one.
- **3.2–4 beats**: enters straight through the window — real fuselage wall thickness, rounded window reveal, inner pane frame, half-raised blind.
- **4–5.6 beats**: crosses the miniature cabin with minimal deceleration so parallax works strongly left and right: 2–3 rows of plump stitched fabric seats, headrests, low pre-dawn interior light warmed by the opposite window's glow.
- **5.6–7.2 beats**: approaches and passes through the opposite window, through which the real pre-dawn sky and aircraft wing are visible at genuine exterior distance (true parallax, never glued flat to the glass). The real view fills the frame briefly (~0.5 s) as something we fly through while light shifts from pre-dawn orange to day.
- **7.2–8 beats**: enters white cloud, reaching flat warm white `(1, 0.985, 0.96)` for the final 3 film frames so the next take (`A3`) emerges seamlessly above the airport.
- **Motion quality**: one continuous curve with zero position or orientation corners; write a numeric diagnostic script printing per-frame translation speed and angular velocity to verify smoothness.

LOCAL COMPOSITING FOR REAL FOOTAGE (PRIVACY BOUNDARY):
- **Never upload personal photos or footage to the remote render machine.**
- Place a screen-style surface behind the far window using `fx/event.py`'s mechanism: black plus specular reflections to camera rays, glowing in the footage's mean colour to illuminate the cabin, exporting a coverage AOV and sub-frame corner coordinates.
- Locally on the workstation, prepare a 4-beat clip (`{local_wing_clip}`) from `{wing_reference_clips}` (keep originals strictly read-only), aligning wing tips across lighting shifts, and composite it via `compose/events.py`. Place the screen surface well outside the window and larger than the opening for genuine depth parallax.

MODELS & CROSS-TAKE HANDOFF:
- Upgrade the airliner in your own file `models/airliner_cabin.py` (no logos, text, or tail numbers): soft panel lines, thick glossy paint, rubber window seals, dawn reflections along the hull, detailed interior cabin.
- Expose `fx/plane.add(S, act, start_beat)` and record exact handoff constants under `A2_P` / `P_PLANE` in `shots/joints.py` so the preceding take (`A2`) brings the exact same airplane into frame across its final 1.5 beats.
- Use the `sky=` world panorama hook (`fx/panorama.py`).

VERIFICATION & HANDOFF:
- Test via `{render_cmd}` (stills across key beats + full strip; never render on the laptop). Inspect every second frame at full resolution across two polish rounds.
- Report concisely: paths of strip, one locally composited real-sky frame, and one full-size cabin frame; per-frame render time; exact 60 fps sound-hit frame numbers from take start; and remaining weaknesses.
