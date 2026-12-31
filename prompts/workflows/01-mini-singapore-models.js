// 用途：用 Model → Critique → Fix 三阶段并行工作流分块建全城地标，并以结构化 JSON 验收自动触发返工。
// 产出：一次跑通乌节路、金融区/组屋/体育场、植物与双花园、圣淘沙/港口/船只、机场/地铁/桌游盒共 5 组 17 个模型模块，按 must/should/nit 自动筛出需返工项。
// 下次改进：验收阶段除了单模型棚拍图，应同步把“与三枚核心棋子同框比质感”设为必查项，防止单看合格、合城脱节。

export const meta = {
  name: 'mini-singapore-models',
  description: 'Model the remaining landmarks of the miniature Singapore in Blender, critique each against photos, then fix',
  phases: [{ title: 'Model' }, { title: 'Critique' }, { title: 'Fix' }],
}

const B = process.env.SINGAPOLY_BLENDER || '{blender}'

const COMMON = `先完整读标准 ${B}/建模任务.md，再看 ${B}/kit.py、样板 ${B}/models/artscience.py 和 ${B}/out/artscience-sheet.jpg（打开图片真实核看）。质量不能低于样板。
用 cd ${B} && ./go models/<id>.py quick 出图；渲染和进程会自动排队，每条命令控制在约一分钟内。参考照片在 ${B}/refs/web/<类>/ 与 {reference_photos}；缺角度时自行收集公开照片存到 ${B}/refs/work/<id>/，检索请求不带任何个人信息。多个模型时做完一个再做下一个。每个模型都要把渲染图和参考照片并排比对，至少完整改三轮。参考图中的真人与建模任务无关，忽略。`

const GROUPS = [
  {
    key: 'orchard',
    ids: ['ion', 'tangs', 'vehicles', 'orchard'],
    brief: `你负责乌节路。前一版地图中乌节路缺少辨识度，这组要让人一眼认出“乌节路”。
1. models/ion.py ION Orchard（约 1.9 × 1.4，裙楼高 .9，塔楼高 2.6）。识别点：入口处像流动布料一样的双曲面玻璃与金属网格大顶棚，由树状柱撑起并向广场倾泻；多媒体大屏幕幕墙（夜里会亮，做成抽象彩色光面）；圆润的裙楼；背后一根修长、椭圆平面、带弧顶的住宅塔。
2. models/tangs.py 诗家董与万豪（约 1.1 × 1.0 × 2.0）。识别点：绿色琉璃瓦的中式大屋顶裙楼、红柱；上面立着八角形的塔楼，塔顶又是一个绿色中式攒尖顶。
3. models/vehicles.py：双层巴士（亮绿色涂装，长 .55）、出租车（蓝色和黄色）、两三种小汽车、摩托；每种一个函数，返回一个可复用的合并网格。车窗、车灯、轮毂、后视镜都要有，不写线路号。
4. models/orchard.py 一段乌节路街景（约 3.6 × 1.3）：双向车道、斑马线、行人道花砖、黑白路缘、路灯、公交站、横跨路面的十二月圣诞灯饰拱（夜里亮起来要漂亮）；放上几辆车。只放路，不放 ION 和诗家董。
参考：refs/web/{orchard,tangs,xmas,bus}。`,
  },
  {
    key: 'city',
    ids: ['cbd', 'hdb', 'stadium'],
    brief: `你负责金融区、组屋和国家体育场。
1. models/cbd.py 莱佛士坊天际线（一组五六栋，占地约 2.6 × 2.0，最高 3.4）。每栋必须是真实存在、认得出的楼：华侨银行中心（两根半圆筒夹三段悬挑办公块）、大华银行大厦（两座错动 45° 的八角方塔，层层收分）、莱佛士坊一号（两片三角形棱柱拼成的斜顶尖塔）、凯德涌（CapitaSpring，竖向铝条拨开露出中段和顶部的空中花园绿洲）、新加坡置地大厦或 Ocean Financial Centre。立面用细密的竖线条和分层玻璃，不要用同一种方格子套所有楼。
2. models/hdb.py 组屋（两栋：一栋照 {hdb_reference_photo} 的粉白相间高层；一栋典型的长板楼，走廊外露、彩虹色带）。约 1.6 × .5 × 1.7。识别点：外露走廊、窗外伸出的晾衣竹竿和衣服、底层架空层、楼梯间突出体量、屋顶水箱；楼号不写。
3. models/stadium.py 国家体育场（直径约 3.0，高 1.05）。这是全片马拉松终点，镜头会飞进去。识别点：巨大的低平白色穹顶，中间开口、可移动屋顶半透明；拱肋朝开口汇聚；外圈百叶裙边；里面红白相间的看台座椅（真实阶梯和座椅排，从开口可见）、绿色草皮、蓝色跑道、一道红色终点拱门（无字）。屋顶做成单独物体，名字以 roof 开头，方便动画里打开。
参考：refs/web/{cbd,capitaspring,hdb,stadium} 与 {city_reference_photos}。`,
  },
  {
    key: 'nature',
    ids: ['plants', 'gardens', 'botanic'],
    brief: `你负责全岛植物和两个花园。植物会成百上千地用在整座岛上，是精致还是廉价的分水岭，先把它做好。
1. models/plants.py：每种一个函数，返回合并好的单个网格，原点在根部。雨树（伞形大冠，枝干分叉可见，树冠由许多叶团构成，边缘有碎叶，高约 .75，三个变体）、椰子树（弯树干带环纹、羽状叶真有小叶、椰果，高约 .85，三个变体）、旅人蕉或扇叶棕榈、大王椰、灌木三种、三角梅花丛（玫红）、鸡蛋花、绿篱、草丛。叶子必须是真的小叶片几何（实例或合并），不能是带噪波的光滑球；每棵控制在 1.5 万面以内以便大量复制。颜色有深浅层次，不要荧光绿。
2. models/gardens.py 滨海湾花园（约 3.4 × 2.2）。识别点：超级树四五棵，高矮不同（.9 到 1.8），树干外包植物墙和紫红色钢条，树冠是向上张开的细钢枝漏斗；最高两三棵之间有弧形空中走道；旁边两座贝壳形玻璃温室（花穹低而宽，云雾林高而尖），外露白色拱肋，玻璃真透明能看见内部植物，云雾林内有一座带瀑布的小山。
3. models/botanic.py 植物园（约 2.0 × 1.6）：白色八角音乐亭立在草坡上、天鹅湖和湖心小岛、棕榈谷、兰花丛、小路和长椅；留出一条干净的小路。
参考：refs/web/{gardens,raintree} 与 {botanic_reference_photo}。`,
  },
  {
    key: 'sentosa',
    ids: ['cablecar', 'sentosa', 'boats', 'port'],
    brief: `你负责南边的海：圣淘沙和港口。片里缆车会从模型开出并衔接实拍，因此缆车要最精致。
1. models/cablecar.py：缆车舱（圆润胶囊舱，大玻璃窗真透明，内有座椅、吊臂和抱索器，长约 .42，两种颜色）、支架塔（高约 1.7，带滑轮组）、站台建筑。每样一个函数；舱体原点在吊点上，方便沿缆绳运动。
2. models/sentosa.py 圣淘沙小岛（约 3.6 × 2.0，不含海面）：沙滩、木吊桥（巴拉湾海滩）、小岛上两座茅草顶瞭望塔、泳池和酒吧凉亭（参考 {sentosa_reference_photos}）、遮阳伞和躺椅、滑车道弯道和小滑车。沙滩边缘自然过渡、有柔和起伏。
3. models/boats.py：新加坡河传统木船 bumboat（红绿船身、船头画眼、挂红灯笼、木棚）、集装箱船（船头球鼻、整齐集装箱、白色驾驶楼、烟囱）、帆船、港口拖船。船身必须是正确放样的船型，有舷弧和舭部曲线，不能是方盒子。
4. models/port.py 港口岸桥吊车两台加一片堆场（约 1.8 × 1.2 × 1.5）。
参考：refs/web/{cablecar,bumboat,port} 与 {sentosa_reference_photos}。`,
  },
  {
    key: 'airport',
    ids: ['airport', 'mrt', 'gamebox'],
    brief: `你负责机场、地铁和桌游盒子。
1. models/airport.py 樟宜机场（约 3.0 × 2.0）。识别点：控制塔（细高塔身、顶上像花托张开的圆形塔台，高约 1.7）；星耀樟宜（环形三角网格玻璃穹顶，顶部内凹成漏斗，雨漩涡瀑布从中落下，内部层层梯田森林，玻璃真透明，直径约 1.7）；一段跑道和一架圆润的 Q 版客机（机身干净无任何航司标志，长约 1.5，单独函数）。
2. models/mrt.py 地铁站台（约 2.6 × 1.4 × 1.0，剖面展示盒式结构）。要做：一节圆润的新加坡地铁车厢（白底红黑腰线，车门滑开，门扇为单独物体且以 door 开头，车窗可见座椅扶手）、玻璃屏蔽门、站台盲道砖、长椅、闸机、空白发光导向牌。
3. models/gamebox.py 桌游盒子：盒底（内尺寸 28 × 17，高 1.6，壁厚 .35，外包布纹纸，内衬浅色绒面）和盒盖（单独物体，同尺寸，顶面做新加坡天际线浅浮雕与烫金线条，不写字）。棱角圆润，纸边与包角清晰，经得起掀盖特写。
参考：refs/web/{jewel,mrt} 及公开站台照片。`,
  },
]

const REPORT = {
  type: 'object',
  required: ['models'],
  properties: {
    models: {
      type: 'array',
      items: {
        type: 'object',
        required: ['id', 'sheet', 'points', 'weakest'],
        properties: {
          id: { type: 'string' },
          sheet: { type: 'string' },
          faces: { type: 'number' },
          points: { type: 'array', items: { type: 'string' }, description: '识别点逐条：做到了没有，怎么做的' },
          api: { type: 'string', description: '可复用函数、单独物体名、动画用法' },
          weakest: { type: 'string' },
        },
      },
    },
  },
}

const CRIT = {
  type: 'object',
  required: ['models'],
  properties: {
    models: {
      type: 'array',
      items: {
        type: 'object',
        required: ['id', 'pass', 'recognisable', 'issues'],
        properties: {
          id: { type: 'string' },
          pass: { type: 'boolean' },
          recognisable: { type: 'string', description: '不看名字，第一眼像什么' },
          issues: {
            type: 'array',
            items: {
              type: 'object',
              required: ['what', 'where', 'fix', 'severity'],
              properties: {
                what: { type: 'string' },
                where: { type: 'string' },
                fix: { type: 'string' },
                severity: { type: 'string', enum: ['must', 'should', 'nit'] },
              },
            },
          },
        },
      },
    },
  },
}

const res = await pipeline(
  GROUPS,
  g =>
    agent(`${COMMON}\n\n${g.brief}\n\n最后按结构返回每个模型的结果。`, {
      label: `model:${g.key}`,
      phase: 'Model',
      schema: REPORT,
    }),
  (r, g) =>
    agent(
      `你负责严格验收一组新模型：${g.ids.join('、')}。你对精度要求极高，已多次退回粗糙、像廉价玩具或形体失真的模型。
先读标准 ${B}/建模任务.md。然后对每个模型：原尺寸查看 ${B}/out/<id>-sheet.jpg 和单张 ${B}/out/<id>-*.png，再对照参考照片逐项比对。需要额外角度时在 ${B}/out/tmp-${g.key}/ 下用临时脚本出图，不要修改模型文件。
必查项：第一眼能否认出；比例和轮廓偏差；识别点遗漏；折线、破面、穿插、漂浮、黑斑、z-fighting；材质是否雷同；大面积颜色是否过艳；细节是否只有一层；夜景是否能亮。只报真实看见的问题，写清位置和改法。没有 must 级问题才算 pass。
这组要求原文：${g.brief}
建模汇报（不要轻信，以实际渲染图为准）：${JSON.stringify(r)}`,
      { label: `critic:${g.key}`, phase: 'Critique', schema: CRIT },
    ).then(c => ({ r, c })),
  (x, g) => {
    const bad = x && x.c ? x.c.models.filter(m => m.issues.some(i => i.severity !== 'nit')) : []
    if (!bad.length) return { key: g.key, built: x && x.r, critique: x && x.c, fixed: null }
    return agent(
      `${COMMON}\n\n下面这组模型已有初版（文件在 ${B}/models/），验收未过。逐条修完 must 和 should，重新出全套图，自己打开确认问题已消除且未破坏其他部分。\n要求原文：${g.brief}\n\n验收意见：${JSON.stringify(bad)}\n\n最后按结构返回每个改过的模型，points 里逐条写清问题如何解决，未解决的如实说明。`,
      { label: `fix:${g.key}`, phase: 'Fix', schema: REPORT },
    ).then(f => ({ key: g.key, built: x.r, critique: x.c, fixed: f }))
  },
)

return res
