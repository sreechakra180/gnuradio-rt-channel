# Bugs and trade-offs

## Measured before designing
`channel_model`'s conventions were probed in a running flowgraph instead of being assumed:
1. Total complex noise variance is `noise_voltage^2`, not twice that. Assuming otherwise is a 3 dB error.
2. Its variance came out 0.9 % low over 200,000 samples, about four times the expected scatter. That fits a noise source that draws
   from a finite pre-computed pool.
3. Its timing resampler consumes 3 samples of history, so the output is 3 samples early and an impulse at sample 0 disappears.

No bug was found in the block itself: it matched the reference on its first run. The negative test (half a sample of delay error)
confirms that the comparison is sensitive enough to notice one.

## Trade-offs
- **One FIR per path** costs P times the arithmetic of one combined FIR, and is the only way to give each path its own Doppler.
- **33-tap delay filters.** Shorter filters lose bandwidth; longer ones add latency.
- **Wrapping `channel_model`** keeps its run-time controls (noise, frequency offset) at the price of its 1 % noise accuracy.
