# The main loop. Runs in its own thread: get a window, run the pipeline,
# send the frame out, wait until the next window is due.
# Commands from the dashboard go into a queue and get handled between windows.
# Message formats are in docs/frame_format.md.

import json
import queue
import threading
import time
from collections import deque

import config_loader
from system_monitor import SystemMonitor

TEMPLATE = "_template"
FPS_AVERAGE = 30  # number of frames averaged for the fps display


class Broadcaster:
    # Holds the latest demo/frame/error messages (as JSON text).
    # The engine publishes to it, and each /stream thread waits on it.

    def __init__(self):
        self._cond = threading.Condition()
        self._closed = False
        self.demo = None
        self.demo_version = 0
        self.frame = None
        self.frame_seq = 0
        self.error = None
        self.error_version = 0

    def publish_demo(self, message, new_demo=True):
        with self._cond:
            self.demo = _to_json(message)
            if new_demo:
                self.demo_version += 1
                self.frame = None
            self._cond.notify_all()

    def publish_frame(self, message):
        text = _to_json(message)
        with self._cond:
            self.frame = text
            self.frame_seq += 1
            self._cond.notify_all()

    def publish_error(self, text):
        with self._cond:
            self.error = _to_json({"type": "error", "message": text})
            self.error_version += 1
            self._cond.notify_all()

    def wait_for_news(self, seen, timeout):
        # wait until something changed since `seen`, or timeout
        # returns None when shutting down
        with self._cond:
            self._cond.wait_for(lambda: self._closed or self._state() != seen, timeout)
            if self._closed:
                return None
            return self._state()

    def state(self):
        with self._cond:
            return self._state()

    def _state(self):
        return (self.demo_version, self.frame_seq, self.error_version)

    def close(self):
        with self._cond:
            self._closed = True
            self._cond.notify_all()


class Engine:
    def __init__(self, start_demo=TEMPLATE):
        self.start_demo = start_demo
        self.commands = queue.Queue()
        self.broadcaster = Broadcaster()
        self.monitor = SystemMonitor()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="engine", daemon=True)

        # player and pipeline stay None on the welcome screen
        self.config = None
        self.player = None
        self.pipeline = None
        self.demo_message = None
        self.seq = 0

    def start(self):
        self.monitor.start()
        self._thread.start()

    def stop(self):
        self._stop.set()
        self.commands.put(None)  # wakes up the loop if it's waiting
        self._thread.join(timeout=5)
        if self.pipeline:
            self.pipeline.close()
        self.monitor.stop()
        self.broadcaster.close()

    def submit(self, command):
        # called by the server for POST /control
        cmd = command.get("cmd") if isinstance(command, dict) else None
        ok = ((cmd == "load_demo" and isinstance(command.get("demo"), str))
              or (cmd == "set_scenario" and isinstance(command.get("scenario"), str)))
        if ok:
            self.commands.put(command)
        else:
            raise ValueError('expected {"cmd": "load_demo", "demo": ...} '
                             'or {"cmd": "set_scenario", "scenario": ...}')

    def _run(self):
        if not self._load(self.start_demo) and self.start_demo != TEMPLATE:
            self._load(TEMPLATE)

        frame_times = deque(maxlen=FPS_AVERAGE)
        last_publish = None
        next_time = time.perf_counter()

        while not self._stop.is_set():
            if self.player is None:
                # nothing running, just wait for a command
                try:
                    self._apply(self.commands.get(timeout=0.5))
                except queue.Empty:
                    pass
                next_time = time.perf_counter()
                frame_times.clear()
                last_publish = None
                continue

            # handle any commands before the next window
            switched = False
            while True:
                try:
                    switched |= self._apply(self.commands.get_nowait())
                except queue.Empty:
                    break
            if switched:
                next_time = time.perf_counter()
                frame_times.clear()
                last_publish = None
                if self.player is None:
                    continue

            window = self.player.next()
            if window is None:  # loop is off and we hit the end
                self.broadcaster.publish_error("Recording finished (input.loop is false).")
                self._load(TEMPLATE)
                continue

            try:
                outputs, timing_us = self.pipeline.run(window)
            except Exception as e:
                print(f"[engine] pipeline error: {e!r}")
                self.broadcaster.publish_error(f"Pipeline error: {e}")
                self._load(TEMPLATE)
                continue

            now = time.perf_counter()
            if last_publish is not None:
                frame_times.append(now - last_publish)
            last_publish = now
            system = self.monitor.snapshot()
            system["fps"] = round(len(frame_times) / sum(frame_times), 1) if frame_times else None

            self.seq += 1
            self.broadcaster.publish_frame({
                "type": "frame",
                "seq": self.seq,
                "scenario": self.player.scenario.id,
                "signals": {"channels": self.player.columns,
                            "window": window.T.tolist()},
                "outputs": outputs,
                "timing_us": timing_us,
                "system": system,
            })

            # wait until the next window is due (stride / sample_rate)
            next_time += self.player.period
            delay = next_time - time.perf_counter()
            if delay > 0:
                self._stop.wait(delay)
            elif delay < -self.player.period:
                next_time = time.perf_counter()  # way behind, just reset

    def _apply(self, command):
        # returns True if the demo or scenario changed
        if command is None:
            return False
        if command["cmd"] == "load_demo":
            return self._load(command["demo"])
        if command["cmd"] == "set_scenario":
            if self.player is None:
                self.broadcaster.publish_error("No demo is running.")
                return False
            try:
                self.player.set_scenario(command["scenario"])
            except ValueError as e:
                self.broadcaster.publish_error(str(e))
                return False
            self.demo_message["active_scenario"] = command["scenario"]
            self.broadcaster.publish_demo(self.demo_message, new_demo=False)
            return True
        return False

    def _load(self, name):
        # if loading fails, the current demo keeps running
        from pipeline import Pipeline
        from player import Player

        try:
            config = config_loader.load(name)
            player = pipeline = None
            if config["runs"]:
                player = Player(config["input"], config["window"])
                pipeline = Pipeline(config)
        except Exception as e:
            print(f"[engine] could not load demo '{name}': {e}")
            self.broadcaster.publish_error(f"Could not load '{name}': {e}")
            return False

        self._unload()
        self.config, self.player, self.pipeline = config, player, pipeline
        self.seq = 0
        scenarios = config["input"]["scenarios"] if config["runs"] else []
        self.demo_message = {
            "type": "demo",
            "name": name,
            "title": config["title"],
            "description": config["description"],
            "scenarios": [{"id": s["id"], "label": s["label"]} for s in scenarios],
            "active_scenario": scenarios[0]["id"] if scenarios else None,
            "pipeline": pipeline.layout if pipeline else [],
            "dashboard": config["dashboard"],
        }
        self.broadcaster.publish_demo(self.demo_message)
        print(f"[engine] loaded demo '{name}'")
        return True

    def _unload(self):
        if self.pipeline:
            self.pipeline.close()
        self.config = self.player = self.pipeline = None


def _to_json(message):
    return json.dumps(message, separators=(",", ":"), default=_plain)


def _plain(value):
    # json can't handle numpy types
    if hasattr(value, "tolist"):
        return value.tolist()
    raise TypeError(f"can't send {type(value).__name__} to the dashboard")
