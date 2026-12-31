# 导出模型

`models/` 里的 87 件模型由这里的脚本写出、检查和打包。

| 文件 | 作用 | 需要 |
|---|---|---|
| `export_models.py` | 一件模型转成 `.glb` `.fbx` `.usdz` `.obj` `.stl` `.blend` | Python 3.13，`bpy` |
| `export_glb.mjs` | 给浏览器压缩过的模型（KTX2、meshopt、多级细节）还原成普通 `.glb`；也能减面、缩小贴图 | Node.js，`npm install` |
| `check_models.py` | 在 Blender 里逐个打开 `.glb`，核对面数、尺寸、贴图、法线和动画名 | Python 3.13，`bpy` |
| `make_library.py` | 按 `library.json` 生成整个模型库、清单和压缩包 | 以上全部 |
| `library.json` | 每件模型的名字、分组、来源脚本和特殊处理 | |
| `plain.py` | 把节点材质算成一个平均色 | `bpy` |
| `swap/` | 导出替换用的三张图示和一张黑图 | |

## 常用的两条

```bash
# 转格式
python export_models.py ../../models/glb/duck.glb --to fbx,usdz,obj --out ../../build

# 检查一批文件
python check_models.py ../../models/glb/*.glb
```

自己烘焙过的贴图可以接回 `.blend`。文件夹里放 `color.png`、`orm.png`、`normal.png`、`glow.png`，`orm` 的红绿蓝三个通道依次是遮蔽、粗糙度、金属度：

```bash
python export_models.py duck.blend --bake duck/bake --to glb --out ../../build
```

## 模型库是怎么生成的

```mermaid
flowchart LR
  S[建模脚本] --> H[高模 .blend]
  H --> L[减面后的网格]
  H --> B[烘焙贴图]
  L --> P[给浏览器压缩的版本]
  B --> P
  P --> G[export_glb.mjs]
  B --> G
  G --> F[全：贴图 2048]
  G --> T[轻：贴图 1024]
```

起点是给浏览器压缩过的版本，因为最后的手工修正只在那一步做。贴图能用原始烘焙图的就用原始的：两张图缩到 64×64 比较，平均差小于 3/255 才替换，否则从 KTX2 解码。

`make_library.py` 的 `full` 和 `light` 两步要用到压缩版本和原始烘焙图，它们不在本仓库里。`index` 和 `zip` 两步只需要做好的 `.glb`。
