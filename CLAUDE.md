# CLAUDE.md

## What this is
Benchmark tooling for "GN-Net: The Gauss-Newton Loss for Multi-Weather Relocalization"
(von Stumberg, Wenzel, Khan, Cremers, RA-L 2020). It does **not** contain the GN-Net network
or its training; it only generates ground-truth pixel correspondences between images of the
multi-weather CARLA sequences of the GN-Net benchmark (data: https://vision.in.tum.de/gn-net,
`gnnet_benchmark_v1.4.zip`, 44 GB).

## Files
- `generate_matches.py`: `generate_matches_carla(benchmark_folder, all_weathers, idx1, idx2, use_dso_depths)`.
  Loads RGB, CARLA depth PNG (24-bit encoded, 1000 m far plane), pose (`transforms.json`, cam->world 4x4
  per camera) and intrinsics. GT mode: samples up to 2000 high-gradient pixels (Sobel > 10) of img1,
  projects with depth1 into img2, keeps them if the back-projection with depth2 lands within 2 px
  (occlusion check). DSO mode: projects the Stereo-DSO points in `CoarseDepths/<idx>.txt`
  (level, u, v, inverse depth) without occlusion check. Returns `[x, y, x', y']` rows.
- `display_matches.py`: draws N random matches as coloured squares, `cv2.imshow` (needs a display).
- `example.py`: ep0/cam0/img10 vs ep3/cam4/img14 (same trajectory, different weather; episodes with
  equal `episode % 3` share a trajectory). Benchmark path hard-coded to
  `/media/lukas/storage04/benchmarkpublic/GNNET_BENCHMARK_PUBLIC`.

## Dependencies
Python 3 with opencv, scipy==1.1.0 (README pin, needs Python <= 3.7), scikit-image, numpy.

## Docker (replication, not upstream)
- `Dockerfile`: python:3.7-slim-bullseye, numpy 1.17.5, scipy 1.1.0, scikit-image 0.16.2,
  opencv-python-headless 4.5.5.64. At build time `docker/fetch_subset.py` pulls 12 files (~6 MB)
  out of the 44 GB zip with HTTP range requests (remotezip) into `/data`, and symlinks the
  hard-coded path of `example.py` to it.
- `docker/run_demo.py` (default CMD): runs `example.py` unchanged with `cv2.imshow` redirected to
  `/out/*.png`, then GT-depth, DSO-depth and same-weather pairs with checks (match count,
  forward/backward reprojection, epipolar error, DSO-vs-GT depth, photometric consistency),
  printing `[demo] RESULT: PASS|FAIL`.

```
docker build --progress=plain -t osrr/artisense-ai__gn-net-benchmark:demo .
docker run --rm --name osrr_gnnet -v $PWD/out:/out osrr/artisense-ai__gn-net-benchmark:demo
```
CPU only, ~5 s runtime. No GPU, no ROS.

<!-- osrr-prebuilt-image -->
- Prebuilt image (instead of building): the fork's GitHub Actions workflow (`.github/workflows/osrr-docker.yml`)
  builds this Dockerfile on every push to `osrr-replication` and publishes it as a public package (linux/amd64):
  `docker pull ghcr.io/opensourceroboticsrepos/artisense-ai__gn-net-benchmark:demo`
  `docker tag ghcr.io/opensourceroboticsrepos/artisense-ai__gn-net-benchmark:demo osrr/artisense-ai__gn-net-benchmark:demo`
  then use the same `docker run` command as above. The demo itself still runs locally (data/GPU as noted above).
