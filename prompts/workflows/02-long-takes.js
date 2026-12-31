// 用途：把 85 个短分镜并行重构为 8 组共享世界与 joints.py 交接的长镜头，先交事件卡套件（fx/event.py）再全员接入，并保证真人素材永不离开本机。
// 产出：8 组代理并行建起整片长镜头骨架与事件卡 AOV 本机合成管线；同时暴露了“切换时漏接旧特效模块”和“三枚棋子挤在同一画面”两个问题，随后通过单棋子回合改造与防丢活审计补齐。
// 下次改进：重构镜头架构时，必须附带一份“既有特效必接清单”，并在合拢后自动做静态调用扫描，防止按旧镜号注册的模块静默失效。

export const meta = {
  name: 'long-takes',
  description: 'Turn 85 short shots into eight joined long takes in which real footage plays on event cards that jump out of the board',
  phases: [{ title: 'Build', detail: 'one artist per long take, in one shared world' }],
}

const P = process.env.SINGAPOLY_ROOT || '{project}'

const COMMON = `You are one of a group of artists building a vertical 1080×1920 miniature-Singapore travel film in Blender Cycles. Review of the first full cut showed that too many short cuts broke flow, and full-screen live clips felt disconnected. The film is now rebuilt as continuous long takes where real footage plays only on event cards jumping out of the board when a piece lands.

READ FIRST:
1. ${P}/design/shots/长镜头.md — the binding long-take storyboard, two laws, beat map, and cross-take joins.
2. ${P}/design/shots/swarm.md — remote GPU queue rules, concurrency manners, and quality bar.
3. ${P}/design/克制.md — restraint (overrides everything).
4. ${P}/blender/film.py, blender/fx/event.py, blender/shots/joints.py, blender/shots/README.md, blender/layout.py.
5. The legacy shot files your take replaces (${P}/blender/shots/{changi,coast,bay,mrt,towel}.py): import and reuse proven sets, acting, simulations, and effects (fx.impact, fx.gel, fx.stadium, fx.night, fx.rain, fx.jewel, fx.jet, fx.sea, etc.). Do not rebuild what already works.

HOW TO WRITE A TAKE:
- Create your own file ${P}/blender/shots/take_<name>.py with header:
  @shot(201, beats=N, light='day', name='C', sky=[(0, 'morning'), (20, 'day')])
  (film.py locates takes by the literal name='...' tag; sky= enables the 360° world sky in fx/panorama.py).
- Edit only your own files and the joins you own in blender/shots/joints.py. Keep shared kit files owned by the kit artist; register your clips in design/shots/cards.json with small atomic edits.
- **Camera first**: one C2-smooth path through the whole take (position, target, lens). Write a quick check printing per-frame translation speed and angular velocity to verify zero corners, zero intersections with buildings/trees/cards, and never dipping below water. Move briskly between stops; nearly settle in front of cards so the real moment stays legible (~78–88% frame width for ≥3 beats, pieces standing low in front, city softly out of focus behind).
- **Acting**: faceless pieces arrive, look up, and react cleanly — no text, no symbols, no intersections.
- **Vertical framing**: key action inside 12–82% height; generous sky is welcome. Clear only loose filler trees or small houses via S.clear when strictly needed.

TESTING & PRIVACY BOUNDARY:
- Render exclusively on the remote GPU via ${P}/blender/{render_cmd} (never locally): stills on key beats and strips for motion, at most two concurrent calls per artist.
- **Never upload personal photos or footage to the remote GPU.** Local compositing of card footage runs exclusively on the workstation via compose/events.py.
- Deliver a rough full-length take first so neighbours can verify joins early, then refine twice inspecting every second frame at full size. Verify exact frame continuity across every owned join.

REPORT (structured JSON for the director):
Take names and beat counts; beat-by-beat summary (≤15 lines); every card (clip placeholder, open/close beats); 60 fps film-frame sound hits (beat × 28); join agreement status; build and per-frame render times; remaining weaknesses; proof paths.

YOUR TAKE
`

const OUT = {
  type: 'object',
  required: ['takes', 'story', 'cards', 'hits', 'joins', 'weak', 'files'],
  properties: {
    takes: {
      type: 'array',
      items: {
        type: 'object',
        required: ['name', 'beats'],
        properties: {
          name: { type: 'string' },
          start_beat: { type: 'number' },
          beats: { type: 'number' },
          seconds_per_frame: { type: 'number' },
          build_seconds: { type: 'number' },
        },
      },
    },
    story: { type: 'string' },
    cards: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          clip: { type: 'string' },
          open_from_beat: { type: 'number' },
          open_to_beat: { type: 'number' },
        },
      },
    },
    hits: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          film_frame: { type: 'number' },
          what: { type: 'string' },
        },
      },
    },
    joins: { type: 'string' },
    weak: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
  },
}

const TAKES = [
  {
    k: 'kit+C',
    p: `Two jobs in order:
(1) THE EVENT CARD KIT (every other artist waits for it): upgrade fx/event.py while keeping its interface (Card, swap, pose, view, Pop).
- Physical motion: piece lands, tile depresses slightly and glows; the card launches from the tile, spins, scales with subtle overshoot, stands heavy like coated card stock with rounded corners, fine gold edging, and approved card-back artwork (no text), breathes slightly while held, then closes cleanly back into the board. Pop: smaller card folding up from the outer tile edge like a pop-up book.
- Single-pass local compositing architecture: via Light Path, the picture window shows black + coat specular to camera rays while emitting the clip's linear mean colour to all other rays (so nearby pieces receive real colour bounce); a colour AOV ('cards', up to three overlapping cards via R/G/B) captures coverage with full motion blur, depth of field, and foreground occlusion. Export <take>-matte (visually lossless) and <take>-cards.json (≥4 sub-frame screen-space corner quads per frame). On the workstation, compose/events.py warps each real clip by homography, averages sub-frames for motion blur, matches lens blur from the matte, and adds display-space light beneath the 3D reflections. Verify crispness on standing cards.
- Signal readiness by writing ${P}/blender/fx/event.READY (usage + changes), then deliver a local composited proof clip ({proof_clip_dir}/card-pop.mp4).
(2) Take C (beats 40–74, 34 beats, take_c.py, name='C', owns join C_D): coast run, cable-car card ({cablecar_clip}) with toy gondolas behind, Sentosa beach cards ({sentosa_clips}), and peacock encounter (integrate models/peacock.py if ready, else leave room). Morning transitions to day.`,
  },
  {
    k: 'open',
    p: `Takes A1 (beats 0–9), A2 (9–27), and J (closing echo, coordinated via joints.py). File take_open.py.
- A1: yellow table with SINGAPOLY box and breakfast beside it (fx/food.py, models/kayatoast.py — plates partly cropped at frame edge so the box stays hero). Lid lifts; camera dives smoothly over the box rim into the water inside.
- A2: seamless join on the drifting duck (fx/sea.py cached fluid). After calm drift beats, island erupts underneath with the camera already aligned along the island's length so it rises upright in vertical framing, then ONE continuous eased climb-and-rotate settles into overhead north-up framing with the 3D title (fx/title.py) and duck drop into the letter O. Preserve local lens-splash timing (compose/wet.py). Tip into soft cloud at the end.
- J: final take looping back to frame 0 of A1.`,
  },
  {
    k: 'changi',
    p: `Takes A3 (beats 27–40) and I (184–200), file take_changi.py, owning join A3_C.
- A3: emerge from white cloud down to Changi Airport & Jewel in morning light. Two real photo cards ({shoe_intro_card}, {backpack_intro_card}): the 3D shoe swells out of its photo and hops to the tile; the backpack emerges from its card; the third piece lands beside them; a red die tumbles to rest showing 5.
- I: evening dusk at Jewel (models/jewel_inside.py indoor waterfall), backing out through the glass dome to the pieces at dusk, closing cards ({closing_cards}, carefully framed), farewell aircraft, and handoff into cloud/ending.`,
  },
  {
    k: 'race',
    p: `Take F (beats 108–157, 49 beats = 686 frames, take_race.py, name='F'): the centerpiece of the film.
- Avoid repeating the city-darkening/tile-lighting sequence twice: start with the island already dark and run the ring light-up wave ONCE as the camera descends to the shoe.
- The lap: shoe runs along the board ring in 26 beats on the beat grid while the camera tracks continuously without cutting (low, leading, flanking, rising over the bay). Every couple of beats a pop-up race card (event.Pop, 45–60% frame width) rises in sequence matching the shifting sky from night -> dawn -> morning -> day while city lamps fade via kit.set_night.
- Stadium finish: break the ribbon through confetti and crowd; real finish clip plays on the stadium big screen (screen-style Card without card border). Hold the post-race clip ({finish_selfie_clip}) uncut at native speed to preserve its field audio, and exit behind a passing metro train across join F_G.`,
  },
  {
    k: 'gel',
    p: `Take E (beats 94–108, 14 beats, take_gel.py, name='E'): joins D at the wet housing-block road in clearing late golden sun.
- Red die tumbles between the pieces; camera drops into a tight close-up of the die, pauses one breath, and rises as the others turn to the shoe.
- A house-sized energy-gel pouch lands beside the shoe with ground impact; camera climbs to the top as it tears open and blue gel swells smoothly across the lens into solid gel-blue for join E_F. Keep the city softly defocused behind rather than cutting to a flat backdrop; preserve existing pouch label design with no extra text.`,
  },
  {
    k: 'mrt',
    p: `Take G (beats 157–171, 14 beats, take_mrt.py, name='G'): matches passing train velocity across join F_G, slows onto the MRT platform, and ends in black.
- One lateral tracking shot along the platform. Real signage photos ({mrt_poster_clips}) appear as lit platform posters (screen/poster Card style, composited locally). Doors close, train departs, and platform lights switch off one by one. Nobody blocks a door.`,
  },
  {
    k: 'city',
    p: `Take D (beats 74–94, 20 beats, take_city.py, name='D'), follows C_D and owns D_E.
- Chinatown at warm afternoon/lantern light: durian hops into its stall card ({durian_stall_clip}), turns proudly inside the picture, and hops back out.
- Botanic Gardens: a flat 2D photo cut-out crosses the board; the pieces wait; pass the water monitor model (models/monitor.py) at the pond with no card.
- Housing blocks: tropical rain builds (fx/wet.py, matching wet level across join D_E), balcony rain card ({balcony_rain_clip}) with the backpack standing in the rain.`,
  },
  {
    k: 'bay',
    p: `Take H (beats 171–184, 13 beats, take_bay.py, name='H'): light opens out of G's dark tunnel into bright high-summer Marina Bay.
- Continuous arc past the spouting Merlion (fx/jet.py, fx/shore.py), Marina Bay towers, and into the white petals of the ArtScience Museum, descending into the central water opening for join H/I. Keep water reflections and sky crisp — this is the film's bright postcard passage.`,
  },
]

phase('Build')
const done = await parallel(
  TAKES.map(t => () => agent(COMMON + t.p, { label: t.k, phase: 'Build', schema: OUT })),
)
return done.map((r, i) => ({ k: TAKES[i].k, r }))
