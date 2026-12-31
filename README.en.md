# SINGAPOLY

[中文](README.md)

SINGAPOLY is a vertical miniature short film (1080×1920, also finished in 2160×3840 HDR, 60 fps, 121.33 s, seamless loop) that turns a trip to Singapore into a board game played on a miniature island. This repository publishes the production docs, edited prompts, pipeline code, and 87 ready-to-export 3D models. No personal photos, video clips, or field recordings are included.

![Frames from SINGAPOLY: miniature island at dawn, three pieces with red die, lit night board](media/cover.jpg)

*Frames from the film: miniature island at dawn, the three pieces with the red die, and the lit night board*

## Use a model in one minute

`models/glb/` holds **87 standard glTF 2.0 light models across 8 groups** (182.4 MB total, embedded JPEG/PNG textures, no extra decoders). Full-resolution archives and 50 film `.blend` files live in the Release attachments; see [`models/README.md`](models/README.md) and [`models/MODELS.md`](models/MODELS.md) for previews and stats. Open them directly in Blender or three.js, or convert to other formats (Python 3.13, no Blender app needed):

```bash
pip install -r pipeline/requirements.txt
python pipeline/export/export_models.py models/glb/duck.glb --to fbx,usdz,obj,stl,blend --out build
```

## Build a model from its script

`pipeline/blender/models/` contains 96 procedural `bpy` modeling scripts (95 named targets under `--list`). Rebuild `.blend` and exchange formats without a GPU (geometry only, no rendering):

```bash
python pipeline/build_model.py merlion --out build/
python pipeline/build_model.py --list
```

## Production at a glance

<table>
  <tr>
    <td><img src="media/docs/film/last-version-sheet.jpg" alt="Final film 24-frame contact sheet" width="100%"></td>
    <td><img src="media/docs/pairs/board-four-stages.jpg" alt="Four stages of the board" width="100%"></td>
  </tr>
  <tr>
    <td align="center">Final film in 24 frames</td>
    <td align="center">Four stages of the board (© OpenStreetMap contributors, ODbL)</td>
  </tr>
  <tr>
    <td><img src="media/docs/pairs/pieces-mesh-clay-finished.jpg" alt="Three pieces: mesh, clay, finished" width="100%"></td>
    <td><img src="media/docs/film/jump-four-stages.jpg" alt="Four stages of one jump" width="100%"></td>
  </tr>
  <tr>
    <td align="center">Three pieces: mesh, clay, finished</td>
    <td align="center">Four stages of one jump</td>
  </tr>
</table>

## Documentation & repository map

- **[Making-of chronology (`docs/making-of.md`, Chinese)](docs/making-of.md)**: standalone illustrated walk-through of all 15 stages, including discarded drafts
- **Technical & process docs (`docs/`, Chinese)**:
  [01 Workflow & agents](docs/01-workflow.md) ·
  [02 Tools & environment](docs/02-tools.md) ·
  [03 Modeling & export](docs/03-modeling.md) ·
  [04 Lighting, water & simulation](docs/04-light-water-sim.md) ·
  [05 Staging, long takes & cards](docs/05-staging-long-takes-cards.md) ·
  [06 Sound design](docs/06-sound.md) ·
  [07 Cloud GPU rendering](docs/07-cloud-render.md) ·
  [08 Assembly, QA & patching](docs/08-assembly-qa-patching.md) ·
  [09 Postmortem](docs/09-postmortem.md)
- **Assets & code**:
  [3D model library (87 models)](models/README.md) ([full catalog](models/MODELS.md)) ·
  [Prompts & workflows (20 files)](prompts/README.md) ·
  [Pipeline guide](pipeline/README.md) ·
  [Model export tools](pipeline/export/README.md)

## Credits & license

General director, lead, writer, and producer: ikarosalpha (X: [@ikarosalpha](https://x.com/ikarosalpha)); lead: echo; director: Claude; modeling, execution, and design: Astra; critic and copy: Neon. See [CREDITS.md](CREDITS.md) for full credits, CC0 assets, and OpenStreetMap attribution.

Code is under [MIT](LICENSE); documentation, prompts, 3D models, and images are under [CC BY 4.0](LICENSE-ASSETS).
