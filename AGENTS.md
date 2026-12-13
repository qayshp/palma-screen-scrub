# Contributor and agent guide

Palma Screen Scrub combines a one-tap E Ink workaround with a test bench for the first-generation BOOX Palma. These guidelines apply to everyone working on the repository.

1. Read the [README](README.md) for the user flow, then [status and next steps](IMPLEMENTATION_STATUS.md) for the current evidence, code map and unfinished work.
2. Check the actual branch, edits and upstream before relying on the checkpoint. Preserve concurrent work. Open only the relevant references in the README.
3. Use [validation](VALIDATION.md) for setup, host checks and acceptance criteria. Build with `sh ./gradlew assembleDebug` or `.\gradlew.bat assembleDebug`. A documentation change normally needs link, path and command checks. Hardware results require separate evidence.

## Invariants

- Quick Scrub is the package launch target. Keep Settings and Diagnostics independently launchable. Preserve stable profile IDs, the fallback, permission continuation, one active scrub and overlay cleanup on exit. Verify resolution from the packaged app when routing changes.
- Keep production on the existing overlay scheduler. A duplicate repeats one phase. Transparency reveals content after scheduled white dwell. Diagnostic controls and firmware experiments stay separate. Changes to defaults or timing need an explicit decision and repeatable visual evidence against controls.
- Keep the ordinary build independent of the proprietary SDK. Preserve the automation allowlist, debuggable check and `confirmSafe` guard. Treat unavailable or rejected calls as separate outcomes.
- Stay within normal Android privileges. No VCOM, waveform, calibration, front-light, firmware, protected node, root, SELinux, hidden-API policy or BOOX scope-policy changes. Obtain device-owner agreement before installing, granting access, capturing data, clearing logs or running a suite that changes UI state. Verify restoration. Distribution and vendor submissions are separate maintainer decisions.

## Evidence and privacy

Before live automation check [capture permissions](CAMERA_SUITE.md#before-any-live-runner) and [preset risks](CAMERA_PRESETS.md#known-validity-traps). Use run IDs to join software events to external-camera observations. Check actual presentation and seed coverage. Score app content, system UI and uncovered regions separately. Distinguish source inspection, software execution, simulation, owner report, camera review and hypotheses. A draw, wait return or full display rectangle alone cannot establish clearing.

Use a fresh private directory for each capture. Keep raw logs, UI trees, screenshots, video, support correspondence, vendor binaries, signing material and local configuration out of Git. Check generated summaries for serials, addresses, usernames and unrelated app data. Historical artifact names are provenance. For authorized review, ask the maintainer privately for the date, suite, run IDs and APK hash of interest. Request a redacted extract first, verify matching metadata and record any unavailable evidence. A fresh checkout suffices for the baseline build and plan generation.

## Definition of done

Update the affected documentation **in the same change or PR**. Keep user instructions and links in the README, commands and build records in validation, and the current checkpoint, decisions and next acceptance criteria in status. Put substantial findings in a dated note linked from status. Include the question, revision or artifact ID, method, controls, outcome, limits and reason for any decision. Mark superseded conclusions and link forward. Use issues and PRs for live task detail.

For significant work leave a resumable checkpoint with the last verified step, checks run versus inspected, remaining uncertainty and the next action or required participant. At major milestones compare Git and GitHub with source and evidence, check links and commands from a clean checkout, then ask a fresh reader to identify and reproduce the next safe check using just these docs. Routine edits need only the relevant updates.
