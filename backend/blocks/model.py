# Runs the ONNX model.
# target cpu: normal CPU provider
# target tidl: TI accelerator provider (not tested yet), needs the artifacts folder

from blocks.base import Block


class OnnxModel(Block):
    # settings: path, target, threads, artifacts (tidl only)

    def __init__(self, settings):
        super().__init__(settings)
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = settings.get("threads", 1)

        target = settings.get("target", "cpu")
        if target == "cpu":
            providers = ["CPUExecutionProvider"]
            provider_options = [{}]
        elif target == "tidl":
            if "TIDLExecutionProvider" not in ort.get_available_providers():
                raise RuntimeError(
                    "model target is 'tidl', but this onnxruntime has no "
                    "TIDLExecutionProvider (use TI's build, or set target: cpu)"
                )
            providers = ["TIDLExecutionProvider", "CPUExecutionProvider"]
            provider_options = [{"artifacts_folder": str(settings["artifacts"])}, {}]
        else:
            raise ValueError(f"unknown model target '{target}' (use cpu or tidl)")

        self.session = ort.InferenceSession(
            str(settings["path"]),
            sess_options=options,
            providers=providers,
            provider_options=provider_options,
        )
        self.input_name = self.session.get_inputs()[0].name

    def run(self, x):
        return self.session.run(None, {self.input_name: x})[0]
