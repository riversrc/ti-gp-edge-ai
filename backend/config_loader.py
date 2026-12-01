# Loads and checks the demo YAML files.
#   list_demos() - demos for the dropdown (skips files starting with _)
#   load(name)   - reads demos/<name>.yaml, checks it, fills defaults,
#                  makes paths absolute, and fills in dashboard references
# See docs/blocks.md for what gets checked.

import copy
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMOS_DIR = REPO_ROOT / "demos"

KNOWN_SECTIONS = {"title", "description", "task", "input", "window", "pre", "model", "post", "dashboard"}
RUNNING_SECTIONS = ["input", "window", "model"]  # needed for a demo that actually runs
FRAME_ROOTS = ("outputs.", "signals.", "timing_us", "system", "scenarios")  # widgets read these live


class ConfigError(Exception):
    pass


def list_demos():
    demos = []
    for path in sorted(DEMOS_DIR.glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        try:
            title = _read_yaml(path).get("title", path.stem)
        except ConfigError:
            title = path.stem  # still list it, the error shows up when it's picked
        demos.append({"name": path.stem, "title": title})
    return demos


def load(name):
    path = DEMOS_DIR / f"{name}.yaml"
    if not path.exists():
        raise ConfigError(f"no demo named '{name}' (looked for demos/{name}.yaml)")
    config = _read_yaml(path)
    where = path.name

    unknown = set(config) - KNOWN_SECTIONS
    if unknown:
        raise ConfigError(f"{where}: unknown section(s) {sorted(unknown)}")
    if "dashboard" not in config:
        raise ConfigError(f"{where}: missing 'dashboard'")

    config["name"] = name
    config.setdefault("title", name)
    config.setdefault("description", "")
    config.setdefault("pre", [])
    config.setdefault("post", [])

    # no input/window/model is fine (welcome screen), but not just some of them
    present = [s for s in RUNNING_SECTIONS if s in config]
    if present and len(present) != len(RUNNING_SECTIONS):
        missing = [s for s in RUNNING_SECTIONS if s not in config]
        raise ConfigError(f"{where}: has {present} but is missing {missing}")
    config["runs"] = bool(present)

    if config["runs"]:
        _check_input(config, where)
        _check_window(config, where)
        _check_blocks(config, where)
        _check_model(config, where)
        _check_shapes(config, where)

    config["dashboard"] = _resolve_dashboard(config, where)
    return config


def _check_input(config, where):
    inp = config["input"]
    if inp.get("type", "csv") != "csv":
        raise ConfigError(f"{where}: input.type '{inp['type']}' is not supported yet (only csv)")
    inp.setdefault("type", "csv")
    inp.setdefault("loop", True)
    inp.setdefault("skip_file_seams", True)
    for key in ("sample_rate", "columns", "scenarios"):
        if key not in inp:
            raise ConfigError(f"{where}: missing input.{key}")
    if not inp["scenarios"]:
        raise ConfigError(f"{where}: input.scenarios is empty")

    ids = set()
    for i, s in enumerate(inp["scenarios"]):
        key = f"input.scenarios[{i}]"
        for field in ("id", "folder"):
            if field not in s:
                raise ConfigError(f"{where}: missing {key}.{field}")
        if s["id"] in ids:
            raise ConfigError(f"{where}: scenario id '{s['id']}' is used twice")
        ids.add(s["id"])
        s.setdefault("label", s["id"])
        folder = REPO_ROOT / s["folder"]
        if not folder.is_dir():
            raise ConfigError(f"{where}: {key}.folder '{s['folder']}' does not exist")
        files = list(folder.glob("*.csv"))
        if s.get("match"):
            files = [f for f in files if s["match"].lower() in f.name.lower()]
        if not files:
            raise ConfigError(
                f"{where}: {key} has no CSV files in '{s['folder']}'"
                + (f" matching '{s['match']}'" if s.get("match") else "")
            )
        s["folder"] = folder


def _check_window(config, where):
    window = config["window"]
    for key in ("size", "stride"):
        if not isinstance(window.get(key), int) or window[key] <= 0:
            raise ConfigError(f"{where}: window.{key} must be a positive whole number")


def _check_blocks(config, where):
    # every input/compare name has to be saved by an earlier block
    from blocks import BLOCK_TYPES  # imported here so list_demos() doesn't need numpy

    config["model"]["block"] = "model"
    chain = [("pre", b) for b in config["pre"]] + [("model", config["model"])] + [("post", b) for b in config["post"]]

    names, saved = set(), set()
    for section, block in chain:
        name = block.get("block")
        if section != "model" and name not in BLOCK_TYPES:
            raise ConfigError(f"{where}: {section} block '{name}' is not a known block type "
                              f"(known: {sorted(BLOCK_TYPES)})")
        if name in names:
            raise ConfigError(f"{where}: block name '{name}' is used twice")
        names.add(name)
        reads = list(block.get("compare", []))
        if "input" in block:
            reads.append(block["input"])
        for r in reads:
            if r not in saved:
                raise ConfigError(f"{where}: {section} block '{name}' reads '{r}', "
                                  f"but no earlier block has 'output: {r}'")
        if "output" in block:
            saved.add(block["output"])


def _check_model(config, where):
    model = config["model"]
    if "path" not in model:
        raise ConfigError(f"{where}: missing model.path")
    path = REPO_ROOT / model["path"]
    if not path.is_file():
        raise ConfigError(f"{where}: model.path '{model['path']}' does not exist")
    model["path"] = path
    model.setdefault("target", "cpu")
    model.setdefault("threads", 1)
    if model["target"] not in ("cpu", "tidl"):
        raise ConfigError(f"{where}: model.target must be cpu or tidl, not '{model['target']}'")
    if model["target"] == "tidl":
        if "artifacts" not in model:
            raise ConfigError(f"{where}: model.target is tidl but model.artifacts is missing")
        model["artifacts"] = REPO_ROOT / model["artifacts"]


def _check_shapes(config, where):
    # make sure the spectral_features numbers match the window size
    for block in config["pre"]:
        if block["block"] != "spectral_features":
            continue
        need = block["frame_size"] * block["n_frames"]
        if config["window"]["size"] != need:
            raise ConfigError(f"{where}: window.size is {config['window']['size']} but "
                              f"spectral_features needs frame_size * n_frames = {need}")
        if block["fft_bins"] % block["bin_size"]:
            raise ConfigError(f"{where}: spectral_features.fft_bins must divide evenly by bin_size")
        expected = [len(config["input"]["columns"]),
                    block["n_frames"] * block["fft_bins"] // block["bin_size"]]
        if "output_shape" in block and list(block["output_shape"]) != expected:
            raise ConfigError(f"{where}: spectral_features.output_shape is {block['output_shape']} "
                              f"but the settings give {expected}")


def _resolve_dashboard(config, where):
    # replace things like post.threshold.limit with the actual value
    # (frame paths like outputs.score are left for the widgets)
    dashboard = copy.deepcopy(config["dashboard"])
    for i, widget in enumerate(dashboard):
        if "widget" not in widget:
            raise ConfigError(f"{where}: dashboard[{i}] has no 'widget'")
        for key, value in widget.items():
            if key in ("widget", "source", "value") or not isinstance(value, str):
                continue
            if value.startswith(FRAME_ROOTS):
                continue
            ref = _lookup_ref(config, value)
            if ref is not _NOT_A_REF:
                if ref is _MISSING:
                    raise ConfigError(f"{where}: dashboard[{i}].{key} refers to '{value}', which does not exist")
                widget[key] = ref
    return dashboard


# special return values for _lookup_ref
_NOT_A_REF = object()
_MISSING = object()


def _lookup_ref(config, text):
    # "post.threshold.limit" -> 45.0
    # normal text (titles, file paths) -> _NOT_A_REF, bad reference -> _MISSING
    parts = text.split(".")
    section = parts[0]
    if section in ("pre", "post") and len(parts) == 3 and config.get(section):
        for block in config[section]:
            if block.get("block") == parts[1]:
                return block.get(parts[2], _MISSING)
        return _MISSING
    if section in ("model", "window", "input") and len(parts) == 2 and section in config:
        return config[section].get(parts[1], _MISSING)
    return _NOT_A_REF


def _read_yaml(path):
    try:
        with open(path) as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ConfigError(f"{path.name}: not valid YAML: {e}") from e
    if not isinstance(data, dict):
        raise ConfigError(f"{path.name}: top level must be a set of sections")
    return data
