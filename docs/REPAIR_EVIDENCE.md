# What changed after service?

**Review: 2026-12-26 UTC.** First-generation Palma, affected in August 2026. The owner reported that Full Refresh worked on return in September and still seems normal. Treat the repaired unit as a potential comparison device, not as a known failing panel. No new device access. The strongest new facts are a confirmed motherboard replacement and a change in the **reported** VCOM magnitude. These are two observations, not a causal chain.

## Evidence record

| Evidence | Before service | After service |
| --- | --- | --- |
| Symptom | Owner: ghosts persisted in blank areas across system Full Refresh and cleared where text moved. [Camera and software controls](FIELD_NOTES.md) support a pacing effect. | Owner on Sept 25 Pacific and at follow-up: much improved. No matched post-service recording. |
| Model, Android, patch | Palma, 11, 2024-02-01 (saved properties) | Same (Sept 25 About Device image, inspected directly) |
| Firmware | `2026-06-04_00-21_4.2-rel_0603_095d17272b` (Aug 21 engineering report) | Same displayed string |
| OnyxEpd | `TCONB-0xd3989a09-en` (same report; probe fields below) | Same displayed string |
| VCOM | 2.73 V in report, consistent with two kernel captures | 1.7 V on About Device, a 1.03 V smaller magnitude. No matching post-service kernel capture. |
| Reset and setup | Owner reports a wipe before shipping; the Sept 1 photograph corroborates a completed wipe and visible retention. No controlled Full Refresh retest in that interval. | Different setup experience reported. No reliable inventory of changed settings, reflash or calibration. |

**Service chronology (private correspondence; UTC unless noted).** Aug 21: technical summary and five image attachments sent; BOOX relayed an initial remote assessment recommending screen replacement, reiterated Aug 24. Sept 1: shipped for service; the RMA form allows a reset, not proof of one by BOOX. Sept 15: receipt acknowledged. **Sept 20 (Sept 19 Pacific): BOOX explicitly reported replacing the motherboard and normal operation afterward.** Return shipment Sept 21, delivery Sept 25. The initial recommendation does not establish that a panel was replaced. The later report does not say the board was the only part changed. Neither the owner's impression of the bezel nor unchanged displayed identifiers settles that question.

**The reset is no longer a complete evidence gap.** An external photo attached to the outbound service email (EXIF original date Sept 1) shows “Data wipe complete”, earlier language-selection text and a power-off image together. The identifying photo in that set matches the serviced unit. This is evidence of substantial retention after the wipe and before BOOX received it. It weighs against the wipe alone immediately resolving the issue. One still cannot establish what was in the framebuffer, the elapsed time, a Full Refresh attempt, or what later service steps mattered. Do not publish these photos; they contain personal information.

**Independent pre-service cross-check.** In both the Aug 19 comprehensive and Aug 21 corrective threadtime logs, look for `tcon_pmic_setup` (command line −2,730,000 µV), `lfe5u_flash_read_vcom` (raw 273), `lfe5u_flash_vcom_sync` (flash and filesystem agree at 273), and `lfe5u_ctrl_set_vcom` (273). The corrective log contains 20 such set messages, all 273. Probe fields were `0xd3 0x98 0x9a 0x9`, geometry 1648 × 824. Use capture dates, not early boot clock labels. This is stronger than a transcription alone, **not** a voltage measurement, panel specification or proof of two independent boots. The original pre-service About page was not recovered.

**Interpretation.** A different public firmware version is not required to explain the improvement. Matching strings do not establish identical software, settings, display hardware or calibration. A unit-specific fault or setup change is plausible; the repair does not distinguish board, panel, stored configuration, reset or their combination. Full display rectangles in earlier logs do not establish how every pixel was driven. The evidence supports neither a universal firmware bug nor a recommendation to lower VCOM. **Never change VCOM or calibration.**

Earlier reductions in ghosting in sunlight or with fully cool front light at 100% on older firmware remain owner observations; the owner excluded simple optical masking. The Aug 19 `display-usr` readings (50400 before, 49200 after) are uncalibrated proxies for this question, not measured panel temperatures. There was no independent temperature or waveform control.

## Next comparison, least intrusive first

1. Before installing, updating, resetting or changing any settings, note the date, current About fields above, front-light brightness and warmth, ambient conditions, app, refresh mode and screen orientation. Use a non-sensitive page. Keep uncropped identifiers private.
2. Fix an external camera perpendicular to the screen with locked focus and exposure. Include the edges and navigation area. Record a clean white reference, high-contrast text or checker, then a blank region and five seconds of rest. Confirm a visible residual **before** each intervention. Screenshots establish software state, not retained pigment.
3. Repeat from the same seed for (a) no action, (b) one system Full Refresh without changing that region and (c) scrolling text over the same coordinates. Record the trigger and five seconds afterward without obstruction. Repeat if reproducible, alternating order. Log **no visible seed**, **cleared**, **partial**, **unchanged** or **obstructed** per region. No seed is useful evidence of normal use, not proof that a particular method cleared it. Stop there if the fault is absent.
4. Only if needed, with owner approval, collect a [read-only comparison](../VALIDATION.md#repair-snapshots) and follow the [manual controls](../DEBUG_CAPTURE.md). Natural variation in ambient conditions can be logged; do not heat the device. Preserve logs before any automated run. The repaired unit can test software routing and coverage even without the symptom.
5. The most useful missing document is an itemized service record: panel retained or replaced, board work, reset/reflash, calibration or VCOM data transfer, and whether BOOX reproduced the symptom before and after. Do not infer these from part appearance. No further vendor communication has been sent as part of this review.

See [privacy and access](../AGENTS.md#evidence-and-privacy) for requesting redacted extracts by date. Keep the source correspondence, identifiers, media, hashes of private media and full logs outside the public repository.
