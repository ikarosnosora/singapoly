#!/usr/bin/env python3
"""Fetches the three skies (Poly Haven, CC0) into blender/hdri and checks them. Needs nothing but Python and the network, 14.4 MB.
    python fetch_assets.py            what is there already and right is left alone"""
import hashlib, os, sys, urllib.request
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blender', 'hdri')
URL = 'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/'
SKIES = {'kloofendal_48d_partly_cloudy_puresky_2k.hdr': '2eba3a4d7eeb23cbfbeca364c97e7980',      # day
         'belfast_sunset_puresky_2k.hdr': '4bb56d6163ef1c7ec762e4a7ef8ede81',                    # dawn
         'syferfontein_0d_clear_puresky_2k.hdr': 'dcf196f855fa268484a52ea654b89eff'}             # night
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
bad = 0
for name, sum_ in SKIES.items():
    to = os.path.join(HERE, name)
    if os.path.isfile(to) and md5(to) == sum_: print('there', name); continue
    try:
        with urllib.request.urlopen(urllib.request.Request(URL + name, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120) as r, open(to + '.part', 'wb') as f: f.write(r.read())
    except OSError as e: print('FAILED', name, e, '- get it by hand from https://polyhaven.com/a/' + name[:-7]); bad = 1; continue
    if md5(to + '.part') != sum_: print('CHANGED', name, 'is not the file the film was made with'); bad = 1
    os.replace(to + '.part', to); print('fetched', name)
sys.exit(bad)
