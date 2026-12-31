# 成片装配、质检与局部修补

13 条长镜头在云端逐帧渲完后，还要回到本地完成卡片画面贴合、镜头水珠、高速 60 fps 拼接、网页时间线装配、多轮质检、局部窗口修补，以及最后一夜的 4K HDR 重渲与外部核查。本文对照仓库内的实际脚本记录完整装配链路，并如实区分哪些脚本已公开、哪些只在制作期运行过而未保留在仓库中。

## 一、装配总链

```mermaid
flowchart LR
  P3[云端 3D 底片与遮罩<br>assets/v2/3d/] --> EV[compose/events.py<br>本机贴入卡片与全息层]
  EV --> SP[compose/wet.py · ride60.py · dome.py<br>镜头水珠、真 60 fps 与穿穹顶]
  SP --> SM[compose/gel.py · sea.py<br>两处跨段接缝]
  SM --> TK[assets/v2/takes/*.mp4<br>13 条长镜头]
  AU[assets/audio/final/*.wav<br>四轨 48 kHz 24-bit 声音] --> IX[compose/takes.py index<br>生成 pipeline/index.html]
  TK --> IX
  IX --> HF[hyperframes@0.10.79<br>check 与 render 60 fps H.264]
```

## 二、本机后期合成：卡片、水珠、真 60 fps 与穿穹顶

### 1. 事件卡贴图与漏空检查（`pipeline/compose/events.py`）

云端渲染出的 `<take>.mp4` 里，卡片照片窗口对相机只保留了黑色清漆反光；真正的照片和实拍短片由本机 [`pipeline/compose/events.py`](../pipeline/compose/events.py) 读入 [`cards.json`](../pipeline/cards.example.json) 后按遮罩叠上去：

- 读入 `<take>-matte.mp4`（无损色度 `libx264rgb -crf 10`，RGB 三通道分别对应最多三张同屏重叠卡片的覆盖率）和 `<take>-cards.json`（每帧 5 个快门子帧的窗口四角坐标）。
- 卡片运动幅度越大，脚本在快门内自动插值越多子帧（1 到 40 个）逐一做单应变形再求平均，使二维视频精确吃上三维快门运动模糊；随后按镜头虚焦直径做圆盘模糊，遇到水滴时先按斯涅耳定律做球冠折射（`refract_print`），在线性光空间加回黑窗反光之下。
- 孔雀卡额外调用 [`pipeline/compose/holo.py`](../pipeline/compose/holo.py) 叠加分层全息箔光。
- **自动漏空拦截**：每一帧都会计算遮罩上未被任何卡片认领的剩余面积；若超过画面面积 **0.4%**，脚本输出 `HOLES`，在成片尺寸下直接中止，防止黑洞漏进成片。

### 2. 镜头水珠、真 60 fps 与穿过玻璃穹顶

- **镜头上的水（[`pipeline/compose/wet.py`](../pipeline/compose/wet.py)）**：把预烘的水珠折射层按精确帧号叠到三段长镜头上——`A2` 从 60 fps 第 184 帧起，`H` 从第 `8 + 36` 帧起（强度 0.9），`I` 从第 `8 + 7` 帧起（强度 0.8）。
- **真 60 fps 过山车与相册段（[`pipeline/compose/ride60.py`](../pipeline/compose/ride60.py)）**：其余长镜头按 30 fps 渲染、成片每帧放两次；只有 `H` 全段和 `I` 的三段（开头 `SPAN=-4:70`、相册出现 `70:93.5`、相册收起与离场 `478:537.5`）通过 `FPS60=1` 实渲了半帧位置（`f + 0.5`，不是光流插值）。`film.py` 本身不为 60 fps 帧序列编码，需先用 FFmpeg 按 BT.709 封装（命令见 [`pipeline/README.md`](../pipeline/README.md)），再依次跑 `ride60.py start`、`cards`、`I long`、`end`、`wet2` 拼接并用 `ffprobe` 逐段核对包数，差一帧即中断。另外，`I` 的终版成片素材在 12-30 17:21 曾做过一次单独调整，对应脚本在整理时未能找到。
- **穿过星耀玻璃穹顶（[`pipeline/compose/dome.py`](../pipeline/compose/dome.py)）**：`I` 的第 48.5 至 52.5 帧（半步进）贴近玻璃外壳，另加渲两套无壳（`BARE=3`）与仅钢网（`BARE=1`）底片，合成时按距离渐进还原外壳并叠加低太阳径向炫光。
- **两处接缝与统一色彩管道**：[`pipeline/compose/gel.py`](../pipeline/compose/gel.py)（早期 E→F 接缝，终版改用 [`compose/gel_clear/`](../pipeline/compose/gel_clear/) 的透明凝胶折射过渡）和 [`sea.py`](../pipeline/compose/sea.py)（88-towel→J）让接缝两边共用同一相对帧号。所有用 OpenCV 读视频的后期脚本均改走 FFmpeg 原始帧管道，显式声明 `in_color_matrix=bt709:in_range=tv:out_range=pc` 与输出 `bt709`，规避 OpenCV 默认色彩矩阵造成的偏色。

![同一条路线，60 帧版](../media/docs/film/ride-last-take.jpg)

*同一条路线，60 帧版*

## 三、用 HyperFrames 装配成片（`pipeline/compose/takes.py`）

全片 13 段长镜头（总计 260 拍、121.333333 秒、7,280 帧）的顺序与微叠化规则集中写在 [`pipeline/compose/takes.py`](../pipeline/compose/takes.py)：

- **手柄与对齐**：每条长镜头前后各多渲 4 帧手柄（`HANDLE = 4`，30 fps）。`takes.py index` 生成的 [`pipeline/index.html`](../pipeline/index.html) 里，所有 `<video>` 统一从 `data-media-start="0.141667"` 读起——即 `4.25 / 30` 秒，在 60 fps 文件里正好落在第 8 帧（第 0 拍首帧）的正中间，避免浮点边界跳帧。
- **五处极短叠化**：`SOFT = {'A2': 2/30, 'A3': 2/30, 'C': 4/30, 'D': 2/30, 'F': 2/30}`。这五处让前一条多播进手柄帧，同时用 GSAP `tl.fromTo` 在 `SOFT[n] - 1/60` 秒（0.050000 秒或 0.116667 秒）内将下一条不透明度从 0 线性推到 1，抹平极细微的远海或跨天反差；其余接缝均为硬接。
- **音轨直加**：`index.html` 将 `assets/audio/final/` 下的 `music.wav`、`sfx.wav`、`field.wav`（存在 `album.wav` 时一并写入）全部以 `data-start="0"`、`data-volume="1"` 挂载，所有 `<video>` 静音。

常用预览与交付命令（取自 [`pipeline/compose/takes.py`](../pipeline/compose/takes.py) 与 [`pipeline/package.json`](../pipeline/package.json)）：

```bash
python pipeline/compose/takes.py draft       # 用 480p 小样拼 drafts/film-480p.mp4
python pipeline/compose/takes.py small       # 用成片素材拼 drafts/film-720p.mp4（约一分钟，仅供看片）
python pipeline/compose/takes.py index       # 写出 pipeline/index.html
cd pipeline && npm run check                 # 等价于 npx --yes hyperframes@0.10.79 check
cd pipeline && npm run render                # 等价于 npx --yes hyperframes@0.10.79 render --fps 60 --quality delivery
```

整理后的目录里，已用彩条替身实测跑通 `takes.py index` 与 `takes.py small`（产出 3,640 帧、30 fps、121.333 秒，`hyperframes lint` 0 错误 0 警告）。实际交付的终版成片编码规格为：H.264 High、`yuv420p`、约 25 Mbit/s、x264 `crf 14`、AAC 约 192 kbit/s（文件约 390 MB）。

## 四、检查体系：哪些脚本在仓库里，哪些靠审片与外部核查

### 1. 本仓库内可直接运行的检查脚本

| 脚本 / 命令 | 检查内容 |
|---|---|
| `python pipeline/build_model.py <id>` | 写出的 `.glb` 重新读回，核对三角面数差与外包围盒尺寸差（上限 0.2%） |
| `python pipeline/export/check_models.py models/glb/*.glb` | 在 Blender 中逐个打开 `.glb`，查 `extensionsRequired`、面数、尺寸、贴图解码、反向法线占比（阈值 5%）与动画/形变名 |
| `python pipeline/compose/events.py <take>` | 检查卡面 AOV 遮罩中未被填充的漏空面积（> 0.4% 报错并停机） |
| `python pipeline/compose/ride60.py check <file.mp4> <frames30>` | 用 `ffprobe` 实数视频包数是否等于 `2 * frames30` |
| `python pipeline/blender/sim/check.py <name>` | 检查流体缓存网格形状、接缝连续性与随机跳帧读取 |
| `pipeline/audio/measure.py`、`v*/verify*.py`、`v7c/check.py`、`v10/verify.py`、`v10b/check.py` | 回读响度、真峰值、起音对位、未改动段逐采样零误差与首尾循环平滑度 |
| `pipeline/compose/patch/check.py` | 对照局部窗口修补前后的帧与接缝跳变 |
| `pipeline/compose/hdr/inspect_part.py`、`colour_check.py`、`quotient.py`、`verify.py` | 检查 4K HDR 分段编码、色彩转换、高光比值图、色彩标记与全片解码 |
| `cd pipeline && npm run check` | HyperFrames 页面结构与时间线校验 |

> **未在磁盘上找到的检查脚本**：制作期曾对早期 1080 成片跑过一份全片级自动检查（核对总帧数 7,280、黑帧、闪帧与相邻帧最大跳变），但在整理开源仓库时，该脚本未找到，**不在本仓库内**。

### 2. 人工审片、接触表与防丢活审计

机械指标只能兜底，找得出节奏、质感和遗漏的还是逐帧人看：

- **接触表对照**：把第一次整片小样和终版成片按时间顺序排成接触表，一眼就能比出整体色彩、构图、空白段补齐与光影演进。
- **分段原尺寸盲审**：Neon 分段打开 1080×1920 原图逐帧挑刺，按“屏幕占比 × 停留时长 × 粗糙度”排弱资产清单（对应提示词见 [`prompts/briefs/17-review-weak-asset-audit.md`](../prompts/briefs/17-review-weak-asset-audit.md)）。
- **防丢活审计与反驳验证**：85 镜合并成长镜头后，曾发生开场水珠、车流、滨海湾夜灯和花园雨树鸽子静默漏接的事故；专门派代理逐项核对既有模块与实帧截图，确认确实缺失且并非主动删改后逐一补回。

<table>
  <tr>
    <td><img src="../media/docs/film/first-full-draft-sheet.jpg" alt="第一次整片小样" width="100%"></td>
    <td><img src="../media/docs/film/night-bay-upright.jpg" alt="滨海湾夜景的三版" width="100%"></td>
  </tr>
  <tr>
    <td align="center">第一次整片小样</td>
    <td align="center">滨海湾夜景的三版</td>
  </tr>
</table>

## 五、不重编全片：五个局部窗口修补

当 121.33 秒的 1080 成片只需要改动几段时，重跑整条 HyperFrames 既慢又容易牵动别处。做法是在两个关键帧之间切出局部窗口，只重编这些窗口，其余视频数据包与整条音轨直接流复制拼回。12-30 下午临时换两张卡片所用的脚本未保留，最后一夜修补五个窗口的完整脚本已收录在 [`pipeline/compose/patch/`](../pipeline/compose/patch/)（`paths.py`、`project.py`、`drops.py`、`road.py`、`film.py`、`join.sh`、`check.py`）。

### 1. 五处修改与接缝检查

作者看完 1080 成片后提出五处修改（60 fps，全片共 7,280 帧）：

1. **小黄鸭上方镜头水珠（364–613 帧）**：重修水珠外观（`drops.py`）。
2. **能量胶过渡（3374–3601 帧）**：替换为透明折射凝胶（见 [04-light-water-sim.md](04-light-water-sim.md) 与 [`compose/gel_clear/`](../pipeline/compose/gel_clear/)）。
3. **花园小路与北侧道路尽头（3960–4233 帧）**：其中一条长镜头里，北侧道路原本直接在草坪边戛然而止，现改成回转环岛并在后面补了六丛灌木。道路加长后，原本从路头起算的白色虚线跟着整体位移，因此必须锁住原有虚线节奏的起点（`lead`），保证未改动路段不跳动（`project.py`、`road.py`）。
4. **落水前的水面（7026–7089 帧）**：替换落水前的水面补帧。
5. **片尾餐桌（7218–7279 帧）**：盒盖合回时，桌上的早餐已经吃完。空盘、面包屑和咖啡渍都是新建模型（[`pipeline/blender/fx/eaten.py`](../pipeline/blender/fx/eaten.py)、[`pipeline/compose/eaten/`](../pipeline/compose/eaten/)），只放进最后 62 帧。

![北侧道路尽头：修改前后](../media/docs/film/street-turning-circle-before-after.jpg)

*北侧道路尽头：修改前后*

<p align="center">
  <img src="../media/docs/film/table-eaten-before-after.jpg" alt="片尾餐桌：修改前后" width="75%"><br>
  <em>片尾餐桌：修改前后</em>
</p>

[`film.py`](../pipeline/compose/patch/film.py) 只重编五个关键帧窗口，[`join.sh`](../pipeline/compose/patch/join.sh) 复制其余全部视频包与音轨拼合。完成后逐项核对：比较全部视频包，确认只有五个窗口有差异；音轨 MD5 完全一致；整部文件完整解码；通过 [`check.py`](../pipeline/compose/patch/check.py) 查验每处接缝前后的帧间步长。

拼好后又请独立视角看了一遍，揪出两处各只有几帧的小错：水珠有 4 帧退回了旧颜色；能量胶袋口在相邻两帧间直接从深色铝箔跳成了透明凝胶。两处按同一套窗口修补方式重修——袋口用遮罩做三帧过渡：第一帧保留 58% 原深色内壁，第二帧压暗 30%，第三帧起完全透明。

### 2. 局部窗口无损拼接的三个对齐要点

1. **在两个关键帧（IDR）之间切窗，并锁死 SPS / PPS**：重编窗口的 H.264 profile、level、色域标签（`bt709`）、色彩范围（`tv`）、时基与编码头参数必须与主片一致，否则拼接点会花屏或拒播。
2. **精准 seek 宁减勿加**：用 FFmpeg `-ss` 定位第 `n` 帧时，浮点舍入容易偏后一帧；定位须从 `n / fps` 减去极小余量，再按实数包数回查切口（[`ride60.py`](../pipeline/compose/ride60.py) 同样每切一刀立刻校验包数）。
3. **对齐源画面与浏览器导出亮度**：HyperFrames 经浏览器管线导出的画面比直接读源视频暗约 **1.65 级（8-bit 亮度尺度）**；跨源直拼时须做同向亮度对齐或差值叠加，并抽切口前后连续帧查均值，避免亮暗台阶。

## 六、4K 60 fps 与 HDR 制作

既有长镜头底片只有 1080×1920、8-bit。为了产出 4K HDR 版本，最后一夜通过 [`pipeline/blender/hdr.py`](../pipeline/blender/hdr.py) 在两台租用 RTX 5090 上把全部场景重新渲染为 2160×3840 场景线性 16 位浮点 EXR（原本 30 fps 的段落按 30 帧算，原本真 60 fps 的段落按 60 帧算）。

后期合成与编码脚本位于 [`pipeline/compose/hdr/`](../pipeline/compose/hdr/)（`light.cpp`、`finish.py`、`originals.py`、`rules.json`、`source_grade.py`、`delivery.py` 等）：

- **分层取源，不在同处混叠**：画面上没有叠加物的地方直接用新渲的 4K 底片；只有在卡片、文字、平面剪纸等真实叠层之下，才回退取 1080 成片；照片则直接取原始全尺寸文件。因为云、水滴和树在重算模拟或风场后位置会略有偏移，4K 序列绝不和 1080 成片在同一区域混合。
- **色彩与交付规格**：采用 **BT.2020、HLG**，纸白定在 **203 nits**，高光最高推至约 **1,000 nits**。交付两份成片：10-bit 4:2:2 母版（约 150 Mbit/s）和面向手机的 10-bit 4:2:0 HEVC 文件。实测并放弃了 4:4:4——在三张测试图上，最差千分之一像素与 4:2:2 只差 1 到 7（按 255 计），肉眼看不出区别，且能播放 4:4:4 的设备很少。
- **白天与夜景的差别**：作者最先看到的一帧白天画面，和普通 SDR 成片几乎看不出差别；HDR 真正拉开差距的是黄昏与夜景——灯、太阳和反光。

![1080 与 4K 细节对照](../media/docs/film/1080-and-4k-detail.jpg)

*1080 与 4K 细节对照*

过程中有三处故障，全都不是工具自检报出来的，而是靠看图和测量发现：

1. **全片绿色偏强 10%–22%**：送进 ffmpeg 的原始帧没有带色彩标签，ffmpeg 把它当成 BT.601 又往 BT.2020 转了一遍。排查方法是送入一块已知数值的平色块，要求输出还原同值（此前 431/381/543 被转成了 444/382/533）。
2. **车站顶灯五盏只亮三盏**：旧的提亮门限拿像素和周围环境比较，导致边上两盏灯没过线；改成只看像素自身源值后恢复。
3. **初版提亮太阳在云、高塔和海平线上描出亮边**：亮度统计完全合规，画面却错了。改用只依赖到太阳距离和像素自身亮度的平滑光晕，并由 [`quotient.py`](../pipeline/compose/hdr/quotient.py) 把“新亮度除以旧亮度”画成比值图核查——画面必须是一团没有轮廓线的柔光。

<table>
  <tr>
    <td><img src="../media/docs/film/hdr-sun-outline.jpg" alt="太阳提亮：描边故障" width="100%"></td>
    <td><img src="../media/docs/film/hdr-sun-glow.jpg" alt="太阳提亮：平滑光晕" width="100%"></td>
  </tr>
  <tr>
    <td align="center">太阳提亮：描边故障</td>
    <td align="center">太阳提亮：平滑光晕</td>
  </tr>
</table>

## 七、交付前的外部对照核查

凌晨 04:00 至 05:30 做了最后一轮检查。管线自带的检查脚本（[`verify.py`](../pipeline/compose/hdr/verify.py)、[`inspect_part.py`](../pipeline/compose/hdr/inspect_part.py)、[`colour_check.py`](../pipeline/compose/hdr/colour_check.py)）对全部段落都报了通过：帧数、色彩标签、全片解码、缺帧检查均无异常。

但换由外部独立再做一遍对照，还是找出了实质问题。做法很简单：把 4K 成片全部 **7,280 帧**摆在 1080 终版旁边，只问一个问题——**哪一帧 4K 跳了，而 1080 没跳？**

共查出七类问题：
- 一帧持续 1/30 秒的坏画面盖住了一行字；
- 白云和片尾白场比 1080 成片更亮，在 4K 底片与成片底图切换处出现肉眼可见的台阶（全帧平均亮度差最高达 **31 nits**）；
- 透明能量胶袋口在 5 帧内明—暗—明跳动；
- 太阳光晕在相邻两帧间突然消失；
- 某处地面多出一块亮斑；
- 三个场景漏掉了小块平面剪纸；
- 一张飞过的卡片边缘锐利，而原片里带有模糊。

大多数问题的根因相同：每一层单独看都对，错出在两套来源（4K 底片、1080 成片底图、独立剪纸）之间的接缝上。由此定下规则：**大片白色必须停在普通成片的亮度，只让太阳、灯、反光点这类小面积发光体往上走。**

所有问题都没有重渲三维，只重编受影响段落再拼回。最终交付规格：
- 1080×1920，60 fps，121.33 秒，7,280 帧；
- 2160×3840 HDR（HLG、BT.2020）：10-bit 4:2:2 母版与 10-bit 4:2:0 HEVC 手机版；
- 声音（`v10b`）：综合响度 **−14.2 LUFS**，真峰值 **−1.8 dBTP**。

---

相关文档：[机位、长镜头与事件卡合成](05-staging-long-takes-cards.md) · [声音设计](06-sound.md) · [云端单卡渲染](07-cloud-render.md) · [踩坑与返工复盘](09-postmortem.md) · [管线代码说明](../pipeline/README.md)
