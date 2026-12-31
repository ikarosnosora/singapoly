# 工具链与运行环境

SINGAPOLY 从模型生成、流体模拟、长镜头渲染、本地卡片合成、纯代码配乐到模型库打包，全部由命令行脚本驱动，不依赖手工打开三维或剪辑界面。本文记录实际使用的软件版本、选型理由、硬件分工与第三方素材边界，供复现或参考。

## 一、工具链总览

```mermaid
flowchart LR
  P[Python 3.13 + bpy 5.2.6<br>建模、装城、镜头、渲染] --> R[Cycles OptiX / Metal<br>正式帧与遮罩]
  S[Python 3.12 + CuPy 14.3<br>流体与水珠模拟] --> P
  C[CUDA nvcc<br>360° 积云天空] --> P
  R --> E[OpenCV + NumPy + FFmpeg<br>本机卡片、水珠、60 fps 合成]
  A[Python 3.13 + SciPy + SoundFile<br>纯代码四轨声音] --> H[HyperFrames 0.10.79 + GSAP<br>装配与交付 H.264]
  E --> H
  P --> G[Node.js + gltf-transform 4.5<br>烘焙模型整理与导出]
```

## 二、软件与版本总表

下列版本号全部取自仓库内实测依赖清单（[`pipeline/requirements.txt`](../pipeline/requirements.txt)、[`pipeline/requirements-film.txt`](../pipeline/requirements-film.txt)、[`pipeline/requirements-sim.txt`](../pipeline/requirements-sim.txt)、[`pipeline/package.json`](../pipeline/package.json)、[`pipeline/export/package.json`](../pipeline/export/package.json)）：

| 环节 | 软件与精确版本 | 对应清单 / 脚本 | 说明 |
|---|---|---|---|
| 程序化建模与渲染 | Python 3.13、`bpy==5.2.6`、`numpy==2.5.5`、`pillow==13.0.0` | `pipeline/requirements.txt` | `bpy` 5.2 仅提供 Python 3.13 轮子；不需安装桌面版 Blender |
| 后期合成与声音 | `scipy==1.18.1`、`opencv-python-headless==5.1.0.95`、`scikit-image==0.26.0`、`soundfile==0.14.0`、`pyloudnorm==0.2.0` | `pipeline/requirements-film.txt` | 卡片四角变形、镜头水珠、纯代码合成配乐与响度测量 |
| GPU 流体模拟 | Python 3.12（独立环境）、`cupy-cuda12x==14.3.0`、`numpy==2.6.0`、`scipy==1.18.1`、`scikit-image==0.26.0` | `pipeline/requirements-sim.txt` | 通过 `SIM_PYTHON` 指向该解释器，仅在 NVIDIA GPU 上运行 |
| 360° 积云天空与布料 | CUDA `nvcc`（`pipeline/blender/fx/cumulus.cu`）；`clang++` / `g++`（布料） | `pipeline/blender/fx/panorama.py`、`pipeline/blender/models/towel.py`、`pipeline/blender/fx/hand.py` | 8 条带环绕天空的长镜头需要 `nvcc`；布料在 CPU 上即时编译运行（`models/towel.py` 用 `clang++`，`fx/hand.py` 用 `g++`） |
| 网页时间线装配 | Node.js、`hyperframes@0.10.79`、`gsap==3.15.0` | `pipeline/package.json`、`pipeline/index.html` | 拼装 13 条长镜头、5 处微叠化与音轨，导出交付级成片 |
| 音视频编码与探测 | FFmpeg / `ffprobe`（`libx264`、`libx264rgb`、`libvpx-vp9`、`h264_videotoolbox`） | `pipeline/blender/film.py`、`pipeline/compose/*.py` | 帧序列编码、BT.709 色彩管道、音频响度回读 |
| 模型库解包与打包 | Node.js、`@gltf-transform/{core,extensions,functions}==4.5.1`、`ktx2-encoder==0.6.0`、`meshoptimizer==1.3.0`、`sharp==0.35.6` | `pipeline/export/package.json` | 把为浏览器压缩过的 GLB 还原为普通 GLB、缩图与减面 |

## 三、为什么放弃浏览器建模，改用无界面 `bpy` 5.2.6

第一版短片曾尝试直接用 three.js 在浏览器里建模型、拼地图城市并出片。这个路线在 24 小时内被证明行不通：浏览器拼出来的模型棱角硬、材质单薄，微缩世界缺少体积光、次表面散射和真实的软阴影。

<table>
  <tr>
    <td><img src="../media/docs/process/first-version-3-durian-and-cable-car.jpg" alt="第一版：浏览器里的模型" width="100%"></td>
    <td><img src="../media/docs/process/first-version-2-city-from-map-data.jpg" alt="第一版：地图数据生成的城市" width="100%"></td>
  </tr>
  <tr>
    <td align="center">第一版：浏览器里的模型</td>
    <td align="center">第一版：地图数据生成的城市（© OpenStreetMap contributors, ODbL）</td>
  </tr>
</table>

换成作为 Python 模块安装的 `bpy` 5.2.6 之后，同一份代码既能在本地 Mac 上算几何、导出模型，也能同步到无桌面的 Linux 显卡节点批量渲染 Cycles。具体优势有三点：

1. **适合多代理并行改写**：模型、材质、布局和镜头都是纯文本 `.py` 文件，不同代理可以同时改不同模型而互不踩踏，审查时也能直接读代码查比例与硬预算。
2. **模型与场景共享同一坐标**：`pipeline/blender/layout.py` 定义海岸线、52 个棋盘格与建筑占地，`pipeline/blender/assemble.py` 从 `out/<id>.blend` 实例化拼装全城，改完单件模型全片同步生效。
3. **不装完整软件也能复现几何**：外部读者只要装好 Python 3.13 和 `pipeline/requirements.txt`（三个包），不需要显卡也不需要 Blender 桌面程序，就能运行 `pipeline/build_model.py` 重建任意模型。

![程序画的棋盘平面图](../media/docs/process/board-3-plan.jpg)

*程序画的棋盘平面图*

## 四、渲染、合成与声音各管哪一段

- **渲染分层**：正式画面与光影试片一律走 Cycles（macOS 用 Metal，租用 Linux 机器用 OptiX），打开 OpenImageDenoise（OIDN）降噪与自适应采样，色彩管理统一用 `Khronos PBR Neutral`。本机快速看走位和节奏时，[`pipeline/blender/film.py`](../pipeline/blender/film.py) 的 `strip`（macOS 默认）和 `look` 会切到 Eevee；代码里明确提醒 Eevee 的光色与反光不同于成片，不能用来验收灯光。
- **卡面与本机合成**：个人照片和实拍视频严禁离开本机。三维端在云端渲染时，卡面窗口对相机只画黑色反光，同时用独立 AOV 写出遮罩视频（`libx264rgb -crf 10`）和每帧 5 个快门子帧的四角坐标 JSON；拉回本机后再由 [`pipeline/compose/events.py`](../pipeline/compose/events.py) 贴入本地素材。卡片背面则按印刷品方式分成颜色版与烫金版两张贴图。
- **视频装配**：[`pipeline/compose/takes.py`](../pipeline/compose/takes.py) 生成 [`pipeline/index.html`](../pipeline/index.html)，把 13 段长镜头和 5 处极短叠化交给 HyperFrames 渲染；所有成片编码参数锁定 BT.709（`libx264 -preset slow -crf 12 -g 1` 用于中间长镜头，最终成片编码为 H.264 High、yuv420p、约 25 Mbit/s、x264 crf 14、AAC 约 192 kbit/s）。
- **纯代码声音**：[`pipeline/audio/`](../pipeline/audio/) 完全在 CPU 上运行，用 NumPy 与 SciPy 从公式合成乐器与拟音，结合本地现场声输出 48 kHz / 24-bit 四轨 WAV，再由 `measure.py`、pyloudnorm 和 FFmpeg EBU R128 回读响度与真峰值。

![印刷版与烫金版](../media/docs/process/cards-5-print-plate-and-foil-plate.jpg)

*印刷版与烫金版*

## 五、环境搭建与实测范围

### 最小环境（只导出或转换模型，无需显卡）

```bash
pip install -r pipeline/requirements.txt
python pipeline/build_model.py merlion --out build/
python pipeline/export/export_models.py models/glb/duck.glb --to fbx,usdz,obj,stl,blend --out build
```

### 完整短片管线（含天空、后期合成、声音与网页装配）

```bash
pip install -r pipeline/requirements-film.txt
python pipeline/fetch_assets.py              # 下载三张 Poly Haven CC0 2K 天空 HDRI（14.4 MB）并核对 MD5
cd pipeline && npm install && npm run setup  # 安装 gsap 并准备 HyperFrames 命令
cp cards.example.json cards.json             # 卡片素材配置，需填入自己的视频或图片
```

### 硬件分工与已测边界

- **本地无风扇 Mac**：负责写脚本、看图、跑纯代码声音、本机卡片与水珠合成、HyperFrames 装配。所有重渲染、Cycles 贴图烘焙和流体模拟均不在本机跑。
- **租用单卡 RTX 5090 节点**（32 GB 显存、87 GB 内存、宿主机报 128 核实给 13.6 核）：负责 Cycles 帧渲染、480p 常驻小样、CUDA 积云、CuPy 流体烘焙以及 87 件模型的高清烘焙与批量打开检查（详见 [07-cloud-render.md](07-cloud-render.md)）。
- **已验证与未验证**：三份依赖清单与 `build_model.py`、`fetch_assets.py`、`takes.py`、乐器库均在 macOS 上实测通过；Linux 与 Windows 仅核对过 `requirements.txt` 对应包存在，未在 Windows 上实际安装或运行。导出模型未在 Maya、Cinema 4D、Unity、Unreal 中实测。

## 六、第三方公开素材与未收录字体

| 素材 | 来源 | 许可 | 在仓库里的处理 |
|---|---|---|---|
| 白天 / 黎明 / 夜蓝调三张 2K 天空 HDRI | Poly Haven（明细见 [`pipeline/blender/hdri/README.md`](../pipeline/blender/hdri/README.md)） | CC0 1.0 | 不随仓库打包；运行 `python pipeline/fetch_assets.py` 自动下载并校验 MD5 |
| 草皮贴图 `turf-scan.jpg`、`turf-normal.jpg`（9.5 MB） | ambientCG `Grass004`（说明见 [`pipeline/blender/tex/README.txt`](../pipeline/blender/tex/README.txt)） | CC0 1.0 | `turf-scan.jpg` 经去斑加工且加工步骤未留脚本，直接随仓库附上 |
| 第一版废弃城市底图（仅出现在文档对比图里） | OpenStreetMap | ODbL | 仅用于文档历史对比图，图下及 [`CREDITS.md`](../CREDITS.md) 均注明 `© OpenStreetMap contributors, ODbL` |

字体未随仓库分发：`rounded.ttf` 未查明许可且活代码未用到；`DouyinSans`、`DelaGothicOne`、`BarlowCondensed` 也未复制。能量胶包装上的文字已作为位图贴图保存。

---

相关文档：[项目制作经过](making-of.md) · [流程与多代理协作](01-workflow.md) · [程序化建模与模型导出](03-modeling.md) · [云端单卡渲染](07-cloud-render.md) · [管线代码说明](../pipeline/README.md)
