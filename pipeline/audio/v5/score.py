"""Arrange phrases with v3's players. Musical time here is relative to the
matching music row in cues.csv. Releases, delays and room cross all joins."""
from session import v, old, amp, dry, seed, P, R, PRINT, fold, np
from functools import lru_cache

@lru_cache(None)
def original():
    return [(old.sample(r)/P,r) for r in old.rows() if old.STEM[r['lane']]=='music']

def nylon(midi,d):
    """A single finger-picked string. A soft thumb excites the lower strings
    further from the bridge. Upper partials damp sooner than the fundamental."""
    t=v.time(d)
    f=v.hz(midi)*2**(v.U(-1.8,1.8)/1200)
    thumb=midi<57
    contact=v.U(.19,.25) if thumb else v.U(.139,.204)
    stretch=v.U(.000024,.000056)
    # Brief increase in tension as the finger lets go of the string.
    vibrato=np.sin(2*np.pi*v.U(4.4,5.2)*t)*np.clip((t-.13)/.19,0,1)
    phase=2*np.pi*f*(t+.00022*(1-np.exp(-t/.038))+(.000018 if thumb else .000083)*vibrato)
    decay=(.81 if thumb else .58)*v.U(.86,1.09)
    x=np.zeros_like(t)
    for k in range(1, min(15,int(8400/f)+1)):
        tone=phase*k*np.sqrt(1+stretch*k*k)
        strength=np.sin(k*np.pi*contact)/(k**1.53)
        x+=np.sin(tone+.07*k)*strength*np.exp(-t*(1+.093*k*k)/decay)
    # Soundboard and a little air on the fingertip. No hard pick transient.
    body=v.resonance(t,102,[(1,.18),(1.94,.32),(2.95,.19),(4.08,.11)],.043,1.006)
    noise=v.air(t,443,3680)*np.exp(-t/.016)
    x=(x+.21*body+.035*noise)*v.fade(t,.005 if thumb else .0035,min(.15,d*.27))
    return v.norm(x).astype('f')

class Band:
    def __init__(self,photos=5):
        self.photos=photos
        self.thumbs=[]
        self.tracks={k:v.bus(PRINT) for k in ('dr','bass','comp','solo')}
        self.kicks=[]
    def string(self,b,m,d,g):
        self.hit('comp',b,'nylon',nylon(m,d*v.B),g,.008*(m-60))
    def roll(self,beat,chord,d,level):
        # Leave the upper string free for the melody.
        for j,m in enumerate(chord):
            lag=j*min(v.U(.023,.039),.08*d)
            self.string(beat+lag,m,d-lag,level*(1,.68,.61,.49)[j])
    def album(self,c):
        # The five voicings sit under the same six notes as the title.
        # Only the thumb changes its clock for a different number of pictures.
        shapes=[(44,51,58),(51,55,62),(46,53,63),(44,51,60),(46,53,60,67)]
        step=c.length/self.photos
        for i in range(self.photos):
            j=round(4*i/(self.photos-1)) if self.photos>1 else 4
            at=self.start+round(i*step*P)
            span=self.tracks['comp'][at:at+round(.083*R)]
            before=span.copy()
            self.roll(i*step,shapes[j],min(3.78,step*.97),.143 if i else .15)
            self.thumbs.append((at,span-before))
        for j,m in enumerate(v.HEAD):
            self.string(j*2+(.09,.074,.113,.032,.12,.054)[j],m,
                        (1.38,1.46,1.29,1.54,1.57,1.79)[j],
                        (.199,.16,.18,.181,.147,.181)[j])
        # A little downward answer and a pause. Leave the fifth open
        # under the last D until the departing plane brings us home.
        for beat,m,d,g in [(12.13,72,1.04,.158),(13.54,70,.55,.109),
                           (14.11,67,1.33,.127),(16.12,65,1.57,.148),
                           (18.18,74,1.73,.133)]:
            self.string(beat,m,d,g)
    def hit(self,track,b,name,y,g=1,p=0,n=None,**kw):
        i=self.start+round(b*P)
        v.sumat(self.tracks[track],i,y,g*self.gain,p)
        if name=='kick': self.kicks.append((i,g*self.gain/.74))
    def quote(self,start,end,at=0,gain=0,omit=(),drums=None):
        for beat,r in original():
            if start<=beat<end and r['sound'] not in omit:
                trim=drums.get(r['sound'],0) if drums and r['lane']=='dr' else 0
                self.hit(r['lane'],beat-start+at,r['sound'],dry(r['take']),
                         amp(float(r['level_db'])+gain+trim),float(r['pan']))
    def play(self,c):
        seed('v4/'+c.key)
        self.start,self.gain=c.i,amp(c.gain)
        v.hit=self.hit
        v.kicks=[]
        # v2's instrument functions write into these four buses via hit().
        if c.key=='duck':
            for t,m,p in [(0,60,-.34),(1.55,65,-.26),(2.22,63,-.2)]:
                self.hit('solo',t,'key',dry('key.'+str(m)),.083,p)
            self.quote(12,14.35,2.7)
        elif c.key=='head':
            self.quote(16,26)
            pad(10,'Cm9',36,1.82,.72)
            notes([(10.5,70,.49),(11.23,67,.39),(12,65,.6)],.71,'key',-.14)
            v.chord(11.74,'Bbsus',1.7,.66,'tape')
            v.bass(12,34,1.12,.62)
            for b,s in [(10,'kick'),(10.77,'brush'),(11,'rim'),(11.53,'hat'),(12,'kick')]:
                v.drum(b,s,.61,.12 if s!='kick' else 0)
            v.chord(13.6,'Eb6',2.87,.73,'dusk')
            v.bass(13.6,39,1.7,.62)
        elif c.key=='flight':
            # Inner notes survive the window crossing, upper partials reappear outside.
            v.chord(0,'Eb9',3.7,.59,'dusk')
            self.quote(8,8.1,1.7,-3)
            v.chord(3.57,'Cm9',2.8,.42,'dusk')
            v.chord(6.24,'Fm9',1.36,.58,'dusk')
            notes([(6.78,65,.71)],.49,'reed',-.18)
        elif c.key=='cloud':
            # Let the F of the wing resolve to G inside a suspended
            # E-flat sixth. Bring up the room as the engines recede.
            for m,p,g in [(51,-.07,.094),(55,-.34,.082),(58,.39,.078),(60,.1,.049)]:
                x=v.tines(m,2.52*v.B,'dusk')
                t=np.arange(len(x))/R
                x*=v.fade(t,.158,.23)*np.interp(t,[0,.25,.94],[.72,1,1.24])
                self.hit('comp',0,'dusk',x,g,p)
        elif c.key=='companions':
            pad(0,'Bb',34,1.7,.74)
            self.quote(26,33,2,-1.5)
            notes([(2.25,67,.58),(3,70,.42),(3.7,75,.76)],.72)
            notes([(5.95,65,.68),(6.7,67,.38),(7.2,70,.57)],.74,'buckle',.26)
            pad(8.91,'Ab',32,1.32,.65)
            v.note(10.1,51,.39,.46,'gourd')
            # Let the cast die supply the last few beats of percussion.
            v.chord(10.5,'G7',1.87,.51,'dusk')
            v.bass(10.5,31,1.25,.53)
        elif c.key=='coast':
            self.quote(40,48)
            # Descending answer carried over the cable, then syncopated
            # stabs over water. No reset on boarding or at the beach.
            sway(8,'Ab',32,'Eb9',39,.74)
            notes([(8.46,63,.63),(9.27,60,.43),(10,58,.85),(11.25,55,.52)],.78,'reed',.21)
            sway(12,'Fm9',41,'Bb',34,.93)
            notes([(12.54,65,.71),(13.5,67,.37),(14,70,.63),(14.79,74,.54),(15.46,70,.49)],.8)
            self.quote(52.5,56,16,-1.5)
            v.chord(19.63,'Csus',.47,.71)
            sway(20,'Fm9',41,'F13',41,.85)
            notes([(20.2,60,.25),(21.5,63,.47),(22.33,65,.36),(22.92,67,.39),(23.53,69,.45)],.76,'shoe',-.26)
            sway(24,'Bb',34,'Eb6',39,.89)
            notes([(24.5,70,.68),(25.33,65,.53),(26,67,.54),(27,75,.8)],.82)
            sway(28,'Ab6',32,'Fm9',41,.77)
            notes([(28.27,75,.32),(28.77,72,.42),(29.57,70,.59),(30.5,67,.44),(31.28,65,.58)],.81,'key',.12)
            v.chord(32,'Bbsus',1.91,.91,'tape')
            v.bass(32,34,1.45,.82)
            v.drum(32,'kick',.86)
            v.drum(33,'rim',.71)
            v.note(33.5,62,.43,.73,'reed')
        elif c.key=='lantern':
            self.quote(73,79.8,0,-.4)
            v.chord(5.63,'Ab6',1.81,.78,'dusk')
            v.bass(5.67,32,1.55,.69)
            notes([(6.1,60,.45),(6.75,58,.47),(7.38,55,.53)],.61,'gourd',.11)
            v.chord(7.6,'Eb9',1.45,.56,'dusk')
        elif c.key=='rain':
            v.chord(0,'Fm9',1.92,.62,'dusk')
            v.bass(.5,41,1.31,.56)
            notes([(.56,60,.51),(1.42,63,.64)],.58,'reed',-.22)
            pad(2,'Ab',32,1.48,.65)
            notes([(2.25,70,.55),(3.12,67,.57),(4.14,65,.43)],.55,'key',.31)
            pad(3.53,'Bbsus',34,1.48,.72)
        elif c.key=='pips':
            v.bass(0,36,1.3,.86)
            v.chord(0,'Cm9',2.81,.69,'dusk')
            v.bass(1.6,31,1.48,.68,5)
            v.chord(2.43,'G7',.75,.48,'tape')
        elif c.key=='gel':
            v.bass(.74,36,1.24,.48)
            v.chord(.39,'Cm9',1.72,.55,'dusk')
            v.bass(2.2,34,1.72,.42)
            v.chord(2.24,'Bbsus',2.23,.71,'dusk')
            self.quote(106,108,4,-1.2)
        elif c.key=='lights':
            self.quote(108,112,0,-2.3)
            v.bass(4,31,.93,.78,5)
            v.chord(4,'G7',.91,.66,'tape')
            v.drum(4.76,'sn',.5)
        elif c.key=='lap':
            # The soles carry the backbeat. Keep a pulse under them and
            # end the phrase at the timing mat, before the stadium opens.
            self.quote(120,146,omit=('拇指·G5',),
                       drums={'kick':-3,'sn':-9.2,'rim':-7.4,'crash':-6,
                              'hat':-4.1,'open':-5.5,'brush':-4.2,'shell':-4.4})
        elif c.key=='bay':
            # Leave the rumble behind. High F minor colours thin to a
            # single B-flat on the backward flight, then dissolve in air.
            for t,m,p in [(.13,65,-.31),(.25,68,.32),(.33,75,.06)]:
                self.hit('comp',t,'dusk',v.tines(m,1.47*v.B,'dusk'),.074,p)
            notes([(.18,60,.38),(.49,65,.42),(.93,67,.4)],.59,'reed',-.19)
            t=v.time(2.27*v.B)
            q=v.phase(v.hz(70)+.61*np.sin(2*np.pi*4.6*t))
            x=(np.sin(q)+.23*np.sin(2*q)+.045*np.sin(3*q))*v.fade(t,.116,.239)
            self.hit('comp',1.10,'dusk',x,.061,.045)
        elif c.key=='fall':
            # Accelerate into the aperture. No downbeat inside the hole.
            v.chord(.11,'Bbsus',1.95,.56,'dusk')
            notes([(.31,70,.49),(.99,67,.41),(1.47,65,.37),
                   (1.84,63,.33),(2.12,58,.30),(2.34,53,.27)],.59,'reed',.17)
            v.bass(1.38,34,1.19,.83)
        elif c.key=='roof':
            # The throat's unresolved B-flat opens to E-flat in the hall.
            for t,m,p in [(0,39,-.11),(.11,51,-.42),(.19,58,.33),(.29,63,-.51),(.4,67,.53)]:
                self.hit('comp',t,'dusk',v.tines(m,2.8*v.B,'dusk'),.133,p)
            v.bass(.09,39,2.51,.55)
            v.chord(2.25,'Ab6',2.13,.69,'dusk')
            notes([(1.4,70,.76),(2.34,72,.6),(3.02,70,.79),(3.64,67,.81)],.66,'reed',-.05)
        elif c.key=='album':self.album(c)
        elif c.key=='goodbye':
            self.roll(0,(51,58,60,67),3.11,.161)
            self.string(.135,75,2.64,.166)
        else: raise KeyError(c.key)

    def render(self,cues):
        old.performances()
        for c in cues:
            if c.lane=='music': self.play(c)
        dr,ba,co,so=(self.tracks[k] for k in ('dr','bass','comp','solo'))
        v.create_rng(24315)
        v.space(dr,.38,.134,195,7100)
        v.space(co,.69,.212,243,7000)
        v.space(so,.74,.214,310,7960)
        echo=v.filt(so,[450,4400]).astype('f')
        for beats,g in [(.75,.085),(1.5,.039)]: v.sumat(so,v.grid(beats),echo[:,::-1],g)
        del echo
        side=np.ones(PRINT,'f')
        t=v.time(.246)
        for i,g in self.kicks:
            s=1-.68*min(1,g)*np.exp(-(t/.103)**1.67)*np.minimum(1,t/.0021)
            side[i:i+len(t)]=np.minimum(side[i:i+len(t)],s)
        y=dr*.958+ba*side[:,None]*.98+co*(.73+.27*side[:,None])*1.08+so*1.18
        y=v.filt(np.tanh(v.filt(y,[29,15800])*1.26),14,'high').astype('f')*.921
        return fold(y)

def pad(t,chord,root,d,g):
    v.chord(t,chord,d,g,'dusk')
    v.bass(t,root,d*.76,g)
def notes(line,vol,tone='lead',pan=-.09):
    for b,m,d in line: v.note(b,m,d,vol,tone,pan)
def sway(t,key,root,reply,other,g):
    for b,k,r in [(t,key,root),(t+2,reply,other)]:
        v.chord(b,k,1.69,g*.88,'key')
        v.chord(b+.77,k,.32,g*.85,'tape')
        v.bass(b,r,.81,g)
        v.bass(b+1.27,r+7,.46,g*.67)
    for q in (0,1.75,2.5): v.drum(t+q,'kick',g*(1 if q==0 else .83))
    for q in (1,3): v.drum(t+q+.007,'rim',g*.91,.14)
    for j,q in enumerate((.51,.78,1.54,2.27,2.53,3.28,3.55)):
        v.drum(t+q,('hat','brush','shell','hat','open','hat','brush')[j],g*v.U(.49,.83),(-1)**j*.37)
