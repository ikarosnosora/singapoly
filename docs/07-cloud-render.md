# 租用单卡云端渲染与队列调度

SINGAPOLY 的 1080 三维正式画面、480p 滚动小样、流体烘焙与模型贴图烘焙在一台租用的单卡 NVIDIA RTX 5090（32 GB 显存、87 GB 内存）上完成，最后一夜重渲 4K HDR 线性帧时又加租了第二台同规格单卡机器；作者本地的无风扇 Mac 只负责写脚本、看图、跑声音与合成个人素材。本文拆解租用单卡时踩到的最大性能瓶颈，[`pipeline/blender/lane`](../pipeline/blender/lane)、[`r`](../pipeline/blender/r)、[`takes-final`](../pipeline/blender/takes-final)、[`dailies.py`](../pipeline/blender/dailies.py) 与 [`finals-pull`](../pipeline/blender/finals-pull) 这套排队与隔离机制，以及两台机器跑 4K 时积累的租机经验。

> 说明：公开仓库里的 `r`、`finals-pull` 与 `lane` 已将主机地址、端口和目录改为环境变量，**尚未在新的远端机器上实测跑通**；下面所述原理与参数全部对应仓库中的实际脚本和制作期记录。

## 一、架构与隐私隔离

云端机器只负责算几何、光影、遮罩与缓存，个人照片与实拍视频严禁离开本机：

```mermaid
flowchart LR
  subgraph Local[本地 Mac]
    C[模型与镜头代码<br>cards.json 均色与裁切框]
    V[个人实拍视频与照片<br>永不上传]
    E[compose/events.py<br>本机贴卡与后期]
  end
  subgraph Cloud[租用 RTX 5090 节点]
    L[lane 排队器<br>9 槽 × 6 核 + 显存门限]
    F[film.py / takes-final<br>1080×1920 正式帧与遮罩]
    D[dailies.py / daily.py<br>闲时 480p 常驻小样]
  end
  C -->|./r 增量 rsync| L
  L --> F
  L -.->|有空闲显存时让路运行| D
  F -->|./finals-pull 拉回底片 + matte + cards.json| E
  V --> E
```

## 二、为什么瓶颈在 CPU 而不是 GPU

把场景搬上 RTX 5090 后，第一轮渲染速度远低于预期。排查后发现，显卡大部分时间都在等 CPU：

- **容器 CPU 限流**：宿主机向系统报告 128 个逻辑核，但容器实际配额只有 **13.6 核**。不加限制时，每个 Blender / Python 进程默认开满 128 条线程，只要两三个任务并发，线程切换与容器限流立刻把进程拖慢。
- **搭场景与每帧整理占大头**：每个镜头需要用 Python 实例化整座城、铺设近景草皮和树木、烘焙动作关键帧，且每一帧渲染前都要设两次帧号（一个进程的第一帧设三次，让依赖其他物体位置的动态模块拿到最新变换）。这些工作都在 CPU 上完成。

对应的加速手段直接写进了 [`pipeline/blender/lane`](../pipeline/blender/lane) 与 [`pipeline/blender/film.py`](../pipeline/blender/film.py)：

1. **绑核限线程**：`lane` 默认开 9 个槽位（`.lanes/n` 可改），用 `taskset -c $((i*6))-$((i*6+5))` 给每个槽位绑 6 个核，并设置 `OMP_NUM_THREADS=4`、`OPENBLAS_NUM_THREADS=4`、`OMP_WAIT_POLICY=PASSIVE`。
2. **多路并行、逐一启动**：多条镜头错开搭场景和渲染阶段，让 CPU 搭场景与 GPU 渲染重叠，填满显卡；但不能同时启动多个场景，否则会在显存监控还看不见时瞬间撑爆 32 GB。
3. **关闭 Light Tree 与缩减 AO 采样**：城里夜景有数千个小发光面，每帧重建 Light Tree 耗时明显；`film.py` 默认关闭 `use_light_tree`（需要时设 `TREE=1`），实测每帧准备省约 0.7 秒，夜景像素均差仅 0.3/255，肉眼看不出差异。同时在镜头建好后，把所有材质里的 `AMBIENT_OCCLUSION` 节点采样统一降为 `1`（在 26–40 次 Cycles 采样平均下足够，整体提速约三分之一），并开启 `use_persistent_data` 与贴图分辨率上限（成片 2048，小图 1024）。
4. **控制 Cycles 显存并发系数**：`lane` 默认设 `CYCLES_CONCURRENT_STATES_FACTOR=.25`，`dailies.py` 设 `.15`（制作期说明提到赶成片时曾从外部临时设为 `.5`，脚本内保留更稳妥的默认值）。

## 三、`lane` 与 `takes-final`：一张显卡上如何排队续画

### 1. `lane` 的三条调度规则

打开 [`pipeline/blender/lane`](../pipeline/blender/lane)，整套排队逻辑只有 18 行 Bash，核心靠 `flock` 与 `nvidia-smi`：

- **先到先得**：每个等待进程在 `.lanes/wait-<pid>` 落一个标记文件，只有等待最久的前两个活进程允许抢槽，避免后来的任务饿死先来的。
- **单点起步与预扣显存**：抢到槽位后必须先拿到全局启动锁 `.lanes/start`，再每隔 2 秒用 `room()` 估算真实可用显存——不仅读 `nvidia-smi` 的 `memory.free`，还扫描正在跑 `film/daily/fx/shots/models` 但尚未出现在 `nvidia-smi` 显存列表里的 Python 进程，**每个正在搭场景的进程预扣 4,300 MB**。只有净余显存大于 **5,000 MB** 才放行，并延迟 1.5 秒再交出启动锁。
- **正式片优先于备用件**：给非成片任务传 `LOW=1` 时，它会等 `.lanes/wait-*` 全空再跑；脚本内明确拦截了 13 条成片长镜头（`A1..A3`、`C..J`、`P`、`88-towel`）与 `take_city.py hen`，无论调用方怎么设 `LOW`，它们都按正常高优先级进队。

### 2. 多进程分画与防崩续画

在 [`pipeline/blender/film.py`](../pipeline/blender/film.py) 的 `final` 模式下，因为镜头的 `at(t)` 是无状态纯函数，任意一帧都可以独立渲染，多个进程可以直接合画同一条长镜头：

- 每个进程通过 `claim(f'.c{num(f):04d}')`（`O_CREAT | O_EXCL` 原子创建并写入 PID）抢帧；若发现旧锁对应的 `/proc/<pid>` 已不存在，则判定为死进程遗留并接管。
- 每画完 5 帧释放一次 GPU 锁，临时文件先落盘再原子 `os.replace` 为 `f0100.png`（编号 `frame + 100`，带前后各 4 帧手柄）。
- 全部帧画完后，只有一个进程拿到 `.encode` 锁，负责跑 `layers.py` 并调用 FFmpeg 封装 `assets/v2/3d/<n>.mp4`（以及带卡片时的 `-matte.mp4` 和 `-cards.json`）。

正式批量出片通过 [`pipeline/blender/takes-final`](../pipeline/blender/takes-final) 启动，失败（如瞬时显存不足）后自动休眠 20 秒重来，最多重试 **8 次**，每次跳过已落盘的帧继续画，并把耗时与结果写入 `out/film/finals.log`：

```bash
cd pipeline/blender
./takes-final 2 A2 C        # 同时跑两条长镜头；写同一条两次（如 ./takes-final 2 H H）可双进程合画
```

## 四、常驻 480p 小样（`dailies.py`）与各档看样速度

为了让作者随时能看到最新进展、又不浪费显卡空档，云端常驻 [`pipeline/blender/dailies.py`](../pipeline/blender/dailies.py)（停止方式为新建 `out/daily/halt`）：

```bash
cd pipeline/blender
nohup python dailies.py > out/daily.log 2>&1 &
```

它的挑选策略按内容 SHA-1 哈希排序：优先画从未画过的长镜头（按 `FIRST` 顺序）→ 其次是镜头自身脚本改过且停笔满 240 秒的 → 再次是公共文件（`film.py`、`fx/*.py`、`models/*.py`、`out/*.blend`）改过且距上次成功超过 5,400 秒的。有三个或以上任务在排队、空闲显存不足 5,200 MB，或在跑总数达到 8 个时让路；自己最多同时跑 3 个，两次启动间隔至少 14 秒。

[`pipeline/blender/daily.py`](../pipeline/blender/daily.py) 默认以 480×854、48 采样、隔一帧硬链接复用（`STEP=2`）快速出片，同时输出 480p 预览（`out/daily/view/<n>.mp4` 及全片串联 `view/all.mp4`）和放大到 1080×1920 的剪辑替身（`out/daily/cut/<n>.mp4`）。代码里还专门处理过一个实战踩出的坑：当共享显卡瞬时显存耗尽报错后，同一进程继续渲染会静默吐出全黑帧；`daily.py` 捕获内存异常后会删掉残帧、退避等待并用 `os.execv` 原地重启新进程接着画。

不同阶段的看样档位（参数来自 [`pipeline/blender/film.py`](../pipeline/blender/film.py) 与 [`daily.py`](../pipeline/blender/daily.py)）：

| 命令 | 分辨率 | 采样 / 引擎 | 用途 |
|---|---|---|---|
| `python film.py <n> look` | 360×640（少于 7 张时 540×960） | Eevee | 纯看动作与构图，不验收光色 |
| `python film.py <n> strip` | 360×640 | 12（macOS 默认切 Eevee） | 隔帧出接触表与小片，查节奏 |
| `python film.py <n> clip` | 宽 360（`WIDE` 可改） | 8（`SPP` 可改，Cycles） | 逐帧按成片光看动态 |
| `python film.py <n> test 0,1.5` | 两张以内 540×960，三张起 360×640 | 20（`SPP` 可改，Cycles） | 抽指定拍数静帧验光影 |
| `python daily.py <n>` | 480×854（隔帧复用） | 48（Cycles） | 滚动更新的 480p 小样与替身 |
| `python film.py <n> final` | 1080×1920 | 26（G、88-towel 为 40，静帧/透明 72） | 成片帧序列与编码 |

<table>
  <tr>
    <td><img src="../media/docs/process/frames-every-3d-shot-upright.jpg" alt="竖屏重排后的 24 格" width="100%"></td>
    <td><img src="../media/docs/film/dice-light-draft-and-last.jpg" alt="同一帧：第一次小样与终版" width="100%"></td>
  </tr>
  <tr>
    <td align="center">竖屏重排后的 24 格</td>
    <td align="center">同一帧：第一次小样与终版</td>
  </tr>
</table>

<p align="center">
  <img src="../media/docs/film/ride-first-take.jpg" alt="鱼尾狮到博物馆：初版" width="85%"><br>
  <em>鱼尾狮到博物馆：初版</em>
</p>

## 五、本机驱动云端与自动拉回（`r` 与 `finals-pull`）

本地通过环境变量配置远端连接，再运行 [`pipeline/blender/r`](../pipeline/blender/r) 和 [`pipeline/blender/finals-pull`](../pipeline/blender/finals-pull)：

```bash
export RENDER_HOST=user@machine
export RENDER_DIR=/path/to/pipeline
export RENDER_SSH="ssh -p 22"           # 端口或密钥参数写在这里，默认 ssh

cd pipeline/blender
./r A2 test 0,1.5                       # 同步代码 -> 云端排队出图 -> 拉回 out/film/A2/
./r A2 strip                            # 出整段动作小片
./r model hawker                        # 在云端跑 ./go models/hawker.py 并拉回看样图和 .blend
./r py fx/tape_bake.py                  # 在云端排队运行任意脚本
./finals-pull 60                        # 持续 60 分钟，每 40 秒拉回新完成的成片长镜头并做本机贴卡
```

若本机自带可用显卡，也可设 `RENDER_HOST=local ./finals-pull` 直接对本地 `assets/v2/3d/` 跑卡片合成。

两个实用的安全与容错细节：
- **隐私名单写死在 `rsync` 里**：`r` 只同步脚本、`fx/cards.json`（只含名称、裁切框和均色）、非隐私贴图与 `hdri/`，并用 `--exclude '/tex/hand/*'` 拦截真人手部照片；所有个人视频与照片始终留在本地。
- **按内容校验防半拉文件，防云机回收丢活**：`finals-pull` 不看时间戳，而是对拉回的 `.mp4`、`-matte.mp4` 与 `-cards.json` 计算 `cksum` 并用 `ffprobe` 校验可读后才触发 `compose/events.py`；一旦拉回未完整，下次轮询发现校验和变化会自动重跑。租用的云机一旦停机，几分钟内节点就可能被重新分配给他人，因此每条长镜头和重要烘焙缓存跑完都立即拉回本地，不在云端留孤本。

## 六、长镜头云端渲染前置依赖

并非所有长镜头都能在无缓存状态下直接开渲。整理后的代码里，各长镜头的前置条件如下（完整烘焙命令见 [`pipeline/README.md`](../pipeline/README.md) 第三节）：

| 长镜头 | 额外硬件或预烘焙缓存要求 | 说明 |
|---|---|---|
| `A1`、`G` | 无（只需 `build_model.py film` 生成模型库） | 已在本地无 GPU 环境测通场景搭建 |
| `A3`、`C`、`D`、`E`、`F`、`H`、`I`、`P` | NVIDIA 显卡 + `nvcc` | 360° 环绕积云天空由 `fx/cumulus.cu` 生成 12288 宽 EXR 缓存 |
| `A2`、`J`、`P` | 海面缓存（`sea6/openA`、`sea6/cityA`、`open-sea`） | 流体缓存未收录进仓库 |
| `C`、`F`、`H`、`I` | 鱼尾狮水柱缓存（`jet`、`merlion-h/v2`） | 渲染时按帧号读取，缓存未收录 |
| `H`、`I` | 室内瀑布缓存（`jewel`）与 `jewel-inside.blend` | 生成室内模型前须先有瀑布缓存 |
| `88-towel` | 布料缓存（`out/towel`） | 在 CPU 上用内嵌 C++ 求解器预烘焙，缓存未收录 |

![环绕天空：从夜到晨](../media/docs/film/sky-round-the-clock.jpg)

*环绕天空：从夜到晨*

## 七、4K 重渲两台机器的实测与租机教训

最后一夜为 4K HDR 版本把全片场景重渲为 2160×3840 线性 16 位浮点 EXR，动用了两台租用的 RTX 5090 机器，也暴露了并行出片与按小时租机时最容易花冤枉钱的几件事：

- **同一型号显卡，速度差出三倍**：状态正常的那台机器上，单卡并行跑三个渲染进程，速度约 **14 到 16 帧/分钟**；每个进程占 **6.5–9 GB** 显存，试开第五个时会因显存耗尽退出。另一台机器只有 **5 帧/分钟**——一方面有卡死的进程一直占着 **22 GB** 显存无法释放，另一方面系统虽显示 **120** 个处理器核，实际配额被限在 **12.75** 核。
- **网络盘卡死无法从机内自救**：网络盘在并发读取下挂起后，等待读盘的进程杀不掉，也绝不会归还占住的显存，整张卡因此半瘫。实用做法是把渲染读写全放在机器本地磁盘，边出图边往回拉，网络盘只当仓库存放，不直接顶着并发读写。
- **取完校验立刻关机**：租用机器按时长计费，最后一张图拉回本地并核对完，就立刻关机，不要等到整夜收工再一起停。
- **实拍天空只传脱敏色表**：远端机器有一处只需要一张照片里天空的颜色。在作者电脑上先把它缩成 **728 × 546** 并模糊处理成一张色表，只上传这张色表。全程没有任何照片、视频片段或录音传到租用的机器上。

---

相关文档：[工具链与运行环境](02-tools.md) · [光影、水体与物理模拟](04-light-water-sim.md) · [成片装配、质检与局部修补](08-assembly-qa-patching.md) · [管线代码说明](../pipeline/README.md)
