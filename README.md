# ti-gp-edge-ai

A general-purpose platform for running time-series edge AI demos on TI processors with
Arm cores (AM64x). Built from
TI's fan blade demo (sitara-edgai-time-series) and inspired by TI's edgeai-gst-apps:
one YAML config per demo. The board replays recorded sensor data, runs
pre-processing -> ONNX model -> post-processing, and streams results to a browser
dashboard. Python backend (numpy, onnxruntime, pyyaml); plain HTML/CSS/JS frontend
with Chart.js. The dashboard works with no internet connection (no CDN links or web
fonts; libraries are copied into the repo).

## Roadmap

- Version 0: build this modular structure and get the fan blade demo
  running in it with the same results as the original.
- Version 1: more demos, blocks, and widgets.
- Version 2: cleanup and extra features.

## Folders

- `datasets/` - recorded sensor data for each demo (e.g. `fan_blade/`).
- `models/` - trained `.onnx` models.
- `demos/` - one YAML config per demo, plus the `_template.yaml` welcome screen.
- `backend/` - Python app that runs on the board: engine, pipeline, web server,
  and processing blocks.
- `frontend/` - browser dashboard: HTML/CSS/JS, widgets, and vendored libraries
  (no CDN dependencies, so it works offline).
- `scripts/` - `bench.py` (headless speed/score check), `check_against_original.py`
  (window-by-window comparison with TI's code), and the systemd service file.
- `docs/` - diagrams and guides.
- `.github/` - issue/PR templates and the CI workflow.

## Try it on the board

Copy the repo to the AM64x (e.g. `scp -r ti-gp-edge-ai root@<board-ip>:~`), then on the board:

```
cd ~/ti-gp-edge-ai
python3 scripts/bench.py        # 1. headless check: scores + time per block, ~10 s
./run.sh                        # 2. start the app (Ctrl+C to stop)
```

Open `http://<board-ip>:8080` in a browser on the same network and pick
**Fan Blade Anomaly Detection** from the top bar. What you should see:

| Check | Expected |
|---|---|
| `bench.py`, Normal | all GOOD, values about 9 to 41 |
| `bench.py`, each fault | all FAULT (damage ~66+, imbalance ~100+, obstruction ~1150+) |
| `bench.py`, total time | well under the 64 ms budget (the original took ~6-7 ms on the board) |
| Top bar fps | 15.6 (one window per 256 / 4000 Hz = 64 ms) |
| Second browser tab | same frames, fps still 15.6 (the original doubled speed) |
| Scenario buttons | status turns FAULT within about a second; all tabs follow |
| Board LEDs (if run as root) | green steady on GOOD, red blinking on FAULT |
| System panel | CPU and memory; DDR read/write if `k3conf` is on the board |

To start straight into the demo: `./run.sh --demo fan_blade_anomaly`.

To compare against TI's original code window by window (same raw data, same
scores), clone it next to this repo and run:

```
git clone https://github.com/TexasInstruments-Sandbox/sitara-edgai-time-series ../sitara-edgai-time-series
python3 scripts/check_against_original.py --original ../sitara-edgai-time-series
```

### Install as a service (starts at boot)

```
./setup.sh                      # checks numpy / onnxruntime / pyyaml, installs the systemd service
journalctl -u gp-edge-ai -f     # logs
```

`./setup.sh --no-service` only checks the Python packages.

## Run on a laptop

Same commands: `pip install -r requirements.txt`, then `./run.sh` and open
`http://localhost:8080`. The LEDs and DDR bars do nothing off the board.

## How it fits together

- [docs/blocks.md](docs/blocks.md): how a demo YAML becomes a pipeline of blocks.
- [docs/frame_format.md](docs/frame_format.md): the messages the backend sends the dashboard.
- [docs/reference_notes.md](docs/reference_notes.md): decisions made in this build, and the open questions.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch, commit, and PR rules.
