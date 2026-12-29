# Palma field evidence and corrections

Historical record reconciled 2026-12-13 against archived traces, APKs, contemporary reviews, owner reports and [reconstructed source](PROJECT_HISTORY.md). The [2026-12-26 reanalysis](#offline-reanalysis) adds replay, frame samples and a [service evidence record](REPAIR_EVIDENCE.md). No new panel test. Request [redacted evidence](../AGENTS.md#evidence-and-privacy) by date and run. For current behavior see [status](../IMPLEMENTATION_STATUS.md).

## 2026-08-18 to 19 · what cleared

First-generation Palma, Android 11, firmware `2026-06-04_00-21_4.2-rel_0603_095d17272b`, OnyxEpd `TCONB-0xd3989a09-en`. The owner reported that a residual in a blank area survived system Full Refresh across firmware versions, yet cleared where black text passed over it. [Original report](../BOOX_BUG_REPORT.md).

- [Automated analysis](../AUTOMATED_FINDINGS_2026-08-18.md) covered 346 runs including the 220-run matrix. SDK GC mapped to invalid native mode 0 and the reflected repaint path was blocked. Accepted native calls and rapid wait returns did not establish physical clearing.
- [Comprehensive camera](../CAMERA_VALIDATION_FINDINGS_2026-08-19.md), 0.3.1 (4), 33 entries. App controls 2 and 33 and opaque overlay 29 cleared covered pixels. The bottom system strip could remain. Whole black/white and checker inversion alone (19–20) failed. Run 32 lacked accessibility permission and cannot be scored for efficacy.
- Run 12 used a **separate app request**. Full geometry reached SDM before the 3 ms wait, yet the ghost persisted. The [ordering smoke check](../STATIC_ORDERING_FINDINGS_2026-08-19.md) took 6 ms. Run 13 still missed bands despite 32 waits. Don't use wait returns to shorten dwell.
- [Separate system UI logs](EXPERIMENTS.md#replay-system-controls) for the circular-arrow action showed waveform 2, update 1 and rectangle `0 0 1648 824` for Regal and HD with `0x1000` (`UI_MODE_SET`), and Speed with `0x20` (`GC_FULL_MODE`). A Speed button short-press showed the same signature as Speed in the UI. This was not a test of double-click app launch. Similar fields do not prove identical code paths or pigment movement. The owner's impression that repeated Regal helped on Microsoft Launcher is not a controlled mode ranking. See [component policy](../REGAL_PACKAGE_POLICY_FINDINGS.md).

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

**The following two reproductions describe the old revision only.** For the corrected code use [current checks](../VALIDATION.md#host-checks-and-acceptance). Some old parser entry points have been removed.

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

At `f8e308b` the short parser took the first begin and first end independently. Runs 6–16 included a stale end. The corrective parser made the same assumption even though its recorded windows were positive.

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
| 0.1.0 | `B28D3FD971326E2A316C3D2F01363873BBBFA183F323B794E488384B962A6AC4` | Aug 18 installed-base-final; not the Aug 23 final-installed-base. |
| 0.2.0 | `35C5B29F43AFA1711149298535012E6B8236C410711DD056052F7F975D5FE813` | SDK archive matches the Aug 19 installed-base copy. |
| 0.3.0 | `481A3DB8BB193F0CA7EBBDE12F5426F6BCFD18EB9EEC837FE943A9445C980125` | Local SDK archive before ordering changes. Not a verified installation. |
| 0.3.1 | `6489A6469B74CF242026019B5738C5F23AF5CB3B3E051E9491B20D7C4F13DFD8` | Matches installed hash in the comprehensive metadata. |
| 0.4.0 | `05C17F3C9E92CAB323CE1F82DB93CB97E95EE3780DF53679C8F3D234A9AF2E1C` | Matches local short/corrective metadata. Installed equivalence not established. |
| 0.5.0 | `BB5204A545D20F67DEF37075033F1D14DF78938A88FB422236D4D5891CFD38DE` | Matches installed pre-update capture. |
| 0.5.1 | `A301C0417B32E468CB51D432DFDDB4053A32A64975A4BDB344F4C411919187B9` | Staged SDK debug and final installed base APK matched. |

## 2026-09-25 Pacific · after service

The owner reported that Full Refresh worked normally. [Repair evidence and next comparison](REPAIR_EVIDENCE.md) supersedes the earlier unverified screenshot interpretation: BOOX confirmed a motherboard replacement, the September About image shows 1.7 V and the August logs corroborate 2.73 V. Panel replacement and the cause of recovery remain unknown.

## Offline reanalysis

2026-12-26 UTC, host changes based on `76b6452`. [Checks and commands](../VALIDATION.md). All inputs were pre-service. Preserve the original manifests; the corrections below supersede any conflicting validity flags.

- **Camera replay:** 6 prescreen + 16 short + 10 corrective rows. All six T1/T2 requests started T0. All four short BOOX trials had 15-second seeds. Of the remaining 22, four are paused prescreens and 18 have complete overlay evidence. A passing trace does not resolve obstruction, APK provenance, panel state or video alignment. Short run 6 now measures 5.012 s, not −7.236 s. Corrective countdown logs show generic 2,500 ms slates instead of the intended 1,000 ms; prescreen also logged truncated profile text. Align visually, not by nominal durations.
- **Video:** samples from the short clip confirm lower-screen obstruction. In the corrective clip, three frames per run (30 total) corroborate the obvious checker residual in run 2 and a weaker banding pattern in 7. For a [reproducible cross-check](../VALIDATION.md#checker-stills), sample the green channel in decoded 512 × 910 frames at x = 116 + 5i (56 columns), y = 160 + 4j (144 rows). Mean absolute difference of horizontal neighbors: run 2 at 135–137 s **4.64–4.74**, controls 1 and 10 **0.34–0.41**, duplicate 100 ms trials 3 and 4 **0.34–0.42**, run 7 **0.59–0.71** (8-bit code units). These are within-clip texture readings, not ghosting percentages. No registration or lighting correction; blur, compression and automatic exposure matter. Do not rank close results. The clip cannot rescue 8/9 as T1/T2 evidence.
- **Comprehensive:** rejoining the 33-run visual review to its manifest reproduced the archived JSON byte for byte. The original video was unavailable for fresh scoring. This validates the join, not the judgments. Five external-camera stills sent to BOOX were recovered separately. Their times match the archived representative holds. See the cross-check below.
- **Matrices:** 360 archived rows in 12 sets. The analyzer accepted 352, including six additional smoke/inventory rows beyond the published 346. Eight obsolete region rows use the earlier right/bottom schema; use the corrected eight instead. No timeouts, missing completions, crashes/ANRs or automation rejections in the 352 parsed rows. The 220-case report reproduced. This is software evidence, not 352 visual successes.

### Five recovered August 19 stills

The [checker contrast probe](../tools/checker_contrast.py) samples the **app region only**, split into 16 equal-height strips. These are exploratory 8-bit green-channel differences, not percentages. The photograph and the timing sidecar are distinct evidence: the former shows texture; only the latter associates it with a run. Run 12 is the **app** global request, not the BOOX system UI button.

| Run · video seconds | Observed in the still | Median / maximum strip contrast |
| --- | --- | --- |
| 1 · 15.0 | Checker with underlying UI content; not a pure reference | 69.84 / 75.92 |
| 2 · 33.5 | 220 ms control: clean app area; bottom system strip still affected | 0.33 / 0.75 |
| 3 · 45.5 | 31 ms: multiple strong horizontal bands | 2.75 / 79.25 |
| 12 · 145.5 | Full-geometry request + wait: strong checker throughout | 81.21 / 83.33 |
| 13 · 158.5 | Per-step waits: narrower bands still visible | 2.08 / 79.50 |

The **median alone would miss the failure** in 3 and 13. Shifting the entire manual registration by ±3 px along either or both axes kept run 2's maximum below 1 and runs 3, 12 and 13 above 77. Sampling can miss narrow bands. No exposure normalization, unrelated-pattern rejection, blind scoring or repeatability across cameras. A low score is not a clean bill of health; review the full frame. See [method and controls](../VALIDATION.md#checker-stills).
