# Reads CPU %, memory % and DDR bandwidth once a second in the background.
# CPU/memory come from /proc. DDR comes from k3conf (only on the board).
# Anything we can't read is None.

import re
import shutil
import subprocess
import threading

SAMPLE_SECONDS = 1.0

# matches a row of the k3conf ddrbw table
_DDR_ROW = re.compile(r"\|\s*DDR\d+\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|")


class SystemMonitor:
    def __init__(self):
        self._lock = threading.Lock()
        self._values = {"cpu_pct": None, "mem_pct": None,
                        "ddr_read_mbps": None, "ddr_write_mbps": None}
        self._stop = threading.Event()
        self._ddr_process = None

    def start(self):
        threading.Thread(target=self._cpu_mem_loop, name="cpu-mem", daemon=True).start()
        if shutil.which("k3conf") and shutil.which("stdbuf"):
            threading.Thread(target=self._ddr_loop, name="ddr", daemon=True).start()

    def stop(self):
        self._stop.set()
        if self._ddr_process:
            self._ddr_process.terminate()

    def snapshot(self):
        with self._lock:
            return dict(self._values)

    def _set(self, **values):
        with self._lock:
            self._values.update(values)

    def _cpu_mem_loop(self):
        previous = _read_cpu_times()
        while not self._stop.wait(SAMPLE_SECONDS):
            current = _read_cpu_times()
            cpu = None
            if previous and current:
                busy = current[0] - previous[0]
                total = current[1] - previous[1]
                cpu = round(100.0 * busy / total, 1) if total > 0 else None
            previous = current
            self._set(cpu_pct=cpu, mem_pct=_read_mem_pct())

    def _ddr_loop(self):
        # stdbuf -oL so k3conf prints each line right away instead of buffering
        command = ["stdbuf", "-oL", "k3conf", "ddrbw", "1", "-1"]
        try:
            self._ddr_process = subprocess.Popen(
                command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, bufsize=1)
        except OSError:
            return
        for line in self._ddr_process.stdout:
            if self._stop.is_set():
                break
            match = _DDR_ROW.match(line)
            if not match:
                continue
            try:
                self._set(ddr_read_mbps=float(match.group(2)),
                          ddr_write_mbps=float(match.group(4)))
            except ValueError:
                continue


def _read_cpu_times():
    # (busy, total) from the first line of /proc/stat
    try:
        with open("/proc/stat") as f:
            fields = [int(v) for v in f.readline().split()[1:]]
    except (OSError, ValueError):
        return None
    idle = fields[3] + (fields[4] if len(fields) > 4 else 0)  # idle + iowait
    total = sum(fields[:8])
    return total - idle, total


def _read_mem_pct():
    info = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                key, value = line.split(":", 1)
                info[key] = int(value.split()[0])
    except (OSError, ValueError):
        return None
    if "MemTotal" not in info or "MemAvailable" not in info:
        return None
    return round(100.0 * (info["MemTotal"] - info["MemAvailable"]) / info["MemTotal"], 1)
