# Correlating a panel recording with logs

For offline work start with the [host-only plans](CAMERA_PRESETS.md#host-only-checks). For a simple comparison use the [manual protocol](DEBUG_CAPTURE.md). This guide covers the fixed 33-run `comprehensive-camera` design and how to score it. Other [presets](CAMERA_PRESETS.md) have different schemas, requirements and known validity problems.

## Before any live runner

1. Get device-owner agreement for the target device, actions, data collection and recording. Use a dedicated non-sensitive screen. Several tools **clear device log buffers**, force-stop the app, capture all-buffer logs, gather diagnostics or dump UI trees. Some also simulate taps and change app-specific modes. Preserve needed logs first. Use fresh private output directories and follow [privacy rules](AGENTS.md#evidence-and-privacy).
2. [Build and identify](VALIDATION.md) a debug APK. [Verify the installed version and hash](ADB_LIVE_EXPERIMENTS.md) against that exact local APK. Live camera runners require a Palma, debuggable package, single installed base APK and SHA-256 matching the local debug APK. Historical runs did not all enforce this. Do not install or grant permissions automatically. The SDK variant is needed for historical SDK controls.
3. Check overlay access and the **existing Accessibility service state** before execution. Comprehensive run 32 always requests the logical-white experiment. If the service is active it can take a screenshot without a new prompt. Without specific capture authorization, proceed only if the service is confirmed inactive or the chosen plan excludes this case. Do not toggle it for the owner. Review [UI dump and seed risks](CAMERA_PRESETS.md#known-validity-traps) for other presets. Mark unavailable, rejected, obstructed and unseeded cases separately.
4. Use Python 3.12 with ADB on PATH, `--serial SERIAL` for the verified target and `--adb` with the executable path if needed. [Discovery](tools/palma_epd_test.py) checks a legacy workspace path using `parents[3]` even with explicit ADB. Avoid a checkout directly under a filesystem root. No sibling SDK or proprietary harness is needed.
5. Fix orientation, lighting, refresh mode and content, except for intentional mode trials. Record ambient conditions and any changes. Frame the entire panel and bezel. Lock exposure/focus, use 60 fps or higher where possible and check that a ghost is visible. Start the camera and **wait for the operator to confirm it is recording**. The comprehensive runner has no confirmation flag.

The [automation alias](app/src/main/AndroidManifest.xml) is exported. [Dispatch](app/src/main/java/dev/palma/screenscrub/MainActivity.kt) checks the debuggable flag, `confirmSafe=true` and known experiment names. The extra is not caller authentication.

## Live comprehensive comparison

Only after the checks above, from the repository root, replace `SERIAL` and choose an unused directory:

```sh
python -B tools/palma_camera_suite.py --profile comprehensive-camera --serial SERIAL --output outputs/comprehensive-run
```

Leave the device untouched through the COMPLETE slate. Check for interruption, skipped actions, crashes, timeouts and restoration before declaring a complete session. A resumed or limited suite is not an uninterrupted recording. Preserve the original media and hash privately.

| Runs | Question |
| --- | --- |
| 1–3 | Does the checker-derived ghost survive a no-clean hold, clear with 16 × 220 ms, and show misses at 31 ms? |
| 4–11 | How do Android invalidation, public SDK calls and native View requests compare? |
| 12 | Global `0xff0023` mode `0x62` → 50 ms settle → `0xff0017`. Did the full SDM event actually precede the wait? |
| 13–18 | Do per-transition waits prevent missed bands as settle drops from 30 ms or band count rises? |
| 19–28 | Compare whole-frame, checker, public waits, duplicate submissions, reverse direction and alternating modes. |
| 29–33 | Compare overlays, optional accessibility and the final 16 × 220 ms control. |

Match the visible slate number and host ID to `manifest.json`, `manifest.md`, per-run JSON and raw/filtered logs. Check `suite-logcat.txt` and the before/after snapshots for context. Score each five-second quiet hold against its seed. Record coverage, missed bands, confidence and any late movement. A software completion, full SDM rectangle or returned wait cannot establish panel clearing. Compare with the [August 19 results](CAMERA_VALIDATION_FINDINGS_2026-08-19.md).

## Joining a review

For this runner only, give [merge_camera_review.py](tools/merge_camera_review.py) a suite directory containing the original array `manifest.json` and a separately prepared UTF-8 JSON review. The review object needs `source_video`, `duration_seconds`, `review_note`, `key_findings` (list of strings) and `runs` (array). Each run needs integer `run`, `visual_result`, `confidence`, `notes` and `representative_hold_time_seconds`. Check for exactly one entry per visible run including skipped tests. The merger uses the number before `/` in `visibleRunId` and requires contiguous keys from 1. Duplicate, missing or extra run numbers are rejected. A matching key does not verify the video or its timing.

```sh
python -B tools/merge_camera_review.py outputs/comprehensive-run outputs/review.json --output outputs/join-review
```

Verify row count, ID pairing and `MERGED_CAMERA_AND_LOG_EVIDENCE` JSON, CSV and Markdown. Never mix a short/corrective review index with this manifest. Share only reviewed, redacted findings.

## Software-only evidence from a device

[palma_epd_test.py](tools/palma_epd_test.py) also runs live ADB tests without scoring the panel. It defaults to the full matrix. For a **single authorized live** API case use `python -B tools/palma_epd_test.py --matrix api --limit 1 --serial SERIAL --output outputs/api-run`. Later, offline, `python -B tools/analyze_palma_epd_results.py outputs/api-run` regenerates enriched JSON and analysis in that directory. Work on a copy. [August 18 findings](AUTOMATED_FINDINGS_2026-08-18.md) explain the limits of these logs.
