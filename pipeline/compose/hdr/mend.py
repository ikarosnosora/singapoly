"""Repair selected chunks of the 60 fps portrait edit, leaving the first pass intact."""
import argparse
import csv
import ctypes as ct
import os
import subprocess as sp
import tempfile
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import cv2 as cv
import numpy as np

import originals as art
from delivery import join
from finish import base, count, ff, layers, phone, ptr, rawtags, tags

night = base / "night"
old = night / "parts"
new = night / "repairs"
records = defaultdict(set)


def read_image(path, channels):
    image = cv.imread(str(path), cv.IMREAD_UNCHANGED)
    if image is None or image.shape != (1920, 1080, channels) or image.dtype != np.uint8:
        raise ValueError(f"Expected 1080x1920 with {channels} channels at {path}")
    return image


def quads(n):
    take, frame, _ = list(layers(n))[-1]
    k = int(frame[1:]) - (200 if take.endswith("-60") else 100)
    if take == "I-60":
        take += "-cards2" if k >= 956 else "-cards"
    for card in art.setup(take).t["frames"].get(str(k), []):
        if card["clip"] not in records[n]:
            continue
        points = np.float32([q for q in card["quads"] if q]) * [1080, 1920]
        if len(points):
            travel = np.linalg.norm(points[-1] - points[0], axis=1).max()
            yield card["clip"], points, travel


def ramp(x):
    return min(1, max(0, x))


@lru_cache(maxsize=128)
def geom(n):
    if n not in records:
        return []
    return [(name, p, v) for name, p, v in quads(n) if p[:, :, 0].max() > -40 and p[:, :, 0].min() < 1120 and (p[:, :, 1].max() > -40) and (p[:, :, 1].min() < 1960)]


def weight(n):
    if 240 <= n < 266:
        return min(ramp((n - 240) / 12), ramp((266 - n) / 12)) * 0.21
    if 946 <= n < 958:
        return ramp((n - 946) / 10)
    if 1108 <= n < 1156:
        return ramp((1156 - n) / 22)
    if 3432 <= n < 3456:
        return 1
    if 4864 <= n < 4882:
        return 0.89 * ramp((4882 - n) / 18)
    if 4918 <= n <= 4946 or 4976 <= n <= 5004 or 5040 <= n <= 5074:
        return {4926: 0.06, 4928: 0.09, 4930: 0.09, 4938: 0.045, 4940: 0.04, 4942: 0.02, 4980: 0.02, 4988: 0.04, 4990: 0.12, 4992: 0.13, 4994: 0.1, 4996: 0.05, 5050: 0.03, 5052: 0.06, 5054: 0.09, 5056: 0.12, 5058: 0.13, 5064: 0.09, 5066: 0.08, 5068: 0.05, 5070: 0.03}.get(n // 2 * 2, 0)
    if 6660 <= n < 6738:
        return min(ramp((n - 6660) / 27), ramp((6738 - n) / 10))
    if 7020 <= n < 7028:
        return ramp((n - 7020) / 7)
    if 7075 <= n < 7090:
        return ramp((7090 - n) / 14)
    return 0


def wanted(n):
    return weight(n) > 0 or 918 <= n <= 921 or n in (670, 671) or (5720 <= n <= 5740) or (4334 <= n <= 4485) or (5060 <= n <= 5225) or any((v > 23 for name, p, v in geom(n)))


def mask(n):
    m = np.zeros((1920, 1080), 'u1')

    def fill(p, value, pad):
        q = np.int32(p.reshape(-1, 2).clip(-10000, 10000))
        poly = cv.convexHull(q)
        cv.fillConvexPoly(m, poly, value)
        cv.polylines(m, [poly], True, value, pad * 2)
    for name, p, v in sorted(geom(n), key=lambda t: t[2]):
        if 918 <= n <= 921:
            fill(p, 185 if n < 920 else 74, 43)
        elif v > 23:
            fill(p, round(255 * ramp((v - 23) / 13)), 43)
            if 4478 <= n <= 4487:
                for _, q, _ in geom(n):
                    fill(q, 255, 55)
        if 5060 <= n <= 5225:
            a, b, c, d = p.mean(0)
            pts = np.array([a + x * (b - a) + y * (d - a) for x in (0.145, 0.264) for y in (0.387, 0.61)])
            fill(pts, 255, 7)
    if 4334 <= n <= 4485:
        layer = Path(os.environ['HDR_COLLAGE']) / f'{(n - 3472) // 2 + 4:04}.png'
        alpha = read_image(layer, 4)[:, :, 3]
        region = cv.dilate(cv.threshold(alpha, 1, 255, cv.THRESH_BINARY)[1], np.ones((23, 23), 'u1'))
        m = cv.max(m, region)
    if 5720 <= n <= 5740:
        m[1240:] = round(255 * min(ramp((n - 5719) / 5), ramp((5741 - n) / 7)))
        m[1240:1400] = (m[1240:1400] * np.linspace(0, 1, 160)[:, None]).astype('u1')
    if m.any():
        m = cv.GaussianBlur(m, (31, 31), 6)
    return np.maximum(m, round(255 * weight(n))).astype('u1')


def patch(n, raw, ref):
    m = mask(n)
    sun = sx = sy = 0
    if 3432 <= n < 3456:
        k = (n - 3432) // 2
        if k < 2:
            ref = read_image(Path(os.environ['HDR_GEL']) / f'{176 + k}.png', 3)[:, :, ::-1].copy()
        sx, sy = [(1216, 1130), (1210, 1070), (1206, 1046), (1206, 1040), (1208, 1040), (1212, 1042), (1230, 1046), (1260, 1030), (1280, 1020), (1300, 1004), (1320, 988), (1330, 970)][k]
        sun = (1 - k / 12) ** 1.25
    original = raw.copy() if 6660 <= n <= 6703 or 1109 <= n <= 1155 else None
    up = cv.resize(ref, (2160, 3840), interpolation=cv.INTER_LANCZOS4)
    dll.mend(*ptr(raw, up, m), ct.c_float(sun), ct.c_float(sx), ct.c_float(sy))
    # Match broad cloud brightness without replacing fine plate detail.
    if original is not None:
        for source, target in zip(planes(original), planes(raw)):
            delta = cv.subtract(target, source, dtype=cv.CV_16S)
            low = cv.resize(cv.resize(delta, (270, 480), interpolation=cv.INTER_AREA), source.shape[::-1])
            cv.add(source, low, dst=target, dtype=cv.CV_16U)
            np.clip(target, 64, 940 if source.shape[1] == 2160 else 960, out=target)


def planes(raw):
    return raw[0], *raw[1].reshape(2, 3840, 1080)


def references(film, start, frames):
    needed = set(frames) - {670, 671}
    if not needed:
        return {}
    first, last = min(needed), max(needed)
    flags = ("in_range=tv:out_range=pc" if start in (932, 1092, 6960, 7056)
             else "flags=accurate_rnd+full_chroma_int+full_chroma_inp")
    cmd = ff + ["-ss", str(max(0, first / 60 - .002)), "-i", film,
                "-vf", "scale=in_color_matrix=bt709:" + flags,
                "-frames:v", str(last-first+1), "-pix_fmt", "rgb24",
                "-threads", "1", "-f", "rawvideo", "-"]
    refs = {}
    with sp.Popen(cmd, stdout=sp.PIPE) as process:
        for n in range(first, last + 1):
            data = process.stdout.read(1920 * 1080 * 3)
            if n in needed:
                refs[n] = np.frombuffer(data, "u1").reshape(1920, 1080, 3)
        if process.wait():
            raise RuntimeError("Reference decode failed")
    return refs


def encode(film, key, start, end, frames):
    target = new / f"{key}-422.mp4"
    refs = references(film, start, frames)
    params = ("pools=none:frame-threads=1:wpp=0:log-level=error:keyint=120:"
              "bframes=0:rc-lookahead=0:colorprim=9:transfer=18:colormatrix=9:range=limited")
    read = ff + ["-i", old / target.name, "-pix_fmt", "yuv422p10le",
                 "-threads", "1", "-f", "rawvideo", "-"]
    with tempfile.TemporaryDirectory(dir=new) as folder:
        tmp = Path(folder) / target.name
        low = Path(folder) / f"{key}-420.mp4"
        write = ff + ["-f", "rawvideo", "-pix_fmt", "yuv422p10le", "-s", "2160x3840",
                      "-r", "60", "-i", "-", "-vf", rawtags, "-c:v", "libx265",
                      "-profile:v", "main422-10", "-preset", "ultrafast", "-b:v", "175M",
                      "-threads", "1", "-x265-params", params, *tags, tmp]
        with sp.Popen(read, stdout=sp.PIPE) as dec, sp.Popen(write, stdin=sp.PIPE) as enc:
            raw = np.empty((2, 3840, 2160), "u2")
            for n in range(start, end):
                if dec.stdout.readinto(raw) != raw.nbytes:
                    raise EOFError(f"Short master at picture {n}")
                if n == 668:
                    neighbour = raw.copy()
                if n in (670, 671):
                    for plane, prev in zip(planes(raw), planes(neighbour)):
                        plane[2550:2980] = prev[2550:2980]
                elif n in refs:
                    patch(n, raw, refs[n])
                enc.stdin.write(memoryview(raw).cast("B"))
            enc.stdin.close()
            if enc.wait() or dec.wait():
                raise RuntimeError(f"Encoding failed for {key}")
        if count(tmp) != end - start:
            raise ValueError(key)
        phone(tmp, low)
        tmp.replace(target)
        low.replace(new / low.name)


def main():
    global dll
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts", nargs="*", help="Only rebuild these start-end keys")
    parser.add_argument("--join", action="store_true", help="Join existing repairs without encoding")
    args = parser.parse_args()
    film = Path(os.environ["FILM"]).resolve(strict=True)
    new.mkdir(exist_ok=True)
    if not args.join:
        dll = ct.CDLL(str(base / "mend.dylib"))
        dll.init()
        dll.mend.restype = None
    with (night / "sources.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            if row["decision"] in ("original", "small opening") or row["decision"].startswith("mismatch"):
                records[int(row["picture"])].update(row["subject"].split(", "))

    streams = {"422": [], "420": []}
    cursor = 0
    for meta in sorted(old.glob("????-????.json")):
        key = meta.stem
        a, b = map(int, key.split("-"))
        if a != cursor or b <= a or 668 < a <= 671:
            raise ValueError(f"Invalid part boundary at {a}")
        cursor = b
        frames = [n for n in range(a, b) if wanted(n)]
        if frames and not args.join and (not args.parts or key in args.parts):
            encode(film, key, a, b, frames)
        if args.join:
            for fmt, parts in streams.items():
                path = (new if frames else old) / f"{key}-{fmt}.mp4"
                if count(path) != b-a:
                    raise ValueError(path)
                parts.append((path, b-a))
    if cursor != 7280:
        raise ValueError("Incomplete first pass")
    if args.join:
        for fmt, parts in streams.items():
            join(parts, film, 0, cursor, night / f"revised-{fmt}.mp4")


if __name__ == "__main__":
    main()
