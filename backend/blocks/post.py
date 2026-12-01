# Post-processing blocks.

import numpy as np

from blocks.base import Block


class ReconstructionError(Block):
    # settings: compare [original, rebuilt], method (mse or mae)
    # returns one number

    def run(self, x):
        original, rebuilt = x
        diff = original - np.reshape(rebuilt, np.shape(original))
        method = self.settings.get("method", "mse")
        if method == "mse":
            return float(np.mean(diff ** 2))
        if method == "mae":
            return float(np.mean(np.abs(diff)))
        raise ValueError(f"block '{self.name}': unknown method '{method}' (use mse or mae)")


class Threshold(Block):
    # settings: limit, above, below
    # returns the label

    def run(self, x):
        if x > self.settings["limit"]:
            return self.settings["above"]
        return self.settings["below"]
