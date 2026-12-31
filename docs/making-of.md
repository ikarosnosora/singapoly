# SINGAPOLY 项目制作经过

SINGAPOLY 是一部竖屏微缩风格短片（1080×1920，另有 2160×3840 HDR 版，60 fps，121.33 秒，7,280 帧，首尾循环），把一次新加坡旅行改写成铺在迷你新加坡棋盘上的一局桌游。三枚棋子是没有脸的物件——黄跑鞋、蓝牛仔背包、榴莲；实拍素材只出现在棋盘弹出的卡片上。

全片主体在 2026 年 12 月 27 日晚至 12 月 30 日傍晚做成，12 月 30 日晚至 31 日清晨又完成了一轮局部修补、声音微调与 4K HDR 重渲。作者（ikarosalpha，另一位主演 echo）担任总导演、编剧和制片；Claude 担任导演，负责总控流程、写任务书和合拢代码；Astra 负责建模、渲染脚本与声音；Neon 负责独立审片与文案。前四天共发出 108 份任务书（Astra 93 份、Neon 15 份；另 1 份属于后来的网页游戏）和 25 个多代理工作流（另 1 个属于网页游戏）。

本文按时间顺序记录十五个阶段——包括推翻重来和扔掉的东西。文中时间均为北京/新加坡时间。本篇独立成文，不依赖其他文档。

---

## 一、浏览器里的第一版：一包卡牌

*12-27 23:19 至 12-28 03:31*

动手画画面之前，先用文字写了三个完全不同的故事方向：把旅行做成一包卡牌的发售预告、做成城市软件发布会、用一条路线一镜到底串起全城。作者选了第一个。

第一版直接用 three.js 在浏览器里搭：拆卡包、飞出卡片，用浏览器代码建了榴莲和缆车，又按 OpenStreetMap 地图数据生成了一座白色城市。同一夜请没参与制作的审片人挑错，改了两轮，做出一版 80.27 秒的横屏成片。

<table>
  <tr>
    <td><img src="../media/docs/process/first-version-1-card-pack.jpg" alt="第一版：拆卡包" width="100%"></td>
    <td><img src="../media/docs/process/first-version-3-durian-and-cable-car.jpg" alt="第一版：浏览器里的模型" width="100%"></td>
  </tr>
  <tr>
    <td align="center">第一版：拆卡包</td>
    <td align="center">第一版：浏览器里的模型</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/process/first-version-2-city-from-map-data.jpg" alt="第一版：地图数据生成的城市" width="100%"></td>
    <td><img src="../media/docs/film/first-board-night-and-day.jpg" alt="第一版的城市：夜与昼" width="100%"></td>
  </tr>
  <tr>
    <td align="center">第一版：地图数据生成的城市（© OpenStreetMap contributors, ODbL）</td>
    <td align="center">第一版的城市：夜与昼（© OpenStreetMap contributors, ODbL）</td>
  </tr>
</table>

这一版大部分没留用：文案外人看不懂，棋盘不够细，浏览器里拼出来的模型太粗糙。留到终版的有四样：节拍网格（1 拍 = 28 帧 = 0.466667 秒）、纯代码合成声音、先定故事再动手，以及请局外人审片。

---

## 二、还在浏览器里：城市变成棋盘

*12-28 18:29 至 23:19*

第二天傍晚先顺着卡牌往下试，打算把一包拆成三包，画了三款卡背，也做了第一版鱼尾狮。到了晚上，三包卡的方案归档，整个城市改成了一张带边框的桌游棋盘：格子印着图标和数字，一只金色玩具鞋当棋子，云插在细杆上，鱼尾狮也照照片重新雕了一版。

<table>
  <tr>
    <td><img src="../media/docs/process/board-1-in-the-browser.jpg" alt="第二版：浏览器里的棋盘" width="100%"></td>
    <td><img src="../media/docs/film/second-board-from-above.jpg" alt="第二版棋盘俯视" width="100%"></td>
  </tr>
  <tr>
    <td align="center">第二版：浏览器里的棋盘</td>
    <td align="center">第二版棋盘俯视</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/models/merlion-1-first-try.jpg" alt="第一版鱼尾狮，已作废" width="100%"></td>
    <td><img src="../media/docs/process/cards-1-first-three-backs.jpg" alt="最早的三款卡背" width="100%"></td>
  </tr>
  <tr>
    <td align="center">第一版鱼尾狮，已作废</td>
    <td align="center">最早的三款卡背</td>
  </tr>
</table>

这一轮还是没过关。第一版鱼尾狮像卡通吉祥物，作者直接否掉；第二版嘴张得太大、鼻吻偏长、鬃毛像瓦片，也没有通过。整张棋盘像光滑的塑料玩具，处处一样亮，每个格子都在用图标解释自己。唯独留下一个核心结构：岛上一圈格子，棋子走到哪一格，就发生哪里的事。这个圈一直保留到了终版。

---

## 三、改用 Blender，每个模型是一个脚本

*12-29 00:43 至 01:46*

凌晨彻底换路。故事定为一局真实的桌游：掷骰子，走到哪里，就触发那里发生过的事。棋盘是盒子里的一座迷你新加坡，棋子定为黄跑鞋、蓝牛仔背包和榴莲。作者决定三枚棋子没有脸、没有手脚，全靠动作演。

工具从浏览器切换为无界面 Blender（`bpy` 5.2 Python 模块），每个模型写成一个 Python 脚本，每改一轮自动出多角度看样图。浏览器里的旧棋盘、金色玩具鞋和玩具楼全部作废。

![跑鞋和背包的四轮](../media/docs/pairs/shoe-and-bag-four-rounds.jpg)

*跑鞋和背包的四轮*

![榴莲：浏览器版、起形、定稿](../media/docs/pairs/durian-three-versions.jpg)

*榴莲：浏览器版、起形、定稿*

中途的错误也都留着记录：00:55 的第一轮鞋和包，翻盖飘在半空；十分钟后的 01:05，鞋带、牛仔布和皮革已经齐全。00:54 的狮头还只是一团大形，四分钟后就长出了鼻子、牙和耳朵；00:59 先定身体比例，01:03 排上鳞片与卷尾。01:18 搭出了第一座完整的 Blender 城。

<table>
  <tr>
    <td><img src="../media/docs/pairs/merlion-head-three-rounds.jpg" alt="狮头：起形、四分钟后、成品" width="100%"></td>
    <td><img src="../media/docs/pairs/merlion-body-before-and-with-scales.jpg" alt="先定比例，再排鳞片" width="100%"></td>
  </tr>
  <tr>
    <td align="center">狮头：起形、四分钟后、成品（右格为后一晚定稿）</td>
    <td align="center">先定比例，再排鳞片</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/pairs/marina-bay-sands-three-versions.jpg" alt="滨海湾金沙的三版模型" width="100%"></td>
    <td><img src="../media/docs/process/board-2-first-city-in-blender.jpg" alt="第一座 Blender 城" width="100%"></td>
  </tr>
  <tr>
    <td align="center">滨海湾金沙的三版模型（© OpenStreetMap contributors, ODbL）</td>
    <td align="center">第一座 Blender 城</td>
  </tr>
</table>

从此，跑鞋、背包、榴莲的质感成了整座城市的标尺。

---

## 四、同一夜：卡片、盒盖，和一条叫“克制”的规则

*12-29 00:38 至 02:51*

建模的同时，平面设计也在推进。Astra 和 Neon 各画了一套卡背，互相书面评审；卡背里初版画了一只虚构的橙色跑鞋，和三维棋子对不上，一小时内照着棋子模型重画。定稿卡背像真实印刷品一样分版：一张印刷颜色版，一张黑白烫金版。

<table>
  <tr>
    <td><img src="../media/docs/process/cards-3-two-proposals.jpg" alt="两种卡背，各两套提案" width="100%"></td>
    <td><img src="../media/docs/process/cards-4-shoe-redrawn.jpg" alt="照棋子重画跑鞋卡背" width="100%"></td>
  </tr>
  <tr>
    <td align="center">两种卡背，各两套提案</td>
    <td align="center">照棋子重画跑鞋卡背</td>
  </tr>
</table>

![印刷版与烫金版](../media/docs/process/cards-5-print-plate-and-foil-plate.jpg)

*印刷版与烫金版*

盒盖一共做了三轮。第一轮是一幅堆满地标、棋子和飞机的插画盒盖，配上三个直白的备选片名；全部被否，因为画面和名字把片子讲完了，也没有桌游会叫这样的名字。第二轮两边各做了三款很安静的盒盖，依然没有采用。

<table>
  <tr>
    <td><img src="../media/docs/process/box-1-illustrated-lid-three-titles.jpg" alt="第一版盒盖，未采用" width="100%"></td>
    <td><img src="../media/docs/process/box-3-six-quiet-lids.jpg" alt="第二轮六款盒盖，未采用" width="100%"></td>
  </tr>
  <tr>
    <td align="center">第一版盒盖，未采用</td>
    <td align="center">第二轮六款盒盖，未采用</td>
  </tr>
</table>

02:03 起，这条判断写成了书面规则——“克制”：名字和封面不解释，一个意思只说一遍，画面里不加注释。此后几乎每一份任务书都要求先读它。作者同时决定，纸盒只是片中开场与收尾的道具，不做封面。02:51，第三轮盒盖定稿。

![第三轮：定稿盒盖](../media/docs/process/box-4-final-lid.jpg)

*第三轮：定稿盒盖*

---

## 五、先用色块把整部片排完

*12-29 01:27 至 05:39*

天亮之前没有急着精修单个镜头，而是先逐站过完素材，写了三份互相竞争的分镜，合拢出一版完整顺序。三维镜头先用最简单的平涂色块替身占位，配处理好的实拍素材直接剪出整片；同一夜开始给 26 个三维镜头摆位、调动作，也做了铝箔包装撕开的逐帧测试。

<table>
  <tr>
    <td><img src="../media/docs/film/flat-cut-plan.jpg" alt="先用色块排出三维镜头" width="100%"></td>
    <td><img src="../media/docs/film/island-blocks-and-models.jpg" alt="岛：先是色块，后是模型" width="100%"></td>
  </tr>
  <tr>
    <td align="center">先用色块排出三维镜头</td>
    <td align="center">岛：先是色块，后是模型</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/process/gel-tearing-six-moments.jpg" alt="包装撕开的六个瞬间" width="100%"></td>
    <td><img src="../media/docs/process/colour-1-graphic-layers.jpg" alt="平面色层试验" width="100%"></td>
  </tr>
  <tr>
    <td align="center">包装撕开的六个瞬间</td>
    <td align="center">平面色层试验</td>
  </tr>
</table>

落点闪光、冲击圈和白边在平面色层试验后取消，只留下压暗画面的两处。05:29，第二版完整剪辑出炉：横屏 1280×720，94.27 秒。就算鞋、包、榴莲还只是几块色块，全片的节奏和走位已经看得清楚。05:39，配乐第二版对上了这版剪辑。

---

## 六、光、天空和地面

*12-29 01:29 至 15:54*

模型摆上岛之后，最反复被指出的问题是正午硬光和背景像一张彩色卡纸。上午陆续补齐了环境光、体积云、体积光束和材质次表面散射，让光能透进花瓣、树叶和棋盘格，并把这些能力拆成独立模块（`pipeline/blender/fx/` 下的 `sky.py`、`skin.py`、`beams.py`、`clouds.py`），供所有镜头复用。

<table>
  <tr>
    <td><img src="../media/docs/process/sky-1-paper-and-painted-sky.jpg" alt="平色背景与天空" width="100%"></td>
    <td><img src="../media/docs/process/material-1-subsurface-before-after.jpg" alt="光透进材料：前后" width="100%"></td>
  </tr>
  <tr>
    <td align="center">平色背景与天空</td>
    <td align="center">光透进材料：前后</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/process/light-1-beams-and-clouds-before-after.jpg" alt="光束与云：加入前后" width="100%"></td>
    <td><img src="../media/docs/pairs/rain-tree-before-after.jpg" alt="雨树：旧版与新版" width="100%"></td>
  </tr>
  <tr>
    <td align="center">光束与云：加入前后</td>
    <td align="center">雨树：旧版与新版</td>
  </tr>
</table>

中午开始专门重做地面：把平涂的绿底换成去斑的扫描草皮贴图、近景起伏、实体草叶和花圃。雨树照老树照片重做，去掉了粗树干和一团团的硬树叶。小贩中心和鸽子也在这一天下午开始搭建。早先漂在盘面上方的几朵小云，后来被整片天空取代。

![同一跳的四个阶段](../media/docs/film/jump-four-stages.jpg)

*同一跳的四个阶段*

---

## 七、从横屏改成竖屏

*12-29 17:16 至 19:30*

下午五点多，先挑了几个镜头直接按竖画幅渲出小样。作者看过后决定全片改竖屏（1080×1920），同时指出竖过来以后画面一半都是天，平色背景撑不住，必须把天空做实。旧横屏工程整套归档，从此只做竖屏。

<table>
  <tr>
    <td><img src="../media/docs/film/upright-trial-four.jpg" alt="第一次竖屏小样" width="100%"></td>
    <td><img src="../media/docs/film/jump-landscape-to-upright.jpg" alt="从横屏到竖屏" width="100%"></td>
  </tr>
  <tr>
    <td align="center">第一次竖屏小样</td>
    <td align="center">从横屏到竖屏</td>
  </tr>
</table>

横改竖不能只改分辨率或拉广角，所有机位都按竖画幅重新摆。17:42 出了从日出到夜晚的六张天空；18:09 所有三维镜头完成了竖屏重排。也是从这时起，渲染搬上了租来的单卡 RTX 5090，配合常驻小样任务尽早出 480p 画面，让作者随时能看。

<table>
  <tr>
    <td><img src="../media/docs/process/sky-2-six-skies.jpg" alt="六个时刻的天空" width="100%"></td>
    <td><img src="../media/docs/process/frames-every-3d-shot-upright.jpg" alt="竖屏重排后的 24 格" width="100%"></td>
  </tr>
  <tr>
    <td align="center">六个时刻的天空</td>
    <td align="center">竖屏重排后的 24 格</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/film/stadium-upright-three-stages.jpg" alt="体育场：竖屏的三版" width="100%"></td>
    <td><img src="../media/docs/film/horizon-three-skies.jpg" alt="海平线的三种天空" width="100%"></td>
  </tr>
  <tr>
    <td align="center">体育场：竖屏的三版</td>
    <td align="center">海平线的三种天空</td>
  </tr>
</table>

---

## 八、成批的任务书：天气、水、动物、食物

*12-29 18:16 至 21:10*

傍晚 18 点到 21 点这三个小时，一口气发出 41 份单代理任务书。雨、夜景、体育场、镜头水珠、瀑布、片名、封面、动物、食物，各自交给一位 Astra 独立推进，每份任务书自带完整上下文。其中一部分动物和食物按备用库制作，并不强求全部进片。

这一阶段立下了建模最关键的一条规矩：第一版孔雀像光滑的塑料玩具，放到牛仔布、鞋网面和真刺旁边不是一个世界的东西；改做金属棋子的方案也没通过。作者决定动物照着三枚棋子的质感重做，以后凡是新模型，先和三枚棋子并排站在同一种光里出一张对照图。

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

海南鸡饭也返了两次工：第一版米粒太粗，第二版太细像绒毯，第三版用程序把 13,650 粒长粒米模拟落进碗里再扣出来，才有了真实的油光和颗粒感。同一晚，小黄鸭顶水溅上镜头的第一次测试跑通；三个备选封面被否掉，但其中一个备选里的黄色充气字留了下来，后来成了海面上的片名。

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

![水打在镜头上：第一次跑通](../media/docs/film/splash-on-the-lens.jpg)

*水打在镜头上：第一次跑通*

<table>
  <tr>
    <td><img src="../media/docs/process/cover-2-floats-five-steps.jpg" alt="封面备选：五步修改" width="100%"></td>
    <td><img src="../media/docs/process/cover-3-four-ideas.jpg" alt="封面：三个备选与定稿" width="100%"></td>
  </tr>
  <tr>
    <td align="center">封面备选：五步修改</td>
    <td align="center">封面：三个备选与定稿</td>
  </tr>
</table>

---

## 九、八十多个短镜头并成长镜头

*12-29 20:10 至 23:17*

第一次把竖屏短镜头连起来看，最大的问题立刻暴露：切得太碎，实拍一放满屏就把观众拽出微缩世界。作者决定推翻旧剪辑，把 85 个短镜头先并成八条、后来定为 13 段长镜头；实拍画面只出现在从棋盘弹出的实体卡片上，同一种效果不用两次。原来的短镜头剪辑整套归档，白底卡片也换成画好的集换式卡片。

![程序画的棋盘平面图](../media/docs/process/board-3-plan.jpg)

*程序画的棋盘平面图*

多组画师并行写长镜头，相邻两段从同一份接缝文件（`pipeline/blender/shots/joints.py`）读取相机位置、速度、朝向、棋子与光。盒盖掀开直接落进盒里的海，玩具客机飞过片名、镜头穿过舷窗进客舱，都变成了一镜到底。22:38 起又改了一轮调度：三枚棋子不再全程挤在一起，每段由一枚带头，竖屏画面终于喘过气来。

<table>
  <tr>
    <td><img src="../media/docs/film/box-one-take.jpg" alt="从开盒到入海，一镜到底" width="100%"></td>
    <td><img src="../media/docs/film/plane-one-take.jpg" alt="从机身外一路飞进客舱" width="100%"></td>
  </tr>
  <tr>
    <td align="center">从开盒到入海，一镜到底</td>
    <td align="center">从机身外一路飞进客舱</td>
  </tr>
</table>

镜头能自由旋转后，原来只为固定机位画的天空不够用了，于是另做了一圈 360° 环绕天空，涵盖从夜到晨的渐变；发黑发浑的海水也重做了一遍。为确保个人照片和视频永不上传云端，三维渲染时卡面一律留黑（只保留反光与遮罩通道），拉回本机后再把实拍贴进卡片。

![环绕天空：从夜到晨](../media/docs/film/sky-round-the-clock.jpg)

*环绕天空：从夜到晨*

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

![渲染时卡面先留空](../media/docs/film/cards-still-empty.jpg)

*渲染时卡面先留空*

---

## 十、反复出现的东西，一件一件重做

*12-29 22:13 至 12-30 00:48*

全片骨架合拢后，Neon 分五段看片，另有五位独立审片人看整片小样，把反复出镜、又显假的道具逐个揪出来重做：

- **小黄鸭**：旧版像一整块塑料，眼睛是平的；22:44 重做定稿，水线外形误差压在 ±1.5% 内以兼容已经算好的流体缓存。
- **红骰子**：旧版像刷了漆的塑料块，第一轮改树脂后内部又出现圆形暗影；22:39 第三轮定稿。
- **咖椰吐司**：平视棚拍很细，放进开场俯拍只剩一小块时完全认不出；22:31 改成两片斜搭露出夹层。
- **早餐桌的光**：没有明确来光方向，盘子边缘发橙光、像飘在桌面上；先在同一机位试了四种光，00:48 改成单侧窗光定稿。
- **鱼尾狮狮头**：在近景机位里占满屏幕，旧头太光滑也太像人；00:27 换上带石纹的新头。
- **雨**：第一版只有几道白线，地面全干；后来连同积水、雾气和倒影一起重做。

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
  <img src="../media/docs/models/kaya-toast-before-after.jpg" alt="咖椰吐司：改摆法前后" width="50%"><br>
  <em>咖椰吐司：改摆法前后</em>
</p>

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

<table>
  <tr>
    <td><img src="../media/docs/pairs/merlion-in-the-film-before-after.jpg" alt="同一机位：重做狮头前后" width="100%"></td>
    <td><img src="../media/docs/pairs/merlion-four-versions.jpg" alt="鱼尾狮：前两版作废，第三版留用并重做头部" width="100%"></td>
  </tr>
  <tr>
    <td align="center">同一机位：重做狮头前后</td>
    <td align="center">鱼尾狮：前两版作废，第三版留用并重做头部</td>
  </tr>
</table>

---

## 十一、第一次看到整片，和最后一夜

*12-30 00:10 至 05:59*

零点十分，第一次拼出完整的竖屏 480p 整片小样，长 114.8 秒，其中大约第 97 到 105 秒还是空白。随后一整夜一边补缺、一边抓全片最弱的画面：

![第一次整片小样](../media/docs/film/first-full-draft-sheet.jpg)

*第一次整片小样*

鱼尾狮喷泉原来像一条蓝玻璃带，机场室内瀑布像一根发光的柱子，先后重做了水流形态。黄昏镜头里，精致地标旁边的普通楼房全是白盒子、夜里组屋的窗一律发黄，作者指出后当夜全部重建，加上了阳台、窗框、屋瓦和冷暖不一的室内光。机场穹顶从外面看像发光的圆桶，也在凌晨重做。街头小物和椰树则照老规矩和三枚棋子并排核对。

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

<table>
  <tr>
    <td><img src="../media/docs/film/small-houses-before-after.jpg" alt="普通楼房：重做前后" width="100%"></td>
    <td><img src="../media/docs/models/housing-block-windows-before-after.jpg" alt="组屋的窗：改灯光前后" width="100%"></td>
  </tr>
  <tr>
    <td align="center">普通楼房：重做前后</td>
    <td align="center">组屋的窗：改灯光前后</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/models/jewel-dome-before-after.jpg" alt="机场穹顶外观：重做前后" width="100%"></td>
    <td><img src="../media/docs/process/beside-the-pieces-1-street-things.jpg" alt="街头小物与棋子的对照图" width="100%"></td>
  </tr>
  <tr>
    <td align="center">机场穹顶外观：重做前后</td>
    <td align="center">街头小物与棋子的对照图</td>
  </tr>
</table>

![椰树和椰子的对照图](../media/docs/process/beside-the-pieces-2-palms-and-coconuts.jpg)

*椰树和椰子的对照图*

04:38，封面定稿。05:59，第一条全尺寸 1080×1920、60 帧成片渲染完成（114.80 秒）。

---

## 十二、审片、查漏，把丢掉的找回来

*12-30 10:07 至 14:12*

天亮后 Neon 分三份审完满尺寸成片，接着发现前一晚做好的镜头水珠没有接进成片——85 个短镜头并成长镜头时漏了。于是做了一轮专项查漏，把所有约定过的细节与已有模块和成片逐项核对，每一项都要求用逐帧截图证明。

查漏找回了一批丢掉的东西：镜头上的水珠、路上的车流、滨海湾的夜景灯光、花园里的近景雨树和鸽子、骰子落地扬起的尘粒。同期试了剪纸叠层，其中水花剪纸试片没有采用——白边太抢眼，反而挡住了落水的那一下。

<table>
  <tr>
    <td><img src="../media/docs/film/garden-before-after.jpg" alt="花园：找回雨树和鸽子" width="100%"></td>
    <td><img src="../media/docs/film/night-bay-upright.jpg" alt="滨海湾夜景的三版" width="100%"></td>
  </tr>
  <tr>
    <td align="center">花园：找回雨树和鸽子</td>
    <td align="center">滨海湾夜景的三版</td>
  </tr>
</table>

此外，从鱼尾狮口中出来、掠过海湾进博物馆的那一段路线高速运动，30 帧显抖，路线不变，改为真正的每秒 60 帧重新渲染。14:12 出了检查版成片，长度来到 120.40 秒。

<table>
  <tr>
    <td><img src="../media/docs/film/ride-first-take.jpg" alt="鱼尾狮到博物馆：初版" width="100%"></td>
    <td><img src="../media/docs/film/ride-last-take.jpg" alt="同一条路线，60 帧版" width="100%"></td>
  </tr>
  <tr>
    <td align="center">鱼尾狮到博物馆：初版</td>
    <td align="center">同一条路线，60 帧版</td>
  </tr>
</table>

<p align="center">
  <img src="../media/docs/process/collage-splash-not-used.jpg" alt="水花剪纸试片，未采用" width="55%"><br>
  <em>水花剪纸试片，未采用</em>
</p>

---

## 十三、一直并行的声音

*12-27 23:20 至 12-31 清晨*

声音和画面并行了全程，前四天迭代到第九版（v1–v9），最后一夜又经独立听评推进到 `v10` 与终版 `v10b`。配乐与拟音没有使用任何外部采样库，全部由 Astra 写 Python 代码从零合成，再和作者短片自带的 18 段现场声拼成四条独立声轨：音乐、音效、现场声、相册，48 kHz 24-bit 零增益直接相加。

画面每次增删长度，声音就重新对位：第三版按 50 和 51 小节各做过一条、取其一；片名、长镜头和结尾调整后，重音全部重新锁回节拍。全片有四段让音乐完全停下。

![四条声轨的波形](../media/docs/process/sound-1-four-stems.jpg)

*四条声轨的波形*

<table>
  <tr>
    <td><img src="../media/docs/process/sound-2-loudness-over-the-film.jpg" alt="全片短时响度" width="100%"></td>
    <td><img src="../media/docs/process/sound-3-levels-by-shot.jpg" alt="各段各轨的平均电平" width="100%"></td>
  </tr>
  <tr>
    <td align="center">全片短时响度</td>
    <td align="center">各段各轨的平均电平</td>
  </tr>
</table>

12 月 30 日傍晚前的两版只改了必须改的窗口：第八版在花园处插入两拍，只改写插入区间，其余 577 万多采样与前一版一致；第九版只替换两段现场声，其余同样零改动（当时实测 −13.994 LUFS、−1.940 dBTP）。当晚独立听评后又做了 `v10` 与终版 `v10b`（见第十五章），最终响度 −14.2 LUFS、真峰值 −1.8 dBTP。`v9` 的脚本未保留，`v10` 与 `v10b` 的脚本已放进仓库，运行需依赖未公开的 `v9` 四条分轨。

---

## 十四、下午的修补与 1080 成片

*12-30 14:13 至傍晚*

下午 Neon 又完整看了两遍成片。第一遍之后，在花园停顿处多留了两拍，15:13 出了 121.33 秒的新版；第二遍的结论是没有必须再改的地方。随后只换掉了两张卡片上的实拍短片和对应的现场声。

到了这一步，小改动不再整片重渲，而是只重编受影响的关键帧窗口，与未改动段无损拼合后逐帧复查（具体做法见 [08-assembly-qa-patching.md](08-assembly-qa-patching.md)，这次临时换卡的脚本未保存在本仓库中）。

傍晚 1080 成片合拢：1080×1920，60 帧，7,280 帧，121.33 秒，最后一个画面接回第一个。

![终版全片 24 格](../media/docs/film/last-version-sheet.jpg)

*终版全片 24 格*

<table>
  <tr>
    <td><img src="../media/docs/film/breakfast-light-four-stages.jpg" alt="早餐桌的四个阶段" width="100%"></td>
    <td><img src="../media/docs/film/rain-three-stages.jpg" alt="雨的三版" width="100%"></td>
  </tr>
  <tr>
    <td align="center">早餐桌的四个阶段</td>
    <td align="center">雨的三版</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/film/dice-light-draft-and-last.jpg" alt="同一帧：第一次小样与终版" width="100%"></td>
    <td><img src="../media/docs/film/evening-plane-three-stages.jpg" alt="黄昏的飞机：三版画面" width="100%"></td>
  </tr>
  <tr>
    <td align="center">同一帧：第一次小样与终版</td>
    <td align="center">黄昏的飞机：三版画面</td>
  </tr>
</table>

<table>
  <tr>
    <td><img src="../media/docs/film/island-upright-three-stages.jpg" alt="竖屏俯瞰的三版" width="100%"></td>
    <td><img src="../media/docs/pairs/board-four-stages.jpg" alt="棋盘的四个阶段" width="100%"></td>
  </tr>
  <tr>
    <td align="center">竖屏俯瞰的三版</td>
    <td align="center">棋盘的四个阶段（© OpenStreetMap contributors, ODbL）</td>
  </tr>
</table>

---

## 十五、最后一夜：局部修补、声音与 4K HDR

*12-30 晚至 12-31 清晨*

1080 成片合拢后，作者又记下五处想改的地方：小黄鸭上方的镜头水珠、能量胶、花园小路与北侧道路尽头、落水前的水面，以及片尾餐桌。

能量胶原本是一团盖满画面的蓝紫浓胶，按作者要求改成透明凝胶：保留气泡与背景弯折，但看得清后面的城市和天空（`pipeline/compose/gel_clear/`）。北侧停在草坪边的断头路补成了回转环岛和六丛灌木，同时锁住白色虚线原本的起点节奏。片尾盒盖合回时，桌上的早餐换成吃完后的空盘、面包屑与咖啡渍，新模型只放进最后 62 帧。

五处修改都没有重编整片，只重编五个关键帧窗口，其余视频数据包与整条音轨直接复制拼回（`pipeline/compose/patch/`）。独立复查又抓出两处各几帧的小错——水珠返色和能量胶袋口单帧跳变——按同一方法修完。

![能量胶：旧版与透明新版](../media/docs/film/gel-clear-before-after.jpg)

*能量胶：旧版与透明新版*

声音请未参与制作声音的独立代理听完当时成片，按带对比片段与测量值的报告修了八处：遮住跑鞋与背包落地的军鼓、第二下钟声两处窄切、盖住尾音的瀑布、小扬声器低频、大骰子、换用更柔和弦乐的相册旋律、再现旋律后的雨声，以及一段重复出现的杂音人声。这一版是 `v10`，改动窗口之外与 `v9` 逐样本一致；随后又把相册旋律再调离一点均匀机械感，定为终版 `v10b`，响度 −14.2 LUFS、真峰值 −1.8 dBTP。`v10` 与 `v10b` 的脚本已放进仓库，依赖未公开的 `v9` 四条分轨，`v9` 的脚本本身未保留。

同一夜，两台租用的 RTX 5090 把全片场景重渲为 2160×3840 线性 16 位 EXR，合成为 BT.2020 HLG 的 4K HDR（`pipeline/blender/hdr.py`、`pipeline/compose/hdr/`）。没有叠加物的地方直接用新渲的 4K 底片，有卡片、文字或剪纸处才回退取 1080 成片，照片用原尺寸文件。中途靠看图和纯色块测量修掉了三处问题：原始帧缺色彩标签导致全片偏绿、车站顶灯五盏只亮三盏、初版太阳提亮在云和塔边描出亮边。其中远端需要一张实拍照片的天空颜色，只在作者电脑上缩成 728×546 模糊色表上传，没有照片、视频或录音离开本机。

<table>
  <tr>
    <td><img src="../media/docs/film/table-eaten-before-after.jpg" alt="片尾餐桌：修改前后" width="100%"></td>
    <td><img src="../media/docs/film/1080-and-4k-detail.jpg" alt="1080 与 4K 细节对照" width="100%"></td>
  </tr>
  <tr>
    <td align="center">片尾餐桌：修改前后</td>
    <td align="center">1080 与 4K 细节对照</td>
  </tr>
</table>

凌晨四点到五点半做了最后一轮外部对照：把 7,280 帧 4K 与 1080 成片逐帧并排，只问哪一帧 4K 跳了而 1080 没跳。管线自带的帧数、色彩标签与全片解码检查全绿，但外部对照还是找出了 1/30 秒坏帧盖字、大片白云和片尾白场比成片更亮产生的切换台阶、能量胶袋口闪烁、三处漏掉的小剪纸等接缝问题。所有问题只重编受影响段落拼回，没有重渲三维。

天亮前交付完毕：1080×1920（60 fps、121.33 秒、7,280 帧），以及 2160×3840 HDR（HLG、BT.2020）10-bit 4:2:2 母版与 10-bit 4:2:0 HEVC 手机版。

---

## 延伸阅读

- [流程、克制与多代理协作](01-workflow.md) · [工具链与运行环境](02-tools.md) · [程序化建模与模型导出](03-modeling.md)
- [光影、水体与物理模拟](04-light-water-sim.md) · [机位、长镜头与事件卡合成](05-staging-long-takes-cards.md) · [声音设计](06-sound.md)
- [云端单卡渲染与排队](07-cloud-render.md) · [装配、质检与局部修补](08-assembly-qa-patching.md) · [踩坑与返工复盘](09-postmortem.md)
- [三维模型库（87 件）](../models/README.md) · [提示词与工作流（20 份）](../prompts/README.md) · [管线代码说明](../pipeline/README.md) · [署名与第三方素材](../CREDITS.md)
