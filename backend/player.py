# Plays back the recorded CSV data one window at a time.
# Uses the same stepping as the original fan demo (FileSource._advance_pos)
# so the windows line up with it.

from pathlib import Path

import numpy as np


class Scenario:
    def __init__(self, settings, columns):
        self.id = settings["id"]
        self.label = settings.get("label", self.id)
        self.data, self.seams = _load_recordings(
            settings["folder"], settings.get("match"), settings.get("max_files"), columns
        )


class Player:
    def __init__(self, input_settings, window_settings):
        self.columns = input_settings["columns"]
        self.size = window_settings["size"]
        self.stride = window_settings["stride"]
        self.loop = input_settings.get("loop", True)
        self.skip_seams = input_settings.get("skip_file_seams", True)
        self.period = self.stride / input_settings["sample_rate"]  # seconds per window

        self.scenarios = {}
        for s in input_settings["scenarios"]:
            scenario = Scenario(s, self.columns)
            if len(scenario.data) < self.size:
                raise ValueError(
                    f"scenario '{scenario.id}' has only {len(scenario.data)} samples, "
                    f"but one window needs {self.size}"
                )
            self.scenarios[scenario.id] = scenario

        first = input_settings["scenarios"][0]["id"]
        self.set_scenario(first)

    def set_scenario(self, scenario_id):
        if scenario_id not in self.scenarios:
            raise ValueError(f"unknown scenario '{scenario_id}'")
        self.scenario = self.scenarios[scenario_id]
        self.pos = self.size  # index right after the last sample of the window

    def next(self):
        # returns None at the end if loop is off
        data = self.scenario.data
        self.pos = self._advance(self.pos, len(data))
        if self.pos is None:
            return None
        return data[self.pos - self.size:self.pos]

    def _advance(self, pos, data_len):
        # Move one stride. Wrap at the end, and don't let a window sit across
        # the point where two files were joined (it looks like a fault).
        seams = self.scenario.seams if self.skip_seams else []
        pos += self.stride
        for _ in range(len(seams) + 2):
            if pos + self.stride > data_len:
                if not self.loop:
                    return None
                pos = self.size
            jumped = False
            for seam in seams:
                if pos - self.size < seam < pos:
                    pos = seam + self.size
                    jumped = True
                    break
            if not jumped:
                break
        return pos


def _load_recordings(folder, match, max_files, columns):
    # sort, filter by match, then take max_files (same order as the original)
    files = sorted(Path(folder).glob("*.csv"))
    if match:
        files = [f for f in files if match.lower() in f.name.lower()]
    if max_files:
        files = files[:max_files]
    if not files:
        raise FileNotFoundError(f"no CSV files in {folder}" + (f" matching '{match}'" if match else ""))

    arrays = [_read_csv(f, columns) for f in files]
    seams = list(np.cumsum([len(a) for a in arrays])[:-1])
    return np.concatenate(arrays, axis=0).astype(np.float32), seams


def _read_csv(path, columns):
    with open(path) as f:
        header = [name.strip() for name in f.readline().split(",")]
    missing = [c for c in columns if c not in header]
    if missing:
        raise ValueError(f"{path.name}: no column(s) {missing}; header is {header}")
    indexes = [header.index(c) for c in columns]
    return np.loadtxt(path, delimiter=",", skiprows=1, usecols=indexes, ndmin=2)
