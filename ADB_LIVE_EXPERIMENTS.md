# Installation, launch routing and logs

Device steps only. Follow [project boundaries](AGENTS.md#invariants) and the [build guide](VALIDATION.md). Commands work from the repository root with Platform-Tools on PATH. Use an authorized test device with USB debugging. Run `adb devices -l` locally, confirm model and authorization and substitute its exact ID for `SERIAL` in every command. Do not share the listing.

## Check before installing

```sh
adb -s SERIAL shell dumpsys package dev.palma.screenscrub
adb -s SERIAL shell pm path dev.palma.screenscrub
```

For an existing installation record version, signing compatibility, debuggable status, saved profile, permissions, foreground and button assignment. Replace `BASE_APK_PATH` with the base path without `package:` and run `adb -s SERIAL shell sha256sum BASE_APK_PATH` if readable. Compare with `Get-FileHash app/build/outputs/apk/debug/app-debug.apk` in PowerShell or `shasum -a 256 app/build/outputs/apk/debug/app-debug.apk` on macOS. Unknown hashes are not matches.

Only with approval to install or replace that app, use:

```sh
adb -s SERIAL install -r app/build/outputs/apk/debug/app-debug.apk
```

Recheck version and hash. Debug keys vary by computer. On signing conflict or downgrade, stop and arrange a compatible signed build or a separate test unit. Do not uninstall, clear data or ask for a private signing key. A fresh install has no saved production choice. An update can retain one.

## Resolve before launching

```sh
adb -s SERIAL shell cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p dev.palma.screenscrub
adb -s SERIAL shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p dev.palma.screenscrub
```

Expect three launcher aliases and a single preferred `.QuickScrubAlias` (priority 0 with DEFAULT), ahead of `.DiagnosticsAlias` (−10) and `.SettingsAlias` (−20). [Why negative priorities](docs/FIELD_NOTES.md#2026-08-23--why-launch-priorities-changed). The [manifest](app/src/main/AndroidManifest.xml) also exports non-launcher `.Quick16Alias`, `.QuickOverlayAlias`, `.QuickAccessibilityAlias` and `.AutomationAlias`. Starting `.MainActivity` directly bypasses package resolution.

## Capture and exercise

Use a second terminal for this optional filtered stream. Stop with Ctrl+C. Save only to a private location. Older buffered events can appear first. Match device times, host IDs and run IDs. Log access and tags vary by firmware.

```sh
adb -s SERIAL logcat -v threadtime PalmaScreenScrub:I SDM:I EInkHelper:I '*:S'
```

Run **one command at a time**, closing the prior screen normally and waiting for idle before each. The first two open Settings and Diagnostics respectively. The last two **start a scrub** via explicit Quick and implicit package launch.

```sh
adb -s SERIAL shell am start -W -n dev.palma.screenscrub/.SettingsAlias
adb -s SERIAL shell am start -W -n dev.palma.screenscrub/.DiagnosticsAlias
adb -s SERIAL shell am start -W -n dev.palma.screenscrub/.QuickScrubAlias
adb -s SERIAL shell am start -W -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p dev.palma.screenscrub
```

- Verify Settings saves each [profile](IMPLEMENTATION_STATUS.md#production-profiles) immediately and Diagnostics numeric changes do not affect it. For a warm launch, note that `singleTop` can deliver `onNewIntent`, which handles production relaunch rather than repeating alias dispatch. Record that separately from a fresh activity.
- With permission to test the overlay flow, expect denial to end without a stuck window and a grant to continue the pending profile once. A rapid second launch must not stack scrubs. Check `PRODUCTION_START`, `OVERLAY_START`, `OVERLAY_REMOVED` and `PRODUCTION_COMPLETE`, or the denial/ignored outcome. Check the actual screen and prior foreground app as well.
- Inspect `adb -s SERIAL shell dumpsys window windows` and `adb -s SERIAL shell dumpsys activity activities` privately if needed. A removed overlay and restored foreground are distinct from physical clearing. A real BOOX Smart Button double-click requires owner participation. Package resolution and the picker alone cannot validate it.
- Restore the original profile, foreground, access grants and button configuration after approved changes. Do not grant accessibility for routine scrubs. Follow the [manual protocol](DEBUG_CAPTURE.md) for panel evidence or [camera guide](CAMERA_SUITE.md) before any automation.
