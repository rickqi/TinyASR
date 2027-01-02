# Changelog

Current version: **1.8.34** (versionCode 58)

## 1.8.34 - 2027-01-02 | Engine-aware read-aloud labels: English TTS stays English, both show experimental + model short name (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Compared with 1.8.33, this version changes only the experimental read-aloud UI wording, stale-status clearing, accessibility names and associated tests/documentation. The recognition engine, WASM, ASR model manifest, TTS models/weights, seven permissions, Java, `UiText` (700 entries) and `web_i18n` (103 entries) are unchanged.

- **Two-line pill, language follows the engine**: The `read-aloud.js` button's main label is `Read aloud` in the English UI and its localized Chinese equivalent in the Chinese UI (`Stop` while playing, localized as well), and its second line is `experimental · lvdou` or `experimental · Kanti Tiny` (the word "experimental" is localized in the Chinese UI, while the model short name is unchanged). Kanti Tiny is an English voice engine, so its button, loading/synthesis/playing/done/stopped/error messages, tooltip and accessible name stay English even in the Chinese UI; lvdou follows the page language. Full model and license details remain in the tooltip and `aria-label`.
- **State and API**: Changing the transcript text or engine clears the previous engine's completion/error message, so a Chinese lvdou completion note can no longer sit next to an English Kanti button. `window.__tinyasrTTS.state()` keeps `engine`, `buttonLabel` and other existing fields and adds `model`, `experimental: true` and `buttonSublabel`. Routing is unchanged: Chinese (including mixed text) goes to lvdou; pure English with transcript language en/unset goes to Kanti; other languages stay hidden.
- **Tests and verification**: `tools/test_web_patch.py` updates the `read-aloud.js` hash (`48851a6b…`) and adds static label contracts; `tools/android_tts_offline_check.py` verifies the main/secondary labels per engine and page language. New `tools/web_tts_label_check.py` runs Chrome with CSP intact and non-local requests blocked, covering zh/en pages × zh/en transcripts, playback/completion/stop, hidden French and a 412px layout (`BROWSER_TTS_LABELS_OK`; all requests local). On the Android 15 emulator in airplane mode, `ANDROID_TTS_OFFLINE_OK` covers both 24 kHz engines, playback/stop and 10 local resources; `PATCH_TEST_OK`, Node probes and `APK_CHECK_OK` pass. The full `ci.ps1`, WSL Piper E2E, 200% font check and 74-item physical-device checklist were not rerun.
- **Documentation and screenshots**: The 27 Android screenshots were still captured on 1.8.33 (02/08/25/26 show the old read-aloud labels); no Android screenshots were recaptured for this release. The 412px browser verification screenshots for the new labels are emitted by `tools/web_tts_label_check.py`; full records are in `TEST-REPORT.md`.

## 1.8.33 - 2027-01-02 | Visual consistency upgrade: unified dialogs, refined diagnostic console and lightweight status chip (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Compared with 1.8.32, this version changes only the visual layer and design tokens: a shared rounded card, title and action-pill shell for common native dialogs (with a dark-theme outline surface); a refined full-screen diagnostic console; and a compact idle status chip. The recognition engine, WASM, ASR model manifest, offline read-aloud assets and the seven permissions are unchanged; no glass, blur or heavy motion was added. `UiText` and `tools/ui_i18n_en.json` remain at 700 entries, and `tools/web_i18n_en.json` remains at 103 entries.

**Unified dialog visual layer**
- Added `MainActivity.styleAppDialog()`, `styleDialogActionButtons()` and `applyCardDialogWidth()`: native dialogs now use the `bg_dialog` surface (28dp large corners, no outline in light mode and a 1dp `line` outline in dark mode), a maximum window width of 94% capped at 560dp, a 19sp `sans-serif-medium` title, and 18dp `surface_soft` / `accent` pill action buttons (at least 48dp, 4dp gaps, with the positive action emphasized) under a unified 46% scrim. Priority coverage: **Text tools, Recording & background settings, Downloads & cache, Appearance / Language and their switch-confirmation dialogs**, also applied to the cache-limit chooser and recording-file settings.
- Custom text-tools and download-manager content fits the new card padding. `dialogButton()` horizontal padding increases from 2dp to 12dp to stop list-button labels from touching the pill edge. The download and cache list uses `MaxHeightScrollView`: it wraps short content and caps tall content at 360dp or 46% of screen height. Active download rows put the progress text on top and the Pause/Cancel buttons side by side below it, so a long mirror host name and progress no longer squeeze into a narrow column. The recording settings list gets 24dp side padding to align with its title.
- New resources: `drawable/bg_dialog.xml`, `drawable-night/bg_dialog.xml`, `bg_dialog_input.xml`, `bg_action_bar.xml`, `bg_dock_button.xml`, `bg_icon_button.xml` and `ic_dialog_close.xml`. No new permissions, dependencies or Java classes.

**Diagnostic console refinement**
- The title row is now a custom bar that keeps the `android:id/alertTitle` node and original title text, and adds a 48dp icon-only close button (`ImageButton`, content description "Close", localized in Chinese) on the right. The bottom Close action and all existing node semantics remain.
- The search field becomes a filled rounded input (`bg_dialog_input`); severity filters become compact pill chips (48dp touch height, 12sp cap, accent selected state). The log panel keeps its monospace type, severity colours and rounded inset surface, with slightly more line spacing.
- The six diagnostic actions now sit inside a 28dp rounded `bg_action_bar` as two rows of three white pill buttons. `fitLogConsoleViewport()` redistributes the log viewport from the window height so the console fills the screen and the action bar sits near the bottom. Refresh, Previous/Next page, search, paging, filtering, export/share, clear and about functions are unchanged.

**Design tokens and details**
- Native `dimens.xml` adds three radius tiers (`radius_small=14dp`, `radius_medium=18dp`, `radius_large=28dp`), and `radius_button/radius_pill/radius_dock` reference the matching tiers; menu icons, the log panel, menu dialog, bottom sheets and the dock now share that scale.
- Page CSS adds `--radius-sm: 12px`, `--radius-md: 18px`, `--radius-lg: 28px` and `--radius-pill` for result/record cards, inputs, dropdowns and timeline blocks; `--shadow-soft`, `--shadow-accent` and `--shadow-live` join the existing `--shadow-card` to replace hard-coded shadows. Both light and dark modes keep the three surface levels: `bg` (canvas) < `surface` (cards/dialogs) < `surface-soft` (insets/chips).
- The idle status strip at the top becomes a compact pill (`#tinyasrTopRow #status`: 12sp, content width, leading status dot, maximum width 100%); long status text can still wrap. The page generator `tools/prepare_web_assets.py` is now 2,038 lines. Regenerated pages: `index.html` 144,933 bytes / SHA-256 `ff376f7fd7fb240e09b16ee4115d01814bcd671d975998201a1818c60f5aefc3`; `index_en.html` 144,628 bytes / SHA-256 `1c0b9c3bd1b70f558f108bfb4e5d21bf81369611cafe4c0c8d6774edbf25e6a8`; the English page still contains no CJK characters.
- Documentation and screenshots: add `27-recording-active-zh.png` (real microphone permission and timer; the emulator has no audio input, so the meter stays at its minimum value). `docs/screenshots/` now holds 27 images, with README and `docs/DEVELOPMENT.md` section 9 synchronised. Java remains **29 classes / 12,247 lines** (`MainActivity.java` 5,641 lines); `UiText` remains at 700 entries. Historical version data is not rewritten before new complete test records exist.

## 1.8.32 - 2027-01-02 | Experimental offline English read-aloud with Kanti Tiny 1.0.4 (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Compared with 1.8.31, this version adds **experimental offline English read-aloud**: alongside Chinese lvdou-tts it bundles Kanti Tiny 1.0.4 (Apache-2.0); when the transcript is plain English (or its language is en/undetermined with no Chinese), the result area shows "Read aloud (beta)" (localized in the Chinese UI), tapping it synthesizes the English transcript to 24 kHz PCM and plays it locally through WebAudio, and tapping again stops it; transcripts containing Chinese still use lvdou-tts, and other languages do not show the button. Everything is offline, adds no permissions and stores no audio. Upstream recognition, WASM, the ASR model manifest and the seven permissions are unchanged. Java remains 29 classes / 12,051 lines (`MainActivity.java` 5,445 lines; `WebAssetServer.java` adds four Kanti allow-list paths without extra lines); `UiText`/`tools/ui_i18n_en.json` remain 700 entries and `tools/web_i18n_en.json` 103 entries; pages are now 144,220 / 143,915 bytes (SHA-256 `b4f2c9298934bd9ec6914988aef66b0d197a4f7194eb1d2b524a950e6c0deafa` / `4870a05765b4b2be99e374a8448c41154c2437c17ac7c5e95b03f90ba444122b`); `tools/android_tts_offline_check.py` grows to 319 lines, `tools/test_web_patch.py` to 568 lines, and the new `tools/kanti_node_probe.js` has 128 lines; SPDX headers still cover **79** project source files. No 1.8.32 source zip or release manifest was generated; the official release remains 1.7.0.

**Experimental offline English read-aloud (Kanti Tiny 1.0.4)**
- New official Kanti Tiny 1.0.4 offline English TTS runtime assets under `app/src/main/assets/web/tts/kanti/`: `index.js` 1,906 bytes, `core.js` 3,939 bytes and `voice.js` 559,591 bytes, taken byte-for-byte unmodified from npm `kanti-tts@1.0.4` (GitHub `kantiai/kanti-tts` commit `70a6d6342f0a8f19655e18e04bbc768c529ebca4`). `voice.js` embeds the official worker plus scalar/SIMD/relaxed-SIMD WASM/weight payloads, and the official module selects the fastest available tier at startup; the official description is English, one female voice, about 556,153 parameters, 24 kHz. New project adapter `kanti-client.js` (2,905 bytes / 101 lines, GPL-3.0-or-later) dynamically imports `./kanti/index.js` and exposes `window.KantiTTS` (`hasEnglish`/`load`/`synthesize`/`synthesizeLine`), only calling the official `say()`; Kanti runtime assets total **568,341 bytes**. The official code, weights and docs are Apache-2.0; three files are added to the APK: `kanti-LICENSE.txt` 11,358 bytes, `kanti-NOTICE.txt` 661 bytes and `kanti-CMUDICT-LICENSE.txt` 1,982 bytes (14,001 bytes total). The pronunciation dictionary comes from the CMU Pronouncing Dictionary; the voice was trained on speech generated by Ming-3.0-tts-0.5B (MIT), with Kokoro 82M (Apache-2.0) used to time training clips (neither is bundled); the SIMD kernels are adapted from Warp (Apache-2.0); see `THIRD_PARTY_NOTICES.md` section 5 and `assets/licenses/kanti-*`. Unlike the non-commercial lvdou-tts weights, Kanti Tiny is Apache-2.0.
- `read-aloud.js` is updated (458 lines, GPL-3.0-or-later): Chinese text -> lvdou; otherwise Latin text with an empty, `en` or `en-*` language hint -> Kanti; other languages hide/disable the button. The language hint first uses `window.__tinyasrLastTranscription.lang` only when its text equals the current text (file transcription), then the page globals `theLang()`/`lastLang()`; English is split with `Intl.Segmenter('en', sentence)` (regular-expression fallback), synthesized sentence by sentence and played/stopped through WebAudio. The existing `hasChinese`/`state`/`synthesize`/`play`/`stop`/`refresh` API is kept; `state()` adds `engine`, and `hasEnglish`/`engineFor` are new; the statistics returned by `synthesize(text)` include `engine:"lvdou"` or the Kanti statistics. The Chinese UI button remains the localized "Read aloud (beta)" and the English UI uses "Read aloud (beta)"; tooltips/status explain both languages, engines and licenses. Mixed text containing Chinese is still handled wholly by lvdou without forced English splitting; no network, permissions or audio storage are added. The official Kanti worker is still created from a Blob URL (the existing CSP already allows `worker-src 'self' blob:` and `script-src ... blob:`); tapping stop immediately silences/ends playback and discards stale results, but the current sentence already synthesizing inside the official worker may finish before the worker exits (the official stop mechanism is unmodified).
- Page generation and allow-list: `tools/prepare_web_assets.py` adds `<script src="tts/kanti-client.js"></script>` between the helper's existing `<script src="tts/engine.js"></script>` and `<script src="tts/read-aloud.js"></script>`; there are still 71 patch hooks and upstream recognition logic is unchanged. Regenerated `index.html` is 144,220 bytes (SHA-256 `b4f2c9298934bd9ec6914988aef66b0d197a4f7194eb1d2b524a950e6c0deafa`) and `index_en.html` 143,915 bytes (SHA-256 `4870a05765b4b2be99e374a8448c41154c2437c17ac7c5e95b03f90ba444122b`); the English page still has no CJK. The `WebAssetServer` `/web/` allow-list adds `tts/kanti-client.js`, `tts/kanti/index.js`, `tts/kanti/core.js` and `tts/kanti/voice.js` (TTS paths grow from 6 to 10), `.js` is still served as `application/javascript; charset=utf-8`, and the CSP adds no origins or permissions (blob: workers, blob: scripts and `wasm-unsafe-eval` were already allowed).
- Contracts, offline checks and verification: the new `tools/kanti_node_probe.js` (128 lines) reads only the bundled `voice.js` and runs the official worker source through `node:worker_threads`; offline synthesis of "Hello, this is an offline English speech test. Today the weather is very good." gives **116,736 samples / 4.864 s / RMS 0.1126 / peak 0.6039 / active ratio 0.710** and two runs are sample-identical (PCM hash `e2d727c9`); the Chinese probe is unchanged (75,264 samples / 3.136 s / hash `343a802f`). `tools/test_web_patch.py` verifies the SHA-256 of Kanti files and the three license files, official/project JS syntax and Node probe fields; `tools/check_apk.py` requires the packaged Kanti assets and licenses to match byte-for-byte; the local server in `tools/e2e_web_test.py` allows the Kanti paths. `tools/android_tts_offline_check.py` (319 lines) now verifies `hasChinese`/`hasEnglish`, Chinese -> lvdou, English -> kanti and French hidden; with all 10 TTS resources served from the local `https://appassets.androidplatform.net/web/tts/` it synthesizes, plays and stops Chinese and English separately, then restores the network. The local-only Chrome probe that does not bypass the page CSP (`BROWSER_TTS_EN_OK`) measured English synthesis 121,344 samples / 5.056 s / RMS 0.1159 / peak 0.6005 with 5.478 s playback (5.810 s on the English page), and Chinese synthesis 186,336 samples / 7.764 s with 7.908 s playback; both pages showed the correct button/hide behavior, with no external requests or page errors. The Android 15 emulator in airplane mode (`ANDROID_TTS_OFFLINE_OK`) measured Chinese 186,336 samples / 7.764 s and English **116,736 samples / 4.864 s**; both played and stopped, French was hidden, every resource came from the same local origin, and no permission was added. Host gates: JVM 375, release tools 52, model fixtures 17, Lint tests 35, Lint 0 errors/0 warnings, SPDX 79 files, SAST 76 files with 0 ERROR/2 existing retained WARNINGs (`MainActivity.java:697/729`) and Windows SAPI E2E `E2E_OK` all passed; WSL Piper E2E was not rerun this round. A real English `ACTION_SEND` import (`Microsoft Zira Desktop.wav`) transcribed on the 1.8.32 emulator as "Hello! This is a test of offline speech recognition. The quick brown fox jumps over the lazy dog." (97 characters / 3 sentences); the page showed "Read aloud (beta)" and played offline through Kanti. Final 1.8.32 debug APK size/SHA-256, smoke, upgrade and screenshot records are in README and TEST-REPORT.
- Limits: English read-aloud is available only while the page is open and the transcript is English (language en/undetermined); mixed text containing Chinese still uses lvdou, and other languages hide the button. Kanti Tiny is English-only with a single female voice; the official project warns that rare words and rare names may be misread (not independently measured here), and no other languages or voices exist yet. Stop immediately ends playback and discards stale results, but the official worker cannot abort the current sentence synthesis (it exits after finishing); the official worker was not modified. Human listening, Bluetooth/headphone routing, lock-screen/background reading, very long continuous reading/memory and system-TTS fallback were not verified; playback depends on WebView WebAudio and the device audio output. No permissions, network access or audio storage were added; this version does not change `UiText` (700 entries) or `tools/web_i18n_en.json` (103 entries). The APK contains experimental tiny TTS weights (lvdou and Kanti Tiny); ASR models are still not bundled. Final 1.8.32 APK details are recorded in `dist/`, README and TEST-REPORT; historical records through 1.8.31 are retained.

## 1.8.31 - 2027-01-02 | Experimental offline Chinese read-aloud with minimal lvdou-tts (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Compared with 1.8.30, this version adds **experimental offline Chinese read-aloud**: when the transcript contains Chinese, the result area shows a "Read aloud (beta)" button; tapping it synthesizes the Chinese transcript to 24 kHz PCM with the minimal lvdou-tts engine bundled in the APK and plays it locally through WebAudio, and tapping again stops it. Everything is offline, adds no permissions and stores no audio. The English UI uses "Read aloud (beta)"; the button is hidden for ASCII-only or empty transcripts. Upstream recognition, WASM, the ASR model manifest and the seven permissions are unchanged. Java is now 29 classes / 12,051 lines (`MainActivity.java` 5,445 lines; `WebAssetServer.java` gains the TTS route allow-list and JS MIME, +3 lines); `UiText`/`tools/ui_i18n_en.json` remain 700 entries and `tools/web_i18n_en.json` 103 entries; pages are now 144,176 / 143,871 bytes (SHA-256 `86b269b6546ae5f64a2ed33fc7a5d56fa3f949bf57cc8195b7d5a350058bf568` / `726c0df803dcfcc26c500cc1ca68f8ee314926db602b5bfebbc2c50185fd625f`); `tools/android_font_scale_check.py` is 2347 lines, `tools/android_smoke.py` 1235 lines, and the new `tools/android_tts_offline_check.py` 275 lines; SPDX headers cover **79** project source files. No 1.8.31 source zip or release manifest was generated; the official release remains 1.7.0.

**Experimental offline Chinese read-aloud (minimal lvdou-tts)**
- New `app/src/main/assets/web/tts/engine.js` (192 lines, MIT, adapted from `web/js/engine.js` of `di404/lvdou-tts` commit `2f427a5`): a minimal offline path only — Chinese-to-toned-pinyin G2P from `tts/g2p.wasm` + `tts/g2p-dict.zg2u`, then non-autoregressive acoustic model plus DSP vocoder from `tts/lvdou.wasm` + `tts/lvdou.lvd` producing 24 kHz mono PCM (harmonic + noise, overlap-add, 0.18 s pause between sentences). The browser reads local assets by same-origin relative fetch by default; `configure({reader})` lets the Node probe read files from disk. No network code is added.
- New `app/src/main/assets/web/tts/read-aloud.js` (366 lines, GPL-3.0-or-later): inserts the "Read aloud (beta)" button (`#transcriptRead`) and `#ttsStatus` status line into `#resultInfo`, visible only when the transcript contains Chinese; synthesizes sentence by sentence and plays via WebAudio `AudioContext`; shows "Stop" and sentence progress while reading; tapping again stops immediately; transcript changes, hidden page or clear also stop it; the audio context is suspended after completion/stop and resumed on the next tap; transcript text is never written to logs. `window.__tinyasrTTS` exposes state, synthesis stats and play/stop hooks for automation.
- Four offline assets are bundled under `app/src/main/assets/web/tts/`: `lvdou.wasm` 16,114 bytes, `lvdou.lvd` 89,163 bytes, `g2p.wasm` 18,225 bytes and `g2p-dict.zg2u` 50,204 bytes, **173,706 bytes** total. The G2P may misread polyphonic words or proper nouns and may skip unknown characters; voice quality/naturalness is experimental and no listening test on a physical device was performed. The experimental TTS model weights and G2P assets are licensed for non-commercial use only (trained/built from DataBaker BZNSYP); see new `THIRD_PARTY_NOTICES.md` section 4, `assets/licenses/lvdou-MIT-LICENSE.txt`, `lvdou-MODEL-LICENSE.md` and `lvdou-NOTICE.md`. Project-owned code stays GPL-3.0-or-later; redistributing an APK with these weights must comply with the non-commercial and attribution terms. The existing "APK contains no model files" rule now explicitly excepts only these tiny experimental TTS weights; ASR models are still not bundled.
- Page generation: `tools/prepare_web_assets.py` only appends `<script src="tts/engine.js"></script>` and `<script src="tts/read-aloud.js"></script>` at the end of the helper script; no new patch hook is added (still 71) and upstream recognition logic is unchanged. The regenerated English page still has no CJK characters (English button/status strings are selected by `read-aloud.js` when `lang=en`). `WebAssetServer` adds six TTS paths to its `/web/` allow-list and serves `.js` as `application/javascript; charset=utf-8`; CSP stays `script-src 'self'`, `connect-src 'self' blob:` with no new origins or permissions.
- Offline verification and contracts: `tools/tts_node_probe.js` reads the four local assets directly (no network) and synthesizes the sample sentence to **3.136 s / 75,264 samples / RMS 0.1450 / peak 0.8190** with byte-identical PCM across two runs (PCM hash `343a802f`). `tools/test_web_patch.py` now verifies asset/license SHA-256, the non-commercial NOTICE and the `NODE_TTS_OK` result, and skips external `<script src>` blocks when counting inline scripts for `node --check`. New `tools/android_tts_offline_check.py` (275 lines, optional emulator check, not part of default CI; WebView DevTools `userGesture`): temporarily enables airplane mode and disables Wi-Fi/mobile data, installs the debug APK without clearing data, restarts it, verifies the page language and Chinese/ASCII button visibility, then synthesizes a two-sentence 7.764 s clip from the six same-origin local `/web/tts/` resources; WebAudio playback completes in about 8.5 s and the stop path is verified; the saved network state is restored.
- Limits: experimental read-aloud is available only while the page is open and the transcript contains Chinese; ASCII-only/empty transcripts hide the button. Playback depends on WebView WebAudio and the device audio output; human listening, Bluetooth/headphone routing, lock-screen/background read-aloud and system-TTS fallback were not verified. G2P polyphones/rare characters, very long continuous reading and memory use were not exhaustively tested; no permission/network/storage/voice models were added; native `UiText` (700 entries) and `tools/web_i18n_en.json` (103 entries) are unchanged. Final 1.8.31 APK details are recorded in `dist/`, README and TEST-REPORT; historical records through 1.8.30 are retained.

## 1.8.30 - 2027-01-02 | Text tools upgrade (find / save TXT / share) and keep-screen-on recording setting (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Compared with 1.8.29, this version upgrades the native "Edit / paste" dialog into "Text tools": live case-insensitive search with match counts and Previous / Next navigation (selecting and scrolling to the match), saving the current editor buffer as UTF-8 TXT under Download/TinyASR, and sharing plain text through the system share sheet. Recording & background settings gains a local "Keep screen on while recording" switch (on by default), and the recording window's `FLAG_KEEP_SCREEN_ON` follows that preference. Menus, page assets, WASM, model manifest and the seven permissions are unchanged. Java is now 29 classes / 12,048 lines (`MainActivity.java` 5,445 lines; new pure-Java `TranscriptSearch.java`); `UiText` and `tools/ui_i18n_en.json` have 700 entries (was 683; 20 added, 3 retired Edit/paste strings); JVM tests total 375 (new `TranscriptSearchTest` with 24 checks); `tools/android_font_scale_check.py` is 2343 lines and `tools/android_smoke.py` 1235 lines. Page assets remain 144,096/143,791 bytes. No 1.8.30 source zip or release manifest was generated; the official release remains 1.7.0.

**Text tools**
- The bottom button remains "Edit / paste"; the dialog title becomes "Text tools" in the English UI (localized as the Chinese equivalent in the native dictionary). It keeps the standard Copy all / Paste / Close buttons and a scrollable custom view. The editor uses a 6–10 line adaptive height; new controls are a single-line search field, a match counter, Previous / Next buttons and "Save as TXT / Share text". The search field uses `IME_ACTION_SEARCH`; submitting moves to the next match.
- Search is implemented by pure-Java `TranscriptSearch`: literal matching (`Pattern.quote`, regex metacharacters are inert), case-insensitive with `CASE_INSENSITIVE | UNICODE_CASE`, returning non-overlapping UTF-16 `[start,end]` pairs; `nextIndex` wraps in both directions. The dialog recomputes matches when the query or editor text changes and shows "%d matches / No matches found"; Previous / Next softly highlights every match, emphasizes the current match, sets the selection and scrolls to it (`setSelection` + `bringPointIntoView`), and shows "Match x of y"; navigation does not steal focus from the search field, so IME/window resizing cannot hide the save/share buttons. Search only runs on the local editor buffer and never logs transcript content.
- "Save as TXT" writes the current buffer on a background thread as UTF-8 to `Download/TinyASR/tinyasr-transcript-yyyyMMdd-HHmmss.txt` (MediaStore on Android 10+; falls back to the app-specific external Downloads directory and reports the actual path). Empty text is rejected. Diagnostics log only the file name, character count and byte count, never the text. "Share text" opens the system share sheet via `ACTION_SEND` (`text/plain`, subject = file name) and reports failures; it shares the current editor buffer (including edits/pastes), independent of the original result above the editor.
- Twenty native strings are added (dialog title, search hint, two match-count formats, Previous / Next, save/share and empty-text messages, TXT export label, screen-on setting and two feature-list notes); three old strings are retired. `UiText` / `tools/ui_i18n_en.json` changes from 683 to **700** entries and `UiText.java` is regenerated at 757 lines. English contains no CJK and preserves placeholders.

**Keep screen on while recording**
- `AppSettings` gains the local boolean preference `keep_screen_on` (default `true`). `MainActivity` gains `applyRecordingKeepScreenOn()`, called from `setRecordingActive(...)` and from the settings toggle, to set or clear `FLAG_KEEP_SCREEN_ON` from `recordingActive && keepScreenOn`. Existing clearing paths on stop/destroy remain unchanged.
- "Recording & background settings" gains "Keep screen on while recording: On / Off" between the background policy and notification permission entries. Tapping toggles it immediately, persists the choice and reopens the list with the new state; the background guide and feature list describe the behavior. Disabling it only affects the screen wake flag, not recording, background policy, power-saving behavior or notifications. It adds no network use, permission or data collection.

**Tests and validation**
- `tools/run-java-tests.ps1` now compiles and runs `TranscriptSearchTest` (24 checks: Chinese/English case handling, literal regex metacharacters, non-overlap, empty/null queries and wrapped indexes); JVM tests total **375**. `tools/android_font_scale_check.py` and `tools/android_smoke.py` now expect the dialog title "Text tools" in English and its localized equivalent in Chinese. Page assets/WASM/model manifest/permissions are unchanged, so no page or manifest rebuild is needed; final debug-package and emulator evidence is recorded in the README and `TEST-REPORT.md`.

## 1.8.29 - 2027-01-02 | Menu list style refresh: rounded grouped card, two-line rows and icons (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Compared with 1.8.28, this version redesigns the native menu list's visual hierarchy: the single long-text column becomes grouped two-line rows in a rounded card (icon + concise title + explanatory subtitle + right chevron), with matching font-check/smoke updates. The recognition algorithm, WASM, model manifest, pages and the 7 permissions are unchanged. Java is now 28 classes / 11,767 lines (MainActivity.java 5,238 lines); UiText and tools/ui_i18n_en.json have 683 entries (new concise titles, subtitles and section headers; 8 obsolete long menu labels removed; UiText.java is 740 lines); tools/web_i18n_en.json has 103 entries and pages remain 144,096 / 143,791 bytes; tools/android_font_scale_check.py is 2,326 lines and tools/android_smoke.py 1,223 lines. No 1.8.29 source package or release manifest is generated; the official release remains 1.7.0.

**Menu card and grouping**
- showMenuDialog() no longer uses the long-text setItems() AlertDialog list. It now builds a custom MenuAdapter (BaseAdapter with two view types) and MenuRow; the AlertDialog title “Menu · version” and bottom Close button remain, preserving the title, select_dialog_listview and close semantics. The window background becomes the new bg_menu_dialog.xml (surface fill, 28dp corners), and the width is capped at the smaller of 560dp and 94% of screen width. Default list dividers are removed while native click and accessibility nodes remain.
- The 14 entries are grouped under 3 section headers while keeping the original action indices 0-13 unchanged: Features & data (0 Features & updates, 1 Downloads & cache, 2 Recordings, 3 Transcript timeline, 4 Recording & background settings); Tools & privacy (5 Privacy & security, 6 Page transcript history, 7 Diagnostic log, 8 Recognition context, 9 Open-source licenses & notices, 10 Privacy policy); Interface & tips (11 Language, 12 Appearance, 13 Split-screen & foldable tips). Section headers use item_menu_section.xml (menu_section, 11sp Chinese/English, muted color, increased letter spacing).
- Each entry uses item_menu_row.xml: a 40dp rounded icon container on the left (bg_menu_icon.xml, surface_soft) with a 22dp accent vector icon; a primary title in android:id/text1 (15sp sans-serif-medium, text color, wraps without ellipsis) and a secondary explanation in android:id/text2 (12sp muted, up to 2 lines); a right ic_menu_chevron; 64dp minimum row height with 8dp vertical padding and a foreground ripple (avoiding root-background overdraw). Thirteen new vector drawables are added (ic_menu_features/download/recordings/settings/shield/history/log/license/policy/language/theme/guide/chevron), reusing ic_timeline and ic_edit; light/dark colors follow the existing surface/surface_soft/text/muted/accent tokens.
- Text: menu titles become concise names (for example Features & updates, Downloads & cache, Language, Appearance) and the detailed purpose moves to subtitles (for example Version notes, feature list and update information; Model progress, pause and storage limits; Hotwords, terms and bias strength; local only). Recognition context keeps the “ · set” state suffix. New mappings cover section headers, concise titles and subtitles, and 8 obsolete long menu labels are removed; tools/ui_i18n_en.json / UiText.java grow from 670 to 683 entries (UiText.java regenerated as 740 lines), with no CJK in English and placeholders preserved.
- Test updates: tools/android_font_scale_check.py MENU_ITEMS now uses the concise titles and MENU_SECTIONS covers the 3 section headers in both languages. check_menu() no longer assumes exactly five items on the initial screen: it records fully visible initial items, raises the scroll loop from 12 to 24 iterations for the taller two-line rows, collects menu_section nodes during scrolling and asserts all 3 headers are reachable, while keeping all 14 items fully visible at >=48dp and the title/list/CLOSE layout checks. open_menu_item() uses the same higher scroll limit. tools/android_smoke.py's open_menu_entry() and open_logs_dialog() now scroll inside select_dialog_listview to find and tap the requested entry, since taller rows can push longer entries off the first screen; menu/diagnostic still take 2 taps, so the 91 UI actions are unchanged. ui_actions is expected to remain 80 (the font check only scrolls to read).
- Boundaries: only the native menu presentation and test location logic change; menu actions, icon meaning, pages, WASM, models and permissions are untouched. At 200% font the font check verifies all 14 items and 3 section headers are fully reachable and every row is at least 48dp with no ellipsized titles; normal-font visuals should be reviewed on a device/emulator (screenshots can be saved separately). Light/dark follows existing tokens; no Material 3 migration is attempted.

## 1.8.28 - 2027-01-02 | New split-screen/foldable adaptation guide, walked through end-to-end by the font check (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Compared with 1.8.27, this version adds a native Split-screen & foldable tips guide (three-step bottom sheet), a one-time automatic prompt when entering multi-window or after a window/fold shape change while idle, the local adaptive_guide_seen preference, and a font-check walkthrough that verifies the buttons, messages and persisted seen flag. The recognition algorithm, WASM, model manifest and the 7 permissions are unchanged. Java is now 28 classes / 11,600 lines (MainActivity.java 5,084 lines); UiText and tools/ui_i18n_en.json have 670 entries (+15), tools/web_i18n_en.json 103 entries; pages remain 144,096 / 143,791 bytes; tools/android_font_scale_check.py is 2301 lines. No 1.8.28 source package or release manifest is generated; the official release remains 1.7.0.

**Split-screen / foldable adaptation guide**
- The menu gains a 14th item, "Split-screen & foldable tips", implemented as a native three-step AlertDialog bottom sheet (reusing applyBottomSheet() and ensureAlertButtonPanelVisible(), with a 420dp height cap and scrollable content). Step 1/3 explains that Android split screen, freeform windows and foldable unfolding/folding are supported, that page/transcript/recording state is kept when the window size changes, and that small windows adapt to the available height and scroll. Step 2/3 explains recording and microphone focus: moving focus to another app follows the policy in Recording & background settings (stop and release the microphone by default; continuing in the background needs notification permission and the foreground service), two apps cannot both hold the microphone in split screen, and incoming calls or unplugged headphones still stop recording. Step 3/3 explains that buttons stay at least 48dp and dialogs scroll on small windows or large fonts, the keyboard can be hidden or the dialog scrolled when it covers the input, that the tips can be reopened from the menu, and that only a local read flag is stored.
- Automatic prompt: AppSettings gains the adaptive_guide_seen preference (default false). After onMultiWindowModeChanged(true) or onConfigurationChanged(), MainActivity checks isAdaptiveWindow() (multi-window, or smallestScreenWidthDp>=600 / screenWidthDp>=600) and, when the page is ready, onboarding was finished or skipped, nothing is recording/retranscribing/downloading and no other known dialog is showing, shows the guide once after a 700 ms delay. Finishing step 3, tapping Close or cancelling with Back writes adaptive_guide_seen=true, suppressing later automatic prompts while the menu entry always reopens it. After finishing or skipping the first-run onboarding on an adaptive window it is also scheduled once. The automatic prompt never covers an existing dialog, changes no system setting, uses no network, adds no permission and collects no screen-size data.
- Text and tests: tools/ui_i18n_en.json grows from 655 to 670 entries (the menu label, 3 titles and 11 explanatory lines with English translations; UiText.java regenerated). tools/android_font_scale_check.py now expects 14 menu items and adds check_adaptive_guide(): it opens the guide from menu item 14, verifies the 1/3, 2/3 and 3/3 titles are unellipsized and on screen, messages are non-empty, and the Next/Close and Done/Close buttons are complete, non-overlapping and at least 48dp; taps Next twice and Done, returns to the main page, and asserts adaptive_guide_seen=true was written to settings.xml. The result line adds adaptive_guide=checked and ui_actions grows from 75 to 80. Application flows, pages, WASM, models and permissions are unchanged (only Java/mapping and tooling were added); tools/android_smoke.py remains at 91 steps.
- Boundaries: the automatic prompt is only triggered when entering multi-window or after a window/fold shape change while idle; the real foldable/freeform/split-screen visual and focus behaviour of the automatic prompt is not verified on hardware, and the automatic-prompt branches while recording/retranscribing/downloading or with other dialogs are not automatically exercised; the menu-opened three-step flow is verified automatically on the AVD by the font check. The guide only provides usage tips and does not replace real-device TalkBack/small-screen/split-screen or Material 3 walkthroughs.

## 1.8.27 - 2027-01-02 | Font check actually switches appearance themes and interface language, verifying WebView sync, process-restart persistence and restore-to-follow-system (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Compared with 1.8.26, this version only extends tools/android_font_scale_check.py (2,248 lines) and the version/changelogs/docs; app code, resources, pages, WASM, model manifest and the 7 permissions are identical to 1.8.26. Java is still 28 classes / 11,464 lines (MainActivity.java 4,973 lines), UiText / tools/ui_i18n_en.json 655 entries, tools/web_i18n_en.json 103 entries, and pages remain 144,096 / 143,791 bytes. No 1.8.27 source package or release manifest is generated; the official release remains 1.7.0.

**Actually switching, syncing and persisting the appearance theme**
- The earlier check_theme_dialog() only validated the appearance single-choice layout and cancelled it; this version adds check_theme_switch(), which drives the real menu and options: open Appearance, choose Dark, validate the Change appearance? confirmation title/message/buttons (Switch / Cancel at least 48dp), tap Switch, and wait for the Activity reload and any offline warning to settle.
- Dark assertions: theme_mode=dark in settings.xml; through the debug WebView DevTools endpoint, window.matchMedia('(prefers-color-scheme: dark)').matches must be true; the cmd uimode night result is identical before and after (only this Activity's configuration is overridden; the system night mode is not changed).
- Process-restart persistence: after Dark is effective, am force-stop com.tinyasr.mobile then start the app again and assert theme_mode=dark, the WebView dark media query is still true and the system night mode is unchanged.
- Then choose Light and assert theme_mode=light with a false media query; finally choose Follow system and assert theme_mode=auto with the media query back at its baseline (false on this device). On any failure the finally block attempts to restore Follow system and logs a cleanup warning. The result line adds theme_cycle=checked theme_persist=checked.

**Actually switching, syncing and persisting the interface language**
- The earlier check_language_dialog() only validated the language single-choice layout and cancelled it; this version adds check_language_switch(). Using the system language (en-US on this AVD, so Auto is English) as baseline, it reads the current native main-button labels and WebView document.documentElement.lang, opens Interface language, selects the opposite language (Simplified Chinese here), validates and confirms the Change interface language? dialog.
- Assertions: ui_language=zh, the four native main buttons show the Chinese labels (Menu / Edit & paste / Timeline / Model cache equivalents), and WebView documentElement.lang starts with zh; getprop persist.sys.locale remains en-US before and after (only the app preference changes, not the system language). The app is then force-stopped and restarted; the Chinese preference, native labels and page remain in effect. Finally Follow system restores ui_language=auto, the original English labels and English page; the result line adds language_cycle=checked language_persist=checked. If the system starts in Chinese, the script automatically chooses English instead and restores in the same way.
- DevTools/WebView probing: devtools_evaluate() page-target discovery now matches both web/index.html and web/index_en.html; page language is determined from document.documentElement.lang (English still uses the index.html URL while WebAssetServer maps it to index_en.html content, so the URL cannot identify the language).

**Results and boundaries**
- The full FONT_SCALE_CHECK_OK result adds theme_cycle=checked theme_persist=checked language_cycle=checked language_persist=checked, and ui_actions increases from 41 to 75. Existing checks remain unchanged (all 9/9 three-button dialogs, 2 two-button dialogs, 2 diagnostic export confirmations, 1 clean-up recordings list, 1 language single-choice dialog, 1 license list, 1 appearance single-choice dialog, 13 menu items, main_buttons=4). The probe already passes on the 1.8.26 APK, confirming no app change is needed; this version only makes the verification repeatable in the tool.
- Boundaries: the guards that block theme or language changes while recording, retranscribing or downloading are not exercised; the system night mode and system language are not changed; persistence is verified after force-stopping the app process, not after a full device reboot; diagnostic download/share still only verifies and cancels the confirmation dialogs; the check remains emulator-only, destructive and excluded from the default CI.

## 1.8.26 - 2027-01-02 | Main-screen visual refresh, appearance themes and diagnostics log enhancements, plus language/license checks, smoke retry and Lint 0/0 (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Compared with 1.8.25, this build includes a main-screen visual refresh, appearance themes, diagnostics log enhancements and bottom-sheet presentation (with corresponding app code, resource and page changes); the recognition algorithm, WASM, model manifest and 7 permissions are unchanged. Java is now 28 classes / 11,464 lines (MainActivity.java 4,973 lines); UiText has 655 entries (643 to 655; tools/ui_i18n_en.json is also 655 entries); tools/web_i18n_en.json has 103 entries. No 1.8.26 source package or release manifest is generated; the official release remains 1.7.0.

**Main-screen information hierarchy and visual refresh (P0/P1 main screen; WASM/model/permissions unchanged)**
- The mobile CSS and helper script in tools/prepare_web_assets.py restructure the home screen. A new #tinyasrTopRow holds the top full-width model/language pills and status chip; #status moves to the top and the ready text is shortened. The recorder becomes a #recStage card with a radial input-level ring (#recRingFill follows input level; #recTime is a tabular timer; idle/recording captions switch with state; the ring scales with body text at 200% font), while #mic remains the single full-width primary action. A new More button and #tinyasrMoreMenu move Clear transcript (#moreClear) out of the primary action row into a menu; the old #clear remains in the DOM but hidden. The transcript header gains a copy icon button (#transcriptCopy) that reuses the existing copyTranscript() path through a new native bridge copyTranscriptFromPage(). The current timeline sentence uses an accent-colored time button and left color bar, with the time column adapting to font size; #lid tinylid details collapse into a language chip that expands to the original details on tap; recording/result cards use rounded, borderless surface layers with synchronized light/dark CSS variables and native colors.xml/values-night.
- The native shell header now shows a brand icon, TinyASR and a short subtitle; the bottom becomes a three-button floating action dock and the duplicate copy button is removed. MainActivity adds the copyTranscriptFromPage() bridge and reuses the existing copy logic. Page and English string mappings are updated with the new interface, and tools/e2e_web_test.py and tools/test_web_patch.py are adapted.
- Generated pages: app/src/main/assets/web/index.html is 144,096 bytes / 63d4bdab015a1cba75110bee71ed25147a0a9cd24054e05e999572cf05c39e00; index_en.html is 143,791 bytes / 942eb3f7dafe521ebb26fe9383061c9c88f78eec7c6644fca6b8930b3561cc5c. WASM/model/permissions are unchanged.

**Appearance themes, diagnostics log and bottom-sheet enhancements**
- A new Appearance theme (Follow system / Light / Dark) menu entry and single-choice dialog are added. AppSettings gains the theme_mode preference and THEME_AUTO/THEME_LIGHT/THEME_DARK constants. MainActivity.attachBaseContext overrides the Activity/WebView uiMode when an explicit theme is selected; changing the theme first shows a confirmation dialog, then persists the preference and calls recreate(); switching is blocked while recording, retranscribing or downloading models.
- The diagnostics log is presented as a full-screen console window (retaining the standard AlertDialog title and button nodes for accessibility and regression tests; bg_console.xml supplies the console window background). Its log text gets a soft rounded panel and line spacing while preserving the text, and colors the ERROR/WARN/INFO/DEBUG severity tokens. New All / Errors / Warnings / Info filter chips reuse the LogFilter level: query and compose with search and paging; after the window appears the log viewport expands to the remaining viewport height (the outer ScrollView handles overflow on small screens or very large fonts), and page-column widths are constrained so all action buttons remain visible at 200% font.
- The native Edit, Timeline and Model cache buttons gain line icons; the welcome onboarding, first-time preparation failure and offline guide dialogs become bottom sheets while keeping standard AlertDialog title, message and button semantics and test nodes, with a scrollable message area for large fonts.
- UiText and tools/ui_i18n_en.json add 12 appearance/log-related entries (651 to 655; UiText.java is regenerated). tools/android_font_scale_check.py (1836 lines) retains the language/license checks and adds check_theme_dialog(); the menu scroll check covers 13 items, and the result line adds theme_dialog=checked and dynamically reports menu_items=13 and main_buttons=4, with ui_actions=41. Automated assertions cover all 9/9 three-button AlertDialogs, the 2 two-button AlertDialogs, 2 special diagnostic export confirmations, 1 clean-up-recordings list dialog, 1 language single-choice dialog, 1 license list dialog and 1 appearance-theme single-choice dialog; other dialogs and physical-device walkthroughs remain individually uncovered.

**U-06 large-font check and smoke hardening**
- New checks cover the Interface language single-choice dialog and the Open-source licenses & notices list. The check asserts that the title, list and button bar are on-screen and mutually non-overlapping, and that list items and Cancel/Close buttons are complete and at least 48dp each; the list can be scrolled screen by screen to confirm every option. About -> Licenses -> Close returns to the diagnostic panel, then closing the panel returns to the main page; both checks only validate and cancel, without changing the language or opening a license document. The result line adds language_dialog=checked and license_chooser_dialog=checked; the check accepts both the old and current main-screen title/subtitle generations.
- tools/android_smoke.py (1210 lines) re-reads the UI hierarchy for up to 8 seconds when the Refresh button is transiently missing during the repeated-refresh log-growth step before treating it as a failure; the 91 UI actions themselves are unchanged.
- Unused resources (the line, accent_soft, live_soft, success and success_soft colors and the stroke_thin dimension) are cleaned up (live remains for ERROR, and warning is added), and the duplicate root-layout background already painted by the theme is removed; Android Lint remains 0 error / 0 warning.

**Build**
- Version raised to 1.8.26 / 50; the debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.26 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of TEST-REPORT.md.

## 1.8.25 - 2027-01-01 | U-06 extends to the special diagnostic download/share confirmations and the clean-up-recordings list dialog (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App code, resources, pages, WASM, the model manifest and the 7 permissions are the same as 1.8.24; this build only extends the AVD large-font check script, the version, CHANGELOG and documentation. Java remains 28 classes / 11,200 lines.

**U-06 large-font automation**
- tools/android_font_scale_check.py (1699 lines) adds check_diagnostic_confirm() for the special diagnostic-bundle download and share confirmations. From the already validated diagnostic-log panel it taps Download and Share and waits for "Download diagnostic bundle?" and "Share diagnostic bundle?" respectively. It asserts a complete, unellipsized, on-screen title; that the long message starts inside the message ScrollView; a redaction CheckBox with the expected redacted-export label and height >=48dp; complete in-view CANCEL and DOWNLOAD (or SHARE) buttons of at least 48dp each; and no overlap among the title, message ScrollView, redaction checkbox and both buttons. Tapping CANCEL returns to the diagnostic panel without generating or sharing a bundle.
- check_prune_recordings_dialog() covers the "Clean up recordings" list dialog. From the recordings dialog containing the synthetic recording it taps Clean up and waits for the "Clean up recordings" list. It asserts a complete on-screen title; no overlap among the options list, title and button bar; all four options (keep only the latest 10/50/200; delete all recordings) fully inside the list with every row >=48dp at 200% font; a single CANCEL inside the button bar and >=48dp; and no extra dialog button. Tapping CANCEL returns to the main page without pruning. Options are matched completely in either English or Chinese.
- The result line adds diagnostic_download_confirm=checked, diagnostic_share_confirm=checked and recordings_prune_dialog=checked; the UI action count is ui_actions=34. Relative to 1.8.24's 29: the diagnostic download and share confirmations add four actions (open and cancel each); the recordings flow now taps Clean up and then CANCEL instead of Close, a net +1. Automated assertions cover all 9/9 three-button AlertDialogs, the 2 two-button AlertDialogs, and now 2 special diagnostic export confirmations plus 1 clean-up list dialog; remaining special dialogs and physical-device walkthroughs are still individually uncovered. The script remains emulator/--avd only, clears app data and temporarily changes font, network and provider state, and is not part of default CI.
- A 200% probe on the 1.8.24 APK passed: FONT_SCALE_CHECK_OK ... diagnostic_download_confirm=checked diagnostic_share_confirm=checked recordings_prune_dialog=checked ui_actions=34, with font readback 1.5, network restored to 0/0/1 and WebView provider enabled=1. Final 1.8.25 results are in TEST-REPORT.md and DEBUG-1.8.25-README.txt.

**Build**
- Version raised to 1.8.25 / 49; the debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.25 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of TEST-REPORT.md.

## 1.8.24 - 2027-01-01 | U-06 adds two-button confirmation automation: page-history clear and diagnostic-log clear (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App code, resources, pages, WASM, the model manifest and the 7 permissions are the same as 1.8.23; this build only extends the AVD large-font check script, the version, CHANGELOG and documentation. Java remains 28 classes / 11,200 lines.

**U-06 large-font automation**
- tools/android_font_scale_check.py (1537 lines) extends coverage from the nine three-button AlertDialogs (9/9) to two-button confirmations. A shared check_two_button_confirm() asserts a complete, unellipsized, on-screen title; a non-empty message; no overlap among title, message and button panel; no unexpected third button; and, through the existing button checks, that button1/button2 are Buttons with matching labels, fully inside the button panel and screen, non-overlapping and >=48dp each at 200% font.
- The page-history check now opens the "Clear page history?" two-button confirmation from the already validated three-button page-history dialog (Clear history). After validating the title, message and CLEAR / CANCEL button-bar layout, it taps CANCEL and waits for the main page. Under Android's AlertDialog behavior the neutral button also dismisses the outer page-history dialog, so the outer Cancel is no longer tapped separately. Nothing is cleared.
- The diagnostic-log check, after validating the diagnostic panel with its search field and nine action buttons, taps Clear and waits for the "Clear diagnostic log?" two-button confirmation. It validates the title, message and CLEAR / CANCEL button-bar layout, taps CANCEL to return to the diagnostic panel, then continues the existing About three-button dialog check. Nothing is cleared.
- The result line adds page_history_confirm=checked and diagnostics_clear_confirm=checked; the UI action count is ui_actions=29 (previously 26: each confirmation is opened once and cancelled once, and the page-history outer Cancel is no longer needed). Automated assertions still cover all 9/9 three-button AlertDialogs and now add two two-button AlertDialogs; other two-button dialogs, diagnostic export/share confirmations and other special dialogs, and physical-device walkthroughs remain individually uncovered. The check remains emulator/--avd only, clears app data and temporarily changes font/network state, and is not part of default CI.
- A 200% probe on the 1.8.23 APK passed: FONT_SCALE_CHECK_OK ... page_history_confirm=checked diagnostics_clear_confirm=checked ui_actions=29, with font readback 1.5, network restored to 0/0/1 and WebView provider enabled=1. Final 1.8.24 results are in TEST-REPORT.md and DEBUG-1.8.24-README.txt.

**Build**
- Version raised to 1.8.24 / 48; the debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.24 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of TEST-REPORT.md.

## 1.8.23 - 2027-01-01 | U-06 adds three-button automation for microphone permission guidance, reaching 9/9 three-button dialogs (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App code, resources, pages, WASM, the model manifest and the 7 permissions are the same as 1.8.22; this build only extends the AVD large-font check script, the version, CHANGELOG and documentation. Java remains 28 classes / 11,200 lines.

**U-06 large-font automation**
- tools/android_font_scale_check.py (1463 lines) adds a twelfth check for microphone permission guidance. Before the app is launched, in addition to pm clear it explicitly runs pm revoke --user 0 com.tinyasr.mobile android.permission.RECORD_AUDIO and clears the user-set, user-fixed, review-required, revoked-compat and revoke-when-requested flags, so every run starts from an ungranted permission with no previous choice; the check first asserts RECORD_AUDIO: granted=false.
- Through the debug WebView DevTools endpoint (adb forward tcp:<ephemeral port> localabstract:webview_devtools_remote_<pid>) and a minimal Python-standard-library WebSocket client, the script runs Runtime.evaluate on the main page to call navigator.mediaDevices.getUserMedia({audio:true}). No model download or page ready state is needed, and the app implementation is not modified. It then waits for the system audio permission prompt (com.android.permissioncontroller's permission_deny_button, with a record audio message) and denies it once with DON'T ALLOW.
- After the first denial, shouldShowRequestPermissionRationale=true, and the app shows the three-button "Microphone permission required" dialog. The check asserts a complete, unellipsized on-screen title; a non-empty microphone explanation; a message that does not overlap the button panel; and GRANT / CANCEL / SETTINGS fully visible, non-overlapping and >=48dp each (measured 143px high at 200%). Tapping CANCEL returns to the main page. The result line adds mic_dialog=checked; the UI action count is ui_actions=26. Automated assertions now cover all 9/9 three-button AlertDialogs; double-button and other special dialogs remain individually uncovered.
- After the check RECORD_AUDIO remains granted=false (one user denial with USER_SET); the next run revokes it and clears the flags again. The microphone check relies on WebView debugging in the debuggable APK and on the system permission prompt, and adds no third-party dependency or internet access. The Recordings, microphone and WebView checks require the debuggable test APK, and the WebView check still requires a dedicated AVD whose active provider can be temporarily disabled and restored by the shell. The script remains emulator/--avd only, clears app data, temporarily changes font_scale and network state, and is not part of default CI.
- Fix the startup-dialog timing assumption in the large-font check: the offline preparation-failure dialog and first-run onboarding come from different async paths, and a cold-booted AVD can show onboarding first or stacked above the failure dialog. wait_launch_state() now recognizes the onboarding state, and the startup loop handles either order until both are processed and the main page is reached (the final --avd cold-boot rerun passed).
- A microphone probe on the 1.8.22 APK passed: FONT_SCALE_CHECK_OK ... recordings_dialog=checked mic_dialog=checked webview_dialog=checked ui_actions=26, with font readback 1.5, network restored to 0/0/1 and provider enabled=1. Final 1.8.23 results are in TEST-REPORT.md and DEBUG-1.8.23-README.txt.

**Build**
- Version raised to 1.8.23 / 47; the debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.23 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of TEST-REPORT.md.

## 1.8.22 - 2027-01-01 | Fix startup crash when the WebView provider is missing and cover the WebView compatibility dialog (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Resources, pages, WASM, the model manifest and the 7 permissions are the same as 1.8.21; this build changes MainActivity's WebView startup-failure fallback, extends the AVD large-font check, and updates the version, CHANGELOG and documentation.

**Fix and U-06 large-font automation**
- Fix the startup crash when the system WebView provider is missing or disabled: MainActivity.onCreate() catches WebView layout inflation failures from setContentView() (MissingWebViewPackageException and the matching InflateException) and shows the native three-button "WebView compatibility check failed" dialog (Retry / Open WebView settings / Exit app) instead of crashing. showCapabilityDialog() guards a null loadingBar; when no WebView exists, Retry calls recreate() so the UI can be recreated after WebView is installed or enabled.
- tools/android_font_scale_check.py (1211 lines) adds an eleventh check: record the active WebView provider (the dedicated tinyasr_test AVD has a single provider, com.android.webview 124.0.6367.219), run an explicit pm enable --user 0 followed by pm disable-user --user 0, verify the package reaches enabled=3, and wait 3 seconds. A cold-booted AVD may keep serving the cached provider on the first disable (the app still shows the offline preparation-failure dialog); the check then automatically re-enables the provider and repeats for at most 3 cycles until the compatibility dialog appears. It asserts the compatibility-dialog title, a non-empty message, message/button-panel separation, and Retry / Open WebView settings / Exit app fully visible, non-overlapping and >=48dp each; taps Exit app and confirms the dialog is gone; then re-enables the provider with pm enable --user 0 and reads back enabled=1. Restoration also runs in finally and reports FONT_SCALE_CLEANUP_WARNING: restore webview provider on failure.
- The result line adds webview_dialog=checked; the UI action count is ui_actions=24. Automated assertions now cover 8 of the 9 three-button AlertDialogs; the remaining one is microphone permission guidance. Double-button and other special dialogs are still not individually covered. Probe and final results are in TEST-REPORT.md and DEBUG-1.8.22-README.txt.
- The script is still emulator/--avd only, clears app data, requires an offline AVD by default, temporarily changes font_scale, restores and reads back, and is **not part of default CI**; the Recordings check requires the debuggable test APK and run-as, and the WebView check requires a dedicated AVD whose active provider can be temporarily disabled and restored by the shell user. Java is now 28 classes / 11,200 lines; resources/pages/WASM/model manifest/permissions and the 101/643 mappings are unchanged; tools/android_smoke.py is unchanged.

**Build**
- Version raised to 1.8.22 / 46; the debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.22 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of TEST-REPORT.md.

## 1.8.21 - 2027-01-01 | Font check adds --isolate-offline automatic offline isolation and network restore (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App code, resources, pages, WASM, the model manifest and the 7 permissions are the same as 1.8.20; this build only extends the AVD large-font check script with network isolation/restore, argument validation, the version, CHANGELOG and documentation.

**U-06 large-font automation / test reliability**
- `tools/android_font_scale_check.py` adds `--isolate-offline`: before the check it reads and saves `airplane_mode_on`, `wifi_on` and `mobile_data`, then runs `cmd connectivity airplane-mode enable`, `svc wifi disable` and `svc data disable`, waits 3 seconds, verifies airplane mode is on, and logs the saved and active values. In `finally`, after restoring `font_scale`, it restores the network according to the saved values (turn airplane mode off only if it was originally off; enable/disable Wi-Fi and mobile data as originally configured), waits and reads the values back to verify they match. A restore failure is reported as `FONT_SCALE_CLEANUP_WARNING: restore network` without hiding the check result. If the AVD was already in airplane mode it remains on. `--isolate-offline` and `--allow-online` are mutually exclusive (argparse error). Behavior is unchanged when the new flag is omitted.
- New log lines: `offline isolation: saved airplane_mode_on=... wifi_on=... mobile_data=...`, `offline isolation active: ...`, `network state restored: ...`. A probe on the 1.8.20 APK with `--avd --isolate-offline` passed: saved `0/0/1`, active `1/0/0`, restored `0/0/1`, `FONT_SCALE_CHECK_OK ... recordings_dialog=checked ui_actions=23`, cleanup readback 1.5. Final 1.8.21 build results are at the top of `TEST-REPORT.md`.
- Automated assertions still cover 7 of the 9 three-button dialogs; the remaining two (microphone permission guidance, WebView compatibility) and double-button/other special dialogs are not individually covered. Java remains 28 classes / 11,172 lines; Java/resources/pages/WASM/model manifest/permissions and the 101/643 mappings are unchanged; `tools/android_smoke.py` is unchanged. The script is still emulator/`--avd` only, clears app data, temporarily changes `font_scale`, requires an offline AVD by default, and is **not part of default CI**; the new Recordings check still requires the debuggable test APK and `run-as`.

**Build**
- Version raised to 1.8.21 / 45; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.21 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of `TEST-REPORT.md`.

## 1.8.20 - 2027-01-01 | U-06 large-font check extended to the non-empty Recordings dialog (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App code, resources, pages, WASM, the model manifest and the 7 permissions are the same as 1.8.19; this build only extends the AVD large-font check script, the version, CHANGELOG and documentation.

**U-06 large-font automation**
- `tools/android_font_scale_check.py` adds a non-empty Recordings-dialog check. On the debuggable test APK it uses `run-as` to place a zero-byte test-only file `rec-20270101-170000-en-1s.wav` in the app-private `files/recordings/` directory (no app implementation change; the list derives its display name and duration from the file name), opens Recordings from Menu, and requires the title `Recordings (1)` (or the localized Chinese title) to be complete and not ellipsized, the `select_dialog_listview` to be on screen and not overlap `buttonPanel`, the row to contain the synthetic recording name, and CLEAN UP / CLOSE / SAVE to be fully visible, non-overlapping and >=48dp each (measured 143px high; ListView 274px); CLOSE returns to the main page. A `finally` block removes the synthetic file.
- The result line adds `recordings_dialog=checked`; the UI action count is `ui_actions=23`. An extended probe on the 1.8.19 APK passed at 2.0 font scale (1080x1920/420dpi); final 1.8.20 results are at the top of `TEST-REPORT.md`. Automated assertions now cover 7 of the 9 three-button AlertDialogs (offline first-run failure, onboarding 3/3, page history, Edit/paste, Recognition context, About, and Recordings with a saved recording); the remaining two (microphone permission guidance, WebView compatibility) are not individually asserted yet; all use the shared button-panel fix. Double-button and other special dialogs remain uncovered.
- The script is still emulator/`--avd` only, clears app data, temporarily changes `font_scale`, requires an offline AVD by default (`--allow-online` skips the startup-dialog assertion), restores and reads back after 4s+sync+1s, and is **not part of default CI**; the new `run-as` step requires the debuggable test APK. Java remains 28 classes / 11,172 lines; Java/resources/pages/WASM/model manifest/permissions and the 101/643 mappings are unchanged; `tools/android_smoke.py` is unchanged.

**Build**
- Version raised to 1.8.20 / 44; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.20 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of `TEST-REPORT.md`.

## 1.8.19 - 2027-01-01 | E-02 English-page replacements hardened with exact occurrence counts (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App code, resources, generated pages, WASM, the model manifest and the 7 permissions are the same as 1.8.18; this build only tightens the English mapping contract in the web patch generator, adds a tooling test, and updates the version/CHANGELOG/documentation.

**E-02 web patch governance**
- `make_english_page()` in `tools/prepare_web_assets.py` no longer treats the 101 [Chinese, English] mappings as a presence check followed by unconditional replace-all: every replacement now validates its exact occurrence count in order. The 93 single-match replacements require exactly one occurrence; the 8 multi-match replacements are registered explicitly in `WEB_I18N_OCCURRENCE_COUNTS` with exact counts of 2, 4, 3, 2, 2, 2, 2 and 2 respectively (keys are the mapping's Chinese source strings; all unlisted entries default to exactly one occurrence). New `load_web_i18n_occurrence_counts()` validates the registry: each source must exist in the 101 mappings and each count must be an integer >= 2; all others default to exactly 1.
- `tools/test_web_patch.py` now checks the exact-count contract (8 multi-match sources, others exactly once) and adds a negative test: appending a duplicate of the app-title source (a registered two-match entry) to the generated Chinese page must make the generator fail with “expected 2 occurrence(s), found 3”. Page output bytes are unchanged: `index.html` 124,076 bytes / `5a692266…`, `index_en.html` 123,781 bytes / `8eac343e…`; the 101 mappings, 71 named patch hooks and 643 native mappings are unchanged.
- Application Java/resources/generated pages/WASM/model manifest/permissions are unchanged; Java remains 28 classes / 11,172 lines. Upstream i18n adoption (changing the upstream page to remove per-string replacements) remains a separate follow-up.

**Build**
- Version raised to 1.8.19 / 43; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.19 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of `TEST-REPORT.md`.

## 1.8.18 - 2027-01-01 | U-06 large-font check extended to diagnostic log panel and About dialog (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App code, resources, pages, WASM, the model manifest and the 7 permissions are the same as 1.8.17; this build only extends the AVD large-font check script, the version, CHANGELOG and documentation.

**U-06 large-font automation**
- `tools/android_font_scale_check.py` now asserts two more levels: from Menu it opens “Diagnostic log (search / filter / download / share)” and requires a complete title, `customPanel` within the screen, the search field inside the custom view with height >=48dp and not overlapping any of the nine action buttons (Copy page, Refresh, Previous page, Next page, Download, Share, Clear, About, Close); the nine buttons must be fully visible, inside the custom view, non-overlapping and >=48dp each. Tapping About opens “About TinyASR Voice Transcription”, requiring a complete title, a non-empty message separate from the button panel, and LICENSES / CLOSE / UPDATES fully visible, non-overlapping and >=48dp; CLOSE returns to the diagnostic panel and its Close returns to the main page. A shared `check_labeled_buttons` helper locates and validates custom buttons without resource ids.
- The result line adds `diagnostics_dialog=checked about_dialog=checked`; the UI action count is `ui_actions=20`. A probe on the 1.8.17 APK passed (the diagnostic search field is 207px tall and all nine buttons are >=126px; the About buttons are 143px each); results for the final 1.8.18 build are at the top of `TEST-REPORT.md`.
- Automated assertions now cover 6 of the 9 three-button `AlertDialog`s (offline first-run failure, onboarding 3/3, page history, Edit/paste, Recognition context, About). The remaining three (microphone permission guidance, WebView compatibility, recordings with a saved-recording list) require permission denial, a WebView failure or a saved recording, so they are not individually asserted yet; all use the same button-panel fix. The diagnostic log panel is a custom-button layout; this update adds checks for its nine buttons and search field. Double-button and other special dialogs remain uncovered. Java remains 28 classes / 11,172 lines; Java/resources/WASM/model manifest/permissions and the 101/643 mappings are unchanged; `tools/android_smoke.py` is unchanged.
- The script is still emulator/`--avd` only, clears app data, temporarily changes `font_scale`, requires an offline AVD by default (`--allow-online` skips the startup-dialog assertion), restores and reads back after 4s+sync+1s, and is **not part of default CI**.

**Build**
- Version raised to 1.8.18 / 42; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.18 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of `TEST-REPORT.md`.

## 1.8.17 - 2027-01-01 | U-06 large-font check extended to Edit/paste and Recognition context custom-view dialogs (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App code, pages, WASM, the model manifest and the 7 permissions are the same as 1.8.16; this build only extends the AVD large-font check script, the version, CHANGELOG and documentation.

**U-06 large-font automation**
- `tools/android_font_scale_check.py` now asserts two more custom-view dialogs: tapping the main “Edit / paste” button opens the Edit/paste text dialog; the title must be complete, `customPanel` and `buttonPanel` must not overlap, the EditText must stay inside the custom view, and COPY ALL / CLOSE / PASTE must be fully visible, non-overlapping and >=48dp each before CLOSE returns to the main page. From Menu it opens “Recognition context (hotwords / terms)”, requiring a complete title, a custom view separate from the button panel, and SAVE / CANCEL / CLEAR SAVED fully visible, non-overlapping and >=48dp before CANCEL returns. Menu scrolling was factored into a shared `open_menu_item`; existing startup failure, offline guide, onboarding 3/3, main page, Menu 12-item and page-history assertions remain.
- The result line adds `edit_dialog=checked context_dialog=checked`; the UI action count is `ui_actions=15`. A probe against the 1.8.16 APK passed (the Edit/paste and Recognition context buttons are 143px ~54dp each and their custom views do not overlap the button panel); results for the final 1.8.17 build are at the top of `TEST-REPORT.md`.
- Automated assertions now cover 5 of the 9 three-button `AlertDialog`s (offline first-run failure, onboarding 3/3, page history, Edit/paste, Recognition context). The remaining four (microphone permission guidance, WebView compatibility, recordings with a saved-recording list, About) require permission denial, a WebView failure, a saved recording, or the diagnostics path, so they are not individually asserted yet; all use the same button-panel fix. Java remains 28 classes / 11,172 lines; Java/resources/WASM/model manifest/permissions and the 101/643 mappings are unchanged; `tools/android_smoke.py` is unchanged.
- The script is still emulator/`--avd` only, clears app data, temporarily changes `font_scale`, requires an offline AVD by default (`--allow-online` skips the startup-dialog assertion), restores and reads back after 4s+sync+1s, and is **not part of default CI**.

**Build**
- Version raised to 1.8.17 / 41; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.17 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of `TEST-REPORT.md`.

## 1.8.16 - 2027-01-01 | U-06 large-font button fix extended to all three-button dialogs plus onboarding/page-history automation (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Pages/WASM/the model manifest/the 7 permissions and the 643 `UiText` entries are unchanged; natively, the existing button-bar visibility fix is extended to all three-button `AlertDialog` call sites and the font check script is strengthened.

**U-06 large font and touch targets**
- `MainActivity.ensureAlertButtonPanelVisible` now applies to all 9 three-button `AlertDialog` call sites: microphone permission guidance, Edit/paste, onboarding step 3/3 (Done/Skip/Features), WebView compatibility, offline first-run failure, recordings, page transcript history, recognition context and About. At 200% font the button bar keeps its measured row height and the message scrolls, preventing lower buttons from being pushed out or showing less than 48dp. On 1.8.15 the old onboarding 3/3 showed only 210x68px (~26dp) of `SKIP` and pushed `FEATURES` out.
- `tools/android_font_scale_check.py` now advances onboarding 1/3 -> 3/3, asserts DONE/SKIP/FEATURES are fully visible, non-overlapping and >=48dp, then skips; keeps the main-page and Menu 12-item assertions; and opens “Page transcript history (local only)” from Menu, asserting Turn on / Cancel / Clear history are fully visible, non-overlapping and >=48dp before Cancel returns to the main page. Font-scale restore, readback and cleanup logic are unchanged. On 1.8.15 the extended check failed as expected (`onboarding 3/3: button2 label 'SKIP' is 210x68px, below 48dp (126px)`); 1.8.16 results are at the top of `TEST-REPORT.md`.
- Pages, WASM, model manifest, the 7 permissions and the 643 `UiText` entries are unchanged; Java total 28 classes / 11,172 lines. `tools/android_smoke.py` is unchanged.

**Build**
- Version raised to 1.8.16 / 40; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.16 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of `TEST-REPORT.md`.

## 1.8.15 - 2027-01-01 | U-06 large-font accessibility fix and 200% font/touch-target automation (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Pages/WASM/the model manifest/the 7 permissions and the 643 native mappings are unchanged; natively only the offline first-run failure dialog text is shortened to fix button clipping at 200% font scale, and a repeatable AVD large-font/touch-target check is added.

**U-06 large font and touch targets**
- Fixed the offline first-run failure dialog (`MainActivity.maybeShowPreparationFailure`) at `font_scale=2.0` (200%): the three stacked buttons (Retry / Network / Offline) exceeded the button bar viewport, pushing `NETWORK` out and leaving only 68px (~26dp) of `OFFLINE`. The dialog now keeps only the connectivity requirement, the error detail and the existing “Network settings” and “Offline guide” pointer sentence; the full troubleshooting (including the four “You can try” items along with download/storage/offline guidance) moves to the scrollable “Offline use and network guide” dialog (CLOSE / RETRY fully visible and >=48dp each). After the dialog is shown, `ensureAlertButtonPanelVisible` raises the `buttonPanel` minimum height to the measured button-row height so all three actions stay reachable while the message scrolls in the remaining space; the buttons are fully visible, non-overlapping and >=48dp; existing `UiText` entries are reused without adding or removing mappings; `MainActivity.java` adds that helper and trims the message, Java total 28 classes / 11,164 lines.
- Added `tools/android_font_scale_check.py` (Python stdlib plus adb/emulator only, reusing adb/UI helpers from `android_smoke.py`): emulator/`--avd` only. It installs the APK, clears app data, grants notification permission and temporarily sets system `font_scale` (default 2.0), then verifies the three offline first-run failure-dialog buttons, the offline guide CLOSE/RETRY, the complete main title/subtitle and Menu + four bottom button labels, >=48dp touch targets, no overlapping bounds and a positive WebView height; it then opens Menu and verifies the title includes the installed version, CLOSE is fully visible, the first five rows are visible and all 12 rows become fully visible after scrolling with each row >=48dp; finally it scans for this app's `FATAL EXCEPTION`. In `finally` it restores the original `font_scale` (4s wait + `sync` + 1s and readback) and stops any emulator it started.
- The script is a **destructive test-AVD integration check** (clears app data, changes font scale temporarily) and must not target a shared or physical device; by default it expects the offline first-run failure dialog and an online AVD may pass `--allow-online` to skip that assertion. It is **not part of the default CI gate**. The old 1.8.14 APK intentionally failed its first run (`OFFLINE` only 327x68px, below 48dp/126px), proving the check catches the regression; the fixed 1.8.15 results are at the top of `TEST-REPORT.md`.

**Build**
- Version raised to 1.8.15 / 39; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.15 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of `TEST-REPORT.md`.

## 1.8.14 - 2027-01-01 | U-06 empty-state illustration and small motion: CSS-only icon, entrance animation and reduced motion (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Native Java/resources, permissions, WASM and the model manifest are the same as 1.8.13; this build only adds an empty-state illustration and small motion in the injected page CSS, regenerates the Chinese/English pages, and advances the version.

**U-06 empty state and motion**
- Added `#out > .empty` empty-state styling to the `mobile-css` block in `tools/prepare_web_assets.py`: the existing placeholder text and DOM stay intact, while a decorative `::before` renders an 88px rounded card with a microphone/sound-wave SVG icon (base64 data URI; `#2f6fde` stroke in light mode, `#6b9cf0` in dark mode; the card color/border reuse the page `--surface`/`--line` variables); the text is centered, 14px and `--muted`. No DOM, JS, ARIA text or i18n entry is added, so the empty state is still conveyed to assistive technology by its original text.
- Added the `tinyasrEmptyIn` entrance animation (0.32s: opacity plus a subtle rise/scale) and, for `prefers-reduced-motion: reduce`, disables the empty-state entrance, the recording-dot `tinyasrPulse` and timeline caret animations, and removes the level/timeline-segment transitions; the existing interaction feedback remains when no such preference is set.
- Regenerated `app/src/main/assets/web/index.html` (124,076 bytes, SHA-256 `5a6922664f516d363e5360dc9285d47102d0807df742a2a4562e4064b06ecd7b`) and `index_en.html` (123,781 bytes, SHA-256 `8eac343e4b59a1d0802a45a532d1146909f2075620c46010e7197065981735fa`); the English page remains CJK-free. The existing CSP already allows data images, so no security-policy relaxation was needed; WASM, the model manifest and the 7 permissions are unchanged.
- Existing page contracts and named hooks are unchanged (71 hooks, 101 web mappings, 643 native mappings). Playwright static rendering of the generated page confirmed the icon/card in light and dark modes, an 88px pseudo-element with 26px radius and animation `tinyasrEmptyIn`, and animation `none` under `prefers-reduced-motion`; screenshots are stored at `build/verification/empty-state-1.8.14-{light,dark}.png`.

**Build**
- Version raised to 1.8.14 / 38; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.14 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of `TEST-REPORT.md`.

## 1.8.13 - 2027-01-01 | E-01/E-06 repeatable AVD runtime check: real download -> offline cache -> `-no-audio` native fallback (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App code, resources, pages, WASM, model manifest and the 7 permissions are the same as 1.8.12; this build adds a repeatable AVD integration check script and documentation and advances the version.

**Testing and automation (E-01/E-06)**
- Added `tools/android_runtime_check.py` (Python stdlib plus adb/emulator only, reusing the adb/UI helpers from `android_smoke.py`): on a dedicated `-no-audio` AVD it starts a temporary local 204 captive-portal probe, runs `adb root`, connects AndroidWifi and waits for `INTERNET&VALIDATED&NOT_SUSPENDED`; installs the APK, clears data, grants microphone/notification permissions and skips onboarding; verifies real downloads of the 3 base components and that `.verified`, on-device SHA-256 and `model-manifest.json` all match; records/stops to trigger a real `en-ru-uk.tzf.gz` download and verification; disables Wi-Fi (`Active default network: none`) and restarts to verify base component `cache hit`s, then records/stops offline to verify `cache hit: en-ru-uk.tzf.gz` and `Done: English`; checks `openMic NotReadableError -> AudioRecord 16 kHz` startup/chunks/stop-release; on exit restores the original captive-portal settings and Wi-Fi state and stops any emulator it started.
- The script accepts only an `emulator-*` serial or `--avd`, clears test-AVD app data/models and temporarily changes network settings: **do not point it at a shared or physical device**. Real downloads need host network access to the model mirrors. It is **not part of the default CI gate**; run it on demand on a local or accelerated AVD.
- App code/resources/pages/WASM/model manifest/permissions are unchanged from 1.8.12; this build only adds the tool, version, CHANGELOG and documentation. Version raised to 1.8.13 / 37; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.13 source package or release manifest is generated and the official release remains 1.7.0.

## 1.8.12 - 2027-01-01 | U-06 design-token pass: native colors, spacing, radii and typography as resources (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Pages, WASM, the model manifest, permissions and the existing light/dark visuals are unchanged; this build only centralizes repeated native-UI design values into resource tokens and makes layouts, buttons, dialogs and text reference them.

**U-06 design tokens**
- Added `res/values/dimens.xml`: spacing `space_2`…`space_20`, minimum touch target `touch_target_min=48dp`, button radius `radius_button=10dp`, stroke/progress/bottom-bar layout metrics, and type tokens `type_overline`(11sp), `type_caption`(12sp), `type_label`(13sp), `type_body`(14sp), `type_title_small`(15sp), `type_input`(16sp), `type_title`(19sp) plus button auto-size ranges (9–13sp, 10–14sp).
- `colors.xml`/`values-night/colors.xml` gain `on_accent`, `ripple_neutral` and `ripple_on_accent`; `bg_btn`/`bg_btn_primary` and the layout now use these colors plus radius/stroke tokens, removing hard-coded XML colors.
- `MainActivity` references the same tokens through `dimenPx`/`setTextSizeToken` and `setupButtonText(...R.dimen...)`: 87 common spacing dp literals and 28 font-size literals are replaced, and `Color.WHITE` becomes `on_accent`; only layout-specific `dp()` calculations (dialog heights/scroll areas) remain. Light/dark colors, type sizes, spacing, radii and ≥48dp touch targets keep their previous values.
- The page already uses CSS `var(--...)` color variables; this build does not change pages/CSS/WASM, avoiding visual changes and page-hash drift.

**Build**
- Version raised to 1.8.12 / 36; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.12 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of `TEST-REPORT.md`.

## 1.8.11 - 2026-12-31 | S-07 dedicated SAST: pinned Semgrep, local rules and report-only CI integration (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App code, resources, pages, WASM, model manifest and the 7 permissions are the same as 1.8.10; only SAST tooling/rules, Ubuntu CI steps and documentation change.

**Security testing (S-07)**
- Added `tools/sast_scan.py` and `tools/sast_rules.yml`: pinned `semgrep==1.190.0`, repository-local rules only, `--metrics=off`, `--disable-version-check`, read-only scan of `app/src/main/java` and `tools`; raw JSON and a summary report are written under `build/sast/`. Nine rules cover unsafe WebView settings, JavaScript/JS bridge, Java process execution, weak digests/ciphers, Python `shell=True`, dynamic code execution/deserialization and disabled TLS verification.
- The Ubuntu `host` job in `.github/workflows/ci.yml` now installs the pinned tool, runs the report-only scan and uploads the `sast-ubuntu-latest` artifact; Windows skips it. **Report-only**: the 2 WARNING findings (`setJavaScriptEnabled(true)` and `addJavascriptInterface`) are intentional capabilities of the bundled local page and do not fail the gate; no baseline is introduced and new findings are not hidden.
- Local WSL run printed `SAST_REPORT_ONLY semgrep=1.190.0 rules=9 findings=2` (0 ERROR); hosted GitHub Actions execution still needs confirmation after pushing. Semgrep is a development/CI tool only and does not enter the APK or add app permissions/network requests.
- Version raised to 1.8.11 / 35; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.11 source package or release manifest is generated and the official release remains 1.7.0.

## 1.8.10 - 2026-12-31 | U-06 lint warning cleanup, launcher icon and backup-rule cleanup (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. Pages, WASM, the model manifest and the 7 permissions are unchanged; this build changes Java compatibility, resources and launcher-icon/backup rules.

**Resources and static checks (U-06)**
- Android Lint goes from **0 errors / 41 warnings** to **0 errors / 0 warnings**: removed unreachable `SDK_INT` branches under minSdk 26 (background-recording/download notifications and foreground services, audio focus, WebView autofill, microphone permission guidance) and now use notification channels and `PendingIntent.FLAG_IMMUTABLE` directly on API 26+.
- Fixed Android 8.0/8.1 network detection: `NET_CAPABILITY_NOT_SUSPENDED` is checked only on API 28+, so older systems no longer wrongly treat a validated network as unusable and block downloads.
- Removed the unused `accent_dark`/`live` colors and legacy density launcher PNGs; unified the adaptive-icon folder as `mipmap-anydpi` and added a `monochrome` layer (Android 13+ themed icons use the existing white waveform foreground).
- Added `res/xml/data_extraction_rules.xml` to exclude all app data from cloud backup and device transfer, with explicit `allowBackup=false` and `fullBackupContent=false`; removed the duplicate root-layout background to reduce overdraw; kept the title's `accessibilityHeading` (API 28+) and added documented local `@SuppressLint`/`tools` annotations for intentional version injection, WebView JavaScript, system-property reads and APK-only locale wrapping.
- Diagnostic exit-marker synchronous `commit()` results are now checked and log a WARN on failure, keeping synchronous semantics; other app behavior, UI strings and transcription paths are unchanged.

**Build**
- Version raised to 1.8.10 / 34; the test/debug APK reuses the existing Android Debug certificate (no new certificate); no 1.8.10 source package or release manifest is generated and the official release remains 1.7.0. Build and verification results are at the top of `TEST-REPORT.md`.

## 1.8.9 - 2026-12-31 | E-01/E-06 cross-platform E2E: Linux/Piper open TTS fixtures and hosted CI (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App features, pages, WASM, model manifest and the 7 permissions are the same as 1.8.8; this build only updates test/CI tooling and documentation.

**Testing and CI (E-01/E-06)**
- `tools/e2e_web_test.py` adds cross-platform TTS fixtures: without `--en-wav/--zh-wav`, Windows prefers SAPI (falling back to Piper on failure) while Linux/macOS use Piper; new `--piper-dir` option (defaults to `TINYASR_TTS_DIR` or `~/tinyasr-tts`). Piper output is converted to a 16 kHz mono 16-bit WAV (ffmpeg preferred, Python `audioop` fallback) and fed to the existing E2E.
- New `tools/fetch_tts_assets.py` downloads the English `en_US-lessac-medium` and Chinese `zh_CN-huayan-medium` voices (4 files), the Chinese g2pW model archive and the 3 g2pW lookup tables from the g2pW wheel, verifies each by pinned size and SHA-256, and warms the `bert-base-chinese` tokenizer; valid files are reused and multiple mirrors/retries are supported. Third-party voices/models/tables are downloaded only to a local cache: **not committed and not packaged in the APK**.
- `.github/workflows/ci.yml` enables E2E on the Ubuntu hosted job (`tts: piper`) with pinned `piper-tts==1.9.3`, `transformers==5.13.0`, `sentence-stream==1.4.0`, `unicode-rbnf==2.5.2`, an ffmpeg availability check and cached TTS assets; the Windows job keeps `tts: sapi` and only that job runs the Zira/Huihui voice check. macOS hosted jobs are still not integrated.
- **Test robustness**: Piper output is stochastic and English can be recognized as a single timeline segment. E2E now accepts at least one segment per language, runs the playback-seek/auto-scroll assertions whenever multiple segments exist, and requires at least one language to produce multiple segments (Chinese produced 2 in this run), so TTS variance is not reported as an app regression.
- **Verification**: On WSL Ubuntu 22.04 `tools/fetch_tts_assets.py` succeeded in a clean directory (`[tts] READY`); automatic Piper synthesis (without `--en-wav/--zh-wav`) followed by the full E2E printed `E2E_OK`, covering English/Chinese file transcription, 3 virtual-microphone live detection cases, F-10 history, the English page and continuous Chinese commits. The GitHub Actions configuration is updated, but hosted results still need confirmation after pushing to GitHub.
- Version raised to 1.8.9 / 33; app code, pages, WASM, model manifest and permissions are unchanged; the test/debug APK reuses the existing Android Debug certificate (no new certificate). No 1.8.9 source package or release manifest is generated; the official release remains 1.7.0.

## 1.8.8 - 2026-12-31 | E-01 pure-Java diagnostic log core and JVM assertions (test build, not release-signed)

> This is still a test/debug build using the existing Android Debug certificate. No new certificate is issued, this is not a release-signed build, and it cannot upgrade over official 1.7.0. App features, pages, WASM, model manifest and the 7 permissions are the same as 1.8.7.

**Testing and maintainability (E-01)**
- Extracted pure-Java helpers from `DiagLog`: `DiagLogPolicy` (2 MiB log / 1 MiB events rotation decision, old-segment deletion and rename, old-before-current merging and display control-character sanitization), `DiagLogQueue` (4096-line bounded queue, drop counter and non-blocking offer) and `DiagLogReader` (current/previous segment read cache, append-only tail fast path and full rebuild after rotation/truncation/invalidation); `DiagLog` keeps the Android adapter, locks and thread model.
- Preserved the existing rotation boundary: a segment rotates before the next write only when strictly larger than 2 MiB, and only one previous segment is kept. Added 39 JVM assertions in `tools/java-tests/DiagLogTest.java`, covering exactly 2 MiB and one byte over, old-segment replacement, merge order/newlines, drop-on-full without blocking, append caching, cache invalidation after old-segment change/truncation/clear, missing segments and NUL/control-character cleanup; JVM total is now 351.
- Added `DiagLogPolicy`, `DiagLogQueue`, `DiagLogReader` to the required-class list in `check_apk.py`, and wired the new test into `run-java-tests.ps1`. No network request or permission is added; the debug build is for internal testing only.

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
