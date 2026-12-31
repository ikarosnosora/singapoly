"""Puts plate, lit air and clouds together. No rendering, no GPU.

    python fx/comp.py <view> <light> [sky] [pair] [beams=.9] [clouds=1] [front=.3]
    out/city-<view>-<light>[-sky].png + ...-beams.png + ...-clouds.png -> ...-full.jpg       a layer that is not there is left out
    pair = also out/fx-final-<view>-<light>[-sky].jpg: left the plain picture (./city ... plain or pair), right the full one

For frames of a film: put(plate, beams.png, clouds.png, light, out). In ffmpeg or the browser the same is: screen the beams at MIX[light]['beams'], lay the clouds over it (clouds.export() writes them as ordinary PNG with alpha)."""
import os, sys; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, 'fx')) if p not in sys.path]
OUT = os.path.join(HERE, 'out')
# beams, clouds = strength of the layer; front = how much of the lit air also lies in front of the clouds (the rest is behind them)
# pop = strong colours this much brighter, whites and greys untouched. Day: the film's yellow is brighter than Blender's view can show, so the render has it at (238, 182, 26); this puts it at the #FFC21A of the flat graphics
MIX = {'day': dict(beams=1., clouds=1., front=0., pop=.072), 'dawn': dict(beams=1., clouds=1., front=.35, pop=0.), 'night': dict(beams=1., clouds=1., front=.15, pop=0.)}
def put(plate, air, puffs, light, out=None, **mix):
    """returns the picture as a PIL image and writes it to out"""
    import numpy as np; from PIL import Image; q = {**MIX[light], **mix}; im = Image.open(plate).convert('RGB'); a = np.asarray(im, 'f4') / 255; lit = 0.
    if q['pop']: m = a.max(2, keepdims=True); t = (((m - a.min(2, keepdims=True)) / (m + 1e-4) - .45) / .40).clip(0, 1); a = a * (1 + q['pop'] * t * t * (3 - 2 * t))
    if air: lit = np.asarray(Image.open(air).convert('RGB').resize(im.size, Image.BICUBIC), 'f4') / 255 * q['beams']; a = 1 - (1 - a) * (1 - lit)
    if puffs: import clouds as K; c = K.clean(puffs, im.size); al = c[..., 3:]; a = a * (1 - al * q['clouds']) + (al - (al - c[..., :3]) * (1 - lit * q['front'])) * q['clouds']      # premultiplied: screen of the cloud's own colour, only as far as there is cloud
    r = Image.fromarray((a.clip(0, 1) * 255 + .5).astype('u1')); out and r.save(out, quality=95, subsampling=0); return r
def still(view, light, back='paper', pair=False, **mix):
    from PIL import Image; n = f'city-{view}-{light}' + '-sky' * (back == 'sky'); f = lambda e: (lambda p: p if os.path.exists(p) else None)(os.path.join(OUT, n + e)); b = put(f('.png'), f('-beams.png'), f('-clouds.png'), light, os.path.join(OUT, n + '-full.jpg'), **mix); print('FULL', os.path.join(OUT, n + '-full.jpg'), flush=True)
    if pair: a = Image.open(os.path.join(OUT, f'city-{view}-{light}-plain.png')).convert('RGB').resize(b.size); s = Image.new('RGB', (b.width * 2, b.height)); s.paste(a, (0, 0)); s.paste(b, (b.width, 0)); p = os.path.join(OUT, f'fx-final-{n[5:]}.jpg'); s.save(p, quality=93, subsampling=0); print('PAIR', p, flush=True)
if __name__ == '__main__': W = [a for a in sys.argv[1:] if '=' not in a]; still(W[0], W[1], 'sky' if 'sky' in W else 'paper', 'pair' in W, **{k: float(v) for k, v in (a.split('=') for a in sys.argv[1:] if '=' in a)})
