# Reconstructed project history

The first five commits in this repository were reconstructed on 2026-10-05 at the user's request. The original project was not under version control. Commit dates below are retrospective estimates, not contemporaneously recorded Git events.

## Evidence and limits

- The dedicated Palma Screen Scrub task was created on 2026-08-11, and the initial Gradle project files have filesystem timestamps from that date.
- Source and documentation file modification times provide later milestone boundaries through 2026-08-23.
- The commits group files by those observed milestones. They do not recreate the exact sequence of edits, intermediate file contents, or original commit history.
- Author and committer dates are backdated to the relevant milestone. The configured Git author identity is retained.
- Generated build outputs, APKs, raw device/camera captures, and logs are excluded. Rebuild the app from the tracked source and Gradle configuration.

## Milestones

| Date | Reconstructed milestone |
| --- | --- |
| 2026-08-11 | Initial Android/Gradle scaffold and first validation notes |
| 2026-08-16 | Diagnostic UI, event logging, and run history |
| 2026-08-19 | E Ink pipeline research, BOOX API notes, and bug report |
| 2026-08-21 | Overlay scrub controls and camera validation tooling |
| 2026-08-23 | Production profile selector, launcher routing, and accompanying app documentation |

The last reconstructed commit date follows the latest tracked application-code/manifest modification time found in the project files. Repository setup and this history note were performed later, on 2026-10-05, and are documented as retrospective reconstruction.

## December 29 handoff: file provenance

[f0a76dd](https://github.com/qayshp/palma-screen-scrub/commit/f0a76ddd5e367f6cd7c468a89692a12d60fd9705) added four paths on **2026-12-29 at 23:40:48 UTC** (author and committer). Git records the commit times, not individual file times. These are the original checkout's filesystem timestamps on 2026-12-29, in UTC to the second, not estimates of when the underlying research began. All four files matched the committed content and the handoff source ZIP byte for byte.

| Added path | Created | Last written | Origin |
| --- | --- | --- | --- |
| [boox-local.gradle](../tools/boox-local.gradle) | 23:04:53 | 23:04:53 | Extracted unchanged from the December 13 SDK notes. |
| [replay_boox_logs.py](../tools/replay_boox_logs.py) | 23:06:50 | 23:06:50 | New read-only implementation of the August analyses, not a rename. |
| [test_boox_replay.py](../tools/test_boox_replay.py) | 23:07:53 | 23:07:53 | New synthetic tests, not August captures. |
| [EXPERIMENTS.md](EXPERIMENTS.md) | 23:10:41 | 23:13:08 | New index of earlier experiments and private artifacts. |

**Earlier sources.** The earliest verified matching Gradle file was last written **2026-12-13 09:25:07 UTC**. Its 782 bytes also match the [Groovy block in 76b6452](https://github.com/qayshp/palma-screen-scrub/blob/76b64525a375e0dc167c167f81d7d5f5929145eb/ONYX_API_INVENTORY_NOTES.md#L14-L30), committed at 09:31:20 UTC that day. The December 26 private copy is identical.

The private predecessors below matched their archived copies. Times are the original files' last writes on **2026-08-20 UTC**, not device event times. The first pair dates to **August 19** in Pacific daylight time (UTC−07:00), explaining the date in the [capture names](EXPERIMENTS.md#replay-system-controls).

| Experiment | Collector | Analyzer |
| --- | --- | --- |
| UI refresh and button comparison | `boox_ui_refresh_matrix.py` 04:02:53 | `analyze_boox_ui_refresh_matrix.py` 04:11:36 |
| Mode transitions | `capture_boox_mode_state_diff.py` 07:18:24 | `analyze_boox_mode_state_diff.py` 07:22:14 |

## Published source snapshot

On 2026-12-31 UTC, the [source-only prerelease](https://github.com/qayshp/palma-screen-scrub/releases/tag/source-snapshot-2026-12-29-1ebc87f) tagged [`1ebc87f`](https://github.com/qayshp/palma-screen-scrub/commit/1ebc87fcda62b2dea12692869de03fe9ac7f70a7), which adds the provenance note above to `f0a76dd`. The December 29 date in the ZIP filename identifies the handoff, not the publication date. The [handoff ZIP and checksum](../README.md#source-snapshot) preserve that revision, not an APK or a new app version.

## Build lineage

The private August 19 archive notes distinguish 0.2.0 (before direct Binder tests), 0.3.0 (global GC and wait diagnostics) and 0.3.1 (added the [ordered global experiment](../STATIC_ORDERING_FINDINGS_2026-08-19.md)). The 0.4.0 trials compared overlay candidates. The 0.5.0 selector separated production from diagnostic settings. The 0.5.1 routing change addressed ambiguous package launches. These version numbers refer to local test builds, not GitHub releases.

## Using these revisions

The milestones above correspond in order to `681da7a`, `71f758f`, `c305808`, `b25b253` and `f8e308b`. Only the last of these contains the app build script, manifest and MainActivity together. Use it as the first complete source baseline. A dated experiment cannot be mapped to an earlier tree by date alone. Identify pre-Git binaries by version and APK digest in the [field notes](FIELD_NOTES.md). See [current status](../IMPLEMENTATION_STATUS.md) for later work.
