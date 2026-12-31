# 提示词与多代理工作流总览

本目录收录 **20 份提示词与编排脚本**（18 份单代理任务书 + 2 份多代理工作流），由实际使用过的任务书整理而成：保留要求、顺序和数字，删去私人内容，文字作过压缩和改写，不是逐字原文。原文语种保持不变（中文或英文），本机路径、临时目录、远端主机与个人素材文件名均替换为 `{project}`、`{blender}`、`{render_cmd}`、`{reference_photos}` 等占位符。

每份文件顶部都有三行中文说明：**用途**、**实际产出**（仅写代码与制作记录中可验证的结果）与**下次改进**。没有虚构或补写未实际使用过的提示词。

## 一、单代理任务书（`briefs/`，18 份）

| 编号与文件 | 分类 | 原语种 | 看点 |
|---|---|---|---|
| [01-landmark-merlion.md](briefs/01-landmark-merlion.md) | 地标 | 中文 | 两版被否后，用六条解剖级识别点 + 多角度实拍对照拉高鱼尾狮精度 |
| [02-landmark-ordinary-buildings.md](briefs/02-landmark-ordinary-buildings.md) | 地标 / 普通建筑 | 英文 | 把“白盒配平黄条”的背景楼重做成带浅室内与差异化暖光的真实街区楼，带显存与帧时硬预算 |
| [03-animal-peacock.md](briefs/03-animal-peacock.md) | 动物 | 英文 | 否决卡通与金属方案后，用“与三枚棋子并排同框”确立“同一盒物件”标准 |
| [04-food-chicken-rice.md](briefs/04-food-chicken-rice.md) | 美食 | 英文 | 从诊断“米粒像绒毯”到刚体落碗、逐粒透光与油光重做鸡油饭 |
| [05-food-kaya-toast.md](briefs/05-food-kaya-toast.md) | 美食 | 英文 | 按成片俯拍仅 300 px 宽的真实机位重排叠放，示范按成片机位验收而非棚拍图 |
| [06-prop-shoe-and-backpack.md](briefs/06-prop-shoe-and-backpack.md) | 核心小物件 | 中文 | 确立无脸物件棋子制作顺序：先照实物建准再卡通化、共用底座与动作库 |
| [07-prop-rubber-duck.md](briefs/07-prop-rubber-duck.md) | 核心小物件 | 英文 | 开场小黄鸭重做：软胶透光、水珠折射，并锁死水线外形误差 ≤1.5% 兼容流体缓存 |
| [08-prop-red-die.md](briefs/08-prop-red-die.md) | 核心小物件 | 英文 | 红骰子重做：树脂次表面吸收、实钻凹点与三时段光效，防极简几何显廉价 |
| [09-sim-cloth-towel.md](briefs/09-sim-cloth-towel.md) | 布料模拟 | 英文 | 薄棉布料模拟：带刺物体碰撞体、多种披挂测试、带预跑逐帧烘焙与动态模糊 |
| [10-sim-water-sea-island.md](briefs/10-sim-water-sea-island.md) | 水体模拟 | 英文 | 要求先交半页技术方案再动手，拆解微缩尺度频谱海面、波浪耦合与 GPU FLIP 槽 |
| [11-sim-tropical-rain.md](briefs/11-sim-tropical-rain.md) | 天气 / 流体 | 英文 | 热带暴雨重做：三层景深、地面水花、材质变湿曲线，保持既有接口不变与 +2.5 s 帧时上限 |
| [12-light-breakfast-table.md](briefs/12-light-breakfast-table.md) | 光影 | 英文 | 早餐桌重打光：拆解“为什么发假”的四条物理根因，兼顾首尾循环帧光影一致 |
| [13-light-360-panorama-sky.md](briefs/13-light-360-panorama-sky.md) | 光影 / 天空 | 英文 | 为自由旋转长镜头构建 360° 世界空间环绕云天与跨时段平滑过渡 |
| [14-shot-airplane-window.md](briefs/14-shot-airplane-window.md) | 长镜头 | 英文 | 穿玩具飞机舷窗见实拍云海：C2 曲线数值校验、AOV 遮罩实现人像/实拍不离本机 |
| [15-shot-coaster-ride.md](briefs/15-shot-coaster-ride.md) | 长镜头 | 英文 | 跨段水上过山车长镜头：最大侧倾角限制、四个清晰可读瞬间与跨段同速接力 |
| [16-sound-procedural-score.md](briefs/16-sound-procedural-score.md) | 声音 | 中文 | 零采样库纯代码配乐与拟音：桌游材质即乐器、静场纪律、原片实录强制复听与三轮验收 |
| [17-review-weak-asset-audit.md](briefs/17-review-weak-asset-audit.md) | 审片 / 挑刺 | 英文 | 全片逐段筛查低质量资产：列明已知排除项，按“屏幕占比 × 曝光时长 × 粗糙度”排序 |
| [18-copy-title-and-cover.md](briefs/18-copy-title-and-cover.md) | 文案与字标 | 英文 | 克制片名法（写二十删十九）+ 三维实体字标 + 200 px 缩略图验证 |

## 二、多代理编排脚本（`workflows/`，2 份）

| 文件 | 编排模式 | 说明 |
|---|---|---|
| [01-mini-singapore-models.js](workflows/01-mini-singapore-models.js) | `Model → Critique → Fix` 三阶段流水线 | 五组并行建模，独立验收代理按结构化 JSON 逐项打分，仅将含 `must`/`should` 问题的模型自动送入返工 |
| [02-long-takes.js](workflows/02-long-takes.js) | 共享世界并行构建 + 先交基础设施 | 八组代理并行将 85 个短镜重写为长镜头，约定先交付 `fx/event.py` 套件、以 `joints.py` 锁定跨段交接 |

## 三、写有效任务书的共性规律

复盘全片 108 份给 Astra 和 Neon 的任务书（工程记录共 109 份，其中 1 份属于后来的网页游戏），一次成型率高的版本几乎都满足以下五条；反过来，三五句笼统口令几乎必然返工：

1. **先把上下文和硬规矩写全**：点明必读代码、现有参考图、不能动的接口和禁止触碰的共享文件，让代理不用靠猜。
2. **先说哪里错了，再说要做成什么样**：像鸡油饭（“米粒像地毯”）和早餐桌（“橘黄发光假阴影、缺接触影”）那样，把物理病灶拆开说，模型才能对症下药。
3. **给出可量化的硬预算与接缝锁**：面数、显存、单帧额外耗时、轮廓允许偏差（如小黄鸭水线 ±1.5%、骰子 ±3%）、与邻段共用的交接坐标。
4. **规定验收场景而不是只看棚拍**：孔雀要和三枚棋子站一排，咖椰吐司要在俯拍 300 px 里认得出，暴雨要在 26 采样下连续播五帧不闪。
5. **明确交稿格式与自我挑刺**：要求自带对比图、耗时实测、帧号表，以及最后一条“你自己觉得最弱的地方在哪里”。
