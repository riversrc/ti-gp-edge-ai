# Base class for all blocks. A new block type subclasses Block, writes run(),
# and gets added to BLOCK_TYPES in __init__.py.


class Block:
    def __init__(self, settings):
        self.settings = settings
        self.name = settings["block"]
        self.output_name = settings.get("output")

    def resolve_input(self, previous, values):
        # compare: [a, b] -> both saved values
        # input: name     -> that saved value
        # otherwise       -> the previous block's result
        if "compare" in self.settings:
            return [self._lookup(values, n) for n in self.settings["compare"]]
        if "input" in self.settings:
            return self._lookup(values, self.settings["input"])
        return previous

    def run(self, x):
        raise NotImplementedError(f"block '{self.name}' does not implement run()")

    def close(self):
        # called when switching demos or shutting down
        pass

    def _lookup(self, values, name):
        if name not in values:
            raise ValueError(
                f"block '{self.name}' reads '{name}', but no earlier block "
                f"saved a result with 'output: {name}'"
            )
        return values[name]
