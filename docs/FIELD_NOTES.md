# Palma field evidence and corrections

Reconciled 2026-12-13 against archived run manifests, filtered traces, package dumps, APKs, contemporary visual reviews, owner reports and [reconstructed source](PROJECT_HISTORY.md). This preserves what can be shared without the recordings or device dumps. No new panel test or independent rescoring of the footage. Use [evidence handling](../AGENTS.md#evidence-and-privacy) to request a specific run. For current behavior see [status](../IMPLEMENTATION_STATUS.md).

## 2026-08-18 to 19 · what cleared

First-generation Palma, Android 11, firmware `2026-06-04_00-21_4.2-rel_0603_095d17272b`, OnyxEpd `TCONB-0xd3989a09-en`. The owner reported that a residual in a blank area survived system Full Refresh across firmware versions, yet cleared where black text passed over it. [Original report](../BOOX_BUG_REPORT.md).

- [Automated analysis](../AUTOMATED_FINDINGS_2026-08-18.md) covered 346 runs including the 220-run matrix. SDK GC mapped to invalid native mode 0 and the reflected repaint path was blocked. Accepted native calls and rapid wait returns did not establish physical clearing.
- [Comprehensive camera](../CAMERA_VALIDATION_FINDINGS_2026-08-19.md), 0.3.1 (4), 33 entries. App controls 2 and 33 and opaque overlay 29 cleared covered pixels. The bottom system strip could remain. Whole black/white and checker inversion alone (19–20) failed. Run 32 lacked accessibility permission and cannot be scored for efficacy.
- Run 12 used a **separate app request**. Full geometry reached SDM before the 3 ms wait, yet the ghost persisted. The [ordering smoke check](../STATIC_ORDERING_FINDINGS_2026-08-19.md) took 6 ms. Run 13 still missed bands despite 32 waits. Don't use wait returns to shorten dwell.
- Separate system UI logs for the circular-arrow action showed waveform 2, update 1 and rectangle `0 0 1648 824` for Regal and HD with `0x1000` (`UI_MODE_SET`), and Speed with `0x20` (`GC_FULL_MODE`). A Speed button short-press showed the same signature as Speed in the UI. This was not a test of double-click app launch. Similar fields do not prove identical code paths or pigment movement. The owner's impression that repeated Regal helped on Microsoft Launcher is not a controlled mode ranking. See [component policy](../REGAL_PACKAGE_POLICY_FINDINGS.md).

## 2026-08-20 to 21 · overlay trials

0.4.0. The 43-case next-phase plan had a selector/slate smoke check and `PLANNED_NOT_RUN` records. Do not count that plan as 43 completed trials. Six visual prescreen judgments preceded a shorter 16-case comparison. Its initial Speed / Regal / HD / Regal blocks each used three refresh taps. From about 48 seconds the E-Ink Wise panel obscured the lower region. Do not rank full-panel outcomes from that recording.

**Additional timing evidence from short runs 1–4.** The runner asked for 22 seconds of white. All four private device traces logged `SEED_WHITE_HOLD_BEGIN durationMs=15000`. In run 1 the overlay was removed before refresh marker 2. In runs 2–4 it was removed between markers 2 and 3. In order, the third marker followed removal by 6.930, 2.489, 2.732 and 2.443 seconds. Thus **none** tested three refreshes over the same held seed. Markers precede simulated taps and do not prove the refresh took effect. See the [hold-budget check](../CAMERA_PRESETS.md#known-validity-traps).

The ten-run corrective suite checked for the obstructing panel before seeding and again before scrubbing. In the archived review, time zero is the second countdown after an aborted prelude (~1 min 20 s). Four-second holds. All ten software rows were `VALID` with `PENDING_CAMERA` and no reported restoration failures. The separate contemporary visual review recorded the following.

| Runs | Observation |
| --- | --- |
| 1, 10 | Opaque 16 × 220 ms controls looked clean. |
| 2 | 16 × 31 ms left horizontal checker residue. |
| 3, 4 | 16 × 100 ms duplicated black/black/white/white looked clean twice. About 6.68 s to the hold, not a 3.2 s pass. |
| 5, 6 | Reverse 16 × 140 ms and duplicate 12 × 100 ms each looked clean once. |
| 7 | Duplicate 8 × 100 ms left persistent gray banding. |
| 8, 9 | Looked clean, but the actual presentation was opaque in both. |

### Presentation mismatch

All six T1/T2 requests across the prescreen, short (14/15) and corrective (8/9) traces show this discrepancy. Abbreviated example for requested T2:

```text
AUTOMATION_REQUEST ... overlayPresentation=t2
OVERLAY_START ... presentation=t0 ...
```

No `state=TRANSPARENT` transitions appeared. Corrective 8 and 9 took about 7.2 s each to reach the hold. The manifests describe requested modes. In [MainActivity](../app/src/main/java/dev/palma/screenscrub/MainActivity.kt) at `f8e308b`, `launchAutomation` reads the extra but passes only the experiment and config to `runCameraPrelude`. Its later two-argument call uses `runAutomationExperiment`'s default `T0_OPAQUE`. The regular overlay automation path without the prelude forwards the mode. Production passes the profile directly.

This invalidates the inference that these recordings proved progressive reveal. It does not show that a production T2 launch falls back to T0. Preserve the original product choice pending verified evidence.

**Host reproduction, 2026-12-13 at `f8e308b`.** From `tools/` paste this synthetic case into `python -B`. It printed `T2 []` despite the T0 start. [overlay_record](../tools/palma_next_phase_suite.py) copies the spec. The [corrective validity check](../tools/palma_corrective_overlay_suite.py) examines obstruction and timeout, not the actual presentation. A corrected report should preserve both values and reject this row.

```python
from palma_epd_test import RunSpec, parse_run
from palma_next_phase_suite import overlay_record

spec = RunSpec("overlay-scrub", "sample", camera_mode=True, overlay_presentation="t2")
raw = """08-20 23:36:00.674 AUTOMATION_HOST_BEGIN_r006-sample
08-20 23:36:01.000 PalmaScreenScrub: AUTOMATION_REQUEST hostRunId=r006-sample experiment=overlay-scrub overlayPresentation=t2
08-20 23:36:03.000 PalmaScreenScrub: OVERLAY_START run=6 realWait=false presentation=t0 sequence=SWEEP
08-20 23:36:15.000 PalmaScreenScrub: AUTOMATION_END hostRunId=r006-sample result=complete"""
record = overlay_record(spec, parse_run(spec, "r006-sample", raw, 15, False), 6)
print(record["overlayMode"], record["errors"])
```

### Timing mismatch

The [short parser](../tools/palma_short_camera_suite.py) takes the first begin and first end independently. Runs 6–16 included a stale end. The [corrective parser](../tools/palma_corrective_overlay_suite.py) has the same assumption even though its recorded windows were positive.

**Host reproduction, 2026-12-13 at `f8e308b`.** From `tools/` run `python -B` and paste this example, ending with a blank line. The synthetic input uses the short run 6 times and a substitute label. Neither parser needs a file, device or private log.

```python
from datetime import datetime
from unittest.mock import Mock
from palma_short_camera_suite import RunSpec, actual_overlay_window
from palma_corrective_overlay_suite import actual_quiet_window

raw = """08-20 23:35:59.893 QUIET_HOLD_END
08-20 23:36:00.674 AUTOMATION_HOST_BEGIN_r006-sample
08-20 23:36:07.129 QUIET_HOLD_BEGIN
08-20 23:36:12.141 QUIET_HOLD_END"""
spec = RunSpec("overlay-scrub", "sample", camera_index=6)
source = Mock()
source.read_text.return_value = raw
short = actual_overlay_window(source, spec, 0)
corrective = actual_quiet_window(raw, datetime(2026, 8, 20, 23, 36), 6, "sample", "", "")
for window in (short, corrective):
    print(round(window["endSeconds"] - window["startSeconds"], 3))
```

Both printed `-7.236` seconds. Removing the first line of the simulated log gave `5.012` for both. After a fix, both inputs should yield `5.012`. Use ordered markers within the matching host interval, cross-check run IDs where available and reject ambiguous intervals. For absolute video offsets also check host/device clock alignment.

## 2026-08-23 · why launch priorities changed

- **0.5.0 (6)**. The development record reports default Progressive, Fast duplicates after process restart, Safe and return to Progressive, rapid reentry suppression, overlay denial and grant continuation. No reboot proof. The BOOX picker showed only Diagnostics. Package dumps showed Quick's requested +100 effectively tied at 0 with other entries. Android returned the resolver rather than a unique target.
- **0.5.1 (7)**. Quick at 0 with DEFAULT and lower priorities for Diagnostics and Settings resolved package launch to Quick with three candidates. The BOOX double-click picker showed Palma Screen Scrub selected. UI dumps verified separate Diagnostics and Settings screens. An implicit launch used saved Safe (T0), reported overlay removal and completion in 8,186 ms with `cleanup=true` and the launcher back in front. Neither the actual double-click nor visual clearing follows from these checks.

### Pre-Git APK identities

SHA-256 from the private archive. These identify particular binaries including their signatures. A rebuild with a different debug key need not match.

| Version | SHA-256 | Evidence |
| --- | --- | --- |
| 0.3.1 | `6489A6469B74CF242026019B5738C5F23AF5CB3B3E051E9491B20D7C4F13DFD8` | Matches installed hash in the comprehensive metadata. |
| 0.4.0 | `05C17F3C9E92CAB323CE1F82DB93CB97E95EE3780DF53679C8F3D234A9AF2E1C` | Matches local short/corrective metadata. Installed equivalence not established. |
| 0.5.0 | `BB5204A545D20F67DEF37075033F1D14DF78938A88FB422236D4D5891CFD38DE` | Matches installed pre-update capture. |
| 0.5.1 | `A301C0417B32E468CB51D432DFDDB4053A32A64975A4BDB344F4C411919187B9` | Staged SDK debug and final installed base APK matched. |

## 2026-09-25 Pacific · after service

The owner reported that the device had been wiped before service, setup looked different and Full Refresh now worked well. The service discussion mentions a motherboard replacement. Screen replacement remains uncertain. A prior screenshot interpretation reported the same firmware and TCON string but a displayed VCOM of 1.7 V versus 2.73 V before service. The original image and service details were not independently verified here. These readings are identification only. **Never change VCOM.**

The repair, reset and setup are confounded. No specific component, calibration or firmware fix is established. Earlier near-elimination at 100% fully cool front light on older firmware and reduced ghosting in warm sunlight are owner observations. The owner ruled out simple optical masking. Actual panel temperature and waveform choice were not isolated. An affected unit with a visible baseline is needed to test those hypotheses.
