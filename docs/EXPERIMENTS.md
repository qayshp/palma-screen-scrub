# Experiment and artifact index

Start at [status](../IMPLEMENTATION_STATUS.md) for current work. This index maps historical inputs to the smallest useful reproduction. The August tests predate Git; use [APK identities](FIELD_NOTES.md#pre-git-apk-identities), not the nearest commit date. None of the recorded software events establishes a physical refresh.

The [public source snapshot and checksum](../README.md#source-snapshot) preserve the tools and synthetic tests at `1ebc87f`, not the private captures or an installable app.

## What to keep and where

| Question | Portable record or tool | What stays private or external |
| --- | --- | --- |
| Which refresh reached the driver? | [SDK and firmware mapping](../ONYX_API_INVENTORY_NOTES.md), [matrix](../AUTOMATED_FINDINGS_2026-08-18.md), [queues](../DEEP_PIPELINE_FINDINGS_2026-08-18.md), [downstream](../DOWNSTREAM_PIPELINE_FINDINGS_2026-08-19.md), [ordering](../STATIC_ORDERING_FINDINGS_2026-08-19.md). The two loose Aug 18 mapping and native GC notes describe this same investigation. | Logs, installed binaries, SDK listings, firmware images, Ghidra project, `DecompileEpdTargets.java` and extracts. Three empty library placeholders are not evidence. |
| Do system Full Refresh, a button press and a mode change look alike? | [Offline protocol below](#replay-system-controls), [Regal policy](../REGAL_PACKAGE_POLICY_FINDINGS.md) and [UI route](../REGAL_USERSPACE_PATH.md). | UI trees, preflight/restore images, system settings, logs, original collectors and reports. |
| What actually cleared? | [Camera review](../CAMERA_VALIDATION_FINDINGS_2026-08-19.md), [corrections and frame measurements](FIELD_NOTES.md#offline-reanalysis), [trace replay](../CAMERA_PRESETS.md#offline-replay), [frame tools](../VALIDATION.md#checker-stills). Check executed mode and hold length before comparing trials. | Raw clips, stills, sidecars and reviews. The comprehensive video is missing; the later corrective video is not a substitute. |
| Which app and device were involved? | [Launcher evidence](FIELD_NOTES.md#2026-08-23--why-launch-priorities-changed), [build lineage](PROJECT_HISTORY.md), [repair comparison](REPAIR_EVIDENCE.md). | Local APKs, install logs, identifiers, correspondence and service photos. No signed distribution implied. |

**Custody at the 2026-12-29 UTC pause.** A private local archive holds 2,476 selected sibling outputs; a separate 144-file supplement includes the original helpers, five ignored smoke/validation folders, ten local APK files (not ten versions), build logs and prior validation outputs. Both were read back against file hashes. Media and repair evidence are separate. This is not a complete workstation image or an off-machine backup. [Request a redacted extract](../AGENTS.md#evidence-and-privacy) using the date and IDs below. Never upload the archive, overwrite a source capture or assume a generated report is safe to share.

**External examples.** Both local Onyx demo trees matched the [pinned demo](../ONYX_API_INVENTORY_NOTES.md). The two unmodified comparison checkouts were [ebc-dev at 3c4c88b](https://gitlab.com/smaeul/ebc-dev/-/tree/3c4c88b689c9fa43b50520ba7d818358add7ecc9) and [ebc-dev-reverse-engineering at 1a089fc](https://github.com/Ralim/ebc-dev-reverse-engineering/tree/1a089fc524840cc9107f2b0b69f6bbb09d83d3e2). They are references, not dependencies or evidence of Palma behavior. The SDK artifact is separate; use the [opt-in build](../ONYX_API_INVENTORY_NOTES.md#offline-build-with-a-local-aar). Do not vendor these trees, local toolchains, caches or decompiled code.

## Replay system controls

For a public example, run `python -B -m unittest discover -s tools -p test_boox_replay.py` from the root with Python 3.12. [Synthetic fixtures](../tools/test_boox_replay.py) include unrelated updates, mismatched selection, ambiguous windows, a different marker, and missing state. No ADB or private files needed.

For authorized historical comparisons, replace `PRIVATE` with a private directory containing the original folder layout. [replay_boox_logs.py](../tools/replay_boox_logs.py) reads local files and prints JSON. It ignores recorded absolute paths, never executes captures and does not print raw settings. Treat even derived output as private until reviewed.

```sh
python -B tools/replay_boox_logs.py ui PRIVATE/boox-ui-refresh-matrix-20260819-210307
python -B tools/replay_boox_logs.py button PRIVATE/boox-physical-refresh-20260819-210834
python -B tools/replay_boox_logs.py mode PRIVATE/boox-mode-state-diff-20260820-001834/01-launcher-speed-to-regal
```

**Refresh actions.** Both require `raw-logcat-epoch.txt`. UI also uses `markers.jsonl`: confirmed mode, 1.7 s requested settle, tap marker, 3 s requested settle. The button capture had one 139 ms press. Measure from the UI device tap marker (1.5 s window) or the button's refresh action (1 s window), **not** from key-down or a host clock. These latencies cannot rank the two controls.

| Action | First SDM marker | Delay | Flags | Nearby TCON command |
| --- | ---: | ---: | --- | --- |
| Regal UI | 31186 | 717 ms | `0x1000` | UI_MODE_SET |
| HD UI | 31213 | 504 ms | `0x1000` | UI_MODE_SET |
| Speed UI | 31245 | 517 ms | `0x20` | GC_FULL_MODE |
| Button in Speed | 31362 | 11 ms | `0x20` | GC_FULL_MODE |

Each had one waveform 2/update 1 match, rectangle `0 0 1648 824`, and a matching marker echo within 100 ms. Commands are nearby in time, not uniquely linked by marker. Zero matches means no correlation; multiple matches require review. The old report's “MATCHES_TRUE_GLOBAL” was a signature label, not proof of pigment movement.

**Mode changes.** Repeat the third command with the other two subfolders. Each needs `capture.json`, the epoch log and paired `before-`/`after-` files for `settings-system.txt`, `settings-secure.txt`, `settings-global.txt` and `getprop.txt`. Check selected modes against the captured transition. The original collector waited five seconds, but the analyzer used BEGIN through AFTER + 300 ms. Dashes mean not logged.

| Folder | Scheme / display / A2 | EUS / ET | Debounce | Settings / property changes |
| --- | --- | --- | ---: | --- |
| `01-launcher-speed-to-regal` | 2 / 0 / 0 | 2 / 0 | 255 | 0 / 2 |
| `02-launcher-regal-to-speed` | 4 / 1 / 1 | 4 / 5 | 255 | 0 / 2 |
| `03-settings-hd-to-speed` | — / — / 1 | — / 5 | 180 | 0 / 1 |

Only the second transition included a waveform 2/update 1 event. Do not count mode changes as button tests. The changed properties concerned brightness tracing and package caching, not an identified profile value. Compare bracketed property keys, not the original collector's line-based diff. Missing settings changes do not prove where BOOX stores its profiles. Final captures reported Launcher Speed and Settings HD; these are **not** restoration defaults.

**Why not rerun the old scripts?** The two original analyzers wrote into their inputs and could follow stale paths or copy sensitive values. This replay preserves the comparison, not their full reports. The UI and mode collectors cleared log buffers, changed per-app state and used device-specific taps or fixed restoration targets. They remain private historical evidence, not supported runners. Use [current safeguards](../CAMERA_SUITE.md#before-any-live-runner) and obtain separate permission before any live work.
