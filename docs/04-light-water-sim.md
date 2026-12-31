# 光影、水体与物理模拟的设计思路

SINGAPOLY 的核心质感目标是“像在自然光下用微距镜头拍出来的精良微缩桌游”，而不是廉价塑料玩具，也不是沉闷写实的灰暗建筑漫游。这一目标决定了灯光、材质、地面、水体与天气模拟的所有取舍。

## 一、灯光重构：如何消灭正午硬光和塑料感

早期渲染有两个问题：光线过硬过正，物体与桌面之间缺少接触阴影。排查下来，根因不在渲染器采样数，而在布光与反射结构。

### 1. 从纯色背景纸到按光线拆分的 HDRI（`pipeline/blender/fx/sky.py`）

最初为了保留桌游棚拍的鲜亮黄底，整座城直接架在发光纯色背景纸上，配太阳灯和三盏大面光。结果金属、玻璃、水面和白瓷反射出来的全是僵硬的白方块，阴影边缘也缺乏天空漫射的冷暖变化。

改造办法是引入三张 Poly Haven CC0 2K 纯天空 HDRI（白天、黎明、夜蓝调，见 [`pipeline/blender/hdri/README.md`](../pipeline/blender/hdri/README.md)，通过 `python pipeline/fetch_assets.py` 下载），在 [`pipeline/blender/fx/sky.py`](../pipeline/blender/fx/sky.py) 中先把 HDRI 自带的太阳圆盘裁平（继续用可控软太阳灯充当主光，并把天空亮侧转到与主光一致），再按 Cycles 光线路径一分为三：
- **漫射环境光**：缩小并三次盒式模糊，下半球补入暖色地面反弹光，给城市柔和无噪点的全局底光。
- **镜面反射环境**：保留完整 2K 云层与贴近影片色板的蓝天，并把高空云朵适度提亮，让只反射约 4% 环境光的白瓷与海面也能吃出柔和的天光层次；同时对平铺背景纸关闭 `visible_glossy`，避免反射出纸片。
- **镜头直视**：可按需要显示纯色背景纸或天空。

<table>
  <tr>
    <td><img src="../media/docs/process/sky-1-paper-and-painted-sky.jpg" alt="平色背景与天空" width="100%"></td>
    <td><img src="../media/docs/process/sky-2-six-skies.jpg" alt="六个时刻的天空" width="100%"></td>
  </tr>
  <tr>
    <td align="center">平色背景与天空</td>
    <td align="center">六个时刻的天空</td>
  </tr>
</table>

### 2. 长镜头 360° 环绕云天与侧光纪律（`pipeline/blender/fx/panorama.py`）

当全片从 85 个固定机位改成自由旋转的 13 段长镜头后，原本按单机位在屏幕空间绘制的积云失效了。[`pipeline/blender/fx/panorama.py`](../pipeline/blender/fx/panorama.py) 联合 [`fx/skies.py`](../pipeline/blender/fx/skies.py) 与自写 CUDA 积云程序 [`fx/cumulus.cu`](../pipeline/blender/fx/cumulus.cu)，生成 **12288 像素宽**的 360° 环绕全景云图，围绕罗盘布置 16 组不同尺度和仰角的积云带（保证每个方向每 60° 都有主云与大块安静蓝天），为 `late / night / dawn / morning / day / rain / dusk` 七个时段分别渲染一次并缓存为 EXR。也因此，带 `sky=` 的 8 条长镜头（A3、C、D、E、F、H、I、P）在首次生成天空时需要 NVIDIA 显卡与 `nvcc`。

在跨时段长镜头（例如夜跑到天亮、晴天转暴雨再转黄昏）里，全景图、太阳方位与高度角、色温强度、建筑夜景灯光（`set_night`）和远处海天衔接色同步平滑插值，太阳方位角做展开处理以防欧拉角跳变。

后期审片时发现，A3、C、D 几段白天镜头里太阳刚好落在镜头正后方，把阴影全藏到棋子背后，又出现了闪光灯式的平光。最终在 `fx/panorama.py` 加入了逐段 `SIDE` 侧光偏转表，强制晴天太阳偏离镜头轴线 60°–112°，让每枚棋子都能在侧面投出清晰柔和的落地影。

![海平线的三种天空](../media/docs/film/horizon-three-skies.jpg)

*海平线的三种天空*

### 3. 早餐桌静物光影与首尾循环一致

开场与结尾共用的黄桌面（[`pipeline/blender/shots/take_open.py`](../pipeline/blender/shots/take_open.py)）早期光源方向混乱、材质发假。拆解后发现四个具体问题：
1. 四面均匀补光导致没有主方向，过饱和的暖色漫反射把盘子底部染成发光的橘黄光晕，缺乏贴地暗线，物体看起来像贴上去的。
2. 盒盖缺少纸纹、微弱漆面反射和光强衰减，边缘过于锋利。
3. 桌面只是平涂色块，没有漆面微结构。
4. 瓷杯、蛋黄、吐司、鸡饭与不锈钢勺缺少真实釉面与湿润高光。

重构后改为模拟南洋咖啡店上午的**单向窗光**：先在同一机位测试四种光，最终选定左上角一盏大而有方向感的暖白主光，所有影子统一向右下方延伸，贴地处收紧变暗、远处自然散开，阴影偏中性微冷；同时给盒盖补齐纸纹、折叠圆边与盖底缝隙，给餐具补齐釉面窗影。12-30 版本里片尾 `J` 与片头 `A1` 共用同一套未动过的桌面，末帧与首帧像素均差仅 **0.76 / 255**；最后一夜在片尾最后 62 帧换上了吃完后的餐具与咖啡渍（[`pipeline/blender/fx/eaten.py`](../pipeline/blender/fx/eaten.py)），桌面灯光与盒盖位置仍保持一致。

<table>
  <tr>
    <td><img src="../media/docs/process/table-light-1-four-studies.jpg" alt="同一张桌，四种光" width="100%"></td>
    <td><img src="../media/docs/process/table-light-2-before-after.jpg" alt="早餐桌：改光前后" width="100%"></td>
  </tr>
  <tr>
    <td align="center">同一张桌，四种光</td>
    <td align="center">早餐桌：改光前后</td>
  </tr>
</table>

![早餐桌的四个阶段](../media/docs/film/breakfast-light-four-stages.jpg)

*早餐桌的四个阶段*

## 二、材质通透感与缝隙色：`pipeline/blender/fx/skin.py`

在全城拼装完成后，[`pipeline/blender/fx/skin.py`](../pipeline/blender/fx/skin.py) 按材质名称统一加强次表面散射（SSS）与环境光遮蔽（AO），而不是把所有物体一股脑调透：

- **为什么选 `BURLEY` 而非 `RANDOM_WALK`**：程序化建模生成的许多建筑和雕像由多层开放薄壳拼合。实测用 `RANDOM_WALK` 时，光线会在壳缝处泄漏，导致鱼尾狮眉间发灰失神、棋盘格子泛蓝；默认改用 `BURLEY` 后可控且稳定，只有封闭的榴莲果皮保留 `RANDOM_WALK`。
- **按物体厚度分级**：对鱼尾狮白瓷和艺术科学馆花瓣，利用反向内部 AO（`AmbientOcclusion(inside=True)`）测出耳朵、鬃毛脊、花瓣边缘等薄处，仅在薄且敞开迎光的部位给较长暖色散射路径，厚处和凹槽保持短中性路径，防止凹槽发粉或显脏。
- **克制使用**：白墙只给极短散射（短于窗框细条宽度），防止建筑立面像融化的蜡；榴莲刺尖用内部厚度遮罩压低散射，保住木质干刺尖，不让果皮绿光渗上去；沙地经实测（0.085、0.25、0.45 三档路径）后刻意不加 SSS——要么看不出变化，要么把椰树阴影冲糊，还白白拖慢全屏像素。
- **清理脏灰凹槽**：基础材质的 AO 会把白色物体缝隙压成脏灰，`fx/skin.py` 将其改乘为偏浅的同色温暗调（白瓷保持中性微暖，墙面与格子略暖）。

![光透进材料：前后](../media/docs/process/material-1-subsurface-before-after.jpg)

*光透进材料：前后*

## 三、体积云、体积光与防闪烁草皮

- **体积云（[`pipeline/blender/fx/clouds.py`](../pipeline/blender/fx/clouds.py)）**：用几何节点把多组球体与四档反相 Voronoi 细胞、噪波丝缕写入体素网格，预存为 5 种 OpenVDB 资产（`heap / bank / tower / puff / loaf`），动画只做位移不重新生成体素。云层单独用透明底通道渲染，主场景中只放仅对阴影光线可见的隐形替身投出云影，并补充来自底部背景纸或城市夜光的向上反弹光，让云底带色彩而不发死灰。
- **体积光（[`pipeline/blender/fx/beams.py`](../pipeline/blender/fx/beams.py)）**：将所有物体临时置黑、只留受光空气，以半分辨率（540×960）独立渲染后用滤色（Screen）叠回主图。黎明光束用聚光灯节点切出薄光片对准地标，黑位做脚部截断（`toe`），绝不让全片蒙上一层发灰的雾。
- **四层一体草皮（[`pipeline/blender/fx/lawn.py`](../pipeline/blender/fx/lawn.py)、[`fx/meadow.py`](../pipeline/blender/fx/meadow.py)）**：草地由统一的空间场驱动，避免贴图与实体草之间出现生硬边界：
  1. `maps`：基于 ambientCG `Grass004`（CC0）制作去斑的扫描贴图与法线（[`pipeline/blender/tex/turf-scan.jpg`](../pipeline/blender/tex/README.txt) 与 `turf-normal.jpg`，共 9.5 MB，已随仓库附上），按六边形随机旋转平铺。
  2. `relief`：近景局部加密网格做地形微起伏，并在路缘与沙滩边缘自然收边压入。
  3. `blades`：近景生成真实草叶簇、三叶草与小花，且每簇草绑定在岛屿世界坐标而非镜头号，保证不同镜头看同一块草皮完全一致。
  4. `filter`：针对 Cycles 缺乏自动纹理过滤导致远景草地闪烁的问题，根据像素在地面的实际投影尺寸手写各向异性衰减——越远，高频草纹自动淡出，实体草叶变疏变宽以维持相同覆盖率。远俯拍镜头自动退化为纯贴图，不增加几何负担。

![光束与云：加入前后](../media/docs/process/light-1-beams-and-clouds-before-after.jpg)

*光束与云：加入前后*

## 四、水体与流体：按“微缩尺度”选求解器

所有水体特效遵循同一原则：**不为了炫技一律上重型三维流体，而是按镜头像素占比和微缩尺度选最稳的物理方案，且所有结果按帧预缓存，保证随机抽帧与渲染无求解依赖。** 流体求解运行在独立的 Python 3.12 + CuPy 环境中（[`pipeline/requirements-sim.txt`](../pipeline/requirements-sim.txt)，通过 `SIM_PYTHON` 指定），与 Blender 的 Python 3.13 分开；[`pipeline/blender/sim/check.py`](../pipeline/blender/sim/check.py) 用来核对缓存形状、接缝与随机跳帧读取。

### 1. 开场海面与海岛破水（`pipeline/blender/sim/plan.md`、`fx/sea.py`）

旧版开场水体用公式波纹配手工水丝，静止时勉强能看，海岛顶飞小黄鸭一动起来就露馅像塑料。重构时先写半页物理方案（[`pipeline/blender/sim/plan.md`](../pipeline/blender/sim/plan.md)），定下微缩尺度：**1 场景单位约 8 cm，水毛细长度 2.7 mm**——在这个尺度上表面张力明显，水花应当是细薄透亮的液膜与圆润小水珠，而不是狂风暴雨的大海浪。

求解分为三层耦合（[`sim/waves.py`](../pipeline/blender/sim/waves.py)、[`sim/tank.py`](../pipeline/blender/sim/tank.py)、[`sim/open_bake.py`](../pipeline/blender/sim/open_bake.py)、[`sim/bake.py`](../pipeline/blender/sim/bake.py)）：
- 远景海面用包含毛细波段的方向频谱（FFT）演化重力—毛细色散波；
- 小黄鸭航迹与涟漪用表面波求解器与浮体双向耦合；
- 破水冲击区在云端 RTX 5090 上用独立 CUDA/CuPy 环境跑局部三维 FLIP 槽，采样带形态键的真实沙滩地形作运动碰撞体，允许部分水体渗入多孔沙地留下退潮湿痕，避免整座岛在几帧内抬升时掀起遮住小黄鸭的“水墙”。

实测记录里，城市海面缓存 `sea6/cityA`（92 帧，含手柄）算了 **17.87 秒**，占盘 **573 MB**；开场缓存 `sea6/openA` 可直接反放用于片尾循环。

<table>
  <tr>
    <td><img src="../media/docs/film/shore-water-before-after.jpg" alt="同一机位的岸边海水" width="100%"></td>
    <td><img src="../media/docs/film/sea-around-island-before-after.jpg" alt="环岛海水：重做前后" width="100%"></td>
  </tr>
  <tr>
    <td align="center">同一机位的岸边海水</td>
    <td align="center">环岛海水：重做前后</td>
  </tr>
</table>

### 2. 鱼尾狮喷泉与室内瀑布（`sim/jet.py`、`sim/jewel.py`、`fx/jet.py`）

计算过鱼尾狮镜头像素后立刻放弃了全域 FLIP：喷口高出水面约 1000 像素，而嘴边水柱只有约 20 像素宽，若要保留 2 像素厚的液膜，三维网格精度需要小于半像素，代价失控。

由于喷泉本质是自由落体射流，[`pipeline/blender/sim/jet.py`](../pipeline/blender/sim/jet.py) 与 [`fx/jet_bake.py`](../pipeline/blender/fx/jet_bake.py) / [`fx/jet_surface.py`](../pipeline/blender/fx/jet_surface.py) 改为沿发射时间演化的拉格朗日流丝法：喷口施加相关速度扰动，水柱随重力加速按流量守恒收细，外层拉成薄片、缩颈并断裂为受空气阻力拖曳的水珠；水面则以真实岸线和圆台为反射边界按重力波色散推进。星耀樟宜室内瀑布同样由 [`pipeline/blender/sim/jewel.py`](../pipeline/blender/sim/jewel.py) 单独求解缓存，替代原先像发光柱子的版本。

<table>
  <tr>
    <td><img src="../media/docs/film/merlion-fountain-before-after.jpg" alt="喷泉：重做水流前后" width="100%"></td>
    <td><img src="../media/docs/film/airport-waterfall-before-after.jpg" alt="室内瀑布：重做前后" width="100%"></td>
  </tr>
  <tr>
    <td align="center">喷泉：重做水流前后</td>
    <td align="center">室内瀑布：重做前后</td>
  </tr>
</table>

### 3. 镜头上的水珠（`pipeline/blender/sim/glass.py`、`fx/lens.py`、`compose/wet.py`）

全片有三处水打在镜头玻璃上：小黄鸭顶飞入水（`A2`，60 fps 第 184 帧起）、鱼尾狮喷口冲出（`H`，第 8+36 帧起，强度 0.9）、星耀瀑布穿过水幕（`I`，第 8+7 帧起，强度 0.8）。水珠不在三维场景里挂在相机前慢渲，而是由 [`pipeline/blender/sim/glass.py`](../pipeline/blender/sim/glass.py) 算出水滴形态、[`fx/glass.py`](../pipeline/blender/fx/glass.py) 渲染光学层，再由本地 [`pipeline/compose/wet.py`](../pipeline/compose/wet.py) 调用 [`fx/lens.py`](../pipeline/blender/fx/lens.py) 折射叠加到 60 fps 画面上。

这一步踩过明显弯路：早期版本的水珠在逆光下边缘发灰发黑，像贴了一层脏塑料膜；经多轮审片重做光学折射与高光层后，鱼尾狮出口与瀑布两处的灰边消失，小黄鸭一处仍略灰，最后一夜通过局部窗口修补（[`pipeline/compose/patch/`](../pipeline/compose/patch/)）一并重修。

![水打在镜头上：第一次跑通](../media/docs/film/splash-on-the-lens.jpg)

*水打在镜头上：第一次跑通*

### 4. 透明能量胶（`pipeline/compose/gel_clear/`）

能量胶从 `E` 段过渡到 `F` 段，初版是一团蓝紫色浓胶，直接盖住了整个画面。作者提出要求：背景可以弯折，也可以带气泡，但必须看得清。

新版代码位于 [`pipeline/compose/gel_clear/`](../pipeline/compose/gel_clear/)：先用 CUDA 计算胶体和气泡缓存（[`curl.py`](../pipeline/compose/gel_clear/curl.py)），再把缓存投影成连续的厚度场（[`surface_field.py`](../pipeline/compose/gel_clear/surface_field.py)），由 [`optics.py`](../pipeline/compose/gel_clear/optics.py) 按厚度场斜率直接折射真实的城市与天空底图，气泡各自按小透镜成像，不再蒙上一层色膜。

第一版透明胶出现过一个值得记录的故障：画面上浮出细密的规则网格。原因是 OpenCV 的 `remap` 会把采样位置舍入到 1/32 像素；低分辨率厚度场被平滑放大后再求斜率，这 1/32 像素的台阶就显成了网格。改用 SciPy 的三次插值（`map_coordinates`）采样厚度场、再对底图做三次 `remap` 后，网格消失。

![能量胶：旧版与透明新版](../media/docs/film/gel-clear-before-after.jpg)

*能量胶：旧版与透明新版*

## 五、暴雨、布料与模拟缓存总表

- **热带暴雨（[`pipeline/blender/fx/wet.py`](../pipeline/blender/fx/wet.py)、[`fx/monsoon.py`](../pipeline/blender/fx/monsoon.py)）**：旧版雨只是干场景前飘几根白线。重构时保留原有函数签名，内部拆成三层：远处移动的软灰雨幕遮暗天际线；中景用几何节点在顶点云上沿单帧快门位移拉伸的折射椭球雨丝（IOR 1.33，靠逆光边缘提亮而非画白线）；近景少量大虚化水珠。同时在地面路缘下凹出浅积水洼、生成随雨点同步跳动的水花，并用 `soak()` 按时间曲线把路面、格子、草皮和牛仔背包从干变湿。所有雨滴与水花均按绝对成片帧确定性计算，任何单帧都能独立抽渲，严格守住单帧额外耗时预算（目标 ≤ +2.5 秒）。
- **布料模拟（[`pipeline/blender/models/towel.py`](../pipeline/blender/models/towel.py)、[`fx/hand.py`](../pipeline/blender/fx/hand.py)）**：薄棉布盖在带刺的物体上，直接用表面尖刺支撑点建碰撞体，对比了四种披挂角度，选定贴合度与剪影最清楚的一版。布料求解器以 C++ 源码内嵌在脚本中，在 CPU 上即时编译运行（`models/towel.py` 用 `clang++`，`fx/hand.py` 用 `g++`），带预跑模拟一次后把逐帧顶点烘焙为 `.npz` 缓存，播放与渲染时零求解器依赖、不穿刺、动态模糊准确。

![雨的三版](../media/docs/film/rain-three-stages.jpg)

*雨的三版*

### 模拟缓存与对应脚本一览

下列缓存除 `fx/tape.json`（F 段终点带，已随仓库附上）外，均未打包进仓库，也未在整理后的目录里重新计算过；完整生成命令见 [`pipeline/README.md`](../pipeline/README.md) 第三节。

| 缓存 | 脚本 | 用在 |
|---|---|---|
| 海面与小鸭 `sea6/openA` | `sim/open_set.py`、`sim/open_bake.py openA 448 87`（FLIP `tank.py` + 波纹 `waves.py`） | `A2`、`J` |
| 城市海面 `sea6/cityA` | `sim/colliders.py`、`sim/bake.py cityA 448 87`、`sim/check.py cityA` | `P` |
| 远海 `open-sea` | `python -m shots.take_open sea` | `A2` |
| 鱼尾狮水柱 `jet`、`merlion-h/v2` | `sim/jet.py`、`fx/jet_bake.py`、`fx/jet_surface.py` | `H`（远景水柱亦用于 `C`、`F`） |
| 室内瀑布 `jewel` | `sim/jewel.py` | `I` |
| 水底光 `lagoon` | `fx/lagoon.py bake` | 全城 |
| 镜头水珠 `lens` | `sim/glass.py duck|mouth|falls` | `A2`、`H`、`I` |
| 透明能量胶 | `compose/gel_clear/curl.py`（CUDA） | `E`、`F` |
| 落水 `out/j-water` | `fx/plop_bake.py` | `J` |
| 布料 `out/towel` | `python models/towel.py peep` + `python -m fx.hand slip` | `88-towel` |
| 终点带 `fx/tape.json`（已附） | `fx/tape_bake.py`（CPU，Mac 上约一分钟） | `F` |

---

相关文档：[程序化建模与模型导出](03-modeling.md) · [机位、长镜头与事件卡合成](05-staging-long-takes-cards.md) · [云端单卡渲染](07-cloud-render.md) · [管线代码说明](../pipeline/README.md)
