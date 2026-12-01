# Runs the pipeline as fast as possible (no server) and prints the labels
# and time per block for each scenario. Good first test on the board.
#   python3 scripts/bench.py [demo] [--windows 300]

import argparse
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("demo", nargs="?", default="fan_blade_anomaly")
    parser.add_argument("--windows", type=int, default=300)
    args = parser.parse_args()

    # Our backend modules (imported here, after backend/ is on the path).
    import config_loader
    from pipeline import Pipeline
    from player import Player

    start = time.perf_counter()
    config = config_loader.load(args.demo)
    player = Player(config["input"], config["window"])
    pipeline = Pipeline(config)
    print(f"Loaded '{args.demo}' in {time.perf_counter() - start:.1f} s. "
          f"Budget per window: {player.period * 1000:.1f} ms\n")

    timings = {}
    for s in config["input"]["scenarios"]:
        player.set_scenario(s["id"])
        counts = Counter()
        numbers = []
        for _ in range(args.windows):
            outputs, timing_us = pipeline.run(player.next())
            for key, us in timing_us.items():
                timings.setdefault(key, []).append(us)
            for value in outputs.values():
                if isinstance(value, str):
                    counts[value] += 1
                elif isinstance(value, (int, float)):
                    numbers.append(value)
        summary = ", ".join(f"{label} {n}" for label, n in counts.most_common())
        spread = f"  values {min(numbers):.1f} to {max(numbers):.1f}" if numbers else ""
        print(f"{s['label']:<20} {summary}{spread}")
    pipeline.close()

    print("\nTime per block (median / 95th percentile, ms):")
    for key, values in timings.items():
        values.sort()
        p95 = values[int(len(values) * 0.95)]
        print(f"  {key:<22} {statistics.median(values) / 1000:7.3f}   {p95 / 1000:7.3f}")
    total = statistics.median(timings["total"]) / 1000
    print(f"\nTotal {total:.2f} ms of a {player.period * 1000:.1f} ms budget "
          f"({100 * total / (player.period * 1000):.0f}%), max {1000 / total:.0f} windows/s")


if __name__ == "__main__":
    main()
