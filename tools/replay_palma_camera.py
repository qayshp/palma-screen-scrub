"""Recheck saved short, corrective or prescreen traces without ADB or artifact writes."""

import argparse
import json
from pathlib import Path

from palma_epd_test import RunSpec, parse_run
from palma_evidence import overlay_evidence, seed_errors
from palma_next_phase_suite import SEED_MS, overlay_record
from palma_visual_prescreen import CANDIDATES, QUIET_HOLD_MS


def audit(folder):
    prescreen = folder / "VISUAL_PRESCREEN_STATE.json"
    if prescreen.is_file():
        for item in CANDIDATES:
            label = item["id"]
            path = folder / "runs" / (label + "-logcat.txt")
            spec = RunSpec("overlay-scrub", label, bands=item["bands"], duplicates=item["duplicates"],
                           black_ms=item["phaseMs"], white_ms=item["phaseMs"],
                           bottom_to_top=item["reverse"], camera_mode=True, quiet_ms=QUIET_HOLD_MS,
                           overlay_presentation=item["presentation"])
            evidence = overlay_evidence(path.read_text(encoding="utf-8", errors="replace"),
                                        "prescreen-" + label, spec, paused=True)
            yield {"label": label, **evidence}
        return

    runs = folder / "camera" / "runs"
    manifest = next((folder / name for name in ("SHORT_CAMERA_MANIFEST.json", "CORRECTIVE_CAMERA_MANIFEST.json",
                                                 "camera_manifest.json") if (folder / name).is_file()), None)
    if not manifest:
        raise ValueError("missing camera manifest")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if data["metadata"].get("status") in ("PLANNED_NOT_RUN", "PENDING_VISUAL_PRESCREEN"):
        raise ValueError("a plan is not a recording")
    rows = data["runs"]
    total = data["metadata"]["totalRuns"]
    if not total or [row["run"] for row in rows] != list(range(1, total + 1)):
        raise ValueError("missing, duplicate or unordered runs")
    for row in rows:
        index = row["run"]
        params = row["parameters"]
        prior_errors = []
        if (row.get("errors") or row.get("softwareErrors") or row.get("physicalResult") == "INVALID"
                or row.get("run_validity", "VALID") != "VALID" or row.get("physical_result") == "INVALID"):
            prior_errors.append("invalid in saved manifest")
        if row.get("section", "").startswith("A_"):
            raw = (runs / f"run_{index:03d}-logcat.txt").read_text(encoding="utf-8", errors="replace")
            host = f"r{index:03d}-" + row["testName"]
            errors = seed_errors(raw, host, params["mode"], params.get("evaluationHoldsSeconds", [5] * 3), SEED_MS)
            yield {"run": index, "label": row["testName"], "validationErrors": prior_errors + errors}
            continue
        files = list(runs.glob(f"{index:03d}-*-raw-logcat.txt"))
        if len(files) != 1:
            raise ValueError(f"missing or ambiguous raw trace: run {index}")
        path = files[0]
        saved = json.loads(path.with_name(path.name.removesuffix("-raw-logcat.txt") + ".json").read_text(encoding="utf-8"))
        spec = RunSpec(**saved["spec"])
        host = f"r{index:03d}-{spec.label}"[:80]
        if (saved["hostRunId"] != host or spec.experiment != "overlay-scrub"
                or any(params.get(key) != value for key, value in saved["spec"].items())):
            raise ValueError(f"run {index}: manifest disagrees with saved request")
        parsed = parse_run(spec, host, path.read_text(encoding="utf-8", errors="replace"),
                           saved["hostDurationSeconds"], saved["timedOut"])
        errors = prior_errors + overlay_record(spec, parsed, index)["errors"]
        if saved.get("validationErrors") or saved.get("markerRoundTripSeconds", 0) > 1:
            errors.append("invalid in saved software record")
        yield {"run": index, "label": spec.label, "requestedPresentation": spec.overlay_presentation,
               "observedPresentation": parsed["observedPresentation"],
               "holdDurationSeconds": parsed.get("holdDurationSeconds"), "validationErrors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    rows = list(audit(args.folder))
    print(json.dumps(rows, indent=2))
    return int(any(row["validationErrors"] for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
