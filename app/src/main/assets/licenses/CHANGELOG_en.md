# Changelog

Current version: **1.8.7** (versionCode 31)

Current version: **1.8.7** (versionCode 31)

## 1.8.7 - 2026-12-31 | Page-level multi-turn transcript history (F-10; off by default, local only; test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0.

**User-visible (F-10 page-level transcript history)**
- The menu adds "Page transcript history (local only)", off by default. When enabled, finished Chinese/English file transcriptions and live recordings are saved automatically, keeping the 5 most recent entries. Each entry stores only time, language, text and timeline: **no audio, no network and no new permissions**. Data is written only to the page's `localStorage`.
- The native dialog offers enable/disable and "Clear history" with a second confirmation. Disabling stops new saves but keeps existing entries visible in the page history panel; only clearing deletes them.
- A history panel appears below the result (when enabled or when entries exist): each entry shows time, language and text with "Copy" and "Use as current result" actions; the empty state says "No history yet". The panel is hidden when disabled with no records.
- Stored text and timeline are size-capped, corrupted storage falls back safely to an empty history, English UI strings are added, and the privacy text documents the local history data scope.

**Verification and build**
- `tools/e2e_web_test.py` adds F-10 checks: default off, two saved file transcriptions, copy, use as current result, retained entries with no new save while off, reload persistence, clear, native-bridge enabled empty state and English history labels; the live-recording E2E verifies one entry is saved after stopping.
- `tools/android_smoke.py` adds the native menu flow: default-off dialog -> On -> confirm On -> Off -> confirm Off -> clear confirmation.
- The test/debug APK is built with the existing Android Debug certificate (no new certificate); `android:debuggable=true`; version 1.8.7 / 31. Generated pages and WASM change with the page code; the model manifest and 7 permissions are unchanged. No 1.8.7 source package or release manifest is generated; the official release remains 1.7.0.

## 1.8.6 - 2026-12-31 | Web patch governance phase 2: label hooks and generator contract (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0.

**Tooling and maintainability (E-02)**
- 31 visible-label replacements are now named injection hooks, bringing `PATCH_HOOKS` to 71; label replacements no longer use unconditional replace-all but validate the exact occurrence count through `apply_hook` (two labels are expected twice, the rest once), reporting the hook name on failure.
- `test_web_patch.py` now checks the generator contract: hooks are unique and number 71, and the English mapping schema contains 97 `[Chinese, English]` pairs; deterministic generation, no CJK on the English page and script syntax checks remain.
- The generated Chinese/English pages and both WASM files are byte-identical to the previous build (`index.html`/`index_en.html` hashes unchanged, `PATCH_TEST_OK`); app features, page content, model manifest and the 7 permissions are unchanged.

## 1.8.5 - 2026-12-31 | Web patch governance phase 1: named injection hooks and i18n validation (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0.

**Tooling and maintainability (E-02)**
- `tools/prepare_web_assets.py` now uses named injection hooks (`PATCH_HOOKS`/`apply_hook`) for 40 key patch points and requires an exact match count; errors include the hook name to make upstream upgrades easier to diagnose.
- Loading the English-page i18n mapping now validates its schema (non-empty list, each entry `[Chinese, English]`, non-empty unique source strings); the generated page still must contain no CJK characters.
- This is structural work only: **the generated Chinese/English pages are byte-identical** (`PATCH_TEST_OK`; `index.html` and `index_en.html` hashes unchanged); app features, page content, WASM, model manifest and the 7 permissions are unchanged.

## 1.8.4 - 2026-12-31 | Test version increment: verify debug upgrade path (not release-signed)

> This build is only for testing version updates and the upgrade path; app features are the same as 1.8.3. It is built with the same Android Debug certificate, issues no new certificate, is not a release-signed build, and cannot upgrade over official 1.7.0.

**Version and distribution**
- Version **1.8.4 / versionCode 28**; app Java, pages, WASM, model manifest and the 7 permissions are the same as 1.8.3.
- Can verify the 1.8.3 debug -> 1.8.4 debug in-place upgrade (same Debug certificate); no release-signed APK, source package or release manifest is generated.

## 1.8.3 - 2026-12-31 | Development debug build: test hardening and Linux external-WAV E2E fix

> This version is currently provided only as a **development debug APK**, signed with a debug key and built with `android:debuggable`; it is not a release-signed build and cannot upgrade over the official 1.7.0. App features are unchanged from 1.8.2.

**Tests and tooling**
- **8 kHz resampling**: `PcmResamplerTest` adds blocked 8 kHz->16 kHz length, finite/range and 0.5 DC amplitude assertions, 12 in total; JVM total is 312.
- **Emulator smoke**: `tools/android_smoke.py` expands to **111 UI actions**, adding download-manager Wi-Fi-only Off->On->Off, cache quota 300->150->300 MiB, and background recording policy Stop->Continue->Stop with summary/button/dialog and log checks.
- **Linux external-WAV E2E**: fixes `e2e_web_test.py` not creating the long-audio sample directory when `--en-wav/--zh-wav` are used in a clean environment; WSL Ubuntu 22.04 passes `E2E_OK` with external 16 kHz SAPI fixtures.
- **Debug build**: `build-apk.ps1` adds optional `-Debuggable` (`aapt2 link --debug-mode`) and names the artifact `TinyASR-Android-<version>-debug.apk`; default builds leave it off.

**Compatibility**
- Version **1.8.3 / versionCode 27**; app Java, pages, WASM, model manifest and the 7 permissions are unchanged; JVM **312**, UiText **633**. The 64-item real-device checklist still requires physical hardware.

## 1.8.2 - 2026-12-30 | Privacy and security closeout: optional sensitive mode and legacy public log export removed

**Features and fixes**
- **Optional sensitive mode (S-09)**: The menu adds "Privacy & security (sensitive mode)", off by default. When enabled, the main window sets `FLAG_SECURE`, blocking system screenshots and screen recording and hiding content from recent-app previews; disabling clears it immediately. Stored locally in SharedPreferences (`settings`, `secure_screen`); no network and no new permission. Screen casting or accessibility features may be affected on some devices.
- **Legacy public log export removed (C-08)**: Removed the unused raw-log "save" code that wrote `tinyasr-log-*.txt` to public "Download/TinyASR/". Diagnostic logs remain available through download/share in "Diagnostic log" (sharing uses a private cache and a read-only URI grant), and copied log text goes only to the clipboard.

**Verification and compatibility**
- **JVM and contracts**: **309 JVM assertions** (`UiTextTest` adds 3 sensitive-mode/legacy-copy assertions for 41 total); `PATCH_TEST_OK`; pages and the 97 web replacements are unchanged; native mappings contain **633 entries** (625 Chinese texts + 8 punctuation helpers).
- **Emulator and gate**: Android 15 ATD verified the privacy and security dialog toggle, persistence and the `FLAG_SECURE` window flag (see `TEST-REPORT.md`); Android Lint remains **0 error / 41 warning**; the 93-action log/diagnostics UI regression continues to pass; see `TEST-REPORT.md` for the complete temporary-key gate.
- **Compatibility**: Version **1.8.2 / versionCode 26**; pages, WASM, model manifest and the 7 permissions are unchanged. The 64-item real-device checklist still requires physical hardware.

## 1.8.1 - 2026-12-30 | Download and cache UX: ETA, inline retry, localized model names and verification state

**Features and fixes**
- **Download ETA**: the download manager estimates the remaining time from progress between two refreshes (hidden when the sample interval is under 400 ms or there is no progress) and shows it on the progress row as `m:ss` / `h:mm:ss`. Pure-Java `DownloadProgress`, with 16 new JVM assertions.
- **Inline retry for failed entries**: failed, cancelled or leftover paused entries show a Retry button in the download manager. `WebAssetServer.retryDownload()` reuses the existing verification, resume, single-flight and quota pipeline without requiring a new page request, and updates state correctly on success, cache hit or failure.
- **Localized model names**: active downloads, failed/paused entries, the cache list, delete confirmation, toasts and the foreground download notification now use localized language/component names (`ModelNames`, all 41 models/components in Chinese and English); unknown files fall back to the raw file name.
- **Richer cache entries**: cached items show the localized name, size, download time (file modification time, `yyyy-MM-dd HH:mm`) and verification state (`.verified` matching the manifest SHA-256 shows Verified, otherwise Unverified).
- **Validated network check**: `hasUsableNetwork()` now requires the active network to expose `NET_CAPABILITY_INTERNET`, `NET_CAPABILITY_VALIDATED` and `NET_CAPABILITY_NOT_SUSPENDED`, so unvalidated or suspended networks do not start a download.

**Verification and compatibility**
- **JVM and contracts**: **306 JVM assertions** (16 new `DownloadProgressTest` assertions and 5 new `UiTextTest` model-name assertions; `LogFilterTest` 44, `DiagnosticPackTest` 51); `PATCH_TEST_OK`; pages and the 97 web replacements are unchanged; native mappings contain **629 entries** (621 Chinese texts + 8 punctuation helpers).
- **Host and emulator**: Android Lint stays at **0 errors / 41 warnings**; the 93-action log/diagnostic UI regression in `tools/android_smoke.py` passes; full release-gate results (reproducible build, APK checks, E2E, release tools) are in `TEST-REPORT.md`.
- **Compatibility**: version **1.8.1 / versionCode 25**; pages, WASM, model manifest and the 7 permissions are unchanged. The 64-item real-device checklist still requires physical hardware.

## 1.8.0 - 2026-12-30 | Log caching and paging, diagnostic redaction fixes, and full UI verification

**Features and UX**
- **Incremental log cache**: `DiagLog.snapshot()` caches the merged current/previous log and its parsed index. Normal appends read only the newly written tail; rotation, truncation, clearing or external modification triggers a full rebuild. `readAll()`, report building, download and sharing all reuse this snapshot instead of re-reading both segments each time.
- **Paged log viewer**: the diagnostic log dialog shows 100 entries per page and puts only the current page's text into the `TextView`. It opens on the newest page, adds Previous / Next and a page indicator, and correctly disables the buttons at the first/last page. Search starts at page 1, clearing search returns to the newest page, and Refresh keeps the current paging mode.
- **Copy current page**: the log dialog button is now "Copy page" and copies only the visible page. The emulator smoke pastes it into "Edit / paste text" and verifies the character count.

**Fixes**
- **Redaction gaps**: `DiagnosticRedactor` now replaces relative paths/filenames such as `Download/TinyASR/tinyasr-diagnostics-….zip` and `cache/diagnostics/…zip` with `<path>` as a whole. Redacted exports also redact Structured events in `report.txt` and `events.jsonl`. Model cache diagnostic names (e.g. `en-ru-uk.tzf.gz`) remain visible by the existing convention.

**Verification and compatibility**
- **JVM and contracts**: **285 JVM assertions** (`LogFilterTest` 44, `DiagnosticPackTest` 51, etc.); `PATCH_TEST_OK`; pages and the 97 web replacements are unchanged; native mappings contain **583 entries** (575 Chinese texts + 8 punctuation helpers).
- **Host gate**: `JAVA_TESTS_OK`, `PATCH_TEST_OK`, `ANDROID_LINT_TESTS_OK passed=35`, `LINT_OK errors=0 warnings=41`, `CI_OK`.
- **Emulator verification**: `tools/android_smoke.py` grew to **93 UI actions** on Android 15 ATD (API 35, WebView 124, en-US): log paging and edge states, search/clear, cached-refresh counters, Copy page plus clipboard paste, diagnostic download (cancel, unredacted, redacted 4-entry ZIP), diagnostic share (cancel, redacted plus system Chooser), About, Clear (cancel keeps 175 entries; confirm leaves 2; a later export has a 359-character log without `app process start`), Close and clean exit. Redacted bundles expose neither `Download/TinyASR` nor `tinyasr-diagnostics-` in the report, log, page or events.
- **Compatibility**: version **1.8.0 / versionCode 24**; pages, WASM, model manifest and the 7 permissions are unchanged. The 64-item real-device checklist still requires physical hardware; see `TEST-REPORT.md` for full evidence.

## 1.7.0 - 2026-12-30 | Engineering hardening: hosted CI, cross-platform builds, and Android Lint

**Engineering and automation**
- **GitHub Actions hosted CI (E-01/E-03)**: new `.github/workflows/ci.yml` with `host` and `apk-smoke` jobs. `host` runs on Windows and Ubuntu, installs JDK 17, Python 3.12, Node.js 22, Android SDK 35 and build-tools 35.0.0, downloads the four E2E model fixtures pinned by the model manifest (revision, size, SHA-256), runs the CI helper unit tests and `tools/ci.ps1 -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint`. Windows runs host E2E only when both Zira and Huihui SAPI voices are installed; otherwise, like Linux, it explicitly skips and writes a notice. `apk-smoke` builds the APK on Ubuntu with an ephemeral test key and runs `check_apk.py --cert-sha256`; the test key is not a release key and no artifact is uploaded. The workflow uses read-only permissions and needs no repository secrets.
- **Cross-platform build and gate**: `build-apk.ps1`, `tools/ci.ps1` and `tools/run-java-tests.ps1` now select tool suffixes, paths, the Python launcher (Windows `python`, elsewhere `python3`) and the PowerShell host by platform (Windows PowerShell 5.1 or pwsh; on non-Windows it uses `pwsh` without `-ExecutionPolicy`). `tools/check_apk.py` and `tools/e2e_web_test.py` also discover SDK tools and Chrome per platform. On Linux, WSL Ubuntu 22.04 (PowerShell 7.7.1, JDK 17, Python 3.10, Node 20, Linux Android SDK 35) ran the host gate successfully and built and signed an APK with an ephemeral key. macOS was not tested.
- **Android Lint without Gradle**: new `tools/android_lint.py` copies AndroidManifest.xml into a temporary project, injects `minSdkVersion=26`/`targetSdkVersion=35` (the real build passes these to aapt2 link), and runs the SDK's standalone `lint` over the Java sources, resources and platform jar. It parses the XML report: Error/Fatal fails the gate, while warnings are reported. Reports are written to `build/lint/lint-results.txt` and `.xml`. Measured result: **0 errors / 41 warnings** (ObsoleteSdkInt 16, SetTextI18n 11, ApplySharedPref 2, MissingVersion 2, UnusedResources 2, MonochromeLauncherIcon 2, PrivateApi 1, UnusedAttribute 1, AppBundleLocaleChanges 1, SetJavaScriptEnabled 1, DataExtractionRules 1, Overdraw 1). `tools/ci.ps1` adds `-WithLint` (off by default; when enabled it first runs the 35 wrapper unit tests and then lint). No dedicated SAST scanner is added in this release.
- **Model fixture fetcher**: new `tools/fetch_ci_models.py` downloads the four E2E models at the manifest's pinned revision and verifies their exact size and SHA-256. It writes a `.part` file, verifies it, atomically replaces the destination, skips already-valid files, and retries other mirrors after a failure; `--check-only` only verifies. 17 new unit tests cover manifest handling, verification and a local HTTP mirror. Models are not included in the APK or source package.
- **Release and source package**: version **1.7.0 / versionCode 23**. The source package now includes `.github/workflows/ci.yml` and documents the cross-platform tools and `-WithLint`; release-tool tests grow from 51 to **52**, SPDX-tagged project source files from 58 to **62**. Application Java behavior, pages, WASM, model manifest and permissions are unchanged; the APK is rebuilt only for the version and bundled `CHANGELOG`/`CHANGES` documentation. `UiText` stays at 579 entries and JVM tests at 271.

**Verification and limits**
- The Windows local host gate (`-SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint`) passed: page contract, **271 JVM assertions**, Chrome E2E (including 4 virtual-microphone live cases), Android Lint (0 errors / 41 warnings) and 35 wrapper unit tests. The 17 model-fetcher tests and 52 release-tool tests passed. Final release-gate results (reproducible build, APK check, emulator smoke, source package/release manifest) and final hashes are in `TEST-REPORT.md` section v1.7.0.
- Linux WSL test: `ci.ps1 -SkipE2e -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint` passed (page contract, 271 JVM assertions, Lint, 35 wrapper tests); after copying the project, `build-apk.ps1` produced and signed an APK with an ephemeral key. macOS is unverified. Linux host E2E did not run (no SAPI WAV fixtures; external `--en-wav/--zh-wav` is required).
- The workflow YAML was parsed and validated locally. These changes were not pushed to GitHub, so the hosted Actions run will be recorded only after the first push. The 64 real-device checks still require physical hardware; this release has no app behavior changes and adds no device checks.

## 1.6.9 - 2026-12-30 | Offline model import, WebView startup preflight, and emulator smoke

**Features and fixes**
- **Offline model import (F-11)**: "Downloads & cache" gains "Import offline models": pick one or more official `.gz` model/component files, or a ZIP containing them (at the root or under one top-level folder), through the system file picker. Each file is streamed against the embedded `model-manifest.json` (exact size + SHA-256) into a temporary `.importing` file and only then atomically renamed into the cache with a `.verified` marker. Unknown names, path traversal, duplicate/unsafe ZIP entries, size or hash mismatches, oversized bundles, and insufficient free space or cache quota are rejected without leaving temporary files. Valid cached files are skipped; corrupt cached files are replaced only after a successful verified import. Downloads, deletes and cache clearing are refused while an import is active; the cache list refreshes when it finishes and the page is not retried automatically. Logs record only model names/results/sizes/timing, never URIs or local paths.
- **WebView capability preflight (S-06)**: before loading the main page, a local `assets/web/capability.html` probe checks WebAssembly (Module/Instance/Memory/validate), Worker, fetch/Response, Promise, Blob/URL.createObjectURL, TextDecoder, AudioContext, AudioWorkletNode/addModule and OfflineAudioContext. `navigator.mediaDevices` and SharedArrayBuffer/crossOriginIsolated are optional only (native AudioRecord and single-thread fallbacks exist). Missing required capabilities, unavailable WebView provider, timeout (3 s) or probe errors show an actionable dialog (Retry / Open WebView settings / Exit app) without loading the main page or granting JS-bridge trust; returning from system settings re-runs the probe. The result is written to the diagnostic log.
- **Emulator smoke (E-01 partial)**: new `tools/android_smoke.py` and optional `tools/ci.ps1 -SmokeAvd <avd>`: boots or reuses an Android emulator, installs the APK with cleared data, cold-starts it, verifies the preflight and main page, handles the offline first-run warning and onboarding, opens the menu and diagnostic dialog (hint and Refresh button), and checks for a clean exit and no FATAL crash. This first version needs no network, model download or transcription; the default six-step CI and its `CI_OK` format are unchanged.
- **Compatibility/permissions**: `AndroidManifest.xml` adds `<queries>` so Android 11+ `resolveActivity()` can discover document pickers; no permission is added (still 7), and offline import falls back to `ACTION_GET_CONTENT`. `UiText` has 579 entries (571 Chinese strings + 8 punctuation helpers); the Chinese/English pages, WASM and model manifest are unchanged.

**Verification**
- JVM **271 assertions**, including new `OfflineImportPolicyTest` (36) and `WebViewCapabilityPolicyTest` (11); 51 release-tool tests; 58 SPDX-tagged project source files; the source package and release manifest are rebuilt by step 6.
- Android 15 ATD emulator (WebView 124, no network): a ZIP with four models imported in about 0.36 s with the correct cache list and total; an offline restart hit only the imported cache and completed an English TTS file transcription; raw multi-select produced 1 success and 2 failures (corrupt size, unknown name); a 35.5 MiB pack was refused under a 60 MiB quota without writing; a traversal ZIP was rejected; no `.importing` files remained and every `.verified` hash matched the manifest. WebView preflight passed in about 0.2 s with optional `sharedArrayBuffer` missing; the smoke script passed end-to-end with `--avd` (`SMOKE_OK`).
- The 64 real-device checks and physical-device validation remain pending. The negative old-WebView dialog is covered only by policy unit tests. The ATD image lacks a system document picker, so the SAF path was verified with a temporary external test picker that is not part of the app. See `TEST-REPORT.md` section v1.6.9.

## 1.6.8 - 2026-12-30 | Log retention and retrieval improvements

**Fixes: log error levels, search, and dialog operations**
- Page `[page-status]` engine/startup/model-download failures are now logged at `ERROR` (fatal WASM failures used to be INFO, so `level:error` found nothing); the search hint now names the real `tag:page-status / level:error`. JS errors and uncaught exceptions keep their existing levels.
- Log dialog: search is debounced by 150 ms and runs on a background thread using a reusable `LogFilter.Index` that caches parsed entries and lower-cased text, instead of re-parsing the entire log on the UI thread for every keystroke. A Refresh button next to the count reloads the log while preserving the filter. After an export the dialog reloads and re-applies the filter (it no longer overwrites the view with the full log while leaving the count/copy buffer stale). Clear now asks for confirmation and refreshes afterwards. Copy failures show a message and are logged.
- Operation trail: dialog open/close (duration, filter active, matched/total), refresh, filter (query length, matched count, elapsed time only - no raw query text), copy (filtered flag, characters), download/share confirmation opened, and clear request/cancel/confirmed are logged; the close event carries a summary of the session.

**Log retention**
- The per-segment `tinyasr.log` limit grows from 1.5 MiB to **2 MiB**. The current segment and the previous rotated segment (`tinyasr.old.log`) are both read, searched and exported together: the `tinyasr.log` ZIP entry contains the older followed by the newer segment, and `events.jsonl` likewise merges `events.old.jsonl`. Rotation during a long recording therefore no longer drops the earlier half from the diagnostic bundle. Clear still removes both current and rotated segments.
- `DiagLog.init` records `app process start` only once per real process (Activity recreation no longer repeats it). On the first init of a process it checks the previous exit marker: a normal `onDestroy` (when `isFinishing()`) saves a marker reported as `clean onDestroy at ...`; otherwise the log says `absent` (first run, force-stop, system kill or abnormal exit). `onTrimMemory`/`onLowMemory` are also recorded to correlate system pressure. Native crash stacks still require system logcat.
- The diagnostic report adds a `Log retention:` line with current/old log and event byte sizes and the segment limit; `page-diagnostic.json` fields and structured phase event format are unchanged.
- `UiText` mapping grows from 524 to **528 entries** (520 Chinese UI strings + 8 punctuation helpers: new strings for Refresh, the clear confirmation, Copy failed and the Error prefix; obsolete old hint and scroll-truncation strings removed). `LogFilterTest` grows from 21 to **31 assertions** (index reuse, page-status error search, a 2,000-entry log, etc.), total JVM assertions from 214 to **224**. Pages, WASM, model manifest and permissions are unchanged.

**Validation and limitations**
- Automated: **224 JVM assertions** (`LogFilterTest` 31), page contract (Chinese/English page bytes identical to v1.6.7), Chrome E2E, reproducible build, APK checks and release-artifact gate (SPDX/source package/release manifest) are recorded in `TEST-REPORT.md` section v1.6.8. Physical-device verification of the log dialog layout, refresh/clear confirmation and the new retention behavior is still required; the v1.6.6 long-recording live-commit fix still awaits a long physical-device recording test.

## 1.6.7 - 2026-12-30 | Release engineering and license compliance wrap-up

**SPDX headers and copyright notices (C-05)**
- Added `SPDX-License-Identifier: GPL-3.0-or-later` and a copyright line to all 48 existing project-owned source files (20 Java sources under `app/src/main/java`, 16 test and bridge Java files under `tools/java-tests`, 9 Python tools, and 3 PowerShell scripts: `tools/ci.ps1`, `tools/run-java-tests.ps1` and `build-apk.ps1`). The release tooling and tests added in this version carry the same header. The `UiText.java` generator template emits the same header, and regenerating the file leaves it unchanged. No upstream TinyASR file was edited; its GPL-3.0-or-later license and third-party notices are unchanged.

**Automated corresponding-source package and release manifest (C-07 / O-10)**
- New `tools/release_artifacts.py`: checks SPDX headers in project-owned sources and builds `dist/TinyASR-Android-1.6.7-source.zip` from an allowlist - the Android project (`app/src`, `tools`, `docs`, root documents and build scripts) and the upstream engine source snapshot (`tinyasr/Cargo.toml`, `Cargo.lock`, `src`, `include`, `web`, etc., with the v1.6.2/v1.6.6 patches applied). Models, signing keys, `target`, `.git` and caches are excluded. Inside the archive, `SOURCE-README.md` documents the build, reproduction and WASM rebuild steps plus the path-sensitivity limit, and `SOURCE-MANIFEST.sha256` lists the SHA-256 of every file. Entries are sorted with fixed 1980-01-01 timestamps and fixed permissions; two internal builds must be byte-identical.
- New `dist/TinyASR-Android-1.6.7-release.json`: records the version, the filename/size/SHA-256 of the APK and source package, both WASM binaries, the Chinese and English pages, the model manifest (revision / 41 files / hash), the upstream base commit `39021c5...`, hashes of both patches, the SPDX file count and the license. After writing, it is re-read and compared with freshly computed values.
- `tools/ci.ps1` grows from 5 to 6 steps: step 6 runs `tools/test_release_artifacts.py` (SPDX missing/late headers, source-package contents/exclusions/determinism/tamper detection, release-manifest tamper detection) and `release_artifacts.py`. New options are `-UpstreamDir` (default: sibling `tinyasr`) and `-SkipReleaseArtifacts`. The final `CI_OK` line adds `release=ok`.
- App features, Java behavior, pages, WASM, model manifest and permissions are unchanged in this version; the APK is rebuilt only because the source license headers changed (version 1.6.7 / versionCode 20).

**Validation and limitations**
- `python tools/release_artifacts.py --check-spdx` reports `SPDX_OK files=50 license=GPL-3.0-or-later`; `tools/test_release_artifacts.py` passes; regenerating `UiText.java` with `tools/gen_ui_text.py` matches the checked-in file (524 entries).
- JVM stays at **214 assertions**; the page contract, 4 fake-microphone live E2E cases, file/recovery E2E and model-manifest gate still pass; `ci.ps1 -CheckRepro` produces identical bytes across two builds, verifies the APK, and generates the source package and release manifest.
- The source package contains source, documentation and the existing built WASM binaries only; it excludes models and signing keys. WASM embeds local source paths, so byte-identical WASM across machines or checkout paths is not promised (the APK uses the WASM already in the project). Hosted CI (such as GitHub Actions), cross-platform/Lint checks and the 62 physical-device checklist items remain pending; this version adds no feature verifiable on a physical device, and the v1.6.6 long-recording physical-device retest is still required.

## 1.6.6 - 2026-12-29 | Long-recording live commit fix

**Fix: continuous speech produced only a draft, zero timeline segments, and a worker falling behind real time**
- A real-device diagnostic bundle (1.6.2, HUAWEI SGT-AL10 / Android 16 / WebView 114) showed a 29 min 17 s background recording with `transcript.chars=330` but `paragraphs=0` and `timelineSegments=0`; the log contained no error, while worker processing trailed real time. The older v1.5.1/v1.6.0 `capacity_overflow`/`rust_oom` failures also followed unbounded growth of the uncommitted region. Desktop Chrome with fake-microphone continuous Chinese reproduced it: 130 s produced only partial events, zero commits, and a growing worker backlog.
- Root cause: a long Chinese turn is often a single word piece in `Session.open` (`ws.len()==1`). `commit(false)` only scans `0..ws.len()-1` for a sentence end, and its CAP (20 s) fallback required `ws.len()>1`, so neither path could freeze anything and the open region only grew. The v1.6.2 overdue forced re-decode then repeatedly fully decoded an ever-larger region, slowing the worker further; this matches the stacks that finally failed in `pool::zeros`/`Embed::convnext` in the earlier logs.
- Fix (`tinyasr/src/session.rs`, patch `tools/patches/tinyasr-session-commit.patch`): sentence-end commit now selects the newest open sentence end that has enough following audio (SURE) and was stable across two consecutive re-decodes, instead of returning early when only the latest end is not ready and skipping the CAP fallback. When CAP is exceeded, even a single word piece is frozen at the current end; this forced cut carries no left context so that a word spanning the cut is not dropped by `w.t >= o0`. The open region is bounded again at about 20 s, commits happen while recording, and the timeline regains segments.
- Rebuilt single-thread WASM (stable Rust 1.95, `wasm32-unknown-unknown`, same flags as v1.6.2): `tinyasr.wasm` 888,328 bytes / `6963555c6aaf2720409b1b76457e1f27f4788b3d2ac61b2b00aa480ce1a7cb7f`; `tinyasr-relaxed.wasm` 884,414 bytes / `68450da63ff7145c1c41ec8846118ff53c1c1f94dc9559bf3693739e048e1650`. Models, pages, JS interfaces, permissions, file transcription and the automatic/manual language paths are unchanged; `tinyasr-mt*` is unchanged.
- `tools/e2e_web_test.py` adds `run_live_continuous_commit_test`: the Chinese fixture is repeated into 60 s of continuous speech fed through Chrome's fake microphone, and while recording is still active the page must report `paragraphs>0` and `timelineSegments>0` (the old engine reports 0). The three existing fake-microphone language-detection cases and all file/page/recovery cases still pass.
- Validation: JVM stays at **214 assertions**; final CI records, E2E output and APK checks are in `TEST-REPORT.md` section v1.6.6. Physical-device retesting of long continuous Chinese, background/screen-off and 150% font with 1.6.6 is still required.

## 1.6.5 - 2026-12-29 | Detect-first auto mode and redacted diagnostic export

**Detect-first auto mode (O-03)**
- On first use (no remembered language, no `tinyasr.lang` in localStorage) with the model set to auto-detect, the page no longer downloads or loads the default language model first. It starts capturing and buffers audio locally, lets tinylid check at the 1/2/5/10/20-second speech thresholds, then downloads/loads only the detected language pack and starts the Worker session with `replay` over the buffered audio, continuing live transcription. This avoids downloading a wrong-language model and showing gibberish preview text.
- If Stop is pressed before a confident detection, the final check falls back to the likeliest detected language (only when no language is remembered), the remembered language, or the default language, loads that model and transcribes all buffered audio. Added `switching`/`confirmed`/`done` guards to prevent duplicate switches or double transcription.
- Auto mode with a remembered language keeps the immediate preload fast path; manual model selection, file transcription, re-transcription and share import are unchanged.
- `tools/web_i18n_en.json` grows from 96 to 97 entries (one standalone listening status string); page contract is now Chinese 62 required + 11 forbidden markers and English 23 required markers; the English auto option remains `Auto-detect language`.
- `tools/e2e_web_test.py` adds Chrome fake-microphone live tests for O-03: English locale with Chinese speech requests only `zh.tzf.gz` and produces a Chinese transcript; Chinese locale with English speech requests only `en-ru-uk.tzf.gz` and produces an English transcript; with saved language `en` in an English locale, `en-ru-uk.tzf.gz` is preloaded within about 1 second and a transcript appears. All existing Chinese/English page E2E checks still pass.
- Additional manual check: stopping a first English recording after 2.2 s in a Chinese locale downloads only the English pack and yields a 36-char English transcript after Stop.

**Optional redaction for diagnostic exports (O-07)**
- Added the pure-Java `DiagnosticRedactor` (59 lines) and 20 JVM assertions (`DiagnosticPackTest` 30 -> 50; total JVM assertions 194 -> 214). The Download and Share diagnostic confirmations now include the checkbox "Redacted export (hide device identifiers, system properties, and paths/filenames in logs)" (unchecked by default); the confirmation is a scrollable custom layout with in-view Cancel and Download/Share buttons, verified complete at 150% font.
- When checked, `report.txt` starts with a `Redaction: enabled` line, replaces manufacturer/brand/model/fingerprint with `<redacted>` and keeps Android release/API plus WebView provider/version; `tinyasr.log` hides device/system-property/User-Agent/page-helper-UA fields, common absolute paths, content/file URIs and media/document filenames (shared names with spaces or Unicode included); `page-diagnostic.json` replaces its `ua` value with `<redacted>`; `events.jsonl` is kept (it contains no such data). The bundle still has four entries.
- Default export/sharing (checkbox unchecked) and the engine-error dialog's "Download diagnostic bundle" keep the previous behavior. Redaction is best-effort pattern matching (unusual vendor fields or custom names may survive and diagnostic detail is reduced); this is explained in the UI and privacy policy. No new permissions or network access.
- Emulator checks: an unchecked ZIP contains the raw device model/fingerprint/UA/system properties; a checked ZIP (four entries) contains `Redaction: enabled` and `Device: <redacted>`, while `report.txt`/`tinyasr.log`/`page-diagnostic.json` contain no raw model, UA, system properties or path leaks. `Android: 15 (API 35)` and model-cache diagnostics are preserved. Both Download and Share confirmations are complete at 150% font.
- `UiText` mapping grows from 523 to 524 entries (515 -> 516 Chinese UI strings + 8 punctuation helpers); `tools/check_apk.py` requires `DiagnosticRedactor`.

**Validation and limitations**
- Automated: page contract (Chinese page 108,508 bytes / `d244edd6...`, English page 108,188 bytes / `f8630f88...`), **214 JVM assertions** (`DiagnosticPackTest` 50), Chrome E2E (including 3 fake-microphone live cases), reproducible build and APK static validation (**20 classes**, 36 entries, 7 permissions) - see `TEST-REPORT.md` section v1.6.5 and the final checksum table.
- WASM and the model manifest are unchanged; fixed model sources and the 7 permissions are unchanged.
- Real-microphone first-detection latency and misdetection rates, the confirmation dialogs at 150%/landscape on physical devices, redaction coverage for unusual real-world names/paths and real share receivers still need physical-device validation. The emulator runs with `-no-audio`, so detect-first is covered by injected fake-microphone audio in Chrome.

## 1.6.4 - 2026-12-29 | Structured phase logging and English documentation

**Structured event log and phase timings**
- New local JSON Lines event log `filesDir/logs/events.jsonl` (rotated to `events.old.jsonl` at about 1 MiB). Each line is a JSON object with `ts`, `uptimeMs`, `sinceInitMs`, `kind`, `tag` and `fields`; the file is cleared with the diagnostic log and is never uploaded automatically.
- Recorded phases: `page_ready` (first page-ready report of the process; `sinceInitMs` gives startup-to-ready time), `model_download` (file, bytes, download duration in ms, resumed offset), `model_cache_hit` (file, bytes), `model_loaded` (file, model-load milliseconds reported by the recognition Worker) and `first_text` (elapsed ms from live-recording start to the first visible words/open text, with language code and model file name). No event contains transcript text, audio, file contents, location or contacts.
- Native bridge adds `tinyasrAndroid.event(kind, JSON)` with the same trusted-page check; `MainActivity` records `page_ready` from the first page-ready status, and `WebAssetServer` records model download/cache events (download duration starts when the streaming response starts and ends after verification).
- The diagnostic bundle now contains four entries: `report.txt`, `page-diagnostic.json`, `tinyasr.log` and `events.jsonl`. `report.txt` includes a "Structured events" section; `DiagnosticPackTest` adds event round-trip, field/order, null-events and compressibility checks (23 -> 30 assertions).

**Complete English documentation in the English UI**
- Added `PRIVACY_en.md`, `CHANGES_en.md` and `CHANGELOG_en.md` at the repository root; `build-apk.ps1` copies them to `assets/licenses/*_en.md` and `tools/check_apk.py` verifies they are packaged byte-for-byte.
- In the English UI, "Privacy policy", "Changes" and "Version information (CHANGELOG)" now open the English assets; the Chinese UI keeps the Chinese documents. GPL and upstream third-party notices remain in their original English.

**150% font and landscape**
- The English auto-detect option is shortened to `Auto-detect language` so it is not truncated at 150% font.
- The diagnostics dialog keeps its 300dp log area in portrait, shrinks it dynamically on landscape/short screens (minimum 72dp) and wraps the content in an outer `ScrollView` so both button rows remain reachable at large fonts. Emulator checks at landscape with default and 150% font, and at 150% portrait, show the main screen, menu and all diagnostics buttons complete and tappable. See `TEST-REPORT.md` for evidence.

**Validation and limitations**
- Automated checks: page patch contract (new event markers), JVM **194** assertions (`DiagnosticPackTest` 30, `LogFilterTest` 21, `UiTextTest` 33, etc.), Chinese and English page E2E, reproducible build and APK static validation.
- Simulator checks (Android 15 ATD): a real `en-ru-uk.tzf.gz` download (33,400,935 bytes, about 7 s) produced `model_download` and `model_loaded` (406 ms); startup produced `page_ready` and base-component `model_cache_hit` events; the `first_text` page hook was exercised through CDP with synthetic live-recording state (1238 ms); "Download diagnostics" produced a four-entry ZIP whose `events.jsonl` held 31 valid JSON lines. All three English document dialogs were opened in the English UI. A temporary debuggable build used for CDP was removed and the non-debug build was used for the final checks.
- Real-microphone `first_text` timing (the emulator runs with `-no-audio`), TalkBack, system notification settings and third-party share receivers remain on the physical-device checklist (`DEVICE-VALIDATION.md`, 62 items).

## 1.6.3 - 2026-12-29 | Accessibility and diagnostic enhancements

**Diagnostic log search / filtering / sharing**
- The diagnostic log dialog now has a search field supporting plain keywords (case-insensitive), `tag:engine` / `level:error` conditions, and multiple conditions with AND semantics; continuation lines of a stack trace belong to their log entry, so a matching header keeps the whole trace. The top shows "N log entries" or "M / N log entries" in real time.
- Added the pure-Java `LogFilter` (128 lines) and 21 JVM assertions in `LogFilterTest`; total JVM assertions rose from 166 to **187**.
- The log area is larger (fixed 300dp height) and actions are arranged in two rows of three: "Copy / Download diagnostics / Share diagnostics" and "Clear / About / Close". "Copy" copies the current filtered result; download and share always produce the complete bundle.
- Added a "Share diagnostics" confirmation and system share sheet: the ZIP is written to app cache `cache/diagnostics/` and shared through the extended read-only `RecordingProvider` (`/diagnostics/<file>`, `application/zip`) with a temporary URI grant; no new permission is required and the temporary cache file is removed by system cache cleanup.
- Diagnostic bundle content is unchanged from v1.6.2 (`report.txt`, `page-diagnostic.json`, `tinyasr.log`) and still excludes transcript text, recorded audio, file contents, location and contacts.

**Notification-permission status entry**
- "Recording & background settings" is now a list dialog showing the background recording policy (a check mark for the current choice), **notification permission status** ("Allowed / Not allowed" on Android 13+; "No permission needed" on Android 12 and below) and "Recording file settings...".
- Tapping the notification-permission row opens the system app notification settings when allowed, requests runtime notification permission when not yet allowed, and after permanent denial shows a "Notification permission not allowed" note with a "Notification settings" entry (on an ATD emulator without system Settings a fallback message appears; physical devices can open settings).
- No new permissions; still 7 permissions in total.

**Accessibility and large-font support**
- Bottom buttons on the main screen have a 48dp minimum height, grow with content, allow two lines and auto-size text (10-14sp); menu buttons auto-size at 9-13sp; the title is an accessibility heading; the WebView and loading progress have `contentDescription` in both Chinese and English resources.
- Diagnostic dialog buttons have a 48dp minimum, auto-size text (9-13sp, at most two lines); the search hint wraps fully at 200% font; the result count uses `ACCESSIBILITY_LIVE_REGION_POLITE` for TalkBack announcement.
- Emulator checks at default and 200% font: main-screen and dialog buttons/search text are complete without truncation; tappable controls meet the 48dp target. The full TalkBack flow still awaits a physical device.

**Automated E2E for the English page**
- `tools/e2e_web_test.py` loads `index_en.html` after the existing Chinese-page Chinese/English transcription tests: it checks the English title/buttons/auto-detect option/hooks, transcribes English TTS (97 characters, 3 sentences) with timeline, verifies the diagnostic snapshot contains counts only, simulates engine-error recovery, and re-transcribes successfully.

**Unchanged**
- WASM (still the v1.6.2 rebuild with the `overdue` cap), the model manifest and page HTML/English-page bytes are unchanged; `server` remains read-only.

**Validation and limitations**
- Final `tools/ci.ps1 -CheckRepro` passes (see `TEST-REPORT.md` section v1.6.3 and final checksums); APK size and SHA-256 are in `README.md` / `TEST-REPORT.md`.
- Emulator (Android 15 ATD, WebView 124, no system Settings or TalkBack service) verified the Chinese/English diagnostic dialogs, `tag:app` and `level:error` filtering, the system share chooser from Share diagnostics, notification-permission allowed/not-allowed states and the runtime request, and default/200% font layouts.
- Complete built-in documentation (`PRIVACY.md` / `CHANGELOG.md` / `CHANGES.md`) was still Chinese; structured JSON Lines logging and real-device TalkBack/system-settings navigation were left for later.

## 1.6.2 - 2026-12-29 | Long-recording WASM crash fix and diagnostic bundle download

**Fix: long Chinese recording crash (RuntimeError: unreachable / capacity_overflow)**
- Root cause: upstream `Session`'s uncommitted region could grow without bound on slow devices (dkaraush/tinyasr issue #72): longer decodes increased the re-decode interval `gap`, more audio accumulated while waiting, and the WASM encoder finally hit capacity overflow in `pool::zeros`. Continuous Chinese speech with few pauses and slower mobile decoding amplified the problem.
- Applied the overdue cap from upstream issue #72 to engine `src/session.rs`: when the uncommitted region reaches CAP (20 s) and another CAP/4 (5 s) of audio has arrived since the last re-decode, do not wait for `gap`; force a re-decode so `commit` catches up. Patch in `tools/patches/tinyasr-session-overdue.patch`.
- Rebuilt single-threaded WASM: `tinyasr.wasm` 888,359 bytes / `695bb665c40e18a30579fcbe01fa753fda687ef22933d332fdd4cddfb3967df5`; `tinyasr-relaxed.wasm` 884,445 bytes / `bda9254db19b906ba47c950614d88dbb570094cb3e3a6da029bf3a999e2bfc67` (previously 885,977 / 881,201 bytes). Model files, JS interfaces and output format are unchanged.

**Fix: page state after an engine error**
- On a Worker `error` message or an uncaught error: keep recognized text and finish "recognizing", stop the recording timer, release the microphone (including the native AudioRecord fallback bridge), and reset the record button and recording flag; terminate the broken Worker and rebuild a new one in the current page (reloading WASM/VAD/tinypar; models reload on demand). After recovery it shows: "Recognition engine recovered; recognized text was kept. Start recording or select a file again."
- If the error happens while recording, the current recording/transcript is handed to the native auto-save flow (when the user enabled auto-save); the page save button remains usable and recognized text is not lost to the crash.
- New page test hooks `window.__tinyasrDiagnosticSnapshot`, `window.__tinyasrGetDiagnosticEncoded` and `window.__tinyasrSimulateEngineError`.

**New: log collection and diagnostic-bundle download**
- The "Save" action in the diagnostic log dialog becomes "Download diagnostics": it generates `tinyasr-diagnostics-YYYYMMDD-HHmmss.zip` and saves it to `Download/TinyASR/` (via MediaStore on Android 10+, no storage permission; fallback to the app external/internal directory on old versions or failure).
- The bundle contains `report.txt` (app version/package, device manufacturer/model, Android version, WebView version, language, microphone permission, RAM, app state, page diagnostic JSON and full log), `page-diagnostic.json` (page readiness, engine/recovery count, recording seconds and audio samples, transcript character count, timeline segment count, latest error stack, Worker WASM memory bytes, etc.; no transcript text or audio) and `tinyasr.log` (full app log).
- On an engine error the native layer shows an "Engine error" summary with a one-tap "Download diagnostic bundle" action; the page reports it through the new JS bridge `onEngineError(message, wasRecording)`.
- Added the pure-Java `DiagnosticPack` implementation and 23 JVM assertions in `DiagnosticPackTest`; total JVM assertions rose from 143 to 166.
- Bundles and logs contain no transcript text, recorded audio, file contents, location or contacts; they contain device and usage-state information and the user confirms before saving or sharing.

**UI and documentation**
- Chinese and English copy is generated in sync; the English page (`index_en.html`) and Chinese page are generated from the same upstream page plus patches; `UiText` map grew from 482 to 497 entries (489 Chinese UI strings + 8 punctuation helpers).

**Validation and limitations**
- Final `tools/ci.ps1 -CheckRepro` passed (exit code 0): `PATCH_TEST_OK` (Chinese page 105,698 bytes / 10904376..., 50 required + 10 forbidden; English page 105,399 bytes / c007d203..., 18 markers and no CJK, 96 replacements; 497 native mappings), **166** JVM assertions (including `DiagnosticPackTest` 23 and `UiTextTest` 33), `E2E_OK` (real WASM transcription + diagnostic snapshot + simulated engine-error recovery and re-transcription), `REPRODUCIBLE_OK`, `APK_CHECK_OK` (33 entries, 7 permissions, 18 classes, packaged page/documents consistent). APK size and SHA-256 are in `README.md` and `TEST-REPORT.md`.
- Emulator (Android 15 ATD, WebView 124): Chinese/English "Download diagnostics" produced ZIPs in `Download/TinyASR/` (8-10 KiB with `report.txt`/`page-diagnostic.json`/`tinyasr.log`; unzip and log checks passed); a debug build (only `android:debuggable` added, then deleted) triggered an engine error through WebView CDP and verified automatic Worker rebuild/recovery, native Chinese/English error summaries and one-tap bundle download; the ZIP contained `lastError` and `recoveryCount=1`; the final non-debug APK was again checked for version, English/Chinese menus and diagnostic download. Because the emulator uses `-no-audio`, real long-recording stability and real microphone release/auto-save await physical devices D-E1/D-E2.
- Details are in the v1.6.2 section of `TEST-REPORT.md`; the 57-item physical-device checklist is in `DEVICE-VALIDATION.md`.
- The fix for upstream issue #72 is currently a local patch, not an upstream merged version; if upstream merges one later, the official version should replace it.
- The long-recording fix targets the root cause of unbounded growth of the uncommitted region; if a device is persistently slower than real time, audio may still backlog, but memory/decode length is bounded by CAP; extremely slow devices may still abort from memory exhaustion and should send a diagnostic bundle.

## 1.6.1 - 2026-12-29 | Automatic UI language detection (Simplified Chinese / English)

**New: automatic UI language detection (follow system)**
- On startup or UI reload the app reads the system language: Simplified Chinese systems (`zh*`) use the Chinese UI; all other system languages (such as `en-US`, `ja`, `fr`) use the **English** UI automatically.
- Native UI (menus, dialogs, toasts, notifications, download/background services, hints and status), Android string resources (`values-en/strings.xml`) and the WebView page switch together. Added `UiText` / `UiLocale` and 482 native mappings (474 Chinese UI strings + 8 punctuation helpers; generated by `tools/gen_ui_text.py` from `tools/ui_i18n_en.json` into `UiText.java`), and handled Chinese punctuation concatenation (`（`/`）`/`。`/`：` etc.) so the English UI has no stray Chinese punctuation or glued words.
- Added the English page `assets/web/index_en.html`: generated from the same upstream page and patches through 92 ordered replacements in `tools/web_i18n_en.json`; it has no remaining Chinese and keeps the same functional hooks, CSP, timeline, subtitles, recognition context, error-response bodies and download status as the Chinese page. `WebAssetServer` serves `index.html` or `index_en.html` according to UI language; the Chinese page bytes are unchanged.
- No new permissions, no new network access, and no WASM or model changes; the UI-language choice does not affect model cache, recordings, subtitles or recognition results.

**New: manual UI-language switching**
- New menu item "Language (Follow system / Simplified Chinese / English)": default "Follow system"; selecting Simplified Chinese or English stores `ui_language` in local SharedPreferences `settings` and reloads the UI and page; selecting "Follow system" restores automatic detection.
- A confirmation before switching notes that the UI reloads and unsaved transcript text is lost; switching is blocked while recording, re-transcribing or downloading models, with a message to finish first.
- The manual choice takes precedence over system language; switching keeps the model cache, settings, saved recordings, recognition context and other data.

**Fixes**
- On first install the model cache directory did not exist yet, so the `StatFs` free-space precheck was skipped; now the directory is ensured before the precheck, so the first download also checks free space.

**Tests and build**
- Added 33 JVM assertions in `UiTextTest` (system-language resolution, explicit preference override, unknown/empty fallback, key English copy, placeholders and formatting, state switching); JVM assertions rose from 110 to **143**.
- `tools/test_web_patch.py`: Chinese page contract at 40 required + 9 forbidden markers; added English page deterministic/repository-equality checks, 14 English markers, no-CJK, 92 English replacements and 482-entry native dictionary coverage (474 Chinese strings + 8 punctuation), all Chinese Java literals wrapped, and placeholder consistency; script syntax checks for both pages (6 script blocks each).
- `tools/check_apk.py`: required asset `assets/web/index_en.html`, required classes `UiText` and `UiLocale`, and verification that the packaged English page matches the repository and contains no CJK.
- Emulator (Android 15 ATD, `-no-audio`): with system `en-US` and default "Follow system", first launch automatically showed English onboarding and main UI; with system `zh-CN` and "Follow system" it showed Chinese; menu "Language" switching to English/Simplified Chinese reloaded UI and page together and logged `interface language changed to ...`. In English, sharing a 17.3 s English TTS WAV detected English (81%), downloaded and verified `en-ru-uk.tzf.gz` (33,400,935 bytes), and produced an English timeline result of 239 characters / 4 sentences (`Done (English): about 6.8x faster...`); English Downloads & cache, Recordings, Recognition context, Diagnostic log, Open-source licenses and Features & updates dialogs had no untranslated Chinese; results are in `TEST-REPORT.md`.
- Chinese UI regression: the Chinese main page after switching matches v1.6.0 Chinese page bytes; Chinese page `PATCH_TEST_OK`; model/download/transcription flows reuse prior regression results.

**Limitations**
- UI supports Simplified Chinese and English; other system languages all fall back to English, with no other UI translations.
- Complete built-in documents (`PRIVACY.md`, `CHANGELOG.md`, `CHANGES.md` and license notices) were still Chinese/upstream English; privacy summaries, menus, dialogs and feature lists in the UI were already English.
- Switching language reloads the page and loses unsaved transcript text; switching is not allowed during recording, re-transcription or downloads.
- Real-device system-language switching, vendor ROM locales, the full English UI flow and requests for English documents still needed validation (`DEVICE-VALIDATION.md` added D-I1 to D-I5).

## 1.6.0 - 2026-12-29 | Downloads and first-run experience

**New: download notifications (dataSync foreground service)**
- During model/component downloads the app starts `DownloadService` (`foregroundServiceType="dataSync"`), keeping download progress in the notification shade (file name and MiB/percentage for one file, aggregated for several), with "Pause / Resume / Cancel download" actions; tapping the notification returns to the app. The notification and foreground service end automatically on completion, failure or cancellation.
- Going to the background during downloads no longer pauses the page (the WebView keeps reading the fetch response); the foreground service keeps the process alive. Added permission **`FOREGROUND_SERVICE_DATA_SYNC`** (download notifications only); on the first download without notification permission, `POST_NOTIFICATIONS` is requested on Android 13+; if denied, downloads continue, only notifications are hidden.
- Notification actions and the in-app "Downloads & cache" use the same pause/resume/cancel implementation; no new network destination.

**New: download pause / resume**
- Each active task in the download manager has a "Pause / Resume" button; `WebAssetServer` adds the `PAUSED` state and `pauseDownload()` / `resumeDownload()` / `isPaused()` / `hasActiveDownloads()`.
- Pausing stops reading/writing while keeping the upstream connection and `.part` file; progress stays unchanged while paused; resuming continues on the same connection; cancel/disconnect still keep `.part` for resumable downloads.

**New: pre-download free-space check and readable errors**
- Before starting a network download, `StatFs` checks free space on the model-cache partition: at least "file size + 16 MiB" is required; if insufficient it returns HTTP 507, logs and shows "Not enough storage... clear some space and retry"; the page stops further invalid requests.
- Page `fetchModelFile` reads the error response body of a `.gz` request first (non-404 no longer falls back to unpackaged plain models); offline, Wi-Fi-only, cache-clearing, cancelled and general-download failures use readable copy; the download-failure hint no longer appends "check your network and retry" for storage/no-network/Wi-Fi/cancel errors.

**New: first-run failure page and three-step onboarding**
- When page startup or model download fails, the native layer shows a "First-time setup incomplete / model and component preparation failed" dialog with error details and suggested actions: **Retry** (reload page), **Network settings** (open system wireless settings), **Offline help** (first-time preparation, downloads/storage, offline use and privacy).
- Onboarding now has **3 steps**: (1) preparing models/network/storage and download management; (2) microphone permission and WebView/native capture fallback; (3) getting started, share import, privacy and background policy; supports "Next / Skip / Done" and "View feature list" after finishing; shown only while first-time preparation is incomplete.
- Identical failures within 15 seconds are deduplicated so status refreshes do not stack dialogs.

**Tests and build**
- JVM assertions remained at **110**; page contract 40 required + 9 forbidden markers, page 93,148 bytes; existing E2E assertions pass.
- Emulator (Android 15 ATD, real software download):
  - Downloading `en-ru-uk.tzf.gz` (33,400,935 bytes) showed "Downloading model" in the notification shade with progress 7% -> 94% and "Pause / Cancel download"; after pausing the text kept the progress and changed to "Resume / Cancel download"; resuming reached 100%, `model cached and verified`, and the notification/service were removed.
  - In-app download manager "Pause -> Paused 1.8/31.9 MiB (unchanged for 3 seconds) -> Resume -> 100% complete" passed.
  - Clearing app data and starting offline showed the "First-time setup incomplete" page with details "Startup failed: no network connection; cannot download model (silero_vad.onnx.gz); go online and retry..."; "Offline help" and onboarding worked (1/3 -> 2/3 -> 3/3 -> Done).
  - After restoring Wi-Fi, Retry reloaded the page, downloaded base components (`silero_vad.onnx.gz`, `tinylid.bin.gz` verified) to "Ready", and the notification/service disappeared on completion.
- Physical-device items are in `DEVICE-VALIDATION.md` (download notifications/pause/insufficient storage/first-run failure page, etc.).

**Limitations**
- Pausing keeps the upstream connection; if the network drops or the connection times out during the pause, resuming may fail and the download must be restarted (keeping `.part` allows resuming when possible).
- Foreground services are subject to system background-start limits; a force-stop/process kill interrupts downloads and requires a restart; "Retry" reloads the page (unsaved page results are lost; failures mostly happen during preparation).
- Notification actions apply to all active downloads (aggregated pause/resume/cancel), not to an individual file.
- The free-space check does not account for later changes in system reserved space; it only uses available bytes at check time. Page error details may contain technical English messages.
- Real-device notification permission flows, background downloads and insufficient storage had not yet been verified on physical devices.

## 1.5.1 - 2026-12-29 | Hotwords / context biasing

**New: recognition context (hotwords / terms)**
- Menu -> "Recognition context (hotwords / terms)": enter **keywords / names / terms** (highest priority), a **description**, **related text**, and a **bias strength 0.5-3.0** (default 1.5). Stored only in local SharedPreferences and passed only to the on-device WASM engine; never uploaded; empty content disables biasing.
- The dialog explains local processing; after saving the menu item shows "· Set"; "Clear saved" is supported; invalid strength (empty/non-numeric/out of range) shows "Enter a bias strength between 0.5 and 3.0" and keeps the dialog open.
- Limits: 2,000 characters for keywords, 10,000 each for description and related text (input field limits plus truncation/trim when reading); out-of-range strength falls back to default 1.5.
- Applied at the next recording start, on replay after automatic language switching, and on file transcription / share import / re-transcription. An in-progress session is not changed.

**Engine integration (page/Worker patches; no WASM binary changes)**
- The Worker calls `tinyasr_session_set_context` / `tinyasr_file_set_context` immediately after `newSession()` (`start`/`replay`) and `tinyasr_file_new()` (`file`); the three strings are passed as temporary UTF-8 C strings released in `finally`, empty fields pass NULL, score=0 uses engine defaults.
- Page helpers add `__tinyasrGetContext()` / `__tinyasrSetContext()` (test injection); the app reads native settings live through JS bridge `tinyasrAndroid.getRecognitionContext()` and attaches `context` to `start`/`replay`/`file` messages of `worker.postMessage`.
- After applying context the Worker returns `{type:"context", kind, titleChars, descriptionChars, captionChars, score}`; the page records `window.__tinyasrLastContext` and writes a diagnostic log line. **Logs record only field character counts and strength, never context text.**

**Tests and build**
- `tools/test_web_patch.py` required markers 35 -> 39 (added `__tinyasrGetContext`, `__tinyasrSetContext`, `tinyasr_file_set_context`, `tinyasr_session_set_context`); page 92,748 bytes.
- Chrome E2E: title 10 chars / description 8 / related text 8 / score=2.0; after Chinese and English file transcription it asserts the Worker applied `kind=file`; direct Worker `start` and `replay` messages (empty chunks + finish) assert `kind=session` application (real WASM set_context calls); after clearing, default empty context is returned. Existing timeline/auto-scroll/`last-transcription`/`error` assertions remain.
- JVM assertions remained at **110** (no new pure-JVM logic).
- Emulator (Android 15 ATD, `-no-audio`): menu/dialog, invalid strength `9.0` rejected with dialog kept, "Set" shown after saving, persistence across restart/overwrite install; sharing a real TTS WAV logged `[ctx] page read recognition context; titleChars=18, descriptionChars=19, captionChars=13, score=2.0` and `[context] engine applied; kind=file, ... score=2`; after clearing, the menu suffix disappeared.
- Physical-device items are in `DEVICE-VALIDATION.md` (4 recognition-context items). **The gain in actual recognition accuracy needs comparison on proper-name samples; only "parameters passed correctly, WASM call succeeded, results without context unchanged" has been verified.**

**Limitations**
- Context is applied when the session/file is created: edits take effect for the next recording, language-switch replay, file transcription or re-transcription, and never change an in-progress session.
- Context text limits and strength range are enforced by the app; the engine filters common words of a single BPE piece; not all proper names can be corrected.
- Recognition context is stored only in local app settings, is not exported with recordings and is not part of any network request; clearing it disables biasing.

## 1.5.0 - 2026-12-29 | Voice recording workspace

**New: transcription revisions (recording metadata schema 2)**
- Each recording keeps up to the latest **10** transcription revisions: the `revisions` array stores `id / createdAt / source / lang / transcript / segments`, and `current` points to the active revision; top-level `transcript` / `segments` always mirror the current revision, keeping old 1.4.x reading and `.txt` sharing compatible.
- Old schema 1 metadata (no `revisions`) is treated as one "transcribed at recording time" revision; adding or switching revisions migrates losslessly and writes schema 2. Recordings without transcript do not create a revision.
- Renaming updates only `name` and no longer rebuilds metadata, so revisions are not lost.

**New: re-transcribe a saved WAV (recordings library -> Re-transcribe (WAV))**
- After confirmation the WAV is copied to cache `shared_import.dat`, reusing the built-in page's `/shared/import` and the current page language/model settings for on-device recognition; on completion it is appended as a new revision (`source=retranscribe`), keeping old revisions and audio.
- Progress dialog is not cancellable; polls page result state (busy/done/error); success reports sentence and character counts. Silence/no text, decode failure, 180 s timeout and save failure show messages without modifying old revisions.
- The page's current transcript result is replaced by this re-transcription (the confirmation explains this); re-transcription is not allowed while recording; leaving the page closes the progress dialog and stops polling; going to the background does not pause the page during re-transcription.

**New: revision management**
- Recordings library adds "Revisions (N)": list shows "current" marker, time, source (at recording time / re-transcription), language, character and sentence counts; tapping another revision makes it current, updating the library, subtitle export and `.txt` sharing.
- With more than one revision, "Delete old revisions (keep current)" after confirmation keeps only the current revision as the sole one; audio is unaffected.

**New: batch and merged subtitles**
- Timeline menu adds "Export all segments' subtitles as ZIP": each non-empty segment produces `part-NN.srt` and `part-NN.vtt` plus `README.txt`, written to `Download/TinyASR/`.
- New "Export merged SRT subtitles (in segment order)": shifts each following segment to the previous segment's end + 500 ms and produces one continuously numbered SRT.
- The Timeline menu now has 6 entries; the recordings-library subtitle menu has 4 entries (new "Share subtitles..." entry).

**New: subtitle-file sharing**
- "Share subtitles..." supports sharing SRT/VTT text and `.srt`/`.vtt` files. Files are written to app cache `cache/subtitles/` and shared through the new read-only ContentProvider path `content://com.tinyasr.mobile.files/subtitles/<name>` with `EXTRA_STREAM` and a temporary read grant; MIME types `application/x-subrip` / `text/vtt`.
- `RecordingProvider` keeps the `/recordings/` path and exposes only single-level regular files in `recordings` and `subtitles`, rejecting path traversal; **no new permissions**.

**Page hooks (used by native re-transcription)**
- Maintain `window.__tinyasrLastTranscription` on file-transcription start/done/error (`state=busy|done|error`; done includes `lang / text / timeline`; error includes `error`) and expose `window.__tinyasrGetLastTranscriptionEncoded()` (`encodeURIComponent(JSON)`). `CHANGES.md` records this.

**Tests and build**
- **110** JVM assertions: `SubtitleTest` 40 (new `mergeWithOffsets` 9 checks: offset, gap=0, empty segment skip, null, single segment, merged SRT/VTT timestamps).
- Chrome E2E adds: `last-transcription` state and transcript/timeline consistency after file transcription; undecodable file reaches `state=error`.
- Build defaults to 1.5.0 / 11; generated page 90,289 bytes; `tools/ci.ps1 -CheckRepro` produced identical hashes across two builds (results in TEST-REPORT).
- Emulator verification and physical-device to-dos are in TEST-REPORT / DEVICE-VALIDATION (no physical device in the current environment; physical-device items are pending).

**Limitations**
- Re-transcription uses the current page's language/model setting and replaces the current page result; old revisions of saved recordings are unaffected.
- Merged SRT accumulates by segment order (fixed 500 ms gap) without silence-detection alignment; it affects only the page timeline, not recording files.
- Each revision holds at most 200,000 characters of text and 4,000 timeline segments; more than 10 revisions drop the oldest; re-transcription times out after 180 seconds.
- Actually available receivers for subtitle-file sharing depend on installed apps; the ZIP contains both SRT and VTT for every non-empty segment.

## 1.4.3 - 2026-12-29 | Release engineering and verification gates

**No user-visible/UI changes; code is the same as 1.4.2. Adds reproducible release gates and fixes non-reproducible builds.**

**New: one-command release gate (`tools/ci.ps1`)**
- Runs in order: web patch contract test -> JVM unit tests + model-manifest consistency -> host E2E (can `-SkipE2e`) -> APK build (can `-SkipBuild`) -> APK static validation (can `-SkipApkCheck`); `-CheckRepro` builds twice and requires identical stage artifacts and final APK hash. All passing prints `CI_OK ...`.
- Default version values are read from `build-apk.ps1` (`-VersionName/-VersionCode` override); E2E needs a models directory (`-ModelsDir`, default `..\tinyasr\models`).

**New: web patch contract test (`tools/test_web_patch.py`; `prepare_web_assets.py` supports `--src/--out`)**
- When the upstream page exists: generate twice in a temp directory to verify byte-identical output, then compare with the repository `assets/web/index.html` (stale page/changed patch fails); if the upstream directory is absent, falls back to checking the committed page.
- Asserts 30+ required markers (CSP, Chinese localization, each `__tinyasr*` helper, `onRecordingStopped`, timeline rendering and auto-scroll markers, `#out/#player/#status/#recState/#resultInfo/#charCount/#save`, hidden save button and CSS); forbids leftover upstream English placeholders and Service Worker registration; runs `node --check` on 6 script blocks when Node is available.
- Prints `PATCH_TEST_OK page_sha256=...` on success, `PATCH_TEST_FAILED (...)` on failure.

**New: APK release validation (`tools/check_apk.py`)**
- Checks package `com.tinyasr.mobile`, versionName/versionCode, targetSdk 35, **exact permission set** (any permission change must update the script and docs), `RecordingProvider` (name/authority/grantUriPermissions in the provider block, not exported), `apksigner` v2+v3 and signer certificate digest, `zipalign -c -p 4`, no model files in the ZIP, required assets, required classes in `classes.dex`, packaged pages/manifest/license documents matching the repository, and packaged CHANGELOG current-version line matching the version arguments.
- Prints `APK_CHECK_OK apk=... size=... sha256=...` on success.

**Reproducible builds (fix N-01)**
- Cause: `aapt2` asset entries already use a fixed 1980-01-01 timestamp and builds were deterministic, but `tools/package_apk.py` wrote `classes.dex` with `zipfile.write($dex)`, storing the `.dex` file's current mtime in the ZIP header, so each build had different bytes.
- Fix: write `classes.dex` with fixed timestamp 1980-01-01 and stable attributes. The current signing key is RSA/SHA-384 (PKCS#1 v1.5 deterministic), so the signed APK is reproducible too.
- Measured: two consecutive builds of the same 1.4.2 source produced identical hashes for `app-unsigned.apk`, `app-with-dex.apk`, `app-aligned.apk`, `classes.dex` and the final signed APK (`a33a99b6...`); the final v1.4.3 build was verified identical across two builds by `ci.ps1 -CheckRepro` (see TEST-REPORT). Note: switching later to ECDSA/DSA signing keys could make APK bytes vary with signing randomness.

**New: physical-device validation checklist (`DEVICE-VALIDATION.md`)**
- Covers real microphones (Chinese/English), real speech auto-save (`.json` with `transcript`/`segments`), actual MediaPlayer output and audio routing, background recording and notifications, sharing to third-party apps, Android 8-9 export fallback, HarmonyOS/ZhuoYiTong native fallback, accessibility and large fonts, etc., 30 items with a record template. No physical device in this environment; status is "pending validation".

**Archive note**
- The original delivered v1.4.2 APK (SHA-256 `108ed6b4...`) was overwritten during this round's reproducibility experiments and could not be recovered; `dist/old/TinyASR-Android-1.4.2.apk` is a reproducible rebuild from the same 1.4.2 source after the packaging timestamp fix (SHA-256 `a33a99b6...`), functionally identical to 1.4.2. Use v1.4.3.

## 1.4.2 - 2026-12-29 | Built-in recordings playback and polish

**New: built-in recordings player ("Play / timeline")**
- Plays saved WAVs directly with the system `MediaPlayer`, removing the dependency on third-party players: play/pause/replay, seek bar, elapsed/total time (`mm:ss`), button becomes "Replay" at the end.
- Recordings with `segments` show a per-sentence timeline (`00:01 - 00:03 text`): tapping a sentence seeks there and plays; during playback the current sentence is highlighted and scrolled into view.
- Old recordings without timeline data show an explanatory note and still support play/pause/seek.
- Closing the dialog releases the player; going to the background pauses; leaving the page releases it so nothing plays in the background.
- Diagnostic logs `[rec] player ...` record open (file, sentence count, real duration, `via=MediaPlayer`), play/pause position, sentence jumps (row index and milliseconds), current-sentence changes and completion.

**New: subtitle-text sharing**
- Timeline menu and recordings subtitle menu add "Share SRT subtitle text / Share VTT subtitle text": sent through the system share sheet as plain text (`EXTRA_TEXT` plus a filename subject) to the chosen app; no file and no additional permission.

**New: bottom "Timeline" button on the main screen**
- Bottom action bar becomes: **Copy transcript / Edit-paste / Timeline / Model cache**; tapping Timeline opens the "Transcription timeline" menu directly (the menu entry remains).

**Improvements**
- During playback of a transcript, the current sentence is scrolled into view in addition to being highlighted (it keeps following the current sentence after manual scrolling); verified in Chrome E2E for Chinese and English (English `scrollTop=106`, Chinese `48`, current sentence enters the 120px test viewport).
- Recordings action "Play" renamed "Play / timeline"; subtitle menu expanded to 5 entries: copy text with timestamps / export SRT / export VTT / share SRT / share VTT.
- If the built-in player fails to prepare, `MediaPlayer` resources are released, the dialog closes, and a message suggests exporting and playing with another app.

**Notes**
- Build version rises to 1.4.2 / 9; JVM assertions stay at **101** (no new pure computation) + model-manifest check; E2E adds "playback auto-scrolls the current sentence" assertions. `PRIVACY.md` and `CHANGES.md` updated.
- The emulator `-no-audio` has no real sound output: verified `MediaPlayer` real durations (22,080 ms / 26,304 ms), position advance, sentence seek (1,500 ms), pause/resume and completion; actual listening and real-device "recording -> timeline -> built-in playback" should still be confirmed on a physical device.

## 1.4.1 - 2026-12-29 | Transcript timeline and subtitle export

**New: transcript timeline (no longer plain text only)**
- Transcript results are shown by sentence/pause: each sentence shows "start -> end" time on the left (`mm:ss`, `h:mm:ss` beyond 1 hour); tapping the time button replays from the sentence start; tapping any word still plays from that word.
- Each segment has a header (segment number, start/end, sentence count); multiple recording/file segments are shown separately with dashed separators.
- Text being recognized (not yet committed) is shown as a separate "recognizing" row with a cursor animation and merges into the sentence once committed.
- During playback the current sentence is highlighted while the current word highlight is kept; adapts to dark mode and narrow screens.
- The result header adds a "Timeline - tap times to replay" hint; plain-text Copy transcript, Edit/paste and character counts keep their previous behavior.

**New: "Transcription timeline" menu (Menu -> Transcription timeline)**
- Shows total sentence and segment counts, and offers:
  - **Copy text with timestamps** (all segments; each sentence as `[mm:ss - mm:ss] text`, segments separated by blank lines);
  - **Export SRT subtitles**, **Export VTT subtitles** (current/last segment, millisecond precision, numbered cues / `WEBVTT` header respectively).
- Subtitles are written to `Download/TinyASR/` (via MediaStore on Android 10+, no new permission; Android 8-9 falls back to the app-specific external directory); VTT escapes `& < >`.
- With no transcript, asks the user to record or import audio first.

**New: recordings-library subtitles**
- Saving a recording writes its timeline (`segments`: `startMs/endMs/text`) into the same `.json`; the recordings list shows "with transcript/timeline".
- Each recording gains "Export subtitles (SRT / VTT)": copy timestamped text or export to `Download/TinyASR/<recording display name>.srt|.vtt`, aligned with the saved WAV.
- Renaming keeps `segments`; recordings saved by old versions (1.4.0 and earlier) have no timeline data and do not show this action.
- Deleting a recording still deletes its `.json`; exported subtitle copies must be deleted by the user.

**New: automated tests and E2E**
- `SubtitleTest` (31 assertions): `mm:ss`/`h:mm:ss`, SRT/VTT millisecond timestamps, minimum cue duration, clamping negative values to zero, timestamped-text format, SRT numbering/empty cue skipping/multiline/no escaping, VTT header/escaping/empty input, etc.
- JVM assertions total **101** (resampling 9 + resume 23 + quota 8 + recording naming 30 + subtitle formatting 31) + `MANIFEST_CHECK_OK`.
- Host Playwright E2E adds timeline assertions: English 3 sentences, Chinese 2 sentences; time label format, sentence text belonging to the transcript, tapping a time label seeks and highlights the current sentence, the "recognizing" row, and the recording-timeline helper; `E2E_OK`.

**Notes**
- Build version rises to 1.4.1 / 8; `PRIVACY.md` and `CHANGES.md` updated.
- Emulator has silent capture: the full "record -> transcript with timeline -> auto-saved segments" chain has not been verified on a physical device (page timeline and device-side subtitle export were verified separately; see TEST-REPORT).

## 1.4.0 - 2026-12-29 | Recording file management

**New: save recording as WAV (Menu -> Recordings / "Recording & background settings -> Recording file settings")**
- After stopping, tap "Save this recording": reuses the page's WAV encoder; native pulls base64 chunks of 512 KiB and validates the byte count; writes to private `files/recordings/` (mono 16 kHz, 16-bit PCM, about 32 KB/s).
- Filename `rec-yyyyMMdd-HHmmss-<language>-<duration>s.wav` (language omitted if unknown); same-named `.json` records display name, language, duration, save time and transcript text (if any); name collisions append a sequence number.
- **Auto-save is off by default** (recordings remain in memory for recognition/playback and are discarded on exit); enable "Auto-save after recording" in "Recording file settings" to save after every stop.

**New: recordings library**
- "Menu -> Recordings" lists all saved recordings: name, duration, size, language, whether they contain transcript; shows count, storage used and an empty-library message.
- Per-item actions: play, share recording (WAV), share transcript text (`.txt`, prompts when no transcript), export to "Music/TinyASR", rename, delete.
- Cleanup: keep only the latest 10 / 50 / 200, or delete all; also a "Keep count" setting (10 / 50 / 100 (default) / 300 / unlimited); after saving a new recording the oldest excess recordings are removed automatically.
- Sharing is served by the built-in read-only `RecordingProvider` (`content://com.tinyasr.mobile.files/recordings/<file>`, `exported=false`, exposing only regular files under `files/recordings`, rejecting path traversal) and grants temporary read permission only to the receiving app the user picks; no AndroidX.
- Export: Android 10+ writes to public `Music/TinyASR/` through MediaStore with **no new storage permission**; Android 8-9 falls back to app-specific external `Android/data/com.tinyasr.mobile/files/Music/TinyASR/` when public Music is not writable.
- Deleting a recording also deletes its `.json` and generated share `.txt`; previously exported copies are not deleted.

**New: automated tests**
- `RecordingNamingTest` (30 assertions): filename construction (with/without language, duration), language and display-name sanitization, duration formatting/parsing, `rec-*.wav` matching, size formatting.
- Total **70 assertions** (resampling 9 + resume 23 + cache eviction 8 + recording naming 30) + model-manifest consistency check; `powershell -File tools/run-java-tests.ps1` -> `JAVA_TESTS_OK`.

**Fixes and improvements**
- "Recording file settings" is now a custom button list (previously `setMessage` and `setItems` were used together; Android showed only the message and the four options were invisible); after choosing a keep count it returns to settings and updates the value.
- Delete logging records actual bytes freed (WAV + JSON + generated `.txt`); share intents add `ClipData` so the share sheet can show a file preview.
- Build defaults to 1.4.0 / versionCode 7; packaged `CHANGELOG` updated in sync.

## 1.3.0 - 2026-12-29 | Download control and automated tests

**New: download and cache management (Menu -> Downloads & cache / bottom "Model cache")**
- Live view of each model's download state (percentage, downloaded/total, source host, failure reason), refreshed only when the list changes to avoid flicker.
- **Cancel** active downloads; after cancellation `.part` is kept for automatic **resumable downloads** next time (`Range` + `If-Range`, ETag stored in `.part.etag`; if the server does not support it or content changes, download restarts from scratch).
- **Delete per item** cached models (also clearing `.verified` / `.part` / etag) and show the freed space.
- **Cache quota**: choices 60 / 150 / 300 / 600 / 1200 MiB or unlimited (default 300 MiB); when exceeded, least-recently-used language packs are evicted, **base components (VAD / language detection / segmentation model, about 6.2 MiB total) are never evicted**, and active downloads are not evicted either.
- **Wi-Fi-only downloads** switch: when enabled, model downloads pause on mobile data with a message and resume automatically on Wi-Fi.

**New: first-run onboarding**
- First launch shows three steps (prepare models / allow microphone / start using), with a direct link to the feature list; shown once and available anytime under "Features & updates".

**Improvements**
- Download retry: exponential backoff for 429 (mirror rate limiting) / 408 / 5xx (up to 3 tries per source), then switch to the next official source; each backoff is logged.
- Resume/retry decisions extracted into `ResumePlanner` and eviction into `QuotaPlanner`, both with pure-JVM unit tests.
- Settings centralized in `AppSettings` (background recording policy, Wi-Fi-only, cache quota, onboarding flag).

**New: automated tests (no Gradle / device needed)**
- `tools/run-java-tests.ps1`: one command for three checks:
  - `PcmResamplerTest` (9): 16 kHz passthrough, 48k/44.1k/32k resampled lengths, DC amplitude, streaming matches whole-block, silence stays silent, no NaN/Inf.
  - `ResumePlannerTest` (23): 200/206/416/429/4xx branches, missing ETag, length mismatch, full `.part` reuse.
  - `QuotaPlannerTest` (8): quota 0 / not exceeded, LRU order, protected required components and active downloads, stop when enough.
  - `tools/check_manifest.py`: one-to-one match between `model-manifest.json` and `AllowedModels.FILES`, valid sizes and SHA-256, revision matches `WebAssetServer.HF_REVISION`.
- Total 40 assertions, all passing (`JAVA_TESTS_OK`).

**Compatibility**
- Same signing certificate as 1.1.x/1.2.x; overwrite installs keep model cache and settings.
- Models remain unbundled and there is no storage permission; defaults remain Wi-Fi-only off + cache quota 300 MiB + stop recording in background.

## 1.2.1 - 2026-12-29 | Background recording policy and feature information

**New: background recording policy (optional)**
- The top "Menu -> Recording settings" adds a **When going to background** choice:
  - **Stop recording (default)**: going to background/locking the screen immediately stops capture and releases the microphone, keeping already transcribed text; returning and tapping "Start recording" continues appending.
  - **Keep recording (foreground service)**: continues recording and transcription in the background with an ongoing notification (including a "Stop recording" button); Android 14+ uses a `microphone`-type foreground service, adding `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_MICROPHONE` and `POST_NOTIFICATIONS` permissions.
- Both modes keep automatic protection: incoming calls/alarms/other apps taking audio focus, headphone unplug and manual stop immediately terminate recording and release the microphone.
- Selecting "Keep recording" requests notification permission; if not granted, notes "recording will still continue, but the notification shade has no stop button".

**New: in-app "Features & updates" information**
- Top button "Diagnostics" becomes **"Menu"**, centralizing: Features & updates / Diagnostic log / Recording settings / Model cache / Open-source licenses & notices / Privacy policy.
- "Features & updates" has three offline entries:
  - **Version information**: reads the bundled `CHANGELOG.md` (this file), showing the current version and new/fixed content for all historical versions.
  - **Feature list**: voice transcription, using results, experience and privacy, models and diagnostics, beginning with the current version.
  - **Background recording notes**: explains the two policies, automatic stop conditions and why background recording needs a foreground service, and shows the current setting.

**Improvements**
- The menu title shows the current version (e.g. "Menu - 1.2.1 (5)") for easy checking.
- Background recording policy persists in SharedPreferences across restarts; switching writes a diagnostic log (`[app] background recording policy = ...`).
- In "Keep recording" mode the WebView is no longer paused, so JS keeps receiving audio chunks and updating the transcript; other modes keep the previous pause/resume logic.

**Compatibility**
- Same signing certificate as 1.1.x/1.2.0; overwrite installs keep downloaded models and settings.
- Models remain unbundled; no new storage permission; default remains "Stop recording", matching 1.2.0 behavior.
- Some customized systems (e.g. HarmonyOS/ZhuoYiTong) may restrict background microphones or foreground services; failures are written to the diagnostic log with a message, and the user can switch back to "Stop recording".

## 1.2.0 - 2026-12-29 | Experience improvements

**New**
- **Share audio/video from other apps for direct transcription**: "Share to TinyASR" in file managers, WeChat and other apps imports and starts recognition automatically (`ACTION_SEND`, supporting `EXTRA_STREAM` / `clipData` / `data` URI sources, single file up to 300 MiB).
- **Recording status strip**: while recording, shows a red pulsing dot, recording timer (`Recording mm:ss`) and live input level bar; shows "Not recording" otherwise.
- **Result character count**: above the transcript, "Transcript / N characters", updated live.
- **Dark mode**: new `values-night` theme; UI and page switch with system dark/light mode; status/navigation bar icon colors adapt.
- **Audio focus and headphone-unplug protection**: requests `AUDIOFOCUS_GAIN_TRANSIENT_EXCLUSIVE` before recording; interruptions (calls/alarms/other playback) stop recording automatically; listens to `ACTION_AUDIO_BECOMING_NOISY` and stops with a message when headphones are unplugged.
- **Microphone-permission guidance**: after denial, shows an explanation dialog ("Request again / Open settings / Cancel"), distinguishes "can ask again" from "permanently denied", and the latter links directly to system settings.
- **Privacy confirmation before saving diagnostic logs**: before saving, lists what device information the log contains and what it excludes (no transcript text/audio).

**Improvements / fixes**
- Page layout switches to a grid: the record button spans the full row (at least 56dp tall, rounded, shadowed), language picker spans the row, import and clear sit side by side; fixes cramped wrapping on small screens.
- About page adds a status row: microphone permission, current theme (dark/light), model cache usage.
- File-picker fallback: when the system has no DocumentsUI, falls back to `ACTION_GET_CONTENT`; if still unavailable, suggests "Share to TinyASR" instead.
- Shared-file read failures (sender did not grant the URI permission) show an actionable message rather than only an exception text.
- Suppresses duplicate permission requests caused by two page retries, avoiding stacked system and custom permission dialogs.
- Text colors in About/licenses/log dialogs use theme colors and are readable in dark mode.

**Compatibility**
- Same signing certificate as 1.1.x; overwrite installs keep the downloaded model cache.
- Still bundles no models; permissions remain network-related + microphone only.
- System requirements unchanged: Android 8.0+ (minSdk 26), targetSdk 35.

## 1.1.1 - 2026-12-29 | Security and compliance hotfix

**New**
- **Version information**: in-app "Diagnostics -> About -> Version information" shows the current version and this changelog; About also displays version, license and source notes.
- **About / open-source licenses and notices**: GPL-3.0 license, third-party notices, upstream Web-page modification notes and privacy policy are viewable in-app.
- **Model integrity verification**: when downloading, verify size and SHA-256 against the built-in manifest, and write the cache atomically only after verification; the upstream Hugging Face repository is pinned to revision `fd84d0d9d53869464859e521b7e783ddae89f056`.
- **Asynchronous diagnostic logging**: log writes use a single writer thread with a bounded queue, and page logs are rate-limited; viewing/copying/saving logs runs on background threads to avoid jank; crash stacks are written synchronously.

**Improvements / fixes**
- Going to background/locking the screen (`onPause`/`onStop`) stops recording automatically and releases the native `AudioRecord`, avoiding background microphone use; the screen stays on while recording.
- Native recording uses non-blocking reads and releases `AudioRecord` only after the capture thread confirms exit, fixing a potential release race.
- Model downloads are single-flight per file (concurrent requests wait and share); cancellation supported; clearing cache cancels and waits for in-flight downloads first, avoiding "clear then refill"; leftover `.part` files are cleaned at startup.
- WebView hardening: content security policy (CSP), block page loads from external hosts, explicitly disable file-URL cross-origin access / form saving / geolocation, remove unused JS bridge methods, and check the trusted page on bridge calls.
- Dialog/edge fixes: remove duplicate native and web titles; model dropdown and download status use Chinese model names; "Clear" and other labels localized; the top-right "Diagnostics" button raised to 48dp touch height; copying transcript text marks it as sensitive clipboard content on Android 13+.
- Version numbers read uniformly from the installed package (no longer hard-coded); build script defaults updated to 1.1.1 / 3.
- The repository no longer stores signing keys or passwords; they are injected via environment variables at build time. Microsoft TTS synthesized test audio was removed; E2E audio is generated at runtime.

**Compatibility**
- Same signing certificate as 1.1.0; overwrite installs keep the downloaded model cache.
- Still bundles no models; base components (6.23 MiB) download automatically on first launch and language packs download on demand.
- System requirements unchanged: Android 8.0+ (minSdk 26), targetSdk 35; system WebView must support WASM SIMD and `DecompressionStream`.

## 1.1.0 - 2026-12-29 | HarmonyOS microphone fix and diagnostic logs

- Fixed recording error `Microphone: Could not start audio source` on HarmonyOS / ZhuoYiTong: WebView `getUserMedia` first retries raw parameters and default parameters; if still failing, capture automatically falls back to native `AudioRecord` feeding the same recognition engine; includes silent-input fallback and stop/release handling.
- Added diagnostic logs recording device/system properties, WebView version and UA, permissions, each microphone attempt, native recording init/chunk/stop, download sources/progress/results, page state and JS errors; supports viewing, copying, saving to "Download/TinyASR" and clearing.
- Fixed untranslated "Clear" (now localized), localized the silent-microphone hint, folded download progress log lines, and fixed JS compatibility in the native silent path.

## 1.0.0 - 2026-12-28 | First release

- Android wrapper around the official TinyASR WebAssembly demo page: offline speech transcription, automatic language detection, 38 language packs downloaded and cached on demand (no models in the APK), copy transcript, edit/paste text, model cache management.
- Requests only Internet / network-state / microphone permissions; HTTPS downloads, private app storage; GPL-3.0-or-later open-source license.

## Appendix: where to find feature and version information

- In app: top **Menu** -> **Features & updates**:
  - Version information (this file)
  - Feature list (what this app can do)
  - Background recording notes (stop or continue when going to background)
- In app: **Menu** -> Diagnostic log / Recording settings / Model cache / Open-source licenses & notices / Privacy policy
- Version number and APK checksum: see `README.md`.
