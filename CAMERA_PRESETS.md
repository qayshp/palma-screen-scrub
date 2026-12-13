# Camera plans and pitfalls

Start with the [recording guide](CAMERA_SUITE.md) for any device work. Plan generation needs neither ADB nor a camera. [Field notes](docs/FIELD_NOTES.md) separate planned cases, software-valid runs and visual observations.

## Host-only checks

From the project root with Python 3.12, use fresh output directories. These commands create local files and may overwrite previous plans. The repository ignores `outputs/`. Substitute `python3` if needed.

```sh
python -B tools/palma_visual_prescreen.py prepare --output outputs/prescreen
python -B tools/palma_short_camera_suite.py --prepare-only --output outputs/short-plan
python -B tools/palma_corrective_overlay_suite.py --prepare-only --output outputs/corrective-plan
```

| Look under the specified directory | Expected without private inputs at `f8e308b` |
| --- | --- |
| `VISUAL_PRESCREEN_STATE.json` | Six candidates awaiting judgment. |
| `SHORT_CAMERA_MANIFEST.json` | `PENDING_VISUAL_PRESCREEN`, 16 provisional rows. Classifications can change the selection. |
| `CORRECTIVE_CAMERA_MANIFEST.json` | `PLANNED_NOT_RUN`, ten rows. Check 8/9 request T1/T2. |

For the two suites, `CAMERA_REVIEW_INDEX.json` contains **estimated** offsets until execution. A plan does not exercise the app. Check each tool's `--help` before use. Do not substitute `--smoke` for a host-only plan.

## Which runner?

- [palma_camera_suite.py](tools/palma_camera_suite.py) takes `--profile`. `comprehensive-camera` (33, default) reproduces the August 19 design. `smoke-camera` (7), `core-camera` (30) and `full-camera` (94) are earlier comparison sets. `next-phase-overlay` (37) contains 25 fast and 12 presentation cases.
- [palma_next_phase_suite.py](tools/palma_next_phase_suite.py) is the separate **FULL_CAMERA** design, 6 BOOX UI trials plus those 37 overlay cases. Even `--smoke` uses a real device, visits BOOX controls and displays slates. The historical smoke run did not execute the 43-case matrix.
- [palma_visual_prescreen.py](tools/palma_visual_prescreen.py) provides inputs for [SHORT_CAMERA](tools/palma_short_camera_suite.py). After authorized setup, alternate `run-next` and `classify CLEAN`, `classify RESIDUAL` or `classify UNCERTAIN` with the same `--serial SERIAL --output outputs/prescreen`. The former pauses the debug app, the latter resumes and force-stops it. Finish the pair before disconnecting. Check `status`. Pass `--prescreen-state outputs/prescreen/VISUAL_PRESCREEN_STATE.json` to the short runner once all six have been classified.
- [Corrective overlay](tools/palma_corrective_overlay_suite.py) drops the BOOX mode trials and checks for E-Ink Wise obstruction before seeding and again before the scrub. Four-second evaluation holds. For short and corrective execution use a **new** output directory, replace `--prepare-only` with `--serial SERIAL --confirmed-recording` only after recording is confirmed, and supply completed prescreen state for short.

## Known validity traps

- T1/T2 are **requests**. At `f8e308b` the [camera prelude drops presentation](docs/FIELD_NOTES.md#presentation-mismatch). Do not use these presets to validate Progressive until that path is corrected. Verify the start mode and actual band state sequence even after a fix.
- A negative or cross-run hold is invalid. Inspect the [stale-end example](docs/FIELD_NOTES.md#timing-mismatch) and the raw marker order before using review windows. Corrective offsets also subtract host-local suite start from device-local log times. A one-hour clock mismatch shifts the windows by 3,600 seconds without changing their duration. Align clocks and video origin against the recorded countdown and slates.
- **Do not use the short or next-phase BOOX blocks for a three-pass comparison as written.** They request 22 or 26 seconds of seeded white respectively. [ScrubConfig](app/src/main/java/dev/palma/screenscrub/ScrubConfig.kt) caps the hold at 15 seconds. Allow for selection, settling, ADB latency and all observation intervals. Require `SEED_WHITE_HOLD_BEGIN` before the first refresh and `SEED_WHITE_HOLD_END` after the last evaluation interval, with uninterrupted coverage in the video. [All four short trials lost the seed early](docs/FIELD_NOTES.md). This limit concerns the system-refresh seed, not the four-second corrective holds.
- **UI trees on the device:** next-phase and short use `/sdcard/palma-next-phase-ui.xml`, corrective uses `/sdcard/palma-corrective-eink-wise.xml`. They can overwrite an existing file, reuse stale output after a failed dump and leave private XML behind. Before running, confirm the paths are unused and agree on storage and cleanup with the owner. If capture freshness is uncertain, discard the result. Verify owner-approved cleanup of only runner-created files, including after interruptions. Future tooling should use unique paths, require a successful new dump and verify cleanup.
- BOOX UI trials expect the recorded English UI, Microsoft Launcher, Android Settings and device-specific coordinates based on 824 × 1648. Verify layout, foreground and both selections manually. Stop if they differ or are unknown. Hidden content behind E-Ink Wise is unscorable. Short and next-phase restoration can fall back to Regal/HD, so [verify the final modes](REGAL_USERSPACE_PATH.md#restoration).
