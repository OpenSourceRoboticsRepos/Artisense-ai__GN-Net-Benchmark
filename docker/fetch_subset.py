"""Extract a tiny subset of the 44 GB GN-Net benchmark zip via HTTP range requests.

Only the files needed by example.py (episode 0 cam 0 img 10 <-> episode 3 cam 4 img 14)
plus one same-weather pair are pulled (~6 MB), keeping the GNNET_BENCHMARK_PUBLIC layout.
Usage: python fetch_subset.py <out_dir>
"""
import os
import sys
from remotezip import RemoteZip

URL = os.environ.get("GNNET_ZIP_URL",
                     "https://webshare.cvg.cit.tum.de/g/gn-net-benchmark/gnnet_benchmark_v1.4.zip")
ROOT = "GNNET_BENCHMARK_PUBLIC/carla_training_validation/all_weathers/"
WANT = []
for ep in ("episode_000", "episode_003"):
    WANT += [ROOT + ep + "/transforms.json", ROOT + ep + "/camera_intrinsic.json",
             ROOT + ep + "/CoarseDepths/10.txt"]
# (episode, camera, index) images used by the demo
for ep, cam, idx in [(0, 0, 10), (3, 4, 14), (0, 0, 14)]:
    for kind in ("CameraRGB", "CameraDepth"):
        WANT.append(ROOT + "episode_{:03d}/{}{}/image_{:05d}.png".format(ep, kind, cam, idx))

out = sys.argv[1] if len(sys.argv) > 1 else "."
with RemoteZip(URL) as z:
    total = 0
    for name in WANT:
        z.extract(name, out)
        total += z.getinfo(name).file_size
        print("[fetch] " + name)
print("[fetch] %d files, %.1f MB" % (len(WANT), total / 1e6))
