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

## Build lineage

The private August 19 archive notes distinguish 0.2.0 (before direct Binder tests), 0.3.0 (global GC and wait diagnostics) and 0.3.1 (added the [ordered global experiment](../STATIC_ORDERING_FINDINGS_2026-08-19.md)). The 0.4.0 trials compared overlay candidates. The 0.5.0 selector separated production from diagnostic settings. The 0.5.1 routing change addressed ambiguous package launches. These version numbers refer to local test builds, not GitHub releases.

## Using these revisions

The milestones above correspond in order to `681da7a`, `71f758f`, `c305808`, `b25b253` and `f8e308b`. Only the last of these contains the app build script, manifest and MainActivity together. Use it as the first complete source baseline. A dated experiment cannot be mapped to an earlier tree by date alone. Identify pre-Git binaries by version and APK digest in the [field notes](FIELD_NOTES.md). See [current status](../IMPLEMENTATION_STATUS.md) for later work.
