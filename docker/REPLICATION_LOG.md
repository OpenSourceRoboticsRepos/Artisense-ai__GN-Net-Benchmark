---
venue: RAL
year: 2020
repo: Artisense-ai__GN-Net-Benchmark
url: https://github.com/Artisense-ai/GN-Net-Benchmark
commit: af16e46
paper: "GN-Net: The Gauss-Newton Loss for Multi-Weather Relocalization"
languages: Python
ros: none
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, docker/fetch_subset.py, docker/run_demo.py
base_image: python:3.7-slim-bullseye
gpu_required: "no"
data: downloaded 12 files (6.3 MB) extracted by HTTP range requests from gnnet_benchmark_v1.4.zip (44 GB, vision.in.tum.de/gn-net)
demo: runs upstream example.py headless (cv2.imshow -> PNG) plus GT-depth, DSO-depth and same-weather CARLA pairs with geometric/photometric consistency checks
run_command: docker build --progress=plain -t osrr/artisense-ai__gn-net-benchmark:demo . && docker run --rm --name osrr_gnnet -v $PWD/out:/out osrr/artisense-ai__gn-net-benchmark:demo
result: success
result_detail: "example.py pair (ep0/cam0/10 sunny -> ep3/cam4/14 rain): 2000 GT matches, fwd/back reproj median 0.08 px (100% <= 2 px); DSO mode 5117 matches, DSO depth median rel err 4%; same-weather photometric err 4 vs 21 random; visualization saved; RESULT: PASS"
fixes: remote partial extraction of the 44 GB zip (remotezip); symlink for example.py's hard-coded /media/lukas path; cv2.imshow/waitKey redirected to files; Python 3.7 for scipy==1.1.0; opencv-python-headless 4.5.5 instead of 4.2 (libgthread missing, apt security mirror 404)
image_size: 605 MB
build_minutes: 2
work_minutes: 20
date: "2026-12-05"
---

## Summary
The repository is only the GN-Net benchmark tooling: it generates ground-truth pixel correspondences between images of the multi-weather CARLA sequences (from ground-truth depth + poses, or from Stereo-DSO coarse depths). No network and no training are involved. The benchmark zip is still online (44 GB) and supports HTTP range requests, so the Docker build extracts only the 12 files (6.3 MB) needed. The upstream `example.py` runs unchanged and headless, and the correspondences pass several independent consistency checks.

## Repository
- `generate_matches.py`: correspondence generation (`generate_matches_carla`), with up to 2000 high-gradient pixels, depth projection and a 2 px forward/backward occlusion check, or DSO point projection.
- `display_matches.py`: draws 20 random matches with `cv2.imshow`.
- `example.py`: ep0/cam0/img10 vs ep3/cam4/img14 (same trajectory, different weather). The benchmark path is hard-coded.
- The README pins `scipy==1.1.0`. There are no Docker files and no tests.

## Steps
1. Project page https://vision.in.tum.de/gn-net links `webshare/g/gn-net-benchmark/gnnet_benchmark_v1.4.zip`, which redirects to webshare.cvg.cit.tum.de: HTTP 200, 43,943,728,230 bytes, `accept-ranges: bytes`. The directory listing is 403.
2. Read the zip central directory remotely with `remotezip` (262,517 entries). Layout: `GNNET_BENCHMARK_PUBLIC/carla_training_validation/all_weathers/episode_00{0..8}/{CameraRGB0-5,CameraDepth0-5,CameraSemSeg0-5,CoarseDepths,transforms.json,camera_intrinsic.json}`, plus `oxford/` and `carla_testset/`.
3. `docker/fetch_subset.py` extracts transforms.json, camera_intrinsic.json and CoarseDepths/10.txt for episodes 0 and 3, plus RGB and depth for (0,0,10), (3,4,14) and (0,0,14). Total: 6.3 MB, about 20 s at build time.
4. `Dockerfile`: python:3.7-slim-bullseye, because scipy 1.1.0 has no wheels for Python 3.8 or later. It symlinks `/media/lukas/storage04/benchmarkpublic/GNNET_BENCHMARK_PUBLIC` to `/data/...` so that `example.py` runs unmodified.
5. First run: `ImportError: libgthread-2.0.so.0` (opencv-python-headless 4.2.0.34 wheel). Adding `libglib2.0-0` via apt failed with `404 Not Found ... debian-security ... libglib2.0-0_2.66.8-1+deb11u8`. Switched to opencv-python-headless 4.5.5.64 with numpy 1.17.5, which needs no system libraries.
6. `docker/run_demo.py` monkeypatches `cv2.imshow`/`waitKey` to write PNGs and runs `example.py` through `runpy`. It then recomputes three pairs and checks them:
   - match count;
   - epipolar error, which only checks pose and intrinsics bookkeeping (it is about 0 by construction);
   - forward/backward reprojection with img2's ground-truth depth;
   - DSO inverse depth vs CARLA ground-truth depth;
   - photometric consistency vs random pixel pairing.
   The epipolar error was 0 by construction, so the photometric check was added as a non-tautological test.

## Result
```
[demo] === 1. upstream example.py (unchanged) ===
[demo] cv2.imshow('Correspondences') -> /out/example_matches.png (512, 1024, 3)
[demo] === 2. correspondence generation + consistency checks ===
[demo] cross-weather ep0/cam0/10 -> ep3/cam4/14, GT depth
[demo]   matches=2000  baseline=2.49 m  img=(512, 512, 3)
[demo]   epipolar err px: median=0.0000 p95=0.0000 max=0.0000
[demo]   fwd/back reprojection err px (GT depth of img2): median=0.079 p95=0.547 frac<=2px=1.000
[demo]   photometric |I1-I2| median: matched=19.0  random pairing=27.0
[demo]   -> ok
[demo] cv2.imshow('Correspondences') -> /out/matches_0.png (512, 1024, 3)
[demo] cross-weather ep0/cam0/10 -> ep3/cam4/14, DSO depth
[demo]   matches=5117  baseline=2.49 m  img=(512, 512, 3)
[demo]   epipolar err px: median=0.0000 p95=0.0000 max=0.0000
[demo]   fwd/back reprojection err px (GT depth of img2): median=1.024 p95=25.118 frac<=2px=0.648
[demo]   DSO depth vs GT: 8657 points, median rel err=0.040
[demo]   photometric |I1-I2| median: matched=26.0  random pairing=38.0
[demo]   -> ok
[demo] cv2.imshow('Correspondences') -> /out/matches_1.png (512, 1024, 3)
[demo] same trajectory ep0/cam0/10 -> ep0/cam0/14, GT depth
[demo]   matches=2000  baseline=1.77 m  img=(512, 512, 3)
[demo]   epipolar err px: median=0.0000 p95=0.0000 max=0.0000
[demo]   fwd/back reprojection err px (GT depth of img2): median=0.022 p95=0.301 frac<=2px=1.000
[demo]   photometric |I1-I2| median: matched=4.0  random pairing=21.0
[demo]   -> ok
[demo] cv2.imshow('Correspondences') -> /out/matches_2.png (512, 1024, 3)
[demo] outputs: ['example_matches.png', 'matches_0.png', 'matches_1.png', 'matches_2.png', 'matches_example_gt.txt']
[demo] RESULT: PASS
```
Match visualization of the upstream example: `/data/ecervera/replication_scratch/Artisense-ai__GN-Net-Benchmark/out/example_matches.png` (sunny ep0 cam0 on the left, rainy ep3 cam4 on the right; the 20 markers land on the same tree, house and road features). Visualizations for the other pairs are in `/data/ecervera/replication_scratch/Artisense-ai__GN-Net-Benchmark/out/matches_{0,1,2}.png`. The 2000 example matches are in `/data/ecervera/replication_scratch/Artisense-ai__GN-Net-Benchmark/out/matches_example_gt.txt`.

## How to reproduce
```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/Artisense-ai__GN-Net-Benchmark.git
cd Artisense-ai__GN-Net-Benchmark
docker build --progress=plain -t osrr/artisense-ai__gn-net-benchmark:demo .
docker run --rm --name osrr_gnnet -v $PWD/out:/out osrr/artisense-ai__gn-net-benchmark:demo
```
Build log: `/data/ecervera/replication_scratch/Artisense-ai__GN-Net-Benchmark/build.log`.

## Limitations / notes
- Only the correspondence tooling exists in this repo. The GN-Net network, its training and the relocalization evaluation (the paper's main results) are not released here, so the paper's numbers are not reproduced.
- Only 3 image pairs from the CARLA training/validation split were used. The Oxford and CARLA test-set data were not touched.
- DSO-mode matches have no occlusion check upstream. Only 65% of them pass the 2 px forward/backward test with ground-truth depth, which is expected for raw DSO points, so this mode is not gated on that test.
- The photometric gap is small in the cross-weather pairs (19 vs 27), as expected under weather changes. It is gated only for the same-weather pair (4 vs 21).
- The build depends on the TUM webshare staying online (`GNNET_ZIP_URL` can override the URL).
- CPU only, about 5 s runtime. No GPU path is needed.
