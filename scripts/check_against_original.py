# Runs our player + pipeline next to TI's original FileSource on the same data
# and checks the windows and scores match.
#   python3 scripts/check_against_original.py --original ../sitara-edgai-time-series

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

DEMO = "fan_blade_anomaly"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--original", required=True, help="path to the sitara-edgai-time-series clone")
    parser.add_argument("--windows", type=int, default=600, help="windows per scenario (default 600)")
    args = parser.parse_args()

    # Our backend modules (imported here, after backend/ is on the path).
    import config_loader
    from pipeline import Pipeline
    from player import Player

    sys.path.insert(0, str(Path(args.original).resolve() / "app_fan_blade" / "src"))
    from data_source import FileSource  # the original code

    config = config_loader.load(DEMO)
    player = Player(config["input"], config["window"])
    pipeline = Pipeline(config)
    model = Path(args.original) / "app_fan_blade" / "model" / "model.onnx"
    original = FileSource(model, ROOT / "datasets" / "fan_blade" / "Normal", threads=1)

    print(f"{'scenario':<12} {'windows':>7} {'max score diff':>15} {'max raw diff':>13} "
          f"{'GOOD':>5} {'FAULT':>5} {'score range':>18}")
    ok = True
    for s in config["input"]["scenarios"]:
        sid = s["id"]
        player.set_scenario(sid)
        if sid == "normal":
            original.clear_fault()
            original._pos = original.STRIDE * original.N_FRAMES  # start both at the beginning
        else:
            original.set_fault(sid)
        original._fft_cache = None

        score_diff = raw_diff = 0.0
        labels = {"GOOD": 0, "FAULT": 0}
        scores = []
        for _ in range(args.windows):
            window = player.next()
            outputs, _ = pipeline.run(window)
            theirs = original.next_frame()
            score_diff = max(score_diff, abs(outputs["score"] - theirs["score"]))
            raw_diff = max(raw_diff, float(np.max(np.abs(window.T - theirs["raw"]))))
            labels[outputs["status"]] += 1
            scores.append(outputs["score"])
        passed = score_diff < 1e-3 and raw_diff == 0
        ok &= passed
        print(f"{sid:<12} {args.windows:>7} {score_diff:>15.6f} {raw_diff:>13.1f} "
              f"{labels['GOOD']:>5} {labels['FAULT']:>5} "
              f"{min(scores):>8.1f} - {max(scores):<8.1f} {'PASS' if passed else 'FAIL'}")

    print("\nAll scenarios match the original." if ok else "\nMISMATCH: see the rows marked FAIL.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
