# 版本更新日志 / 版本更新信息

当前版本：**1.8.7**（versionCode 31）

当前版本：**1.8.7**（versionCode 31）

## 1.8.7 — 2026-12-31｜页面级多轮转写历史（F-10，默认关闭、仅本机，非正式签名测试版）

> 本版仍为测试用开发调试版，复用既有 Android Debug 证书，不签发新证书，不进行正式签名发布，不能覆盖安装正式版 1.7.0。

**用户可见（F-10 页面级多轮转写历史）**
- 菜单新增“页面转写历史（仅本机）”：默认关闭；开启后自动保存完成的中文/英文文件转写与实时录音结果，最多保留最近 5 条。每条只包含时间、语种、文本与时间轴，**不保存音频、不联网、不新增权限**，数据仅写入页面 `localStorage`。
- 原生弹窗提供开启/关闭与“清空历史”；清空需二次确认。关闭只停止新增，已有记录仍可在页面历史面板查看，只有“清空”才会删除。
- 结果下方新增历史面板（有记录或已开启时显示）：每条显示时间、语种与文本，可“复制”或“填入当前结果”；空状态显示“暂无历史”。关闭且无记录时面板隐藏。
- 保存内容设置文本与时间轴上限，损坏的存储数据会安全回退为空历史；英文界面同步新增历史文案，隐私说明补充本机历史数据范围。

**验证与构建**
- `tools/e2e_web_test.py` 新增 F-10 验证：默认关闭、文件转写保存 2 条、复制、填入当前结果、关闭后保留且不新增、刷新后恢复、清空、原生桥占位开启状态及英文页面历史文案；实时录音 E2E 验证停止后保存 1 条。
- `tools/android_smoke.py` 新增原生菜单流程：默认关闭弹窗 → 开启 → 确认开启 → 关闭 → 确认关闭 → 清空确认。
- 测试用调试 APK 复用既有 Android Debug 证书构建（不签发新证书）；`android:debuggable=true`；版本 1.8.7 / 31。生成页面与 WASM 随页面代码更新，模型清单与 7 项权限不变。未生成 1.8.7 源码包/发布清单，正式发布物仍为 1.7.0。

## 1.8.6 — 2026-12-31｜Web 补丁治理第二阶段：标签命名钩子与生成器契约（非正式签名测试版）

> 本版仍为测试用开发调试版，复用既有 Android Debug 证书，不签发新证书，不进行正式签名发布，不能覆盖安装正式版 1.7.0。

**工具与可维护性（E-02）**
- 31 个可见标签替换纳入命名注入钩子，`PATCH_HOOKS` 共 71 个；标签替换不再无条件 `replace-all`，而是通过 `apply_hook` 校验精确出现次数（其中 2 个标签按预期为 2 次，其余为 1 次），失败时报告钩子名。
- `test_web_patch.py` 新增生成器契约：钩子唯一且共 71 个、英文页面映射 schema 为 97 条 `[中文, English]`；仍要求页面生成确定性、英文页无 CJK 与脚本语法通过。
- 生成的中文/英文页面与两个 WASM 字节保持不变（`index.html`/`index_en.html` 哈希与上一版一致，`PATCH_TEST_OK`）；应用功能、页面内容、模型清单与 7 项权限未改。

## 1.8.5 — 2026-12-31｜Web 补丁治理第一阶段：命名注入钩子与 i18n 校验（非正式签名测试版）

> 本版仍为测试用开发调试版，复用既有 Android Debug 证书，不签发新证书，不进行正式签名发布，不能覆盖安装正式版 1.7.0。

**工具与可维护性（E-02）**
- `tools/prepare_web_assets.py` 为 40 个关键补丁点引入命名注入钩子（`PATCH_HOOKS`/`apply_hook`），精确校验每个锚点的匹配次数；失败信息包含钩子名，便于上游升级时定位。
- 英文页面 i18n 映射加载增加 schema 校验（非空列表、每项 `[中文, English]`、源字符串非空且不重复），生成结果仍要求无 CJK。
- 以上仅为结构治理，**生成的中文/英文页面字节保持不变**（`PATCH_TEST_OK`，`index.html` 与 `index_en.html` 哈希不变）；应用功能、页面内容、WASM、模型清单与 7 项权限未改。

## 1.8.4 — 2026-12-31｜测试版递进：验证调试升级路径（非正式签名）

> 本版仅用于测试版本更新与升级路径；应用功能与 1.8.3 相同，使用同一 Android Debug 证书构建，不签发新证书，不是正式签名发布，不能覆盖安装正式版 1.7.0。

**版本与发布**
- 版本升至 **1.8.4 / versionCode 28**；应用 Java、页面、WASM、模型清单与 7 项权限与 1.8.3 相同。
- 可用于验证 1.8.3 调试版→1.8.4 调试版的覆盖升级（同一 Debug 证书）；不生成正式签名 APK、源码包或发布清单。

## 1.8.3 — 2026-12-31｜开发调试构建：测试补强与 Linux 外部 WAV E2E 修复

> 本版目前仅作为**开发调试 APK**提供，由调试密钥签名并启用 `android:debuggable`；不是正式签名发布，不能覆盖安装正式版 1.7.0。应用功能与 1.8.2 相同。

**测试与工具**
- **8 kHz 重采样**：`PcmResamplerTest` 增加 8 kHz→16 kHz 分块长度、有限/范围与 0.5 直流幅度保持断言，共 12 项；JVM 合计 312 项。
- **模拟器冒烟**：`tools/android_smoke.py` 扩展至 **111 次 UI 操作**，新增下载管理器 Wi‑Fi Off→On→Off、缓存上限 300→150→300 MiB 与后台录音策略 Stop→Continue→Stop，并验证摘要/按钮/对话框状态与日志。
- **Linux 外部 WAV E2E**：修复 `e2e_web_test.py` 使用 `--en-wav/--zh-wav` 时在干净环境未创建长音频样本目录的问题；WSL Ubuntu 22.04 使用外部 SAPI 16 kHz 夹具通过 `E2E_OK`。
- **调试构建**：`build-apk.ps1` 新增可选 `-Debuggable`（`aapt2 link --debug-mode`），产物命名为 `TinyASR-Android-<version>-debug.apk`；默认构建仍不启用。

**兼容性**
- 版本升至 **1.8.3 / versionCode 27**；应用 Java、页面、WASM、模型清单与 7 项权限未改；JVM **312**、UiText **633**。真机 64 项清单仍待实体设备执行。

## 1.8.2 — 2026-12-30｜隐私与安全收口：可选敏感模式与移除旧版日志公共导出

**功能与修复**
- **可选敏感模式（S-09）**：菜单新增“隐私与安全（敏感模式）”，默认关闭；开启后为主窗口设置 `FLAG_SECURE`，阻止系统截屏、录屏并在最近任务预览中隐藏内容；关闭后立即清除。设置保存在本机 SharedPreferences（`settings` 的 `secure_screen`），不联网、不新增权限；部分设备的投屏或辅助功能可能受影响。
- **移除旧版日志公共导出（C-08）**：删除不再有界面入口的旧版原始日志“保存”代码，不再生成写入公共“下载/TinyASR/”的 `tinyasr-log-*.txt`；诊断日志仍通过“诊断日志”中的下载/分享生成完整诊断包（分享使用私有缓存与只读 URI 授权），复制的日志文本仅进入剪贴板。

**验证与兼容**
- **JVM 与契约**：JVM 断言 **309 项**（`UiTextTest` 新增 3 项敏感模式/旧日志文案断言，共 41 项）；`PATCH_TEST_OK`，页面与 97 条 web 替换未改；原生映射 **633 条**（625 条中文文案 + 8 条标点辅助）。
- **模拟器与门禁**：Android 15 ATD 实测隐私与安全对话框开关、状态持久化及 `FLAG_SECURE` 窗口标志（见 `TEST-REPORT.md`）；Android Lint 保持 **0 error / 41 warning**；93 步日志/诊断 UI 回归继续通过；完整临时密钥门禁结果见 `TEST-REPORT.md`。
- **兼容性**：版本升至 **1.8.2 / versionCode 26**；页面、WASM、模型清单与 7 项权限未改。真机 64 项清单仍待实体设备执行。

## 1.8.1 — 2026-12-30｜下载与缓存体验：ETA、失败重试、模型本地化与校验状态

**功能与修复**
- **下载 ETA**：下载管理器根据两次刷新间的实际进度估算剩余时间（样本间隔不足 400 ms 或没有进展时不显示），以 `m:ss` / `h:mm:ss` 显示在进度行；纯 Java `DownloadProgress`，新增 16 项 JVM 断言。
- **失败条目行内重试**：下载失败、取消或遗留暂停的条目在下载管理器中显示“重试”；`WebAssetServer.retryDownload()` 复用原有校验、续传、单飞与配额流程，不依赖页面重新发起请求，并在成功、缓存命中或失败时正确更新状态。
- **本地化模型名称**：下载中、失败/暂停、缓存列表、删除确认、操作提示与前台下载通知改用本地化语言/组件名称（`ModelNames`，41 个模型/组件，中文与 English 均覆盖），未知文件名回退原文件名。
- **缓存信息增强**：缓存条目显示本地化名称、大小、下载时间（文件修改时间 `yyyy-MM-dd HH:mm`）与校验状态（`.verified` 与清单 SHA-256 匹配时显示“已校验”，否则“待校验”）。
- **网络可用性校验**：`hasUsableNetwork()` 要求当前活动网络同时具备 `NET_CAPABILITY_INTERNET`、`NET_CAPABILITY_VALIDATED` 与 `NET_CAPABILITY_NOT_SUSPENDED`，避免未验证或挂起网络进入下载。

**验证与兼容**
- **JVM 与契约**：JVM 断言 **306 项**（新增 `DownloadProgressTest` 16 项、`UiTextTest` 5 项模型名称断言；`LogFilterTest` 44、`DiagnosticPackTest` 51）；`PATCH_TEST_OK`，页面与 97 条 web 替换未改；原生映射 **629 条**（621 条中文文案 + 8 条标点辅助）。
- **主机与模拟器**：Android Lint 保持 **0 error / 41 warning**；`tools/android_smoke.py` 的 93 次日志/诊断 UI 回归通过；完整发布门禁（可复现构建、APK 校验、E2E、发布工具）结果见 `TEST-REPORT.md`。
- **兼容性**：版本升至 **1.8.1 / versionCode 25**；应用页面、WASM、模型清单与 7 项权限均未改。真机 64 项清单仍待实体设备执行。

## 1.8.0 — 2026-12-30｜日志缓存与分页、诊断脱敏修复与全 UI 验证

**功能与体验**
- **日志增量缓存**：`DiagLog.snapshot()` 缓存合并后的当前/旧日志与解析索引；正常追加时只读取新增尾部字节，段轮转、截断、清空或外部改写时全量重建。`readAll()`、诊断报告、下载与分享统一复用该快照，不再每次重读两份日志。
- **日志分页显示**：日志对话框按每页 100 条分页，只把当前页文本放入 `TextView`；默认显示最新页，新增“上一页 / 下一页”和页码指示，首末页按钮正确禁用；搜索回到第 1 页，清空搜索恢复最新页，刷新沿用当前页模式。
- **仅复制当前页**：日志对话框的复制按钮改为“复制本页 / Copy page”，只复制当前页文本；冒烟通过“编辑 / 粘贴文本”回读剪贴板验证字符数一致。

**修复**
- **脱敏诊断包补漏**：`DiagnosticRedactor` 新增相对路径/文件名规则，`Download/TinyASR/tinyasr-diagnostics-….zip`、`cache/diagnostics/…zip` 等整体替换为 `<path>`；脱敏导出同时作用于 `report.txt` 的 Structured events 与 `events.jsonl`。模型缓存诊断文件名（如 `en-ru-uk.tzf.gz`）按既有约定保留。

**验证与兼容**
- **JVM 与契约**：JVM 断言 **285 项**（`LogFilterTest` 44、`DiagnosticPackTest` 51 等）；`PATCH_TEST_OK`，页面与 97 条 web 替换未改；原生映射 **583 条**（575 条中文文案 + 8 条标点辅助）。
- **主机门禁**：`JAVA_TESTS_OK`、`PATCH_TEST_OK`、`ANDROID_LINT_TESTS_OK passed=35`、`LINT_OK errors=0 warnings=41`、`CI_OK`。
- **模拟器验证**：`tools/android_smoke.py` 扩展为 **93 次 UI 操作**，在 Android 15 ATD（API 35、WebView 124、en-US）验证日志分页与边界、搜索/清空、刷新缓存计数、复制本页与剪贴板回读、下载诊断（取消/未脱敏/脱敏 ZIP 4 条目）、分享诊断（取消/脱敏+系统 Chooser）、关于、清空（取消/保留 175 条→确认后 2 条、再次导出日志仅 359 字符且无 `app process start`）、关闭与干净退出；脱敏包的报告/日志/页面/事件均不含 `Download/TinyASR` 或 `tinyasr-diagnostics-`。
- **兼容性**：版本升至 **1.8.0 / versionCode 24**；应用页面、WASM、模型清单与 7 项权限均未改。真机 64 项清单仍待实体设备执行；完整证据见 `TEST-REPORT.md`。

## 1.7.0 — 2026-12-30｜工程加固：托管 CI、跨平台构建与 Android Lint

**工程与自动化**
- **GitHub Actions 托管 CI（E-01/E-03）**：新增 `.github/workflows/ci.yml`，包含 `host` 与 `apk-smoke` 两个作业。`host` 在 Windows 与 Ubuntu 上安装 JDK 17、Python 3.12、Node.js 22、Android SDK 35 与 build-tools 35.0.0，按模型清单的固定 revision、大小与 SHA-256 下载 4 个 E2E 模型夹具，运行 CI 辅助工具单测与 `tools/ci.ps1 -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint`。Windows 仅在 Zira 与 Huihui 两个 SAPI 语音均可用时运行主机 E2E，否则与 Linux 一样显式跳过并写入 notice。`apk-smoke` 在 Ubuntu 用临时测试密钥构建 APK，并用 `check_apk.py --cert-sha256` 做静态校验；临时密钥不是发布密钥，产物不上传。工作流仅申请只读权限，不需要仓库 Secret。
- **跨平台构建与门禁**：`build-apk.ps1`、`tools/ci.ps1`、`tools/run-java-tests.ps1` 按平台选择工具后缀、路径、Python 启动器（Windows `python` / 其他 `python3`）与 PowerShell 主机（Windows PowerShell 5.1 或 pwsh；非 Windows 使用 `pwsh` 且不传 `-ExecutionPolicy`）；`tools/check_apk.py` 与 `tools/e2e_web_test.py` 也按平台发现 SDK 工具与 Chrome。Linux 上用 WSL Ubuntu 22.04（PowerShell 7.7.1、JDK 17、Python 3.10、Node 20、Linux Android SDK 35）实测主机门禁通过，并用临时密钥成功构建、签名 APK；macOS 未实测。
- **Android Lint（无 Gradle）**：新增 `tools/android_lint.py`：把 manifest 复制到临时项目并注入 `minSdkVersion=26`/`targetSdkVersion=35`（真实构建由 aapt2 link 参数提供），调用 SDK 的独立 `lint` 分析 Java 源码、资源与平台 jar。解析 XML 报告，Error/Fatal 阻断、Warning 仅报告，输出 `build/lint/lint-results.txt` 与 `.xml`。实测 **0 error / 41 warning**（ObsoleteSdkInt 16、SetTextI18n 11、ApplySharedPref 2、MissingVersion 2、UnusedResources 2、MonochromeLauncherIcon 2、PrivateApi 1、UnusedAttribute 1、AppBundleLocaleChanges 1、SetJavaScriptEnabled 1、DataExtractionRules 1、Overdraw 1）。`tools/ci.ps1` 新增 `-WithLint`（默认关闭；开启时先运行 35 项包装器单测，再运行 lint）。本版未接入专用 SAST 扫描器。
- **模型夹具下载器**：新增 `tools/fetch_ci_models.py`，按内置清单的固定 revision、大小与 SHA-256 下载 E2E 所需 4 个模型；先写 `.part`，校验通过后原子替换，已有有效文件跳过，镜像失败时切换镜像并重试；`--check-only` 只校验。新增 17 项清单、校验与本地 HTTP 单测。模型不进入 APK 或源码包。
- **发布与源码包**：版本升至 **1.7.0 / versionCode 23**。源码包纳入 `.github/workflows/ci.yml`，并说明跨平台工具与 `-WithLint`；发布工具单测 51→**52 项**，SPDX 自有源码文件 58→**62 个**。应用 Java 行为、页面、WASM、模型清单与权限均未改；APK 仅因版本号及随包 `CHANGELOG`/`CHANGES` 文档同步而重新构建。`UiText` 仍为 579 条，JVM 仍为 271 项。

**验证与限制**
- Windows 本地主机门禁（`-SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint`）通过：页面契约、JVM **271 项**、Chrome E2E（含 4 个虚拟麦克风实时用例）、Android Lint（0 error / 41 warning）与 35 项包装器单测；模型夹具下载器的 17 项单测与发布工具 52 项单测通过。最终发布门禁（可复现构建、APK 校验、模拟器冒烟、源码包/发布清单）结果与最终哈希见 `TEST-REPORT.md` §v1.7.0。
- Linux WSL 实测：`ci.ps1 -SkipE2e -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint` 通过（页面契约、JVM 271 项、Lint、35 项包装器单测）；拷贝工程后用临时密钥运行 `build-apk.ps1` 成功生成并签名 APK。macOS 未验证；Linux 主机 E2E 未运行（无 SAPI 语音夹具，需外部 `--en-wav/--zh-wav`）。
- 工作流 YAML 已在本地解析校验；本次改动未推送到 GitHub，Actions 托管运行记录需首次 push 后产生。真机 64 项清单仍待实体设备执行；本版无应用行为改动，未新增真机验证项。

## 1.6.9 — 2026-12-30｜离线模型导入、WebView 启动预检与模拟器冒烟

**功能与修复**
- **离线模型导入（F-11）**：“下载与缓存”新增“导入离线模型”：通过系统文件选择器一次选择一个或多个官方 `.gz` 模型/组件文件，或包含这些文件的 ZIP（根目录或单一顶层目录）。逐文件按内置 `model-manifest.json` 的精确大小与 SHA-256 流式校验，先写 `.importing` 临时文件，校验通过后原子改名为缓存文件并写入 `.verified`；未知名称、路径穿越、重复/越界 ZIP 条目、哈希或大小不符、离线包过大、空间或缓存限额不足均拒绝且不留下临时文件；已有有效缓存跳过，损坏缓存仅在导入校验成功后替换。导入期间拒绝下载、删除和清空缓存；完成后刷新缓存列表，不自动重试页面；日志仅记录模型文件名/结果/大小/耗时，不记录 URI 或本地路径。
- **WebView 启动前能力预检（S-06）**：主页面加载前先用本地 `assets/web/capability.html` 检测 WebAssembly（Module/Instance/Memory/validate）、Worker、fetch/Response、Promise、Blob/URL.createObjectURL、TextDecoder、AudioContext、AudioWorkletNode/addModule 与 OfflineAudioContext；`navigator.mediaDevices` 与 SharedArrayBuffer/crossOriginIsolated 仅为可选能力（分别有原生 AudioRecord 与单线程回退）。缺失必需能力、WebView 提供方不可用、超时（3 秒）或异常时显示可操作对话框（重试 / 打开 WebView 设置 / 退出应用），不加载主页面、不授予 JS 桥信任；从系统设置返回应用时自动重新探测。检测结果写入诊断日志。
- **模拟器冒烟脚本（E-01 部分）**：新增 `tools/android_smoke.py`，并在 `tools/ci.ps1` 增加可选 `-SmokeAvd <avd>`：自动启动/复用 Android 模拟器、安装并清数据、冷启动、校验 WebView 预检与主页面完成、处理离线首次准备提示与跳过引导、打开菜单与诊断对话框（校验搜索提示与“刷新”按钮）、检查干净退出与无 FATAL 崩溃。首版不依赖网络、模型下载或转写，默认六步 CI 与 `CI_OK` 格式不变。
- **兼容性与权限**：`AndroidManifest.xml` 增加 `<queries>` 让 Android 11+ 的 `resolveActivity()` 能发现系统文件选择器；不新增权限（仍为 7 项），离线导入也可回退到 `ACTION_GET_CONTENT`。`UiText` 579 条（571 中文文案 + 8 标点），中文/English 页面、WASM、模型清单未改。

**验证**
- JVM **271 项**：新增 `OfflineImportPolicyTest` 36 项、`WebViewCapabilityPolicyTest` 11 项；发布工具测试 51 项、SPDX 58 个自有源码文件；源码包/发布清单由第 6 步自动重建。
- Android 15 ATD 模拟器（WebView 124，无网络）实测：ZIP 导入 4 个模型约 0.36 秒，缓存列表与总数正确；离线重启后仅命中已导入缓存并完成英文 TTS 文件转写；原始文件多选 1 成功/2 失败（坏文件大小不符、未知名称被拒）；60 MiB 限额下导入 35.5 MiB 语言包被拒且无写入；路径穿越 ZIP 被拒；导入后无 `.importing` 残留且 `.verified` 哈希与清单一致。WebView 预检约 0.2 秒通过、可选缺失 `sharedArrayBuffer` 不阻断；冒烟脚本 `--avd` 全流程返回 `SMOKE_OK`。
- 真机 64 项与实体设备验证仍待执行；真实旧 WebView 的负向对话框仅由策略单测覆盖；模拟器无系统文件选择器，本次用临时外部测试选择器（不随应用发布）完成 SAF 链路验证。详见 `TEST-REPORT.md` §v1.6.9。

## 1.6.8 — 2026-12-30｜日志保存与检索优化

**修复：日志错误级别、检索与对话框操作**
- 页面 `[page-status]` 的引擎/启动/模型下载错误改为 `ERROR` 级别记录（此前致命 WASM 崩溃全记为 INFO，按 `level:error` 查不到）；搜索提示改为实际存在的 `tag:page-status / level:error`。JS 错误/未捕获异常等仍按原级别记录。
- 日志对话框：搜索改为 150 ms 防抖并转到后台线程执行，使用可复用 `LogFilter.Index` 缓存解析结果与小写文本，避免每次按键就在主线程重新解析/转换整份日志；计数行新增“刷新”按钮，可重新加载当前日志并保留筛选词；导出完成后按当前筛选词重新加载与筛选（不再用完整日志覆盖显示却不更新计数/复制缓冲）；清空改为二次确认并在清空后刷新；复制增加失败提示与错误日志。
- 操作留痕：记录对话框打开/关闭（含持续时间、是否筛选、匹配/总数）、刷新、筛选（仅记录查询字符数、命中数、耗时，不记录搜索原文）、复制（是否筛选、字符数）、下载/分享确认框打开、清空确认/取消/已确认；日志对话框的关闭事件包含本次会话的操作摘要。

**日志保存优化**
- `tinyasr.log` 单段上限由 1.5 MiB 提高到 **2 MiB**；保留当前段 + 上一滚动段（`tinyasr.old.log`），**查看、搜索、导出时合并读取两段**：`tinyasr.log` 条目内容连续包含旧段与新段（仍为 4 条目 ZIP），`events.jsonl` 同样合并 `events.old.jsonl`；长录音触发滚动时不再丢失前半段证据。清空仍会同时删除当前与滚动段。
- `DiagLog.init` 只在真实新进程记录一次 `app process start`（Activity 重建不再重复）；新进程启动时检查上次退出标记：正常 `onDestroy`（`isFinishing()`）落盘标记并记录 `clean onDestroy at …`，否则记录 `absent`（首次启动、强制停止、系统杀进程或异常退出）；同时记录 `onTrimMemory`/`onLowMemory`，便于区分正常退出与被系统回收。原生崩溃堆栈仍需系统 logcat 才能获取。
- 诊断报告新增 `Log retention:` 行，显示当前/旧日志与事件文件的字节数和单段上限；`page-diagnostic.json` 字段与结构化阶段事件格式不变。
- `UiText` 映射 524→**528 条**（520 条中文文案 + 8 条标点辅助，新增“刷新”“清空诊断日志？”确认文案、“复制失败”“出错：”等，移除已废弃的旧提示与滚动截断提示）；`LogFilterTest` 21→**31 项**（索引复用、`page-status` 错误检索、2000 条日志等），JVM 合计 214→**224 项**。页面、WASM、模型清单与权限未改。

**验证与限制**
- 自动化：JVM **224 项**（`LogFilterTest` 31）、页面契约（中英文页面字节与 v1.6.7 相同）、Chrome E2E、可复现构建、APK 校验与发布产物门禁（SPDX/源码包/发布清单）见 `TEST-REPORT.md` §v1.6.8。真机日志对话框布局/刷新/清空确认与新保存策略仍需实体设备复验；v1.6.6 长录音连续提交仍待真机长录音验证。

## 1.6.7 — 2026-12-30｜发布工程与合规收尾

**SPDX 许可头与版权声明（C-05）**
- 为全部 48 个既有自有源码文件（`app/src/main/java` 下 20 个 Java 源文件、`tools/java-tests` 下 16 个测试与桥接 Java、9 个 Python 工具，以及 `tools/ci.ps1`、`tools/run-java-tests.ps1`、`build-apk.ps1` 共 3 个 PowerShell 脚本）添加 `SPDX-License-Identifier: GPL-3.0-or-later` 与版权行；本版新增的发布工具与测试同样带许可头。`UiText.java` 的生成器模板同步输出相同许可头，重新生成后内容不变。未改动上游 TinyASR 文件；其 GPL-3.0-or-later 许可与第三方通知保持不变。

**对应源码包与发布清单自动化（C-07 / O-10）**
- 新增 `tools/release_artifacts.py`：校验项目自有源码的 SPDX 头；按白名单生成 `dist/TinyASR-Android-1.6.7-source.zip`，包含 Android 工程（`app/src`、`tools`、`docs`、根目录文档与构建脚本）和上游引擎源码快照（`tinyasr/Cargo.toml`、`Cargo.lock`、`src`、`include`、`web` 等，已应用 v1.6.2/v1.6.6 补丁）；不含模型、签名密钥、`target`、`.git` 与缓存。包内 `SOURCE-README.md` 说明构建、复现、WASM 重建步骤与路径敏感限制，`SOURCE-MANIFEST.sha256` 列出所有文件的 SHA-256。条目排序、固定 1980-01-01 时间戳与固定权限，内部两次生成必须字节一致。
- 新增 `dist/TinyASR-Android-1.6.7-release.json`：记录版本号、APK 与源码包的文件名/大小/SHA-256、两个 WASM、中英文页面、模型清单（revision/41 个文件/哈希）、上游基线提交 `39021c5…`、两个补丁的哈希、SPDX 文件数与许可。写入后重新读取并与重新计算的值比对。
- `tools/ci.ps1` 由 5 步扩为 6 步：第 6 步运行 `tools/test_release_artifacts.py`（覆盖 SPDX 缺失与位置、源码包内容/排除/确定性/篡改检测、发布清单篡改检测）与 `release_artifacts.py`；新增参数 `-UpstreamDir`（默认同级 `tinyasr`）与 `-SkipReleaseArtifacts`。最终 `CI_OK` 行附加 `release=ok`。
- 本版未改应用功能、Java 行为、页面、WASM、模型清单与权限；APK 仅因源码许可头变化而重新构建（版本 1.6.7 / versionCode 20）。

**验证与限制**
- `python tools/release_artifacts.py --check-spdx` 输出 `SPDX_OK files=50 license=GPL-3.0-or-later`；`tools/test_release_artifacts.py` 通过；用 `tools/gen_ui_text.py` 重新生成 `UiText.java` 与仓库文件一致（524 条映射）。
- JVM 维持 **214 项**；页面契约、4 个虚拟麦克风实时 E2E 用例、文件/恢复 E2E 与模型清单门禁继续通过；`ci.ps1 -CheckRepro` 两次构建一致、APK 校验通过，并生成源码包与发布清单。
- 源码包只含源码、文档与既有构建产物 WASM，不含模型与签名密钥；WASM 内嵌本机源码路径，跨机器/检出路径重建 WASM 的字节一致性未承诺（APK 使用工程内既有 WASM）。托管 CI（如 GitHub Actions）、跨平台/Lint 与真机 62 项清单仍待后续；本版没有新增真机可验证功能，v1.6.6 的长录音真机复验仍待执行。

## 1.6.6 — 2026-12-29｜长录音实时提交修复

**修复：连续语音只出草稿不提交、时间轴 0 段、Worker 越录越慢**
- 真机诊断包（1.6.2，HUAWEI SGT-AL10 / Android 16 / WebView 114）显示：一段 29 分 17 秒的后台录音 `transcript.chars=330`，但 `paragraphs=0`、`timelineSegments=0`；日志没有报错，而 Worker 处理已落后于实时。旧版 1.5.1/1.6.0 的 `capacity_overflow`/`rust_oom` 也发生在未提交区持续增长之后。桌面 Chrome 虚拟麦克风连续中文同样复现：130 秒录音仅产生 partial、0 次 commit，Worker 积压越来越长。
- 根因：中文长句在 `Session.open` 里常常只有一个词片（`ws.len()==1`）。`commit(false)` 的句末提交只遍历 `0..ws.len()-1`，CAP（20 秒）回退又要求 `ws.len()>1`，两条路径都无法冻结，未提交区只增不减。v1.6.2 的 overdue 强制重解码会让不断增大的区域被反复完整解码，Worker 越来越慢；该机制与旧日志中最终在 `pool::zeros`/`Embed::convnext` 分配失败的堆栈相符。
- 修复（`tinyasr/src/session.rs`，补丁 `tools/patches/tinyasr-session-commit.patch`）：句末提交改为在开放词中查找最近一个“已听到足够后续音频且在前后两次重解码中稳定”的句末，不再因为最新句末未就绪而提前返回并跳过后面的 CAP 回退；CAP 到期时即使只有一个词片也强制冻结整个开放区，且该强制切点不携带左上下文，避免跨切点的词片因子词起始时间早于新 `open0` 而被过滤掉。开放区恢复约 20 秒上限，录音过程中持续 commit，时间轴与分段恢复正常。
- 重编单线程 WASM（stable Rust 1.95、`wasm32-unknown-unknown`，与 v1.6.2 相同编译参数）：`tinyasr.wasm` 888,328 字节 / `6963555c6aaf2720409b1b76457e1f27f4788b3d2ac61b2b00aa480ce1a7cb7f`；`tinyasr-relaxed.wasm` 884,414 字节 / `68450da63ff7145c1c41ec8846118ff53c1c1f94dc9559bf3693739e048e1650`。模型、页面、JS 接口、权限、文件转写和自动/手动语言路径不变；未改 `tinyasr-mt*`。
- `tools/e2e_web_test.py` 新增 `run_live_continuous_commit_test`：把中文夹具拼成 60 秒连续语音经 Chrome 虚拟麦克风实时输入，要求录音仍在进行时已出现 `paragraphs>0` 与 `timelineSegments>0`（旧引擎会 0 段）。原 3 个虚拟麦克风语言检测用例及全部文件转写/页面/恢复用例保留通过。
- 验证：JVM 维持 **214 项**；最终 CI 记录、E2E 结果与 APK 校验见 `TEST-REPORT.md` §v1.6.6。真机尚需用 1.6.6 复测长时间连续中文、后台/锁屏与 150% 字体。

## 1.6.5 — 2026-12-29｜自动检测优先与诊断脱敏

**自动模式检测优先（O-03）**
- 首次使用（尚未记住语种，`localStorage` 无 `tinyasr.lang`）且模型为“自动检测”时，不再先下载/加载默认语种模型：先采集并仅在本机缓冲录音音频，由 tinylid 在语音达到 1/2/5/10/20 秒阈值时检测语种；命中后只下载/加载检测到的语言包，再通过 `replay` 回填缓冲音频并继续实时转写，避免错误语种的模型下载与乱码预览。
- 若停止时仍未得到可信语种，则按“最可能检测结果（仅无已保存语种时）/已记住语种/默认语种”回退，加载对应模型并转写全部缓冲音频；增加 `switching`/`confirmed`/`done` 并发保护，避免重复切换或重复转写。
- 已记住语种的自动模式继续即时预加载该语种（快路径）；非自动模式手动选择模型、文件转写/重新转写/分享导入路径不变。
- `tools/web_i18n_en.json` 由 96 增至 97 条（新增独立“正在聆听…”文案替换）；页面契约增至中文 62 必需 + 11 禁止、英文 23 必需；英文自动检测选项仍为 `Auto-detect language`。
- `tools/e2e_web_test.py` 新增 Chrome 虚拟麦克风实时检测用例（O-03）：英文环境 + 中文语音只请求 `zh.tzf.gz` 并得到中文转写；中文环境 + 英文语音只请求 `en-ru-uk.tzf.gz` 并得到英文转写；已保存语种英文环境约 1 秒内预加载 `en-ru-uk.tzf.gz` 并完成转写。既有中英文页 E2E 全部保留通过。
- 补充实测：在 2.2 秒内点“停止”的首次英文录音（中文环境）停止后只下载英文语言包，并在停止后得到 36 字英文转写。

**诊断导出脱敏选项（O-07）**
- 新增纯 Java `DiagnosticRedactor`（59 行）与 20 项 JVM 断言（`DiagnosticPackTest` 30→50，使 JVM 合计 194→214）；“下载诊断”和“分享诊断”的确认框增加“脱敏导出（隐藏设备标识、系统属性及日志中的路径与文件名）”复选框（默认不勾选），确认内容可滚动并使用页内两按钮，150% 字体下复选框与取消/确认按钮完整可见。
- 勾选后：`report.txt` 写入 `Redaction: enabled (...)`，设备厂商/型号/指纹替换为 `<redacted>`，只保留 Android 版本/API 与 WebView 提供方/版本；`tinyasr.log` 隐藏 device/system properties/userAgent/page helper UA、常见绝对路径、content/file URI 与媒体/文档文件名（共享文件名含空格或 Unicode 也可处理）；`page-diagnostic.json` 的 `ua` 替换为 `<redacted>`；`events.jsonl` 不含这些内容而原样保留。诊断包仍为 4 条目。
- 默认（不勾选）导出/分享与引擎错误弹窗“下载诊断包”保持原行为；脱敏为模式匹配的尽力而为（非常规格式的厂商字段或自定义名称可能未识别，且日志细节减少），界面与隐私政策已说明；不新增权限与网络访问。
- 模拟器实测：未脱敏 ZIP 含原始设备型号/指纹/UA/系统属性；脱敏 ZIP（4 条目）含 `Redaction: enabled` 与 `Device: <redacted>`，`report.txt`/`tinyasr.log`/`page-diagnostic.json` 无原始型号、UA、系统属性/路径泄露，`Android: 15 (API 35)` 与模型缓存诊断保留；150% 字体下下载/分享确认框的复选框与按钮完整。
- `UiText` 映射 523→524 条（515→516 条中文文案 + 8 条标点辅助）；`tools/check_apk.py` 必需类新增 `DiagnosticRedactor`。

**验证与限制**
- 自动化：页面契约（中文 108,508 字节 / `d244edd6…`，英文 108,188 字节 / `f8630f88…`）、**214 项 JVM**（`DiagnosticPackTest` 50）、Chrome E2E（含 3 个虚拟麦克风实时用例）、可复现构建与 APK 静态校验（**20 类**、36 条目、7 权限）见 `TEST-REPORT.md` §v1.6.5 与最终校验和。
- 本版未改 WASM 与模型清单；固定模型下载源与 7 项权限不变。
- 真实麦克风首次检测耗时与误判率、真机 150%/横屏确认框、脱敏对真实日志中各种专名/路径的覆盖与真实分享接收方仍待实体设备验证；模拟器 `-no-audio` 无法验证真实麦克风，检测优先以 Chrome 虚拟麦克风（WAV 注入）验证。

## 1.6.4 — 2026-12-29｜结构化阶段日志与英文完整文档

**结构化事件日志与阶段耗时**
- 本机新增 JSON Lines 事件日志 `filesDir/logs/events.jsonl`（约 1 MiB 时轮转至 `events.old.jsonl`），每行为一个 JSON 对象，包含 `ts`、`uptimeMs`、`sinceInitMs`、`kind`、`tag`、`fields`；随“诊断日志 → 清空”清空，不自动上传。
- 记录阶段：`page_ready`（进程内首次页面就绪；`sinceInitMs` 即进程初始化至就绪耗时）、`model_download`（模型文件名、字节数、下载耗时、续传起点）、`model_cache_hit`（模型文件名、字节数）、`model_loaded`（识别 Worker 上报的模型加载文件名与毫秒数）与 `first_text`（实时录音开始至首次出现可见文字/未提交词的毫秒数、语种代码与模型文件名）。任何事件均不包含转写正文、音频、文件内容、位置或联系人。
- 原生新增 `tinyasrAndroid.event(kind, JSON)` 桥（校验受信页面）；`MainActivity` 在首次页面就绪状态上报 `page_ready`；`WebAssetServer` 在缓存命中时记录 `model_cache_hit`，在下载流开始至校验完成后记录 `model_download`。
- 诊断包变为 4 个条目：`report.txt`、`page-diagnostic.json`、`tinyasr.log`、`events.jsonl`；`report.txt` 末尾新增 “Structured events” 段。`DiagnosticPackTest` 增加事件往返、字段/顺序、空事件与压缩性检查（23→**30 项**），JVM 合计 187→**194 项**。

**英文界面内置完整英文文档**
- 仓库新增 `PRIVACY_en.md`、`CHANGES_en.md`、`CHANGELOG_en.md`；`build-apk.ps1` 同步到 `assets/licenses/*_en.md`，`tools/check_apk.py` 校验英文文档已打包、与仓库逐字节一致、无中文字符且当前版本行匹配。
- English 界面下“Privacy policy”“Modification notes”“Version updates”读取英文文档；简体中文界面继续读取中文文档；GPL 与上游第三方声明保持原文。

**150% 字体与横屏**
- 英文自动检测选项缩短为 `Auto-detect language`，避免 150% 字体下被下拉框截断。
- 诊断对话框在竖屏仍保持 300dp 日志区；在横屏/矮屏按可用高度动态收缩日志区（最小 72dp），并用外层 `ScrollView` 在大字体下保持两行按钮可滚动到达。实测 150% 竖屏以及横屏默认/150% 字体下，主界面、菜单与诊断对话框全部按钮可见可点。

**验证与限制**
- 自动化门禁：页面补丁契约（新增 `__tinyasrDiagEvent`、`events` 与首字标记；英文页无 CJK）、**194 项 JVM 断言**（`DiagnosticPackTest` 30、`LogFilterTest` 21、`UiTextTest` 33 等）、中英文页 E2E、可复现构建与 APK 静态校验。
- 模拟器实测（Android 15 ATD，调试构建用于 CDP 验证后已删除；最终非调试 APK 重新验证）：真实下载 `en-ru-uk.tzf.gz` 生成 `model_download`（33,400,935 字节，约 7 秒）与 `model_loaded`（406 ms）；启动产生 `page_ready` 与基础组件 `model_cache_hit`；通过页面钩子触发 `first_text`（1238 ms，仅验证 JS 钩子路径）；从界面“下载诊断”得到含 `events.jsonl` 的四条目 ZIP，31 行事件均为合法 JSON。英文界面下三份英文文档均可打开。
- 真机 `-no-audio` 模拟器无法验证真实麦克风的首字延迟；真实 TalkBack、系统通知设置、分享接收方与真机 150%/小屏仍见 `DEVICE-VALIDATION.md`（62 项，均待实体设备执行）。

## 1.6.3 — 2026-12-29｜无障碍与诊断增强

**诊断日志搜索 / 筛选 / 分享**
- 诊断日志对话框新增搜索框：支持普通关键词（不区分大小写）、`tag:engine` / `level:error` 等条件，多个条件同时满足（AND）；堆栈续行归属其日志条目，匹配时保留完整堆栈。顶部实时显示“共 N 条日志”或“匹配 M / N 条日志”。
- 新增纯 Java `LogFilter`（128 行）与 `LogFilterTest` 21 项 JVM 断言；JVM 总数 166→**187 项**。
- 日志区域增大（固定 300dp 高度），按钮改为两行三列：“复制 / 下载诊断 / 分享诊断”与“清空 / 关于 / 关闭”；“复制”复制当前筛选结果，下载/分享始终为完整诊断包。
- 新增“分享诊断”确认框与系统分享面板：将诊断 ZIP 写入应用缓存 `cache/diagnostics/`，通过扩展后的只读 `RecordingProvider`（`/diagnostics/<file>`，`application/zip`）以临时 URI 授权分享；分享后临时文件由系统缓存清理，不新增权限。
- 诊断包内容与 v1.6.2 相同（`report.txt`、`page-diagnostic.json`、`tinyasr.log`），仍不包含转写正文、录音音频、文件内容、位置或联系人。

**通知权限状态入口**
- “录制与后台设置”改为列表式对话框：显示后台录音策略（✓ 标记当前选择）、**通知权限状态**（Android 13+ 显示“已允许 / 未允许”，Android 12 及以下显示“无需授权”）与“录音文件设置…”。
- 点按通知权限行：已允许则打开系统应用通知设置；未允许则发起运行时通知权限请求；永久拒绝后由系统回调显示“通知权限未允许”说明并提供“通知设置”入口（ATD 模拟器无系统设置应用时回退提示，真机可打开）。
- 未新增权限；仍为 7 项权限。

**无障碍与大字体适配**
- 主界面底部按钮最小高度 48dp，高度随内容增长，允许两行并自动调整字号（10–14sp）；菜单按钮 9–13sp 自适应；标题设为无障碍标题，WebView 与加载进度补充 `contentDescription`（中英文资源同步）。
- 诊断对话框按钮最小 48dp、自适应字号（9–13sp、最多两行），搜索框在 200% 字体下提示换行完整显示，结果数量使用 `ACCESSIBILITY_LIVE_REGION_POLITE` 供 TalkBack 播报。
- 模拟器验证默认字体与 200% 字体：主界面与诊断对话框按钮/搜索框文字完整、无截断；可点击控件满足 48dp 目标。真机 TalkBack 全流程仍待实体设备验证。

**英文页面自动 E2E**
- `tools/e2e_web_test.py` 在原有中文页/中英文转写测试后加载 `index_en.html`：校验英文标题/按钮/自动检测选项/钩子，上传英文 TTS 完成 97 字/3 句转写与时间轴，校验诊断快照仅含计数，模拟引擎错误恢复后再次转写成功。

**未变更**
- WASM（仍为 v1.6.2 带 `overdue` 上限的重编版本）、模型清单、页面 HTML/英文页字节均未改动；`server` 仍只读。

**验证与限制**
- 最终 `tools/ci.ps1 -CheckRepro` 通过（见 `TEST-REPORT.md` §v1.6.3 与最终校验和）；APK 大小与 SHA-256 见 `README.md` / `TEST-REPORT.md`。
- 模拟器（Android 15 ATD，WebView 124，系统设置与 TalkBack 服务缺失）：验证中文/英文诊断对话布局、`tag:app` 与 `level:error` 筛选、分享触发系统分享选择器、通知权限允许/未允许状态与运行时权限请求、默认与 200% 字体布局。
- 英文完整文档（`PRIVACY.md` / `CHANGELOG.md` / `CHANGES.md` 正文）仍为中文（Known limitation）；结构化 JSON lines 日志与真实设备 TalkBack/系统设置跳转留待后续。

## 1.6.2 — 2026-12-29｜修复长录音 WASM 崩溃，新增诊断包下载

**修复：长中文录音引擎崩溃（RuntimeError: unreachable / capacity_overflow）**
- 根因：上游 `Session` 的未提交区在慢设备上会无界增长（dkaraush/tinyasr issue #72）：解码耗时增加使重解码间隔 `gap` 增大，未提交音频在等待期间继续累积，最终在 WASM 编码器 `pool::zeros` 触发容量溢出。中文连续语音/较少停顿与移动端较慢解码会放大该问题。
- 在引擎 `src/session.rs` 应用上游 issue #72 建议的 overdue 上限：未提交区达到 CAP（20 秒）且距上次重解码新增音频达 CAP/4（5 秒）时不再等待 `gap`，强制重解码并让 `commit` 切回。补丁见 `tools/patches/tinyasr-session-overdue.patch`。
- 重新构建单线程 WASM：`tinyasr.wasm` 888,359 字节 / `695bb665c40e18a30579fcbe01fa753fda687ef22933d332fdd4cddfb3967df5`；`tinyasr-relaxed.wasm` 884,445 字节 / `bda9254db19b906ba47c950614d88dbb570094cb3e3a6da029bf3a999e2bfc67`（原 885,977 / 881,201 字节）。模型文件、JS 接口与输出格式未变。

**修复：引擎出错后的页面状态**
- Worker `error` 消息或未捕获错误时：保留已识别文字并结束“识别中”，停止录音计时，释放麦克风（含原生 AudioRecord 回退桥），复位录音按钮与录音中标记；终止损坏的 Worker，并在当前页面自动重建新 Worker（重新加载 WASM/VAD/tinypar，模型按需重新加载）。恢复后提示“识别引擎已恢复，已保留已识别的文字。请重新开始录音或选择文件。”
- 录音中出错时自动把本次录音/转写交给原生自动保存流程（若用户开启了“自动保存录音”）；页面保存按钮仍可用，已识别文字不会因崩溃丢失。
- 新增页面测试钩子 `window.__tinyasrDiagnosticSnapshot`、`window.__tinyasrGetDiagnosticEncoded`、`window.__tinyasrSimulateEngineError`。

**新增：日志搜集与诊断包下载**
- 诊断日志对话框“保存”改为“下载诊断”，点击后先生成 `tinyasr-diagnostics-YYYYMMDD-HHmmss.zip` 并保存到 `下载/TinyASR/`（Android 10+ 通过 MediaStore，无需存储权限；旧版本或失败时回退应用外部/内部目录）。
- 诊断包包含：`report.txt`（App 版本/包名、设备厂商/型号、Android 版本、WebView 版本、语言、麦克风权限、RAM、应用状态、页面诊断 JSON 与完整日志）、`page-diagnostic.json`（页面就绪状态、引擎/恢复次数、录音秒数与音频采样数、转写字数、时间轴段数、最近错误堆栈、Worker WASM 内存字节数等；不含转写正文与音频）、`tinyasr.log`（完整应用日志）。
- 引擎出错时原生弹出“识别引擎出错”摘要，提供一键“下载诊断包”；页面通过新的 JS 桥 `onEngineError(message, wasRecording)` 上报。
- 新增纯 Java `DiagnosticPack` 打包实现与 `DiagnosticPackTest` 23 项 JVM 断言；JVM 总数 143→166。
- 诊断包与日志不包含转写正文、录音音频、文件内容、位置或联系人；包含设备与使用状态信息，保存/分享前由用户确认。

**界面与文档**
- 新增中英文文案同步生成；英文页面（`index_en.html`）与中文页面由同一上游页面及补丁生成；`UiText` 映射表 482→497 条（489 条中文文案 + 8 条标点辅助）。

**验证与限制**
- 最终 `tools/ci.ps1 -CheckRepro` 通过（退出码 0）：`PATCH_TEST_OK`（中文页 105,698 字节 / 10904376…，50 必需 + 10 禁止；英文页 105,399 字节 / c007d203…，18 标记无 CJK、96 条替换；原生映射 497 条）、JVM **166 项**断言（含 `DiagnosticPackTest` 23、`UiTextTest` 33）、`E2E_OK`（真实 WASM 转写 + 诊断快照 + 模拟引擎错误恢复后再次转写成功）、`REPRODUCIBLE_OK`、`APK_CHECK_OK`（33 条目、7 权限、18 类、包内页面/文档一致）。最终 APK 的字节数与 SHA-256 见 `README.md` 与 `TEST-REPORT.md`（`APK_CHECK_OK` 校验通过）。
- 模拟器（Android 15 ATD，WebView 124）：中英文“下载诊断”生成 ZIP 到“下载/TinyASR/”（8–10 KiB，含 `report.txt`/`page-diagnostic.json`/`tinyasr.log`，解包与日志核对通过）；用调试构建（仅额外启用 `android:debuggable`，已删除）经 WebView CDP 触发引擎错误，验证页面自动重建恢复、原生中英文错误摘要与一键“下载诊断包”，生成的 ZIP 含 `lastError` 与 `recoveryCount=1`；最终非调试 APK 再次验证版本、英文/中文菜单与诊断下载。因模拟器 `-no-audio`，真实长录音稳定性与真实麦克风释放/自动保存仍待真机 D-E1/D-E2。
- 详见 `TEST-REPORT.md` 的 v1.6.2 段；真机 57 项见 `DEVICE-VALIDATION.md`。
- 上游 issue #72 的修复目前为本地补丁，并非上游合并版本；上游后续若合并，应以正式版本替换。
- 长录音修复针对“未提交区无界增长”这一根因；若设备持续慢于实时，仍可能积压音频，但内存/解码长度受 CAP 约束；极慢设备仍可能因内存不足中止，需反馈诊断包。

## 1.6.1 — 2026-12-29｜界面多语言自动检测（简体中文 / English）

**新增：界面语言自动检测（跟随系统）**
- 启动或重载界面时读取系统语言：简体中文系统（`zh*`）显示中文界面；其他系统语言（如 `en-US`、`ja`、`fr`）自动使用 **English** 界面。
- 原生界面（菜单、对话框、Toast、通知、下载/后台服务、提示与状态）、Android 字符串资源（`values-en/strings.xml`）与 WebView 页面同步切换语言；新增 `UiText` / `UiLocale` 与 482 条原生映射（474 条中文文案 + 8 条标点辅助；`tools/ui_i18n_en.json`、`tools/gen_ui_text.py` 生成 `UiText.java`），并同步处理中文标点拼接（`（`/`）`/`。`/`：`等），避免英文界面出现中文标点或粘连。
- 新增英文页面 `assets/web/index_en.html`：与中文页来自同一上游页面及补丁，由 `tools/web_i18n_en.json`（92 条替换）在生成时转换；英文页无中文残留，功能钩子、CSP、时间轴、字幕、识别上下文、错误响应体与下载状态与中文页一致。`WebAssetServer` 按当前界面语言提供 `index.html` 或 `index_en.html`；中文页字节不变。
- 未新增权限、未新增网络访问、未修改 WASM 与模型；界面语言选择不影响模型缓存、录音、字幕与识别结果。

**新增：手动切换界面语言**
- 菜单新增“界面语言（跟随系统 / 简体中文 / English）”：默认“跟随系统”；选择“简体中文”或“English”后写入本机 SharedPreferences `settings` 的 `ui_language` 并重新加载界面与页面；选择“跟随系统”恢复自动检测。
- 切换前弹出确认，提示会重新加载界面且当前页面未保存的转写文字会丢失；录音中、重新转写中或模型下载进行中禁止切换并提示先结束。
- 手动选择优先于系统语言；切换语言保留模型缓存、设置、已保存录音、识别上下文等数据。

**修复**
- 首次安装时模型缓存目录尚未创建，`StatFs` 空间预检会被跳过；现在预检前先确保目录存在，首次下载也会执行剩余空间检查。

**测试与构建**
- 新增 `UiTextTest` 33 项 JVM 断言（系统语言解析、显式偏好覆盖、未知/空语言回退、关键英文文案、占位符与格式化、语言状态切换）；JVM 总数 110→**143 项**。
- `tools/test_web_patch.py`：中文页契约保持 40 必需 + 9 禁止；新增英文页确定性/与仓库一致/14 个英文标记/无 CJK 检查、92 条英文替换与 482 条原生字典（474 条中文文案 + 8 条标点）覆盖/全部中文 Java 字面量已包裹/格式占位符一致检查；中英文页均执行脚本语法检查（各 6 个脚本块）。
- `tools/check_apk.py`：必需资产新增 `assets/web/index_en.html`，必需类新增 `UiText`、`UiLocale`，并核对包内英文页与仓库一致、无 CJK。
- 模拟器（Android 15 ATD、`-no-audio`）：系统 `en-US` + 默认“跟随系统”首次启动自动显示 English 引导与主界面；系统 `zh-CN` + “跟随系统”显示中文界面；菜单“Language”手动切换 English/简体中文后界面与页面同步重载并记录 `interface language changed to …`；英文界面下分享导入 17.3 秒英文 TTS WAV，自动检测 English（81%）、下载并校验 `en-ru-uk.tzf.gz`（33,400,935 字节），英文时间轴结果 239 字 / 4 句（`Done (English): about 6.8× faster…`）；英文 Downloads & cache、Recordings、Recognition context、Diagnostic log、Open-source licenses、Features & updates 等对话框无未翻译中文；检查 `UiTextTest`、`PATCH_TEST_OK`、`JAVA_TESTS_OK`、`E2E_OK`、`APK_CHECK_OK`、`REPRODUCIBLE_OK` 结果见 `TEST-REPORT.md`。
- 中文界面回归：切换中文后的主界面与 v1.6.0 中文页面字节一致；中文页 `PATCH_TEST_OK`；模型/下载/转写流程沿用回归结果。

**限制**
- 界面支持简体中文与 English；其他系统语言统一回退 English，不提供其他界面翻译。
- English 界面下内置的完整文档（`PRIVACY.md`、`CHANGELOG.md`、`CHANGES.md` 与许可通知正文）仍为中文/上游原文；界面中的隐私摘要、菜单、对话框与功能列表已英文显示。
- 切换语言会重载页面并丢失当前页面未保存的转写；录音、重新转写或下载进行中不允许切换。
- 真机系统语言切换、各厂商 ROM 语言区域、英文界面完整流程与英文文档需求尚待验证（`DEVICE-VALIDATION.md` 新增 D-I1～D-I5）。

## 1.6.0 — 2026-12-29｜下载与首启体验

**新增：下载通知（dataSync 前台服务）**
- 模型/组件下载期间启动 `DownloadService`（`foregroundServiceType="dataSync"`），通知栏持续显示下载进度（单文件显示文件名与 MiB/百分比，多文件聚合），提供“暂停 / 继续 / 取消下载”动作，点击通知返回应用。下载完成、失败或取消后通知与前台服务自动结束。
- 下载期间切到后台不再暂停页面（WebView 保持读取 fetch 响应），由前台服务保持进程；新增权限 **`FOREGROUND_SERVICE_DATA_SYNC`**（仅下载通知使用），首次下载且尚未授予通知权限时会请求 `POST_NOTIFICATIONS`（Android 13+）；拒绝通知权限时下载仍可继续，只是不显示通知。
- 通知动作与应用内“下载与缓存”使用同一套暂停/继续/取消实现，不新增网络目的地。

**新增：下载暂停 / 继续**
- 下载管理器中每个活动任务新增“暂停 / 继续”按钮；`WebAssetServer` 新增 `PAUSED` 状态与 `pauseDownload()` / `resumeDownload()` / `isPaused()` / `hasActiveDownloads()`。
- 暂停时停止读取/写入但保留上游连接与 `.part` 文件，进度在暂停期间保持不变；继续后按同一连接恢复；取消/断线仍保留 `.part` 以便断点续传。

**新增：下载前剩余空间检查与可读错误**
- 开始网络下载前用 `StatFs` 检查模型缓存分区可用空间：至少需要“文件大小 + 16 MiB”安全余量；不足时返回 HTTP 507、记录日志并显示中文提示“存储空间不足…请清理存储后重试”，页面不再继续后续无效请求。
- 页面 `fetchModelFile` 优先读取 `.gz` 请求的错误响应体（非 404 不再回退请求未打包的明文模型）；服务端无网络、仅 Wi‑Fi、缓存清理中、取消、一般下载失败等错误改为中文可读文案；模型下载失败提示对存储/无网络/Wi‑Fi/取消类错误不再追加“请检查网络后重试”。

**新增：首启失败页与三步引导**
- 页面启动失败或模型下载失败时，原生弹出“首次准备未完成 / 模型、组件准备失败”对话框：显示错误信息与操作建议，按钮为 **重试**（重新加载页面）、**网络设置**（打开系统无线设置）、**离线说明**（首次准备、下载与存储、离线使用与隐私说明）。
- 首启引导改为 **3 步**：① 准备模型/网络/存储与下载管理；② 麦克风权限与 WebView/原生采集回退；③ 开始使用、分享导入、隐私与后台策略；支持“下一步 / 跳过 / 完成”，完成后可“查看功能清单”；仅在首次未完成时显示。
- 相同失败在 15 秒内去重，避免状态刷新导致重复弹窗。

**测试与构建**
- JVM 断言保持 **110 项**；页面契约 40 个必需标记 + 9 个禁止标记，页面 93,148 字节；E2E 原有断言通过。
- 模拟器（Android 15 ATD、真实软件下载）：
  - 下载 `en-ru-uk.tzf.gz`（33,400,935 字节）时通知栏出现 `正在下载模型`，进度 7% → 94%，动作“暂停 / 取消下载”；暂停后通知文本保留进度并变为“继续 / 取消下载”；继续后到达 100%，`model cached and verified`，通知与服务自动移除。
  - 应用内下载管理器“暂停 → 已暂停 1.8/31.9 MiB（3 秒不变）→ 继续 → 100% 完成”通过。
  - 清空应用数据并断网启动：出现“首次准备未完成”失败页，错误详情显示“启动失败：当前无网络连接，无法下载模型（silero_vad.onnx.gz）；请联网后重试…”；“离线说明”与三步引导正常显示/推进（1/3→2/3→3/3→完成）。
  - 恢复 Wi‑Fi 后点失败页“重试”：页面重新加载，基础组件下载（`silero_vad.onnx.gz`、`tinylid.bin.gz` 校验通过）到“准备就绪”，通知与服务在完成后消失。
- 真机项见 `DEVICE-VALIDATION.md`（新增下载通知/暂停/存储不足/首启失败页等）。

**限制**
- 下载暂停保持上游连接；若暂停期间网络中断/连接超时，继续可能失败，需要重新发起（保留 `.part` 会尽量续传）。
- 前台服务受系统后台启动限制；应用被强停/进程被杀后下载中断，需要重新发起；“重试”会重新加载页面（当前未保存的页面结果会丢失，失败场景多为准备阶段）。
- 通知动作针对全部活动下载（聚合暂停/继续/取消），不支持从通知单独操作某一个文件。
- 剩余空间检查不包含系统保留空间变化，仅按检查时可用字节判断；页面错误详情可能含英文技术信息。
- 真机实际通知权限流程、后台下载与存储不足等场景尚未在实体机验证。

## 1.5.1 — 2026-12-29｜热词 / 上下文偏置

**新增：识别上下文（热词 / 术语）**
- 菜单 →“识别上下文（热词 / 术语）”：可填**关键词 / 人名 / 术语**（最高优先级）、**补充说明**、**相关文本**，以及**偏置强度 0.5–3.0**（默认 1.5）。仅保存在本机 SharedPreferences，并只传给本机 WASM 引擎，不上传；空内容不启用偏置。
- 对话框显示本机处理说明；保存后菜单项显示“· 已设置”；支持“清空已保存”；强度为空/非数字/越界时提示“偏置强度请输入 0.5–3.0 之间的数字”且不关闭对话框。
- 文本上限：关键词 2,000 字符、补充说明与相关文本各 10,000 字符（输入框限制并在读取时再次截断/trim）；强度越界回退默认 1.5。
- 生效时机：下一次录音开始（start）、自动检测切换语言后的重放（replay）、文件转写 / 分享导入 / 重新转写（file）。正在进行的会话不会被改变。

**引擎接入（页面/Worker 补丁，不改 WASM 二进制）**
- Worker 在 `newSession()`（start 与 replay）和 `tinyasr_file_new()`（file）之后立即调用 `tinyasr_session_set_context` / `tinyasr_file_set_context`；三个字符串以 UTF-8 临时 C 字符串传入并在 `finally` 释放，空字段传 NULL，score=0 使用引擎默认值。
- 页面 helper 新增 `__tinyasrGetContext()` / `__tinyasrSetContext()`（测试注入用）；应用内通过 JS 桥 `tinyasrAndroid.getRecognitionContext()` 实时读取原生设置，随 `worker.postMessage` 的 `start`/`replay`/`file` 消息附带 `context`。
- Worker 应用上下文后回传 `{type:"context", kind, titleChars, descriptionChars, captionChars, score}`；页面记录 `window.__tinyasrLastContext` 并写诊断日志。**日志只记录字段字符数与强度，不记录上下文正文**。

**测试与构建**
- `tools/test_web_patch.py` 必需标记 35→39（新增 `__tinyasrGetContext`、`__tinyasrSetContext`、`tinyasr_file_set_context`、`tinyasr_session_set_context`）；页面 92,748 字节。
- Chrome E2E：设置标题 10 字 / 说明 8 字 / 相关文本 8 字 / score=2.0；中英文文件转写后断言 Worker 以 `kind=file` 应用；直接向 Worker 发 `start` 与 `replay`（空 chunks + finish）断言以 `kind=session` 应用（真实 WASM set_context 调用）；清空后返回默认空上下文。既有时间轴/自动滚动/`last-transcription`/`error` 断言保留。
- JVM 断言保持 **110 项**（本轮无新增纯 JVM 逻辑）。
- 模拟器（Android 15 ATD、`-no-audio`）：菜单与对话框、非法强度 `9.0` 被拒且对话框保留、保存后菜单显示“已设置”、重启/覆盖安装后字段持久化；分享导入真实 TTS WAV 时日志 `[ctx] page read recognition context; titleChars=18, descriptionChars=19, captionChars=13, score=2.0` 与 `[context] engine applied; kind=file, … score=2`；清空后菜单恢复无后缀。
- 真机项见 DEVICE-VALIDATION.md（含识别上下文 4 项）；**偏置对实际识别准确率的增益需用专名样本人工对比**，当前只验证“传参正确、WASM 调用成功、无上下文结果不变”。

**限制**
- 上下文在会话/文件创建时应用：修改后对下一次录音、语言切换重放、文件转写/重新转写生效，不会改变正在进行的会话。
- 上下文文本上限与偏置强度范围由应用限制；引擎会自动过滤单 BPE 片段的常用词；不保证所有专名都能纠正。
- 识别上下文只保存在本机应用设置，不随录音文件导出，不参与任何网络请求；清空后即不启用偏置。

## 1.5.0 — 2026-12-29｜语音记录工作台

**新增：转写版本（录音元数据 schema 2）**
- 每条录音可保留最近 **10** 个转写版本：`revisions` 数组保存 `id / createdAt / source / lang / transcript / segments`，`current` 指向当前版本；顶层 `transcript` / `segments` 始终镜像当前版本，旧版 1.4.x 的读取与 `.txt` 分享保持兼容。
- 旧版 schema 1 元数据（没有 `revisions`）自动视为 1 个“录音时转写”版本；新增版本或切换版本时无损迁移并写回 schema 2。没有转写内容的录音不生成版本。
- 重命名只更新 `name`，不再重建元数据，因此转写版本不会丢失。

**新增：重新转写已保存 WAV（录音库 → 重新转写（WAV））**
- 确认后把 WAV 复制到缓存 `shared_import.dat`，复用内置页面的 `/shared/import` 与当前页面选择的语言/模型设置，在本机重新识别；完成后作为新版本（`source=retranscribe`）追加，旧版本与音频保留。
- 不可取消进度框；轮询页面结果状态（busy/done/error）；成功提示句数与字数。静音/无文字、解码失败、180 秒超时、保存失败都会给出提示且不修改旧版本。
- 当前页面原有的转写结果会被本次重新转写替换（确认框已说明）；正在录音时不允许重新转写；退出页面会关闭进度框、停止轮询；重新转写期间切到后台不会暂停页面。

**新增：转写版本管理**
- 录音库操作新增“转写版本（N）”：列表显示 `● 当前` / `○`、时间、来源（录音时转写 / 重新转写）、语种、字数与句数；点击其他版本可切换为当前版本，录音库、字幕导出与 `.txt` 分享随当前版本更新。
- 多于 1 个版本时可“删除旧版本（保留当前）”，确认后仅保留当前版本并把它变为唯一版本；音频不受影响。

**新增：批量字幕与合并字幕**
- “时间轴”菜单新增“导出全部片段字幕 ZIP”：每个非空片段生成 `part-NN.srt` 与 `part-NN.vtt`，并附 `README.txt`，写入“下载/TinyASR/”。
- 新增“导出合并字幕 SRT（按片段顺序累加）”：按片段顺序把后续片段整体平移到前一片段结束位置 + 500 ms，生成一个连续编号的 SRT。
- “时间轴”菜单现为 6 项；录音库字幕菜单现为 4 项（新增“分享字幕…”入口）。

**新增：字幕文件分享**
- “分享字幕…”支持：分享 SRT/VTT 文本、分享 `.srt`/`.vtt` 文件。文件写入应用缓存 `cache/subtitles/`，通过只读 ContentProvider 的新路径 `content://com.tinyasr.mobile.files/subtitles/<name>` 以 `EXTRA_STREAM` + 临时读取授权分享；MIME 为 `application/x-subrip` / `text/vtt`。
- `RecordingProvider` 保留 `/recordings/` 路径，并只提供 `recordings`、`subtitles` 两个目录下的单层普通文件，拒绝路径穿越；**未新增任何权限**。

**页面钩子（原生重新转写依赖）**
- 文件转写开始/完成/出错时维护 `window.__tinyasrLastTranscription`（`state=busy|done|error`，完成时含 `lang / text / timeline`，出错时含 `error`），并暴露 `window.__tinyasrGetLastTranscriptionEncoded()`（`encodeURIComponent(JSON)`）。`CHANGES.md` 同步记录。

**测试与构建**
- JVM 断言 **110 项**：`SubtitleTest` 40 项（新增 `mergeWithOffsets` 9 项：偏移、gap=0、空段跳过、null、单段、合并 SRT/VTT 时间戳）。
- Chrome E2E 新增：文件转写完成后的 `last-transcription` 状态与正文/时间轴一致性；不可解码文件进入 `state=error`。
- 构建默认 1.5.0 / 11；生成页面 90,289 字节；`tools/ci.ps1 -CheckRepro` 连续两次构建哈希一致（结果见 TEST-REPORT）。
- 模拟器验证与真机待办见 TEST-REPORT / DEVICE-VALIDATION（当前环境无实体设备，真机项仍为待验证）。

**限制**
- 重新转写使用当前页面的语言/模型设置，并替换页面当前结果；已保存录音的旧版本不受影响。
- 合并 SRT 按片段顺序累加（固定 500 ms 间隔），不做静音检测对齐；仅作用于页面时间轴，不写入录音文件。
- 每个版本正文最多 200,000 字符、时间轴最多 4,000 条；超过 10 个版本时从最旧的开始丢弃；重新转写超时 180 秒。
- 字幕文件分享实际可用的接收应用取决于设备已安装应用；ZIP 每个非空片段都同时包含 SRT 与 VTT。

## 1.4.3 — 2026-12-29｜发布工程与验证门禁

**本版无用户界面/功能改动；代码与 1.4.2 相同，新增可重复的发布门禁并修复构建不可复现问题。**

**新增：一条命令的发布门禁（`tools/ci.ps1`）**
- 依次执行：Web 补丁契约测试 → JVM 单测 + 模型清单一致性 → 主机 E2E（可 `-SkipE2e`）→ APK 构建（可 `-SkipBuild`）→ APK 静态校验（可 `-SkipApkCheck`）；`-CheckRepro` 会连续构建两次并要求各阶段产物与最终 APK 哈希一致。全部通过输出 `CI_OK ...`。
- 版本号默认值自动从 `build-apk.ps1` 读取（`-VersionName/-VersionCode` 可覆盖）；E2E 需要模型目录（`-ModelsDir`，默认 `..\tinyasr\models`）。

**新增：Web 补丁契约测试（`tools/test_web_patch.py`；`prepare_web_assets.py` 支持 `--src/--out`）**
- 若上游页面存在：在临时目录生成两次并验证字节级一致，再与仓库 `assets/web/index.html` 比对（页面过期/补丁变化会失败）；上游目录不存在时退化为检查已提交页面。
- 断言 30+ 个必需标记（CSP、中文化、各 `__tinyasr*` helper、`onRecordingStopped`、时间轴渲染与自动滚动标记、`#out/#player/#status/#recState/#resultInfo/#charCount/#save`、隐藏保存按钮与 CSS）；禁止残留的上游英文占位与 Service Worker 注册；有 Node 时对 6 个脚本块执行 `node --check`。
- 成功输出 `PATCH_TEST_OK page_sha256=...`，失败 `PATCH_TEST_FAILED (...)`。

**新增：APK 发布校验（`tools/check_apk.py`）**
- 校验包名 `com.tinyasr.mobile`、versionName/versionCode、targetSdk 35、**精确权限集合**（任何权限变化必须同步脚本与文档）、`RecordingProvider`（按 provider 块检查 name/authority/grantUriPermissions，且未导出）、`apksigner` v2+v3 与签名证书指纹、`zipalign -c -p 4`、ZIP 无模型文件、必需资产、`classes.dex` 必需类、包内页面/模型清单/5 份许可文档与仓库一致、包内 CHANGELOG 当前版本行与版本参数一致。
- 成功输出 `APK_CHECK_OK apk=... size=... sha256=...`。

**可复现构建（N-01 修复）**
- 原因：`aapt2` 资产条目本来就使用 1980-01-01 固定时间戳且构建确定性；但 `tools/package_apk.py` 用 `zipfile.write($dex)` 写入 `classes.dex`，把 `.dex` 文件的当前 mtime 写进 ZIP 头，导致每次构建字节不同。
- 修复：写入 `classes.dex` 时使用固定时间戳 1980-01-01 与稳定的属性。当前签名密钥为 RSA/SHA-384（PKCS#1 v1.5 确定性），因此签名后的 APK 也可复现。
- 实测：同一份 1.4.2 源码连续两次构建，`app-unsigned.apk`、`app-with-dex.apk`、`app-aligned.apk`、`classes.dex` 与最终签名 APK 全部哈希一致（`a33a99b6…`）；v1.4.3 最终构建由 `ci.ps1 -CheckRepro` 连续构建两次验证一致（结果见 TEST-REPORT）。注意：若未来改用 ECDSA/DSA 签名密钥，APK 字节可能随签名随机数变化。

**新增：真机验证清单（`DEVICE-VALIDATION.md`）**
- 覆盖真实麦克风（中/英文）、真实语音自动保存（`.json` 含 `transcript`/`segments`）、MediaPlayer 实际出声与音频路由、后台继续录音与通知、分享到第三方、Android 8–9 导出回退、鸿蒙/卓易通原生回退、无障碍与大字体等，共 30 项，附记录模板。当前环境无实体设备，状态为“待验证”。

**归档说明**
- v1.4.2 原始交付 APK（SHA-256 `108ed6b4…`）在本轮可复现性实验的等源重建中被覆盖且无法恢复；`dist/old/TinyASR-Android-1.4.2.apk` 为修复打包时间戳后由同一 1.4.2 源码重建的可复现版本（SHA-256 `a33a99b6…`），功能与 1.4.2 相同。请使用 v1.4.3。

## 1.4.2 — 2026-12-29｜录音库内置播放器与体验打磨

**新增：录音库内置播放器（“播放 / 时间轴”）**
- 用系统 `MediaPlayer` 直接播放保存的 WAV，不再依赖第三方播放器：播放 / 暂停 / 重新播放、进度条拖动、`当前时间 / 总时长`（`mm:ss`），播放结束后按钮变为“重新播放”。
- 有 `segments` 的录音显示逐句时间轴（`00:01 – 00:03  文本`）：点击句子跳到该句起点并播放；播放中高亮当前句并自动滚动到可见位置。
- 旧版录音（无时间轴数据）显示说明文字，仍可播放、暂停与拖动进度。
- 关闭对话框释放播放器；应用切到后台自动暂停；退出页面时释放，不会在后台继续播放。
- 诊断日志 `[rec] player …` 记录打开（文件、句数、真实时长、`via=MediaPlayer`）、播放/暂停位置、句子跳转（行号与毫秒）、当前句切换与播放完成。

**新增：字幕文本分享**
- 转写时间轴菜单与录音库字幕菜单新增“分享 SRT 字幕文本 / 分享 VTT 字幕文本”：通过系统分享面板以纯文本（`EXTRA_TEXT` + 文件名主题）发送给所选应用，无需文件或额外权限。

**新增：主界面底部“时间轴”按钮**
- 底部操作栏变为：**复制转写 / 编辑·粘贴 / 时间轴 / 模型缓存**；点“时间轴”直接打开“转写时间轴”菜单（菜单入口保留）。

**改进**
- 转写结果播放时，当前句除高亮外还会自动滚动到结果区可见范围（手动滚动后仍跟随当前句）；Chrome E2E 中英文均已验证（英文 `scrollTop=106`、中文 `48`，当前句进入 120px 测试视口）。
- 录音库操作“播放”更名为“播放 / 时间轴”；字幕菜单扩展为 5 项：复制带时间轴文本 / 导出 SRT / 导出 VTT / 分享 SRT / 分享 VTT。
- 内置播放器准备失败时释放 `MediaPlayer` 资源并关闭对话框，提示可导出后用其他应用播放。

**说明**
- 构建脚本默认版本升至 1.4.2 / 9；JVM 断言保持 **101 项**（本轮未新增纯计算逻辑）+ 模型清单检查；E2E 增加“播放自动滚动当前句”断言。`PRIVACY.md`、`CHANGES.md` 同步更新。
- 模拟器 `-no-audio` 没有实际声音输出：设备验证的是 `MediaPlayer` 的真实时长（22,080 ms / 26,304 ms）、位置推进、跳句 seek（1,500 ms）、暂停/续播与完成；实际听感与真机“真实录音→时间轴→内置播放”仍建议在实体机确认。

## 1.4.1 — 2026-12-29｜转写时间轴与字幕导出

**新增：转写结果时间轴（不再只是纯文本）**
- 转写结果按句/停顿分段展示：每句左侧显示“开始 → 结束”时间（`mm:ss`，超过 1 小时为 `h:mm:ss`），点击时间按钮即从该句起点回放；点击任意词仍可从该词播放。
- 每个片段带标题栏（片段序号、起止时间、句数）；多段录音/文件分段展示，片段间用虚线分隔。
- 识别中（尚未提交）的文字显示为独立的“识别中”行并带光标动画，提交后并入对应句子。
- 播放时高亮当前句，同时保留当前词高亮；深色模式与窄屏自适应。
- 结果标题栏新增“时间轴 · 点击时间回放”提示；“复制转写”纯文本、编辑/粘贴、字数统计保持原有行为。

**新增：“转写时间轴”菜单（菜单 → 转写时间轴）**
- 显示总句数与片段数，提供：
  - **复制带时间轴文本**（全部片段；每句 `[mm:ss - mm:ss] 文本`，片段之间空行）；
  - **导出 SRT 字幕**、**导出 VTT 字幕**（当前片段/最后一段，毫秒精度，分别带序号与 `WEBVTT` 头）。
- 字幕写入“下载/TinyASR/”（Android 10+ 经 MediaStore，不新增权限；Android 8–9 回退到应用专属外部目录）；VTT 自动转义 `& < >`。
- 没有转写内容时提示先录音或导入音频。

**新增：录音库字幕**
- 保存录音时把该录音的时间轴（`segments`: `startMs/endMs/text`）一并写入同名 `.json`；录音列表显示“含转写/时间轴”。
- 录音条目新增“导出字幕（SRT / VTT）”：可复制带时间轴文本或导出为 `下载/TinyASR/<录音显示名>.srt|.vtt`，时间与保存的 WAV 对齐。
- 重命名保留 `segments`；旧版（1.4.0 及更早）保存的录音没有时间轴数据，不显示该操作。
- 删除录音仍会同时删除 `.json`；已导出的字幕副本需自行删除。

**新增：自动化测试与 E2E**
- `SubtitleTest`（31 项断言）：`mm:ss`/`h:mm:ss`、SRT/VTT 毫秒时间戳、单条时长下限、负值归零、带时间轴文本格式、SRT 编号/空条跳过/多行/不转义、VTT 头/转义/空输入等。
- JVM 断言合计 **101 项**（重采样 9 + 续传 23 + 淘汰 8 + 录音命名 30 + 字幕格式化 31）+ `MANIFEST_CHECK_OK`。
- 主机 Playwright E2E 增加时间轴断言：英文 3 句、中文 2 句；时间标签格式、分句文字属于转写、点击时间标签跳转并高亮当前句、“识别中”行、录音时间轴 helper；`E2E_OK`。

**说明**
- 构建脚本默认版本升至 1.4.1 / 8；`PRIVACY.md`、`CHANGES.md` 同步更新。
- 模拟器为静音采集：真机上“录音→带时间轴转写→自动保存 segments”的完整链路尚未在实体机验证（页面时间轴与设备端字幕导出已分别验证，见 TEST-REPORT）。

## 1.4.0 — 2026-12-29｜录音文件管理

**新增：保存录音为 WAV（菜单 → 录音文件 / “录制与后台设置 → 录音文件设置”）**
- 录音停止后点“保存本次录音”：复用页面现有的 WAV 编码器，原生按 512 KiB 分片（base64）拉取并校验字节数，写入应用私有目录 `files/recordings/`（单声道 16 kHz、16-bit PCM，约 32 KB/秒）。
- 文件名 `rec-yyyyMMdd-HHmmss-<语种>-<时长>s.wav`（语种未知时省略），同名 `.json` 记录显示名称、语种、时长、保存时间与转写文本（若有）；重名自动追加序号。
- **默认不自动保存**（录音仍只在内存中用于识别/回放，退出即丢弃）；在“录音文件设置”开启“录音结束后自动保存”后，每次停止录音自动保存。

**新增：录音库**
- “菜单 → 录音文件”列出全部已保存录音：名称、时长、大小、语种、是否含转写；显示条数、占用空间与空库提示。
- 单项操作：播放、分享录音（WAV）、分享转写文本（`.txt`，没有转写时提示）、导出到“音乐/TinyASR”、重命名、删除。
- 清理：只保留最近 10 / 50 / 200 条，或删除全部；另有“保留条数”设置（10 / 50 / 100（默认）/ 300 / 不限），保存新录音后自动删除最旧的多余录音。
- 分享由内置只读 `RecordingProvider` 提供（`content://com.tinyasr.mobile.files/recordings/<文件>`，`exported=false`，只开放 `files/recordings` 下的常规文件，拒绝路径穿越），仅向用户选择的接收应用临时授予读取权限；不引入 AndroidX。
- 导出：Android 10+ 经 MediaStore 写入公共 `Music/TinyASR/`，**不新增存储权限**；Android 8–9 在公共音乐目录不可写时回退到应用专属外部目录 `Android/data/com.tinyasr.mobile/files/Music/TinyASR/`。
- 删除录音会同时删除 `.json` 与分享生成的 `.txt`；此前已导出的副本不随之删除。

**新增：自动化测试**
- `RecordingNamingTest`（30 项断言）：文件名构造（含/不含语种、时长）、语种与显示名净化、时长格式化与解析、`rec-*.wav` 判定、大小格式化。
- 合计 **70 项断言**（重采样 9 + 续传决策 23 + 缓存淘汰 8 + 录音命名 30）+ 模型清单一致性检查，命令 `powershell -File tools/run-java-tests.ps1` → `JAVA_TESTS_OK`。

**修复与改进**
- “录音文件设置”改为自定义按钮列表（此前 `setMessage` 与 `setItems` 同时使用，Android 只显示说明文字、四个选项不可见）；选择保留条数后自动回到设置并刷新数值。
- 删除日志记录实际释放的字节数（WAV + JSON + 生成的 `.txt`）；分享意图补充 `ClipData`，分享面板可显示文件预览。
- 构建脚本默认版本升至 1.4.0 / versionCode 7；包内 `CHANGELOG` 同步更新。

## 1.3.0 — 2026-12-29｜下载可控性与自动化测试

**新增：下载与缓存管理（菜单 → 下载与缓存 / 底部“模型缓存”）**
- 实时查看每个模型的下载状态（百分比、已下载/总量、来源主机、失败原因），列表变化时才刷新，避免闪烁。
- **可取消**正在进行的下载；取消后保留 `.part`，下次自动**断点续传**（`Range` + `If-Range`，ETag 存于 `.part.etag`；服务端不支持/内容变化则自动从头下载）。
- **按项删除**已缓存的模型（同时清理 `.verified` / `.part` / etag），并显示释放的空间。
- **缓存容量上限**：可选 60 / 150 / 300 / 600 / 1200 MiB 或不限制（默认 300 MiB）；超出后按“最久未使用”淘汰语言包，**基础组件（VAD/语种检测/分段模型，共约 6.2 MiB）永不淘汰**，正在下载的文件也不会被淘汰。
- **仅 Wi‑Fi 下载**开关：开启后移动网络下暂停模型下载并提示，切到 Wi‑Fi 后自动继续。

**新增：首启引导**
- 首次打开显示三步说明（准备模型 / 允许麦克风 / 开始使用），可直接跳到“功能清单”；只显示一次，可在“功能与更新”随时回看。

**改进**
- 下载失败重试：对 429（镜像限流）/ 408 / 5xx 指数退避重试（每源最多 3 次），再切换下一个官方源；日志记录每次退避。
- 续传/重试的决策逻辑抽为 `ResumePlanner`，淘汰策略抽为 `QuotaPlanner`，两者均有纯 JVM 单元测试。
- 设置项统一到 `AppSettings`（后台录音策略、仅 Wi‑Fi、缓存上限、首启标记）。

**新增：自动化测试（无需 Gradle / 设备）**
- `tools/run-java-tests.ps1`：一条命令跑三类检查
  - `PcmResamplerTest`（9 项）：16 kHz 直通、48k/44.1k/32k 重采样长度、直流幅度、流式与整块一致、无声保持静音、无 NaN/Inf。
  - `ResumePlannerTest`（23 项）：200/206/416/429/4xx 分支、ETag 缺失、长度不匹配、完整 `.part` 复用。
  - `QuotaPlannerTest`（8 项）：上限 0/未超限、LRU 顺序、必需组件与在途下载保护、够用即停。
  - `tools/check_manifest.py`：`model-manifest.json` 与 `AllowedModels.FILES` 一一对应、大小与 SHA-256 合法、revision 与 `WebAssetServer.HF_REVISION` 一致。
- 合计 40 项断言，全部通过（`JAVA_TESTS_OK`）。

**兼容性**
- 与 1.1.x/1.2.x 同一签名证书，可覆盖安装并保留模型缓存与设置。
- 仍不内置模型、无存储权限；默认仍是“仅 Wi‑Fi 关闭 + 缓存上限 300 MiB + 后台停止录音”。

## 1.2.1 — 2026-12-29｜后台录音策略与功能信息

**新增：切后台录音策略（可选）**
- 顶部“菜单 → 录音设置”新增 **切到后台时** 选项：
  - **停止录音（默认）**：切后台/锁屏立即停止采集并释放麦克风，已转写文字保留；返回后点“开始录音”可继续追加。
  - **继续录音（前台服务）**：切后台后继续录音与转写，状态栏显示常驻通知（含“停止录音”按钮）；Android 14+ 使用 `microphone` 类型前台服务，新增 `FOREGROUND_SERVICE`、`FOREGROUND_SERVICE_MICROPHONE`、`POST_NOTIFICATIONS` 权限。
- 两种模式都保留自动保护：来电/闹钟/其他应用抢占音频焦点、耳机拔出、手动停止时立即终止录音并释放麦克风。
- 选择“继续录音”时会请求通知权限；未授权时提示“仍会录音，但状态栏没有停止按钮”。

**新增：应用内“功能与更新”查询**
- 顶部按钮由“诊断”改为 **“菜单”**，集中入口：功能与更新 / 诊断日志 / 录音设置 / 模型缓存 / 开源许可与声明 / 隐私政策。
- “功能与更新”下分三项，均可离线查看：
  - **版本更新信息**：读取应用内 `CHANGELOG.md`（本文件），显示当前版本与全部历史版本的新增/修复。
  - **功能清单**：语音转写、结果使用、体验与隐私、模型与诊断四组能力，以当前版本号开头。
  - **后台录音说明**：中文解释两种策略的行为差异、自动停止条件、后台录音为何依赖前台服务，并显示当前设置。

**改进**
- 菜单标题显示当前版本（如“菜单 · 1.2.1 (5)”），便于核对。
- 后台录音策略持久化到 SharedPreferences，重启后保持；切换时写诊断日志（`[app] background recording policy = …`）。
- “继续录音”模式下不再暂停 WebView，保证 JS 继续接收音频块并更新转写；其他模式仍按原逻辑暂停/恢复。

**兼容性**
- 与 1.1.x/1.2.0 同一签名证书，可覆盖安装并保留已下载模型与设置。
- 仍不内置模型；不新增存储权限；默认仍为“停止录音”，行为与 1.2.0 一致。
- 部分定制系统（如鸿蒙/卓易通）可能限制后台麦克风或前台服务；失败会写诊断日志并提示，可切回“停止录音”。

## 1.2.0 — 2026-12-29｜体验优化

**新增**
- **从其他应用分享音频/视频直接转写**：文件管理器、微信等应用“分享到 TinyASR”即可自动导入并开始识别（`ACTION_SEND`，支持 `EXTRA_STREAM` / `clipData` / `data` 三种 URI 来源，单文件上限 300 MiB）。
- **录音状态条**：录音中显示红色脉冲状态点、录音计时（`录音中 mm:ss`）与实时输入电平条；未录音时显示“未录音”。
- **结果字数统计**：转写结果上方显示“转写结果 / N 字”，随转写实时更新。
- **深色模式**：新增 `values-night` 主题，系统切换深/浅色时界面与页面同步切换；状态栏/导航栏图标颜色自适应。
- **音频焦点与耳机拔出保护**：录音前申请 `AUDIOFOCUS_GAIN_TRANSIENT_EXCLUSIVE`，被其他应用打断（来电/闹钟/其他播放）自动停止录音；监听 `ACTION_AUDIO_BECOMING_NOISY`，耳机拔出时停止并提示。
- **麦克风权限引导**：拒绝授权后弹出说明对话框（“重新授权 / 去设置 / 取消”），可区分“可再次询问”和“已永久拒绝”，后者可直达系统设置页。
- **诊断日志保存前隐私确认**：保存日志前明确列出日志包含的设备信息与不包含的内容（无转写正文/音频）。

**改进 / 修复**
- 页面布局改为网格：录音按钮独占整行（≥56dp 高、圆角、阴影），语言选择独占整行，导入与清空两个次要操作并排；解决小屏按钮换行拥挤。
- 关于页新增状态行：麦克风权限、当前主题（深/浅）、模型缓存占用。
- 文件选择器兜底：系统无 DocumentsUI 时自动退回 `ACTION_GET_CONTENT`，仍不可用则提示改用“分享到 TinyASR”。
- 分享文件读取失败（发送方未授予 URI 权限）时给出可操作提示，而不是只显示异常文本。
- 抑制页面两次重试造成的重复权限请求，避免系统权限框与自定义引导框叠加。
- 关于页/许可/日志弹窗文字颜色改用主题色，深色模式下可读。

**兼容性**
- 与 1.1.x 同一签名证书，可覆盖安装并保留已下载模型缓存。
- 仍不内置任何模型；权限仍仅网络相关 + 麦克风。
- 系统要求不变：Android 8.0+（minSdk 26）、targetSdk 35。

## 1.1.1 — 2026-12-29｜安全与合规热修

**新增**
- **版本更新信息**：应用内“诊断 → 关于 → 版本更新信息”显示当前版本与本更新日志；关于页同时展示版本号、许可与源码说明。
- **关于 / 开源许可与声明**：GPL-3.0 许可证、第三方组件通知、上游 Web 页面修改说明、隐私政策均可在应用内查看。
- **模型完整性校验**：下载模型时按内置清单校验字节数与 SHA-256，校验通过后才原子写入缓存；上游 Hugging Face 仓库固定到版本 `fd84d0d9d53869464859e521b7e783ddae89f056`。
- **诊断日志异步化**：日志写入改为单写线程 + 有界队列，页面日志限速；查看/复制/保存日志改在后台线程执行，避免卡顿；崩溃堆栈同步落盘。

**改进 / 修复**
- 应用切到后台/锁屏（`onPause`/`onStop`）时自动停止录音并释放原生 `AudioRecord`，避免后台占用麦克风；录音期间保持屏幕常亮。
- 原生录音改为非阻塞读取并在采集线程确认退出后再释放 `AudioRecord`，修复潜在释放竞态。
- 模型下载按文件单飞（并发请求等待复用）；支持取消；清理缓存会先取消并等待在途下载，避免“清了又回填”；启动时清理残留 `.part`。
- WebView 加固：新增内容安全策略（CSP）、阻止页面加载外部主机资源、显式关闭文件 URL 跨域/保存表单/定位，移除无用的 JS 桥方法，桥接调用校验受信页面。
- 弹窗/边界修正：去除原生标题与网页标题重复；模型下拉框与下载状态使用中文模型名；“清空”等文案已中文化；右上角“诊断”按钮提升到 48dp 触控高度；复制转写文本时在 Android 13+ 标记为敏感剪贴板内容。
- 版本号统一从安装包读取（不再在代码里硬编码）；构建脚本版本号更新为 1.1.1 / 3。
- 仓库不再保存签名密钥与口令；构建时通过环境变量注入。移除 Microsoft TTS 合成测试音频，E2E 测试改为运行时生成。

**兼容性**
- 与 1.1.0 使用同一签名证书，可直接覆盖安装，已下载的模型缓存保留。
- 仍不内置任何模型；基础组件（6.23 MiB）在首次启动时自动下载，语言包按需下载。
- 系统要求不变：Android 8.0+（minSdk 26）、targetSdk 35；系统 WebView 需支持 WASM SIMD 与 `DecompressionStream`。

## 1.1.0 — 2026-12-29｜鸿蒙麦克风修复与诊断日志

- 修复鸿蒙 / 卓易通上录音报错 `麦克风：Could not start audio source`：WebView `getUserMedia` 先重试原始参数与默认参数，仍失败时自动改用原生 `AudioRecord` 采集并送入相同识别引擎；配套静音降级与停止释放逻辑。
- 新增诊断日志：记录设备/系统属性、WebView 版本与 UA、权限、麦克风每次尝试、原生录音初始化/分块/停止、下载源/进度/结果、页面状态、JS 错误等；支持查看、复制、保存到“下载/TinyASR”、清空。
- 修复“Clear”未翻译（现为“清空”）；无声音提示中文化；下载进度日志折叠；修复原生静音路径的 JS 兼容问题。

## 1.0.0 — 2026-12-28｜首个版本

- 基于官方 TinyASR WebAssembly 演示页的 Android 封装：离线语音转写、自动检测语言、38 个语言包按需下载并缓存（APK 不含模型）、复制转写、编辑/粘贴文本、模型缓存管理。
- 仅申请网络/网络状态/麦克风权限；HTTPS 下载、应用私有存储；GPL-3.0-or-later 开源许可。

## 附：功能与更新信息的查看位置

- 应用内：顶部 **“菜单”** → **“功能与更新”**：
  - 版本更新信息（本文件）
  - 功能清单（本应用能做什么）
  - 后台录音说明（切后台暂停还是继续）
- 应用内：**“菜单”** → 诊断日志 / 录音设置 / 模型缓存 / 开源许可与声明 / 隐私政策
- 版本号与 APK 校验和：见 `README.md` 的“安装包（当前交付）”。
