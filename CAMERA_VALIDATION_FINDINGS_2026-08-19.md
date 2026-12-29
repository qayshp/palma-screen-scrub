# Palma comprehensive camera validation — 2026-08-19

## Evidence set

- Private comprehensive recording (~403.17 s), 33 entries with one camera setup and firmware. No controlled panel-temperature measurement.
- The original video was unavailable for fresh scoring at the December 2026 review. The [33-run review and five recovered stills](docs/FIELD_NOTES.md#offline-reanalysis) are not a replacement for the continuous recording. For the manifest, review and joined records see [evidence access](AGENTS.md#evidence-and-privacy) and [how to join a review](CAMERA_SUITE.md#joining-a-review).
- App version: `0.3.1`; installed APK SHA-256 `6489A6469B74CF242026019B5738C5F23AF5CB3B3E051E9491B20D7C4F13DFD8`.

The camera review is physical-panel evidence. SurfaceFlinger/SDM logs establish software submission but not pigment completion.

## Run 12: the app's global request did not clear this seed

Run 12 issued SurfaceFlinger transaction `0xff0023` with mode `0x62`, waited 50 ms, observed an SDM update before wait begin, then invoked `0xff0017`.

Software evidence:

- SDM waveform `2`;
- full update mode `1`;
- physical rectangle `0 0 1648 824`;
- flag `0x1000`;
- wait returned in 3 ms;
- no crash, ANR, timeout, or unavailable result.

Camera evidence:

- the seeded checker ghost remained across essentially the full display;
- no meaningful clearing occurred during the white hold;
- no visible late catch-up occurred.

This rules out View bounds, Android dirty rectangles, and SurfaceFlinger rectangle selection as sufficient explanations for the global-refresh failure. The remaining candidates are below the confirmed SDM submission or concern waveform effectiveness: protected vendor HWC behavior, driver/TCON filtering, collision or latest-buffer handling, waveform execution, and temperature/LUT selection.

## Runs 13–18: ioctl `0x7010` was insufficient for pacing

Run 13 used 16 bands with 30 ms post-draw submission settle and called `0xff0017` after every black and white transition. All 32 waits returned in 1–4 ms. The camera showed most of the app region clearing, but about three stable horizontal missed bands remained.

Runs 14–18 reduced settle time or increased band count. Every wait remained available and returned in 1–7 ms, while the physical residual progressively worsened. Run 18's 64-band zero-settle scrub left many thin missed bands across much of the screen.

These timings do not isolate the effect of the wait from settle time. Its return cannot be used as proof of physical completion.

## Controls and secondary findings

- Runs 2 and 33, the opening and final 16-band × 220 ms controls, both cleared the app-owned region. These are controls for this session.
- Run 3, 16 bands × 31 ms, left multiple missed bands.
- Runs 4–11, covering normal invalidate, public SDK GC, and native View modes through `0x62`, produced no meaningful clearing.
- Runs 19–20, whole-frame black→white and checker→inverse→white, produced no meaningful clearing. Large framebuffer change alone is insufficient; spatial progression and pacing matter.
- Run 23, duplicate 16-band × 100 ms, appeared clean. Run 24, bottom-to-top 16-band × 140 ms, also appeared clean. Each needs repeated camera validation before becoming a default.
- Runs 25–28 showed no meaningful clearing. Alternating modes to defeat same-mode merging does not solve unchanged-region ghosting.
- Run 29 confirmed overlay 16-band × 220 ms clears its covered region. Runs 30–31 failed at fast/zero-settle timing similarly to Activity-owned runs.
- Run 32 did not execute the accessibility algorithm: automation rejected it because the optional accessibility service was disabled. The visible residual is therefore not evidence about that algorithm's effectiveness.
- Successful app and overlay scrubs left residual in the bottom system/navigation strip outside their coverage. Run 12 differed because its logged update was genuinely global, yet still failed physically.

## Current working model

1. The global request is formed correctly and reaches SDM with full physical geometry and GC/full semantics.
2. The physical panel nevertheless retains unchanged ghost state, localizing that defect below SurfaceFlinger rectangle selection or to ineffective waveform execution.
3. Intermediate HWC-originated framebuffer states require real elapsed time after submission. Returned waits did not ensure that each submitted state became visible.
4. Fast updates are likely collided, coalesced, superseded, filtered, or sampled from a newer framebuffer below SDM rather than merely queued for later replay; failing holds showed no late procession of missed updates.
5. Temperature-dependent waveform/LUT behavior remains a separate plausible contributor, but was not varied in this recording.

## Practical conclusion

The 16-band × 220 ms control here was an opaque sweep. It remains the historical reference for Safe. These runs did not validate the later Progressive T2 profile. Global GC and ioctl waits did not substitute for pacing. For repeat observations on faster profiles, see [later trials](docs/FIELD_NOTES.md) and [current profile definitions](IMPLEMENTATION_STATUS.md#production-profiles).
