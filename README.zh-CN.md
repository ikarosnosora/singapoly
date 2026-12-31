# SINGAPOLY

[English](README.md) · **简体中文**

SINGAPOLY 是一部竖屏微缩短片（1080×1920，另有 2160×3840 HDR 版，60 fps、121.33 秒、首尾循环），把我的新加坡 Vlog 变成了迷你棋盘上的一局桌游。仓库里放了制作文档、整理过的提示词、管线代码和 87 件可导出的三维模型，不含任何个人照片、视频和实地录音。

![SINGAPOLY 成片静帧：晨光微缩全岛、三枚棋子与红骰子、亮灯夜景棋盘](media/cover.jpg)

*成片静帧：晨光微缩全岛、三枚棋子与红骰子、亮灯夜景棋盘*

## 一分钟用上模型

`models/glb/` 收录 **87 件、8 组**标准 glTF 2.0 轻版本模型（共 182.4 MB，JPEG/PNG 内嵌贴图，不需额外解码器），高清版本与 50 个影片 `.blend` 可从 [Release](https://github.com/ikarosnosora/singapoly/releases/tag/models-v1) 下载；逐件预览和参数见 [`models/MODELS.md`](models/MODELS.md) 和 [`models/README.md`](models/README.md)。可以直接拖进 Blender 或 three.js，也可以转成其他格式（需 Python 3.13，不需安装 Blender）：

```bash
pip install -r pipeline/requirements.txt
python pipeline/export/export_models.py models/glb/duck.glb --to fbx,usdz,obj,stl,blend --out build
```

## 从脚本重建模型

`pipeline/blender/models/` 收录 96 个 `bpy` 建模脚本（`--list` 列出 95 个可构建名），没有显卡也能直接生成 `.blend` 和其他格式（只算几何，不渲染）：

```bash
python pipeline/build_model.py merlion --out build/
python pipeline/build_model.py --list
```

## 制作过程一览

<table>
  <tr>
    <td><img src="media/docs/film/last-version-sheet.jpg" alt="终版全片 24 格" width="100%"></td>
    <td><img src="media/docs/pairs/board-four-stages.jpg" alt="棋盘的四个阶段" width="100%"></td>
  </tr>
  <tr>
    <td align="center">终版全片 24 格</td>
    <td align="center">棋盘的四个阶段（© OpenStreetMap contributors, ODbL）</td>
  </tr>
  <tr>
    <td><img src="media/docs/pairs/pieces-mesh-clay-finished.jpg" alt="三枚棋子：网格、白模、成品" width="100%"></td>
    <td><img src="media/docs/film/jump-four-stages.jpg" alt="同一跳的四个阶段" width="100%"></td>
  </tr>
  <tr>
    <td align="center">三枚棋子：网格、白模、成品</td>
    <td align="center">同一跳的四个阶段</td>
  </tr>
</table>

## 文档与目录导航

- **[项目制作经过（docs/making-of.md）](docs/making-of.md)**：独立长文，按时间记录十五个阶段与废案
- **制作文档 `docs/`**：
  [01 流程与多代理协作](docs/01-workflow.md) ·
  [02 工具链与环境](docs/02-tools.md) ·
  [03 建模与模型导出](docs/03-modeling.md) ·
  [04 光影、水体与模拟](docs/04-light-water-sim.md) ·
  [05 机位、长镜头与事件卡](docs/05-staging-long-takes-cards.md) ·
  [06 声音设计](docs/06-sound.md) ·
  [07 云端单卡渲染](docs/07-cloud-render.md) ·
  [08 装配、质检与修补](docs/08-assembly-qa-patching.md) ·
  [09 踩坑与返工复盘](docs/09-postmortem.md)
- **资产与代码**：
  [三维模型库（87 件）](models/README.md)（[总表](models/MODELS.md)） ·
  [提示词与工作流（20 份）](prompts/README.md) ·
  [制作管线代码](pipeline/README.md) ·
  [模型导出工具](pipeline/export/README.md)

## 署名与许可

总导演、主演、编剧、制片：ikarosalpha（X：[@ikarosalpha](https://x.com/ikarosalpha)），主演：echo；导演：Claude；建模、执行、设计：Astra；审片、文案：Neon。完整署名、第三方 CC0 素材与 OpenStreetMap 致谢见 [CREDITS.md](CREDITS.md)。

代码采用 [MIT](LICENSE) 许可，文档、提示词、三维模型与图片采用 [CC BY 4.0](LICENSE-ASSETS) 许可。
