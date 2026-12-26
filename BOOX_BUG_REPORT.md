# BOOX Feedback draft: Full Refresh does not clear blank physical regions

> Historical draft describing the affected unit **before service**. The [service record and owner follow-up](docs/REPAIR_EVIDENCE.md) document improved Full Refresh after repair. Confirm a fresh reproduction and current identifiers before adapting this report. No submission is implied.

**Device:** first-generation BOOX Palma  
**Firmware:** `2026-06-04_00-21_4.2-rel_0603_095d17272b`  
**OnyxEpd:** `TCONB-0xd3989a09-en`  
**Observed VCOM:** `2.73 V` (pre-service reading only; the app never adjusts this)

## Summary

The system's Full Refresh does not reliably clear persistent E Ink ghosting from physical screen regions that are blank or otherwise unchanged in the current framebuffer. If black text is scrolled through those exact physical pixels, the ghosting clears. This has persisted across multiple firmware versions.

## Reproducible procedure

1. Use a normal BOOX app until visible ghosting remains in a physical region that is now blank/white.
2. Trigger the BOOX system Full Refresh without changing content in that target region.
3. Observe and externally record that the ghost remains in the blank target region.
4. Scroll black text through the same physical pixels.
5. Observe and record that the ghost clears after actual black/white framebuffer changes.
6. Repeat after a reboot and, where available, with the same fixed content across refresh modes.

## Expected result

A user-invoked Full Refresh should drive the whole physical panel, including currently blank/unchanged regions, sufficiently to clear normal residual ghosting.

## Actual result

The Full Refresh fails to clear unchanged blank physical regions. In a separate app test, a diagnostic full-display request was independently confirmed at Qualcomm SDM as waveform `2`, full update mode `1`, physical rectangle `0,0,1648,824`, flag `0x1000`, yet an external camera showed the seeded checker ghost remaining essentially unchanged. Paced black/white strips cleared covered pixels. The system navigation area could retain residue.

## Additional diagnostic observations

- The behavior survived firmware updates; it is not isolated to one release.
- In Palma Screen Scrub, both public SDK calls `EpdController.invalidate(view, UpdateMode.GC)` and `EpdDeviceManager.applyGCUpdate(view)` completed without a Java exception but did not produce a significant clearing effect. A sequential app-issued black-to-white stripe sweep did clear the screen.
- On older firmware, the ghosting became nearly absent at 100% fully cool front light.
- The device also tends to ghost less when warm or in full sun.
- The owner ruled out optical masking. Temperature and waveform selection remain hypotheses. We did not isolate panel temperature or its interaction with region selection.
- No VCOM or unsafe hardware setting was changed.
- A 33-run continuous external-camera recording used one camera setup and firmware without a deliberate temperature sweep. Opening and final 16-band × 220 ms controls both cleared the app-owned region.
- The real global route used SurfaceFlinger transaction `0xff0023` with mode `0x62`; SDM logged a full-panel waveform-2/full update before the app invoked SurfaceFlinger wait transaction `0xff0017`.
- The corresponding `/dev/ebc` wait returned in 3 ms and the checker ghost remained. Per-transition waits returned in 1–7 ms and faster scrubs still skipped complete horizontal bands, so these returns were insufficient for pacing. The exact driver guarantee is unknown.
- Whole-frame black→white, checker→inverse→white, public SDK GC, native View GC, and anti-merge mode alternation all failed to clear the seeded unchanged ghost. Paced opaque strip updates succeeded.

## Requested investigation

Please inspect the pipeline below the confirmed full-panel SDM submission: protected HWC/vendor display handling, `/dev/ebc` queue/collision behavior, driver completion semantics, unchanged-tile filtering, TCON waveform execution, and temperature/LUT selection. Please provide a user-accessible full physical-panel refresh and a real completion mechanism that do not require paced contrasting content through every affected region.

## Candidate attachments for private review

- Original external-camera video showing: ghost → system Full Refresh (ghost remains) → black-text scroll through target pixels (ghost clears).
- Exact front-light brightness/warmth, display refresh mode, ambient temperature estimate, and timestamp.
- BOOX Feedback diagnostic logs captured immediately after the reproduction.
- If authorized and available, reviewed extracts of the [August 19 comparison](CAMERA_VALIDATION_FINDINGS_2026-08-19.md) joined by run number. Keep raw files private per the [evidence guide](AGENTS.md#evidence-and-privacy).
