#!/usr/bin/env python3
"""Run the unattended Regal, fast-overlay, and transparency camera suite."""

from __future__ import annotations

import argparse
import csv
import dataclasses
import datetime as dt
import json
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from palma_camera_suite import next_phase_overlay_cases, verified_apk
from palma_evidence import read_hierarchy, seed_errors
from palma_epd_test import Adb, RunSpec, connected_serials, remote_shell_quote, resolve_adb, run_one


PACKAGE = "dev.palma.screenscrub"
COMPONENT = f"{PACKAGE}/.AutomationAlias"
ACTION = f"{PACKAGE}.action.AUTOMATION"
LAUNCHER = "com.microsoft.launcher/.Launcher"
SETTINGS = "com.android.settings/.Settings"
MODE_ORDERS = (("Speed", "Regal", "HD"), ("HD", "Regal", "Speed"))
DISPLAY_FILTER = re.compile(
    r"PalmaHostMarker|PalmaScreenScrub|SurfaceFlinger|SDM|transferEpdc|commitEpdc|clearEpdcList|"
    r"waveform|update_mode|flags|Rect\[|marker|CMD_TCON|EUS|debounce|scheme|A2 mode|display mode|EBC|TCON",
    re.IGNORECASE,
)
REFRESH_MODES = {"Regal", "HD", "Speed"}
SEED_MS = 40_000


def now() -> str:
    return dt.datetime.now().astimezone().isoformat()


def bounds_center(bounds: str) -> tuple[int, int]:
    values = [int(value) for value in re.findall(r"\d+", bounds)]
    if len(values) != 4:
        raise RuntimeError(f"invalid UI bounds: {bounds}")
    return (values[0] + values[2]) // 2, (values[1] + values[3]) // 2


class BooxUi:
    def __init__(self, adb: Adb, raw_dir: Path):
        self.adb = adb
        self.raw_dir = raw_dir
        size = adb.run("shell", "wm", "size")
        match = re.search(r"(\d+)x(\d+)", size)
        if not match:
            raise RuntimeError(f"cannot resolve display size: {size}")
        self.width, self.height = map(int, match.groups())
        if (self.width, self.height) != (824, 1648) or "Override size" in size:
            raise RuntimeError("unverified BOOX navigation layout")
        self.panel_x = round(self.width * 548 / 824)
        self.refresh_x = round(self.width * 686 / 824)
        self.nav_y = round(self.height * 1600 / 1648)

    def dump(self, stem: str) -> tuple[ET.Element, Path]:
        path = self.raw_dir / f"{stem}.xml"
        xml = read_hierarchy(self.adb)
        path.write_text(xml, encoding="utf-8")
        return ET.fromstring(xml), path

    @staticmethod
    def panel_state(root: ET.Element) -> dict:
        parent = {child: node for node in root.iter() for child in node}
        title = ""
        modes: list[str] = []
        selected = ""
        for node in root.iter("node"):
            resource_id = node.attrib.get("resource-id", "")
            if resource_id == "com.android.systemui:id/e_ink_app_title":
                title = node.attrib.get("text", "")
            if resource_id != "com.android.systemui:id/e_ink_radio_text_view":
                continue
            text = node.attrib.get("text", "")
            if text not in REFRESH_MODES:
                continue
            modes.append(text)
            ancestor = parent.get(node)
            while ancestor is not None:
                if ancestor.attrib.get("selected") == "true":
                    if selected:
                        raise RuntimeError("ambiguous BOOX mode selection")
                    selected = text
                    break
                ancestor = parent.get(ancestor)
        return {"title": title, "modes": modes, "selected": selected}

    def ensure_panel(self, stem: str) -> tuple[ET.Element, dict, Path]:
        root, path = self.dump(f"{stem}-before-open")
        state = self.panel_state(root)
        if not state["title"]:
            self.adb.run("shell", "input", "tap", str(self.panel_x), str(self.nav_y))
            time.sleep(1.2)
            root, path = self.dump(f"{stem}-panel")
            state = self.panel_state(root)
        if state["title"] not in ("Microsoft Launcher", "Settings") or state["selected"] not in REFRESH_MODES:
            raise RuntimeError("unknown BOOX panel or selection")
        return root, state, path

    def select_mode(self, mode: str, stem: str, title: str = "Microsoft Launcher") -> dict:
        root, before, before_path = self.ensure_panel(stem)
        if before["title"] != title:
            raise RuntimeError("unexpected BOOX panel target")
        if mode not in before["modes"]:
            raise RuntimeError(f"mode {mode!r} unavailable for {before['title']!r}: {before['modes']}")
        if before["selected"] != mode:
            parent = {child: node for node in root.iter() for child in node}
            target = next(
                node
                for node in root.iter("node")
                if node.attrib.get("resource-id") == "com.android.systemui:id/e_ink_radio_text_view"
                and node.attrib.get("text") == mode
            )
            clickable = parent.get(target)
            while clickable is not None and clickable.attrib.get("clickable") != "true":
                clickable = parent.get(clickable)
            if clickable is None:
                raise RuntimeError(f"no clickable ancestor found for BOOX mode {mode}")
            x, y = bounds_center(clickable.attrib["bounds"])
            self.adb.run("shell", "input", "tap", str(x), str(y))
            time.sleep(1.5)
        after_root, after_path = self.dump(f"{stem}-verified")
        after = self.panel_state(after_root)
        if after["title"] != title or after["selected"] != mode:
            raise RuntimeError(f"BOOX mode selection did not verify: requested={mode}, observed={after}")
        return {
            "before": before,
            "after": after,
            "beforeHierarchy": str(before_path),
            "afterHierarchy": str(after_path),
        }

    def full_refresh(self, mode: str, pass_index: int) -> dict:
        host = now()
        device = self.adb.run("shell", "date", "+%Y-%m-%dT%H:%M:%S%z").strip()
        marker = f"BOOX_FULL_REFRESH mode={mode} pass={pass_index}/3 host={host} device={device}"
        self.adb.run("shell", "log", "-t", "PalmaHostMarker", marker)
        self.adb.run("shell", "input", "tap", str(self.refresh_x), str(self.nav_y))
        return {"pass": pass_index, "afterTapMonotonic": time.monotonic(), "hostTap": host, "deviceTap": device, "marker": marker}


def capture_modes(adb, ui):
    initial = {"foreground": foreground_package(adb)}
    for key, component, title in (("launcher", LAUNCHER, "Microsoft Launcher"), ("settings", SETTINGS, "Settings")):
        adb.run("shell", "am", "start", "-W", "-n", component)
        _, state, _ = ui.ensure_panel(f"preflight-{key}")
        adb.run("shell", "input", "keyevent", "BACK")
        if state["title"] != title:
            raise RuntimeError("cannot verify initial refresh modes")
        initial[key] = state["selected"]
    return initial


def restore_modes(adb, ui, initial):
    errors = []
    for key, component, title in (("launcher", LAUNCHER, "Microsoft Launcher"), ("settings", SETTINGS, "Settings")):
        try:
            adb.run("shell", "am", "start", "-W", "-n", component)
            ui.select_mode(initial[key], f"restore-{key}", title)
            adb.run("shell", "input", "keyevent", "BACK")
        except Exception as error:
            errors.append(f"{key}: {error}")
    return errors


def run_seed_trial(adb, ui, mode, host_run_id, holds, stem):
    adb.run("logcat", "-b", "all", "-c")
    started = time.monotonic()
    launch = launch_automation(adb, "overlay-seed-hold", host_run_id, [
        "--el", "quietMs", str(SEED_MS), "--el", "cameraPreconditionMs", "600",
        "--es", "overlayPresentation", "t0",
    ])
    initial = wait_for_log(adb, "SEED_WHITE_HOLD_BEGIN", 12)
    if f"SEED_WHITE_HOLD_BEGIN durationMs={SEED_MS}" not in initial or f"hostRunId={host_run_id} " not in initial:
        raise RuntimeError("unexpected seed duration or host; check installed build")
    resumed = foreground_package(adb)
    if resumed != LAUNCHER.split("/")[0]:
        raise RuntimeError("unexpected foreground during seed")
    selection = ui.select_mode(mode, stem)
    adb.run("shell", "input", "keyevent", "BACK")
    time.sleep(2.0)
    root, _ = ui.dump(f"{stem}-closed")
    state = ui.panel_state(root)
    if state["title"] or state["modes"] or foreground_package(adb) != resumed:
        raise RuntimeError("cannot verify unobstructed launcher")
    refreshes = []
    for number, hold in enumerate(holds, 1):
        if time.monotonic() - started + sum(holds[number - 1:]) + 2 > SEED_MS / 1000:
            raise RuntimeError("insufficient remaining seed time")
        refreshes.append(ui.full_refresh(mode, number))
        time.sleep(hold)
        adb.run("shell", "log", "-t", "PalmaHostMarker", f"SEED_EVALUATION_END_{host_run_id}_{number}")
    raw = wait_for_log(adb, f"AUTOMATION_END hostRunId={host_run_id} ", SEED_MS / 1000 + 5)
    return launch, resumed, selection, refreshes, raw


def wait_for_log(adb: Adb, needle: str, timeout: float) -> str:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        raw = adb.run("logcat", "-b", "all", "-d", "-v", "threadtime", check=False)
        if needle in raw:
            return raw
        time.sleep(0.25)
    raise TimeoutError(f"timed out waiting for log marker: {needle}")


def launch_automation(adb: Adb, experiment: str, host_run_id: str, extras: list[str]) -> str:
    command = [
        "shell", "am", "start", "-W", "-n", COMPONENT, "-a", ACTION,
        "--es", "experiment", experiment,
        "--es", "hostRunId", host_run_id,
        "--ez", "confirmSafe", "true",
        *extras,
    ]
    return adb.run(*command, check=False, timeout=30)


def sync_camera(adb):
    host = f"camera-sync-{time.monotonic_ns()}"
    launch_automation(adb, "camera-sync", host, ["--el", "blackMs", "1000", "--el", "whiteMs", "1000"])
    wait_for_log(adb, f"AUTOMATION_END hostRunId={host} result=camera synchronization complete", 15)


def show_slate(adb: Adb, index: int, total: int, title: str, detail: str, duration_ms: int = 2_500) -> None:
    host_run_id = f"slate-{index:03d}-{time.monotonic_ns()}"
    launch_automation(
        adb,
        "camera-slate",
        host_run_id,
        [
            "--ez", "cameraMode", "true",
            "--ei", "cameraIndex", str(index),
            "--ei", "cameraTotal", str(total),
            "--es", "cameraProfile", remote_shell_quote("PALMA NEXT-PHASE CAMERA SUITE"),
            "--es", "cameraTitle", remote_shell_quote(title),
            "--es", "cameraDetail", remote_shell_quote(detail),
            "--el", "cameraSlateMs", str(duration_ms),
        ],
    )
    raw = wait_for_log(adb, f"AUTOMATION_END hostRunId={host_run_id} ", duration_ms / 1000 + 8)
    expected = f"CAMERA_SLATE_BEGIN hostRunId={host_run_id} title={title[:40]} durationMs={duration_ms}"
    if raw.count(expected) != 1:
        raise RuntimeError("unverified camera slate title or duration")


def capture_temperature(adb: Adb) -> dict:
    battery = adb.run("shell", "dumpsys", "battery", check=False)
    thermal = adb.run(
        "shell", "sh", "-c",
        "'for z in /sys/class/thermal/thermal_zone*; do cat $z/type 2>/dev/null; cat $z/temp 2>/dev/null; done'",
        check=False,
    )
    return {"battery": battery, "thermal": thermal}


def parse_display_events(raw: str) -> dict:
    filtered = [line for line in raw.splitlines() if DISPLAY_FILTER.search(line)]
    waveforms = sorted(set(re.findall(r"waveform_mode\s*[=:]?\s*(\d+)", raw)))
    update_modes = sorted(set(re.findall(r"update_mode\s*[=:]?\s*(\d+)", raw)))
    flags = sorted(set(re.findall(r"flags\s*[=:]?\s*(0x[0-9a-fA-F]+|[0-9a-fA-F]+)", raw)))
    rectangles = sorted(set(re.findall(r"Rect\[([^]]+)\]", raw)))
    markers = sorted(set(re.findall(r"marker\[?(\d+)\]?", raw)))
    tcon = sorted(set(re.findall(r"CMD_TCON_[A-Z0-9_]+", raw)))
    return {
        "waveform": waveforms,
        "updateMode": update_modes,
        "flags": flags,
        "rectangle": rectangles,
        "marker": markers,
        "tconCommand": tcon,
        "filteredLines": filtered,
    }


def foreground_package(adb: Adb) -> str:
    activities = adb.run("shell", "dumpsys", "activity", "activities", check=False)
    match = re.search(r"mResumedActivity:.*? ([A-Za-z0-9._]+)/(?:[A-Za-z0-9._$]+)", activities)
    return match.group(1) if match else "unknown"


def run_regal_trial(
    adb: Adb,
    ui: BooxUi,
    output_dir: Path,
    index: int,
    total: int,
    block: int,
    trial_in_block: int,
    mode: str,
) -> dict:
    label = f"regal-block{block}-{trial_in_block}-{mode.lower()}"
    run_dir = output_dir / "camera" / "runs"
    show_slate(
        adb,
        index,
        total,
        f"RUN {index:03d} / {total:03d}",
        f"REGAL PHYSICAL TEST | MODE {mode.upper()} | TRIAL {block}/2 | 3 FULL REFRESHES",
    )
    host_start = now()
    device_start = adb.run("shell", "date", "+%Y-%m-%dT%H:%M:%S%z").strip()
    temperature = capture_temperature(adb)
    adb.run("shell", "am", "start", "-W", "-n", LAUNCHER)
    time.sleep(1.0)
    host_run_id = f"r{index:03d}-{label}"
    holds = (5.0, 5.0, 5.0)
    launch_output, resumed, selection, refreshes, raw = run_seed_trial(
        adb, ui, mode, host_run_id, holds, f"run-{index:03d}-{mode.lower()}",
    )
    errors = seed_errors(raw, host_run_id, mode, holds, SEED_MS)
    parsed = parse_display_events(raw)
    host_end = now()
    device_end = adb.run("shell", "date", "+%Y-%m-%dT%H:%M:%S%z").strip()
    stem = f"run_{index:03d}"
    (run_dir / f"{stem}-logcat.txt").write_text(raw, encoding="utf-8")
    (run_dir / f"{stem}-filtered.txt").write_text("\n".join(parsed.pop("filteredLines")) + "\n", encoding="utf-8")
    (run_dir / f"{stem}-launch.txt").write_text(launch_output, encoding="utf-8")
    record = {
        "run": index,
        "section": "A_REGAL_HD_SPEED",
        "testName": label,
        "parameters": {"mode": mode, "trialBlock": block, "orderInBlock": trial_in_block, "refreshPasses": 3},
        "hostStart": host_start,
        "deviceStart": device_start,
        "hostEnd": host_end,
        "deviceEnd": device_end,
        "foregroundPackage": resumed,
        "booxSelectedMode": selection["after"]["selected"],
        "modeSelection": selection,
        "refreshes": refreshes,
        "temperatureProxy": temperature,
        "scheme": "see filtered log",
        "displayMode": "see filtered log",
        "a2": "see filtered log",
        "eus": "see filtered log",
        "et": "see filtered log",
        "debounce": "see filtered log",
        **parsed,
        "overlayMode": "T0 seed hold",
        "bandCount": None,
        "direction": None,
        "duplicateCount": None,
        "phaseTiming": f"checker 600 ms; inverse 600 ms; white hold {SEED_MS} ms",
        "actualElapsedDuration": None,
        "errors": errors,
        "physicalResult": "INVALID" if errors else "PENDING_CAMERA",
    }
    (run_dir / f"{stem}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def overlay_record(spec: RunSpec, parsed: dict, index: int) -> dict:
    errors = list(parsed.get("validationErrors", ["missing validation"]))
    for key in ("timedOut", "fatalOrAnr", "automationRejected"):
        if parsed.get(key):
            errors.append(key)
    if not parsed.get("automationEnd") or parsed.get("observedPresentation") != spec.overlay_presentation:
        errors.append("missing completion or presentation mismatch")
    return {
        "run": index,
        "section": "B_FAST_OVERLAY" if index <= 31 else "C_PROGRESSIVE_TRANSPARENCY",
        "testName": spec.label,
        "parameters": dataclasses.asdict(spec),
        "hostStart": parsed.get("runBegin"),
        "deviceStart": None,
        "hostEnd": parsed.get("runEnd"),
        "deviceEnd": None,
        "foregroundPackage": "captured in run log",
        "booxSelectedMode": "unchanged",
        "scheme": "see run log",
        "displayMode": "see run log",
        "a2": "see run log",
        "eus": "see run log",
        "et": "see run log",
        "debounce": "see run log",
        "waveform": [event["waveform"] for event in parsed.get("surfaceFlinger", [])],
        "updateMode": [event["updateMode"] for event in parsed.get("sdmDuringRun", [])],
        "flags": [event["flags"] for event in parsed.get("surfaceFlinger", [])],
        "rectangle": [event["rect"] for event in parsed.get("surfaceFlinger", [])],
        "marker": [event["marker"] for event in parsed.get("surfaceFlinger", [])],
        "tconCommand": [],
        "overlayMode": spec.overlay_presentation.upper(),
        "requestedPresentation": spec.overlay_presentation,
        "observedPresentation": parsed.get("observedPresentation"),
        "bandCount": spec.bands,
        "direction": "bottom-to-top" if spec.bottom_to_top else "top-to-bottom",
        "duplicateCount": spec.duplicates,
        "phaseTiming": {"blackMs": spec.black_ms, "whiteMs": spec.white_ms},
        "actualElapsedDuration": parsed.get("hostDurationSeconds"),
        "errors": errors,
        "physicalResult": "INVALID" if errors else "PENDING_CAMERA",
    }


def planned_records() -> list[dict]:
    records: list[dict] = []
    index = 1
    for block, order in enumerate(MODE_ORDERS, 1):
        for trial_in_block, mode in enumerate(order, 1):
            records.append(
                {
                    "run": index,
                    "section": "A_REGAL_HD_SPEED",
                    "testName": f"regal-block{block}-{trial_in_block}-{mode.lower()}",
                    "parameters": {"mode": mode, "trialBlock": block, "orderInBlock": trial_in_block, "refreshPasses": 3},
                    "booxSelectedMode": None,
                    "overlayMode": "T0 seed hold",
                    "bandCount": None,
                    "direction": None,
                    "duplicateCount": None,
                    "phaseTiming": f"checker 600 ms; inverse 600 ms; white hold {SEED_MS} ms",
                    "waveform": [],
                    "updateMode": [],
                    "flags": [],
                    "rectangle": [],
                    "marker": [],
                    "tconCommand": [],
                    "physicalResult": "PLANNED_NOT_RUN",
                }
            )
            index += 1
    for spec in next_phase_overlay_cases():
        records.append(
            {
                "run": index,
                "section": "B_FAST_OVERLAY" if index <= 31 else "C_PROGRESSIVE_TRANSPARENCY",
                "testName": spec.label,
                "parameters": dataclasses.asdict(spec),
                "booxSelectedMode": "unchanged",
                "overlayMode": spec.overlay_presentation.upper(),
                "requestedPresentation": spec.overlay_presentation,
                "observedPresentation": None,
                "bandCount": spec.bands,
                "direction": "bottom-to-top" if spec.bottom_to_top else "top-to-bottom",
                "duplicateCount": spec.duplicates,
                "phaseTiming": {"blackMs": spec.black_ms, "whiteMs": spec.white_ms},
                "waveform": [],
                "updateMode": [],
                "flags": [],
                "rectangle": [],
                "marker": [],
                "tconCommand": [],
                "physicalResult": "PLANNED_NOT_RUN",
            }
        )
        index += 1
    return records


def write_manifests(output_dir: Path, records: list[dict], metadata: dict) -> None:
    (output_dir / "camera_manifest.json").write_text(json.dumps({"metadata": metadata, "runs": records}, indent=2), encoding="utf-8")
    fields = ["run", "section", "testName", "overlayMode", "bandCount", "direction", "duplicateCount", "phaseTiming", "booxSelectedMode", "waveform", "updateMode", "flags", "rectangle", "marker", "tconCommand", "physicalResult", "requestedPresentation", "observedPresentation", "errors"]
    with (output_dir / "camera_manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for record in records:
            writer.writerow({key: json.dumps(record.get(key)) if isinstance(record.get(key), (list, dict)) else record.get(key) for key in fields})
    rows = [
        "# Palma next-phase camera manifest",
        "",
        "Only executed, software-valid rows are eligible for external camera review.",
        "",
        "| Run | Section | Test | BOOX mode | Requested | Observed | Parameters | Physical result |",
        "| ---: | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for record in records:
        rows.append(
            f"| {record['run']:03d} | {record['section']} | {record['testName']} | "
            f"{record.get('booxSelectedMode', '')} | {record.get('overlayMode', '')} | "
            f"{record.get('observedPresentation', '')} | "
            f"`{json.dumps(record.get('parameters', {}), separators=(',', ':'))}` | {record['physicalResult']} |"
        )
    (output_dir / "camera_manifest.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb")
    parser.add_argument("--serial")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true", help="Validate selectors/slates only; never run the physical matrix")
    args = parser.parse_args()
    adb_path = resolve_adb(args.adb)
    serials = connected_serials(adb_path)
    serial = args.serial or (serials[0] if len(serials) == 1 else "")
    if not serial or serial not in serials:
        raise RuntimeError(f"expected the connected Palma, found {serials}")
    adb = Adb(adb_path, serial)
    output_dir = args.output.resolve()
    if output_dir.exists() and any(output_dir.iterdir()):
        raise RuntimeError("use an empty output directory to preserve prior evidence")
    camera_dir = output_dir / "camera"
    runs_dir = camera_dir / "runs"
    raw_dir = output_dir / "software-analysis" / "raw"
    runs_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    ui = BooxUi(adb, raw_dir)
    total = 43
    records: list[dict] = []
    metadata = {"startedAt": now(), "serial": serial, "totalRuns": total, "physicalEvidence": "EXTERNAL CAMERA REQUIRED"}
    apk_hash = verified_apk(adb)
    metadata["apkSha256"] = apk_hash

    initial = capture_modes(adb, ui)
    metadata["initialState"] = initial

    if args.smoke:
        show_slate(adb, 1, total, "SMOKE TEST", "SELECTORS AND SLATE ONLY", 800)
        metadata["smokeOnly"] = True
        metadata["status"] = "PLANNED_NOT_RUN"
        write_manifests(output_dir, planned_records(), metadata)
        return 0

    log_handle = (camera_dir / "logcat.txt").open("w", encoding="utf-8")
    collector = subprocess.Popen(
        [str(adb_path), "-s", serial, "logcat", "-b", "all", "-v", "threadtime"],
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    restoration_errors: list[str] = []
    try:
        show_slate(adb, 0, total, "PALMA NEXT-PHASE", "CAMERA SUITE STARTING | DO NOT TOUCH DEVICE", 5_000)
        sync_camera(adb)
        index = 1
        for block, order in enumerate(MODE_ORDERS, 1):
            for order_index, mode in enumerate(order, 1):
                records.append(run_regal_trial(adb, ui, output_dir, index, total, block, order_index, mode))
                write_manifests(output_dir, records, metadata)
                index += 1

        overlay_specs = next_phase_overlay_cases()
        for spec in overlay_specs:
            camera_spec = dataclasses.replace(
                spec,
                camera_index=index,
                camera_total=total,
                camera_profile="PALMA NEXT-PHASE CAMERA SUITE",
                camera_title=f"RUN {index:03d} / {total:03d}",
            )
            parsed = run_one(adb, camera_spec, index, runs_dir)
            records.append(overlay_record(camera_spec, parsed, index))
            write_manifests(output_dir, records, metadata)
            index += 1
        show_slate(adb, total + 1, total, "PALMA NEXT-PHASE", f"CAMERA SUITE COMPLETE | RUNS {len(records)} | PHYSICAL RESULTS PENDING", 10_000)
    finally:
        adb.run("shell", "am", "force-stop", PACKAGE, check=False)
        restoration_errors.extend(restore_modes(adb, ui, initial))
        collector.terminate()
        try:
            collector.wait(timeout=5)
        except subprocess.TimeoutExpired:
            collector.kill()
        log_handle.close()
        raw = (camera_dir / "logcat.txt").read_text(encoding="utf-8", errors="replace")
        (camera_dir / "app.log").write_text("\n".join(line for line in raw.splitlines() if "PalmaScreenScrub" in line) + "\n", encoding="utf-8")
        (camera_dir / "surfaceflinger.txt").write_text("\n".join(line for line in raw.splitlines() if "SurfaceFlinger" in line) + "\n", encoding="utf-8")
        (camera_dir / "sdm.txt").write_text("\n".join(line for line in raw.splitlines() if "SDM" in line or "transferEpdc" in line or "commitEpdc" in line) + "\n", encoding="utf-8")
        (camera_dir / "tcon.txt").write_text("\n".join(line for line in raw.splitlines() if "TCON" in line or "EBC" in line) + "\n", encoding="utf-8")
        metadata["endedAt"] = now()
        metadata["restorationErrors"] = restoration_errors
        write_manifests(output_dir, records, metadata)
    return 1 if restoration_errors or any(record.get("errors") for record in records) else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise
