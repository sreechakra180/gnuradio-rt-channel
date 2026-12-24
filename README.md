# Ray-traced multipath channel block for GNU Radio

<!-- demo:start -->
[![Watch the demo of GNU Radio Ray-Traced Channel](https://sreechakra180.github.io/project-videos/gnuradio-rt-channel/thumb.jpg)](https://sreechakra180.github.io/project-videos/gnuradio-rt-channel/)

**[Watch the video](https://sreechakra180.github.io/project-videos/gnuradio-rt-channel/)** (0:56, AI voice) · [Google Drive](https://drive.google.com/file/d/1_D0U2kNJ0wsCnvjPkRRzeTi99KGo5YY-/view) · **[MP4 file](https://sreechakra180.github.io/project-videos/gnuradio-rt-channel/video.mp4)**
<!-- demo:end -->

A Python hierarchical block for GNU Radio 3.10 that plays a ray-traced channel: per-path fractional delay, complex gain and
Doppler, then frequency offset and calibrated noise.

![Measured impulse response](results/impulse_response.png)

The Munich channel comes from [wireless-channel-lab](https://github.com/sreechakra180/wireless-channel-lab)'s ray tracer (7 paths, 757 ns). Blue dots were measured by sending noise through the running
flowgraph and correlating.

## Results
| Check | Result |
|---|---|
| NumPy model against closed form, 5 frequencies | within -50 dB |
| GNU Radio against NumPy, 20,000 samples with 3 Doppler shifts | within 1e-3 per sample |
| SNR requested 0 / 10 / 20 / 30 dB | measured 0.02 / 9.95 / 20.02 / 30.03 dB |
| Sounded impulse response error | -40.5 dB, which is the noise floor of a 600,000-sample correlation |

16 tests pass in the GNU Radio container; the 8 that need only NumPy also pass on the host.

## Use
```python
import channel_math as cm
from rt_channel import rt_channel
paths = cm.normalize(cm.load_paths("data/munich_paths.json"))
nv = cm.noise_voltage(snr_db=15, signal_power=1.0, paths=paths, fs=20e6)
block = rt_channel(paths, samp_rate=20e6, noise_voltage=nv)
```

## Reproduce
```
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # Linux and macOS: .venv/bin/pip
docker build -t ece-sdr docker/sdr
python run_all_checks.py
```

## Limits
- The block adds 13 samples of latency (`latency()`), and keeps |f| <= 0.4 fs accurate. Beyond that the delay filters degrade.
- Path gains and delays are fixed; only the phases move. A receiver that travels far needs a new trace.
- `channel_model`'s noise power is accurate to about 1 % (0.05 dB).
- The GRC block description is written but has not been opened in the GUI: **PENDING_EXTERNAL_TOOL**.
- SNR calibration assumes a spectrally flat signal. A narrowband signal sees the channel gain at its own frequency.

Latest run of every check: [VERIFICATION_REPORT.md](VERIFICATION_REPORT.md). Tool versions are fixed in the Dockerfile and `requirements.txt`.
