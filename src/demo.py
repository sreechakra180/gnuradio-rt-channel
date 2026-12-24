"""Sounds the ray-traced channel through GNU Radio and compares what is measured with what was asked for."""
import json, pathlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from gnuradio import blocks, gr
import channel_math as cm
from rt_channel import rt_channel

ROOT, FS, N = pathlib.Path(__file__).resolve().parents[1], 20e6, 600_000
paths = cm.normalize(cm.load_paths(ROOT / "data/munich_paths.json"))
static = [(a, t, 0.0) for a, t, _ in paths]


def run(x, p, **kw):
    tb = gr.top_block(); s, c, k = blocks.vector_source_c(x.astype(np.complex64).tolist()), rt_channel(p, FS, **kw), blocks.vector_sink_c()
    tb.connect(s, c, k); tb.run()
    return np.array(k.data())


r = np.random.default_rng(0); x = (r.standard_normal(N) + 1j * r.standard_normal(N)) / np.sqrt(2)
h = cm.impulse_response(static, FS); adv = rt_channel.RESAMPLER_ADVANCE; m = N - 500
clean = run(x, static)
est = np.array([np.vdot(x[adv + 100 - l:adv + 100 - l + m], clean[100:100 + m]) for l in range(len(h))]) / m
rows = []
for snr in (0, 10, 20, 30):
    y = run(x, static, noise_voltage=cm.noise_voltage(snr, 1.0, static, FS), seed=snr + 1); n = min(len(y), len(clean))
    rows.append([snr, round(float(10 * np.log10(np.mean(abs(clean[100:n]) ** 2) / np.mean(abs(y[100:n] - clean[100:n]) ** 2))), 3)])
res = {"sample_rate_hz": FS, "paths": len(paths), "taps": len(h), "samples": N,
       "impulse_response_error_db": round(float(10 * np.log10(np.sum(abs(est - h) ** 2) / np.sum(abs(h) ** 2))), 1),
       "snr_requested_vs_measured_db": rows}
(ROOT / "results/channel.json").write_text(json.dumps(res, indent=2) + "\n"); print(json.dumps(res))
t = (np.arange(len(h)) - cm.HALF) / FS * 1e9; db = lambda v: 20 * np.log10(np.maximum(abs(v), 1e-6))
fig, ax = plt.subplots(figsize=(8, 4), constrained_layout=True)
ax.plot(t, db(h), color="#222", lw=1.4, label="designed taps"); ax.plot(t, db(est), "o", ms=4, color="#2a78d6", label="measured through GNU Radio")
ax.plot([1e9 * p[1] for p in paths], [db(p[0]) for p in paths], "x", ms=8, mew=2, color="#eb6834", label="ray-traced paths")
ax.set(xlabel="excess delay (ns)", ylabel="tap gain (dB)", ylim=(-70, 5), title="Munich scene, 3.5 GHz, 20 MS/s"); ax.grid(alpha=.25); ax.legend(frameon=False)
fig.savefig(ROOT / "results/impulse_response.png", dpi=130)
