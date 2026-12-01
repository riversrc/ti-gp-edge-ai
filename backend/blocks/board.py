# board_leds: red LED blinks for one label (FAULT), green LED on otherwise.
# Does nothing if there are no LEDs (like on a laptop).

from pathlib import Path

from blocks.base import Block

LEDS_ROOT = Path("/sys/class/leds")

# LED names for boards we know (from the original led_control.py)
KNOWN_BOARDS = {"am642 sk": ("red:indicator-2", "green:indicator-1")}


class BoardLeds(Block):
    # settings: input, red (label that turns red on), blink_ms
    # passes the label through unchanged

    def __init__(self, settings):
        super().__init__(settings)
        self.red_label = settings["red"]
        self.blink_ms = int(settings.get("blink_ms", 100))
        self.red_led, self.green_led = _find_leds()
        self.last = None

    def run(self, x):
        if x != self.last:
            self.last = x
            if x == self.red_label:
                _steady(self.green_led, 0)
                _blink(self.red_led, self.blink_ms)
            else:
                _steady(self.red_led, 0)
                _steady(self.green_led, 1)
        return x

    def close(self):
        _steady(self.red_led, 0)
        _steady(self.green_led, 0)
        self.last = None


def _find_leds():
    # returns (red, green) folders, None if not found
    try:
        names = sorted(p.name for p in LEDS_ROOT.iterdir())
    except OSError:
        return None, None
    model = ""
    for path in (Path("/sys/firmware/devicetree/base/model"), Path("/proc/device-tree/model")):
        try:
            model = path.read_text(errors="ignore").strip("\x00").strip().lower()
            break
        except OSError:
            continue
    for key, (red, green) in KNOWN_BOARDS.items():
        if key in model and red in names and green in names:
            return LEDS_ROOT / red, LEDS_ROOT / green
    red = next((n for n in names if "red" in n.lower()), None)
    green = next((n for n in names if "green" in n.lower()), None)
    return (LEDS_ROOT / red if red else None), (LEDS_ROOT / green if green else None)


def _steady(led, on):
    if led is None:
        return
    try:
        (led / "trigger").write_text("none")
        (led / "brightness").write_text(str(on))
    except OSError:
        pass  # probably not running as root


def _blink(led, ms):
    if led is None:
        return
    try:
        (led / "trigger").write_text("timer")
        (led / "delay_on").write_text(str(ms))
        (led / "delay_off").write_text(str(ms))
    except OSError:
        pass
