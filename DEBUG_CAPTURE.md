# Manual ghosting comparison

Use an authorized first-generation Palma, a non-sensitive test page with a fixed blank margin, and an external camera. Read [capture and launch](ADB_LIVE_EXPERIMENTS.md) and [historical conditions](docs/FIELD_NOTES.md) first. Record the device, firmware, build/hash, app, per-app BOOX mode, font, orientation, light settings and ambient conditions. Keep these fixed within one comparison. Do not heat the device or adjust calibration.

## Reproduce the original symptom

1. Frame the full display and bezel including the navigation strip. Use a fixed camera, locked exposure/focus and 60 fps or better when available. Verify the recording shows faint residue, with no people, notifications or private content. Screen capture cannot show pigment persistence.
2. Scroll black text away to leave a visible residual in a now-white target. Record the seed and hold still for five seconds. Note the location relative to the bezel. If it clears on its own, record that outcome and stop scoring efficacy.
3. Invoke the BOOX system Full Refresh while the same target is blank. Record the exact action and mode. Let menus disappear and hold for five seconds. Invalidate the comparison if a panel or animation crosses the target.
4. Scroll black text through the same pixels, return to blank and hold again. For an independent comparison recreate the original seed before each intervention, including a no-action control. Repeat on comparable seeds. Score cleared, weakened, unchanged, missed bands or unscorable.
5. For the workaround, choose a [profile](IMPLEMENTATION_STATUS.md#production-profiles) **before** seeding. Invoke Quick over the original app. Verify the old screen returns and score the same pixels plus the system strip separately. Record any intervening launcher redraw. Launching Settings or Diagnostics can itself disturb the seed.

## Isolate app behavior

Use Diagnostics on separate trials. The app requests full-size content but leaves system bars visible. Set bands/black/white to **16 / 220 / 220**, safety/settle/quiet to **0 / 500 / 3000** ms, repeats/duplicates to **1 / 1**, bottom-to-top off. Record old values first. Use **Save diagnostic config** if persistence is intended. These fields do not select the production profile.

| Control | What to compare |
| --- | --- |
| **16-band fixed** and **Overlay 16-band sweep** | Conservative app and opaque overlay controls. “Fixed” only forces the band count. Verify timing and coverage. |
| **Whole black → white** and **Checker → inverse → white** | Large content changes versus paced bands. These are timed patterns, not stand-alone solid screens. |
| **Control: normal invalidate without applyGCOnce** | Android redraw baseline. Requires the **Enable newly discovered public API tests** switch for this menu path. Restore the switch afterward. |
| **GC 1: controller invalidate**, **GC 2: device manager**, **GC 3: repaint everything**, **GC explicit app rect** | Separate public [SDK](ONYX_API_INVENTORY_NOTES.md) routes. Check **Log API inventory** and distinguish unavailable from invoked. A view rectangle can exclude system UI. |
| **True global GC 0x62** | Firmware-specific app request. This menu action omits the ordered wait used in [camera run 12](CAMERA_VALIDATION_FINDINGS_2026-08-19.md). It is distinct from the BOOX button. |
| **Band matrix 2/4/8/16/32** | Varies band count using the configured dwell. Compare held white frames, not just elapsed time. |
| **16 bands + controller wait**, **16 bands + device wait**, **16 bands + real SF wait** | Compare logged draw and wait latencies to actual band progression. The public paths share an underlying implementation on the studied firmware. |

Use **Live log** and **Run history** for app events. A clipboard report may contain private data. Restore diagnostic settings after the comparison. For repeatable checker seeds and label-free holds use the [camera workflow](CAMERA_SUITE.md) instead of treating menu navigation as a controlled baseline.

## Interpret and preserve

- A system refresh that misses a blank region while moving text clears it supports content-dependent behavior. It does not locate a filter. A logged full rectangle can still yield an ineffective waveform.
- If an app GC clears the same visible seed without other changes while system refresh fails, compare those paths on that firmware. A Java return alone proves neither submission nor clearing.
- If real pixel changes help, compare whole-frame, checker and paced bands. Only paced bands consistently helped in the original comparison. A skipped band after a wait means the return is insufficient for pacing.
- For thermal evidence repeat the same sequence in naturally different ambient conditions with identical front-light and camera settings. Separately compare already documented light conditions without conflating brightness with panel temperature. Record any drift. Ambient or battery temperature alone cannot identify a waveform or panel temperature.

Save timestamps with timezone, run IDs, target, settings, observations and video hash privately. Immediately after reproducing, open **Settings → Feedback** on the Palma if available. Record the event time, select diagnostic log collection if offered and prepare the [draft](BOOX_BUG_REPORT.md). If collection requires sending, stop for authorization. Review attachments and recipients before any upload. Never publish raw feedback logs or access protected logs.
