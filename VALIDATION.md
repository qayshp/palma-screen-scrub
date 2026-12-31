# Build and verification

## Verify the source snapshot

Download [PalmaScreenScrub-handoff-2026-12-29.zip](https://github.com/qayshp/palma-screen-scrub/releases/download/source-snapshot-2026-12-29-1ebc87f/PalmaScreenScrub-handoff-2026-12-29.zip) and its [SHA-256 checksum](https://github.com/qayshp/palma-screen-scrub/releases/download/source-snapshot-2026-12-29-1ebc87f/PalmaScreenScrub-handoff-2026-12-29.zip.sha256) to the same directory. Keep both filenames unchanged. The [source-only prerelease](https://github.com/qayshp/palma-screen-scrub/releases/tag/source-snapshot-2026-12-29-1ebc87f) contains no APK. Its checksum does not apply to GitHub’s automatically generated ZIP or tarball.

Run one of these checks in the download directory before extracting:

**Linux or Git Bash** (expect `OK`):

```sh
sha256sum -c PalmaScreenScrub-handoff-2026-12-29.zip.sha256
```

**PowerShell** (expect `True`):

```powershell
$zip = 'PalmaScreenScrub-handoff-2026-12-29.zip'
(Get-FileHash -Algorithm SHA256 $zip).Hash -eq ((Get-Content "$zip.sha256" -Raw) -split '\s+')[0]
```

If the check fails, stop and download the matching pair again. Otherwise, extract the ZIP and use the `PalmaScreenScrub` directory as the project root. The [host checks](#host-checks-and-acceptance) work without a Palma. Use a Git checkout for Git-specific checks.

## Local baseline

Use the repository root, Git, JDK 17, Android SDK Platform 35 and Build Tools 35.0.0. Set `JAVA_HOME` to the JDK and `ANDROID_HOME` to the SDK root, or use an untracked `local.properties` with `sdk.dir` for the latter. Install SDK Platform-Tools and put its `platform-tools` directory on PATH for ADB work only. Android Studio is optional. The wrapper pins Gradle 8.10.2, [plugins](build.gradle.kts) pin AGP 8.7.3 and Kotlin 2.0.21. First use requires network access unless the distribution and dependencies are cached.

| Host | Build from a clean checkout |
| --- | --- |
| Windows PowerShell | `.\gradlew.bat assembleDebug` |
| macOS / Linux | `sh ./gradlew assembleDebug` (use LF checkout, executable bit not required) |

The [app](app/build.gradle.kts) outputs `app/build/outputs/apk/debug/app-debug.apk`. With the SDK's `build-tools/35.0.0` directory on PATH, inspect the packaged app:

```sh
aapt dump badging app/build/outputs/apk/debug/app-debug.apk
aapt dump permissions app/build/outputs/apk/debug/app-debug.apk
aapt dump xmltree app/build/outputs/apk/debug/app-debug.apk AndroidManifest.xml
```

Expect package `dev.palma.screenscrub`, API 26/35 minimum/target and overlay permission. Use the XML tree for launcher aliases and priorities. Check the [manifest](app/src/main/AndroidManifest.xml) for the accessibility service's binding restriction and removal of unrelated SDK permissions. See [installation and device checks](ADB_LIVE_EXPERIMENTS.md) before replacing any APK.

**Optional SDK.** Only needed to test the [public BOOX paths](ONYX_API_INVENTORY_NOTES.md). The default build uses reflection and handles missing classes. `-PincludeBooxSdk=true` opts into `com.onyx.android.sdk:onyxsdk-device:1.3.5`. [Repository settings](settings.gradle.kts) allow plain HTTP for this source. Ask the maintainer for a trusted artifact source and checksum if your cache is empty. Do not treat a fresh HTTP download as authenticated. With a verified warm cache run `.\gradlew.bat --offline assembleDebug -PincludeBooxSdk=true` or `sh ./gradlew --offline assembleDebug -PincludeBooxSdk=true`. Both variants write the same path. Record the variant and hash before switching.

## Host checks and acceptance

1. Build the default variant and run `.\gradlew.bat assembleDebug testDebugUnitTest lintDebug` or `sh ./gradlew assembleDebug testDebugUnitTest lintDebug`. [JVM tests](app/src/test/java/dev/palma/screenscrub/AutomationTest.kt) exercise dispatch, profiles, seed limits, band boundaries and the production gate. No instrumentation tests. A successful build cannot validate Android routing or the panel.
2. With Python 3.12 (standard library, substitute `python3` if needed), run `python -B -m unittest discover -s tools` and the [host-only plans](CAMERA_PRESETS.md#host-only-checks). These exercise [synthetic and mocked inputs](tools/test_palma_evidence.py) and plan generation without ADB. [Replay](CAMERA_PRESETS.md#offline-replay) is optional and needs private files.
3. For documentation, check relative links and headings against tracked files plus additions, verify example flags with `--help`, then run `git diff --check` and `git status --short`. For code changes record the revision, build flavor, what ran, what was inspected and what remains untested.
4. Only on separately approved hardware, check [routing and restoration](ADB_LIVE_EXPERIMENTS.md), then the [manual controls](DEBUG_CAPTURE.md). Use [external video](CAMERA_SUITE.md) for claims about physical clearing. Keep reports redacted.

## Checker stills

Optional, offline: use Python 3.12 and Pillow (tested with 13.0.0, not needed for unit tests or log replay). Give [checker_contrast.py](tools/checker_contrast.py) a single privately held still of the app's ten-column checker test, not a screenshot. Example for the archived run 12 image only, in its decoded 512 × 910 orientation:

```sh
python -B tools/checker_contrast.py PRIVATE/run12.jpg --corners 68 99 433 101 442 789 51 787
```

Mark the four corners of the **app content** clockwise, beginning top left. Exclude system UI. A projective mapping samples columns 2–9 at three heights in each strip, with a three-pixel sample median per cell. Alternating second differences suppress linear brightness gradients. Values are the magnitude of the average signed difference divided by two, then the median of the three heights. Compare [strip readings](docs/FIELD_NOTES.md#five-recovered-august-19-stills) with no-clean and paced controls. Verify the seed, scale and exposure visually. This is a diagnostic comparison, not a calibrated classifier.

For the **separate** fixed-grid measurement in the [corrective video review](docs/FIELD_NOTES.md#offline-reanalysis), run `python -B tools/checker_contrast.py PRIVATE/frame-135.png --frame-texture` on an original 512 × 910 decoded PNG. This replaces the local Windows sampler. It reports mean green and mean absolute horizontal change over five pixels, not registered checker contrast. Compare only within the same framing. See also [system log replay](docs/EXPERIMENTS.md#replay-system-controls).

## Repair snapshots

[palma_snapshot.py](tools/palma_snapshot.py) compares allowlisted observations, not physical outcomes. Choose an existing private output directory and new filenames. The example values are **historical**, not assumed current. Use the comprehensive capture directory containing `before-getprop.txt`, `metadata.json`, `suite-logcat.txt` etc. The two manually supplied identifiers and pre-service VCOM are from the Aug 21 report. The second snapshot is a transcription of the Sept 25 About image. See [sources and interpretation](docs/REPAIR_EVIDENCE.md).

```sh
python -B tools/palma_snapshot.py --archive PRIVATE_CAPTURE --firmware 2026-06-04_00-21_4.2-rel_0603_095d17272b --epd TCONB-0xd3989a09-en --vcom 2.73 --output PRIVATE/before.json
python -B tools/palma_snapshot.py --model Palma --android 11 --patch 2024-02-01 --firmware 2026-06-04_00-21_4.2-rel_0603_095d17272b --epd TCONB-0xd3989a09-en --vcom 1.7 --output PRIVATE/after.json
python -B tools/palma_snapshot.py --compare PRIVATE/before.json PRIVATE/after.json --output PRIVATE/comparison.json
```

Use `--getprop FILE` or `--log FILE` for individual archived files. Compare only snapshot JSON files. Values are compared literally. Missing fields mean **unknown**, not unchanged; sensor fields use their named sources, not measured panel temperature. Raw kernel values and displayed magnitudes are separate. Check all text for private data before sharing.

**Optional, after permission and the untouched baseline only:** `python -B tools/palma_snapshot.py --serial SERIAL --output PRIVATE/current.json` reads selected properties, size, service names, package versions, installed base APK hash if accessible, thermal HAL status and battery reading. Add only observed `--firmware`, `--epd`, `--vcom` values. It does not install, modify settings, simulate input, clear logs, read device logcat or access protected nodes. Compare with the same `--compare` command using the new file and a fresh output name. Record actual refresh choices separately. Do not use the camera runners to collect a passive baseline.

## 2026-12-29 UTC · pause check against ce24793

Windows, unchanged Android source at [ce24793](https://github.com/qayshp/palma-screen-scrub/commit/ce247931df0cafde2cc18cfe1eadf54d4a5c3187), plus the handoff tools in this change. In a separate source copy with cached dependencies, ran `assembleDebug testDebugUnitTest lintDebug` offline, first normally and then with the [local 1.3.5 AAR](ONYX_API_INVENTORY_NOTES.md#offline-build-with-a-local-aar). Both APKs matched the Dec 26 **fresh copy** hashes below. Per variant: five JVM tests passed, lint reported 0 errors and 21 warnings, and package inspection confirmed 0.5.1 (7), API 26/35 and only the overlay permission requested. No installation, device experiment, Unix build, online SDK resolution or release.

Python 3.12: 27 host tests passed; checked all 12 CLI help screens and generated the three [host-only plans](CAMERA_PRESETS.md#host-only-checks) with 6/16/10 entries. The [system-control replay](docs/EXPERIMENTS.md#replay-system-controls) reproduced three UI taps, one key action and three mode transitions from archived logs, including marker fields and change counts. Pillow 13.0.0 reproduced both Windows sampler values at the recorded precision for all 30 corrective PNGs. These are reanalyses of historical evidence, not new trials.

A fresh read-only reviewer independently ran the 27 tests and checked the relative links. The reviewer identified a [T2 coverage gap](CAMERA_PRESETS.md#known-validity-traps). Reproduced on the host: the fixture `parse(trace("t2"), "t2")` reports observed T2 without errors despite sequential bands. Do not treat that result as a timing test. The original comprehensive recording remains unavailable.

## 2026-12-26 UTC · changes based on 76b6452

Executed on Windows with JDK 17.0.20, SDK 35, Gradle 8.10.2, cached dependencies. Both debug variants passed `assembleDebug testDebugUnitTest lintDebug` offline, forcing task execution, then again in a fresh copy of just the build inputs and app sources. Used the [verified local AAR setup](ONYX_API_INVENTORY_NOTES.md#offline-build-with-a-local-aar), not online SDK resolution. Five JVM tests passed per variant. Lint: 0 errors, 21 warnings per variant; review the HTML report under `app/build/reports/` before distribution. The API 30 Context display access was replaced with View access. The protected-permission lint suppression applies only to the manifest **removal** of DUMP.

- Packaged checks: 0.5.1 (7), API 26/35, only SYSTEM_ALERT_WINDOW requested, launcher priorities Quick 0 / Diagnostics −10 / Settings −20. Verified SDK class definitions in DEX. No claim of runtime API compatibility.
- Working checkout APK SHA-256: default `5562471C5F4DD4D3FAA3711AF3D154D13906E13B9347335AAF896A2EF2F0BF87`, local SDK `11123001115C8E39CE956F7A3546B2F91E24DF75F495BEDEA5F1C1AB0D0E9578`. Fresh copy: same default hash; SDK `5C77B0A1BFA4CE051CD941DE981602CC041048E5B75ACC289A797F5E9D19F631`. All 14 unpacked SDK APK entries matched by SHA-256 and both signatures verified with the same certificate. Byte-identical SDK packaging **not** established. Compare the exact installed binary, not a rebuild.
- Python: 22 host tests including synthetic band, gradient and perspective checks; CLI help, plans, [archived replay, review merge, matrix analysis and frame sampling](docs/FIELD_NOTES.md#offline-reanalysis). Archive vs About: five matches, one different reading, 17 unknown fields. No live ADB, device, emulator, Unix build, distribution or independent panel test. Changed timing, UI selection and cleanup require an authorized pilot.

## 2026-12-13 · source f8e308b

Executed on Windows in a separate clean Git clone with Temurin 17.0.20 and the SDK versions above. Initial offline resolution lacked cached plugin dependencies. `.\gradlew.bat --no-daemon --console=plain assembleDebug` succeeded online (32 tasks). `aapt` confirmed 0.5.1 (7), the package and SDK levels above, only `android.permission.SYSTEM_ALERT_WINDOW` in uses-permissions and the three launcher priorities (0, −10, −20) in packaged XML. This local non-SDK debug APK SHA-256 was `E4B426B8BD9432AB795D88CAD7DA8D26A39679356C91AF878EDF22F4E0424292`.

The standard optional offline command stopped at `:app:checkDebugAarMetadata` because `onyxsdk-device-1.3.5.aar` was uncached. The [local-AAR fallback](ONYX_API_INVENTORY_NOTES.md#offline-build-with-a-local-aar) then passed with the archived SDK. The APK had the same version, SDK levels and uses-permission. Direct DEX class-table inspection confirmed `EpdController`, `EpdDeviceManager` and `UpdateMode` definitions. SDK debug SHA-256: `23B647E7CF8816F10503C719EEAA1A166085A5B307E71AF665B8FD9E429FC4AB`. No online SDK retrieval or Maven compatibility test. [Archived installed APKs](docs/FIELD_NOTES.md#pre-git-apk-identities) are separate evidence.

Executed all eight tools' `--help`, the three [Python plan commands](CAMERA_PRESETS.md#host-only-checks), synthetic [presentation](docs/FIELD_NOTES.md#presentation-mismatch) and [timing](docs/FIELD_NOTES.md#timing-mismatch) reproductions and the [review merge](CAMERA_SUITE.md#joining-a-review) on private August 19 inputs. The regenerated 33-run joined JSON matched the archive. Device commands and offline matrix analysis were inspected only. No emulator, device, installation, camera, live ADB, Unix build or new physical test.

## 2026-08-11 · historical scaffold

Predates overlay support and Git. These permission counts and hashes apply only to those early builds.

Validated on 2026-08-11 with a temporary Temurin 17.0.20 JDK, Android SDK Platform 35, Build Tools 35.0.0, Gradle 8.10.2, Android Gradle Plugin 8.7.3, and Kotlin 2.0.21.

| Build | Command | Result | SHA-256 |
| --- | --- | --- | --- |
| Dependency-free fallback | `gradlew.bat --offline --no-daemon --console=plain assembleDebug` | Passed | `A5EB8D99E0CE7CB21F160D8E46A859BF967E524F0F463F287821C73FE0AE7F88` |
| Optional BOOX SDK | `gradlew.bat --offline --no-daemon --console=plain assembleDebug -PincludeBooxSdk=true` | Passed | `4DDD62583C09BA003FA9AB86862BCD5795AB059504ED4FAB574580CEACA52D34` |

`aapt dump badging` reports package `dev.palma.screenscrub`, `minSdkVersion` 26, and `targetSdkVersion` 35 for both. `aapt dump permissions` reports no declared permissions for either APK.

No Palma was attached during that build check. For later device evidence see the [field notes](docs/FIELD_NOTES.md).
