"""Compare mean light and local transients against the SDR reference in FILM."""
import argparse
import csv
import os
import subprocess as sp
from collections import deque
from contextlib import ExitStack
from pathlib import Path

import cv2 as cv
import numpy as np

cv.setNumThreads(1)
LUMA = np.float32([.2126, .7152, .0722])
TO_709 = np.float32([[1.660491, -.587641, -.072850],
                     [-.124550, 1.132900, -.008349],
                     [-.018151, -.100579, 1.118730]])


def decoder(path, start, length, hdr):
    matrix, fmt = ("bt2020", "rgb48le") if hdr else ("bt709", "rgb24")
    scale = f"scale=108:192:flags=area:in_color_matrix={matrix}:in_range=tv:out_range=pc"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "1",
           "-filter_threads", "1", "-ss", str(max(0, start / 60 - .002)), "-i", path,
           "-frames:v", str(length), "-vf", scale, "-pix_fmt", fmt,
           "-threads", "1", "-f", "rawvideo", "-"]
    return sp.Popen(cmd, stdout=sp.PIPE)


def read(process, dtype):
    data = process.stdout.read(108 * 192 * 3 * np.dtype(dtype).itemsize)
    return np.frombuffer(data, dtype).reshape(192, 108, 3)


def display_light(rgb):
    signal = rgb.astype("f4") / 65535
    scene = np.where(signal <= .5, signal**2 / 3,
                     (np.exp((signal - .55991073) / .17883277) + .28466892) / 12)
    y = scene @ np.float32([.2627, .678, .0593])
    display = scene * (1000 * np.maximum(y, 1e-8)**.2)[..., None]
    return display @ TO_709.T


def blink(frames):
    # Two-picture offsets compare adjacent exposures on held 30 fps plates.
    return cv.min(cv.absdiff(frames[0], frames[2]), cv.absdiff(frames[2], frames[4])).max(2)


def compare(path, start, end, part):
    ref_frames, hdr_frames = deque(maxlen=5), deque(maxlen=5)
    length = end - start
    with ExitStack() as stack:
        ref = stack.enter_context(decoder(os.environ["FILM"], start, length, False))
        hdr = stack.enter_context(decoder(path, 0 if part else start, length, True))
        steps = csv.writer(stack.enter_context(path.with_suffix(".steps.csv").open("w", newline="")))
        blinks = csv.writer(stack.enter_context(path.with_suffix(".blinks.csv").open("w", newline="")))
        steps.writerow(["frame", "film_nits", "hdr_nits", "film_step", "hdr_step", "excess", "alert"])
        blinks.writerow(["frame", "score", "x_108", "y_192"])
        previous = None
        for n in range(start, end):
            rgb = read(ref, "u1")
            v = rgb.astype("f4") / 255
            sdr = 203 * np.where(v < .04045, v / 12.92, ((v + .055) / 1.055)**2.4)
            light = display_light(read(hdr, "<u2"))
            means = np.array([(sdr @ LUMA).mean(), (light @ LUMA).mean()])
            delta = means - previous if previous is not None else np.zeros(2)
            previous = means
            excess = delta[1] - delta[0]
            alert = abs(delta[0]) < 2.03 and abs(excess) > 2.436
            steps.writerow([n, *means, *delta, excess, int(alert)])
            if alert:
                print(n, "excess step in nits", float(excess))
            ref_frames.append(rgb)
            hdr_frames.append(np.uint8(np.clip(light / 203, 0, 1)**.4545 * 255))
            if len(ref_frames) == 5:
                score = cv.boxFilter(cv.subtract(blink(hdr_frames), blink(ref_frames)), -1, (8, 5))
                _, peak, _, (x, y) = cv.minMaxLoc(score)
                blinks.writerow([n - 2, int(peak), x, y])
        if ref.wait() or hdr.wait():
            raise RuntimeError("Video decode failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--part", metavar=("START", "END"), nargs=2, type=int,
                        help="Compare a standalone part with this half-open film range")
    args = parser.parse_args()
    start, end = args.part or (0, 7280)
    if not 0 <= start < end <= 7280:
        parser.error("Invalid frame range")
    compare(args.video, start, end, bool(args.part))
