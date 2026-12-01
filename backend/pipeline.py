# Runs a window through the pre blocks, the model, and the post blocks, and
# times each one.

import time

from blocks import BLOCK_TYPES, MODEL_BLOCK


class Pipeline:
    def __init__(self, config):
        self.blocks = [BLOCK_TYPES[s["block"]](s) for s in config["pre"]]
        self.blocks.append(MODEL_BLOCK({**config["model"], "block": "model"}))
        self.blocks += [BLOCK_TYPES[s["block"]](s) for s in config["post"]]
        # only post block outputs get sent to the dashboard
        self.dashboard_outputs = [s["output"] for s in config["post"] if "output" in s]
        # list of blocks for the pipeline_view widget
        self.layout = ([{"name": s["block"], "section": "pre"} for s in config["pre"]]
                       + [{"name": "model", "section": "model"}]
                       + [{"name": s["block"], "section": "post"} for s in config["post"]])

    def run(self, window):
        values = {}  # saved outputs by name
        timing_us = {}
        result = window
        start_all = time.perf_counter()
        for block in self.blocks:
            start = time.perf_counter()
            result = block.run(block.resolve_input(result, values))
            timing_us[block.name] = int((time.perf_counter() - start) * 1e6)
            if block.output_name:
                values[block.output_name] = result
        timing_us["total"] = int((time.perf_counter() - start_all) * 1e6)
        outputs = {name: values[name] for name in self.dashboard_outputs}
        return outputs, timing_us

    def close(self):
        for block in self.blocks:
            block.close()
