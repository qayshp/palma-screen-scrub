# Palma Screen Scrub

A Kotlin Android utility for persistent ghosting on the first-generation BOOX Palma. It moves a band of black and white across the screen to clear residual images, then reveals the app underneath. It also provides diagnostics for comparing screen updates with what actually happens on the panel.

On the original test unit, ghosting survived BOOX Full Refresh in blank areas but cleared where black text scrolled. Paced bands reproduced that effect. The owner later reported that Full Refresh worked after repair. See [current status and next steps](IMPLEMENTATION_STATUS.md) before generalizing those results to another Palma.

## Source snapshot

The [published snapshot of `1ebc87f`](https://github.com/qayshp/palma-screen-scrub/releases/tag/source-snapshot-2026-12-29-1ebc87f) contains source code, tests and documentation. **This is not an app release. There is no installable APK.**

[Download the handoff ZIP](https://github.com/qayshp/palma-screen-scrub/releases/download/source-snapshot-2026-12-29-1ebc87f/PalmaScreenScrub-handoff-2026-12-29.zip) · [SHA-256 checksum](https://github.com/qayshp/palma-screen-scrub/releases/download/source-snapshot-2026-12-29-1ebc87f/PalmaScreenScrub-handoff-2026-12-29.zip.sha256) · [Verify the download](VALIDATION.md#verify-the-source-snapshot)

The checksum is for the named handoff ZIP, not GitHub’s automatic “Source code” downloads. To run the app, build it from source.

## Build and use

From the repository root with JDK 17 and Android SDK Platform 35 and Build Tools 35.0.0 installed, run `.\gradlew.bat assembleDebug` in PowerShell or `sh ./gradlew assembleDebug` on macOS or Linux. The normal build needs no BOOX SDK. See [setup, installation and checks](VALIDATION.md) for environment variables, the APK path, optional BOOX diagnostics and host-only checks.

| Launcher entry | What happens |
| --- | --- |
| **Palma Screen Scrub** | Quick Scrub starts the saved profile immediately. Allow display over other apps if prompted and return. The overlay closes automatically. |
| **Screen Scrub Settings** | Select Progressive, Fast or Safe. The choice saves immediately. [Profile definitions and evidence](IMPLEMENTATION_STATUS.md#production-profiles) explain the differences. |
| **Palma Screen Scrub / Diagnostics** | Run comparisons and inspect logs or history. Changing diagnostic numbers leaves the production choice alone. |

Progressive is the fresh-install default. The [camera evidence](docs/FIELD_NOTES.md#presentation-mismatch) is strongest for opaque sweeps like Safe. Start from ordinary, non-sensitive content and expect high-contrast flashes. The app keeps system bars visible to avoid resizing the underlying layout. Check the navigation strip separately. Quick Scrub requires overlay access and works without Accessibility. The optional Accessibility experiment samples a screenshot in memory.

## Start contributing

Read the [shared project guide](AGENTS.md), then [check the baseline and next steps](IMPLEMENTATION_STATUS.md). For a handoff, use the [experiment and artifact index](docs/EXPERIMENTS.md) to locate samples, private evidence and superseded tools. No Palma? Start with [host checks](VALIDATION.md#host-checks-and-acceptance).

| Task | Start here |
| --- | --- |
| Build or verify a change | [Validation](VALIDATION.md) · [ADB and launcher checks](ADB_LIVE_EXPERIMENTS.md) |
| Reproduce a ghost or compare refresh methods | [Manual protocol](DEBUG_CAPTURE.md) · [Historical BOOX report](BOOX_BUG_REPORT.md) |
| Plan or interpret a recording | [Camera workflows](CAMERA_SUITE.md) · [Preset differences and pitfalls](CAMERA_PRESETS.md) |
| Understand the results | [August 19 camera findings](CAMERA_VALIDATION_FINDINGS_2026-08-19.md) · [Trial corrections](docs/FIELD_NOTES.md) · [Checker analysis](VALIDATION.md#checker-stills) · [Repair evidence and next comparison](docs/REPAIR_EVIDENCE.md) |
| Investigate SDK or firmware | [ONYX API inventory](ONYX_API_INVENTORY_NOTES.md) · [Automated runs](AUTOMATED_FINDINGS_2026-08-18.md) · [Queue traces](DEEP_PIPELINE_FINDINGS_2026-08-18.md) |
| Trace full refresh or per-app modes | [Display pipeline](DOWNSTREAM_PIPELINE_FINDINGS_2026-08-19.md) · [Submission ordering](STATIC_ORDERING_FINDINGS_2026-08-19.md) · [Regal visibility](REGAL_PACKAGE_POLICY_FINDINGS.md) · [UI route](REGAL_USERSPACE_PATH.md) |
| Interpret revisions or locate private evidence | [Reconstructed history](docs/PROJECT_HISTORY.md) · [Evidence handling](AGENTS.md#evidence-and-privacy) |

Historical APKs and unredacted test data are kept outside version control.
