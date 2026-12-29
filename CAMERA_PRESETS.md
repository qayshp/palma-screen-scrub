# Camera plans and pitfalls

Start with the [recording guide](CAMERA_SUITE.md) for any device work. Plan generation needs neither ADB nor a camera. [Field notes](docs/FIELD_NOTES.md) separate planned cases, software-valid runs and visual observations.

## Host-only checks

From the project root with Python 3.12, use fresh output directories. These commands create local files; do not reuse a plan folder for a recording. The repository ignores `outputs/`. Substitute `python3` if needed.

```sh
python -B tools/palma_visual_prescreen.py prepare --output outputs/prescreen
python -B tools/palma_short_camera_suite.py --prepare-only --output outputs/short-plan
python -B tools/palma_corrective_overlay_suite.py --prepare-only --output outputs/corrective-plan
```

| Look under the specified directory | Expected without private inputs |
| --- | --- |
| `VISUAL_PRESCREEN_STATE.json` | Six candidates awaiting judgment. |
| `SHORT_CAMERA_MANIFEST.json` | `PENDING_VISUAL_PRESCREEN`, 16 provisional rows. Classifications can change the selection. |
| `CORRECTIVE_CAMERA_MANIFEST.json` | `PLANNED_NOT_RUN`, ten rows. Check 8/9 request T1/T2. |

For the two suites, `CAMERA_REVIEW_INDEX.json` contains **estimated** offsets until execution. A plan does not exercise the app. Check each tool's `--help` before use. Do not substitute `--smoke` for a host-only plan.

## Which runner?

- [palma_camera_suite.py](tools/palma_camera_suite.py) takes `--profile`. `comprehensive-camera` (33, default) reproduces the August 19 design. `smoke-camera` (7), `core-camera` (30) and `full-camera` (94) are earlier comparison sets. `next-phase-overlay` (37) contains 25 fast and 12 presentation cases.
- [palma_next_phase_suite.py](tools/palma_next_phase_suite.py) is the separate **FULL_CAMERA** design, 6 BOOX UI trials plus those 37 overlay cases. Even `--smoke` uses a real device, visits BOOX controls and displays slates. The historical smoke run did not execute the 43-case matrix.
- [palma_visual_prescreen.py](tools/palma_visual_prescreen.py) provides inputs for [SHORT_CAMERA](tools/palma_short_camera_suite.py). After authorized setup, alternate `run-next` and `classify CLEAN`, `classify RESIDUAL` or `classify UNCERTAIN` with the same `--serial SERIAL --output outputs/prescreen`. The former pauses the debug app, the latter resumes and force-stops it. Finish the pair before disconnecting. Check `status`. Pass `--prescreen-state outputs/prescreen/VISUAL_PRESCREEN_STATE.json` to the short runner once all six have been classified.
- [Corrective overlay](tools/palma_corrective_overlay_suite.py) drops the BOOX mode trials and checks for E-Ink Wise obstruction before seeding and again before the scrub. Four-second evaluation holds. The white baseline before scrubbing is now five seconds (formerly 800 ms) to allow the second UI check. This changes the protocol: repeat controls, don't pool the new trials with the old ones. For short and corrective execution use a **new** output directory, replace `--prepare-only` with `--serial SERIAL --confirmed-recording` only after recording is confirmed, and supply completed prescreen state for short.

## Known validity traps

- **Presentation.** [Earlier builds dropped T1/T2](docs/FIELD_NOTES.md#presentation-mismatch). Current automation forwards them through the prelude. For ordinary `overlay-scrub` inspect `requestedPresentation`, `observedPresentation`, errors and every band's submissions. T0 = opaque; T1 and T2 require a transparent transition after white. Automated runs reveal a white underlay, not proof of progressive reveal in another app. A paused prescreen is not a completed trial. Use a fresh prescreen on the same device and APK before short execution.
- **T2 overlap is not validated.** [check_bands](tools/palma_evidence.py) checks first-black order and phases within each band. The [synthetic T2 trace](tools/test_palma_evidence.py) finishes band 1 before starting band 2 and still passes. Do not promote a T2 label to evidence of pipelining. For a single Progressive pass, inspect `OVERLAY_STATE` and `monotonicNs` against [runPipelinedSweep](app/src/main/java/dev/palma/screenscrub/OverlayScrubController.kt): the next band should start black as the prior one turns white, before that prior band becomes transparent. Report missing timing, unexpected order or compressed dwell separately. Submission is not physical completion.
- **Timing.** [Shared checks](tools/palma_evidence.py) pair holds inside a single run, reject stale/ambiguous bounds and require duration within 250 ms of the requested hold. [Old parser failure](docs/FIELD_NOTES.md#timing-mismatch). Executed overlay windows use host monotonic time at the midpoint of the marker command (reject round trips over 1 s), plus within-run device deltas. Physical windows start after the tap returns. These are suite-relative estimates, not video timestamps. Verify slates, synchronization, interruptions and the actual white interval visually. Changing time zones or delaying the camera must not move a score to a different trial.
- **Seed.** [Four old trials lost the overlay early](docs/FIELD_NOTES.md). Only guarded `overlay-seed-hold` accepts up to 40 s; ordinary quiet holds remain capped at 15 s. Short uses 3/3/5 s and next-phase 5/5/5 s for evaluations. Require an unobstructed launcher, correct mode, all three tap and evaluation-end markers between white begin/end, sufficient time and uninterrupted visible coverage. A marker does not prove a refresh. Discard the row if any check fails or there was no visible residual.
- **UI and restoration.** Short and next-phase assume English labels, Microsoft Launcher, Settings and 824 × 1648 navigation coordinates. Check layout and record both modes and foreground first. Verify E-Ink Wise is closed and [verify restoration](REGAL_USERSPACE_PATH.md#restoration) independently. Unknown selection stops the trial; there is no guessed fallback. Corrective requires both obstruction checks to pass, including a timely one during preconditioning.
- **Privacy.** UI captures create a unique `/data/local/tmp/palma-<random>/tree.xml`, validate the result and attempt verified removal. A disconnect may leave it behind. Check only the exact runner-created path with owner approval. The host copy is private. Do not reuse or delete unrelated XML. After any interruption check for leftover overlays, paused app, incorrect foreground or mode changes before a new attempt.

## Offline replay

Run `python -B tools/replay_palma_camera.py PATH_TO_SUITE` on a private prescreen, short, corrective or next-phase directory. It reads the saved traces and writes JSON to stdout, not to the archive. Exit 1 with JSON means one or more invalid rows; missing/inconsistent files can instead stop replay with an exception. Empty errors mean only that the supported software checks passed. Historical inputs may lack hash, UI, marker-latency and restoration evidence. For the separate comprehensive format use the [review join](CAMERA_SUITE.md#joining-a-review). See [archive results](docs/FIELD_NOTES.md#offline-reanalysis).
