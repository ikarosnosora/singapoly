"""Compare delivered sound with the independent local beats in hits.json.
One role per entry, in picture order. '+' means a card's second contact.
'<' and '~' mark the end or a bend in a continuous sound, never a new hit.
'!' is an intentional mute, '.' silent action, '-' removed from the picture.
"""
import json
from session import HERE, P, F, R, np, v, pos
from measure import write, printed_offset

ROLES={
    'A1': ('v0730 v0734 skim ~skim lapping').split(),
    'A2': ('temple - - - pop.3 - pop.6 launch pop.4 turn spout rebound float.0 float.1 '
             'float.2 float.3 float.4 float.5 float.6 float.7 float.8 dropair ambient ring '
             'wake ~ambient ~ambient trace tap halo <tap <halo').split(),
    'P': ('~flight cabin window mist ~mist <mist').split(),
    'A3': ('v0741 tyre canvasbag spines v0749 v0750 corner.1 v0751 wobble.0 wobble.1 nod').split(),
    'C': ('launch v0765 v0767 v0765 v0767 v0765 v0767 v0765 launch v0767 up.cable '
             '+up.cable v0757 down.cable +down.cable crossing v0765 up.beach +up.beach '
             'flick.beach spring <flick.beach down.beach +down.beach launch launch v0765 '
             'v0752 tumble brass.0 launch brass.1 up.peacock +up.peacock feather '
             'down.peacock +down.peacock crossing brass.2').split(),
    'D': ('launch brass.2 up.fruit +up.fruit launch brass.1 launch brush v0783 v0781 '
             'launch v0782 brass.2 down.fruit +down.fruit launch v0752 v0753 v0754 hen '
             'v0773 v0755 v0774 toecap v0788 v0775 ! v0773 v0774 v0775 <v0716 launch v0753 '
             'v0754 squall v0755 up.rain flats +up.rain ~squall down.rain launch +down.rain '
             'wetsole nod').split(),
    'E': ('falling wetdie.0 launch launch wetdie.1 v0752 v0765 <squall corner.2 v0751 ! '
             'die_rest corner.1 cornerair nod v0787 v0788 v0789 falling wrapper corner.0 '
             'v0767 v0752 v0789 bite fold thread bluewash').split(),
    'F': ('veil wave underfoot left right left right left down.night right left right left '
          'right left right left right down.44 left right left right left right left right '
          'down.48 left right left right left right left right left right down.dawn left '
          'right left right left right left right left right left right left push silk pair '
          'toe.2 launch feltpair +up.won 66 flick.won pb.1 pb.2 flick.bell digits swing '
          'gold car ~car').split(),
    'G': ('incoming toe.0 sole.0 pack.0 toe.1 toe.2 sole.1 toe.3 pack.1 toe.2 gate.open '
             'sole.2 pack.2 toe.0 sole.3 pack.3 toe.3 pack.4 toe.1 sole.4 pack.5 toe.0 '
             'launch slidebox lightbox landing rock.0 rock.1 rock.2 sole.5 pack.6 gate.shut '
             'sole.6 pack.7 v0923 latch launch relay.0 relay.1 relay.2 relay.3 !').split(),
    'H': ('throat mouth teeth jet turn facade <turn dive iris watergate').split(),
    'I': ('falls glide shuttle garden lean up.album thumb.0 thumb.1 thumb.2 thumb.3 '
             'thumb.4 down.album farfan farewell ~farewell mist <mist').split(),
    '88-towel': ('cloth.0 cloth.1 cloth.2 sniff.0 sniff.1 chime . . grip unseat slip hem heap '
             'base.0 base.1 stretch ! snap letgo toss blue').split(),
}
# Relative landmarks of the continuous gestures, measured from the source
# onset, in the same order as the corresponding '~' fields above.
BENDS={'A1':[.7],'A2':[2,4.143],'P':[1.5,.75],'D':[3.6],'F':[.2],'I':[.571]}

# Additional contacts specified inside the descriptions rather than given
# their own rows. Keep the final G landing separate from the leap.
EXTRA=[('A1',.87,'knock','second touch'),('A1',1.48,'setbox','box sets down'),
       ('A2',11.5,'+float.0','S lands'),('A2',14.11,'squeak','duck squeaks'),
       ('D',6.85,'cornerair','camera turns away'),('D',9.15,'v0770','braking slide'),
       ('E',10.52,'launch','shoe jumps'),('E',12.5,'gel','gel wells up'),
       ('F',5,'up.night','46 out'),('F',6,'+up.night','46 stands'),
       ('F',9.65,'+down.night','46 home'),('F',11,'up.44','44 opens'),
       ('F',11.5,'+up.44','44 stands'),('F',13.9,'+down.44','44 flat'),
       ('F',15,'up.48','48 opens'),('F',15.5,'+up.48','48 stands'),
       ('F',17.7,'+down.48','48 flat'),('F',18,'up.49','49 opens'),
       ('F',18.5,'+up.49','49 stands'),('F',20,'down.49','49 shuts'),
       ('F',20.5,'+down.49','49 flat'),('F',21,'up.dawn','55 out'),
       ('F',22,'+up.dawn','55 stands'),('F',24.75,'+down.dawn','55 home'),
       ('F',25,'up.58','58 opens'),('F',25.5,'+up.58','58 stands'),
       ('F',26.5,'feather','birds'),('F',27,'down.58','58 shuts'),
       ('F',27.5,'+down.58','58 flat'),('F',30.82,'launch','toe leaves'),
       ('F',31,'up.screen','65 opens'),('F',31,'confetti','confetti'),
       ('F',31,'stand','crowd'),('F',31.1,'edge','silk parts'),
       ('F',31.5,'+up.screen','65 stands'),('F',35.4,'up.won','66 out'),
       ('F',40.2,'<flick.won','66 gone'),('F',43.9,'foil','holo card'),
       ('F',44.2,'<flick.bell','bell gone'),('F',44.2,'strap.2','medal begins swing'),
       ('G',306/28,'toe.3','last hop lands')]

def required(section,k):
    return k in ROLES.get(section,[]) or any(s==section and key==k for s,_,key,_ in EXTRA)

def clock():
    path=HERE.parent/'hits.json'
    takes=json.loads(path.read_text())['takes']
    assert takes.keys()==ROLES.keys(), 'update picture roles for the new list of takes'
    for section,items in takes.items():
        for i,((b,desc),role) in enumerate(zip(items,ROLES[section],strict=True)):
            if role=='-':assert desc=='hit',(section,b,desc)
            if role in ('left','right'):assert desc.startswith(role+' foot'),(section,b,desc)
            yield section,b,role,desc,i+1
    for s,b,key,name in EXTRA:yield s,b,key,name,'extra'

def alignment(tracks,marks,cues,album):
    # For each attack, locate the original gesture in the printed waveform
    # using a ±50 ms search. Recover the 10% attack point inside that gesture.
    located=[]
    def locate(s,k,base,t,z,stem='sfx',length=0):
        i=base+t
        if stem=='field':
            # Location takes bypass the dry stem's EQ. Correlate them
            # directly, including both channels and the original polarity.
            a=tracks[stem][i-3*F:i+len(z)+3*F].astype(float)
            xy=sum(v.sig.correlate(x,y,'valid',method='fft') for x,y in zip(a.T,z.T))
            power=np.r_[0,np.cumsum(np.sum(a*a,axis=1))]
            match=xy/np.sqrt(np.maximum(power[len(z):]-power[:-len(z)],1.e-18)*np.sum(z*z))
            lag,similarity=int(match.argmax())-3*F,float(match.max())
        else:
            lag,similarity=printed_offset(tracks[stem],i,z,music=stem=='music')
        a=np.abs(z[:5*F]).max(axis=1)
        # The first 6 ms of a new gesture after a hard rest carry the
        # same smooth edge used by beds.quiet on the printed bus.
        for c in cues:
            if c.lane=='rest' and c.key in (stem,'all') and c.i+c.n==i:
                n=round(.006*R)
                a[:n]*=np.sin(np.linspace(0,np.pi/2,n))**2
        assert a.max()>0,(s,k)
        lead=0 if k=='66' else int(np.argmax(a>=a.max()*.1))
        located.append((s,k,i,t,stem,lag,lead,similarity,length))
    for c,t,z in marks:
        k=('left' if c.pan<0 else 'right') if c.lane=='run' else c.key
        locate(c.section,k,c.i,t,z,length=c.n)
    # P opens mid-flight. Match the engine at the picture splice, not
    # at the inaudible start of its pre-roll.
    from foley import flight
    from session import seed, recording
    c,=[c for c in cues if c.key=='flight' and c.lane=='dry']
    seed('flight')
    j=round(1.5*P)
    z=flight()[j:j+5*F]
    lag,similarity=printed_offset(tracks['sfx'],c.i+j,z)
    located.append(('P','flight',c.i,0,'sfx',lag,0,similarity,0))
    from beds import source
    for c in cues:
        if c.lane=='field' and (c.section,c.key) in [('P','cabin'),('D','v0716'),('F','stand')]:
            locate(c.section,c.key,c.i,0,v.pan(source(c)[:5*F],c.pan),'field',c.n)
        if c.lane=='lock':
            # 9.30 s is a sync mark in a continuous recording.
            locate(c.section,c.key,c.i,0,recording(c)[:5*F],'field',c.n)
        if c.lane=='field' and c.key=='pb':
            # Keep both strikes at recorded speed. Locate their leading
            # edges in 2 ms treble windows, then match the printed stereo.
            x=source(c)
            w=round(.002*R)
            a=v.filt(x[:R],[2200,11400]).reshape(-1,w,2)
            power=np.mean(a*a,axis=(1,2))
            for key,start in [('pb.1',.20),('pb.2',.52)]:
                i=round(start*R/w)
                j=(i+int(np.flatnonzero(power[i:i+35]>1)[0]))*w
                locate(c.section,key,c.i+j,0,x[j:j+5*F],'field')
    for i,(at,z) in enumerate(album.thumbs):
        locate('I','thumb.'+str(i),at,0,z,'music')
    return located

def table(work,tracks,marks,cues,album):
    found=alignment(tracks,marks,cues,album)
    bends={s:iter(times) for s,times in BENDS.items()}
    rows=[]
    used=set()
    def add(section,beat,row,role,desc,kind,stem='',i=None,lag=None,lead=None,similarity=None):
        wanted=pos(section,beat)
        dt=round((i-wanted)*1000/R,4) if i is not None else None
        rows.append([section,round(beat,6),row,role,kind,stem,wanted,i,dt,lag,lead,
                     round(similarity,4) if similarity is not None else None,desc])
    for s,b,role,desc,j in clock():
        if role in ('-','.','!'):
            if role=='-':
                assert not any(c.section==s and c.key in ('pop.0','pop.1','pop.2','pop.5') for c in cues)
                add(s,b,j,role,desc,'removed')
            else:
                i=pos(s,b)
                assert not np.any(tracks['mix'][i+F:i+6*F]),(s,b)
                add(s,b,j,role,desc,'hold' if role=='!' else 'silent action','mix')
            continue
        if role.startswith('thumb.') and album.count!=5:
            add(s,b,j,role,desc,'replaced by current album')
            continue
        key=role.lstrip('+<~')
        src='D' if s=='E' and role=='<squall' else s
        options=[n for n,(section,k,i,t,*_) in enumerate(found)
                 if section==src and key==k and bool(t)==role.startswith('+')]
        assert options,(s,b,role)
        n=min(options,key=lambda n:abs(found[n][2]-pos(s,b)))
        section,k,i,t,stem,lag,lead,similarity,length=found[n]
        used.add(n)
        if role.startswith(('<','~')):
            stop=role.startswith('<')
            offset=length if stop else round(next(bends[s])*P)
            assert offset>0
            add(s,b,j,key,desc,'end' if stop else 'curve',stem,i+lag+offset,lag,None,similarity)
        elif role=='66':
            add(s,b,j,key,desc,'sync',stem,i+lag,lag,None,similarity)
        else:
            add(s,b,j,key,desc,'attack',stem,i+lag+lead,lag,lead,similarity)
    # Include other monitored contacts too, including the unchanged J.
    # The cue sheet supplies the reference for these, never a guessed frame.
    for n,(s,k,i,t,stem,lag,lead,similarity,_) in enumerate(found):
        if n in used:continue
        add(s,(i-pos(s))/P,'cue',k,'','attack',stem,i+lag+lead,lag,lead,similarity)
    rows.sort(key=lambda r:r[6])
    write(work,'hits.csv','take beat source_row sound kind stem wanted_sample measured_sample delta_ms lag_samples lead_samples corr picture',rows)
    attacks=[r for r in rows if r[4]=='attack']
    worst=sorted(attacks,key=lambda r:abs(r[8]),reverse=True)[:5]
    print('Readback',len(rows),'rows,',len(attacks),'attacks. Worst ms',[(r[0],r[1],r[3],r[8]) for r in worst],flush=True)
    failures=[r for r in rows if r[8] is not None and (abs(r[8])>17 or r[11]<.05 or abs(r[9])>50)]
    if failures:print('Unconfirmed or late',failures,flush=True)
    assert not failures
    return len(attacks),worst
