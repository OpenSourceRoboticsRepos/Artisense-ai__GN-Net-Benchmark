# GN-Net Benchmark (RAL 2020) - headless replication image.
#
# Generates pixel correspondences for the multi-weather CARLA sequences of the GN-Net
# benchmark (example.py / generate_matches.py / display_matches.py). No network/training.
# At build time ~6 MB of the 44 GB benchmark zip (vision.in.tum.de/gn-net) are extracted
# with HTTP range requests (docker/fetch_subset.py).
#
# Build:  docker build --progress=plain -t osrr/artisense-ai__gn-net-benchmark:demo .
# Run:    docker run --rm --name osrr_gnnet -v $PWD/out:/out osrr/artisense-ai__gn-net-benchmark:demo
#   -> runs upstream example.py (cv2.imshow redirected to /out/example_matches.png), then
#      GT-depth / DSO-depth / same-weather pairs with epipolar + reprojection checks,
#      ends with "[demo] RESULT: PASS|FAIL".
FROM python:3.7-slim-bullseye

ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
# versions of the repo era (README pins scipy==1.1.0, which needs Python <= 3.7)
# opencv-python-headless 4.5.5 (4.2 wheels still link libgthread/glib)
RUN pip install numpy==1.17.5 scipy==1.1.0 scikit-image==0.16.2 \
        opencv-python-headless==4.5.5.64 remotezip==0.12.3

COPY docker/fetch_subset.py /opt/fetch_subset.py
RUN python /opt/fetch_subset.py /data && du -sh /data \
 && mkdir -p /media/lukas/storage04/benchmarkpublic \
 && ln -s /data/GNNET_BENCHMARK_PUBLIC /media/lukas/storage04/benchmarkpublic/GNNET_BENCHMARK_PUBLIC

COPY *.py /opt/gnnet/
COPY docker/run_demo.py /opt/gnnet/docker/run_demo.py
WORKDIR /opt/gnnet
CMD ["python", "/opt/gnnet/docker/run_demo.py"]
