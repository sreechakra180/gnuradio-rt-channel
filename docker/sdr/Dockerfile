# GNU Radio 3.10 toolchain, headless
FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
      gnuradio python3-numpy python3-scipy python3-matplotlib python3-pytest \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /work
