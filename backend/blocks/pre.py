# Pre-processing blocks.
# SpectralFeatures does the same math as the original fan demo
# (_compute_frame_bins / _get_features).

import numpy as np

from blocks.base import Block


class SpectralFeatures(Block):
    # settings: frame_size, n_frames, fft_bins, drop_dc, bin_size, scale (db/linear)
    # in:  (frame_size * n_frames, channels)
    # out: (channels, n_frames * fft_bins / bin_size)

    def __init__(self, settings):
        super().__init__(settings)
        self.frame_size = settings["frame_size"]
        self.n_frames = settings["n_frames"]
        self.fft_bins = settings["fft_bins"]
        self.first_bin = 1 if settings.get("drop_dc", True) else 0
        self.bin_size = settings["bin_size"]
        self.scale = settings.get("scale", "db")

    def run(self, x):
        channels = x.shape[1]
        frames = []
        for f in range(self.n_frames):
            frame = x[f * self.frame_size:(f + 1) * self.frame_size]
            spectrum = np.abs(np.fft.rfft(frame, axis=0))
            spectrum = spectrum[self.first_bin:self.first_bin + self.fft_bins]
            bins = spectrum.reshape(-1, self.bin_size, channels).mean(axis=1)
            if self.scale == "db":
                bins = 20 * np.log10(bins + 1e-9)
            frames.append(bins)
        return np.concatenate(frames, axis=0).T


class Reshape(Block):
    # settings: shape, dtype (optional)

    def run(self, x):
        x = np.reshape(x, self.settings["shape"])
        if "dtype" in self.settings:
            x = x.astype(self.settings["dtype"])
        return x
