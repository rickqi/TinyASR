# AGENTS.md — TinyASR Android 维护者与编码代理指南

本文件适用于在本仓库工作的编码代理与维护者。开始修改前，先阅读 [README.md](README.md)、[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)、[TEST-REPORT.md](TEST-REPORT.md) 与 [OPTIMIZATION-PLAN.md](OPTIMIZATION-PLAN.md) 的相关章节。用户可能有本文件之外的额外要求，优先遵循用户的最新指示。

## 1. 项目定位

- TinyASR Android 是上游 [dkaraush/tinyasr](https://github.com/dkaraush/tinyasr) 的**非官方 Android 封装**：原生 Java 壳（无 Gradle）+ 加固与中文化后的 WebView 页面 + TinyASR WASM 引擎。
- 应用目标是本机离线语音识别、时间轴/字幕、录音管理、模型按需下载/离线导入与诊断；不引入账号、广告、统计或追踪 SDK。
- 应用及自研源码以 **GPL-3.0-or-later** 发布。所有项目自有的 `.java`、`.py`、`.ps1` 文件在前 4 行内必须包含 `SPDX-License-Identifier: GPL-3.0-or-later` 与 `Copyright (C) 2026 TinyASR Android contributors`（`tools/release_artifacts.py` 会检查）。新增文件不要漏掉。
- 不要重写识别算法、替换 WASM 或大改上游页面，除非任务明确要求。页面/WASM 的修改必须有对应的补丁文件、契约测试与 `CHANGES.md`/`CHANGES_en.md` 记录。

## 2. 目录与关键文件

| 路径 | 作用 |
|---|---|
| `app/src/main/java/com/tinyasr/mobile/` | 原生 Java 壳；`MainActivity` 为入口，`WebAssetServer`、`DiagLog`、`RecordingStore`、`UiText` 等为核心类 |
| `app/src/main/assets/web/` | 生成/打包的页面、WASM 与本地只读 `capability.html`；`index*.html`、`index_en.html` 是生成物，不要手工修改 |
| `app/src/main/assets/model-manifest.json` | 41 个官方模型的固定 revision、大小与 SHA-256；模型权重不随仓库/APK 分发 |
| `app/src/main/assets/licenses/` | 构建时由根目录文档同步的包内许可/隐私/变更文档 |
| `tools/` | 页面生成与契约测试、E2E、HTML/APK 校验、发布产物、Lint、模型夹具下载、冒烟与单元测试 |
| `tools/java-tests/`、`tools/java-tests/com/tinyasr/mobile/` | 纯 JVM 测试与桥接类；不依赖 Android 设备 |
| `tools/patches/` | 上游 `session.rs` 的两个补丁（overdue/commit）；上游源码快照见同级 `../tinyasr` |
| `docs/DEVELOPMENT.md`、`TEST-REPORT.md`、`DEVICE-VALIDATION.md`、`OPTIMIZATION-PLAN.md` | 实现说明、测试与发布记录、64 项真机清单、优化台账与路线 |
| `.github/workflows/ci.yml` | GitHub Actions 托管 CI：Windows/Ubuntu 主机门禁 + Ubuntu 临时密钥 APK 冒烟 |
| `dist/` | 已发布 APK、对应源码包与发布清单；旧版本 APK 归档在 `dist/old/`（不入库） |

## 3. 环境与常用命令

**环境**：JDK 17+、Android SDK `platforms;android-35`、`build-tools;35.0.0`、`cmdline-tools;latest`（独立 `lint`）、Python 3、Node.js（可选，用于 `node --check`）；Windows PowerShell 5.1+ 或 PowerShell 7（Windows/Linux/macOS）。主机 E2E 需要 Chrome/Playwright、官方模型；Windows 上可用 SAPI Zira + Huihui 合成测试音频，Linux 需提供外部 `--en-wav/--zh-wav`。本项目不使用 Gradle。

**签名密钥只能通过环境变量或参数提供，绝不能写入仓库或文档**：

```powershell
$env:TINYASR_KS_PATH = '<外部密钥库路径>'
$env:TINYASR_KS_PASS = '<口令>'
$env:TINYASR_KEY_ALIAS = '<可选，默认 tinyasr>'
```

常用命令（在仓库根目录执行，Windows 示例使用 `powershell.exe`，PowerShell 7/Linux 用 `pwsh`）：

```powershell
# 主机门禁：页面契约 + 271 项 JVM + 模型清单 + E2E + 可选 Lint；不构建/不校验 APK/不生成发布包
powershell -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint

# 完整 Windows 发布门禁（需要密钥、模型、AVD；-SmokeAvd 与 -WithLint 可选）
powershell -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro -WithLint -SmokeAvd tinyasr_test

# 分步：页面契约 / JVM / E2E / Lint / APK 校验 / 发布包
python tools\test_web_patch.py
powershell -NoProfile -ExecutionPolicy Bypass -File tools\run-java-tests.ps1
python tools\e2e_web_test.py
python tools\test_android_lint.py
python tools\android_lint.py --root . --sdk "$env:ANDROID_HOME"
python tools\check_apk.py --apk dist\TinyASR-Android-1.8.2.apk --root . --version-name 1.8.2 --version-code 26
python tools\test_release_artifacts.py
python tools\release_artifacts.py --root . --upstream ..\tinyasr --version-name 1.8.2 --version-code 26
```

Linux/WSL 主机门禁（跳过需要 SAPI 的 E2E）：

```bash
pwsh -NoProfile -File tools/ci.ps1 -SkipE2e -SkipBuild -SkipApkCheck \
  -SkipReleaseArtifacts -WithLint -Sdk /path/to/android-sdk \
  -ModelsDir /path/to/models -UpstreamDir /path/to/tinyasr
```

- 模型夹具：`python tools/fetch_ci_models.py --dest <dir>` 按清单固定 revision/大小/SHA-256 下载 4 个 E2E 模型；可用 `--check-only`、`--files`、`--mirror`、`--retries` 调整。模型不进入 APK 或源码包。
- Lint：`tools/android_lint.py` 用临时 manifest 注入 minSdk 26/targetSdk 35；**Error/Fatal 阻断，Warning 仅报告**。当前基线 0 error / 41 warning；不要为了“清零”而添加掩盖新问题的 baseline。报告写到 `build/lint/lint-results.txt` 与 `.xml`。
- 当前源码基线（**1.8.7 / versionCode 31，开发调试版，非正式签名**；最近正式签名发布仍为 1.7.0/23）：JVM **312**（`PcmResamplerTest` 12、`UiTextTest` 41、`DownloadProgressTest` 16、`LogFilterTest` 44、`DiagnosticPackTest` 51）、UiText **643** 条（635 中文文案 + 8 标点）、Lint 包装器单测 **35**、模型夹具单测 **17**、发布工具单测 **52**、SPDX **67** 个文件、最近候选源码包 **177** 条目（1.8.2；1.8.3–1.8.7 未生成源码包/发布清单）、真机清单 **64** 项、`android_smoke.py` 在 1.8.7 调试包上 **91 次 UI 操作**通过（计数随日志条目/分页与新增流程变化，检查项以 `TEST-REPORT.md` 为准）。F-10 页面级多轮转写历史已在 1.8.7 落地（默认关闭、仅本机 `localStorage`、最多 5 条、只保存时间/语种/文本/时间轴、不保存音频/不联网/不新增权限；原生菜单开关与清空确认、页面面板复制/填入当前结果、关闭保留已有记录）。调试 APK：`dist/TinyASR-Android-1.8.7-debug.apk`，**1,084,193 字节 / `6b691ce4…`**，并保留 1.8.6（`e76b075a…`）、1.8.5（`5abf0d6f…`）、1.8.4（`8d6902dd…`）与 1.8.3（`a037e542…`）调试 APK；均复用同一 Android Debug 证书 `35b3914b…`，启用 `android:debuggable`；1.8.7 两次构建一致，APK 检查、JVM 312、扩展 E2E、Android 15 ATD 冒烟（含页面历史菜单流程）通过，AVD 验证 1.8.6→1.8.7 覆盖升级与 SharedPreferences 保留。E-02 第一/二阶段（1.8.5/1.8.6）为 `prepare_web_assets.py` 71 个命名注入钩子/精确计数校验、英文 i18n schema 校验与 `test_web_patch.py` 生成器契约；1.8.7 页面中英文映射为 101 条、原生映射 643 条，页面/WASM 随 F-10 更新。E-02 剩余上游 i18n 化仍待后续。不要写成正式签名 APK，也不能覆盖安装正式版 1.7.0。修改后以实际输出为准，并同步所有文档中的数字。
- **当前节奏（2026-12-31 用户决定）**：先不进行正式签名发布，只发布开发调试 APK（复用既有 Android Debug 证书、`android:debuggable=true`；不签发新证书）；**每个版本递增后生成并保留一份 `dist/TinyASR-Android-<version>-debug.apk` 与 `.sha256`，只用于测试**。正式签名待原发布密钥可用后再进行。实体真机已安装 1.7 且运行正常、可获取日志，仍不进行实体设备 adb 连接、推送或直接安装 APK（无头模拟器可用于验证）；64 项真机验证暂缓。

## 4. 修改时必须遵守

- **产物与发布包**：APK 不得包含模型文件、签名密钥、第三方 TTS 音频样例或调试密钥；源码包不得包含模型、密钥、`build/`、`target/`、`node_modules/`、`.git/`、`__pycache__/`。不要把 `dist/old/` 纳入 Git。
- **权限与隐私**：当前权限固定为 7 项（INTERNET、ACCESS_NETWORK_STATE、RECORD_AUDIO、FOREGROUND_SERVICE、FOREGROUND_SERVICE_MICROPHONE、FOREGROUND_SERVICE_DATA_SYNC、POST_NOTIFICATIONS）。新增/移除权限必须同步修改 `tools/check_apk.py`、`AndroidManifest.xml`、README、隐私政策（中英文）和真机清单；没有明确需求不要改权限。
- **WebView 安全**：保持 CSP、仅受信页面可调用 JS 桥、外部请求拦截、`allowBackup=false`、`usesCleartextTraffic=false` 等约束；不要为方便调试放宽后留在发布代码中。探针阶段 `trustedPage=false`，能力预检失败必须 fail-closed。
- **界面文案**：新增原生中文用户可见字面量必须用 `UiText.t("中文")` 包裹，并加入 `tools/ui_i18n_en.json`，然后运行 `python tools/gen_ui_text.py` 重新生成 `UiText.java`；`tools/test_web_patch.py` 会检查包裹、翻译、占位符与 CJK 残留。不要直接手改 `UiText.java` 的生成表。
- **Web 页面**：`app/src/main/assets/web/index.html` 与 `index_en.html` 由 `tools/prepare_web_assets.py` 从上游生成，不要手改；修改补丁规则后运行 `python tools/test_web_patch.py`，同步 `CHANGES.md` / `CHANGES_en.md`、契约标记与 `TEST-REPORT.md`。页面/WASM 字节变化会影响 APK 哈希，需重新构建与发布。
- **日志与数据**：不记录转写正文、音频、文件内容、URI 或本地路径到诊断日志；新增持久化数据必须说明用途、位置、清除方式并更新隐私政策；`PRIVACY.md`/`PRIVACY_en.md` 与包内副本需要同步（构建脚本会同步包内副本，但提交前要核对）。
- **测试**：补丁优先加纯 JVM 测试（`tools/java-tests/`）或 Python 单测，再考虑模拟器/E2E；不要只测手工路径。新增测试要真正断言行为，不写空断言。运行 `git diff --check`。

## 5. 版本、发布与文档同步

1. **提升版本**：修改 `build-apk.ps1` 的 `VersionName`/`VersionCode`，并同步 README 徽章、当前版本表、CHANGELOG/CHANGELOG_en 当前版本行与所有“当前版本”引用；历史版本记录保留。
2. **随包文档**：`CHANGELOG.md`/`CHANGELOG_en.md`、`CHANGES.md`/`CHANGES_en.md`（仅当上游页面/补丁变化时）、`PRIVACY*.md`（仅当数据实践变化时）会被打进 APK；这些文件一旦定稿并构建 APK，后续修改会导致 APK 哈希变化，需要重新构建并更新所有哈希。
3. **获取 APK 哈希**：运行 `ci.ps1 -CheckRepro`（建议同时 `-WithLint` 与 `-SmokeAvd`）得到 APK 大小/SHA-256；用最终哈希更新 README、TEST-REPORT、DEVICE-VALIDATION、OPTIMIZATION-PLAN 等不随 APK 打包的文档。
4. **归档**：把上一版 `dist/TinyASR-Android-<old>.apk`（及 `.idsig`）、`-source.zip`、`-release.json` 移到 `dist/old/`（已 `.gitignore`）。
5. **刷新源码包与发布清单**：任何源码包内文档（README、TEST-REPORT、docs/、tools/、app/src/、根目录打包白名单文件等）再修改后，必须重新运行 `python tools/release_artifacts.py --root . --upstream <dir> --version-name <v> --version-code <n>`，再用 `verify_source_zip`/`verify_release_manifest` 或 `python tools/test_release_artifacts.py` 验证。**最终门禁通过后不要再修改会被打包或进入源码包的文件而不刷新发布产物；若改到 APK 内容，必须重新构建并复验 APK 哈希。**
6. **提交与推送**：仅在用户明确要求时 commit/push；不要 force push。推送前确认 `git status`、提交内容、远端分支；推送后报告提交哈希、远端引用和实际 GitHub Actions 结果。不要把密钥、口令、令牌写进命令历史或文档。
7. **CI**：`.github/workflows/ci.yml` 只申请 `contents: read`，不需要仓库 Secret；`host` 作业在 Windows/Ubuntu 运行辅助单测与 `ci.ps1` 主机门禁（含 Lint），Windows E2E 仅在镜像有 Zira+Huihui 语音时运行，Ubuntu 跳过 E2E；`apk-smoke` 用临时测试密钥构建 APK 并校验，上传 Lint 报告，不上传 APK。工作流实际结果以 GitHub Actions 页面为准，不能在未查看运行结果时声称“托管 CI 已通过”。
8. **源码包白名单**：`tools/release_artifacts.py` 的 `ANDROID_TOP_FILES`、`ANDROID_DIRS` 决定源码包内容。新增根目录文档（含 `AGENTS.md`）若需要随源码包分发，要加入白名单并同步“源码包条目数”等所有计数与测试；不要把未列入白名单的临时文件算入条目数。
9. **调试版发布规则（2026-12-31 用户决定）**：每个版本递增后都生成并保留 `dist/TinyASR-Android-<version>-debug.apk` 与 `.sha256`，使用 `build-apk.ps1 -Debuggable` 和既有 Android Debug 证书（`CN=Android Debug`，不签发新证书、不使用发布证书），启用 `android:debuggable`；仅用于测试，不得覆盖正式版，不生成正式发布源码包/清单。历史调试 APK 保留在 `dist/` 中，便于覆盖升级验证；`dist/old/` 仅归档正式签名发布物。

## 6. 证据、记录与沟通

- 区分四类证据：**本地 Windows**、**WSL/Linux 本地**、**GitHub Actions 托管**、**Android 模拟器/实体真机**。不要在报告里把一种证据写成另一种。
- `TEST-REPORT.md` 保留历史版本记录，新增版本摘要写在最前；只记录实际运行的命令、退出码与关键输出。未运行的测试、没有的设备、未验证的分支必须明确写出（如“托管 host E2E 因无 SAPI 语音跳过”“macOS 未测”“64 项真机清单待执行”）。
- `OPTIMIZATION-PLAN.md` 的状态必须与 §1 逐条表格和实际证据一致；更新合计时重新逐域计数，避免加总错误。当前 v1.8.2 台账为 41 完成 / 11 部分 / 0 待办，但以后修改要按实际表格重算。
- `DEVICE-VALIDATION.md` 的清单当前为 64 项；新增用户可见行为时增加对应真机项，未在实体设备执行前保持“待验证”，不要改写成通过。
- 与用户沟通默认使用简体中文；先说明正在做什么、发现了什么，再给结果；结论先行，明确未验证项与下一步。不要声称没有实际验证过的结果。

## 7. 常见陷阱

- `tools/check_apk.py` 默认期望发布证书指纹 `b2f7280033e7a71af466f9129d1d3188e5d1d2434ffaf0508fcaec12994f65c7`。本地临时密钥构建验证时传入 `--cert-sha256 <临时指纹>`；`apk-smoke` 就是这样做的。不要把临时密钥当作发布密钥。
- `ci.ps1` 的 `-SkipBuild`/`-SkipApkCheck`/`-SkipReleaseArtifacts` 只跳过对应步骤；`-SkipE2e` 不会自动跳过依赖阶段。Linux 无 SAPI 语音时需显式 `-SkipE2e`，或直接运行 `tools/e2e_web_test.py --en-wav ... --zh-wav ...`（`ci.ps1` 未转发 WAV 参数）。
- `build-apk.ps1` 每次都会清理并重建 `build/` 并同步 `assets/licenses/`；不要在 `build/` 里保存要提交的内容。
- 生成物不要手改：`app/src/main/assets/web/index*.html`、`UiText.java`、`app/src/main/assets/licenses/*`（由构建同步）、`dist/*`（由门禁生成）。改源文件/根目录文档后再生成。
- 测试、文档或发布脚本的改动可能改变 SPDX 文件数、源码包条目数、发布清单哈希；不要把“看起来只是文档”当成无影响，要按发布流程验证。
- Windows runner 的 Python 输出在被重定向时默认使用 cp1252；CI 工作流在顶层设置了 `PYTHONUTF8=1` 与 `PYTHONIOENCODING=utf-8`，因为 `test_web_patch.py` 会打印中文标记名。不要移除这两个环境变量，否则 Windows 作业会以 `UnicodeEncodeError` 失败。
- **本仓库是 Git SHA-256 对象格式**（commit 为 64 位十六进制）。`actions/checkout@v4` 在 push 事件中按提交 SHA 拉取会失败（`couldn't find remote ref <sha>`），所以托管 CI 使用内联的 `git init --object-format=sha256` + `git fetch origin $GITHUB_REF` 重试循环（最多 10 次、每次间隔 20 秒，并校验 `FETCH_HEAD` 等于 `GITHUB_SHA`）。不要改回默认 SHA-1 的 `git init`（会报 `mismatched algorithms: client sha1; server sha256`）或裸 SHA fetch；新建临时仓库/克隆脚本也要显式使用 SHA-256 对象格式。若 Checkout 失败，读取失败作业的 check-run annotations 定位。
- 端到端测试包含真实 WASM、虚拟麦克风与模型夹具；模拟器冒烟依赖 AVD/硬件加速，且在未提供 `-SmokeAvd` 时不会运行。不要用“E2E 通过”替代真机验证。
