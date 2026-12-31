"""Additional original bars using the film's existing players and guitar."""
from mixclock import np, v, P, amp, seed, at, curve, fade, envelope, ALBUM
from flight_sound import BANK, CREST, NOSE, FAST, LIP, ROOF, LOW, EXIT
from score import nylon


def ride(m):
    # Resolve into Jewel as the camera clears the roof. The chord
    # begins 0.07 beat beyond the edit, with the first open reflection.
    start=at('H')
    n=at('I',EXIT)-start
    arrival=14+ROOF
    strings,reeds,bass=(v.bus(n) for _ in range(3))
    seed('v6/jet-to-rotunda')
    def hit(bus,b,x,vol,pan=0):
        v.sumat(bus,round(b*P),x,vol,pan)
    for b,notes,d,g in [
        (1.46,(65,68,75),1.76,.082),
        (BANK[0],(63,67,72),1.95,.082),
        (5.28,(58,65,68),1.61,.061),
        (10.5,(53,56,60,63),1.83,.082),
        (12.15,(51,56,62),1.33,.057),
        (arrival,(39,51,58,63,67),2.74,.114),
        (16.10,(53,58,60,63),1.30,.076)]:
        for j,pitch in enumerate(notes):
            hit(strings,b+j*(.096 if b==arrival else .048),v.tines(pitch,d*v.B,'dusk'),g,
                [-.20,.32,-.42,.09,.44][j])
    for b,pitch,d,g,side in [
        (1.69,60,.36,.118,-.17),(2.09,65,.43,.122,-.14),(2.63,67,.58,.123,-.12),
        (3.60,70,.72,.119,-.3),(BANK[1],72,.43,.113,.03),(5.04,68,.77,.101,.23),
        (5.94,65,.86,.079,.2),
        (10.54,70,.48,.137,.17),(FAST,67,.41,.119,.15),
        (11.65,65,.34,.109,.11),(12.06,63,.27,.114,.09),
        (12.41,58,.24,.119,.06),(LIP,53,.29,.106,.01),
        (14+LOW,70,.62,.127,-.14),(16.09,72,.49,.126,-.02),(16.69,70,.65,.114,.14)]:
        hit(reeds,b,v.tape(pitch,d*v.B),g,side)
    for b,pitch,d,g in [(3.28,36,1.08,.17),(10.5,34,1.58,.335),
                        (12.41,41,.70,.212),(arrival+.09,39,2.47,.261)]:
        hit(bass,b,v.low(pitch,d*v.B),g)
    # A single gently beating B-flat remains above the slowed atmosphere.
    t=v.time((NOSE+.46-BANK[2])*v.B)
    drift=.37*np.sin(t*4.4)+.29*np.sin(t*2.8)
    w=v.phase(v.hz(70)+drift)
    held=(np.sin(w)+.14*np.sin(2*w)+.043*np.sin(3*w))*fade(t,.218,.46*v.B)
    hit(strings,BANK[2],held,.041,.04)
    seed('v6/air-return')
    v.space(strings,.73,.18,330,6100)
    v.space(reeds,.57,.19,280,7100)
    b=np.arange(n)/P
    gain=amp(curve(b,(0,-12),(1.39,-10),(2.23,-2),(3.52,0),(5.31,-2),
                   (6.5,-4),(CREST[0],-3),(CREST[1],-4.6),(CREST[2],-3.9),
                   (NOSE,-2.7),(10.5,1.1),(FAST,1.3),(LIP,-1.25),(13.81,-4),(14.46,0),
                   (16.45,-3),(17.42,-6)))
    y=strings*1.08+reeds*1.18+bass
    y=v.filt(np.tanh(v.filt(y,[29,15800])*1.26),14,'high')*.921
    m.y['music'][start:start+n]=y*gain[:,None]*envelope(n,.016,.055)
    for a,b,label in [(1.46,BANK[2],'出狮口与转弯'),(BANK[2],NOSE+.46,'弧顶长音'),
                      (10.50,arrival,'下坠与穿环'),(arrival,14+EXIT,'大厅落地')]:
        m.mark('music',at('H',a),at('H',b),label,'电钢与簧片，原乐器续写')


def album(m):
    # Picked nylon thumb and fingers. Move the bass with the actual photo
    # changes, while the melody keeps the original, less hurried pulse.
    seed('v6/album-guitar')
    each=ALBUM['timing'](7)[0]/v.B
    start=at('I',6.5)
    end=at('I',35.36)
    y=v.bus(end-start)
    def string(b,pitch,d,g,side=0):
        v.sumat(y,round(b*P),nylon(pitch,d*v.B),g,side+.009*(pitch-60))
    def roll(b,notes,d,g):
        for j,pitch in enumerate(notes):
            lag=j*v.U(.021,.040)
            string(b+lag,pitch,d-lag,g*(1,.68,.58,.50,.45)[j])
    shapes=[(44,51,58),(51,55,62),(46,53,63),(48,55,63),
            (41,48,56,63),(46,53,60,65),(51,58,63,67)]
    for j,shape in enumerate(shapes):
        roll(each*j,shape,3.64 if j<6 else 4.2,.152 if j in (0,6) else .14)
    for j,pitch in enumerate(v.HEAD):
        string(2*j+(.09,.074,.113,.032,.12,.054)[j],pitch,
               (1.38,1.46,1.29,1.54,1.57,1.79)[j],(.199,.16,.18,.181,.147,.181)[j])
    # The descending answer passes to the inner strings. The last photo
    # is 5.6 beats: resolve the suspended fourth, then let the tonic ring.
    for b,pitch,d,g in [
        (12.13,72,1.04,.158),(13.54,70,.55,.109),(14.11,67,1.41,.127),
        (15.89,65,1.50,.148),(17.61,68,.85,.131),(18.54,67,.96,.114),
        (19.78,65,1.32,.126),(21.10,62,1.15,.12),
        (22.54,70,1.83,.154),(23.28,63,1.35,.081),(24.39,68,.81,.106),
        (25.31,67,1.63,.127),(25.99,58,1.73,.077),(26.55,63,1.66,.083)]:
        string(b,pitch,d,g)
    roll(25.27,(39,51,58),3.04,.122)
    # One right-hand release, no repeated bars. The plane answers the
    # last guitar notes with v5's original chord at I 35.36.
    seed('v6/album-wood')
    v.space(y,.71,.197,205,6850)
    y=v.filt(np.tanh(v.filt(y,[29,15800])*1.26*1.08),14,'high')*.921
    y*=amp(.5)
    dst=m.y['music'][start:end]
    dst[:]+=y
    m.mark('music',start,at('I',34.5),'相册吉他','七组低音，最后一张在降 E 大调收束')
    m.mark('music',at('I',35.36),at('88-towel'),'飞机应答','沿用 v5 尾句')
