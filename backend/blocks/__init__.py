# Maps the "block:" names in the YAML to their classes.

from blocks.board import BoardLeds
from blocks.model import OnnxModel
from blocks.post import ReconstructionError, Threshold
from blocks.pre import Reshape, SpectralFeatures

BLOCK_TYPES = {
    "spectral_features": SpectralFeatures,
    "reshape": Reshape,
    "reconstruction_error": ReconstructionError,
    "threshold": Threshold,
    "board_leds": BoardLeds,
}

# the model: section always uses this
MODEL_BLOCK = OnnxModel
