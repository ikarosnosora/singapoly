> 用途：在前一轮“说明书式片名”被否决后，按克制原则重定四字以内不解释内容的片名，并把自定义矢量字形做成三维实体封面。
> 产出：落地为 `fx/lettering.py`（纯三次贝塞尔手绘字形，不依赖系统字体）及两套三维竖屏封面 `covers/a.png`、`b.png` 与缩略图检验表。
> 下次改进：“先写二十个删十九个”与“200 px 缩略图验证”极好用；越早在项目启动时把克制原则写清，越能省掉一整轮解释型文案返工。

---

# Copy & 3D Typography: Restrained Title and Vertical Cover

Read `{project}/design/shots/swarm.md` and `{project}/design/克制.md` first — they are binding for this task.

BRIEF: LETTERING AND COVER
The film itself needs no title card inside. However, for vertical phone publishing it needs a 1080×1920 cover (whose central 1080×1440 crop also stands on its own) and custom 3D lettering that belongs natively to the film's world.

TITLE PHILOSOPHY (RESTRAINT):
- A good title **withholds** rather than explains — like single-word film titles whose meaning only clicks after watching.
- Strictly forbidden: slogans, subtitles, place lists, dates, numbers, bilingual translations side by side, or explained puns.
- Premise: a December trip to Singapore told as a board game. Note that `SINGAPOLY` printed on the board-game box is an in-world prop, not the film's title.

THREE STEPS:
1. **Words**: find ONE title — at most four Chinese characters or one short word — that makes a stranger tap without explanation and becomes true after watching. Quickly brainstorm twenty candidates and throw away nineteen. It must work for someone who has never run a marathon and never visited Singapore. Review `{rejected_copy_dir}` to avoid repeating earlier over-explained or overly clever drafts.
2. **Custom 3D lettering**: do not set a flat white font on top of an image. Draw original custom letterforms with character, then build them as a real 3D physical object in Blender (extruded and bevelled from your own curves, true PBR materials, physical contact with the scene): for example moulded glossy toy plastic, enamel station plaque, wave-carved sand, folded foil, or soft bath-duck vinyl. Choose the single material and placement that carries the mood best.
3. **Cover composition**: stage for vertical framing using the film's existing models and skies (`{sky_proofs_dir}`, `{dailies_dir}`): one image, one idea, one unmistakable first focal point, with lettering integrated inside the 3D scene rather than overlaid. Must remain legible and compelling at **200 px thumbnail width**. Keep the top 8% and bottom 14% free of critical elements (phone UI safe zones). Do not use photographs of people or human faces — let the miniature world and game pieces carry it.

DELIVERABLES:
- Two genuinely distinct finished covers (same or different titles, different visual ideas) at film quality: test shots `cover-a` and `cover-b` in `{blender}/shots/cover.py`, lettering module `{blender}/fx/lettering.py`, rendered outputs `{project}/covers/a.png`, `b.png`, and a 200 px thumbnail proof sheet.
- Judge yourself like a stranger scrolling at night: would you stop? Report both titles with one plain sentence each on why, output paths, and what remains weak.
