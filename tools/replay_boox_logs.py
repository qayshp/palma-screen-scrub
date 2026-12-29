"""Read August BOOX captures offline. Report correlations, not physical refreshes."""

import argparse
import json
import re
from pathlib import Path


LOG = re.compile(r"^\s*(\d+\.\d+)\s+\d+\s+\d+\s+\S\s+([^:]+):\s?(.*)$")
SDM = re.compile(
    r"marker\[(\d+)\].*waveform_mode\s*=\s*(\d+),\s*update_mode\s*=\s*(\d+),\s*"
    r"Rect\[([\d ]+)\],\s*flags\s*=\s*([0-9a-fA-F]+)"
)
MODES = {"Regal", "HD", "Speed"}


def events(directory):
    with (directory / "raw-logcat-epoch.txt").open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if match := LOG.match(line):
                epoch, tag, message = match.groups()
                yield float(epoch), tag.strip(), message


def updates(window):
    for epoch, tag, message in window:
        if tag == "SDM" and (match := SDM.search(message)):
            marker, waveform, update, rect, flags = match.groups()
            yield epoch, dict(marker=int(marker), waveform=int(waveform), updateMode=int(update),
                              rect=rect, flags=hex(int(flags, 16)))


def correlate(trace, start, seconds):
    window = [event for event in trace if start <= event[0] <= start + seconds]
    candidates = [(epoch, fields) for epoch, fields in updates(window)
                  if fields["waveform"] == 2 and fields["updateMode"] == 1]
    if not candidates:
        return {"matches": 0, "first": None}
    epoch, fields = candidates[0]
    nearby = [message for timestamp, _, message in window if epoch <= timestamp <= epoch + 0.1]
    marker = "update_marker[{}]".format(fields["marker"])
    command = next((match[1] for message in nearby
                    if (match := re.search(r"\[CMD_TCON_(UI_MODE_SET|GC_FULL_MODE)\]", message))), None)
    return {"matches": len(candidates), "first": fields, "latencyMs": round((epoch - start) * 1000),
            "markerEcho": any(marker in message for message in nearby), "nearbyCommand": command}


def ui_refresh(directory):
    trace = list(events(directory))
    selection = None
    results = []
    for line in (directory / "markers.jsonl").read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        if entry["event"] == "BOOX_MODE_SELECT_BEGIN":
            selection = None
        elif entry["event"] == "BOOX_MODE_SELECT_CONFIRMED":
            selection = entry
        elif entry["event"] == "BOOX_FULL_REFRESH_UI_TAP":
            mode = entry["mode"]
            start = float(entry["device_epoch"])
            if not selection or mode not in MODES or selection["mode"] != mode or float(selection["device_epoch"]) > start:
                raise ValueError("UI tap lacks a preceding matching mode confirmation")
            results.append({"mode": mode, **correlate(trace, start, 1.5)})
            selection = None
    if not results:
        raise ValueError("No UI refresh taps")
    return results


def button_refresh(directory):
    trace = list(events(directory))
    actions = [epoch for epoch, _, message in trace if "processAction. action: REFRESH_SCREEN" in message]
    if len(actions) != 1:
        raise ValueError("Expected one button refresh action")
    start = actions[0]
    keys = [(epoch, message) for epoch, _, message in trace if start - 1 <= epoch <= start]
    down = [epoch for epoch, message in keys if "onKeyDown  KeyEvent" in message]
    up = [epoch for epoch, message in keys if "onKeyUp  KeyEvent" in message]
    if len(down) != 1 or len(up) != 1 or down[0] > up[0]:
        raise ValueError("Missing or ambiguous key sequence")
    return {"pressMs": round((up[0] - down[0]) * 1000), **correlate(trace, start, 1.0)}


def change_count(directory, name):
    def snapshot(prefix):
        lines = (directory / f"{prefix}-{name}.txt").read_text(encoding="utf-8").splitlines()
        pattern = r"\[([^\]]+)\]: \[(.*)\]" if name == "getprop" else r"([^=]+)=(.*)"
        fields = dict(match.groups() for line in lines if (match := re.fullmatch(pattern, line)))
        if not fields:
            raise ValueError(f"Missing or unrecognized {name} data")
        return fields

    before, after = snapshot("before"), snapshot("after")
    return sum(before.get(key) != after.get(key) for key in before.keys() | after.keys())


def mode_change(directory):
    capture = json.loads((directory / "capture.json").read_text(encoding="utf-8"))
    for key, expected in (("modesBefore", "from"), ("modesAfter", "to")):
        selected = [mode["name"] for mode in capture[key] if mode["selected"]]
        if capture[expected] not in MODES or selected != [capture[expected]]:
            raise ValueError("Mode selection does not match the requested transition")
    trace = list(events(directory))

    def boundary(prefix):
        return [epoch for epoch, tag, message in trace
                if tag == "BOOX_MODE_DIFF" and message == prefix + capture["label"]]

    begin, after = boundary("BEGIN_"), boundary("AFTER_")
    if len(begin) != 1 or len(after) != 1 or begin[0] > after[0]:
        raise ValueError("Missing or ambiguous mode transition markers")
    window = [event for event in trace if begin[0] <= event[0] <= after[0] + 0.3]

    def first(pattern, base=10):
        return next((int(match[1], base) for _, _, message in window
                     if (match := re.search(pattern, message))), None)

    return {
        "from": capture["from"], "to": capture["to"],
        "schemeLevel": first(r"setting upd scheme level to (\d+)"),
        "displayMode": first(r"display_mode\[(\d+)\]"),
        "a2Mode": first(r"set a2_mode_new\[(\d+)\]"),
        "epdcEusScheme": first(r"### EUS, s (\d+)"),
        "epdcEt": first(r"\bET (\d+)"),
        "debounceThreshold": first(r"CMD_TCON_DEBOUNCE_THRESHOLD.*data\[0x([0-9a-fA-F]+)\]", 16),
        "updates": [fields for _, fields in updates(window)],
        "settingsChanges": sum(change_count(directory, f"settings-{namespace}")
                               for namespace in ("system", "secure", "global")),
        "propertyChanges": change_count(directory, "getprop"),
    }


def main():
    handlers = {"ui": ui_refresh, "button": button_refresh, "mode": mode_change}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=handlers)
    parser.add_argument("directory", type=Path, help="one capture, or one numbered transition for mode")
    args = parser.parse_args()
    try:
        result = handlers[args.kind](args.directory)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
