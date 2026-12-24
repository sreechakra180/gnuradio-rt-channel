"""Ray-traced multipath channel: filter design, calibration and a NumPy reference. No GNU Radio import.

A channel is a list of paths (a, tau, fd): complex gain, delay in seconds, Doppler shift in Hz.
    y(t) = sum_p a_p exp(j 2 pi fd_p t) x(t - tau_p)
"""
import json, pathlib
import numpy as np

HALF = 16                 # half length of the fractional-delay filter, samples
BETA = 6.0                # Kaiser window; keeps the error below -50 dB for |f| <= 0.4 fs


def load_paths(path):
    d = json.loads(pathlib.Path(path).read_text())
    return [(complex(*p["a"]), p["tau_s"], p["doppler_hz"]) for p in d["paths"]]


def normalize(paths):
    """Removes the bulk delay and scales the total power to 1, as a channel emulator needs."""
    t0 = min(p[1] for p in paths)
    g = np.sqrt(sum(abs(p[0]) ** 2 for p in paths))
    return [(a / g, tau - t0, fd) for a, tau, fd in paths]


def path_taps(a, tau, fs, length):
    """Windowed-sinc delay of tau*fs + HALF samples, scaled by a."""
    n = np.arange(length)
    d = tau * fs + HALF
    x = (n - d) / (HALF + 1)
    w = np.where(np.abs(x) < 1, np.i0(BETA * np.sqrt(np.clip(1 - x**2, 0, 1))) / np.i0(BETA), 0)
    return a * np.sinc(n - d) * w


def bank(paths, fs):
    """One FIR per path, all of equal length, plus the Doppler rotation per sample in radians."""
    length = int(np.ceil(max(p[1] for p in paths) * fs)) + 2 * HALF + 1
    return [(path_taps(a, tau, fs, length), 2 * np.pi * fd / fs) for a, tau, fd in paths]


def impulse_response(paths, fs):
    """h[l] at t = 0: the taps to use when Doppler is ignored."""
    return sum(t for t, _ in bank(paths, fs))


def apply(x, paths, fs, cfo=0.0):
    """Reference for the GNU Radio block, noise-free. cfo is in cycles per sample."""
    n = np.arange(len(x))
    y = sum(np.convolve(x, t)[:len(x)] * np.exp(1j * w * n) for t, w in bank(paths, fs))
    return y * np.exp(2j * np.pi * cfo * n)


def noise_voltage(snr_db, signal_power, paths, fs):
    """channel_model adds complex noise whose total variance is noise_voltage^2.
    signal_power is the mean input power of a spectrally flat signal."""
    gain = sum(np.sum(np.abs(t) ** 2) for t, _ in bank(paths, fs)) if any(p[2] for p in paths) \
        else np.sum(np.abs(impulse_response(paths, fs)) ** 2)
    return float(np.sqrt(signal_power * gain / 10 ** (snr_db / 10)))
