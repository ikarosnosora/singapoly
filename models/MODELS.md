# 模型清单

共 87 件，8 组。表里的数字由 `pipeline/export/make_library.py index` 从文件里读出，机器可读的版本是 `catalog.json`。

- **轻**：本仓库 `models/glb/<id>.glb`。**全**：Release 附件里的同名文件。
- **贴图**：最长边的像素，和贴图张数（轻 / 全）。「顶点色」表示没有贴图，颜色存在顶点上。
- **尺寸**：宽 × 高 × 深，单位是棋盘的单位，不是米。y 轴朝上，正面朝 +z。轻版本减面后尺寸可差几个百分点，见 `catalog.json`。
- **动画**：文件里的动画名；「形变」是可以调的形状键。没写的就是没有。
- **脚本**：影片里这件模型的建模脚本，在 `pipeline/` 下。「—」表示脚本没有收录。

## 核心棋子与桌游

| 预览 | 名称 | 三角面 轻 / 全 | 贴图 轻 / 全 | 动画 | 尺寸（全版本） | 文件 MB 轻 / 全 | 脚本 |
|---|---|---|---|---|---|---|---|
| <img src="previews/shoe.jpg" width="120" alt="跑鞋"> | 跑鞋<br>Running shoe<br>[`shoe`](glb/shoe.glb) | 23,768 / 116,845 | 1024（3 张） / 2048（3 张） |  | 0.62 × 0.85 × 1.10 | 1.3 / 6.5 | [`models/pieces.py`](../pipeline/blender/models/pieces.py) |
| <img src="previews/shoe_pair.jpg" width="120" alt="一双跑鞋"> | 一双跑鞋<br>Pair of running shoes<br>[`shoe_pair`](glb/shoe_pair.glb) | 39,864 / 205,289 | 1024（3 张） / 2048（3 张） |  | 1.07 × 0.58 × 1.19 | 1.5 / 10.3 | [`models/pieces.py`](../pipeline/blender/models/pieces.py) |
| <img src="previews/backpack.jpg" width="120" alt="牛仔布背包"> | 牛仔布背包<br>Denim backpack<br>[`backpack`](glb/backpack.glb) | 23,896 / 150,245 | 1024（3 张） / 2048（3 张） |  | 0.82 × 0.84 × 0.70 | 1.0 / 9.5 | [`models/pieces.py`](../pipeline/blender/models/pieces.py) |
| <img src="previews/durian.jpg" width="120" alt="榴莲"> | 榴莲<br>Durian<br>[`durian`](glb/durian.glb) | 23,480 / 328,795 | 1024（3 张） / 2048（3 张） |  | 0.65 × 0.85 × 0.64 | 1.0 / 14.9 | [`models/durian.py`](../pipeline/blender/models/durian.py) |
| <img src="previews/die.jpg" width="120" alt="骰子"> | 骰子<br>Die<br>[`die`](glb/die.glb) | 4,460 / 76,368 | 512（3 张） / 16（2 张） |  | 1.00 × 1.00 × 1.00 | 0.2 / 2.2 | [`models/dice.py`](../pipeline/blender/models/dice.py) |
| <img src="previews/duck.jpg" width="120" alt="小黄鸭"> | 小黄鸭<br>Rubber duck<br>[`duck`](glb/duck.glb) | 11,858 / 261,078 | 512（5 张） / 2048（5 张） |  | 1.46 × 1.86 × 2.26 | 0.3 / 8.3 | [`models/duck.py`](../pipeline/blender/models/duck.py) |
| <img src="previews/gel_pack.jpg" width="120" alt="能量胶"> | 能量胶<br>Energy gel<br>[`gel_pack`](glb/gel_pack.glb) | 39,997 / 450,416 | 1024（3 张） / 2048（3 张） |  | 1.00 × 2.60 × 0.52 | 1.5 / 14.8 | [`models/gel.py`](../pipeline/blender/models/gel.py) |
| <img src="previews/tissue.jpg" width="120" alt="纸巾包"> | 纸巾包<br>Pack of tissues<br>[`tissue`](glb/tissue.glb) | 11,240 / 11,240 | 1024（1 张） / 2048（1 张） |  | 0.30 × 0.09 × 0.21 | 0.5 / 1.2 | [`models/street_things.py`](../pipeline/blender/models/street_things.py) |

## 地标建筑

| 预览 | 名称 | 三角面 轻 / 全 | 贴图 轻 / 全 | 动画 | 尺寸（全版本） | 文件 MB 轻 / 全 | 脚本 |
|---|---|---|---|---|---|---|---|
| <img src="previews/merlion.jpg" width="120" alt="鱼尾狮"> | 鱼尾狮<br>Merlion<br>[`merlion`](glb/merlion.glb) | 39,274 / 418,444 | 1024（4 张） / 2048（4 张） |  | 0.91 × 2.00 × 1.14 | 2.1 / 19.4 | [`models/merlion.py`](../pipeline/blender/models/merlion.py) |
| <img src="previews/mbs.jpg" width="120" alt="滨海湾金沙"> | 滨海湾金沙<br>Marina Bay Sands<br>[`mbs`](glb/mbs.glb) | 39,903 / 447,039 | 1024（4 张） / 2048（4 张） |  | 3.78 × 3.46 × 1.67 | 2.1 / 22.6 | [`models/mbs.py`](../pipeline/blender/models/mbs.py) |
| <img src="previews/artscience.jpg" width="120" alt="艺术科学博物馆"> | 艺术科学博物馆<br>ArtScience Museum<br>[`artscience`](glb/artscience.glb) | 36,700 / 263,059 | 1024（3 张） / 2048（4 张） |  | 4.67 × 2.22 × 4.26 | 1.1 / 13.8 | [`models/artscience.py`](../pipeline/blender/models/artscience.py) |
| <img src="previews/flyer.jpg" width="120" alt="新加坡摩天观景轮"> | 新加坡摩天观景轮<br>Singapore Flyer<br>[`flyer`](glb/flyer.glb) | 39,952 / 604,913 | 1024（4 张） / 2048（4 张） |  | 3.17 × 3.55 × 1.84 | 1.6 / 10.2 | [`models/flyer.py`](../pipeline/blender/models/flyer.py) |
| <img src="previews/esplanade.jpg" width="120" alt="滨海艺术中心"> | 滨海艺术中心<br>Esplanade<br>[`esplanade`](glb/esplanade.glb) | 38,056 / 527,245 | 1024（3 张） / 2048（4 张） |  | 2.51 × 0.78 × 1.57 | 2.6 / 28.6 | [`models/esplanade.py`](../pipeline/blender/models/esplanade.py) |
| <img src="previews/gardens.jpg" width="120" alt="滨海湾花园"> | 滨海湾花园<br>Gardens by the Bay<br>[`gardens`](glb/gardens.glb) | 39,902 / 1,200,919 | 1024（4 张） / 2048（7 张） |  | 3.46 × 1.89 × 2.28 | 1.9 / 30.5 | [`models/gardens.py`](../pipeline/blender/models/gardens.py) |
| <img src="previews/helix.jpg" width="120" alt="双螺旋桥"> | 双螺旋桥<br>Helix Bridge<br>[`helix`](glb/helix.glb) | 14,468 / 301,292 | 1024（4 张） / 2048（3 张） |  | 2.66 × 0.48 × 0.65 | 0.8 / 14.1 | [`models/helix.py`](../pipeline/blender/models/helix.py) |
| <img src="previews/fullerton.jpg" width="120" alt="富丽敦酒店"> | 富丽敦酒店<br>Fullerton Hotel<br>[`fullerton`](glb/fullerton.glb) | 14,646 / 269,756 | 1024（4 张） / 2048（3 张） |  | 1.93 × 0.85 × 1.12 | 1.0 / 14.4 | [`models/fullerton.py`](../pipeline/blender/models/fullerton.py) |
| <img src="previews/cbd.jpg" width="120" alt="金融区高楼"> | 金融区高楼<br>Financial district<br>[`cbd`](glb/cbd.glb) | 39,781 / 466,154 | 1024（3 张） / 2048（4 张） |  | 2.66 × 3.57 × 2.02 | 2.0 / 34.4 | [`models/cbd.py`](../pipeline/blender/models/cbd.py) |
| <img src="previews/laupasat.jpg" width="120" alt="老巴刹"> | 老巴刹<br>Lau Pa Sat<br>[`laupasat`](glb/laupasat.glb) | 45,000 / 297,296 | 1024（3 张） / 2048（3 张） |  | 1.26 × 0.95 × 1.26 | 3.7 / 16.3 | [`models/laupasat.py`](../pipeline/blender/models/laupasat.py) |
| <img src="previews/chinatown.jpg" width="120" alt="牛车水"> | 牛车水<br>Chinatown<br>[`chinatown`](glb/chinatown.glb) | 39,282 / 440,520 | 1024（3 张） / 2048（4 张） |  | 3.40 × 1.32 × 2.56 | 1.7 / 20.7 | [`models/chinatown.py`](../pipeline/blender/models/chinatown.py) |
| <img src="previews/temple.jpg" width="120" alt="佛牙寺"> | 佛牙寺<br>Buddha Tooth Relic Temple<br>[`temple`](glb/temple.glb) | 35,814 / 319,950 | 1024（3 张） / 2048（4 张） |  | 1.43 × 1.70 × 1.30 | 2.0 / 20.5 | [`models/temple.py`](../pipeline/blender/models/temple.py) |
| <img src="previews/mosque.jpg" width="120" alt="苏丹回教堂"> | 苏丹回教堂<br>Sultan Mosque<br>[`mosque`](glb/mosque.glb) | 40,000 / 368,522 | 1024（4 张） / 2048（8 张） |  | 1.32 × 1.39 × 1.13 | 2.4 / 16.4 | [`models/mosque.py`](../pipeline/blender/models/mosque.py) |
| <img src="previews/ion.jpg" width="120" alt="ION 乌节"> | ION 乌节<br>ION Orchard<br>[`ion`](glb/ion.glb) | 39,523 / 508,593 | 1024（5 张） / 2048（9 张） |  | 1.90 × 2.62 × 1.40 | 1.7 / 20.7 | [`models/ion.py`](../pipeline/blender/models/ion.py) |
| <img src="previews/tangs.jpg" width="120" alt="诗家董"> | 诗家董<br>Tangs<br>[`tangs`](glb/tangs.glb) | 38,540 / 333,474 | 304（2 张） / 2048（9 张） |  | 1.20 × 2.01 × 1.15 | 4.3 / 18.2 | [`models/tangs.py`](../pipeline/blender/models/tangs.py) |
| <img src="previews/orchard.jpg" width="120" alt="乌节路"> | 乌节路<br>Orchard Road<br>[`orchard`](glb/orchard.glb) | 69,991 / 632,122 | 1024（7 张） / 2048（7 张） |  | 3.60 × 0.77 × 1.30 | 3.0 / 26.4 | [`models/orchard.py`](../pipeline/blender/models/orchard.py) |
| <img src="previews/airport.jpg" width="120" alt="樟宜机场与星耀"> | 樟宜机场与星耀<br>Changi Airport and Jewel<br>[`airport`](glb/airport.glb) | 39,294 / 621,499 | 1024（7 张） / 2048（5 张） |  | 3.16 × 1.71 × 2.10 | 2.1 / 33.4 | [`models/airport.py`](../pipeline/blender/models/airport.py) |
| <img src="previews/jewel_inside.jpg" width="120" alt="星耀樟宜内部"> | 星耀樟宜内部<br>Inside Jewel<br>[`jewel_inside`](glb/jewel_inside.glb) | 120,213 / 642,441 | 1024（3 张） / 2048（3 张） |  | 0.95 × 0.47 × 0.80 | 4.2 / 19.9 | [`models/jewel_inside.py`](../pipeline/blender/models/jewel_inside.py) |
| <img src="previews/stadium.jpg" width="120" alt="国家体育场"> | 国家体育场<br>National Stadium<br>[`stadium`](glb/stadium.glb) | 36,728 / 684,677 | 1024（4 张） / 2048（5 张） |  | 3.01 × 1.00 × 3.01 | 1.9 / 46.8 | [`models/stadium.py`](../pipeline/blender/models/stadium.py) |
| <img src="previews/botanic.jpg" width="120" alt="植物园"> | 植物园<br>Botanic Gardens<br>[`botanic`](glb/botanic.glb) | 80,034 / 1,506,218 | 1024（7 张） / 2048（7 张） |  | 2.15 × 0.73 × 1.77 | 4.5 / 74.3 | [`models/botanic.py`](../pipeline/blender/models/botanic.py) |
| <img src="previews/sentosa.jpg" width="120" alt="圣淘沙海滩"> | 圣淘沙海滩<br>Sentosa beach<br>[`sentosa`](glb/sentosa.glb) | 66,346 / 1,169,828 | 1024（10 张） / 2048（10 张） |  | 3.79 × 0.80 × 2.15 | 3.3 / 50.4 | [`models/sentosa.py`](../pipeline/blender/models/sentosa.py) |
| <img src="previews/skyhelix.jpg" width="120" alt="圣淘沙天空之环"> | 圣淘沙天空之环<br>SkyHelix Sentosa<br>[`skyhelix`](glb/skyhelix.glb) | 45,000 / 724,584 | 1024（3 张） / 2048（3 张） |  | 0.90 × 1.90 × 0.90 | 2.6 / 31.1 | [`models/skyhelix.py`](../pipeline/blender/models/skyhelix.py) |
| <img src="previews/skywalk.jpg" width="120" alt="西乐索炮台空中步道"> | 西乐索炮台空中步道<br>Fort Siloso Skywalk<br>[`skywalk`](glb/skywalk.glb) | 40,040 / 440,460 | 1024（3 张） / 2048（3 张） |  | 1.75 × 0.97 × 0.71 | 2.6 / 22.4 | [`models/skywalk.py`](../pipeline/blender/models/skywalk.py) |
| <img src="previews/hawker.jpg" width="120" alt="小贩中心"> | 小贩中心<br>Hawker centre<br>[`hawker`](glb/hawker.glb) | 53,527 / 372,234 | 1024（4 张） / 2048（4 张） |  | 2.30 × 1.13 × 1.54 | 4.2 / 24.7 | [`models/hawker.py`](../pipeline/blender/models/hawker.py) |
| <img src="previews/hdb.jpg" width="120" alt="组屋"> | 组屋<br>HDB flats<br>[`hdb`](glb/hdb.glb) | 39,929 / 494,551 | 576（2 张） / 2048（3 张） |  | 1.85 × 1.77 × 0.60 | 4.7 / 26.8 | [`models/hdb.py`](../pipeline/blender/models/hdb.py) |

## 城市与街头

| 预览 | 名称 | 三角面 轻 / 全 | 贴图 轻 / 全 | 动画 | 尺寸（全版本） | 文件 MB 轻 / 全 | 脚本 |
|---|---|---|---|---|---|---|---|
| <img src="previews/terraces.jpg" width="120" alt="排屋（3 排）"> | 排屋（3 排）<br>Terraced houses, 3<br>[`terraces`](glb/terraces.glb) | 6,416 / 117,324 | 1024（3 张） / 2048（4 张） |  | 3.19 × 0.40 × 0.40 | 0.5 / 10.5 | [`models/fabric.py`](../pipeline/blender/models/fabric.py) |
| <img src="previews/street_lamps.jpg" width="120" alt="路灯"> | 路灯<br>Street lamp<br>[`street_lamps`](glb/street_lamps.glb) | 296 / 3,272 | 128（3 张） / 16（3 张） |  | 0.03 × 0.66 × 0.32 | 0.0 / 0.1 | [`models/orchard.py`](../pipeline/blender/models/orchard.py) |
| <img src="previews/bus_stop.jpg" width="120" alt="公交站"> | 公交站<br>Bus stop<br>[`bus_stop`](glb/bus_stop.glb) | 4,000 / 7,890 | 1024（4 张） / 2048（3 张） |  | 0.63 × 0.29 × 0.19 | 0.4 / 1.3 | [`models/street_things.py`](../pipeline/blender/models/street_things.py) |
| <img src="previews/dragon_playground.jpg" width="120" alt="龙头游乐场"> | 龙头游乐场<br>Dragon playground<br>[`dragon_playground`](glb/dragon_playground.glb) | 40,142 / 58,470 | 512（6 张） / 512（6 张） |  | 2.25 × 0.71 × 1.34 | 1.6 / 2.7 | [`models/street_things.py`](../pipeline/blender/models/street_things.py) |
| <img src="previews/viaduct.jpg" width="120" alt="高架桥与小列车"> | 高架桥与小列车<br>Viaduct with a small train<br>[`viaduct`](glb/viaduct.glb) | 17,152 / 17,152 | 1024（3 张） / 2048（3 张） |  | 4.50 × 0.62 × 0.23 | 0.9 / 3.2 | [`models/citylife.py`](../pipeline/blender/models/citylife.py) |
| <img src="previews/port.jpg" width="120" alt="港口吊机"> | 港口吊机<br>Container port<br>[`port`](glb/port.glb) | 38,659 / 378,782 | 1024（4 张） / 2048（3 张） | `crane_haul`、形变 1 个（只在全） | 1.80 × 1.40 × 1.34 | 3.1 / 14.4 | [`models/port.py`](../pipeline/blender/models/port.py) |
| <img src="previews/flag_pole.jpg" width="120" alt="国旗与旗杆"> | 国旗与旗杆<br>Flag on a pole<br>[`flag_pole`](glb/flag_pole.glb) | 21,551 / 21,551 | 1024（4 张） / 2048（4 张） |  | 1.08 × 2.12 × 0.27 | 0.8 / 2.6 | [`models/flags.py`](../pipeline/blender/models/flags.py) |
| <img src="previews/poster_signs.jpg" width="120" alt="禁止标志牌（3 块）"> | 禁止标志牌（3 块）<br>Prohibition signs, 3<br>[`poster_signs`](glb/poster_signs.glb) | 7,740 / 7,740 | 1024（4 张） / 2048（4 张） |  | 1.88 × 0.58 × 0.05 | 0.4 / 0.9 | [`models/mrt.py`](../pipeline/blender/models/mrt.py) |

## 植物与自然

| 预览 | 名称 | 三角面 轻 / 全 | 贴图 轻 / 全 | 动画 | 尺寸（全版本） | 文件 MB 轻 / 全 | 脚本 |
|---|---|---|---|---|---|---|---|
| <img src="previews/raintree.jpg" width="120" alt="雨树（3 棵，远景用）"> | 雨树（3 棵，远景用）<br>Rain trees, 3, for a distance<br>[`raintree`](glb/raintree.glb) | 19,920 / 43,986 | 1024（1 张） / 2048（3 张） |  | 4.55 × 0.79 × 1.33 | 1.0 / 7.4 | [`models/plants.py`](../pipeline/blender/models/plants.py) |
| <img src="previews/raintree_near.jpg" width="120" alt="雨树（2 棵，近景用）"> | 雨树（2 棵，近景用）<br>Rain trees, 2, for close views<br>[`raintree_near`](glb/raintree_near.glb) | 7,531 / 497,014 | 512（1 张） / 2048（3 张） |  | 7.66 × 1.50 × 3.42 | 0.4 / 49.7 | [`models/raintrees.py`](../pipeline/blender/models/raintrees.py) |
| <img src="previews/coconut_palm.jpg" width="120" alt="椰子树（5 棵）"> | 椰子树（5 棵）<br>Coconut palms, 5<br>[`coconut_palm`](glb/coconut_palm.glb) | 19,310 / 25,916 | 1024（1 张） / 2048（3 张） |  | 4.29 × 0.90 × 0.68 | 0.7 / 4.6 | [`models/coconut.py`](../pipeline/blender/models/coconut.py) |
| <img src="previews/palms_other.jpg" width="120" alt="其他棕榈（5 棵）"> | 其他棕榈（5 棵）<br>Other palms, 5<br>[`palms_other`](glb/palms_other.glb) | 9,370 / 43,884 | 1024（1 张） / 2048（3 张） |  | 3.43 × 0.91 × 0.53 | 0.4 / 3.4 | [`models/plants.py`](../pipeline/blender/models/plants.py) |
| <img src="previews/shrubs.jpg" width="120" alt="灌木与九重葛（9 丛）"> | 灌木与九重葛（9 丛）<br>Shrubs and bougainvillea, 9<br>[`shrubs`](glb/shrubs.glb) | 12,134 / 71,936 | 1024（1 张） / 顶点色 |  | 3.68 × 0.18 × 0.33 | 0.9 / 3.8 | [`models/plants.py`](../pipeline/blender/models/plants.py) |
| <img src="previews/jewel_plants.jpg" width="120" alt="室内热带植物（24 种）"> | 室内热带植物（24 种）<br>Tropical plants, 24 kinds<br>[`jewel_plants`](glb/jewel_plants.glb) | 89,882 / 390,292 | 1024（3 张） / 1024（3 张） |  | 8.30 × 4.22 × 6.23 | 4.7 / 17.1 | [`models/jewel_plants.py`](../pipeline/blender/models/jewel_plants.py) |

## 交通工具

| 预览 | 名称 | 三角面 轻 / 全 | 贴图 轻 / 全 | 动画 | 尺寸（全版本） | 文件 MB 轻 / 全 | 脚本 |
|---|---|---|---|---|---|---|---|
| <img src="previews/plane.jpg" width="120" alt="玩具客机"> | 玩具客机<br>Toy airliner<br>[`plane`](glb/plane.glb) | 25,000 / 96,847 | 1024（4 张） / 2048（4 张） |  | 1.24 × 0.63 × 1.43 | 1.2 / 5.8 | [`models/airliner.py`](../pipeline/blender/models/airliner.py) |
| <img src="previews/train.jpg" width="120" alt="地铁车厢"> | 地铁车厢<br>Metro carriage<br>[`train`](glb/train.glb) | 24,280 / 196,908 | 1024（3 张） / 2048（4 张） |  | 2.42 × 0.81 × 0.53 | 1.0 / 10.9 | [`models/mrt.py`](../pipeline/blender/models/mrt.py) |
| <img src="previews/bus.jpg" width="120" alt="双层巴士"> | 双层巴士<br>Double-decker bus<br>[`bus`](glb/bus.glb) | 41,395 / 41,395 | 1024（3 张） / 2048（3 张） |  | 0.19 × 0.25 × 0.56 | 1.6 / 3.0 | [`models/street_things.py`](../pipeline/blender/models/street_things.py) |
| <img src="previews/taxi.jpg" width="120" alt="出租车"> | 出租车<br>Taxi<br>[`taxi`](glb/taxi.glb) | 38,700 / 38,700 | 1024（3 张） / 2048（3 张） |  | 0.14 × 0.11 × 0.26 | 1.4 / 3.1 | [`models/vehicles.py`](../pipeline/blender/models/vehicles.py) |
| <img src="previews/cable_car.jpg" width="120" alt="红色缆车舱"> | 红色缆车舱<br>Red cable car cabin<br>[`cable_car`](glb/cable_car.glb) | 49,997 / 122,120 | 1024（7 张） / 2048（7 张） |  | 0.44 × 0.90 × 0.42 | 1.4 / 4.3 | [`models/cablecar.py`](../pipeline/blender/models/cablecar.py) |
| <img src="previews/cable_cabin.jpg" width="120" alt="黄色缆车舱（开着门）"> | 黄色缆车舱（开着门）<br>Yellow cable car cabin, doors open<br>[`cable_cabin`](glb/cable_cabin.glb) | 49,928 / 122,120 | 1024（3 张） / 2048（3 张） |  | 2.54 × 5.25 × 2.45 | 1.3 / 4.4 | [`models/cablecar.py`](../pipeline/blender/models/cablecar.py) |
| <img src="previews/cable_station.jpg" width="120" alt="缆车站"> | 缆车站<br>Cable car station<br>[`cable_station`](glb/cable_station.glb) | 59,999 / 266,220 | 1024（7 张） / 2048（7 张） |  | 2.29 × 1.56 × 1.96 | 2.3 / 11.5 | [`models/cablecar.py`](../pipeline/blender/models/cablecar.py) |
| <img src="previews/bumboat.jpg" width="120" alt="驳船"> | 驳船<br>Bumboat<br>[`bumboat`](glb/bumboat.glb) | 29,999 / 109,997 | 1024（4 张） / 2048（4 张） |  | 0.26 × 0.30 × 1.02 | 1.6 / 7.7 | [`models/boats.py`](../pipeline/blender/models/boats.py) |
| <img src="previews/cargo_ships.jpg" width="120" alt="集装箱货轮"> | 集装箱货轮<br>Container ship<br>[`cargo_ships`](glb/cargo_ships.glb) | 7,158 / 160,000 | 512（4 张） / 2048（4 张） |  | 0.48 × 0.73 × 2.84 | 0.4 / 13.5 | [`models/boats.py`](../pipeline/blender/models/boats.py) |
| <img src="previews/sail_tug.jpg" width="120" alt="帆船与拖船"> | 帆船与拖船<br>Sailing boat and tug<br>[`sail_tug`](glb/sail_tug.glb) | 7,903 / 153,541 | 512（4 张） / 2048（4 张） |  | 0.95 × 1.10 × 1.38 | 0.4 / 9.7 | [`models/boats.py`](../pipeline/blender/models/boats.py) |

## 动物

| 预览 | 名称 | 三角面 轻 / 全 | 贴图 轻 / 全 | 动画 | 尺寸（全版本） | 文件 MB 轻 / 全 | 脚本 |
|---|---|---|---|---|---|---|---|
| <img src="previews/peacock.jpg" width="120" alt="孔雀"> | 孔雀<br>Peacock<br>[`peacock`](glb/peacock.glb) | 119,780 / 1,494,048 | 512（5 张） / 512（5 张） | 形变 7 个（只在全） | 0.44 × 0.89 × 2.33 | 10.5 / 125.2 | [`models/peacock.py`](../pipeline/blender/models/peacock.py) |
| <img src="previews/monitor.jpg" width="120" alt="水巨蜥"> | 水巨蜥<br>Water monitor<br>[`monitor`](glb/monitor.glb) | 24,999 / 700,000 | 1024（3 张） / 2048（3 张） |  | 0.90 × 0.44 × 0.87 | 1.6 / 43.0 | [`models/monitor.py`](../pipeline/blender/models/monitor.py) |
| <img src="previews/birds.jpg" width="120" alt="鸽子"> | 鸽子<br>Pigeon<br>[`birds`](glb/birds.glb) | 64,468 / 64,468 | 顶点色 / 顶点色 | 形变 13 个 | 0.05 × 0.10 × 0.15 | 8.2 / 8.2 | [`models/pigeon.py`](../pipeline/blender/models/pigeon.py) |
| <img src="previews/tiger.jpg" width="120" alt="虎"> | 虎<br>Tiger<br>[`tiger`](glb/tiger.glb) | 22,948 / 1,469,818 | 1024（3 张） / 2048（3 张） |  | 0.58 × 0.54 × 1.22 | 1.5 / 136.7 | [`models/tiger.py`](../pipeline/blender/models/tiger.py) |
| <img src="previews/elephant.jpg" width="120" alt="亚洲象"> | 亚洲象<br>Asian elephant<br>[`elephant`](glb/elephant.glb) | 25,000 / 490,029 | 1024（3 张） / 2048（3 张） |  | 0.76 × 0.96 × 1.55 | 1.7 / 22.0 | [`models/elephant.py`](../pipeline/blender/models/elephant.py) |
| <img src="previews/pangolin.jpg" width="120" alt="穿山甲"> | 穿山甲<br>Pangolin<br>[`pangolin`](glb/pangolin.glb) | 24,987 / 359,771 | 1024（3 张） / 2048（3 张） |  | 0.50 × 0.55 × 0.99 | 2.2 / 21.7 | [`models/pangolin.py`](../pipeline/blender/models/pangolin.py) |
| <img src="previews/otter_stand.jpg" width="120" alt="站着的水獭（一大一小）"> | 站着的水獭（一大一小）<br>Otters standing, two<br>[`otter_stand`](glb/otter_stand.glb) | 84,744 / 84,744 | 1024（3 张） / 2048（3 张） |  | 0.80 × 0.56 × 0.52 | 4.7 / 7.8 | [`models/zoo_otters.py`](../pipeline/blender/models/zoo_otters.py) |
| <img src="previews/otter_swim.jpg" width="120" alt="游水的水獭"> | 游水的水獭<br>Otter swimming<br>[`otter_swim`](glb/otter_swim.glb) | 45,192 / 45,192 | 1024（3 张） / 2048（3 张） |  | 0.37 × 0.28 × 1.00 | 2.6 / 5.6 | [`models/zoo_otters.py`](../pipeline/blender/models/zoo_otters.py) |
| <img src="previews/otter_pup.jpg" width="120" alt="小水獭"> | 小水獭<br>Otter pup<br>[`otter_pup`](glb/otter_pup.glb) | 45,192 / 45,192 | 1024（3 张） / 2048（3 张） |  | 0.28 × 0.23 × 0.62 | 2.7 / 5.5 | [`models/zoo_otters.py`](../pipeline/blender/models/zoo_otters.py) |
| <img src="previews/manta.jpg" width="120" alt="蝠鲼"> | 蝠鲼<br>Manta ray<br>[`manta`](glb/manta.glb) | 22,980 / 163,988 | 1024（3 张） / 2048（3 张） |  | 1.21 × 0.32 × 1.26 | 0.7 / 6.1 | [`models/manta.py`](../pipeline/blender/models/manta.py) |
| <img src="previews/jellyfish.jpg" width="120" alt="水母"> | 水母<br>Jellyfish<br>[`jellyfish`](glb/jellyfish.glb) | 24,704 / 136,576 | 1024（4 张） / 2048（4 张） |  | 0.51 × 1.10 × 0.48 | 0.9 / 6.8 | [`models/jellyfish.py`](../pipeline/blender/models/jellyfish.py) |
| <img src="previews/leafy_dragon.jpg" width="120" alt="叶海龙"> | 叶海龙<br>Leafy seadragon<br>[`leafy_dragon`](glb/leafy_dragon.glb) | 23,812 / 185,174 | 1024（3 张） / 2048（3 张） |  | 0.15 × 0.75 × 1.08 | 0.9 / 7.1 | [`models/leafy_dragon.py`](../pipeline/blender/models/leafy_dragon.py) |
| <img src="previews/koi.jpg" width="120" alt="锦鲤（3 条）"> | 锦鲤（3 条）<br>Koi, 3<br>[`koi`](glb/koi.glb) | 15,030 / 15,030 | 1024（3 张） / 2048（3 张） |  | 0.44 × 0.11 × 0.30 | 0.6 / 1.9 | — |
| <img src="previews/minnow.jpg" width="120" alt="小河鱼（3 条）"> | 小河鱼（3 条）<br>River fish, 3<br>[`minnow`](glb/minnow.glb) | 8,862 / 8,862 | 1024（3 张） / 2048（3 张） |  | 0.21 × 0.06 × 0.20 | 0.4 / 1.6 | — |

## 新加坡美食

| 预览 | 名称 | 三角面 轻 / 全 | 贴图 轻 / 全 | 动画 | 尺寸（全版本） | 文件 MB 轻 / 全 | 脚本 |
|---|---|---|---|---|---|---|---|
| <img src="previews/chicken_rice.jpg" width="120" alt="海南鸡饭"> | 海南鸡饭<br>Hainanese chicken rice<br>[`chicken_rice`](glb/chicken_rice.glb) | 28,932 / 1,351,008 | 1024（4 张） / 2048（4 张） |  | 0.99 × 0.22 × 0.99 | 1.4 / 50.5 | [`models/chickenrice.py`](../pipeline/blender/models/chickenrice.py) |
| <img src="previews/kaya_set.jpg" width="120" alt="咖椰吐司套餐"> | 咖椰吐司套餐<br>Kaya toast set<br>[`kaya_set`](glb/kaya_set.glb) | 99,920 / 479,024 | 1024（3 张） / 2048（3 张） |  | 0.79 × 0.19 × 0.82 | 2.9 / 16.8 | [`models/kayatoast.py`](../pipeline/blender/models/kayatoast.py) |
| <img src="previews/kopi_bag.jpg" width="120" alt="袋装咖啡"> | 袋装咖啡<br>Coffee in a bag<br>[`kopi_bag`](glb/kopi_bag.glb) | 54,368 / 54,368 | 1024（3 张） / 2048（3 张） | 形变 2 个 | 0.55 × 0.91 × 0.32 | 1.5 / 2.1 | [`models/street_things.py`](../pipeline/blender/models/street_things.py) |
| <img src="previews/laksa.jpg" width="120" alt="叻沙"> | 叻沙<br>Laksa<br>[`laksa`](glb/laksa.glb) | 49,996 / 246,709 | 1024（4 张） / 2048（4 张） |  | 0.74 × 0.41 × 0.85 | 2.1 / 12.6 | [`models/laksa.py`](../pipeline/blender/models/laksa.py) |
| <img src="previews/chilli_crab.jpg" width="120" alt="辣椒蟹"> | 辣椒蟹<br>Chilli crab<br>[`chilli_crab`](glb/chilli_crab.glb) | 29,414 / 235,158 | 1024（3 张） / 2048（3 张） |  | 1.13 × 0.31 × 1.64 | 2.7 / 12.6 | [`models/chilli_crab.py`](../pipeline/blender/models/chilli_crab.py) |
| <img src="previews/satay.jpg" width="120" alt="沙爹"> | 沙爹<br>Satay<br>[`satay`](glb/satay.glb) | 29,370 / 421,770 | 1024（3 张） / 2048（3 张） |  | 1.09 × 0.22 × 1.13 | 2.7 / 17.1 | [`models/satay.py`](../pipeline/blender/models/satay.py) |
| <img src="previews/prata.jpg" width="120" alt="印度煎饼"> | 印度煎饼<br>Roti prata<br>[`prata`](glb/prata.glb) | 28,715 / 326,844 | 1024（3 张） / 2048（3 张） |  | 1.00 × 0.20 × 1.00 | 2.4 / 15.6 | [`models/prata.py`](../pipeline/blender/models/prata.py) |
| <img src="previews/nasi_lemak.jpg" width="120" alt="椰浆饭"> | 椰浆饭<br>Nasi lemak<br>[`nasi_lemak`](glb/nasi_lemak.glb) | 29,352 / 1,394,060 | 1024（4 张） / 2048（4 张） |  | 1.00 × 0.23 × 1.00 | 1.5 / 50.2 | [`models/nasi_lemak.py`](../pipeline/blender/models/nasi_lemak.py) |
| <img src="previews/curry_puff.jpg" width="120" alt="咖喱角"> | 咖喱角<br>Curry puffs<br>[`curry_puff`](glb/curry_puff.glb) | 60,110 / 492,564 | 1024（3 张） / 2048（3 张） |  | 0.81 × 0.16 × 0.81 | 2.4 / 21.3 | [`models/curry_puff.py`](../pipeline/blender/models/curry_puff.py) |
| <img src="previews/coconut_shake.jpg" width="120" alt="椰子冰沙"> | 椰子冰沙<br>Coconut shake<br>[`coconut_shake`](glb/coconut_shake.glb) | 24,320 / 274,830 | 1024（3 张） / 2048（3 张） |  | 0.77 × 1.07 × 0.66 | 2.1 / 11.0 | [`models/coconut_shake.py`](../pipeline/blender/models/coconut_shake.py) |
| <img src="previews/pandan_cake.jpg" width="120" alt="斑斓蛋糕"> | 斑斓蛋糕<br>Pandan cake<br>[`pandan_cake`](glb/pandan_cake.glb) | 30,000 / 1,404,236 | 1024（4 张） / 2048（4 张） |  | 1.00 × 0.30 × 1.00 | 2.2 / 46.9 | [`models/pandan_cake.py`](../pipeline/blender/models/pandan_cake.py) |

## 场景与其他

| 预览 | 名称 | 三角面 轻 / 全 | 贴图 轻 / 全 | 动画 | 尺寸（全版本） | 文件 MB 轻 / 全 | 脚本 |
|---|---|---|---|---|---|---|---|
| <img src="previews/platform.jpg" width="120" alt="地铁站台"> | 地铁站台<br>Metro platform<br>[`platform`](glb/platform.glb) | 91,829 / 534,349 | 1024（9 张） / 2048（9 张） |  | 11.54 × 5.61 × 7.81 | 3.3 / 16.4 | [`models/mrt.py`](../pipeline/blender/models/mrt.py) |
| <img src="previews/stadium_finish.jpg" width="120" alt="体育场与终点线"> | 体育场与终点线<br>Stadium with the finish<br>[`stadium_finish`](glb/stadium_finish.glb) | 156,813 / 744,167 | 1024（4 张） / 2048（4 张） |  | 3.08 × 0.81 × 4.09 | 3.3 / 24.4 | [`models/stadium_finish.py`](../pipeline/blender/models/stadium_finish.py) |
| <img src="previews/night_safari.jpg" width="120" alt="夜间动物园一角"> | 夜间动物园一角<br>Corner of the night zoo<br>[`night_safari`](glb/night_safari.glb) | 61,564 / 731,975 | 1024（8 张） / 2048（8 张） |  | 3.06 × 1.97 × 1.93 | 10.5 / 33.9 | [`fx/night_safari.py`](../pipeline/blender/fx/night_safari.py) |
| <img src="previews/otter_walk.jpg" width="120" alt="木栈道与拱桥"> | 木栈道与拱桥<br>Boardwalk and bridge<br>[`otter_walk`](glb/otter_walk.glb) | 50,284 / 112,644 | 1024（3 张） / 2048（3 张） |  | 12.26 × 1.61 × 3.73 | 1.6 / 5.3 | [`fx/zoo_a.py`](../pipeline/blender/fx/zoo_a.py) |
| <img src="previews/bell.jpg" width="120" alt="铜铃架"> | 铜铃架<br>Bell on a trestle<br>[`bell`](glb/bell.glb) | 40,020 / 59,116 | 1024（3 张） / 2048（3 张） |  | 0.93 × 1.35 × 0.50 | 1.0 / 2.8 | — |
