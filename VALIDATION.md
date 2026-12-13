# Build and verification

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

1. Build the default variant. There are no checked-in unit or instrumentation tests. A successful build cannot validate Android routing or the panel.
2. With Python 3.12 (standard library, use `python3` if needed), run the [host-only planning checks](CAMERA_PRESETS.md#host-only-checks) when working on tools. These check plan generation, not timing or display behavior.
3. For documentation, check relative links and headings against tracked files plus additions, verify example flags with `--help`, then run `git diff --check` and `git status --short`. For code changes record the revision, build flavor, what ran, what was inspected and what remains untested.
4. Only on separately approved hardware, check [routing and restoration](ADB_LIVE_EXPERIMENTS.md), then the [manual controls](DEBUG_CAPTURE.md). Use [external video](CAMERA_SUITE.md) for claims about physical clearing. Keep reports redacted.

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
