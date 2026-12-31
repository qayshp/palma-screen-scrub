# Status and next steps

## Establish the baseline

For development, start on `main` and check your actual checkout, uncommitted work and refs. The last command requires network access to the project remote. If you downloaded the [source snapshot](README.md#source-snapshot), [verify the ZIP](VALIDATION.md#verify-the-source-snapshot) instead. It has no Git history.

```sh
git status --short --branch
git log -1 --oneline
git branch -avv
git worktree list
git stash list
git status --short --ignored
git ls-remote --symref origin HEAD 'refs/heads/*' 'refs/tags/*' 'refs/pull/*/head'
```

**Paused · 2026-12-31 UTC.** The [GitHub prerelease](https://github.com/qayshp/palma-screen-scrub/releases/tag/source-snapshot-2026-12-29-1ebc87f) preserves [`1ebc87f`](https://github.com/qayshp/palma-screen-scrub/commit/1ebc87fcda62b2dea12692869de03fe9ac7f70a7) as a source snapshot, not an app release. No APK was published. The snapshot includes the handoff tools and provenance notes; the Android code is unchanged from the [Dec 26 camera fix](https://github.com/qayshp/palma-screen-scrub/commit/ce247931df0cafde2cc18cfe1eadf54d4a5c3187). Later changes on `main` are not part of that ZIP.

At this checkpoint there were no other project branches, open issues or PRs, deployments or Actions runs. A separate validation clone at `f8e308b` was an ancestor, not a feature branch. The [artifact index](docs/EXPERIMENTS.md) accounts for the loose experiments. Check [branches](https://github.com/qayshp/palma-screen-scrub/branches), [issues](https://github.com/qayshp/palma-screen-scrub/issues), [PRs](https://github.com/qayshp/palma-screen-scrub/pulls), [releases](https://github.com/qayshp/palma-screen-scrub/releases) and [Actions](https://github.com/qayshp/palma-screen-scrub/actions) for subsequent work. Earlier [reconstructed commits](docs/PROJECT_HISTORY.md) are incomplete milestones.

**Runtime.** This is a manually installed Android app, not a scheduled service. Launch aliases, explicit diagnostic requests and owner-configured Smart Button routing are the entry points. An optional enabled accessibility service can resume a pending action on connection; its event handler does nothing. No repository updater, scheduled job or hosted build was found. After repair the installed APK, button assignment and grants are unknown. With owner approval, inspect Android app and button settings and [resolve launch targets](ADB_LIVE_EXPERIMENTS.md) before changing anything. Compare the installed APK digest privately with the [archive](docs/FIELD_NOTES.md#pre-git-apk-identities); a version match alone is inconclusive.

| Evidence | What is established |
| --- | --- |
| Current source | `dev.palma.screenscrub` 0.5.1 (7). [Host builds](VALIDATION.md) passed without the SDK and with a local BOOX 1.3.5 AAR. Online SDK resolution unverified. JVM and Python regression tests pass; no instrumented tests. The version number alone cannot identify the corrected build. |
| Last documented installation | 2026-08-23, 0.5.1 SDK debug on a first-generation Palma, Android 11. Package routing and a saved Safe run verified in software. No verified physical double-click or current installed version. |
| Panel evidence | [August 19](CAMERA_VALIDATION_FINDINGS_2026-08-19.md) supports paced opaque 16-band scrubbing on the affected device. [Later trials](docs/FIELD_NOTES.md) support duplicate 100 ms on limited samples. The recorded T2 trials actually ran T0. |
| After repair | [BOOX confirmed a motherboard replacement](docs/REPAIR_EVIDENCE.md). Displayed firmware and OnyxEpd match; reported VCOM changed from 2.73 to 1.7 V. Owner still reports normal behavior. No controlled retest or proof of cause. |

## Production profiles

Keep the primary launch immediate, using the saved choice and returning to the prior app. [Settings](app/src/main/java/dev/palma/screenscrub/ScrubSettingsActivity.kt) saves `production_profile_id` independently of [diagnostic parameters](app/src/main/java/dev/palma/screenscrub/ScrubConfig.kt). [ScrubProfile.kt](app/src/main/java/dev/palma/screenscrub/ScrubProfile.kt) defines the stable IDs and fallback. All run one top-down pass over 16 horizontal bands with no extra safety delay and a 500 ms final settle. The diagnostic quiet hold is separate.

| Profile and stable ID | Requested sequence per band | Evidence boundary |
| --- | --- | --- |
| Progressive · `PROGRESSIVE_T2_16X220` | T2 starts black, schedules white at +220 ms and transparent at +440 ms. Next band starts at +220 ms. | Default for missing/unknown IDs. Reveals the app as work advances. Physical performance of this pipeline remains open. |
| Fast · `FAST_T0_16X100_DUP2` | T0 opaque, black, black, white, white with 100 ms per submission. | The duplicates are consecutive submissions of each color, not two passes. Two clean corrective trials. |
| Safe · `SAFE_T0_16X220` | T0 opaque, black then white with 220 ms each. | Closest production counterpart to the original conservative control. |

These are scheduling targets. [OverlayScrubController](app/src/main/java/dev/palma/screenscrub/OverlayScrubController.kt) uses `runSweep` for T0 and absolute callback times in `runPipelinedSweep` for T2. Delays under load can compress intervals. Transparency reveals content and does not itself clean pixels. T1 sequential reveal remains experimental. Do not extrapolate Fast results to shorter T2 timings.

## Code map and boundaries

- [Manifest](app/src/main/AndroidManifest.xml) → [MainActivity](app/src/main/java/dev/palma/screenscrub/MainActivity.kt) routes Quick and Diagnostics. Settings has its own activity. Older six-launcher and configurable-default descriptions are superseded. [Launcher checks](ADB_LIVE_EXPERIMENTS.md) explain the alias priorities and warm-start caveat.
- [ProductionScrubGate](app/src/main/java/dev/palma/screenscrub/ProductionScrubGate.kt) limits overlap. MainActivity handles overlay permission and continuation, moves its task behind the overlay and finishes after cleanup. Check the foreground app and absence of leftover windows separately. A finish log cannot prove removal or system-bar coverage.
- [InkTestView](app/src/main/java/dev/palma/screenscrub/InkTestView.kt) renders app-owned patterns. [BooxEpdBridge](app/src/main/java/dev/palma/screenscrub/BooxEpdBridge.kt) handles optional reflected APIs. [SurfaceFlingerEpdBridge](app/src/main/java/dev/palma/screenscrub/SurfaceFlingerEpdBridge.kt) uses direct Binder with a time-limited `/system/bin/service` fallback for firmware-specific diagnostics. Keep experimental calls out of production.
- [DiagnosticLog](app/src/main/java/dev/palma/screenscrub/DiagnosticLog.kt) retains up to 500 live events and 80 persisted run summaries. The clipboard report includes only the last 12 summaries. System display logs require separate capture. [AccessibilityRefreshService](app/src/main/java/dev/palma/screenscrub/AccessibilityRefreshService.kt) optionally samples logical white tiles in memory on API 30+. Secure content or missing support can block capture. Physical benefit is unverified.
- Declared minimum API 26 is not a verified compatibility floor. Diagnostic geometry now uses the attached view's display rather than API 30 Context access. Older Android versions and other BOOX firmware need separate review.

## Continuation and open decisions

The agreed product is a one-tap selectable workaround plus separate diagnostics. No active PR or ordered backlog was found. These are suggested steps based on evidence gaps, not commitments.

**Resume without hardware:** run the [host checks](VALIDATION.md#host-checks-and-acceptance) and [synthetic system-control replay](docs/EXPERIMENTS.md#replay-system-controls). A [known T2 validation gap](CAMERA_PRESETS.md#known-validity-traps) can also be tackled offline: compare an interleaved trace with a sequential one labeled T2. A future check should distinguish them, flag missing timing as unknown and retain the T0/T1 controls. Another useful open check is a synthetic exposure/clipping and non-checker challenge for the checker probe. Compare strip readings with a known pattern and a no-pattern control, identify false positives and saturation, and record limits rather than deriving an efficacy cutoff. No private data or change to production defaults is needed.

1. **Completed offline:** [camera dispatch](app/src/main/java/dev/palma/screenscrub/AutomationDispatch.kt) now preserves T0/T1/T2. [Trace checks](tools/palma_evidence.py) compare requests, executed configuration, per-band phase order (not inter-band timing) and hold boundaries. Runner changes address seed time, slate quoting, UI dumps, APK identity and mode restoration. [Replay](docs/FIELD_NOTES.md#offline-reanalysis) invalidates ten historical comparisons. Use [host checks](VALIDATION.md#host-checks-and-acceptance) and [preset limits](CAMERA_PRESETS.md#known-validity-traps) before collecting new evidence.
2. **Next on the repaired Palma, with permission:** [record the untouched baseline](docs/REPAIR_EVIDENCE.md#next-comparison-least-intrusive-first) before considering installation or automation. Compare identifiers with [snapshots](VALIDATION.md#repair-snapshots). No visible ghost means no test of clearing. A short pilot should verify actual T0/T1/T2 starts, requested timing, slates, seed coverage, UI cleanup and restoration before a longer run. The [checker probe](VALIDATION.md#checker-stills) handles manual registration and exposes missed strips. Testing exposure sensitivity and non-checker controls remains possible offline. Do not translate its readings into a ghosting percentage.
3. **With an authorized affected unit**, repeat opaque controls alongside verified T2. Check transparent transitions for every band. Camera automation leaves a white view underneath, so separately verify production Progressive reveals recognizable non-sensitive content in the previous app. Score covered pixels and navigation area separately. Without a visible seed, clearing effectiveness is unscorable. Verify physical Smart Button double-click, permission denial/return, foreground restoration, cleanup, reentry and saved choice after an approved reboot. Use [validation](VALIDATION.md) and [camera guidance](CAMERA_SUITE.md).
4. **Still unresolved:** whether any downstream stage skips unchanged regions, whether temperature independently affects response, and what the firmware wait guarantees. See the [manual comparison](DEBUG_CAPTURE.md) before pursuing these. No evidence justifies hardware tuning.

A Quick Settings tile, custom checker/tile inputs and history comparison, deletion or export are deferred ideas. Scope-policy calls, arbitrary private API invocation and automatic refresh-mode changes remain outside the production design. Record new decisions and evidence per the [contributor guide](AGENTS.md).
