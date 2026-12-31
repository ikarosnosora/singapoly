# SINGAPOLY

**English** · [简体中文](README.zh-CN.md)

I turned my Singapore vlog into **SINGAPOLY**, a two-minute animated short set on a miniature game board. A running shoe, a backpack and a durian travel around the island as footage from the trip plays on pop-up cards.

[How I made the film](docs/making-of.md) · [Prompts and workflows](prompts/README.md) · [Browse 87 models](models/MODELS.md) · [Download full-resolution models](https://github.com/ikarosnosora/singapoly/releases/tag/models-v1)

![Three stills from SINGAPOLY showing the island at dawn, the three game pieces beside a red die, and the board lit up at night](media/cover.jpg)

*121.33 seconds · 60 fps · Seamless loop · 1080 × 1920 and 2160 × 3840 HDR*

Explore the production notes, scripts, 3D models and two multi-agent workflows. The [18 edited prompts](prompts/README.md) include 15 in English and three in Chinese. Most guides are in Chinese. I’ve kept personal photos, video clips and field recordings private.

## Try a model

[Browse the model library](models/README.md) or [pick a model from the catalog](models/MODELS.md). The 87 lightweight `.glb` files in `models/glb/` span eight categories and total 182.4 MB. They use standard glTF 2.0 with embedded JPEG or PNG textures, so you can load them in Blender or three.js without extra decoders. The [model release](https://github.com/ikarosnosora/singapoly/releases/tag/models-v1) includes full-resolution models and 50 `.blend` files from the film.

To convert a model to other formats, run these commands from the repository root with Python 3.13. You don’t need to install the Blender desktop app.

```bash
pip install -r pipeline/requirements.txt
python pipeline/export/export_models.py models/glb/duck.glb --to fbx,usdz,obj,stl,blend --out build
```

## Build a model from its script

`pipeline/blender/models/` contains 96 procedural `bpy` scripts. Run `--list` to see the 95 available build targets. After installing the dependencies above, you can rebuild the geometry without a GPU.

```bash
python pipeline/build_model.py merlion --out build/
python pipeline/build_model.py --list
```

## Production at a glance

<table>
  <tr>
    <td><img src="media/docs/film/last-version-sheet.jpg" alt="Contact sheet with 24 frames from the film" width="100%"></td>
    <td><img src="media/docs/pairs/board-four-stages.jpg" alt="Four stages of the board" width="100%"></td>
  </tr>
  <tr>
    <td align="center">Final film in 24 frames</td>
    <td align="center">Four stages of the board (© OpenStreetMap contributors, ODbL)</td>
  </tr>
  <tr>
    <td><img src="media/docs/pairs/pieces-mesh-clay-finished.jpg" alt="Three pieces from wireframe to clay to final render" width="100%"></td>
    <td><img src="media/docs/film/jump-four-stages.jpg" alt="Four stages of one jump" width="100%"></td>
  </tr>
  <tr>
    <td align="center">Three pieces from wireframe to clay to final render</td>
    <td align="center">Four stages of one jump</td>
  </tr>
</table>

## Documentation and code

- **[Making of SINGAPOLY](docs/making-of.md)** (Chinese) covers all 15 stages of production, including the ideas we scrapped.
- **Production guides** (Chinese)<br>
  [01 Workflow & agents](docs/01-workflow.md) ·
  [02 Tools & environment](docs/02-tools.md) ·
  [03 Modeling & export](docs/03-modeling.md) ·
  [04 Lighting, water & simulation](docs/04-light-water-sim.md) ·
  [05 Staging, long takes & cards](docs/05-staging-long-takes-cards.md) ·
  [06 Sound design](docs/06-sound.md) ·
  [07 Cloud GPU rendering](docs/07-cloud-render.md) ·
  [08 Assembly, QA & patching](docs/08-assembly-qa-patching.md) ·
  [09 Postmortem](docs/09-postmortem.md)
- **Assets and code**<br>
  [3D model library (87 models)](models/README.md) ([full catalog](models/MODELS.md)) ·
  [Prompts and workflows (20 files)](prompts/README.md) ·
  [Pipeline guide](pipeline/README.md) ·
  [Model export tools](pipeline/export/README.md)

## Credits and licenses

[ikarosalpha](https://x.com/ikarosalpha) wrote and produced the film, led the creative direction and starred alongside echo. Claude directed the film. Astra handled modeling, design and implementation. Neon reviewed the film and wrote copy.

See [CREDITS.md](CREDITS.md) for the full credits, third-party CC0 assets and OpenStreetMap attribution.

The code is available under the [MIT License](LICENSE). The documentation, prompts, 3D models and images are available under [CC BY 4.0](LICENSE-ASSETS).
