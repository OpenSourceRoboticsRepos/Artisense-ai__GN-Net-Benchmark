"""Headless GN-Net benchmark demo.

1. Runs the upstream example.py unchanged (its hard-coded benchmark path is a symlink
   in the image; cv2.imshow/waitKey are redirected to an image file).
2. Recomputes the example pair with ground-truth depths and with Stereo-DSO coarse depths,
   plus a same-weather pair, and checks geometric consistency:
   - forward/backward depth reprojection error (the benchmark's own <= 2 px criterion)
   - epipolar error of every match w.r.t. the relative pose from transforms.json
   - photometric consistency (same-weather pair) vs random pixel pairing
   - DSO depth vs CARLA ground-truth depth at the DSO points.
Prints "[demo] RESULT: PASS|FAIL".
"""
import os
import random
import runpy
import sys

import cv2
import numpy as np
from numpy.linalg import inv

REPO = os.environ.get("GNNET_REPO", "/opt/gnnet")
OUT = os.environ.get("GNNET_OUT", "/out")
BENCH = os.environ.get("GNNET_DATA", "/data/GNNET_BENCHMARK_PUBLIC")
sys.path.insert(0, REPO)
os.makedirs(OUT, exist_ok=True)

_shown = {}


def _imshow(name, img):
    path = os.path.join(OUT, _shown.get("file", "example_matches.png"))
    cv2.imwrite(path, img)
    print("[demo] cv2.imshow('%s') -> %s %s" % (name, path, img.shape))


cv2.imshow = _imshow
cv2.waitKey = lambda *a, **k: -1

from generate_matches import (generate_matches_carla, ImageIndex, load_data,  # noqa: E402
                              transfer_coordinate)
from display_matches import display_correspondences  # noqa: E402

random.seed(0)
np.random.seed(0)

print("[demo] === 1. upstream example.py (unchanged) ===")
os.chdir(REPO)
runpy.run_path(os.path.join(REPO, "example.py"), run_name="__main__")

carla = os.path.join(BENCH, "carla_training_validation")
fold = os.path.join(carla, "all_weathers")


def skew(t):
    return np.array([[0, -t[2], t[1]], [t[2], 0, -t[0]], [-t[1], t[0], 0]])


def epipolar_err(m, K, T12):
    """Distance (px) of x2 to the epipolar line of x1; T12 maps cam1 -> cam2 coords.
    (By construction ~0 for poses-derived matches: checks pose/intrinsics bookkeeping.)"""
    R, t = T12[:3, :3], T12[:3, 3]
    F = inv(K).T @ skew(t) @ R @ inv(K)
    x1 = np.c_[m[:, 0:2], np.ones(len(m))]
    x2 = np.c_[m[:, 2:4], np.ones(len(m))]
    l = x1 @ F.T
    return np.abs(np.sum(l * x2, 1)) / np.hypot(l[:, 0], l[:, 1])


def roundtrip_err(m, K, T21, depth2):
    errs = []
    for x, y, ox, oy in m:
        d = depth2[int(round(oy)), int(round(ox))]
        bx, by = transfer_coordinate(inv(K), K, T21, ox, oy, d)
        errs.append(np.hypot(bx - x, by - y))
    return np.array(errs)


def epi(i):
    return os.path.join(fold, "episode_{:03d}".format(i.episode))


ok = True
cases = [("cross-weather ep0/cam0/10 -> ep3/cam4/14, GT depth", ImageIndex(0, 0, 10), ImageIndex(3, 4, 14), False),
         ("cross-weather ep0/cam0/10 -> ep3/cam4/14, DSO depth", ImageIndex(0, 0, 10), ImageIndex(3, 4, 14), True),
         ("same trajectory ep0/cam0/10 -> ep0/cam0/14, GT depth", ImageIndex(0, 0, 10), ImageIndex(0, 0, 14), False)]
print("[demo] === 2. correspondence generation + consistency checks ===")
for k, (name, i1, i2, dso) in enumerate(cases):
    random.seed(0)
    matches, img1, img2 = generate_matches_carla(carla, True, i1, i2, use_dso_depths=dso)
    _, d1, p1, K = load_data(epi(i1), i1.camera, i1.index)
    _, d2, p2, _ = load_data(epi(i2), i2.camera, i2.index)
    T12 = inv(p2) @ p1   # cam1 -> cam2 (poses are cam->world)
    T21 = inv(p1) @ p2
    ee = epipolar_err(matches, K, T12)
    rt = roundtrip_err(matches, K, T21, d2)
    base = np.linalg.norm(T12[:3, 3])
    print("[demo] %s" % name)
    print("[demo]   matches=%d  baseline=%.2f m  img=%s" % (len(matches), base, img1.shape))
    print("[demo]   epipolar err px: median=%.4f p95=%.4f max=%.4f" % (np.median(ee), np.percentile(ee, 95), ee.max()))
    print("[demo]   fwd/back reprojection err px (GT depth of img2): median=%.3f p95=%.3f frac<=2px=%.3f"
          % (np.median(rt), np.percentile(rt, 95), np.mean(rt <= 2)))
    c_ok = len(matches) >= 100 and np.median(ee) < 0.5
    if dso:
        # DSO inverse depths vs CARLA ground truth at the same pixels
        from generate_matches import load_pointcloud
        pc = load_pointcloud(os.path.join(epi(i1), "CoarseDepths", "%d.txt" % i1.index))[0]
        gt = d1[np.round(pc[:, 2]).astype(int).clip(0, d1.shape[0] - 1),
                np.round(pc[:, 1]).astype(int).clip(0, d1.shape[1] - 1)]
        rel = np.abs(pc[:, 0] - gt) / gt
        print("[demo]   DSO depth vs GT: %d points, median rel err=%.3f" % (len(pc), np.median(rel)))
    else:
        c_ok = c_ok and np.mean(rt <= 2) > 0.95
    # independent photometric check: intensity at matched pixels vs randomly paired pixels
    g1 = cv2.cvtColor(img1, cv2.COLOR_RGB2GRAY).astype(float)
    g2 = cv2.cvtColor(img2, cv2.COLOR_RGB2GRAY).astype(float)
    v1 = g1[np.round(matches[:, 1]).astype(int), np.round(matches[:, 0]).astype(int)]
    v2 = g2[np.round(matches[:, 3]).astype(int), np.round(matches[:, 2]).astype(int)]
    ph, ph_rand = np.median(np.abs(v1 - v2)), np.median(np.abs(v1 - np.random.permutation(v2)))
    print("[demo]   photometric |I1-I2| median: matched=%.1f  random pairing=%.1f" % (ph, ph_rand))
    if i1.episode == i2.episode:  # same weather: matched pixels must look alike
        c_ok = c_ok and ph < 0.5 * ph_rand
    print("[demo]   -> %s" % ("ok" if c_ok else "FAIL"))
    ok = ok and c_ok
    _shown["file"] = "matches_%d.png" % k
    random.seed(1)
    display_correspondences(img1, img2, matches, 20)

np.savetxt(os.path.join(OUT, "matches_example_gt.txt"),
           generate_matches_carla(carla, True, ImageIndex(0, 0, 10), ImageIndex(3, 4, 14))[0], fmt="%.3f")
print("[demo] outputs: %s" % sorted(os.listdir(OUT)))
print("[demo] RESULT: %s" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
