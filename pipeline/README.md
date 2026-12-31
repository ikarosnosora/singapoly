# pipeline：真正做出这部短片的代码

这里只有成片用到的那条链。试验、废案和看样脚本没有放进来。代码从制作文件夹里复制，只改了路径、机器名和私人内容，没有重写；注释保持原样。

照片、视频、实地录音都不在这里。缺少它们时，脚本会换成素色，或者停下来说明缺什么。

## 一、导出一个模型

需要 Python 3.13（`bpy` 5.2 只支持这一版），不需要安装 Blender，也不需要显卡。在 macOS 上试过；Linux 和 Windows 的安装包存在，没有试过。

```bash
pip install -r pipeline/requirements.txt
python pipeline/build_model.py merlion --out build/
python pipeline/build_model.py shoe duck --out build/ --formats blend,glb,fbx,obj,usdz,stl
python pipeline/build_model.py --list
```

- `.blend` 是片中所用的模型：程序材质、修改器、带轴心的部件都在。
- 其他格式形状相同，但每种材质只剩一个平均色。片中的石纹、织纹、污渍由着色节点生成，这些格式存不下。
- `.glb` 写完会重新读入，比较三角面数和尺寸。
- 只算几何，不渲染，不烘焙。

`models/glb/` 里 87 件模型已经是普通的标准 glTF 2.0 `.glb`（JPEG/PNG 内嵌贴图），Blender 和 three.js 可以直接打开，不需要解包。如需转成其他格式，运行：

```bash
python pipeline/export/export_models.py models/glb/duck.glb --to fbx,usdz,obj,stl,blend --out build
```

更多导出与批量检查命令见 [`export/README.md`](export/README.md)。

## 二、从镜头脚本到成片

```mermaid
flowchart LR
  M[blender/models<br>模型脚本] --> A[blender/assemble.py<br>整座城]
  L[blender/layout.py<br>地图] --> A
  A --> S[blender/shots<br>镜头脚本]
  C[blender/sim<br>水的模拟] --> S
  S --> F[blender/film.py<br>逐帧渲染]
  F --> E[compose/events.py<br>卡片里的画面]
  E --> W[compose/wet.py 等<br>镜头上的水、接缝]
  W --> T[compose/takes.py<br>index.html]
  U[audio<br>声音] --> T
  T --> H[hyperframes<br>成片]
```

时间单位是拍：60 fps 下 1 拍 = 28 帧，三维按 30 fps 画，1 拍 = 14 帧。全片 260 拍，7280 帧，121.33 秒。

**准备**

```bash
pip install -r pipeline/requirements-film.txt
python pipeline/fetch_assets.py              # 三张天空，Poly Haven，CC0，14.4 MB
cd pipeline && npm install && npm run setup  # gsap
cp cards.example.json cards.json             # 卡片用哪段素材，改成你自己的
```

镜头脚本从 `blender/out/*.blend` 取模型。先把整座城要用的模型建一遍，约 36 个：

```bash
python build_model.py film --out blender/out --formats blend --no-check
cd blender && python -m models.jewel_inside && cd ..                      # H 和 I 要用的室内；要先有室内瀑布的缓存，见第三节
```

**看一个镜头**（在 `pipeline/blender/` 里）

```bash
./go models/merlion.py                 # 单个模型的看样图 out/merlion-sheet.jpg
DRESS=1 ./shot G test 0,1.5            # 两张静帧，时间用拍
DRESS=1 ./shot G strip                 # 整个动作，隔帧，小图加小片
DRESS=1 python daily.py G              # 480p 小样 out/daily/view/G.mp4
```

`DRESS=1` 打开成片的光、草地、车流、鸟和水。A1 和 G 不需要别的东西。其余长镜头还要：

| 长镜头 | 另外需要 |
|---|---|
| A3、C、D、E、F、H、I、P | NVIDIA 显卡和 `nvcc`：会转动的天空由 `fx/cumulus.cu` 算出，第一次用到时画一遍，以后读文件 |
| A2、J、P | 海面的缓存（第三节） |
| C、F、H、I | 鱼尾狮水柱的缓存 |
| H、I | 室内瀑布的缓存和 `jewel-inside.blend` |
| 88-towel | 布料的缓存 |

**成片大小的一条长镜头**

```bash
./takes-final 2 A2 C                   # 两条同时画；断了会从停下的地方继续
#   画面  out/film/A2/f0100.png ...（100 是第 0 帧）
#   视频  ../assets/v2/3d/A2.mp4，需要时还有 A2-matte.mp4 和 A2-cards.json
RENDER_HOST=local ./finals-pull        # 放进卡片画面 -> ../assets/v2/takes/A2.mp4
```

不用 `takes-final` 时，等价的两步是 `python film.py A2 final` 和 `python film.py A2 encode`。

**后期**（在 `pipeline/` 里，只有这几条长镜头需要）

```bash
python compose/events.py C             # 卡片里的画面；finals-pull 会自己调用
python compose/wet.py A2               # 镜头上的水
python compose/gel.py E                # 早期 E 与 F 的接缝（终版改用 compose/gel_clear/）
python compose/sea.py                  # 88-towel 与 J 的接缝
```

H 全段和 I 的几段是真正的 60 fps，每一帧都单独渲染。先按 30 fps 做完 I，再：

```bash
cd blender
FPS60=1 ./takes-final 2 H H
FPS60=1 SPAN=-4:70 ./takes-final 2 I I
FPS60=1 SPAN=48.5:52.5 TAG=-bare1 BARE=1 ./takes-final 1 I
FPS60=1 SPAN=48.5:52.5 TAG=-bare3 BARE=3 ./takes-final 1 I
FPS60=1 CARDS60=1 TAG=-cards SPAN=70:93.5 ./takes-final 2 I I
FPS60=1 CARDS60=1 TAG=-cards2 SPAN=478:537.5 ./takes-final 2 I I
cd ..
# film.py 不给 60 fps 的帧编码；做法是（H 从 0192 起，I 同样）
mkdir -p blender/out/film/ride60
ffmpeg -framerate 60 -start_number 192 -i blender/out/film/H-60/f%04d.png -vf scale=out_color_matrix=bt709:out_range=tv \
  -c:v libx264 -preset slow -crf 12 -g 1 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 blender/out/film/ride60/H-60.mp4
python compose/ride60.py start && python compose/ride60.py cards
python compose/ride60.py I long && python compose/ride60.py end && python compose/ride60.py wet2
cp blender/out/film/ride60/I-wet2.mp4 assets/v2/takes/I.mp4
python compose/wet.py H
```

**成片**

```bash
python compose/takes.py index          # 写出 index.html
python compose/takes.py small          # 720p 快速预览
npm run check && npm run render
```

声音的四条轨放在 `assets/audio/final/`：`music.wav`、`sfx.wav`、`field.wav`、`album.wav`（没有 `album.wav` 时自动略过），48 kHz，各 121.33 秒。

## 三、水的缓存

水面、水柱、镜头上的水是先算好的，渲染时只读取。计算需要 NVIDIA 显卡和另一个 Python（`requirements-sim.txt`）。

```bash
export SIM_PYTHON=/path/to/sim-venv/bin/python SIM_CACHE=$PWD/cache      # 在 pipeline/blender/ 里
python sim/open_set.py $SIM_CACHE/sea6/openA-set.npz && $SIM_PYTHON sim/open_bake.py openA 448 87     # A2 的海
python sim/colliders.py $SIM_CACHE/sea6/cityA-set.npz city && $SIM_PYTHON sim/bake.py cityA 448 87     # P 的海
python -m shots.take_open sea           # A2 的远海
$SIM_PYTHON sim/jewel.py               # 室内瀑布
$SIM_PYTHON sim/jet.py                 # 鱼尾狮的水柱
$SIM_PYTHON fx/jet_bake.py             # 水柱成面
$SIM_PYTHON sim/shore.py               # 岸边，只有第一版的几个镜头用
$SIM_PYTHON fx/lagoon.py bake          # 棋盘水底的光
$SIM_PYTHON sim/glass.py duck --dest ../assets/v2/lens      # 镜头上的水；mouth、falls 同理
python fx/plop_bake.py                 # J 的落水
python models/towel.py peep && python -m fx.hand slip      # 布料，CPU；models/towel.py 用 clang++ 编译，fx/hand.py 用 g++ 编译
python shots/take_city.py hen          # D 里平面剪影走的路
python fx/tape_bake.py                 # F 的终点带，不需要显卡；结果 fx/tape.json 已附上
```

这些命令没有在这个整理过的文件夹里重新跑过。

## 四、文件表

### blender/

| 文件 | 作用 |
|---|---|
| `kit.py` | 建模的基本工具：网格、曲线、材质、看样图。所有模型脚本都用它 |
| `layout.py` | 地图：海岸线、一圈 52 个格子、每座建筑的位置 |
| `layers.py` | 渲染之后可选的几层；长镜头基本不用 |
| `assemble.py` | 把模型、地图、材质拼成整座城 |
| `turning.py` | 车削件：棋子的底座、格子的边 |
| `film.py` | 镜头的登记、场景、相机、渲染、续画、编码 |
| `daily.py`、`dailies.py` | 480p 小样；后者一直运行，先画改动过的镜头 |
| `go`、`shot`、`takes-final` | 看模型、看镜头、画成片尺寸 |
| `lane` | 一张显卡上排队：等位置、等显存，每个进程绑 6 个核 |
| `r`、`finals-pull` | 送到另一台机器上画，再取回。地址只从环境变量来 |
| `models/` | 每个模型一个脚本，`build()` 返回部件 |
| `fx/` | 光（`sky.py`、`panorama.py`）、半透明与反光（`skin.py`）、草地（`lawn.py`、`meadow.py`）、车流（`life.py`）、鸟、雨、镜头上的水（`glass.py`、`lens.py`）、卡片（`event.py`） |
| `shots/` | 镜头。13 条长镜头在 `take_*.py`、`towel.py`；`joints.py` 是相邻两条共用的接缝 |
| `sim/` | 水的模拟 |

### compose/

| 文件 | 作用 |
|---|---|
| `takes.py` | 全片的顺序和长度，写出 `index.html`，也做快速预览 |
| `events.py` | 把视频或照片按四角和遮罩放进卡片，检查有没有漏空 |
| `holo.py`、`holo_cut.py` | 一张分层的镭射卡 |
| `wet.py` | 镜头上的水 |
| `ride60.py`、`dome.py` | H、I 的 60 fps 段和穿过玻璃穹顶的几帧 |
| `gel.py`、`sea.py` | 两处接缝（E→F 终版改用 `compose/gel_clear/` 的透明凝胶） |
| `hen.py`、`hand.py`、`album.py` | 平面剪影和相册，需要自己的素材 |

### audio/

| 文件 | 作用 |
|---|---|
| `v2/build.py` | 乐器库：全部由公式合成 |
| `library.py`、`textures.py`、`title.py`、`build.py` | 第一版完整的声音 |
| `v4` 到 `v8` | 后来每次改动各自的脚本，只重做改到的部分 |
| `v10`、`v10b` | 最后两版局部修补与校验脚本；需以 `v9` 的四条分轨为起点（`v9` 脚本未保留） |
| `measure.py`、`verify*.py` | 响度、峰值、起音位置、循环处的检查 |
| `recordings.csv` | 用到的 18 段实地录音各是什么。录音本身不公开 |

乐器不需要录音就能单独试听：

```bash
cd pipeline/audio && python - <<'PY'
import library, soundfile
v = library.v; v.create_rng(7)
soundfile.write('note.wav', v.tines(64, 1.), 48000)
PY
```

### 其他

| 文件 | 作用 |
|---|---|
| `build_model.py`、`export/plain.py` | 导出模型；后者把着色节点换算成平均色 |
| `export/export_models.py`、`export/check_models.py` | 模型多格式转换与批量打开检查（详见 [`export/README.md`](export/README.md)） |
| `export/export_glb.mjs`、`export/make_library.py` | 模型库还原、清单生成与压缩打包（含历史解包脚本 `export/unpack_glb.mjs`） |
| `fetch_assets.py` | 下载并校验天空 |
| `index.html`、`hyperframes.json`、`package.json` | 装配成片的页面 |

### 局部合成和修补

以下命令在各自的目录下运行。

- `compose/gel_clear/curl.py` 用 CUDA 计算胶体和气泡，运行 `python curl.py`。
- `inspect_flow.py` 画出缓存的两个投影，运行 `python inspect_flow.py`。
- `stage.sh` 将脚本和缓存复制到另一份工程，运行 `bash stage.sh 目标目录/pipeline`。
- `pictures.sh` 依次运行 `draw.py` 渲染 E、F，`clearplate.py` 渲染背景，运行 `bash pictures.sh 1080`。
- `optics.py` 用 `surface_field.py` 计算厚度和折射，由上一步调用，也可运行 `python optics.py E目录 F目录 输出目录 背景目录 cache`。
- `finish.sh` 将过渡接回 F，运行 `bash finish.sh F视频绝对路径 [前段目录 后段目录]`。
- `preview.sh` 把过渡放回成片，运行 `bash preview.sh 成片绝对路径`。
- `review.sh` 和 `sheet.sh` 分别检查预览和原图，运行 `bash review.sh` 和 `bash sheet.sh`。
- `compose/eaten/pictures.py` 渲染 J 的局部画面，运行 `python pictures.py final 1080`。
- `proof.py` 和 `sequence.py` 比较局部和连续帧，依次运行 `python pictures.py full`、`python pictures.py sample 83 85 86 94 104`、`python proof.py sample`、`python sequence.py sample`。
- `compose/patch/paths.py` 读取原片和补帧目录，先设 `export FILM=原片路径 FIX_DIR=补帧目录`。
- `project.py` 投影道路范围，运行 `python project.py`。
- `film.py` 调用 `drops.py`、`road.py`，读取 A2.mp4、D.npy、Fnew 和 waterD 等补帧素材，运行 `python film.py duck gel road water table`。
- `join.sh` 复制其余片段和音轨，运行 `zsh join.sh 新片.mp4`。
- `check.py` 对照修补前后的帧，运行 `python check.py 新片.mp4`。

### 4K HDR

- `blender/hdr.py` 输出线性 EXR、遮罩和曝光表，在 `blender` 下运行 `python hdr.py E 0:195`。
- `compose/hdr/light.cpp` 计算高光和 HLG，在 `compose/hdr` 下运行 `clang++ -std=c++17 -O3 -dynamiclib light.cpp -o light.dylib`，以下命令也在这里运行。
- `delivery.py` 分段生成 4:2:2 和 4:2:0 两版，运行 `python delivery.py 成片.mp4 --cache ../../blender/out/hdr --strict`，后者使用 macOS VideoToolbox。
- `finish.py` 调用 `originals.py`、`rules.json` 和 `source_grade.py` 合成原片和线性图，随 `python delivery.py 成片.mp4 --fetch` 运行。
- `inspect_part.py` 和 `colour_check.py` 检查分段的编码和颜色，由 `delivery.py` 调用。
- `relay.py` 在挂载目录间复制并校验素材，运行 `python relay.py 源目录 目标目录`。
- `transfer.py` 按帧取素材，供 `--fetch` 使用，可设 `export HDR_ROOTS=目录一:目录二`。
- `ahead.py` 按 `budget.py` 的磁盘余量预取素材，运行 `python ahead.py`。
- `sunset.py` 提取 E 的黄昏帧，运行 `python sunset.py`，检查后运行 `python approve.py sun`。
- `night.py` 处理预取的分段并调用 `complete.py` 汇总，先设 `export FILM=成片路径`，再运行 `python night.py`，可用 `HDR_MIX` 指定混音文件。
- `quotient.py` 生成亮度比对图，运行 `python quotient.py`，检查后用 `python approve.py 0000-0120` 等命令逐段确认并释放缓存。
- `verify.py` 检查色彩标记、时间戳和解码，运行 `python verify.py 输出.mp4`。
- `mend.cpp` 混合局部画面并延续太阳高光，运行 `clang++ -std=c++17 -O3 -ffast-math -dynamiclib mend.cpp -o mend.dylib`。
- `mend.py` 读取 `FILM`、凝胶图目录 `HDR_GEL` 和观众遮罩目录 `HDR_COLLAGE`，运行 `python mend.py` 修复分段，可指定分段编号，再运行 `python mend.py --join` 合并。
- `temporal.py` 检查亮度跳变和局部闪烁，运行 `python temporal.py 输出.mp4`，单个分段可加 `--part 起始帧 结束帧`，不含结束帧。
- `test/tags.py` 比较两种编码的颜色，运行 `python test/tags.py`。

## 五、这里没有的东西

- 卡片里的照片和视频，相册，两处平面剪影，18 段录音。
- 少数贴图和 A2 开头的实拍天空没有收录，对应位置留空或为素色，日志里写 `NO PICTURE`。
- v9 的脚本未保留。它与 v8 只差两段相册底声，且含未公开录音的四条 v9 分轨不在仓库内。
- v4 到 v8、v10 与 v10b 都要接着前一版的分轨和录音才能运行，不能从零重放。
- 早期 1080 整片检查脚本没有收录。
