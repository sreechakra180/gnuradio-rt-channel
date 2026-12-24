"""NumPy-only tests: these run without GNU Radio."""
import numpy as np, pytest
import channel_math as cm

FS = 20e6
PATHS = [(0.8 + 0j, 0.0, 0.0), (0.3 - 0.4j, 137e-9, 210.0), (0.2j, 480e-9, -900.0)]


@pytest.mark.parametrize("f", [-0.4, -0.13, 0.0, 0.25, 0.4])
def test_tone_matches_closed_form(f):
    """A tone through the channel has an exact answer that involves no filter at all."""
    n = np.arange(4000)
    y = cm.apply(np.exp(2j * np.pi * f * n), PATHS, FS)[1000:]
    t = n[1000:]
    want = sum(a * np.exp(2j * np.pi * (fd * t / FS + f * (t - cm.HALF - tau * FS))) for a, tau, fd in PATHS)
    assert np.sqrt(np.mean(np.abs(y - want) ** 2) / np.mean(np.abs(want) ** 2)) < 10 ** (-50 / 20)


def test_integer_delay_is_a_single_tap():
    h = cm.impulse_response([(1j, 5 / FS, 0.0)], FS)
    assert h[cm.HALF + 5] == pytest.approx(1j) and np.abs(np.delete(h, cm.HALF + 5)).max() < 1e-12


def test_normalize():
    p = cm.normalize([(3, 1e-6, 5.0), (4j, 2e-6, 0.0)])
    assert sum(abs(a) ** 2 for a, *_ in p) == pytest.approx(1) and p[0][1] == 0 and p[1][1] == pytest.approx(1e-6)


def test_wrong_delay_is_detected():
    """Negative test: half a sample of delay error must be far outside the tolerance used above."""
    n = np.arange(4000); x = np.exp(2j * np.pi * 0.25 * n)
    bad = [(a, tau + 0.5 / FS, fd) for a, tau, fd in PATHS]
    e = (cm.apply(x, PATHS, FS) - cm.apply(x, bad, FS))[1000:]
    assert np.sqrt(np.mean(np.abs(e) ** 2)) > 0.1
