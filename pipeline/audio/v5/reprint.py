"""Local revision of the four approved, quantized tracks. Run with Python -B."""
from pathlib import Path
import tempfile
import time

from session import (AUDIO, HERE, OUT, N, R, P, STEMS, np, sf, v, amp, db,
                     pos, read, timetable, performances)
import foley

BASE = AUDIO / 'v4'
NAMES = (*STEMS, 'album')
SCALE = 1 << 23


def take(folder, name):
    path = folder / (name + '.wav')
    info = sf.info(path)
    assert (info.frames, info.channels, info.samplerate, info.subtype) == (N, 2, R, 'PCM_24')
    # Every 24-bit integer is exactly representable at this scale.
    return sf.read(path, dtype='float32')[0]


def local(cues, section):
    """Rebuild overlapping foley BEFORE the nonlinear summing stage.

    Keep the complete rain and the room tail of the original contacts.
    The train overlaps the very end of the old medal. Include it on both
    passes so moving the medal never time-shifts that passing train.
    """
    start, stop = {'D': (13.9, 20), 'F': (43.4, 49)}[section]
    i, j = pos(section, start), pos(section, stop)
    lanes = {name: v.bus(j-i) for name in ('room', 'water', 'dry')}
    focus = np.ones((j-i, 1))
    for c in cues:
        if c.section != section or c.i < i:
            continue
        if section == 'D' and c.beat < 16 and c.key not in ('squall', 'flats'):
            continue  # other one-shots, including the opening, have already rung out
        if c.lane == 'card':
            x = foley.card(c)
            lane = 'room'
            if c.key == 'down.rain':
                for contact in (0, c.n):
                    foley.focus(focus, c.i-i+contact, 1.35)
        elif c.lane in lanes:
            lane, x = c.lane, foley.custom(c)
        else:
            continue
        v.sumat(lanes[lane], c.i-i, x, amp(c.gain), c.pan)
    return i, foley.finish(lanes), focus


def retime(tracks, old, new):
    # Only edit samples touched by the old or new sound, its short returns,
    # or the two 1.35 dB music dips tied to the paper and the tile.
    performances()
    for section, a, b in [('D', 49.495, 50.4), ('F', 77.56, 79.68)]:
        i, before, old_focus = local(old, section)
        _, after, new_focus = local(new, section)
        dest = slice(round(a*R), round(b*R))
        src = slice(dest.start-i, dest.stop-i)
        fx = tracks['sfx'][dest]
        # Estimate the unattenuated v4 print gain on ample non-limited material.
        ref = before[src]
        ok = np.abs(ref) > .032
        gain = np.median(fx[ok]/ref[ok])
        error = np.abs(fx - ref*gain)
        print(section, 'gain dB', db(gain), 'median residual LSB',
              np.median(error)*SCALE, 'max dBFS', db(error.max()), flush=True)
        assert abs(db(gain)-.35) < .01 and np.median(error)*SCALE < 2
        music = tracks['music'][dest]
        music *= new_focus[src] / old_focus[src]
        # Use the approved gain with v4's linked peak detector only locally.
        # No overall gain adjustment, even if LUFS changes in the last digit.
        z = after[src]*gain
        rest = music + tracks['field'][dest] + tracks['album'][dest]
        peak = np.maximum(v.intersample(z+rest, 8), v.intersample(z, 8))
        ahead = v.nd.maximum_filter1d(peak, 2113, origin=650, mode='nearest')
        limit = np.minimum(1, amp(-2.46)/(ahead+1e-10))
        for _ in range(2):
            limit = v.nd.uniform_filter1d(limit, 369, mode='nearest')
        print(section, 'max local reduction dB', -db(limit.min()), flush=True)
        # Preserve the very quiet live recording behind the last ticks.
        z *= limit[:, None]
        # Restore the exact v4 PCM at the two external boundaries. Where
        # both renders agree outside the active limiter, keep v4 rounding.
        unchanged = (before[src] == after[src]) & (limit[:, None] == 1) & (error*SCALE < 3)
        z[unchanged] = fx[unchanged]
        if section == 'D':
            # The focus change anticipates the card by 14 ms, but preserve
            # the actual foley right up to the first fibre on the hinge.
            cut = next(c.i for c in new if c.key=='down.rain') - dest.start
            z[:cut] = fx[:cut]
        out = round(.025*R)
        z[-out:] += (fx[-out:] - z[-out:])*np.sin(np.linspace(0, np.pi/2, out))[:, None]**2
        fx[:] = z


def build():
    import ambience
    import verify
    start = time.monotonic()
    OUT.mkdir(parents=True, exist_ok=True)
    old = read(timetable(HERE.parent/'v4')[2])
    new = read()
    tracks = {k: take(BASE, k) for k in NAMES}
    retime(tracks, old, new)
    ambience.apply(tracks, new)
    with tempfile.TemporaryDirectory(dir=OUT, prefix='.print-') as tmp:
        work = Path(tmp)
        for name, z in tracks.items():
            assert np.isfinite(z).all() and abs(z).max() < 1
            q = np.rint(z*SCALE).astype('i')
            sf.write(work/(name+'.wav'), q << 8, R, subtype='PCM_24')
        del tracks, z, q
        verify.check(work, old, new)
        for p in work.iterdir():
            if p.name != 'mix.wav':
                p.replace(OUT/p.name)
    print(f'{time.monotonic()-start:.1f} s', flush=True)


if __name__ == '__main__':
    build()
