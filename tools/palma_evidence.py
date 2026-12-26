"""Host-only checks. A complete software trace is not evidence of pigment movement."""

import datetime as dt
import re
import xml.etree.ElementTree as ET
from uuid import uuid4


def one(lines, token):
    hits = [index for index, line in enumerate(lines) if token in line.split()]
    if len(hits) != 1:
        raise ValueError(f"expected one {token}, found {len(hits)}")
    return hits[0]


def interval(raw, host):
    lines = raw.splitlines()
    begin = one(lines, "AUTOMATION_HOST_BEGIN_" + host)
    end = one(lines, "AUTOMATION_HOST_END_" + host)
    if end <= begin or any("AUTOMATION_HOST_" in line for line in lines[begin + 1:end]):
        raise ValueError("overlapping or reversed host markers")
    return lines[begin:end + 1]


def seconds(lines, start, end):
    def timestamp(line):
        return dt.datetime.strptime("2000-" + line[:18], "%Y-%m-%d %H:%M:%S.%f")

    delta = (timestamp(lines[end]) - timestamp(lines[start])).total_seconds()
    if start >= end or delta <= 0:
        raise ValueError("out-of-order markers or clock jump")
    return delta


def field(line, key):
    return next((part.split("=", 1)[1] for part in line.split() if part.startswith(key + "=")), None)


def check_bands(lines, spec):
    phases = {band: [] for band in range(1, spec.bands + 1)}
    first_black = []
    for line in lines:
        if "OVERLAY_DRAW " not in line and "I/OVERLAY_STATE " not in line:
            continue
        band, count = map(int, (field(line, "band") or "").split("/"))
        if band not in phases or count != spec.bands or field(line, "presentation") != spec.overlay_presentation:
            raise ValueError("unexpected band geometry or presentation")
        phase = (field(line, "state") or field(line, "phase") or "").upper()
        if phase == "BLACK" and not phases[band]:
            first_black.append(band)
        phases[band].append(phase)
    if first_black != sorted(phases, reverse=spec.bottom_to_top):
        raise ValueError("missing bands or incorrect sweep direction")
    expected = ["BLACK"] * spec.duplicates + ["WHITE"] * spec.duplicates
    if spec.overlay_presentation in ("t1", "t2"):
        expected.append("TRANSPARENT")
    if any(states != expected * spec.repeats for states in phases.values()):
        raise ValueError("incomplete or incorrect per-band submissions")


def overlay_evidence(raw, host, spec, *, paused=False):
    errors = []
    evidence = {"requestedPresentation": spec.overlay_presentation, "observedPresentation": None,
                "validationErrors": errors}
    try:
        if paused:
            lines = raw.splitlines()
            lines = lines[one(lines, "AUTOMATION_REQUEST"):]
        else:
            lines = interval(raw, host)
        if any("AUTOMATION_REJECTED" in line for line in lines):
            errors.append("automation rejected")
        start = one(lines, "OVERLAY_START")
        observed = field(lines[start], "presentation")
        evidence["observedPresentation"] = observed
        if observed not in ("t0", "t1", "t2") or observed != spec.overlay_presentation:
            errors.append("missing or mismatched overlay presentation")
        request = one(lines, "AUTOMATION_REQUEST")
        if (field(lines[request], "hostRunId") != host or field(lines[request], "experiment") != "overlay-scrub"
                or field(lines[request], "overlayPresentation") != spec.overlay_presentation
                or field(lines[start], "sequence") != "SCRUB" or field(lines[start], "realWait") != "false"):
            raise ValueError("unexpected automation request or execution path")
        order = [request]
        precondition_end = None
        if spec.camera_mode:
            if spec.camera_total:
                slate = one(lines, "CAMERA_SLATE_BEGIN")
                order.append(slate)
                expected = (f"hostRunId={host} index={spec.camera_index} total={spec.camera_total} "
                            f"profile={spec.camera_profile[:60]} experiment=overlay-scrub ")
                if expected not in lines[slate] or field(lines[slate], "durationMs") != str(spec.camera_slate_ms):
                    errors.append("wrong camera slate or duration")
            precondition_end = one(lines, "PRECONDITION_END")
            precondition_start = one(lines, "PRECONDITION_BEGIN")
            order.extend([precondition_start, precondition_end])
            if (field(lines[precondition_start], "checkerMs") != str(spec.camera_precondition_ms)
                    or field(lines[precondition_start], "baselineMs") != str(spec.camera_baseline_ms)):
                errors.append("precondition configuration mismatch")
        added = one(lines, "OVERLAY_ADDED")
        begin = one(lines, "QUIET_HOLD_BEGIN")
        run_begin = one(lines, "RUN_BEGIN")
        order.extend([run_begin, start, added, begin])
        config = (f"parameters={spec.bands} bands; black {spec.black_ms} ms; white {spec.white_ms} ms; "
                  f"safety {spec.safety_ms} ms; settle 500 ms; quiet {spec.quiet_ms} ms; "
                  f"repeats {spec.repeats}; duplicates {spec.duplicates};")
        if config not in lines[run_begin] or field(lines[run_begin], "source") != "automation:" + host:
            errors.append("executed scrub configuration mismatch")
        if paused:
            if any("QUIET_HOLD_END" in line or "OVERLAY_REMOVED" in line or "AUTOMATION_END" in line for line in lines):
                raise ValueError("prescreen no longer held")
        else:
            end = one(lines, "QUIET_HOLD_END")
            finish = one(lines, "AUTOMATION_END")
            order.extend([end, one(lines, "OVERLAY_REMOVED"), one(lines, "RUN_END"), finish])
            result = "overlay pipelined sweep complete" if observed == "t2" else "overlay sweep complete"
            if field(lines[finish], "hostRunId") != host or not lines[finish].endswith("result=" + result):
                raise ValueError("missing successful completion for this host")
            duration = seconds(lines, begin, end)
            if abs(duration - spec.quiet_ms / 1000) > 0.25 or field(lines[end], "durationMs") != str(spec.quiet_ms):
                raise ValueError("unexpected evaluation duration")
            evidence["holdOffsetSeconds"] = seconds(lines, 0, begin)
            evidence["holdDurationSeconds"] = duration
            if precondition_end is not None:
                evidence["preconditionEndToHoldSeconds"] = seconds(lines, precondition_end, begin)
        if order != sorted(order) or field(lines[begin], "durationMs") != str(spec.quiet_ms):
            raise ValueError("out-of-order execution or incorrect hold")
        run_id = field(lines[start], "run")
        if not run_id or field(lines[added], "presentation") != observed:
            raise ValueError("missing run ID or inconsistent overlay addition")
        if not paused:
            seconds(lines, end, len(lines) - 1)
            if not 0 < evidence["holdOffsetSeconds"] < spec.timeout_seconds():
                raise ValueError("hold outside run time budget")
        for line in lines:
            match = re.search(r"\+\d+ms (\S+) [A-Z]/(?:OVERLAY(?:_STATE)?|QUIET|RUN)\b", line)
            if match and match[1] != run_id:
                raise ValueError("mixed app run IDs")
            if field(line, "hostRunId") not in (None, host):
                raise ValueError("mixed host IDs")
        check_bands(lines[added + 1:begin], spec)
    except ValueError as error:
        errors.append(str(error))
    return evidence


def review_window(parsed, suite_origin):
    if parsed["validationErrors"] or parsed["timedOut"] or parsed["fatalOrAnr"] or parsed["automationRejected"]:
        raise ValueError("invalid run has no review window")
    start = parsed["hostMarkerMonotonic"] - suite_origin + parsed["holdOffsetSeconds"]
    if start < 0 or parsed["markerRoundTripSeconds"] > 1:
        raise ValueError("unreliable host alignment")
    return {"startSeconds": round(start, 3), "endSeconds": round(start + parsed["holdDurationSeconds"], 3),
            "basis": "suite-relative estimate; align visible slates before scoring video"}


def seed_errors(raw, host, mode, holds, duration_ms):
    lines = raw.splitlines()
    try:
        starts = [index for index, line in enumerate(lines)
                  if "AUTOMATION_REQUEST " in line and field(line, "hostRunId") == host]
        if len(starts) != 1:
            raise ValueError("ambiguous or missing seed request")
        lines = lines[starts[0]:]
        request = one(lines, "AUTOMATION_REQUEST")
        if field(lines[request], "experiment") != "overlay-seed-hold":
            raise ValueError("wrong seed request")
        begin = one(lines, "SEED_WHITE_HOLD_BEGIN")
        end = one(lines, "SEED_WHITE_HOLD_END")
        finish = one(lines, "AUTOMATION_END")
        if (not request < begin < end < one(lines, "OVERLAY_REMOVED") < finish
                or field(lines[finish], "hostRunId") != host
                or not lines[finish].endswith("result=overlay ghost seed complete")
                or any("AUTOMATION_REJECTED" in line for line in lines)):
            raise ValueError("seed lifecycle incomplete")
        if (any(field(lines[index], "durationMs") != str(duration_ms) for index in (begin, end))
                or abs(seconds(lines, begin, end) - duration_ms / 1000) > 0.25):
            raise ValueError("seed hold clamped or unknown")
        start = one(lines, "OVERLAY_START")
        if (not request < start < one(lines, "SEED_CHECKER_BEGIN") < one(lines, "SEED_INVERSE_BEGIN") < begin
                or field(lines[start], "presentation") != "t0"
                or field(lines[start], "sequence") != "GHOST_SEED"
                or field(lines[one(lines, "UNDERLAY_BACKGROUND_REQUEST")], "moved") != "true"):
            raise ValueError("seed presentation or underlay mismatch")
        taps = [index for index, line in enumerate(lines) if "BOOX_FULL_REFRESH " in line]
        if len(taps) != len(holds):
            raise ValueError("missing or ambiguous refresh markers")
        previous = begin
        for number, (tap, hold) in enumerate(zip(taps, holds), 1):
            done = one(lines, f"SEED_EVALUATION_END_{host}_{number}")
            if (not previous < tap < done < end or field(lines[tap], "mode") != mode
                    or field(lines[tap], "pass") != f"{number}/{len(holds)}"
                    or seconds(lines, tap, done) < hold):
                raise ValueError("refresh evaluation outside seed or wrong mode/order")
            previous = done
        return []
    except ValueError as error:
        return [str(error)]


def read_hierarchy(adb):
    folder = "/data/local/tmp/palma-" + uuid4().hex
    remote = folder + "/tree.xml"
    adb.run("shell", "mkdir", folder)
    try:
        adb.run("shell", "uiautomator", "dump", remote, timeout=15)
        xml = adb.run("exec-out", "cat", remote, timeout=15)
        try:
            root = ET.fromstring(xml)
        except ET.ParseError as error:
            raise ValueError("malformed UI hierarchy") from error
        if root.tag != "hierarchy" or root.find("node") is None:
            raise ValueError("unexpected UI hierarchy")
        return xml
    finally:
        adb.run("shell", "rm", "-f", remote)
        adb.run("shell", "rmdir", folder)
        adb.run("shell", "test", "!", "-e", folder)
