import numpy as np, pytest
gr = pytest.importorskip("gnuradio.gr")
from gnuradio import blocks
import channel_math as cm
from rt_channel import rt_channel
from test_math import FS, PATHS

SKIP = rt_channel.RESAMPLER_ADVANCE


def run(x, **kw):
    tb = gr.top_block()
    src, ch, snk = blocks.vector_source_c(np.asarray(x, np.complex64).tolist()), rt_channel(kw.pop("paths", PATHS), FS, **kw), blocks.vector_sink_c()
    tb.connect(src, ch, snk); tb.run()
    return np.array(snk.data())


def noise(n, seed=0):
    r = np.random.default_rng(seed)
    return (r.standard_normal(n) + 1j * r.standard_normal(n)) / np.sqrt(2)


def test_matches_numpy_reference():
    """Multipath and per-path Doppler, sample by sample. Tolerance is float32 accumulation over 20k samples."""
    x = noise(20_000); y = run(x)
    ref = cm.apply(x, PATHS, FS)[SKIP:SKIP + len(y)]
    assert len(y) > 19_900 and np.abs(y - ref).max() < 1e-3


def test_impulse_response_and_latency():
    x = np.zeros(200); x[50] = 1
    y = run(x, paths=[(1.0, 0.0, 0.0), (0.5j, 10 / FS, 0.0)])
    lat = cm.HALF - SKIP
    assert abs(y[50 + lat] - 1) < 1e-4 and abs(y[60 + lat] - 0.5j) < 1e-4
    assert np.abs(np.delete(y, [50 + lat, 60 + lat])).max() < 1e-4


def test_power_delay_profile_by_sounding():
    """Estimate h by correlating a white probe with the output, as a channel sounder does."""
    static = [(a, tau, 0.0) for a, tau, _ in PATHS]
    x = noise(400_000, 1); y = run(x, paths=static)
    h = cm.impulse_response(static, FS)
    est = np.array([np.vdot(x[SKIP + 100 - l:SKIP + 100 - l + 390_000], y[100:390_100]) for l in range(len(h))]) / 390_000
    assert np.abs(est - h).max() < 5 / np.sqrt(390_000)        # 5 sigma of the correlation estimate


@pytest.mark.parametrize("cfo", [0.01, -0.003])
def test_frequency_offset(cfo):
    y = run(np.ones(20_000), paths=[(1.0, 0.0, 0.0)], freq_offset=cfo)[200:]
    got = np.angle(np.sum(y[1:] * np.conj(y[:-1]))) / (2 * np.pi)
    assert got == pytest.approx(cfo, abs=1e-6)


@pytest.mark.parametrize("snr", [0, 10, 25])
def test_snr_calibration(snr):
    x = noise(400_000, 2)
    clean = run(x)
    noisy = run(x, noise_voltage=cm.noise_voltage(snr, 1.0, PATHS, FS), seed=3)
    n = min(len(clean), len(noisy))
    got = 10 * np.log10(np.mean(np.abs(clean[500:n]) ** 2) / np.mean(np.abs(noisy[500:n] - clean[500:n]) ** 2))
    assert got == pytest.approx(snr, abs=0.2)
