# 程序化建模、对照法与模型导出使用

SINGAPOLY 里的建筑、棋子、动物、食物与街头小物不是在图形界面里逐点拖出来的，而是全部写成 Blender（`bpy` 5.2.6）Python 脚本，再通过统一棚拍、三枚棋子并排对照与独立验收逐轮打磨。本文先讲这些资产是怎么建出来的、淘汰了哪些方案，再讲仓库里开箱可用的 87 件模型如何打开、转换和从源码重建。

## 一、为什么把每个模型写成 Python 脚本

在原始制作目录里，共有 106 个建模脚本；整理清理后，本仓库 [`pipeline/blender/models/`](../pipeline/blender/models/) 收录了 **96 个**脚本（少数未完成或不便公开的脚本没有收录）。运行 `python pipeline/build_model.py --list` 可以直接构建 **95 个**命名模型（一个脚本可能产出多件模型，也有若干脚本只负责辅助部件）。

全部代码化带来了三个直接好处：
- **多代理能并行推进**：傍晚高峰三小时发出的 41 份任务书里，多组 Astra 各自写一个 `.py` 文件，只动自己的模块，互不冲突。
- **修改精确可回溯**：鱼尾狮换头、小黄鸭锁水线误差在 ±1.5% 内、普通楼房加窗框进深，都是改函数参数或替换局部几何，不用重摆整座城。
- **全城自动拼装**：[`pipeline/blender/layout.py`](../pipeline/blender/layout.py) 记录海岸线、52 个棋盘格与 `PLACE` 表里的 28 处建筑摆放坐标，[`pipeline/blender/assemble.py`](../pipeline/blender/assemble.py) 从 `out/<id>.blend` 实例化拼出整座岛。

### 公共底盘：`kit.py` 与 `./go`

所有模型脚本共享 [`pipeline/blender/kit.py`](../pipeline/blender/kit.py)，从源头锁住整座城的材质与造型语言：
- **色板与材质配方**：`PAL` 定义偏粉笔感、克制饱和度的基础色，把高饱和度留给灯笼、小门、花朵等小件。`ceramic`、`clay`、`paint`、`leafy`、`metal`、`glass`、`clear`、`lamp` 八个函数统一附加环境光遮蔽缝隙色（AO 保持原色相变深，不发脏灰）、细微噪波凹凸与 `Night` 夜景发光节点组（场景里调用 `set_night(k)` 即可让全城窗户与灯笼同步亮起）。
- **圆角纪律**：模型看得见的边缘全部做倒角或细分平滑，避免尖锐的计算机直角；颜色管理统一用 `Khronos PBR Neutral`。
- **一键看样**：在 `pipeline/blender/` 里执行 `./go models/merlion.py`（加 `quick` 参数只出两张小图），脚本会自动排队占卡，按模型脚本里的 `REVIEW` 视角渲染多角度棚拍图并拼成 `out/<id>-sheet.jpg`，同步写出 `out/<id>.blend`。

## 二、从网格、白模到成品

下面展示三枚核心棋子与六件不同类别代表模型在同一机位、同一套 Cycles 棚拍光下的网格、白模与成品状态（三枚棋子与多件代表作均来自已公开模型实渲）：

![三枚棋子：网格、白模、成品](../media/docs/pairs/pieces-mesh-clay-finished.jpg)

*三枚棋子：网格、白模、成品*

<table>
  <tr>
    <td><img src="../media/docs/stages/merlion-1-mesh.jpg" alt="鱼尾狮网格" width="100%"></td>
    <td><img src="../media/docs/stages/merlion-2-clay.jpg" alt="鱼尾狮白模" width="100%"></td>
    <td><img src="../media/docs/stages/merlion-3-finished.jpg" alt="鱼尾狮成品" width="100%"></td>
  </tr>
  <tr>
    <td colspan="3" align="center">鱼尾狮：网格、白模、成品</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/stages/mbs-1-mesh.jpg" alt="滨海湾金沙网格" width="100%"></td>
    <td><img src="../media/docs/stages/mbs-2-clay.jpg" alt="滨海湾金沙白模" width="100%"></td>
    <td><img src="../media/docs/stages/mbs-3-finished.jpg" alt="滨海湾金沙成品" width="100%"></td>
  </tr>
  <tr>
    <td colspan="3" align="center">滨海湾金沙：网格、白模、成品</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/stages/hawker-1-mesh.jpg" alt="小贩中心网格" width="100%"></td>
    <td><img src="../media/docs/stages/hawker-2-clay.jpg" alt="小贩中心白模" width="100%"></td>
    <td><img src="../media/docs/stages/hawker-3-finished.jpg" alt="小贩中心成品" width="100%"></td>
  </tr>
  <tr>
    <td colspan="3" align="center">小贩中心：网格、白模、成品</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/stages/peacock-1-mesh.jpg" alt="孔雀网格" width="100%"></td>
    <td><img src="../media/docs/stages/peacock-2-clay.jpg" alt="孔雀白模" width="100%"></td>
    <td><img src="../media/docs/stages/peacock-3-finished.jpg" alt="孔雀成品" width="100%"></td>
  </tr>
  <tr>
    <td colspan="3" align="center">孔雀：网格、白模、成品</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/stages/duck-1-mesh.jpg" alt="小黄鸭网格" width="100%"></td>
    <td><img src="../media/docs/stages/duck-2-clay.jpg" alt="小黄鸭白模" width="100%"></td>
    <td><img src="../media/docs/stages/duck-3-finished.jpg" alt="小黄鸭成品" width="100%"></td>
  </tr>
  <tr>
    <td colspan="3" align="center">小黄鸭：网格、白模、成品</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/stages/chicken_rice-1-mesh.jpg" alt="鸡饭网格" width="100%"></td>
    <td><img src="../media/docs/stages/chicken_rice-2-clay.jpg" alt="鸡饭白模" width="100%"></td>
    <td><img src="../media/docs/stages/chicken_rice-3-finished.jpg" alt="鸡饭成品" width="100%"></td>
  </tr>
  <tr>
    <td colspan="3" align="center">鸡饭：网格、白模、成品</td>
  </tr>
</table>

## 三、“同一个盒子里拿出来的”：三枚棋子并排对照法

整部片子最早打磨定型的是三枚没有脸的物件棋子——黄跑鞋、蓝牛仔背包与榴莲（[`pipeline/blender/models/pieces.py`](../pipeline/blender/models/pieces.py)、[`durian.py`](../pipeline/blender/models/durian.py)）。它们都经历过从粗糙玩具到织物/皮革/果刺齐全的多轮返工：

![跑鞋和背包的四轮](../media/docs/pairs/shoe-and-bag-four-rounds.jpg)

*跑鞋和背包的四轮*

![榴莲：浏览器版、起形、定稿](../media/docs/pairs/durian-three-versions.jpg)

*榴莲：浏览器版、起形、定稿*

后来批量做动物和配景时，单看棚拍图容易被骗——初版孔雀单看还算整洁，一放进城里就像光滑的廉价塑料玩具，和牛仔布、鞋网眼格格不入；改成金属棋子的过渡想法也同样违和。于是立下一条铁规：**新模型必须和三枚棋子站在一起，在同一种日光下出对照图**，通过“像不像同一个盒子里拿出来的”这一关才能合入（对应任务书见 [`prompts/briefs/03-animal-peacock.md`](../prompts/briefs/03-animal-peacock.md)）。

<table>
  <tr>
    <td><img src="../media/docs/pairs/peacock-four-stages.jpg" alt="孔雀：卡通版作废，照真鸟重做" width="100%"></td>
    <td><img src="../media/docs/models/peacock-5-beside-the-pieces.jpg" alt="新模型先和棋子站在一起" width="100%"></td>
  </tr>
  <tr>
    <td align="center">孔雀：卡通版作废，照真鸟重做</td>
    <td align="center">新模型先和棋子站在一起</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/process/beside-the-pieces-1-street-things.jpg" alt="街头小物与棋子的对照图" width="100%"></td>
    <td><img src="../media/docs/process/beside-the-pieces-2-palms-and-coconuts.jpg" alt="椰树和椰子的对照图" width="100%"></td>
  </tr>
  <tr>
    <td align="center">街头小物与棋子的对照图</td>
    <td align="center">椰树和椰子的对照图</td>
  </tr>
</table>

## 四、独立验收与典型返工案例

批量建地标时采用了 `Model → Critique → Fix` 三阶段流水线（源码见 [`prompts/workflows/01-mini-singapore-models.js`](../prompts/workflows/01-mini-singapore-models.js)）：建模代理自报短板后，换一位未参与建模的独立代理对照真实照片逐项挑刺，只要存在 `must` 或 `should` 级缺陷就自动退回重做。下面是几类最有代表性的返工：

### 1. 地标与城市背景：从白模和卡通重做到石纹与室内光

鱼尾狮一共做了四版：前两版（卡通吉祥物、嘴大鬃毛像瓦片的照片雕刻版）直接作废；第三版在 Blender 里先定大形和身体比例、再逐排铺鳞片，成片审片时发现近景狮头仍偏光滑，最后又专门重做了带石纹的狮头换进同一机位。滨海湾金沙经历了地图白模、浏览器玩具版与 Blender 版三轮；雨树改掉了粗树干与密实绿球；普通楼房（[`pipeline/blender/models/fabric.py`](../pipeline/blender/models/fabric.py)）、组屋夜窗（[`pipeline/blender/models/hdb.py`](../pipeline/blender/models/hdb.py)）和机场穹顶外观（[`pipeline/blender/models/jewel_exterior.py`](../pipeline/blender/models/jewel_exterior.py)）则在最后一夜全部重做，消除“地标很细、背景全是白盒子”的断层。

<table>
  <tr>
    <td><img src="../media/docs/pairs/merlion-four-versions.jpg" alt="鱼尾狮：前两版作废，第三版留用并重做头部" width="100%"></td>
    <td><img src="../media/docs/pairs/merlion-in-the-film-before-after.jpg" alt="同一机位：重做狮头前后" width="100%"></td>
  </tr>
  <tr>
    <td align="center">鱼尾狮：前两版作废，第三版留用并重做头部</td>
    <td align="center">同一机位：重做狮头前后</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/pairs/merlion-head-three-rounds.jpg" alt="狮头：起形、四分钟后、成品" width="100%"></td>
    <td><img src="../media/docs/pairs/merlion-body-before-and-with-scales.jpg" alt="先定比例，再排鳞片" width="100%"></td>
  </tr>
  <tr>
    <td align="center">狮头：起形、四分钟后、成品</td>
    <td align="center">先定比例，再排鳞片</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/pairs/marina-bay-sands-three-versions.jpg" alt="滨海湾金沙的三版模型" width="100%"></td>
    <td><img src="../media/docs/pairs/rain-tree-before-after.jpg" alt="雨树：旧版与新版" width="100%"></td>
  </tr>
  <tr>
    <td align="center">滨海湾金沙的三版模型（© OpenStreetMap contributors, ODbL）</td>
    <td align="center">雨树：旧版与新版</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/models/housing-block-windows-before-after.jpg" alt="组屋的窗：改灯光前后" width="100%"></td>
    <td><img src="../media/docs/models/jewel-dome-before-after.jpg" alt="机场穹顶外观：重做前后" width="100%"></td>
  </tr>
  <tr>
    <td align="center">组屋的窗：改灯光前后</td>
    <td align="center">机场穹顶外观：重做前后</td>
  </tr>
</table>

### 2. 特写道具与美食：按成片机位验收，不靠棚拍自嗨

- **海南鸡饭**：第一版米粒太粗，第二版太细像地毯，第三版用 [`pipeline/blender/models/jasmine.cpp`](../pipeline/blender/models/jasmine.cpp) / [`jasmine.py`](../pipeline/blender/models/jasmine.py) 模拟 13,650 粒长粒米落碗再扣出，配上米粒透光和油光定稿。
- **咖椰吐司**：平视棚拍很细，放进俯拍桌面只占一小块时认不出来，改成交错斜搭露出黄油与咖椰夹层。
- **小黄鸭与红骰子**：小黄鸭重做软胶透光、立体眼珠与水珠，并把水线轮廓偏差锁在 ±1.5% 以兼容流体缓存；红骰子从漆面塑料改为半透明树脂并实钻凹点，第三轮消除了第一轮试制时的圆形暗影。
- **能量胶包装**：撕开过程用每帧重建的实时网格验证六个连续瞬间。

<table>
  <tr>
    <td><img src="../media/docs/pairs/chicken-rice-three-tries.jpg" alt="鸡饭三版：太粗、太细、定稿" width="100%"></td>
    <td><img src="../media/docs/models/chicken-rice-grains-before-after.jpg" alt="米粒近看：重做前后" width="100%"></td>
  </tr>
  <tr>
    <td align="center">鸡饭三版：太粗、太细、定稿</td>
    <td align="center">米粒近看：重做前后</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/pairs/duck-first-and-final.jpg" alt="小黄鸭：第一版与重做版" width="100%"></td>
    <td><img src="../media/docs/pairs/die-three-materials.jpg" alt="骰子材质：塑料、试制、定稿" width="100%"></td>
  </tr>
  <tr>
    <td align="center">小黄鸭：第一版与重做版</td>
    <td align="center">骰子材质：塑料、试制、定稿</td>
  </tr>
</table>

<p align="center">
  <img src="../media/docs/process/gel-tearing-six-moments.jpg" alt="包装撕开的六个瞬间" width="70%"><br>
  <em>包装撕开的六个瞬间</em>
</p>

## 五、开源模型库：如何烘焙、检查与使用

影片本身的 `.blend` 资产依赖大量 Cycles 程序节点（噪波、织纹、污渍、AO 缝隙色），直接导出到通用三维格式会丢失花纹。为了让外人拿到手就能直接放进 Blender、网页或其他三维软件，本仓库直接收录了为浏览器使用而烘焙过的 **87 件、8 组**标准 glTF 2.0（`.glb`）模型（源自 67 个建模脚本；`koi`、`minnow`、`bell` 仅在网页版制作，无源码脚本）。

```mermaid
flowchart LR
  S[建模脚本<br>pipeline/blender/models] --> H[高模 .blend]
  H --> L[减面与展 UV]
  H --> B[Cycles 烘焙贴图<br>RTX 5090]
  L --> P[浏览器压缩版<br>KTX2 + meshopt + 修正]
  B --> P
  P --> G[pipeline/export/export_glb.mjs<br>还原为普通 GLB]
  B --> G
  G --> F[全版本：2048 贴图<br>Release 8 个 zip]
  G --> T[轻版本：1024 贴图<br>仓库 models/glb]
```

### 1. 烘焙与整理过程里的实测数据

- **为什么从压缩版往回还原**：为浏览器压缩那一步包含六十多段单独写的手工修正；[`pipeline/export/export_glb.mjs`](../pipeline/export/export_glb.mjs) 以它为起点还原出标准 PNG/JPEG 贴图 GLB，并尽量把贴图换回未压缩的原始烘焙图（两张图缩到 64×64 比较，平均差小于 3/255 才换）。
- **烘焙与轻版本质检**：贴图全部在租用 RTX 5090 上用 Cycles 烘焙。轻版本里 50 件直接取自网页版轻文件，37 件由全版本重新生成（其中 24 件减面，13 件本身面数少未减），因为看图和尺寸比对揪出了一批破损或过期的旧轻文件——例如 `kaya_set` 轻版本曾比全版本小 44%，`bumboat` 矮了一截；早餐盘减到 3 万或 6 万面时盘边绿线出现锯齿，留到约 10 万面才干净。全库用脚本普查了颜色、粗糙度与法线，50 个影片 `.blend` 内的作者本机路径已全部抹除并重新打开验证。

### 2. 三种获取版本对比

完整逐件列表与预览见 [`models/MODELS.md`](../models/MODELS.md)，机器可读清单为 [`models/catalog.json`](../models/catalog.json)。

| 版本 | 位置 | 规模与面数 | 贴图与说明 |
|---|---|---|---|
| **轻版本** | 本仓库 [`models/glb/`](../models/glb/) | 87 件，3,356,673 三角面，182.4 MB（单件最大 `night_safari` 10.5 MB） | 贴图最长 1024，标准 glTF 2.0，JPEG/PNG 内嵌，无需任何扩展解码器 |
| **全版本** | Release 按组 8 个 `.zip` | 87 件，32,774,837 三角面，解压后 1,659.4 MB（约 1.66 GB） | 80 件贴图 2048，其余更小；`shrubs` 与 `birds` 用顶点色无贴图 |
| **源码与 `.blend`** | Release `singapoly-models-blend.zip`（50 个影片 `.blend`，617 MB）或本地运行 `pipeline/build_model.py` | 95 个可构建名（中位数约 41 万面） | 保留程序节点与修改器；9 个 Release 压缩包合计 1,507 MB，附 `manifest.json` 与 `SHA256SUMS` |

按组汇总（数字与 [`models/catalog.json`](../models/catalog.json) 一致）：

| 组 | 件数 | 三角面（轻 / 全） | 体积 MB（轻 / 全） | Release 附件 |
|---|---:|---:|---:|---|
| 核心棋子与桌游 | 8 | 178,563 / 1,600,276 | 7.3 / 67.7 | `singapoly-models-1-pieces.zip`（45 MB） |
| 地标建筑 | 25 | 1,131,943 / 14,055,790 | 63.8 / 657.2 | `singapoly-models-2-landmarks.zip`（298 MB） |
| 城市与街头 | 8 | 135,956 / 612,181 | 7.6 / 35.7 | `singapoly-models-3-street.zip`（17 MB） |
| 植物与自然 | 6 | 158,147 / 1,073,028 | 8.1 / 86.0 | `singapoly-models-4-plants.zip`（58 MB） |
| 交通工具 | 10 | 334,359 / 1,307,848 | 12.6 / 74.0 | `singapoly-models-5-transport.zip`（45 MB） |
| 动物 | 14 | 552,698 / 5,262,892 | 39.1 / 399.3 | `singapoly-models-6-animals.zip`（216 MB） |
| 新加坡美食 | 11 | 464,497 / 6,680,571 | 24.0 / 256.7 | `singapoly-models-7-food.zip`（165 MB） |
| 场景与其他 | 5 | 400,510 / 2,182,251 | 19.8 / 82.8 | `singapoly-models-8-scenes.zip`（45 MB） |

### 3. 直接打开、转格式与从源码重建

**直接打开**：`models/glb/*.glb` 均为标准 glTF 2.0，Blender 中通过「文件 › 导入 › glTF 2.0」即可打开；在 three.js 中直接加载并按材质自定义字段点亮夜灯（47 件支持夜灯，默认关闭）：

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const { scene } = await new GLTFLoader().loadAsync('models/glb/merlion.glb');
scene.traverse(o => {
  const m = o.material;
  if (m?.userData.night) {
    m.emissive.fromArray(m.userData.night_color ?? [1, 1, 1]);
    m.emissiveIntensity = m.userData.night;
  }
});
```

**转成 FBX / USDZ / OBJ / STL / BLEND**（使用 [`pipeline/export/export_models.py`](../pipeline/export/export_models.py)，需 Python 3.13 与 `pipeline/requirements.txt`，不需桌面版 Blender）：

```bash
pip install -r pipeline/requirements.txt
python pipeline/export/export_models.py models/glb/duck.glb --to fbx,usdz,obj,stl,blend --out build
```

若自行烘焙了贴图（`color.png`、`orm.png`、`normal.png`、`glow.png`，其中 `orm` 三通道依次为遮蔽、粗糙度、金属度），可接回 `.blend` 再导出；也可以批量检查 `.glb` 是否完整：

```bash
python pipeline/export/export_models.py duck.blend --bake duck/bake --to glb --out build
python pipeline/export/check_models.py models/glb/*.glb
```

**从建模脚本重建高模**（[`pipeline/build_model.py`](../pipeline/build_model.py)，只算几何，不渲染不烘焙）：

```bash
python pipeline/build_model.py --list
python pipeline/build_model.py merlion --out build/
python pipeline/build_model.py shoe duck --out build/ --formats blend,glb,fbx,obj,usdz,stl
```

说明：
- `build_model.py` 输出的 `.blend` 保留全部程序材质与修改器，物体名与制作期模型库一致，可直接供镜头脚本加载；导出的其他格式会把程序节点换算为平均色，如需带烘焙贴图的通用格式，请直接从 `models/glb/` 配合 `export_models.py` 转换。
- `pipeline/export/make_library.py` 的 `full` 与 `light` 步骤依赖未收录的压缩版和原始烘焙图，外部读者可直接运行 `index`、`zip`、`export_models.py` 和 `check_models.py`。

### 4. 使用须知与未测范围

- **坐标系与单位**：`models/glb/` 采用棋盘单位（非米）、y 轴朝上、正面朝 +z；源码脚本内 z 轴朝上、正面朝 -y，导出 GLB 时自动转换。各件之间的比例按各自镜头需要设定，并不统一（食物脚本内部多以厘米为单位，进场景时再缩放）。
- **多款合集件**：`coconut_palm`、`palms_other`、`raintree`、`raintree_near`、`shrubs`、`terraces` 等多款合集里，各款并排摆放为独立部件，单取其中一款时将 x 归零即可。
- **动画与形变**：没有骨骼。仅四件带动画或形变：`port`（全版本含 `crane_haul` 动画与 1 个形变）、`peacock`（全版本含 7 个形变）、`birds`（13 个形变）、`kopi_bag`（2 个形变）；其余动物为固定姿势。
- **未测范围**：全部 87 件轻/全模型与 50 个 `.blend` 均在租用机上用 Blender 实测打开并通过 `check_models.py`，转换格式仅对小黄鸭等少数件重新打开验证；未在 Windows、Maya、Cinema 4D、Unity、Unreal 中测试。少数辅助部件与未完成件未收录。

---

相关文档：[模型库使用说明](../models/README.md) · [87 件模型总表](../models/MODELS.md) · [导出脚本说明](../pipeline/export/README.md) · [光影、水体与物理模拟](04-light-water-sim.md)
