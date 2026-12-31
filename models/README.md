# 模型

87 件，分 8 组。每件都能单独打开。

<table>
  <tr>
    <td><img src="previews/durian.jpg" alt="榴莲" width="100%"></td>
    <td><img src="previews/merlion.jpg" alt="鱼尾狮" width="100%"></td>
    <td><img src="previews/dragon_playground.jpg" alt="龙头游乐场" width="100%"></td>
    <td><img src="previews/raintree_near.jpg" alt="雨树" width="100%"></td>
  </tr>
  <tr>
    <td><img src="previews/bumboat.jpg" alt="驳船" width="100%"></td>
    <td><img src="previews/pangolin.jpg" alt="穿山甲" width="100%"></td>
    <td><img src="previews/laksa.jpg" alt="叻沙" width="100%"></td>
    <td><img src="previews/night_safari.jpg" alt="夜间动物园一角" width="100%"></td>
  </tr>
</table>

*八组里各取一件，同一套灯光。*

逐件的预览、面数、贴图、动画、尺寸和建模脚本在 **[模型清单](MODELS.md)** 里。

| 组 | 件数 | 高清包（Release 附件） |
|---|---|---|
| 核心棋子与桌游 | 8 | `singapoly-models-1-pieces.zip`，45 MB |
| 地标建筑 | 25 | `singapoly-models-2-landmarks.zip`，298 MB |
| 城市与街头 | 8 | `singapoly-models-3-street.zip`，17 MB |
| 植物与自然 | 6 | `singapoly-models-4-plants.zip`，58 MB |
| 交通工具 | 10 | `singapoly-models-5-transport.zip`，45 MB |
| 动物 | 14 | `singapoly-models-6-animals.zip`，216 MB |
| 新加坡美食 | 11 | `singapoly-models-7-food.zip`，165 MB |
| 场景与其他 | 5 | `singapoly-models-8-scenes.zip`，45 MB |
| 影片用的 `.blend`，50 个 | | `singapoly-models-blend.zip`，617 MB |

## 三种版本

| | 在哪里 | 是什么 |
|---|---|---|
| 轻 | 本仓库 `models/glb/` | 共 336 万个三角面，182.4 MB。贴图最长 1024。放进网页或场景里用 |
| 全 | Release 附件，按组打包 | 共 3277 万个三角面，解压后 1.66 GB。贴图最长 2048。近看、渲染用 |
| 源 | Release 附件里的 `.blend`，或用 `pipeline/build_model.py` 从脚本重建 | 影片里的程序材质和修改器都在，没有烘焙 |

轻和全是同一件模型，原点和比例相同。有 8 件在轻版本里合并了部件。`manifest.json` 和 `SHA256SUMS` 里有每个压缩包的校验值。

## 打开

都是标准 glTF 2.0 的 `.glb`，贴图是 JPEG 或 PNG，装在文件里面，不需要额外的解码器。Blender 里用「文件 › 导入 › glTF 2.0」。three.js 里：

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const { scene } = await new GLTFLoader().loadAsync('models/glb/merlion.glb');
```

一部分材质用了可选的扩展：清漆、绒面、折射率、高光、各向异性、发光强度。不认识它们的软件会忽略，模型照样能打开。

## 转成别的格式

需要 Python 3.13，不需要安装 Blender。

```bash
pip install -r pipeline/requirements.txt
python pipeline/export/export_models.py models/glb/duck.glb --to fbx,usdz,obj,stl,blend --out build
```

`.obj` 的贴图写在它旁边，粗糙度贴图不会自动接上，`.obj` 没有统一的写法。`.stl` 只有形状。

直接转换 `.blend` 时，由节点生成的花纹带不过去，每种材质只剩一个平均色。要带花纹的版本，用这里烘焙好的 `.glb`。

## 使用前要知道的

- **单位**是棋盘的单位，不是米。y 轴朝上，正面朝 +z。各件之间的比例不统一：一碗叻沙和一座楼都按自己的画面需要来做。
- **夜灯**默认关着。47 件带夜灯，强度记在材质的 `extras.night` 里，灯的颜色记在 `extras.night_color` 里，没有写颜色的就是白色。three.js 里这样打开：

  ```js
  scene.traverse(o => {
    const m = o.material;
    if (m?.userData.night) {
      m.emissive.fromArray(m.userData.night_color ?? [1, 1, 1]);
      m.emissiveIntensity = m.userData.night;
    }
  });
  ```

- **一组多款**的文件里，各款并排放着，每款是一个独立的部件：`coconut_palm`、`palms_other`、`raintree`、`raintree_near`、`shrubs`、`terraces`。单独取一款时，把它的 x 归零。
- **能动的**只有四件。`port` 的全版本带一段吊装动画 `crane_haul`；`birds`、`kopi_bag` 和 `peacock` 的全版本带形状键。影片里的其他动作写在镜头脚本里，不在模型里。
- **没有骨骼**。除了鸽子和孔雀，动物都是固定姿势。
- **阴影贴图**只写了环境光遮蔽。Blender 导入时会把它放在一旁，不接进材质，这是正常的。

## 怎么来的

建模脚本生成高模，减面得到轻的网格，再把颜色、粗糙度、金属度、法线和夜灯烘焙成贴图。导出和打包的脚本在 [`pipeline/export/`](../pipeline/export/README.md)。

模型和预览图采用 [CC BY 4.0](../LICENSE-ASSETS)。
