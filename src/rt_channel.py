"""GNU Radio 3.10 hierarchical block: ray-traced multipath with per-path Doppler, frequency offset and noise.

in -> [FIR_p -> rotator_p] for each path -> sum -> channels.channel_model (frequency offset, AWGN) -> out
"""
import numpy as np
from gnuradio import blocks, channels, filter as gr_filter, gr
import channel_math as cm


class rt_channel(gr.hier_block2):
    # channel_model ends in an interpolating resampler that consumes this many samples of history
    RESAMPLER_ADVANCE = 3

    def __init__(self, paths, samp_rate, noise_voltage=0.0, freq_offset=0.0, seed=0):
        """paths: list of (complex gain, delay s, Doppler Hz). freq_offset: cycles per sample."""
        gr.hier_block2.__init__(self, "rt_channel", gr.io_signature(1, 1, gr.sizeof_gr_complex),
                                gr.io_signature(1, 1, gr.sizeof_gr_complex))
        self.add = blocks.add_vcc(1)
        self.chain = []
        for i, (taps, w) in enumerate(cm.bank(paths, samp_rate)):
            fir, rot = gr_filter.fir_filter_ccc(1, taps.astype(np.complex64).tolist()), blocks.rotator_cc(w)
            self.connect(self, fir, rot, (self.add, i))
            self.chain.append((fir, rot))
        self.tail = channels.channel_model(noise_voltage, freq_offset, 1.0, [1.0 + 0j], seed)
        self.connect(self.add, self.tail, self)

    def latency(self):
        """Samples between an input and the earliest path's output."""
        return cm.HALF - self.RESAMPLER_ADVANCE

    def set_noise_voltage(self, v):
        self.tail.set_noise_voltage(v)

    def set_freq_offset(self, f):
        self.tail.set_frequency_offset(f)
