# Ray-traced channel block for GNU Radio: research and plan

## Problem
A hardware channel emulator is expensive bench equipment. For software-defined radio work, a flowgraph block that applies a site-specific
channel does the same job at baseband.

## Background
- GNU Radio's `channels.channel_model` provides FIR taps, noise, frequency offset and timing offset, but one static impulse response.
- Ray tracers output paths, each with its own gain, delay and Doppler shift. One set of taps cannot carry per-path Doppler.

## Equations
- `y(t) = sum_p a_p exp(j 2 pi fd_p t) x(t - tau_p)`
- Fractional delay: `h[n] = a sinc(n - D) w(n - D)`, `D = tau fs + 16`, Kaiser window with beta = 6.
- `noise_voltage = sqrt(P_in * sum |h|^2 / SNR)`

## Architecture
```
in --+--> FIR(path 1) --> rotator(fd 1) --+
     +--> ...                             +--> sum --> channel_model (frequency offset, noise) --> out
     +--> FIR(path P) --> rotator(fd P) --+
```
`channel_math.py` holds all the mathematics and does not import GNU Radio, so it is tested on its own.

## Failure modes
Rounding delays to whole samples, a noise setting off by 3 dB (per component or total), hidden latency, and signals near the band edge,
where any short fractional-delay filter fails.

## Pass/fail criteria
1. NumPy model equals the closed-form response to a tone within -50 dB for |f| <= 0.4 fs.
2. GNU Radio output equals the NumPy model sample by sample within 1e-3.
3. Sounded impulse response within 5 sigma of the design.
4. Measured SNR within 0.2 dB of the request; frequency offset within 1e-6 cycles per sample.
