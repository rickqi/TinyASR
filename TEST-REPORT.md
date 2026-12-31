# TinyASR Android 构建与验证记录（当前源码 v1.8.7，开发调试版）

> **当前节奏（2026-12-31 用户决定）**：暂不进行正式签名发布，只提供开发调试 APK（复用既有 Android Debug 证书、`android:debuggable=true`；不签发新证书）；**每个版本递增后生成并保留一份 `dist/TinyASR-Android-<version>-debug.apk` 与 `.sha256`，只用于测试**。正式签名待原发布密钥可用后再进行。实体真机已安装 1.7 且运行正常、可获取日志，仍不进行实体设备 adb 连接、推送或直接安装 APK；64 项真机验证暂缓。以下历史段落中的“延后至 v2.0 前”为当时记录。

## v1.8.7 F-10 页面级多轮转写历史与测试版（2026-12-31，非正式签名）

> 本版为测试用开发调试版，复用既有 Android Debug 证书、不签发新证书，继续 `android:debuggable=true`。F-10 首次落地用户可见功能：默认关闭、仅本机、最多 5 条的页面级转写历史。页面与 APK 字节随功能变化；未生成 1.8.7 源码包/发布清单，正式发布物仍为 1.7.0。

### 改动与验证（2026-12-31）

- **F-10 页面级多轮转写历史**：`tools/prepare_web_assets.py` 在页面 helper 中新增本机历史模块，键 `tinyasr.pageHistory.v1`，最多 5 条。每条仅保存时间、语种、文本与时间轴（文本上限 200,000 字符、时间轴上限 1,000 段），不保存音频；损坏/超限数据安全回退。开启时在文件转写完成和实时停止后自动保存；关闭时只停止新增，已有记录保留并继续在面板显示；清空才删除。页面结果下方新增历史面板（已开启或有记录时显示），支持“复制”“填入当前结果”与“暂无历史”空态；无新权限、无网络请求。
- **原生菜单与桥接**：`AppSettings` 新增 `page_history`（默认 `false`）；`MainActivity` 菜单新增“页面转写历史（仅本机）”，弹窗支持开启/关闭与带二次确认的“清空历史”；`NativeBridge` 新增 `isPageHistoryEnabled()` 与 `copyHistoryText()`（受信页面校验、长度上限、走应用剪贴板路径）。菜单顺序调整后历史入口位于首屏可见区，并保留“诊断日志”在首屏可见区（两者均经 AVD 冒烟实际点击验证）。
- **文案与隐私**：`tools/ui_i18n_en.json` 增加 10 条原生历史文案并重新生成 `UiText.java`（共 **643 条**：635 中文文案 + 8 标点）；`tools/web_i18n_en.json` 增加 4 条页面历史文案（共 **101 条**），英文页仍无 CJK；`PRIVACY.md`/`PRIVACY_en.md` 补充本机历史范围、存储位置与清除方式，包内副本同步。
- **主机测试**：`PATCH_TEST_OK`（71 个命名钩子、101 条 web 映射、643 条原生映射、页面与 WASM 重新生成一致）；JVM **312** 项（`JAVA_TESTS_OK`）；`RELEASE_ARTIFACT_TESTS_OK passed=52`；Android Lint `LINT_OK errors=0 warnings=41 issues=41`（与既有基线一致）。
- **E2E（`E2E_OK`）**：默认关闭/无存储/面板隐藏；英文与中文文件转写各保存 1 条（共 2 条，时间/语种/文本/时间轴齐全）；面板复制与填入旧记录成功；关闭后已有 2 条仍显示且恢复重转写不新增；页面刷新后历史仍可恢复；清空后计数 0、存储键删除、面板隐藏；原生桥开启空态与英文页面历史文案通过。实时录音 3 个场景停止后各保存 1 条（与各场景语种/CJK 预期一致）；`live-long-zh-commit` 采得 5 段时间轴。英文文件转写 97 字符/3 句，中文文件转写 38 字符/2 句。
- **页面产物**：`index.html` **122,000 字节 / `dbe933e0badbb04b188231d7ac4794f963c8db3f9d455afdc9654508ed699e15`**；`index_en.html` **121,705 字节 / `530ff978f2bc3058f041298bff027cb95c0b068368feb805d686e05ca7763691`**；`PATCH_TEST_OK` 记录同值。两个 WASM 未改：`tinyasr.wasm` `6963555c…`、`tinyasr-relaxed.wasm` `68450da6…`。
- **构建**：连续两次执行 `build-apk.ps1 -Debuggable`（默认 1.8.7/31，签名密钥为既有仓库外 Android Debug 密钥库）：两次产物均为 **1,084,193 字节 / `6b691ce4d37b5dfe647c8c2381d41cbe82a0c3048f896cf1e1da806ebc7ed1a7`**，字节一致；`apksigner` v2/v3 通过，证书 DN `CN=Android Debug, O=Android, C=US`，SHA-256 `35b3914b55b3c7ee465ea216d4ccb11f78f5c25cebba0cd25b1f9166707df36f`（与 1.8.3–1.8.6 相同，未生成新证书）。
- **调试标志与 APK 检查**：`aapt2 dump badging` 显示 `application-debuggable`、`versionCode='31'`、`versionName='1.8.7'`、7 项权限；`check_apk.py --version-name 1.8.7 --version-code 31 --cert-sha256 <Debug 指纹>` 输出 `APK_CHECK_OK apk=... size=1084193 sha256=6b691ce4... entries=37`；包内文档与源码一致，Debug 证书未变。
- **调试版覆盖升级（Android 15 ATD）**：先还原 AVD 为 1.8.6 调试包（versionCode 30），`firstInstallTime` 为 2026-12-31 09:12:15；执行 `adb install -r dist/TinyASR-Android-1.8.7-debug.apk` 返回 `Success`，升级后 versionCode 31 / versionName 1.8.7；`firstInstallTime` 仍为 **2026-12-31 09:12:15**；`settings.xml` 的 `onboarded=true`、`wifi_only=false`、`cache_quota_mb=300`、`bg_policy=stop` 前后一致；MainActivity 正常前台启动。验证期间曾为排查菜单顺序重建并重新执行该升级流程。
- **模拟器冒烟**：`SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=91`；原有日志/诊断/搜索/刷新/复制/下载/分享/关于/清空/剪贴板/下载管理器 Wi‑Fi 与缓存上限/后台策略 Stop→Continue→Stop/干净退出全部通过，并新增“页面转写历史：默认关闭 → 开启 → 确认开启 → 关闭 → 确认关闭 → 清空确认”菜单流程。动作计数随日志条目/分页与新增流程变化，检查项以脚本日志为准。
- **未执行/限制**：未使用原发布密钥，未执行正式签名发布门禁；未生成 1.8.7 源码包/发布清单；未在实体真机安装（64 项仍暂缓）；真实 TalkBack 与 200% 字体小屏走查未在实体设备执行（仅保留原有待办）；未重新生成 Lint baseline（当前仍 0 error / 41 warning）。E-02 剩余上游 i18n 化未完成；调试包仅用于内部测试。

## v1.8.6 E-02 第二阶段与测试版（2026-12-31，非正式签名）

> 本版为测试用开发调试版，复用既有 Android Debug 证书、不签发新证书，继续 `android:debuggable=true`；应用功能与 1.8.5 相同。E-02 第二阶段把可见标签替换纳入命名钩子并补充生成器契约；生成页面字节不变；未生成 1.8.6 源码包/发布清单，正式发布物仍为 1.7.0。

### 改动与验证（2026-12-31）

- **Web 补丁治理（E-02 第二阶段）**：`tools/prepare_web_assets.py` 将 31 个可见标签替换纳入 `label_hooks`，每个标签通过 `apply_hook` 校验精确出现次数（其中 `Transcribing…` 与 `"Microphone: "` 按实际预期为 2 次，其余为 1 次），不再使用无条件的 `html.replace` 替换；`PATCH_HOOKS` 共 71 个（40 个关键钩子 + 31 个标签钩子）。`tools/test_web_patch.py` 新增 2 项生成器契约：71 个钩子唯一、英文映射 schema 为 97 条 `[中文, English]`。生成的中文/英文页面与 WASM 字节保持不变：`index.html` `d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2`、`index_en.html` `f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a`；`PATCH_TEST_OK`。
- **构建**：连续两次执行 `build-apk.ps1 -Debuggable`（默认 1.8.6/30，签名密钥为既有仓库外 Android Debug 密钥库）：两次产物均为 **1,076,001 字节 / `e76b075a81e0c400c48d2ddc631162690427e63ad3e009f2e29394b348704d79`**，字节一致；`apksigner` v2/v3 通过，证书 DN `CN=Android Debug, O=Android, C=US`，SHA-256 `35b3914b55b3c7ee465ea216d4ccb11f78f5c25cebba0cd25b1f9166707df36f`（与 1.8.3–1.8.5 相同，未生成新证书）。
- **调试标志与 APK 检查**：`aapt2 dump badging` 显示 `application-debuggable`、`versionCode='30'`、`versionName='1.8.6'`、7 项权限；`check_apk.py --version-name 1.8.6 --version-code 30 --cert-sha256 <Debug 指纹>` 输出 `APK_CHECK_OK ... size=1076001 sha256=e76b075a... entries=37`。
- **主机测试**：`PATCH_TEST_OK`（页面哈希不变，另通过“web patch hooks are unique (71 named hooks)”与“web i18n mapping schema valid (97 [zh,en] pairs)”两项新契约）；`JAVA_TESTS_OK` JVM **312**；`E2E_OK`（英文 97 字/3 句、中文 38 字/2 句、实时检测 3 项、`live-long-zh-commit` 86 字/5 段）；`RELEASE_ARTIFACT_TESTS_OK passed=52`。
- **调试版覆盖升级（Android 15 ATD）**：AVD 原有 1.8.5 调试包（versionCode 29，`firstInstallTime` 2026-12-31 09:12:15）；执行 `adb install -r dist/TinyASR-Android-1.8.6-debug.apk` 返回 `Success`，升级后 versionCode 30 / versionName 1.8.6，`firstInstallTime` 仍为 2026-12-31 09:12:15；`settings.xml` 的 `onboarded=true`、`wifi_only=false`、`cache_quota_mb=300`、`bg_policy=stop` 保持；MainActivity 前台启动正常。日志：`build/verification/upgrade-1.8.5-to-1.8.6-debug.log`。
- **模拟器冒烟**：`SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=111`；日志/诊断/搜索/刷新/复制/下载/分享/关于/清空/剪贴板/下载管理器 Wi‑Fi 与缓存上限/后台策略 Stop→Continue→Stop/干净退出均通过。
- **未执行/限制**：未使用原发布密钥，未执行正式签名发布门禁；未生成 1.8.6 源码包/发布清单；未在实体真机安装（64 项仍暂缓，不连接实体设备）；本轮未重跑 Lint（仅改 `tools/prepare_web_assets.py` 与 `tools/test_web_patch.py`，应用 Java/页面内容/资源/清单未改）。E-02 剩余上游 i18n 化未完成；调试包仅用于内部测试。

## v1.8.5 E-02 第一阶段与测试版（2026-12-31，非正式签名）

> 本版为测试用开发调试版，复用既有 Android Debug 证书、不签发新证书，继续 `android:debuggable=true`；应用功能与 1.8.4 相同。E-02 第一阶段只治理 `tools/prepare_web_assets.py`，不改变生成页面字节；未生成 1.8.5 源码包/发布清单，正式发布物仍为 1.7.0。

### 改动与验证（2026-12-31）

- **Web 补丁治理（E-02 第一阶段）**：`tools/prepare_web_assets.py` 为 40 个关键补丁点引入命名注入钩子（`PATCH_HOOKS`/`apply_hook`），精确校验每个锚点的匹配次数，失败信息包含钩子名；`make_english_page()` 通过 `load_web_i18n_pairs()` 校验 `tools/web_i18n_en.json` 的 schema（非空列表、每项 `[中文, English]`、源字符串非空且不重复），仍禁止英文页面含 CJK。生成结果与上一版字节一致：`index.html` SHA-256 `d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2`、`index_en.html` `f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a`，两个 WASM 哈希也不变；`PATCH_TEST_OK`。剩余 E-02（进一步锚点收敛/上游 i18n 化）未完成。
- **构建**：连续两次执行 `build-apk.ps1 -Debuggable`（默认 1.8.5/29，签名密钥为既有仓库外 Android Debug 密钥库）：两次产物均为 **1,076,001 字节 / `5abf0d6fc1a2070e9092ff3dfcb681c1fddcc2b78a773ea3a63eb0959a3673d2`**，字节一致；`apksigner` v2/v3 通过，证书 DN `CN=Android Debug, O=Android, C=US`，SHA-256 `35b3914b55b3c7ee465ea216d4ccb11f78f5c25cebba0cd25b1f9166707df36f`（与 1.8.3/1.8.4 相同，未生成新证书）。
- **调试标志与 APK 检查**：`aapt2 dump badging` 显示 `application-debuggable`、`versionCode='29'`、`versionName='1.8.5'`、7 项权限；`check_apk.py --version-name 1.8.5 --version-code 29 --cert-sha256 <Debug 指纹>` 输出 `APK_CHECK_OK ... size=1076001 sha256=5abf0d6f... entries=37`。
- **主机测试**：`PATCH_TEST_OK`；`JAVA_TESTS_OK` JVM **312**；`E2E_OK`（英文 97 字/3 句、中文 38 字/2 句、实时检测 3 项、`live-long-zh-commit` 84 字/5 段）；`RELEASE_ARTIFACT_TESTS_OK passed=52`。
- **调试版覆盖升级（Android 15 ATD）**：AVD 原有 1.8.4 调试包（versionCode 28，`firstInstallTime` 2026-12-31 09:12:15）；执行 `adb install -r dist/TinyASR-Android-1.8.5-debug.apk` 返回 `Success`，升级后 versionCode 29 / versionName 1.8.5，`firstInstallTime` 仍为 2026-12-31 09:12:15；`settings.xml` 的 `onboarded=true`、`wifi_only=false`、`cache_quota_mb=300`、`bg_policy=stop` 保持；MainActivity 冷启动 `Status: ok`。日志：`build/verification/upgrade-1.8.4-to-1.8.5-debug.log`。
- **模拟器冒烟**：`SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=111`；日志/诊断/搜索/刷新/复制/下载/分享/关于/清空/剪贴板/下载管理器 Wi‑Fi 与缓存上限/后台策略 Stop→Continue→Stop/干净退出均通过。
- **未执行/限制**：未使用原发布密钥，未执行正式签名发布门禁；未生成 1.8.5 源码包/发布清单；未在实体真机安装（64 项仍暂缓，不连接实体设备）；本轮未重跑 Lint（仅改 `tools/prepare_web_assets.py`，应用 Java/页面内容/资源/清单未改）。调试包仅用于内部测试，不应作为最终用户发布包。

## v1.8.4 测试版递进（2026-12-31，非正式签名）

> 本版仅用于验证版本递增与调试版覆盖升级；应用功能与 1.8.3 相同，**复用既有 Android Debug 证书，不签发新证书**，继续 `android:debuggable=true`。产物 `dist/TinyASR-Android-1.8.4-debug.apk`；保留 1.8.3 调试 APK。未生成 1.8.4 源码包/发布清单；正式发布物仍为 1.7.0。

### 构建与验证（2026-12-31）

- **构建**：连续两次执行 `build-apk.ps1 -Debuggable`（默认 1.8.4/28，签名密钥为既有仓库外 Android Debug 密钥库）：两次产物均为 **1,071,905 字节 / `8d6902dd43ca230a098ff41b87a43da129b38ab569a13e3907c0658f932ec671`**，字节一致；`apksigner` v2/v3 通过，证书 DN `CN=Android Debug, O=Android, C=US`，SHA-256 `35b3914b55b3c7ee465ea216d4ccb11f78f5c25cebba0cd25b1f9166707df36f`（与 1.8.3 相同，未生成新证书）。
- **调试标志与 APK 检查**：`aapt2 dump badging` 显示 `application-debuggable`、`versionCode='28'`、`versionName='1.8.4'`、7 项权限；`check_apk.py --version-name 1.8.4 --version-code 28 --cert-sha256 <Debug 指纹>` 输出 `APK_CHECK_OK ... size=1071905 sha256=8d6902dd... entries=37`。
- **主机测试**：`PATCH_TEST_OK`（页面哈希不变）；`JAVA_TESTS_OK` JVM **312**；`E2E_OK`（英文 97 字/3 句、中文 38 字/2 句、实时检测 3 项、`live-long-zh-commit` 82 字/5 段）；`RELEASE_ARTIFACT_TESTS_OK passed=52`。
- **调试版覆盖升级（Android 15 ATD）**：AVD 原有 1.8.3 调试包（versionCode 27，`firstInstallTime` 2026-12-31 09:12:15）；执行 `adb install -r dist/TinyASR-Android-1.8.4-debug.apk` 返回 `Success`，升级后 versionCode 28 / versionName 1.8.4，`firstInstallTime` 仍为 2026-12-31 09:12:15：`settings.xml` 的 `onboarded=true`、`wifi_only=false`、`cache_quota_mb=300`、`bg_policy=stop` 保持；MainActivity 前台启动正常。日志：`build/verification/upgrade-1.8.3-to-1.8.4-debug.log`。
- **模拟器冒烟**：`SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=111`；日志/诊断/搜索/刷新/复制/下载/分享/关于/清空/剪贴板/下载管理器 Wi‑Fi 与缓存上限/后台策略 Stop→Continue→Stop/干净退出均通过。
- **未执行/限制**：未使用原发布密钥，未执行正式签名发布门禁；未生成 1.8.4 源码包/发布清单；未在实体真机安装（64 项仍暂缓，不连接实体设备）；本轮未重跑 Lint（应用 Java/页面/资源/清单未改）。调试包仅用于内部测试，不应作为最终用户发布包。

## v1.8.3 开发调试版（2026-12-31，非正式签名）

> 用户决定先不进行正式签名发布，只提供开发调试 APK。本版源码升至 **1.8.3 / versionCode 27**；`build-apk.ps1` 新增可选 `-Debuggable`（`aapt2 link --debug-mode`），产物为 `dist/TinyASR-Android-1.8.3-debug.apk`。该包**启用 `android:debuggable`、由独立 Android Debug 证书签名**，不是正式签名 APK，不能覆盖安装正式版 1.7.0；未生成 1.8.3 源码包/发布清单，`dist/` 的正式发布物仍为 1.7.0。

### 构建与验证（2026-12-31）

- **构建**：在干净副本连续两次执行 `powershell -File build-apk.ps1 -Debuggable -VersionName 1.8.3 -VersionCode 27`（签名环境为仓库外 Android Debug 密钥库）：两次输出均为 **1,071,905 字节 / `a037e542f0e1217dee3e17a31a58bc2d2e9f5d06f41ac4899343a14963195e30`**，字节一致；`apksigner` 验证 v2/v3 通过，证书 DN `CN=Android Debug, O=Android, C=US`，SHA-256 `35b3914b55b3c7ee465ea216d4ccb11f78f5c25cebba0cd25b1f9166707df36f`。
- **调试标志与 APK 检查**：`aapt2 dump badging` 显示 `application-debuggable`、`versionCode='27'`、`versionName='1.8.3'`、7 项权限；`check_apk.py --version-name 1.8.3 --version-code 27 --cert-sha256 <Debug 指纹>` 输出 `APK_CHECK_OK ... size=1071905 sha256=a037e542... entries=37`（默认仍未改发布证书指纹；本次仅对调试包传入 Debug 指纹做本地校验）。
- **主机测试**：`PATCH_TEST_OK`（页面哈希不变）；`JAVA_TESTS_OK` JVM **312**；`E2E_OK`（英文 97 字/3 句、中文 38 字/2 句、实时检测 3 项、`live-long-zh-commit` 84 字/5 段）；`RELEASE_ARTIFACT_TESTS_OK passed=52`。
- **模拟器**：因 AVD 中原有临时验证包签名不同，先卸载旧测试包，再运行 `tools/android_smoke.py --apk dist/TinyASR-Android-1.8.3-debug.apk --avd tinyasr_test`；结果 `SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=81`。日志/诊断/搜索/刷新/复制/下载/分享/关于/清空/剪贴板/下载管理器 Wi‑Fi 与缓存上限/后台策略 Stop→Continue→Stop 与干净退出均通过；动作计数随日志条目/分页操作数变化（1.8.2 验证构建为 111 次），检查项相同。
- **未执行/限制**：本轮未使用原发布密钥，未执行正式签名发布门禁；未生成 1.8.3 源码包与发布清单；未在实体真机安装验证（64 项仍暂缓，不连接实体设备）。本轮未重跑 Android Lint（未改 Java/资源/清单源码）；调试包启用 `android:debuggable`，仅用于内部测试，不应分发给最终用户。


## v1.8.2 后续测试补强（2026-12-30，无应用代码/APK 变更）

> 在 v1.8.2/26 功能验证之后补充测试，不修改应用 Java、页面、WASM、模型、权限或随包文档；APK 仍为 **1,071,903 字节 / `29475e3fc116f5b7ff09cd91a177fb6b2289c675df858ecf4481e30a24f2a451`**。该轮验证结果如下（后续 1.8.7 开发调试版见顶部；正式签名发布尚未进行，真机验证仍暂缓）；下方“v1.8.2 隐私与安全收口验证”保留首次功能验证的历史记录（当时 JVM 309、93 步冒烟）。

### 改动

- **8 kHz 重采样**：`PcmResamplerTest` 增加 3 项断言：8 kHz→16 kHz 1 秒分块输出约 16000 样本、输出有限且在 [-1,1]、0.5 直流幅度保持；该测试共 **12 项**（含原有 16/32/44.1/48 kHz 与流式一致性），JVM 合计 **312 项**。
- **模拟器冒烟扩展至 111 次 UI 操作**：`tools/android_smoke.py` 在原有日志/诊断/剪贴板流程后新增下载管理器 Wi‑Fi Off→On→Off、缓存上限 300→150→300 MiB、后台策略 Stop（默认）→Continue→Stop，验证摘要/按钮同步、日志 `background recording policy set to continue|stop` 与重新打开对话框的选中状态持久化。API 33+ 由冒烟通过 `pm grant POST_NOTIFICATIONS` 预授权，避免系统权限弹窗。
- **Linux 外部 WAV E2E 路径修复**：`tools/e2e_web_test.py` 的 `make_long_zh_sample()` 在写入 `SAMPLE_DIR/long-zh-live.wav` 前创建样本目录；此前使用 `--en-wav/--zh-wav` 时 `ensure_sample()` 直接返回而不创建该目录，干净环境（如 Linux CI checkout）会报 `FileNotFoundError`。WSL Ubuntu 22.04 用外部 16 kHz SAPI 夹具验证通过 `E2E_OK`；第三方音频不入库。
- **限制**：ATD 仍无网络与音频，未自动化真实模型下载→缓存复用和 `-no-audio` 原生回退；`DiagLog` 2 MiB 滚动/队列丢弃仍无纯 JVM 专项断言；Linux 外部 WAV E2E 已在 WSL 通过；托管 E2E（Windows 缺 SAPI 语音、Ubuntu 仍跳过）与 macOS 仍未完成，E-02/F-10 不在本轮。

### 验证结果（2026-12-30）

- 定向 JVM：`JAVA_TESTS_OK`，**312 项**（`PcmResamplerTest` 12、`UiTextTest` 41、`DownloadProgressTest` 16、`LogFilterTest` 44、`DiagnosticPackTest` 51 等）。
- 定向冒烟（Android 15 ATD，API 35，en-US，1.8.2 临时密钥验证 APK）：`SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=111`；日志确认 `download manager Wi-Fi-only Off->On->Off verified with summary sync`、`cache quota 300->150->300 MiB verified`、`background policy verified: Stop(default) -> Continue -> Stop with dialog persistence`，结束时恢复 Wi‑Fi Off、300 MiB、Stop，无本应用崩溃。
- 完整临时密钥门禁重跑（源码副本，临时证书 override 仅存在于副本）：

```text
PATCH_TEST_OK
JAVA_TESTS_OK
E2E_OK
REPRODUCIBLE_OK
APK_CHECK_OK ... size=1071903 sha256=29475e3fc116f5b7ff09cd91a177fb6b2289c675df858ecf4481e30a24f2a451 entries=37
ANDROID_LINT_TESTS_OK passed=35 failed=0
LINT_OK errors=0 warnings=41 issues=41
SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=111
RELEASE_ARTIFACT_TESTS_OK passed=52
SPDX_OK files=67 license=GPL-3.0-or-later
SOURCE_PACKAGE_OK ... entries=177
RELEASE_MANIFEST_OK ...
CI_OK version=1.8.2 (26) ... size=1071903 sha256=29475e3f... e2e=ok repro=identical release=ok
```

- APK 与首次 1.8.2 验证构建哈希一致，说明本轮测试与非随包文档修改未改变应用产物；候选源码包在最终文档完成后重新生成到 `build/verification/`（仍 177 条目）。

### Linux 外部 WAV E2E（WSL Ubuntu 22.04，2026-12-30）

在 WSL Ubuntu 22.04（Playwright Chromium 1260）使用仓库外 SAPI 合成夹具执行：

`python3 tools/e2e_web_test.py --models <models> --chrome <chromium> --en-wav <en-sapi.wav> --zh-wav <zh-sapi.wav>`

- 退出码 **0**、`E2E_OK`：英文文件转写 97 字/3 句，中文 38 字/2 句；时间轴、播放/自动滚动、诊断快照、引擎错误恢复与重转写、英文页、3 个实时检测用例（`live-zh-in-en-locale`、`live-en-in-zh-locale`、`live-saved-en-preload`）以及 `live-long-zh-commit`（83 字/5 段）全部通过。
- 修复前同一命令仅因 `/tmp/tinyasr-e2e-samples` 不存在导致 `live-long-zh-commit` 抛 `FileNotFoundError`；修复后清空该目录重跑通过。完整日志保存于 `build/verification/linux-e2e-external-wav.log`。
- **托管 E2E 仍未启用**：Windows runner 缺 Zira+Huihui SAPI 语音，Ubuntu 仍由 matrix `e2e: false` 跳过。尝试 Ubuntu eSpeak 时英文识别为空、中文错误较多，不适合作为夹具；Piper 中文语音还需额外 g2pW 资源且 WSL 无法下载，本轮未引入重型 TTS 依赖。外部 WAV 夹具由调用方提供，仓库不保存第三方 TTS 音频。

## v1.8.2 隐私与安全收口验证（2026-12-30，临时密钥）

> **状态**：源码版本已升至 **1.8.2（versionCode 26）**，`CHANGELOG.md`/`CHANGELOG_en.md` 与 `PRIVACY.md`/`PRIVACY_en.md` 已同步。完整门禁在源码副本 `%TEMP%\tinyasr-1.8.2-verify` 中用**临时验证密钥**通过（APK **1,071,903 字节** / SHA-256 `29475e3fc116f5b7ff09cd91a177fb6b2289c675df858ecf4481e30a24f2a451`，临时证书指纹 `9e822a3ec84a7f9ff2081a12256f62697c0e106f64c8b5e0cbab8681b11c003f`）。按用户决定，正式签名发布延后至 v2.0 前，本版不生成正式签名 APK 或 `dist/` 的 1.8.2 正式产物；`dist/` 仍保留最近已签名的 v1.7.0。临时验证构建不能覆盖安装正式版。

### 改动范围

- **可选敏感模式（S-09）**：`AppSettings.secureScreen()/setSecureScreen()` 读写本机 `settings` SharedPreferences 的 `secure_screen`（默认 `false`）。`MainActivity.onCreate()` 在 `setContentView` 前、`onResume()` 在恢复时调用 `applySecureScreenFlag()`：开启后 `Window.addFlags(FLAG_SECURE)`，关闭后 `clearFlags`；立即生效并写日志 `sensitive screen mode enabled|disabled`。菜单新增“隐私与安全（敏感模式）”，对话框显示当前状态、说明与切换按钮。无新增权限、不联网；`PRIVACY`/`PRIVACY_en` 同步该偏好。
- **移除旧版原始日志公共导出（C-08）**：删除无调用方的 `DiagLog.export(Context)` 及其 5 条死文案；不再生成写入公共“下载/TinyASR/”的 `tinyasr-log-*.txt`。保留诊断日志对话框的用户主动“下载”（诊断 ZIP）、“分享”（私有缓存 + 只读 Provider URI）与“复制本页”；`PRIVACY`/`PRIVACY_en` 将旧版日志导出标为历史行为，并说明 v1.8.2 起移除。
- 页面、WASM、模型清单、权限（7 项）均未改；`CHANGES` 无新增页面修改。

### 完整验证门禁（临时密钥）

在源码副本中执行：`tools\ci.ps1 -CheckRepro -WithLint -SmokeAvd tinyasr_test -Sdk D:\tools\android-sdk -ModelsDir D:\codes\tinyasr\models -UpstreamDir D:\codes\tinyasr`，签名环境为临时验证密钥；因 `check_apk.py` 默认强制正式发布证书指纹，副本中的 `ci.ps1` 仅临时追加 `check_apk.py --cert-sha256 <临时证书指纹>`，仓库脚本未改。退出码 **0**，关键输出（路径随环境变化）：

```text
PATCH_TEST_OK page_sha256=d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2 bytes=108508 en_page_sha256=f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a en_bytes=108188
JAVA_TESTS_OK
E2E_OK
[CI 4/6] reproducibility: identical across two builds (REPRODUCIBLE_OK)
APK_CHECK_OK apk=...\TinyASR-Android-1.8.2.apk size=1071903 sha256=29475e3fc116f5b7ff09cd91a177fb6b2289c675df858ecf4481e30a24f2a451 entries=37
ANDROID_LINT_TESTS_OK passed=35 failed=0
LINT_OK errors=0 warnings=41 issues=41
SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=93
RELEASE_ARTIFACT_TESTS_OK passed=52
SPDX_OK files=67 license=GPL-3.0-or-later
SOURCE_PACKAGE_OK file=dist/TinyASR-Android-1.8.2-source.zip size=5993362 entries=177
RELEASE_MANIFEST_OK file=dist/TinyASR-Android-1.8.2-release.json size=2109
CI_OK version=1.8.2 (26) apk=...\TinyASR-Android-1.8.2.apk size=1071903 sha256=29475e3fc116f5b7ff09cd91a177fb6b2289c675df858ecf4481e30a24f2a451 e2e=ok repro=identical release=ok
```

- JVM **309 项**：`UiTextTest` 41（新增 3 项敏感模式文案与旧日志文案移除断言）、`DownloadProgressTest` 16、`PcmResamplerTest` 9、`ResumePlannerTest` 23、`QuotaPlannerTest` 8、`RecordingNamingTest` 30、`SubtitleTest` 40、`DiagnosticPackTest` 51、`LogFilterTest` 44、`OfflineImportPolicyTest` 36、`WebViewCapabilityPolicyTest` 11。`PATCH_TEST_OK` 页面未改；`UiText` **633 条**（625 中文文案 + 8 标点，`UiText.java` 690 行）。
- 上述临时副本的源码包/发布清单是在 README、TEST-REPORT 等文档定稿前生成的候选产物；定稿后已在本地 `build/verification/` 重新生成对应 1.8.2 候选源码包与发布清单，并以 `build/verification/TinyASR-Android-1.8.2-release.json` 为准。APK 只使用随包文档（`CHANGELOG`、`PRIVACY` 等已定稿），其哈希不受非随包文档更新影响。

### 敏感模式模拟器实测（Android 15 ATD，API 35，en-US）

- **默认状态**：菜单可见 `Privacy & security (sensitive mode)`；打开后标题 `Privacy & security`，正文 `Sensitive mode (block screenshots and recent-app previews): Off`，按钮 `ENABLE SENSITIVE MODE`。关闭对话框回到主界面时 `dumpsys window windows` 的 `fl=` 行中 `SECURE` 计数为 0。
- **开启**：点击 `ENABLE SENSITIVE MODE` 后对话框关闭，logcat 记录 `sensitive screen mode enabled`；`dumpsys window windows` 的主窗口 `fl=` 行包含 `SECURE`（`fl=LAYOUT_IN_SCREEN SECURE LAYOUT_INSET_DECOR SPLIT_TOUCH HARDWARE_ACCELERATED DRAWS_SYSTEM_BAR_BACKGROUNDS`）。
- **持久化与冷启动**：`am force-stop com.tinyasr.mobile` 后重新启动，`dumpsys window windows` 仍有 `SECURE`；再次打开“隐私与安全”对话框显示 `Sensitive mode (...): On`。
- **关闭**：点击 `DISABLE SENSITIVE MODE` 后 logcat 记录 `sensitive screen mode disabled`，`fl=` 行不再含 `SECURE`，再次打开对话框恢复 `: Off`。
- **限制**：无头 ATD 的 `screencap` 在开启前后都返回黑图（基线截图同样为黑），无法用截图像素证明实际截屏被阻止；因此以 `dumpsys window` 的窗口 `SECURE` 标志与开关持久化作为证据。真实设备上的截屏/录屏/最近任务预览行为、投屏/无障碍兼容性未验证。

### 发现与限制（v1.8.2）

- **无正式签名产物**：按用户决定，正式签名与 `dist/` 1.8.2 产物延后至 v2.0 前，不作为当前待办提醒；最新正式签名发布仍为 1.7.0。
- **真机**：用户反馈真机已安装 1.7 且运行正常、可获取日志；按用户决定不进行 adb 连接、推送或直接安装 APK，真机 64 项清单继续暂缓。
- **历史文件**：移除旧版导出不会删除此前已写入公共“下载/TinyASR/”的 `tinyasr-log-*.txt`；隐私政策已注明历史副本由用户自行删除。
- **台账更新**：C-08、S-09 关闭，§1 审计项由 39/13/0 变为 **41/11/0**（S 9/1/0、C 8/0/0；其余域不变：F 8/3/0、U 5/2/0、O 9/1/0、E 2/4/0）。

## v1.8.1 验证构建与发布准备（2026-12-30，临时密钥）

> **状态**：源码版本已升至 **1.8.1（versionCode 25）**，`CHANGELOG.md`/`CHANGELOG_en.md`、`CHANGES.md`/`CHANGES_en.md` 与文档已同步。完整门禁在源码副本中用**临时验证密钥**通过（APK **1,071,903 字节** / SHA-256 `b4d1b123f339f67722b1b2aeab03b7134eed6aec04a05daef6a25c4ac3f0fd6d`，临时证书指纹 `5aa3633e120c36586e8c9c87266f01a064fe71b04850c0922fe337cfc1c5b2d6`）。**正式签名 APK、`dist/` 下的 1.8.1 APK/源码包/发布清单尚未生成**：当前环境未配置原发布密钥口令（`TINYASR_KS_PASS`），而正式发布必须沿用发布证书 `b2f72800…65c7` 才能覆盖升级。`dist/` 目前仍保留最近已签名的 v1.7.0 产物；临时验证构建不可覆盖安装正式版。

### 改动范围（v1.8.1 下载与缓存体验，含 v1.8.0 日志/诊断改动）

- **下载 ETA**：`DownloadProgress.etaSeconds()` 根据两次刷新间的 `got/total` 与毫秒时间估算剩余秒数（样本间隔 <400 ms、无进展、非法值返回 -1，已完成返回 0）；`clock()`/`etaLabel()` 输出 `m:ss` / `h:mm:ss`。`MainActivity` 下载管理器为运行中条目保存采样并在进度行显示“预计剩余 / ETA”，暂停/取消/完成时移除。
- **失败条目行内重试**：`WebAssetServer.retryDownload()` 在后台调用内部 `serveModel()` 并消费响应流，复用既有单飞、Range/If-Range 续传、固定源、大小+SHA-256、`.verified`、配额、前台通知与 HTTP 503/507 文案；缓存命中或成功后回写 DONE，HTTP 错误或异常回写 FAILED 并保留错误文案。`MainActivity` 为 FAILED/CANCELLED/遗留 PAUSED 且不在下载中的条目显示“重试”。
- **本地化模型/组件名称**：新增纯 Java `ModelNames`（41 个模型/组件：38 个语言包 + Silero VAD、tinylid、tinypar），中文名称沿用页面映射，英文名称补齐（含 `en-fa` = English / Persian）；下载中/失败列表、缓存列表、删除确认、Toast 与 `DownloadService` 前台通知均使用本地化名称，未知文件名回退原名。`UiText` 增至 **629 条**（621 中文文案 + 8 标点）。
- **缓存下载时间与校验状态**：缓存条目显示本地化名称、大小、下载时间（文件 mtime `yyyy-MM-dd HH:mm`）与“已校验/待校验”；`WebAssetServer.isCachedVerified()` 检查 `.verified` marker 是否与清单 SHA-256 一致，缓存刷新签名纳入 mtime。删除确认框使用本地化名称。
- **网络可用性校验**：`hasUsableNetwork()` 要求活动网络同时具备 `NET_CAPABILITY_INTERNET`、`NET_CAPABILITY_VALIDATED`、`NET_CAPABILITY_NOT_SUSPENDED`，未验证/挂起网络不再开始下载。
- v1.8.0 的日志增量缓存、每页 100 条分页与“复制本页”、脱敏导出相对路径/事件流修复及 93 步日志/诊断 UI 冒烟保留，历史证据见下方 v1.8.0 段落。

### 完整验证门禁（临时密钥，2026-12-30）

在源码副本 `%TEMP%\tinyasr-1.8.1-verify` 中执行：`tools\ci.ps1 -CheckRepro -WithLint -SmokeAvd tinyasr_test -Sdk D:\tools\android-sdk -ModelsDir D:\codes\tinyasr\models -UpstreamDir D:\codes\tinyasr`，签名环境为临时验证密钥；因 `check_apk.py` 默认强制正式发布证书指纹，副本中的 `ci.ps1` 仅临时追加 `check_apk.py --cert-sha256 <临时证书指纹>`，未改动仓库脚本。首次运行时模拟器仍装有旧临时密钥版本导致 `INSTALL_FAILED_UPDATE_INCOMPATIBLE`，卸载旧测试包后重跑通过。退出码 **0**，关键输出（路径随环境变化）：

```text
PATCH_TEST_OK page_sha256=d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2 bytes=108508 en_page_sha256=f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a en_bytes=108188
JAVA_TESTS_OK
E2E_OK
[CI 4/6] reproducibility: identical across two builds (REPRODUCIBLE_OK)
APK_CHECK_OK apk=...\TinyASR-Android-1.8.1.apk size=1071903 sha256=b4d1b123f339f67722b1b2aeab03b7134eed6aec04a05daef6a25c4ac3f0fd6d entries=37
ANDROID_LINT_TESTS_OK passed=35 failed=0
LINT_OK errors=0 warnings=41 issues=41
SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=93
RELEASE_ARTIFACT_TESTS_OK passed=52
SPDX_OK files=67 license=GPL-3.0-or-later
SOURCE_PACKAGE_OK file=dist/TinyASR-Android-1.8.1-source.zip size=5980348 sha256=babc57dc39e51b7cae2684b2a2189cb5902755e3f1c9c8560cc447710c38cdb4 entries=177
RELEASE_MANIFEST_OK file=dist/TinyASR-Android-1.8.1-release.json size=2109 sha256=acb6b49cc97fe84f961bf8d80e86dd8db487a959be6096d94c5689878e2cf654
CI_OK version=1.8.1 (25) apk=...\TinyASR-Android-1.8.1.apk size=1071903 sha256=b4d1b123f339f67722b1b2aeab03b7134eed6aec04a05daef6a25c4ac3f0fd6d e2e=ok repro=identical release=ok
```

- JVM **306 项**：`DownloadProgressTest` 16（新增，ETA 算术/边界/格式）、`UiTextTest` 38（新增 5 项模型名称断言）、`LogFilterTest` 44、`DiagnosticPackTest` 51、`PcmResamplerTest` 9、`ResumePlannerTest` 23、`QuotaPlannerTest` 8、`RecordingNamingTest` 30、`SubtitleTest` 40、`OfflineImportPolicyTest` 36、`WebViewCapabilityPolicyTest` 11。`PATCH_TEST_OK` 页面与 97 条 web 替换未改；`UiText` **629 条**（621 中文 + 8 标点；`UiText.java` 686 行）。
- 上述临时副本的源码包/发布清单是在 README、TEST-REPORT 等文档最终定稿前生成的候选产物；定稿后已在本地 `build/verification/` 重新生成对应 1.8.1 候选产物。正式签名发布时以发布的 `release.json` 为准。

### 下载管理模拟器实测（Android 15 ATD，API 35，en-US）

- **Wi‑Fi 开关**：打开“Downloads & cache”，初始摘要 `Used 0.00 MiB / limit 300 MiB · Wi‑Fi-only downloads: Off`；点击 `Wi‑Fi only: Off` 后按钮与摘要均变为 On；再点击恢复 Off。
- **缓存上限**：点击 `Limit 300 MiB` 打开“Cache size limit”列表（60/150/300/600/1200 MiB 与 Cancel）；选择 `Limit 150 MiB` 后按钮与摘要变为 `limit 150 MiB`；再选回 300 MiB 恢复。
- **缓存列表与本地化/校验状态**：使用仅本机的临时 debuggable 构建与 `run-as` 注入 UI 测试缓存文件（非真实模型，不随包发布）：列表显示 `Chinese (Simplified, Traditional)   0.00 MiB / Downloaded 2026-12-30 18:45 · Verified` 与 `Silero VAD (voice activity detection)   0.00 MiB / Downloaded 2026-12-30 18:46 · Unverified`。点击中文条目后删除确认框标题为 `Delete cached model?`、正文使用本地化名称 `Chinese (Simplified, Traditional)`（点击 Cancel，未删除）。
- 限制：ATD 无网络，未在模拟器执行真实下载，因此 **ETA 的实时显示与失败条目行内重试的真实网络路径未实测**；ETA 算术由 `DownloadProgressTest` 16 项断言覆盖，重试复用既有下载管线并通过编译/静态检查。联网环境或真机需复验 ETA、暂停/继续/取消后的重试及 Wi‑Fi/移动网络切换。
- 日志/诊断 UI 的 93 步冒烟在本次门禁中继续通过；其详细证据保留在下方 v1.8.0 段落。

### 发现与限制（v1.8.1）

- **未签名发布**：1.8.1 验证 APK 使用临时证书，不可覆盖安装正式版；正式 `dist/TinyASR-Android-1.8.1.apk`、对应 `-source.zip`/`-release.json` 与托管 CI 重验需在提供原发布密钥口令后生成。最新正式签名发布仍为 1.7.0。
- 模拟器证据仅代表 API 35 ATD，不替代实体真机的 64 项清单；真机应复验真实下载 ETA、失败重试、Wi‑Fi/移动网络切换、验证状态与下载时间显示。
- 台账更新：U-04、U-07、S-10 关闭，§1 审计项由 36/16/0 变为 **39/13/0**（U 5/2/0、S 8/2/0；其余域不变）。

## v1.8.0 验证构建与发布准备（2026-12-30，临时密钥）

> **状态**：源码版本已升至 **1.8.0（versionCode 24）**，`CHANGELOG.md`/`CHANGELOG_en.md` 与 `CHANGES.md`/`CHANGES_en.md` 已同步。完整门禁在源码副本中用**临时验证密钥**通过（APK **1,063,711 字节** / SHA-256 `ed95ced56045beaf01c028d764ba17d64c1cce57460433000b7ea7c334c26bc6`，临时证书指纹 `4e9bbfae15e01cc7c06df65c3f1a1ad659fd5b2e889d6628edd1a20a94e41721`）。**正式签名 APK、`dist/` 下的 1.8.0 APK/源码包/发布清单尚未生成**：当前环境未配置原发布密钥口令（`TINYASR_KS_PASS`），而正式发布必须沿用发布证书 `b2f72800…65c7` 才能覆盖升级。`dist/` 目前仍保留最近已签名的 v1.7.0 产物；临时验证构建不可覆盖安装正式版。

### 改动范围

- `DiagLog.snapshot()`：日志快照缓存（合并当前段与旧段）并在文件正常追加时只读取新增尾部字节、复用已解析的 `LogFilter.Index`；轮转、截断、清空或外部改写时全量重建；导出/报告复用同一缓存。清空会在文件锁内使缓存失效。
- `LogFilter.Index.page()` / `LogFilter.page()`：按条目分页，只构造当前页的显示文本（默认每页 100 条）；先统计匹配数并给出页码/总页数，越界页码自动夹紧，无匹配时页数为 0。
- `MainActivity.showLogsDialog()`：日志区改为分页显示，新增“上一页 / 下一页”和页码指示；默认停留在最新页，向上翻页后可返回最新页；搜索条件变化时回到第 1 页，清空搜索后恢复最新页；刷新沿用当前页模式。新增“复制本页”（仅复制当前页文本）。窗口内不再一次性把全部匹配日志灌入 `TextView`。
- `DiagnosticRedactor`：修复脱敏导出仍保留相对路径/文件名（如 `Download/TinyASR/tinyasr-diagnostics-….zip`、`cache/diagnostics/…zip`）的问题；`report.txt` 中的 Structured events 与 `events.jsonl` 在脱敏导出时同样应用脱敏。模型缓存文件名（如 `en-ru-uk.tzf.gz`）按既有诊断约定保留。
- `tools/android_smoke.py`：从 4 次 UI 操作扩展到 **93 次**（见下表），并校验导出的 ZIP 内容、脱敏结果、剪贴板粘贴一致性与清空后日志实际内容；崩溃扫描只把 `com.tinyasr.mobile` 进程的 `FATAL EXCEPTION` 计为失败，显式记录系统进程崩溃（本次为 `com.android.bluetooth` 在系统分享目标上的崩溃，非本应用）。
- 版本与随包文档：`build-apk.ps1` 默认版本升至 1.8.0/24；`CHANGELOG`/`CHANGES` 中英文新增 1.8.0 条目。`tinyasr/` 上游文件、生成的 `index.html`/`index_en.html`、WASM、模型清单与 7 项权限均未改。

### 完整验证门禁（临时密钥，2026-12-30）

在源码副本 `%TEMP%\tinyasr-release-verify` 中执行：`tools\ci.ps1 -CheckRepro -WithLint -SmokeAvd tinyasr_test -Sdk D:\tools\android-sdk -ModelsDir D:\codes\tinyasr\models -UpstreamDir D:\codes\tinyasr`，签名环境为临时验证密钥；因 `check_apk.py` 默认强制正式发布证书指纹，副本中的 `ci.ps1` 仅临时追加 `check_apk.py --cert-sha256 <临时证书指纹>`，未改动仓库脚本。退出码 **0**，关键输出（路径随环境变化）：

```text
PATCH_TEST_OK page_sha256=d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2 bytes=108508 en_page_sha256=f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a en_bytes=108188
JAVA_TESTS_OK
E2E_OK
[CI 4/6] reproducibility: identical across two builds (REPRODUCIBLE_OK)
APK_CHECK_OK apk=...\TinyASR-Android-1.8.0.apk size=1063711 sha256=ed95ced56045beaf01c028d764ba17d64c1cce57460433000b7ea7c334c26bc6 entries=37
ANDROID_LINT_TESTS_OK passed=35 failed=0
LINT_OK errors=0 warnings=41 issues=41
SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=93
RELEASE_ARTIFACT_TESTS_OK passed=52
SPDX_OK files=62 license=GPL-3.0-or-later
SOURCE_PACKAGE_OK file=dist/TinyASR-Android-1.8.0-source.zip size=5964875 sha256=b608ed989b66ea93187bb5e4667d5b9430388692c7358013e577af78a75ac716 entries=172
RELEASE_MANIFEST_OK file=dist/TinyASR-Android-1.8.0-release.json size=2109 sha256=bb26dc28dddf7a1122101af7ae4170a9786eb78ea65e238339e866f48a37a10f
CI_OK version=1.8.0 (24) apk=...\TinyASR-Android-1.8.0.apk size=1063711 sha256=ed95ced56045beaf01c028d764ba17d64c1cce57460433000b7ea7c334c26bc6 e2e=ok repro=identical release=ok
```

- 首次门禁运行时发现 `CHANGELOG_en.md` 的 1.8.0 条目误夹了一处中文“复制本页”，`check_apk.py` 的“打包英文文档无 CJK”检查失败；修正为纯英文后重跑通过。最终英文文档 CJK 为 0。
- 上述临时副本的源码包/发布清单是在 README、TEST-REPORT 等文档最终定稿前生成的候选产物；放行前已将它们与小改动后的文档再同步生成，正式签名发布时仍需以发布的 `release.json` 为准。
- 主机另有独立运行：`tools/ci.ps1 -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -SkipE2e -WithLint` 及 `run-java-tests.ps1`/`test_web_patch.py` 均通过；JVM 285 项（`DiagnosticPackTest` 51、`LogFilterTest` 44 等）、UiText 583 条（575 中文文案 + 8 标点）。

### 日志/诊断 UI 实测（Android 15 ATD，临时密钥 APK）

设备/镜像：Android 15 ATD（API 35、WebView 124、1080×1920、en-US）。直接执行 `python tools\android_smoke.py --apk <测试 APK> --serial emulator-5554 --sdk D:\tools\android-sdk --timeout 40` → `SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=93`；同一脚本也在上述完整门禁的 `-SmokeAvd tinyasr_test` 中通过。

| 日志/诊断 UI 项 | 实测证据 |
|---|---|
| 打开日志、搜索提示、分页指示 | 打开后默认最新页；日志 159 条、2 页；`Page 2 / 2 · 100 entries per page`，上一页可用、下一页禁用 |
| 上一页 / 下一页与边界 | 第 2 页→第 1 页：文本变化且上一页禁用、下一页可用；第 1 页→第 2 页文本再次变化；返回末页后下一页禁用 |
| 搜索与清空搜索 | 输入 `onboarding` → `Matched 2 / 159`、第 1 页且文本含搜索词；DEL 清空输入→`Total 159 entries`、恢复第 2 页（最新页） |
| 刷新与缓存命中 | 点刷新→`diagnostics log loaded; chars=15678, entries=162, readBytes=292, unchanged=false`：仅读取新增的 292 字节（相对 15,678 字符总日志），不重读整份日志 |
| 复制本页 + 剪贴板 | `diagnostics copy page; filtered=false, page=2, chars=5663, pageCharsOnly=true`；关闭日志后在“编辑 / 粘贴文本”点“粘贴”→`pasted clipboard into editor (5663 chars)`，与复制长度一致 |
| 下载诊断（取消） | 打开确认框（脱敏未勾选）→取消；`Download/TinyASR` 无新 ZIP、无导出结果日志 |
| 下载诊断（未脱敏） | ZIP **4 条目**（`report.txt`/`page-diagnostic.json`/`tinyasr.log`/`events.jsonl`），`report.txt` 含 `Device:`、`Fingerprint:`、`Log retention:`；页面 JSON 与事件 JSON 可解析 |
| 下载诊断（脱敏） | 勾选复选框（`checked=true`）→ 导出；`Redaction: enabled`、`Device: <redacted>`、`Fingerprint: <redacted>`；`report.txt`/`tinyasr.log`/`page-diagnostic.json`/`events.jsonl` 均不含 `Download/TinyASR` 或 `tinyasr-diagnostics-`（修复前会泄漏） |
| 分享诊断（取消） | 取消确认框；无分享 chooser 日志/界面 |
| 分享诊断（脱敏确认） | 勾选后分享→`diagnostic share chooser opened: tinyasr-diagnostics-share-20261230-180522.zip (7195 bytes), redacted=true`；`dumpsys activity activities` 观察到 `ChooserActivityLauncher` |
| 关于 | 打开“About TinyASR Voice Transcription”，关闭后回到日志对话框 |
| 清空（取消） | 取消确认；未出现 `log cleared by user`，原日志仍显示（175 条） |
| 清空（确认） | 确认后 UI 仅 **2 条**（此前 175 条），不再含 `app process start`；再次导出诊断包，`tinyasr.log` 仅 **359 字符**、包含清空标记且不含 `app process start` |
| 关闭日志、返回主界面 | 关闭日志后回到主界面，编辑弹窗关闭后 Activity 正常退出：日志含 `MainActivity.onDestroy (finishing=true)` 与 `clean exit marker saved` |
| 崩溃与系统干扰 | 无 `com.tinyasr.mobile` 的 `FATAL EXCEPTION`；分享 chooser 触发系统 `com.android.bluetooth` 在其自身蓝牙设备选择器上崩溃（ATD 精简镜像，非本应用），冒烟已将其记录为非本应用崩溃并继续验证 |

### 发现与限制

- **发现并修复**：脱敏导出此前只处理绝对路径和部分媒体扩展名，未隐藏相对路径（如 `Download/TinyASR/tinyasr-diagnostics-….zip`）中的文件名；`report.txt` 的 Structured events 与 `events.jsonl` 也未脱敏。现已新增相对路径规则并对事件流应用同一脱敏，`DiagnosticPackTest` 增补断言。
- **尚未签名发布**：临时验证构建使用临时证书，不能覆盖安装正式版；正式 `dist/TinyASR-Android-1.8.0.apk`、对应 `-source.zip`/`-release.json` 与托管 CI 重验需在提供原发布密钥口令（或由维护者签名）后生成。验证候选产物另存于本地 `build/verification/`（不随 Git 提交）。
- 模拟器证据仅代表 API 35 ATD，不替代实体真机的 64 项清单；真机仍应在日志相关项中复验分页、复制当前页与脱敏导出。
- `android_smoke.py` 仍为可选门禁（`ci.ps1 -SmokeAvd`），不进入默认六步 CI 或托管工作流；其时间/长度依赖实际 UI 状态，日志文本中的时间与大小可能随运行变化。

## v1.7.0 验证摘要（2026-12-30｜托管 CI、跨平台构建与 Android Lint）

最终 APK：`1,059,615` 字节，SHA-256 `b77e05b6fcc1ccfbc36c19198edcd8dc3e00626529f3a1e8c71c6e9fe314a942`（versionCode 23，versionName 1.7.0，证书指纹同 1.1.x，可覆盖升级并保留数据）。权限保持 **7 项**；APK **37 条目**；Java **23 类 / 10,367 行**；两个 WASM、中英文页面、模型清单与 v1.6.9 相同；`UiText` 映射 579 条（571 中文文案 + 8 标点）不变。本版未改应用 Java 行为，APK 仅因版本号与随包 `CHANGELOG`/`CHANGES` 文档同步而重新构建（较 v1.6.9 的 1,055,519 字节增加 4,096 字节）。`dist/TinyASR-Android-1.6.9.apk` 归档到 `dist/old/`；v1.7.0 源码包/发布清单的大小与 SHA-256 只记录在发布清单中，避免自引用。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro -SmokeAvd tinyasr_test -WithLint`（环境变量提供签名密钥）→ **退出码 0**，关键输出（路径分隔符与运行耗时随环境略有差异）：

```text
PATCH_TEST_OK page_sha256=d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2 bytes=108508 en_page_sha256=f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a en_bytes=108188
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
DiagnosticPackTest: passed=50 failed=0
LogFilterTest: passed=31 failed=0
OfflineImportPolicyTest: passed=36 failed=0
WebViewCapabilityPolicyTest: passed=11 failed=0
UiTextTest: passed=33 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
REPRODUCIBLE_OK
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.7.0.apk size=1059615 sha256=b77e05b6fcc1ccfbc36c19198edcd8dc3e00626529f3a1e8c71c6e9fe314a942 entries=37
ANDROID_LINT_TESTS_OK passed=35 failed=0
LINT_OK errors=0 warnings=41 issues=41
SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=4
RELEASE_ARTIFACT_TESTS_OK passed=52
SPDX_OK files=62 license=GPL-3.0-or-later
SOURCE_PACKAGE_OK file=dist/TinyASR-Android-1.7.0-source.zip ... entries=172
RELEASE_MANIFEST_OK file=dist/TinyASR-Android-1.7.0-release.json ...
  build/app-unsigned.apk: identical
  build/app-with-dex.apk: identical
  build/app-aligned.apk: identical
  build/dex/classes.dex: identical
  dist/TinyASR-Android-1.7.0.apk: identical
CI_OK version=1.7.0 (23) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.7.0.apk size=1059615 sha256=b77e05b6fcc1ccfbc36c19198edcd8dc3e00626529f3a1e8c71c6e9fe314a942 e2e=ok repro=identical release=ok
```

- **发布门禁共 6 步**（1 页面契约、2 JVM+清单、3 Chrome E2E、4 签名构建/可选二次复现、5 APK 校验、6 发布产物）+ 可选 `-WithLint`（位于 APK 校验后，先跑 35 项包装器单测再跑 Android Lint）+ 可选 `-SmokeAvd` 模拟器冒烟；均不改变 `CI_OK` 字段。
- **JVM：271 项**：重采样 9 / 续传 23 / 配额 8 / 命名 30 / 字幕 40 / `DiagnosticPackTest` 50 / `LogFilterTest` 31 / `UiTextTest` 33 / `OfflineImportPolicyTest` 36 / `WebViewCapabilityPolicyTest` 11；`MANIFEST_CHECK_OK`（41 文件，revision `fd84d0d9…f056`）。本版未改 Java。
- **页面/i18n 契约**：中文页 108,508 字节 / `d244edd6…`（62 必需 + 11 禁止），英文页 108,188 字节 / `f8630f88…`（23 必需、无 CJK），页面与 97 条 web 替换未改；原生映射 579 条（571 中文 + 8 标点）。
- **Android Lint**：`ANDROID_LINT_TESTS_OK passed=35 failed=0`，随后 `LINT_OK errors=0 warnings=41 issues=41`。41 条 warning 的分布：ObsoleteSdkInt 16、SetTextI18n 11、ApplySharedPref 2、MissingVersion 2、UnusedResources 2、MonochromeLauncherIcon 2、PrivateApi 1、UnusedAttribute 1、AppBundleLocaleChanges 1、SetJavaScriptEnabled 1、DataExtractionRules 1、Overdraw 1。报告位于 `build/lint/lint-results.txt` 与 `.xml`（构建产物，不入库）；Error/Fatal 才阻断，警告保留待评估。未接入专用 SAST。
- **SPDX 与发布工具**：**62 个**自有 `.java`/`.py`/`.ps1` 文件全部通过（v1.6.9 的 58 个 + 4 个新 Python 工具/测试）；发布工具单测 **52 项**通过（51→52，新增源码包包含 `.github/workflows/ci.yml` 的检查）。
- **源码包**：**172 条目**（Android 工程 + 上游源码快照 + `SOURCE-README.md` + `SOURCE-MANIFEST.sha256`，包含 `.github/workflows/ci.yml` 与 4 个新 Python 文件）；两次内部生成字节一致；固定时间戳/排序/权限；`SOURCE-MANIFEST.sha256` 校验全部其他条目；发布清单写入后重新读取校验通过。源码包及发布清单的最终哈希只记录在 `dist/TinyASR-Android-1.7.0-release.json`。
- **APK**：37 条目、7 项权限、23 个 Java 类、v2+v3 签名；`APK_CHECK_OK`；两次构建 5 个阶段全部 identical（`REPRODUCIBLE_OK`）。相对 v1.6.9 仅版本元数据与随包 CHANGELOG/CHANGES 变化；页面、WASM、模型清单、权限与 Java 行为未变。
- **CI 辅助工具与模型夹具**：`test_android_lint.py` 35 项、`test_fetch_ci_models.py` 17 项（在 Windows 独立运行；GitHub Actions 的 host 作业也会运行），`test_release_artifacts.py` 52 项。模型下载器另用真实 `hf-mirror.com` 成功下载并校验全部 4 个夹具：`en-ru-uk.tzf.gz` 33,400,935 字节、`silero_vad.onnx.gz` 1,936,861 字节、`tinylid.bin.gz` 3,877,996 字节、`tinypar.tpar.gz` 714,826 字节（SHA-256 均与清单一致，`--check-only` 通过）。首次全量下载时镜像曾对两个大文件返回 502/429，经退避重试后补齐；下载器默认每镜像 3 次、支持 `Retry-After` 与 3 的幂次退避，GitHub Actions 使用每镜像 4 次并优先 `huggingface.co`、回退 `hf-mirror.com`。4 个模型夹具在托管工作流中由同一脚本获取（本次未在 GitHub 运行该工作流）。

### B. 跨平台与托管 CI 验证

- **Windows 主机门禁（PowerShell 5.1 调用）**：`tools\ci.ps1 -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint` 退出码 0：`PATCH_TEST_OK`、`JAVA_TESTS_OK`（271）、`E2E_OK`、`ANDROID_LINT_TESTS_OK passed=35`、`LINT_OK errors=0 warnings=41`、`CI_OK version=1.7.0 (23) e2e=ok ...`。最终发布门禁见 §A。
- **WSL Ubuntu 22.04（PowerShell 7.7.1、JDK 17、Python 3.10、Node 20、Linux Android SDK 35）**：
  - 主机门禁：`pwsh -NoProfile -File tools/ci.ps1 -SkipE2e -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint -Sdk /opt/android-sdk -ModelsDir /mnt/d/codes/tinyasr/models -UpstreamDir /mnt/d/codes/tinyasr` → 退出码 0，`PATCH_TEST_OK`、`JAVA_TESTS_OK`、`E2E skipped`、`ANDROID_LINT_TESTS_OK passed=35`、`LINT_OK errors=0 warnings=41`、`CI_OK version=1.7.0 (23) apk_check=skipped e2e=skipped repro=skipped release=skipped`。
  - Linux 构建与 APK 校验（在 `/tmp` 的工程副本中用临时测试密钥，非发布密钥）：`build-apk.ps1` 退出码 0，APK `1,059,615` 字节；`check_apk.py --apk ... --root /tmp/tinyasr-linux-build --sdk /opt/android-sdk --version-name 1.7.0 --version-code 23 --cert-sha256 <临时证书指纹>` 退出码 0，`APK_CHECK_OK ... size=1059615 sha256=5fdc693fd65027071873ce707f5e5b2cfffaf81aea3d36632aa968ff58c3a60d entries=37`（SHA-256 因临时密钥与 Windows 发布密钥不同而不同，不代表发布产物）。
  - 限制：Linux 未运行主机 E2E（无 SAPI 语音夹具）；未验证 Linux 两次构建可复现性或跨 OS 字节一致；macOS 未测。
- **GitHub Actions 工作流**：`.github/workflows/ci.yml` 的 YAML 已在本地用 PyYAML 解析（`jobs: host, apk-smoke`；当前 `host` 11 步、`apk-smoke` 5 步）。**首次托管运行 [#9](https://github.com/rickqi/TinyASR/actions/runs/52721840366)（2026-12-30，提交 `bcdf130…`）状态 SUCCESS**：Windows host、Ubuntu host、Ubuntu `apk-smoke` 三个作业均成功（`apk-smoke` 约 35 秒，使用临时测试密钥构建 APK 并完成 `check_apk` 校验）；Windows host 因 runner 未安装 Zira+Huihui 语音而自动跳过 E2E 并写 notice，Ubuntu host 始终跳过 E2E。首次推送与调试期间 run #1–#8 的失败均已定位并修复：`actions/checkout` 在 SHA-256 仓库按提交 SHA 拉取失败 → 改为 `git init --object-format=sha256` + 按 `GITHUB_REF` fetch 重试并校验 `GITHUB_SHA`；`android-actions/setup-android@v3` 在 Node 24 环境失败 → 改用 runner 预装 Android SDK 并校验/按需 `sdkmanager` 安装；Windows Python 重定向输出 cp1252 导致 `test_web_patch.py` 打印中文标记名时 `UnicodeEncodeError` → workflow 顶层设置 `PYTHONUTF8=1`/`PYTHONIOENCODING=utf-8`。工作流不需要 Secret，也不产出发布签名 APK。随包 `CHANGELOG*`/`CHANGES*` 保留发布时点（推送前）的措辞，以保持 APK 字节不变；托管 CI 实际结果以本报告、README 与 Actions 页面为准。

### C. 变更摘要

- **GitHub Actions**：`host` 矩阵（Windows/Ubuntu）安装 JDK 17、Python 3.12、Node 22 与 Android SDK 35/build-tools 35.0.0，按 manifest 缓存/下载 4 个模型，运行 `test_android_lint.py`、`test_fetch_ci_models.py`、`test_release_artifacts.py` 与 `ci.ps1 -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint`；Linux 始终 `-SkipE2e`，Windows 仅在 Zira+Huihui 语音可用时运行 E2E，否则写 notice 跳过；上传 `build/lint`。`apk-smoke` 在 Ubuntu 上用临时密钥执行 `build-apk.ps1`，解析临时证书指纹后运行 `check_apk.py --cert-sha256`。
- **跨平台脚本**：`build-apk.ps1`、`tools/ci.ps1`、`tools/run-java-tests.ps1` 使用平台相关工具后缀、Python 启动器、PowerShell 主机与正斜杠路径；`check_apk.py` 按平台选择 SDK 工具；`e2e_web_test.py` 按 `CHROME_PATH`/PATH/Windows 默认路径发现 Chrome。
- **Android Lint 包装器**：`tools/android_lint.py` 用临时 manifest 注入 minSdk 26/targetSdk 35 后在无 Gradle 工程上运行独立 `lint`，解析 XML，Error/Fatal 失败、Warning 报告；`test_android_lint.py` 35 项单测；`ci.ps1 -WithLint` 可选接入。
- **CI 模型夹具**：`tools/fetch_ci_models.py` 固定 manifest revision/大小/SHA-256 下载 4 个 E2E 模型，`.part` 校验后原子替换，镜像回退、重试、`--check-only`；`test_fetch_ci_models.py` 17 项。
- **文档与源码包**：README、DEVELOPMENT、TEST-REPORT、DEVICE-VALIDATION、OPTIMIZATION-PLAN、CHANGELOG/CHANGES（中英文）同步 v1.7.0；源码包纳入 `.github/workflows/ci.yml`；版本 1.7.0/23。

### D. 限制

- **托管运行**：首次托管运行 run #9 已通过三个作业（见 §B）；但 Windows/Ubuntu 托管 host 均跳过 E2E（Windows 缺 Zira+Huihui 语音；Ubuntu 按配置），托管 `apk-smoke` 仅使用临时测试密钥；Linux 主机 E2E 未运行，macOS 未测。
- **平台限制**：Windows 托管 E2E 依赖镜像中已安装 Zira/Huihui SAPI 语音，缺失时自动跳过；Ubuntu 始终跳过 E2E；macOS 未测。发布签名与渠道分发（GitHub Release/AAB）仍为人工/后续工作。
- **Lint/SAST**：仅接入 Android Lint，当前 0 error / 41 warning；Warning 未修复、未建立 baseline，也未接入独立 SAST。`-WithLint` 默认关闭，需显式启用（托管工作流已启用）。
- **可复现性**：仅验证 Windows 同机同工具链同签名密钥两次构建一致；Linux 仅一次临时密钥构建与静态校验，未比较跨 OS 字节；APK 与源码包的发布哈希以 `dist/TinyASR-Android-1.7.0-release.json` 为准。
- **真机清单**：64 项全部仍待实体设备；本版未改应用行为，未新增真机项。v1.6.9 的离线导入、预检与模拟器实测限制继续适用（见下一节）。

## v1.6.9 验证摘要（2026-12-30｜离线模型导入、WebView 启动预检与模拟器冒烟）

最终 APK：`1,055,519` 字节，SHA-256 `85b4211545c193fa7a86f6b0258b0d5c0df0087d3aa62fb73f1d37e04b7a9dbd`（versionCode 22，versionName 1.6.9，证书指纹同 1.1.x，可覆盖升级并保留数据）。权限保持 **7 项**；APK **37 条目**（新增 `assets/web/capability.html`）；Java **23 类 / 10,367 行**（`MainActivity` 4,480、`WebAssetServer` 1,161、`OfflineModelImporter` 570、`OfflineImportPolicy` 155、`WebViewCapabilityPolicy` 88）；模型清单、两个 WASM、中英文页面与 v1.6.8 相同；`UiText` 映射 579 条（571 中文文案 + 8 标点）。`dist/TinyASR-Android-1.6.8.apk` 归档到 `dist/old/`（1.6.9 源码包/发布清单由第 6 步生成，大小与 SHA-256 记录在发布清单中，避免自引用）。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro -SmokeAvd tinyasr_test`（环境变量提供签名密钥；默认六步 CI 不变，`-SmokeAvd` 为可选模拟器冒烟）→ **退出码 0**，关键输出（时间/字数类数值随运行略有波动）：

```
PATCH_TEST_OK page_sha256=d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2 bytes=108508 en_page_sha256=f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a en_bytes=108188
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
DiagnosticPackTest: passed=50 failed=0
LogFilterTest: passed=31 failed=0
OfflineImportPolicyTest: passed=36 failed=0
WebViewCapabilityPolicyTest: passed=11 failed=0
UiTextTest: passed=33 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
SMOKE_OK package=com.tinyasr.mobile serial=emulator-5554 ui_actions=4
RELEASE_ARTIFACT_TESTS_OK passed=51
SPDX_OK files=58 license=GPL-3.0-or-later
SOURCE_PACKAGE_OK file=dist/TinyASR-Android-1.6.9-source.zip ... entries=165
RELEASE_MANIFEST_OK file=dist/TinyASR-Android-1.6.9-release.json ...
  build\app-unsigned.apk: identical
  build\app-with-dex.apk: identical
  build\app-aligned.apk: identical
  build\dex\classes.dex: identical
  dist\TinyASR-Android-1.6.9.apk: identical
REPRODUCIBLE_OK
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.9.apk size=1055519 sha256=85b4211545c193fa7a86f6b0258b0d5c0df0087d3aa62fb73f1d37e04b7a9dbd entries=37
CI_OK version=1.6.9 (22) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.9.apk size=1055519 sha256=85b4211545c193fa7a86f6b0258b0d5c0df0087d3aa62fb73f1d37e04b7a9dbd e2e=ok repro=identical release=ok
```

- **发布门禁共 6 步**（1 页面契约、2 JVM+清单、3 Chrome E2E、4 签名构建/可选二次复现、5 APK 校验、6 发布产物）+ 可选 `-SmokeAvd` 模拟器冒烟（位于 APK 校验后、第 6 步前；不改变 `CI_OK` 字段）。
- **JVM：271 项**（224→271，新增 47）：重采样 9 / 续传 23 / 配额 8 / 命名 30 / 字幕 40 / `DiagnosticPackTest` 50 / `LogFilterTest` 31 / `UiTextTest` 33 / **`OfflineImportPolicyTest` 36** / **`WebViewCapabilityPolicyTest` 11**；`MANIFEST_CHECK_OK`（41 文件，revision `fd84d0d9…f056`）。
- **页面/i18n 契约**：中文页 108,508 字节 / `d244edd6…`（62 必需 + 11 禁止），英文页 108,188 字节 / `f8630f88…`（23 必需、无 CJK），页面与 97 条 web 替换未改；原生映射 528→**579 条**（571 中文 + 8 标点），新增离线导入、WebView 预检文案，移除未使用的选择器错误键；`UiText.java` 重建为 636 行。
- **SPDX 与发布工具**：**58 个**自有 `.java`/`.py`/`.ps1` 文件全部通过（新增 3 个 Java 类、4 个测试/桥接 Java、1 个 Python 工具）；发布工具单测 **51 项**通过（工具未改）。`check_apk.py` 增加 3 个必需类与 `capability.html` 字节一致性校验。
- **源码包**：**165 条目**（Android 工程 + 已应用 v1.6.2/v1.6.6 补丁的上游源码快照 + `SOURCE-README.md` + `SOURCE-MANIFEST.sha256`）；两次内部生成字节一致；固定时间戳/排序/权限；`SOURCE-MANIFEST.sha256` 校验全部 164 个其他条目；发布清单写入后重新读取校验通过。
- **E2E**：`E2E_OK`；4 个虚拟麦克风实时用例（3 个语言检测 + 1 个连续中文提交）与文件/页面/恢复/上下文等既有用例全部通过。
- **APK**：37 条目、7 项权限、23 个 Java 类、v2+v3 签名；`APK_CHECK_OK`；两次构建 5 个阶段全部 identical。大小由 1,030,871 增至 1,055,519 字节（+24,648），来源为离线导入/预检代码、`UiText`、`capability.html` 与随包文档/版本信息；页面、WASM、模型清单与权限未变。

### B. 实现摘要

- **离线模型导入（F-11）**：`MainActivity` 在“下载与缓存”增加“导入离线模型”按钮，使用系统 `ACTION_OPEN_DOCUMENT` 多选（`CATEGORY_OPENABLE`、`EXTRA_ALLOW_MULTIPLE`、`*/*`、读权限；无系统 OPEN_DOCUMENT 时回退 `ACTION_GET_CONTENT`，仍无则提示）。`OfflineModelImporter` 支持原始官方 `.gz` 多选或 ZIP（根目录/单一顶层目录），ZIP 先暂存至 `cacheDir/offline_import`，由 `ZipFile` 枚举并交给 `OfflineImportPolicy` 预检（允许名、路径穿越/绝对/多级/重复/未知条目、元数据忽略、顶层目录一致性、大小/配额/空间计算）；通过后对每个模型按 `model-manifest.json` 流式计数与 SHA-256 写入 `filesDir/models/<name>.importing`，精确大小与哈希匹配后原子改名并调用 `WebAssetServer.markModelVerified()` 写 `.verified`；失败/取消删除临时文件，`cleanupStaleParts()` 同时清理遗留 `.importing`。已有有效缓存跳过，损坏缓存仅在成功校验后替换。
- **缓存互斥与 UI**：`WebAssetServer.beginImport()` 在同一 `stateLock` 下要求无活动下载、无清理、无并发导入；导入期间 `serveModel()` 返回可重试 503，`deleteCached()`/`clearCache()` 拒绝；`endImport()` 恢复。导入前按 `fitsQuota()`（当前缓存+新增 ≤ 限额）与 `fitsFreeSpace()`（可用 ≥ 新增 + 16 MiB）拒绝超限；ZIP 暂存上限为清单总字节 + 64 MiB。进度对话框显示当前模型/序号并可取消，结束后显示成功/已存在/失败明细与原因；日志只记录模型名/结果/字节/耗时，不记录 URI/本地路径。
- **WebView 启动前能力预检（S-06）**：`MainActivity.onCreate()` 改为先装载 `WebAssetServer.CAPABILITY_URL` 的本地只读 `assets/web/capability.html`（3 秒超时），原生先查 `WebView.getCurrentWebViewPackage()`；探针脚本检测 16 个必需能力（WebAssembly Module/Instance/Memory/validate、Worker、fetch/Response、Promise、Blob、URL.createObjectURL、TextDecoder、AudioContext、AudioWorkletNode/addModule、OfflineAudioContext）与 2 个可选能力（`navigator.mediaDevices.getUserMedia`、`SharedArrayBuffer`+`crossOriginIsolated`）。`parseCapabilityProbe()` 解析 `evaluateJavascript` 的双层 JSON 编码，`WebViewCapabilityPolicy` 对提供方缺失/超时/探测失败/缺必需能力 fail-closed；探针加载期间 `trustedPage=false`，`onPageFinished` 对探针路径提前返回，不触发分享导入/引导/页面就绪；通过后只加载一次主页面，失败显示不可取消对话框（缺失能力、提供方/版本、重试/打开 WebView 设置/退出应用），从设置返回 `onResume` 自动重探。
- **清单与权限**：`AndroidManifest.xml` 只增加 `<queries>`（`OPEN_DOCUMENT`/`GET_CONTENT` + `*/*`）让 Android 11+ `resolveActivity()` 能看到系统选择器；权限仍为 7 项。**模拟器冒烟（E-01 部分）**：新增 `tools/android_smoke.py`，支持 `--avd` 自启无窗口模拟器/`--serial` 复用设备/`--sdk`/`--adb`/`--emulator`/`--keep-emulator`；流程为安装→`pm clear`→冷启动→等待预检通过与主页面完成日志→解析 `uiautomator dump` 关闭可取消的离线准备失败提示与首启引导（兼容中英文）→打开菜单/诊断对话框，校验搜索提示与 Refresh →关闭并 Back 退出→校验 `onDestroy(finishing=true)`/clean 退出标记且无 `FATAL EXCEPTION`。`tools/ci.ps1` 增加可选 `-SmokeAvd`，默认六步不变。首版不覆盖下载/转写。

### C. 模拟器实测（Android 15 / API 35 ATD，WebView 124.0.6367.219，1080×1920，无网络）

使用 v1.6.9 代码的定稿构建（与最终 CI 构建的 Java/资产/资源一致）；模拟器因网络不可达无模型缓存，以下在最终 CI 前分步执行并保留证据到本节（最终 CI 的 `-SmokeAvd` 另行复验最终 APK 的启动/预检/诊断/退出）。**ATD 镜像不含 DocumentsUI/系统文件选择器**，导入链路使用仅在本机临时编译、安装、测试后卸载的测试选择器/ContentProvider（不属于项目，不随 APK 发布）；真实系统选择器留待真机 D-O1。

1. **启动前预检（正向）**：`MainActivity` 冷启动日志：`capability preflight started; provider=com.android.webview 124.0.6367.219` → `onPageFinished .../web/capability.html` → `capability preflight passed; optionalMissing=[sharedArrayBuffer]` → `onPageFinished .../web/index.html`；约 0.17 秒（受日志时间戳精度影响）。`sharedArrayBuffer/SharedArrayBuffer` 因未跨源隔离为可选缺失，未阻断；主页面未提前触发业务。
2. **ZIP 离线导入**：通过“模型缓存 → Import offline models”选入含 `silero_vad.onnx.gz`、`tinylid.bin.gz`、`tinypar.tpar.gz`、`en-ru-uk.tzf.gz` 的单顶层目录 ZIP（39,911,420 字节）；日志 `offline import started; selected=1` → 4 次 `offline model imported` → `offline import finished; ok=4, skipped=0, failed=0, bytes=39930618, ms=362`；摘要 “Imported: 4, already cached: 0, failed: 0”；缓存对话框显示 38.08 MiB、限额 300 MiB，列出已导入条目。
3. **离线重启与转写**：强停后无网络重启，预检通过，日志 `cache hit`（tinylid/silero/tinypar/en-ru-uk），页面 `Ready`；通过 `ACTION_SEND` 发送 `tl_en.wav`（测试 ContentProvider 临时授权），日志 `shared file copied: tl_en.wav (253486 bytes)` → `Detected English (72%)` → `cache hit: en-ru-uk.tzf.gz` → `Done (English): about 10.3× faster than real time`，全程未发起模型下载。
4. **原始文件多选与校验**：向测试选择器提供真实 `ja.tzf.gz`（38,764,152 字节，与清单匹配）、损坏的 `ko.tzf.gz`（87 字节）与未知名 `notamodel.gz`；选“all .gz”返回 3 个 URI；结果 `ok=1, skipped=0, failed=2, bytes=38764152`，摘要显示 `notamodel.gz: The file name is not in the allowed model manifest`、`ko.tzf.gz: File size does not match the manifest`、`ja.tzf.gz` 成功；缓存列出 `ja.tzf.gz`，导入前有效缓存保持不变。
5. **缓存限额与路径穿越**：将限额设为 60 MiB（当前 38.08 MiB）后选择真实 `zh.tzf.gz`（35.5 MiB）原始文件：`offline import refused by cache quota; current=39930618, incoming=37248428, quotaMb=60`，结果 `Imported: 0, ...`，无写入；选择含 `../zh.tzf.gz` 的 ZIP：`ZipException: Invalid zip entry path: ../zh.tzf.gz` → 失败。该次测试的构建早于最终提示映射，UI 显示通用 `Could not read the offline bundle`；ZIP 在所有构建均被拒绝且未写入，最终代码已将 `Invalid zip entry path` 映射为“离线包包含不安全的路径”，该最终文案未在模拟器复测。
导入后的缓存目录检查（含步骤 4 的 `ja.tzf.gz`）：`/data/data/com.tinyasr.mobile/files/models/` 有 5 个模型（`silero_vad.onnx.gz`、`tinylid.bin.gz`、`tinypar.tpar.gz`、`en-ru-uk.tzf.gz`、`ja.tzf.gz`）及对应 `.verified`，各 `.verified` 哈希与内置清单一致；无 `.importing`/`.part` 残留。
6. **冒烟脚本**：`python tools/android_smoke.py --apk dist/TinyASR-Android-1.6.9.apk --serial emulator-5554`（v1.6.9 代码测试构建，未 --avd 自动清理；等价于 `--avd tinyasr_test` 复用已启动模拟器）与 `--avd tinyasr_test --sdk D:\tools\android-sdk` 均输出 `SMOKE_OK package=com.tinyasr.mobile ... ui_actions=4`，包含自动启动/清理模拟器、离线准备提示关闭、跳过引导、诊断搜索提示/刷新按钮校验、Back 退出后 `MainActivity.onDestroy(finishing=true)`/`clean exit marker saved` 与无 FATAL；`--avd` 会自行清理启动的模拟器；如主机为 Windows，模拟器的 `-kill -sleep 20` 辅助进程/日志句柄可能短暂残留，属已知平台行为。

### D. 限制

- **无实体真机**：64 项真机清单仍待执行，包含 v1.6.9 新增 D-O1～D-O4（真实系统文件选择器/来源、拒绝、空间/限额/下载互斥/取消、跨重启）与 D-W1～D-W3（旧/缺失 WebView 负向对话框、从设置返回重试）；真实大字体下“导入离线模型”按钮/摘要布局未验证。
- **模拟器测试选择器**：ATD 无 DocumentsUI；临时测试选择器用于验证 SAF 调用、provider URI 读取、多选与内容校验路径，不代表各厂商文件选择器行为。
- **未在模拟器执行的分支**：导入中取消（大文件导入在约 0.36–0.5 秒内完成，无法手工点中取消）、空间不足拒绝（策略由 JVM 测试覆盖）、下载进行中拒绝（无网络/无活动下载，由 `beginImport` 互斥代码路径保证，真机 D-O3 待测）；坏缓存的成功替换未单独构造；最终文案“离线包包含不安全的路径”仅代码检查（ZIP 已在旧构建被拒绝）。
- **WebView 负向 UI**：本环境只有 WebView 124，无法安装旧/缺失 WebView；提供方缺失、超时、探测错误、缺必需能力、可选缺失的判定由 11 项 JVM 测试覆盖，阻断对话框正/负向 UI 未在设备上实际走查；预检只检查高层 JS 能力，不检查 SIMD 等全部引擎特性，若页面随后失败仍走原有失败页/恢复。
- **冒烟范围**：`android_smoke.py` 首版不下载模型、不转写、不覆盖离线导入/分享导入；需要 AVD、emulator、adb 与硬件加速，默认未纳入六步 CI。`--avd` 在成功/失败退出后可能短暂残留模拟器 kill helper 及其日志句柄，脚本已尝试清理；不视为功能失败。
- **发布状态**：最终 CI 以 `TEST-REPORT.md` §A/§7 和 `dist/TinyASR-Android-1.6.9-release.json` 为准；源码包/发布清单的自身哈希不写入本文档。

## v1.6.8 验证摘要（2026-12-30｜日志保存与检索优化）

最终 APK：`1,030,871` 字节，SHA-256 `6a6a5ac0705ff9fe825125e96adf6269d81233754ce7920b2b39d660e7fdb290`（versionCode 21，versionName 1.6.8，证书指纹同 1.1.x，可覆盖升级并保留数据）。权限保持 **7 项**；APK **36 条目**；Java **20 类 / 9,043 行**（`MainActivity` 4,100、`DiagLog` 646、`LogFilter` 174、`UiText` 585 行）；模型清单、两个 WASM、中英文页面与 v1.6.7 相同；`UiText` 映射 528 条。`dist/TinyASR-Android-1.6.7.apk`、`dist/TinyASR-Android-1.6.7.apk.idsig` 归档到 `dist/old/`，旧版源码包与发布清单移出 `dist/`。当前源码包 `dist/TinyASR-Android-1.6.8-source.zip`（156 条目）与发布清单 `dist/TinyASR-Android-1.6.8-release.json` 的大小与 SHA-256 记录在发布清单中（不写入包内文档，避免自引用）。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，关键输出（时间/字数类数值随运行略有波动）：

```
PATCH_TEST_OK page_sha256=d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2 bytes=108508 en_page_sha256=f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a en_bytes=108188
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
DiagnosticPackTest: passed=50 failed=0
LogFilterTest: passed=31 failed=0
UiTextTest: passed=33 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
RELEASE_ARTIFACT_TESTS_OK passed=51
SPDX_OK files=50 license=GPL-3.0-or-later
SOURCE_PACKAGE_OK file=dist/TinyASR-Android-1.6.8-source.zip ... entries=156
RELEASE_MANIFEST_OK file=dist/TinyASR-Android-1.6.8-release.json ...
  build\app-unsigned.apk: identical
  build\app-with-dex.apk: identical
  build\app-aligned.apk: identical
  build\dex\classes.dex: identical
  dist\TinyASR-Android-1.6.8.apk: identical
REPRODUCIBLE_OK
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.8.apk size=1030871 sha256=6a6a5ac0705ff9fe825125e96adf6269d81233754ce7920b2b39d660e7fdb290 entries=36
CI_OK version=1.6.8 (21) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.8.apk size=1030871 sha256=6a6a5ac0705ff9fe825125e96adf6269d81233754ce7920b2b39d660e7fdb290 e2e=ok repro=identical release=ok
```

- **发布门禁共 6 步**：1) 页面补丁契约；2) JVM **224 项** + 模型清单；3) Chrome E2E；4) 签名构建（`-CheckRepro` 构建两次）；5) APK 静态校验；6) 发布产物（`test_release_artifacts.py` + `release_artifacts.py`）。步骤与 v1.6.7 相同，无新增门禁参数。
- **JVM：224 项**（较 v1.6.7 +10）：重采样 9 / 续传决策 23 / 配额淘汰 8 / 录音命名 30 / 字幕 40 / `DiagnosticPackTest` 50 / **`LogFilterTest` 31（21→31）** / `UiTextTest` 33；`MANIFEST_CHECK_OK`（41 文件，revision `fd84d0d9…f056`）。新增 10 项覆盖 `LogFilter.Index` 复用、真实 `page-status` 错误形态、大小写/标签/级别、CRLF、空/null、2000 条大日志检索等。
- **页面/i18n 契约**：中文页 108,508 字节 / `d244edd6…`（**62 必需 + 11 禁止**），英文页 108,188 字节 / `f8630f88…`（**23 必需**、无 CJK）；页面与英文替换 97 条均未改。原生映射 524→**528 条**（520 中文文案 + 8 标点辅助），新增“出错：”“复制失败”“刷新”“清空诊断日志？”及清空确认文案，移除旧 `tag:engine` 搜索提示与“(仅显示最近日志；更早内容已滚动)”；`gen_ui_text.py` 重建 `UiText.java`（585 行）与仓库一致，`test_web_patch.py --skip-node` 通过（`PATCH_TEST_OK`）。
- **SPDX 与发布工具**：**50 个**自有 `.java`/`.py`/`.ps1` 文件全部通过；发布工具单测 **51 项**通过（工具未改）。
- **源码包**：156 条目（Android 工程 + 已应用 v1.6.2/v1.6.6 补丁的上游源码快照 + `SOURCE-README.md` + `SOURCE-MANIFEST.sha256`）；内部两次生成字节一致；固定时间戳/排序/权限；`SOURCE-MANIFEST.sha256` 校验全部 155 个其他条目；发布清单写入后重新读取校验通过。
- **E2E**：`E2E_OK`；4 个虚拟麦克风实时用例（3 个语言检测 + 1 个连续中文提交）与文件/页面/恢复/上下文等既有用例全部通过。本版未改页面/WASM/模型。
- **APK**：36 条目、7 项权限、20 个 Java 类、v2+v3 签名；`APK_CHECK_OK`；两次构建 5 个阶段全部 identical。大小由 1,022,679 增至 1,030,871 字节（+8,192），来源为日志功能代码/映射与随包更新文档、版本信息；页面、WASM、模型清单与权限未变。

### B. 实现摘要

- **`LogFilter.Index`（检索性能）**：一次解析并缓存每条日志的小写文本与全文；`filter(Index, query)` 可对同一快照重复执行任意关键词/`tag:`/`level:` AND 查询，空查询直接返回全文；保留旧 `filter(String, String)` 兼容入口。索引构建与筛选均在后台线程，避免每次输入重新解析、重复小写化整份日志。
- **日志保留与合并（保存）**：`DiagLog.MAX_BYTES` 由 1.5 MiB 提高到 **2 MiB**；`readAll()` 按旧段在前、当前段在后合并 `tinyasr.old.log` + `tinyasr.log`（按换行拼接，不再按字节截断）；`readEvents()` 同样合并 `events.old.jsonl` + `events.jsonl`（事件单段上限仍 1 MiB）。诊断包结构保持 **4 条目**（`report.txt`、`page-diagnostic.json`、`tinyasr.log`、`events.jsonl`），后两者含合并历史；`clear()` 清空/删除当前与旧段日志及事件。`report.txt` 在 `App state:` 后新增 `Log retention: log=…B, oldLog=…B, events=…B, oldEvents=…B (per-log-segment limit 2097152B)`。
- **错误级别与提示**：`NativeBridge.log()` 对 `tag=page-status` 且消息为本地化“出错：”/`Error: `、“启动失败”或“模型下载失败”开头的日志，改以 `ERROR` 经既有 `DiagLog.fromJs` 限频写入（JS 其他级别不变）；搜索提示改为实际存在的 `tag:page-status / level:error`。JVM 与模拟器验证 `level:error tag:page-status` 可检索。页面 JS/WASM 未改。
- **日志对话框（检索与操作一致性）**：`showLogsDialog()` 重写——输入 150 ms 防抖后在 `ioExecutor` 用可复用索引筛选，以 `filterGen`/`loadGen` 拦截过期结果；计数行改为“计数 + **刷新**”横向布局，刷新重读日志、重建索引并按当前搜索词重新筛选；导出回调改为 `exportDiagnosticsAsync(Runnable afterExport, boolean redact)`，下载/分享完成后重载并保持当前筛选（不再用完整日志覆盖显示却不更新计数/复制缓冲）；清空新增二次确认 AlertDialog，取消不删、确认后重载；复制捕获 `setPrimaryClip` 失败、记录错误并提示；`NativeBridge` 引擎错误弹窗的导出保持非脱敏直接导出。
- **操作留痕**：记录对话框打开/关闭（关闭含持续时间、是否筛选、匹配/总数）、刷新、加载（字符数/条数/耗时）、筛选（仅 `queryLen`/`matched`/`total`/耗时，不记录搜索原文）、离开筛选状态、复制（`filtered`/`chars`；空则跳过）、下载/分享确认框打开、清空确认打开/取消/确认、导出请求/结果与导出后刷新。
- **退出与生命周期**：`DiagLog.init()` 用 `processStartLogged` 确保每个真实进程只记一次 `===== app process start =====`，同进程 Activity 重建不再重复；新增 SharedPreferences `diag_state.clean_exit_ms`，`MainActivity.onDestroy()` 记录 `finishing=…` 且仅在 `isFinishing()` 时 `markCleanExit()`；新进程 `init()` 检查并报告 `previous exit marker: clean onDestroy at …` 或 `absent (first run, force-stop, system kill, or abnormal exit)`，并清除旧标记；`onTrimMemory(level≥UI_HIDDEN)` 记 `lifecycle` INFO、`onLowMemory()` 记 WARN。
- **版本与映射**：`build-apk.ps1` 默认版本 1.6.8 / 21；`ui_i18n_en.json` 528 条；`UiText.java` 重建为 585 行；`CHANGELOG`/`CHANGES` 增 v1.6.8 说明（随包文档已同步 `assets/licenses`）。

### C. 模拟器实测（Android 15 / API 35 ATD，WebView 124.0.6367.219，1080×1920）

模拟器安装的是 **versionCode 21 的代码定稿构建**（更新随包版本文档前的构建；代码与最终一致，最终 CI 重新构建的 APK 为上述 1,030,871 字节）。使用真实 UI 操作并对照 logcat 与导出 ZIP：

1. **打开与提示**：菜单标题 `Menu · 1.6.8 (21)` → `Diagnostic log`；对话框显示 `Total 509 entries`、新提示 `Search log: keyword, or tag:page-status / level:error`，计数行右侧出现 **Refresh**，Copy/Download/Share/Clear/About/Close 均可见可点。
2. **筛选与复制**：输入 `tag:page-status` → `Matched 37 / 509 entries`（logcat `diagnostics filter applied; queryLen=15, matched=37, total=509, ms=1`）；点 Copy → `diagnostics copy; filtered=true, chars=3721`、`copied Diagnostic log to clipboard (3721 chars)`。
3. **刷新保留筛选**：点 Refresh → `Matched 37 / 514 entries`；`diagnostics log refresh requested`、`diagnostics log loaded; chars=56633, entries=514, ms=19`、`diagnostics filter applied; queryLen=15, matched=37, total=514, ms=2`。
4. **导出与状态一致**：Download 确认框（含脱敏复选项）→ 导出 `tinyasr-diagnostics-20261230-091120.zip` **16,236 字节、4 条目**：`events.jsonl` 10,310 / `page-diagnostic.json` 988 / `report.txt` 69,649 / `tinyasr.log` 57,407 字节。`report.txt` 含 `App: 1.6.8 (21)` 与 `Log retention: log=57407B, oldLog=0B, events=10310B, oldEvents=0B (per-log-segment limit 2097152B)`。导出后界面仍为 `tag:page-status`，计数 `Matched 37 / 520 entries`（自动重载并保持筛选；`log loaded; chars=57249, entries=520, ms=7`，筛选 `ms=0`）。
5. **清空确认**：点 Clear → `Clear diagnostic log?` 说明“清空当前日志、滚动日志与结构化事件且无法恢复”；第一次点 CANCEL → `diagnostics clear cancelled`，日志保留；再次点 Clear → CLEAR → `diagnostics clear confirmed`、`[diag] log cleared`、`log cleared by user`，刷新后 `Matched 0 / 2 entries`、日志区 `No matching log entries.`（搜索词保留）。
6. **关闭留痕**：Close 后 logcat `diagnostics dialog closed; durationMs=111045; filterActive=true; matched=0; total=2`。
7. **干净退出标记**：Back 结束 Activity → `MainActivity.onDestroy (finishing=true)`、`clean exit marker saved (onDestroy)`；`am force-stop` 后冷启动新进程（PID 1631→2050）→ `[diag] ===== app process start =====`、`previous exit marker: clean onDestroy at 12-30 09:12:25.967`。
8. **后台回收与异常退出**：Home 后 logcat `[lifecycle] onTrimMemory level=20`；`adb shell am kill com.tinyasr.mobile` 后重新启动（PID 2050→2153）→ `previous exit marker: absent (first run, force-stop, system kill, or abnormal exit)`，未误报 clean。
9. **旧滚动段与旧事件合并**：以 root 写入 157 字节 `tinyasr.old.log`（含 `old-rotation-marker` 的 `[ERROR] [page-status]` 行）与 104 字节 `events.old.jsonl`（含 `old_event_marker`）后重启 → 打开日志 `Total 123 entries`；搜索 `rotation` → `Matched 1 / 123 entries`，日志区显示旧段 ERROR 行。再次导出 `tinyasr-diagnostics-20261230-091420.zip`：`events.jsonl` 2,564 / `page-diagnostic.json` 988 / `report.txt` 18,601 / `tinyasr.log` 14,102 字节；`report.txt` 的 `Log retention: log=13945B, oldLog=157B, events=2460B, oldEvents=104B (per-log-segment limit 2097152B)`；导出的 `events.jsonl` 含 `old_event_marker`、`tinyasr.log` 含旧 ERROR 行。
10. **收尾**：`adb emu kill` 后 `adb devices` 为空，测试用临时 ZIP/UI dump/模拟器日志已清理。

### D. 限制

- **无实体真机**：以上仅为 Android 15 ATD 模拟器实测；v1.6.8 新增“刷新”按钮与较长搜索提示改变诊断对话框布局，150%/200% 字体、小屏、横屏和真实长日志滚动的表现仍需真机按 `DEVICE-VALIDATION.md` D-A2/D-A3 复验；62 项真机清单（含 v1.6.6 起连续中文长录音复验 D-E1）仍待执行。
- **退出原因边界**：clean/absent 仅依据应用进程是否正常执行 `MainActivity.onDestroy(isFinishing)` 写入标记；`absent` 不能区分强制停止、系统杀进程、原生崩溃或 ANR，原生崩溃/ANR 堆栈仍需系统 logcat（应用日志无此能力）。
- **保留边界**：日志仅保留当前段 + 上一滚动段（每段上限 2 MiB，approximate），事件保留当前 + 旧段（每段上限 1 MiB）；更早日志会被覆盖/删除。当前/旧段合并读取，不意味着无限历史。
- **对话框快照**：日志对话框仍只在打开/刷新/操作后重载，不自动轮询；对话框打开期间的新日志需点 Refresh 才能看到；筛选日志不记录搜索原文（隐私取舍），因此不能从日志回放用户搜了什么。
- **测试范围**：模拟器通过 `force-stop` 与 `am kill` 验证标记，未制造真实原生崩溃/ANR；大字体、真实长时滚动、跨语言标签搜索仅部分覆盖；未改识别引擎，长录音/WASM 行为未在本版重新实测。
- **发布状态**：已纳入 v1.6.8 发布提交并推送至 `origin/main`；该提交汇总 v1.6.3–v1.6.8 的源码、文档与发布制品，v1.6.3–v1.6.7 未单独形成提交历史。

## v1.6.7 验证摘要（2026-12-30｜发布工程与合规收尾）

最终 APK：`1,022,679` 字节，SHA-256 `9bc4182d598b74cc62944f6a11e44a264987c60a53a98c62b0da6a2ef7739ae1`（versionCode 20，versionName 1.6.7，证书指纹同 1.1.x，可覆盖升级）。权限保持 **7 项**；APK **36 条目**；Java **20 类 / 8,809 行**（逻辑未改，每个 Java 源文件增加 2 行 SPDX 许可头/版权行）；模型清单、WASM、中英文页面与 v1.6.6 相同。新增源码包 `dist/TinyASR-Android-1.6.7-source.zip`（156 条目：Android 工程 + 已应用 v1.6.2/v1.6.6 补丁的上游引擎源码快照 + `SOURCE-README.md` + `SOURCE-MANIFEST.sha256`）与发布清单 `dist/TinyASR-Android-1.6.7-release.json`；二者的最终大小与 SHA-256 记录在发布清单中（不写入包内文档，避免自引用，以 `dist/TinyASR-Android-1.6.7-release.json` 为准）。`TinyASR-Android-1.6.6.apk` 归档到 `dist/old/`。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，关键输出（时间/字数类数值随运行略有波动）：

```
PATCH_TEST_OK page_sha256=d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2 bytes=108508 en_page_sha256=f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a en_bytes=108188
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
DiagnosticPackTest: passed=50 failed=0
LogFilterTest: passed=21 failed=0
UiTextTest: passed=33 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
RELEASE_ARTIFACT_TESTS_OK passed=51
SPDX_OK files=50 license=GPL-3.0-or-later
SOURCE_PACKAGE_OK file=dist/TinyASR-Android-1.6.7-source.zip ... entries=156
RELEASE_MANIFEST_OK file=dist/TinyASR-Android-1.6.7-release.json ...
  build\app-unsigned.apk: identical
  build\app-with-dex.apk: identical
  build\app-aligned.apk: identical
  build\dex\classes.dex: identical
  dist\TinyASR-Android-1.6.7.apk: identical
REPRODUCIBLE_OK
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.7.apk size=1022679 sha256=9bc4182d598b74cc62944f6a11e44a264987c60a53a98c62b0da6a2ef7739ae1 entries=36
CI_OK version=1.6.7 (20) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.7.apk size=1022679 sha256=9bc4182d598b74cc62944f6a11e44a264987c60a53a98c62b0da6a2ef7739ae1 e2e=ok repro=identical release=ok
```

- **发布门禁共 6 步**：1) 页面补丁契约；2) JVM 214 项 + 模型清单；3) Chrome E2E；4) 签名构建（`-CheckRepro` 构建两次）；5) APK 静态校验；6) 发布产物（`test_release_artifacts.py` + `release_artifacts.py`）。新增参数 `-UpstreamDir`（默认同级 `tinyasr`）与 `-SkipReleaseArtifacts`。
- JVM 维持 **214 项**（`DiagnosticPackTest` 50、`LogFilterTest` 21、`UiTextTest` 33 等）；新增发布工具单测 **`RELEASE_ARTIFACT_TESTS_OK passed=51`**（SPDX 缺失/位置、源码包内容与排除、确定性、内部清单篡改、发布清单篡改、CLI 等）。
- SPDX：**50 个**自有 `.java`/`.py`/`.ps1` 文件全部通过（既有 48 个 + 本版新增 `tools/release_artifacts.py`、`tools/test_release_artifacts.py`）；重新运行 `python tools\gen_ui_text.py` 生成的 `UiText.java` 与仓库文件一致（524 条映射，581 行，含 2 行许可头）。
- 源码包：内部两次生成字节一致；固定时间戳/排序/权限；`SOURCE-MANIFEST.sha256` 校验全部 155 个其他条目；源码包通过 `verify_source_zip`。发布清单写入后重新读取并与重新计算值比较通过。
- E2E：4 个虚拟麦克风实时用例继续通过（3 个语言检测 + 1 个连续中文提交；连续中文用例约 23 秒时 `paragraphs=1`、`segments=5`）；文件/页面/恢复/上下文等既有用例全部通过。
- APK：36 条目、7 项权限、20 个 Java 类、v2+v3 签名；`APK_CHECK_OK`；两次构建 5 个阶段全部 identical。APK 大小由 1,018,583 增至 1,022,679 字节，来源为随包许可/更新文档与版本信息的更新；Java 逻辑、页面与 WASM 未变。

### B. 实现摘要

- **SPDX 许可头（C-05）**：48 个既有自有源码（20 个 `app/src/main/java` 类、16 个 `tools/java-tests` 测试/桥接类、9 个 Python 工具、3 个 PowerShell 脚本）与 2 个新增工具统一加入 `SPDX-License-Identifier: GPL-3.0-or-later` 与 `Copyright (C) 2026 TinyASR Android contributors`；Java 在 `package` 前、Python 在 shebang 后、PowerShell 在 `#requires` 后；`tools/gen_ui_text.py` 的 `UiText.java` 模板同步。上游 TinyASR 文件未改。
- **`tools/release_artifacts.py`**：白名单收集 Android 工程（`app/src`、`tools`、`docs`、根目录文档/构建脚本）与上游源码（`Cargo.toml`、`Cargo.lock`、`LICENSE`、`README.md`、`src`、`include`、`web`），跳过 `.git`、`__pycache__`、`node_modules`、`target`、`models` 与 `.pyc/.pyo`；包内生成 `SOURCE-README.md`（布局、构建命令、WASM 重建与路径敏感说明、许可证）与 `SOURCE-MANIFEST.sha256`。固定 1980-01-01 时间戳、固定权限、排序条目；内部两次生成要求 SHA-256 相同。发布清单字段：版本、APK/源码包文件/大小/SHA-256、两个 WASM、中英文页面、模型清单 revision/41 文件/哈希、上游基线 `39021c5…`、两个补丁哈希、SPDX 文件数与许可。
- **`tools/test_release_artifacts.py`**：隔离临时目录中的 51 项断言，不依赖 Android SDK、网络或真实模型。
- **`tools/ci.ps1`**：步骤编号由 5 步改为 6 步，新增第 6 步并扩展最终 `CI_OK` 输出（`release=ok`）；新增 `-UpstreamDir`、`-SkipReleaseArtifacts`。
- 功能面未改：Java 业务逻辑、`prepare_web_assets.py` 生成页面、WASM 二进制、`model-manifest.json` 与权限均与 v1.6.6 相同；仅版本号（1.6.7 / 20）、随包文档与源码许可头变化。

### C. 分项验证

- `python tools\release_artifacts.py --check-spdx` → `SPDX_OK files=50 license=GPL-3.0-or-later`。
- `python tools\test_release_artifacts.py` → `RELEASE_ARTIFACT_TESTS_OK passed=51`：覆盖 SPDX 干净/缺失/位置过晚、源码包白名单与排除项、固定时间戳/排序、两次生成一致、输入 mtime 不影响而内容影响哈希、内部清单篡改检测、发布清单字段/确定性/篡改检测/缺失 APK 报错与 CLI 路径。
- 最终 CI 第 6 步输出 `SPDX_OK`、`SOURCE_PACKAGE_OK`（156 条目）、`RELEASE_MANIFEST_OK`；最终 APK 校验与 1.6.6 归档见 `APK_CHECK_OK`/§7。
- 模拟器/真机：本版无新增界面或原生行为，未重新启动模拟器；v1.6.5 的模拟器实测记录与 v1.6.6 的主机 E2E 记录保留在对应历史摘要中。

### D. 限制

- **无实体设备**：v1.6.7 未新增真机可验证行为，62 项真机清单仍待执行；v1.6.6 连续中文实时提交仍需在 HUAWEI SGT-AL10 等实体设备上做长时间录音、后台/锁屏复验（D-E1）。
- **源码包边界**：不含模型权重与签名密钥，不能离线重建出已签名 APK；WASM 内嵌本机源码路径，跨机器/不同检出路径重编的字节一致性未承诺（APK 使用包内既有 WASM）。源码包假设解压后 `tinyasr-android/` 与 `tinyasr/` 同级。
- **未交付项**：托管 CI（如 GitHub Actions）、Linux/跨平台构建与 Lint/SAST、模拟器 smoke 脚本化、S-06 WebView 能力探测、F-11 离线包导入等仍在优化台账中；v1.6.7 交付时未单独 commit/push，相关改动已随 v1.6.8 发布提交推送。

## v1.6.6 验证摘要（2026-12-29｜长录音连续语音实时提交修复）

最终 APK：`1,018,583` 字节，SHA-256 `6fe3d1fae6b6a21903eb7f06b5831d5143de1b743555cf233d7e7f0393885354`（versionCode 19，versionName 1.6.6，证书指纹同 1.1.x，可覆盖升级）。权限保持 **7 项**；APK **36 条目**；Java **20 类 / 8,769 行**（本版未改 Java）；模型清单、中文/英文页面与 v1.6.5 相同；WASM 重编为 `tinyasr.wasm` **888,328 字节 / `6963555c6aaf2720409b1b76457e1f27f4788b3d2ac61b2b00aa480ce1a7cb7f`**、`tinyasr-relaxed.wasm` **884,414 字节 / `68450da63ff7145c1c41ec8846118ff53c1c1f94dc9559bf3693739e048e1650`**。`TinyASR-Android-1.6.5.apk` 归档到 `dist/old/`。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，关键输出：

```
PATCH_TEST_OK page_sha256=d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2 bytes=108508 en_page_sha256=f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a en_bytes=108188
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
DiagnosticPackTest: passed=50 failed=0
LogFilterTest: passed=21 failed=0
UiTextTest: passed=33 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
[live-zh-in-en-locale] locale=en-US saved=None packs=['zh.tzf.gz'] first_pack_sec=2.04 chars=8 cjk=True
[live-en-in-zh-locale] locale=zh-CN saved=None packs=['en-ru-uk.tzf.gz'] first_pack_sec=7.14 chars=97 cjk=False
[live-saved-en-preload] locale=en-US saved=en packs=['en-ru-uk.tzf.gz'] first_pack_sec=1.04 chars=8 cjk=False
[live-long-zh-commit] audio_s=22 chars=79 paragraphs=1 segments=5 elapsed=22.1s active=True error=''
  build\app-unsigned.apk: identical
  build\app-with-dex.apk: identical
  build\app-aligned.apk: identical
  build\dex\classes.dex: identical
  dist\TinyASR-Android-1.6.6.apk: identical
[CI 4/5] reproducibility: identical across two builds (REPRODUCIBLE_OK)
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.6.apk size=1018583 sha256=6fe3d1fae6b6a21903eb7f06b5831d5143de1b743555cf233d7e7f0393885354 entries=36
CI_OK version=1.6.6 (19) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.6.apk size=1018583 sha256=6fe3d1fae6b6a21903eb7f06b5831d5143de1b743555cf233d7e7f0393885354 e2e=ok repro=identical
```

- **JVM：214 项断言**（与 v1.6.5 相同）：重采样 9 / 续传决策 23 / 配额淘汰 8 / 录音命名 30 / 字幕 40 / `DiagnosticPackTest` 50 / `LogFilterTest` 21 / `UiTextTest` 33；`MANIFEST_CHECK_OK`（41 文件，revision `fd84d0d9…f056`）。
- **页面/i18n 契约**：中文页 108,508 字节 / `d244edd6…`（**62 必需 + 11 禁止**），英文页 108,188 字节 / `f8630f88…`（**23 必需**、无 CJK）；英文替换 97 条、原生映射 524 条（516 中文文案 + 8 标点辅助）。本版未改页面、JS、原生界面与模型清单。
- **Chrome E2E `E2E_OK`**：既有中英文文件转写、时间轴、自动滚动、`last-transcription`、`error`、识别上下文三路径、清空、诊断快照、模拟引擎错误恢复、英文页与 3 个虚拟麦克风语言检测用例继续通过；新增 `live-long-zh-commit` 连续中文实时提交回归：`audio_s=22` 时 `paragraphs=1`、`timelineSegments=5`、`chars=79`，录音仍 active 且无引擎错误（`elapsed=22.1s`）。旧 WASM 在同场景 130 秒仍为 0 段/0 commit。
- **APK 静态校验与可复现**：`APK_CHECK_OK`（**36 条目**、**7 权限不变**、**20 类**、v2+v3 签名、`RecordingProvider`、`zipalign`、包内页面/模型清单/8 份文档与仓库逐字节一致、英文页与英文文档无 CJK、中英文 CHANGELOG 当前版本行匹配 1.6.6/19）；`REPRODUCIBLE_OK` 两次构建 5 阶段全部 identical。

### B. 真机日志证据、根因与实现

1. **真机诊断包（1.6.2，15）**：HUAWEI SGT-AL10 / Android 16（API 36）/ 华为 WebView 114.0.6.303；日志跨 1.2.1→1.6.2 多次装机，条目 12,010 行（11,969 INFO、41 WARN、0 ERROR）。直接症状出现在最新 18:22:30–18:51:53 的 1.6.2 会话：18:22:35.636 开始录音，18:22:57 进入后台前台服务继续，18:51:04 回前台，18:51:53 导出时 `recording.active=true`、`recording.seconds=1757`、`audioSeconds=1756`、`audioChunks=87301`；`page.engineBooted=true`、`engineDead=false`、`recoveryCount=0`、`lastError=""`，但 `transcript.chars=330`、`paragraphs=0`、`timelineSegments=0`。
2. **旧版本致命错误**：同包内 1.5.1 于 14:10:42 出现 `RuntimeError: unreachable`（`capacity_overflow`，栈经 `tinyasr::pool::zeros → Layer::forward → model::run`），录音已持续 4 分 38 秒；14:18:28–30 又连续 5 次 `rust_oom`（`Session::frame → redecode → encode_audio → Embed::convnext → pool::zeros`），录音已 12 分 24 秒；1.6.0 于 16:32:13 再次 `capacity_overflow`，录音 13 分 16 秒。两次崩溃后原生麦克风仍持续送块（分别到 14:18:32 与 17:24:32），旧页面无自动停录/恢复。38 条 `WebView openMic(true/false) failed: NotReadableError`（19 次开录各 2 条）均由原生 `AudioRecord` 回退成功；3 条 11:08:19 的 `hf-mirror.com` HTTP 502 在 1.5 秒重试后下载校验成功，均非故障原因。
3. **桌面复现**：Chrome 无头 + `--use-fake-device-for-media-stream --use-file-for-fake-audio-capture=live_long_zh.wav`（16 kHz 单声道，连续中文 TTS 183 秒）与生成的 `index.html`。旧 WASM 运行 130 秒：`events` 回包持续但 `commit=0`、仅 partial，`paras=[0]`、`timelineSegments=0`、`audioSeconds≈128`；停止后 60 秒仍在处理积压并继续产生 partial，未出现最终 commit。调试计数显示 130 秒时仅约 64 秒音频被 Worker 处理，`open_words=1`、`open0=0`、`dec_len` 持续增长。
4. **根因**：中文连续语音的全上下文输出在 `Session.open` 中只有一个词片（`ws.len()==1`，`display()` 才按字符展开）。`Session::commit(false)` 的句末分支用 `(0..ws.len().saturating_sub(1)).rev().find(...)`，对单元素范围恒为空；CAP 回退 `if self.dec_len > CAP && ws.len() > 1` 也要求多于一个词片。因此 `open0` 永远不前进、`dec_len` 与原始开放区只增不减。v1.6.2 的 `overdue` 补丁强制每新增 5 秒音频重解码整个不断增长的区间；开放区越大单次解码越慢，Worker 最终落后于实时，表现为只能显示未提交草稿、时间轴 0 段、越录越慢；若设备持续追得上，则回到 1.5.1/1.6.0 的 `pool::zeros` 分配失败（OOM/容量溢出）。
5. **实现**（`tools/patches/tinyasr-session-commit.patch`，应用在 v1.6.2 `overdue` 补丁之上）：
   - 句末提交：在所有开放词中查找最近一个同时满足“`full_at - te >= SURE`”与“`prev_ends` 中存在 0.12 秒内同词”的句末；不再只取最新句末并在其未就绪时提前返回（那会跳过 CAP 回退）。
   - CAP 回退：`dec_len > CAP` 时，若有多词则在最长停顿处切分（保持 `CTX`）；若只有单个词片（或没有停顿候选）则在当前 `pos` 强制冻结整个开放区、`ctx=0`。`ctx=0` 是必要的：开发中先以 `CTX` 携带左上下文，首次提交后中文词片从切点前的上下文开始，按 `w.t >= o0` 被整体过滤，导致后 30 秒无任何新词；改为 `ctx=0` 后新开放区从切点起，后续词片正常出现。
   - 调试用 `dbg_*` 字段/`tinyasr_session_debug` 仅存在于探测构建，已从 `session.rs` 与 `ffi.rs` 清除；正式源码仅保留提交逻辑改动。
6. **WASM 重建**：stable Rust 1.95、`wasm32-unknown-unknown`，在 `D:\codes\tinyasr` 下 `cargo build --manifest-path web\wasm\Cargo.toml --release --target wasm32-unknown-unknown --target-dir target\wasm-fix[-relaxed]`，`RUSTFLAGS=-C target-feature=+simd128`（plain）或 `+simd128,+relaxed-simd`（relaxed）；输出替换 `D:\codes\tinyasr\web` 与 `app/src/main/assets/web` 的单线程 WASM。未改 `tinyasr-mt*`、模型、FFI 或页面。

### C. 验证详情

1. **新增回归 `live-long-zh-commit`**：`make_long_zh_sample()` 将 `--zh-wav` 夹具重复拼成至少 60 秒的 16 kHz 单声道 WAV；页面在 `zh-CN` locale、已保存 `zh` 的条件下实时录音，轮询 `window.__tinyasrDiagnosticSnapshot()` 直到 `paragraphs>0` 且 `timelineSegments>0`（最多 80 秒），要求此时 `recording.active=true`、`audioSeconds>=21`、无 `pageerror`。最终 CI：`audio_s=22 chars=79 paragraphs=1 segments=5 elapsed=22.1s active=True error=''`。旧 WASM 在同一测试中不会产生时间轴段落而超时失败。
2. **开发期 80 秒连续中文探针（同一修复源码的带计数构建）**：在约 22.6 秒出现首次 `commit`（82 字），42.9 秒（81 字）、64.3 秒（75 字）继续提交，停止后最终 `commit`；停止后 `paras=[300]`、`timelineSegments=8`，可见文本 334 字；Worker 处理约 1989×40ms≈79.6 秒音频对应 80 秒实时输入，已不再出现越积越多的卡死；修复前同场景 70 秒仍 0 commit、`paras=[0]`。
3. **原有虚拟麦克风语言检测**（最终 CI）：en-US 无保存 + 中文语音仅请求 `zh.tzf.gz`（2.04 秒，8 字）；zh-CN 无保存 + 英文语音仅请求 `en-ru-uk.tzf.gz`（7.14 秒，97 字）；en-US + 保存 `en` 在 1.04 秒预加载 `en-ru-uk.tzf.gz`（8 字）；全部 `cjk`/语言包集合断言通过。
4. **既有文件/页面/恢复 E2E**：中英文真实 WASM 文件转写（英文 97 字/3 段，中文 38 字/2 段）、时间轴回放与高亮、识别上下文三路径、诊断快照、模拟 `capacity_overflow` 后 Worker 重建并再次文件转写、英文页 UI 与恢复均通过（详见 `E2E_OK` 日志与 v1.6.5 摘要）。

### D. 限制与待验证

- **本环境没有实体设备**：v1.6.6 修复仅在主机 Chrome 虚拟麦克风 + 真实 WASM E2E 中验证；v1.6.2 真机日志是问题证据而非修复后验证。真机（尤其华为 WebView 114 / Android 16）上 1.6.6 长时间连续中文、后台/锁屏 30 分钟、内存占用、`first_text`、150% 字体与不同语速/噪声下的切分质量仍待执行 D-E1。
- `ctx=0` 的强制 CAP 切点按设计没有左上下文，切点附近首个词可能不如完整上下文准确；仅在桌面 TTS 连续语音上观察，真实口音/环境噪声的准确率影响待人工样本评估。
- 未改页面/JS，没有新增“提交次数/Worker 进度”诊断字段；后续真机日志仍以 `paragraphs/timelineSegments/chars` 判断是否提交，必要时可再增加只读计数。
- 回归只覆盖中文连续语音；英文/俄语等多词语言的超长连续语音（>20 秒无句末）未单独设置回归，但 CAP 路径沿用多词最长停顿逻辑。模拟器 `-no-audio` 仍不能验证真实麦克风。

## v1.6.5 验证摘要（2026-12-29｜自动检测优先、诊断导出脱敏、大字体确认框）

最终 APK：`1,018,583` 字节，SHA-256 `9162ad5ecbbe5b4389fd2190a6e89e00392633c7ee10332752fb1ffb6107ed9f`（versionCode 18，versionName 1.6.5，证书指纹同 1.1.x，可覆盖升级）。权限保持 **7 项**；APK **36 条目**；Java **20 类 / 8,769 行**（`MainActivity` 3,993、`DiagLog` 563、`DiagnosticRedactor` 59、`UiText` 579 等）；WASM、模型清单与 v1.6.4 相同，中文/英文页面字节因检测优先改动而变化。`TinyASR-Android-1.6.4.apk` 已归档到 `dist/old/`。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，关键输出：

```
PATCH_TEST_OK page_sha256=d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2 bytes=108508 en_page_sha256=f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a en_bytes=108188
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
DiagnosticPackTest: passed=50 failed=0
LogFilterTest: passed=21 failed=0
UiTextTest: passed=33 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
[live-zh-in-en-locale] locale=en-US saved=None packs=['zh.tzf.gz'] first_pack_sec=3.04 chars=14 cjk=True status=已停止。
[live-en-in-zh-locale] locale=zh-CN saved=None packs=['en-ru-uk.tzf.gz'] first_pack_sec=7.06 chars=52 cjk=False status=已停止。
[live-saved-en-preload] locale=en-US saved=en packs=['en-ru-uk.tzf.gz'] first_pack_sec=1.04 chars=8 cjk=False status=已停止。
  build\app-unsigned.apk: identical
  build\app-with-dex.apk: identical
  build\app-aligned.apk: identical
  build\dex\classes.dex: identical
  dist\TinyASR-Android-1.6.5.apk: identical
[CI 4/5] reproducibility: identical across two builds (REPRODUCIBLE_OK)
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.5.apk size=1018583 sha256=9162ad5ecbbe5b4389fd2190a6e89e00392633c7ee10332752fb1ffb6107ed9f entries=36
CI_OK version=1.6.5 (18) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.5.apk size=1018583 sha256=9162ad5ecbbe5b4389fd2190a6e89e00392633c7ee10332752fb1ffb6107ed9f e2e=ok repro=identical
```

- **JVM：214 项断言**：重采样 9 / 续传决策 23 / 配额淘汰 8 / 录音命名 30 / 字幕 40 / **`DiagnosticPackTest` 50（30→50，新增 20 项脱敏检查）** / `LogFilterTest` 21 / `UiTextTest` 33；加 `MANIFEST_CHECK_OK`。脱敏单测覆盖 null/空、设备行、Android 版本保留、fingerprint、系统属性、WebView UA、页面 helper UA、含空格共享文件名、共享 handing、content URI、录音文件名、绝对路径、模型缓存/应用行保留、原始标识清除、报告头、WebView 版本保留、页面 JSON `ua`、Unicode 文件名。
- **页面/i18n 契约**：中文页 108,508 字节 / `d244edd6…`（**62 必需 + 11 禁止**），英文页 108,188 字节 / `f8630f88…`（**23 必需**、无 CJK）；英文替换 **97 条**（新增独立“正在聆听…”）；原生映射 **524 条**（516 中文文案 + 8 标点辅助）无缺失/无 CJK/占位符一致；中英文页各 6 个脚本块 `node --check` 通过。新增必需标记覆盖 `detectFirst`、`rec.waiting`、`rec.switching`、`firstModel`、`rec.waiting && !rec.confirmed` 等检测优先逻辑，并禁止旧的无条件 `MODEL_OF[startLang]` 预加载语句。
- **Chrome E2E `E2E_OK`**：既有中文页/英文页转写、时间轴、自动滚动、`last-transcription`、`error`、识别上下文三路径、诊断快照、模拟引擎错误恢复继续通过；新增虚拟麦克风实时用例 3 个（见 C），并校验各场景请求的语言包集合。
- **APK 静态校验**：`APK_CHECK_OK`（**36 条目**、**7 权限不变**、**20 类含 `DiagnosticRedactor`**、v2+v3 签名、`RecordingProvider`、`zipalign`、包内页面/模型清单/8 份文档与仓库逐字节一致、英文页与英文文档无 CJK、中英文 CHANGELOG 当前版本行分别匹配 1.6.5/18）；`REPRODUCIBLE_OK` 两次构建 5 阶段全部 identical。

### B. 实现要点

- **自动检测优先（O-03）**：`prepare_web_assets.py` 修改实时录音：自动模式且 `localStorage` 无 `tinyasr.lang` 时 `detectFirst=true`，不预加载 `lastLang` 模型；录音开始后 `rec.waiting=true`，音频只进入本机 `recAudio` 缓冲、不向 Worker 发送 `audio`；`autoStep()` 仍按 1/2/5/10/20 秒阈值运行 tinylid，首次可信结果调用 `switchTo()` 只下载检测语种并通过 `replay` 回填缓冲音频（含 context），随后恢复实时 `audio`；`finalCheck()` 在停止后仍无可信语种时按“最可能/已记住/默认”回退并回填全部缓冲音频；新增 `rec.switching`/`rec.confirmed`/`rec.done` 并发保护，避免检测与停止并发造成重复切换/重复转写。已记住语种保持即时预加载快路径，手动模型/文件转写路径不变。
- **诊断脱敏（O-07）**：新增纯 Java `DiagnosticRedactor`（59 行，模式匹配）：隐藏报告的 Device/Fingerprint/display、日志的 `[device]` 厂商/型号/指纹/系统属性与 `[webview]`/`[page helper]` UA、页面 JSON 的 `ua`、常见绝对路径、content/file URI 与常见媒体/文档文件名（共享文件名含空格与 Unicode 名均处理）；保留 Android 版本/API、WebView 提供方/版本、模型缓存诊断、应用版本与 `events.jsonl`。
- **导出与界面**：`DiagLog` 为 `buildDiagnosticReport`/`buildDiagnosticZip`/`exportDiagnostics`/`writeDiagnosticShareFile` 增加 `boolean redact` 重载，旧签名委托为 `false`；脱敏时 `report.txt` 写 `Redaction: enabled`，ZIP 的 `report.txt`/`tinyasr.log`/`page-diagnostic.json` 为脱敏内容。`MainActivity` 的下载/分享确认框改为可滚动自定义视图（固定上限的 message ScrollView + 复选框 + 页内取消/确认按钮），避免 150% 字体下按钮与复选框被挤出屏幕；引擎错误弹窗和默认未勾选路径仍导出完整诊断包。
- **i18n/校验**：`ui_i18n_en.json` 与 `UiText.java` 由 523→524 条（516 中文 + 8 标点）；`check_apk.py` 必需类加入 `DiagnosticRedactor`；`run-java-tests.ps1` 编译该纯 Java 类。

### C. 验证详情

1. **Chrome 虚拟麦克风实时检测（tools/e2e_web_test.py，最终 CI 输出见 A）**：
   - 英文 locale（`en-US`）+ 全新 profile + 中文 TTS 假麦克风：仅请求 `zh.tzf.gz`，约 3.04 秒出现中文转写（14 字）；修复前会先请求/加载 `en-ru-uk.tzf.gz` 并短暂输出英文乱码。
   - 中文 locale（`zh-CN`）+ 全新 profile + 英文 TTS：仅请求 `en-ru-uk.tzf.gz`，约 7.06 秒出现英文转写（52 字）。
   - 已保存语种 `en`（`localStorage`）+ 英文 locale + 英文 TTS：1.04 秒内预加载 `en-ru-uk.tzf.gz`，出现英文转写（8 字），确认保留即时快路径。
   - 开发期补充（同一代码、测试构建）：在中文环境首次英文录音约 2.2 秒时点“停止”，停止后只请求 `en-ru-uk.tzf.gz` 并得到 36 字英文转写，验证停止后的检测/回填路径。
2. **模拟器（Android 15 ATD，WebView 124，`-no-audio`，1080×1920，420dpi）**：
   - 测试构建 `1.6.5-test (18)` 安装并启动；最终 APK 覆盖安装后日志 `TinyASR Android version=1.6.5 (18)`、English 页面 `Ready`。
   - 150% 字体：打开诊断 → Download / Share 确认框，`Redacted export (...)` 复选框与 Cancel/Download（或 Cancel/Share）按钮均可见（测试构建节点 y≈1066/1279；最终包节点同样完整）；默认未勾选。
   - 最终 APK（150% 字体）未勾选导出：`tinyasr-diagnostics-20261229-225434.zip` 15,027 字节、4 条目；`report.txt` 含 `Device: unknown / Android / Android ATD built for x86_64` 与原始 `Fingerprint`，日志含原始 `manufacturer=unknown`、`system properties`、`[page] helpers installed; ua=Mozilla/5.0 ...`。
   - 最终 APK（150% 字体）勾选脱敏导出：`tinyasr-diagnostics-20261229-225339.zip` 14,026 字节、4 条目（`report.txt`、`page-diagnostic.json`、`tinyasr.log`、`events.jsonl`）；`App: 1.6.5 (18)`；含 `Redaction: enabled (device identifiers, system properties, paths and filenames hidden)`、`Device: <redacted>`、`Android: 15 (API 35)`、`Fingerprint: <redacted>`；报告/日志/页面 JSON 不含原始设备型号、`Android ATD built`、`sdk_slim_x86_64`、原始 UA、`manufacturer=unknown`、`[device] system properties` 原文；`[device] manufacturer=<redacted>`、`[device] system properties: <redacted>`、`[page] helpers installed; ua=<redacted>; secure=true` 与页面 JSON `"ua": "<redacted>"` 出现；模型诊断（如 `en-ru-uk.tzf.gz`/model cached）保留；`events.jsonl` 合法。
   - 同一最终包在 150% 字体下再次打开 Download 确认框确认默认未勾选、导出未脱敏 ZIP，验证两种模式互不干扰。
3. **构建与环境**：ATD 冷启动后需联网时手动执行 `cmd wifi connect-network AndroidWifi open`（此前已记录）；本版测试未依赖真实麦克风。

### D. 限制与待验证

- 模拟器 `-no-audio`：真实麦克风首次检测耗时/误判率与真实录音 `first_text` 未验证；检测优先由 Chrome 虚拟麦克风 WAV 注入验证（非真机/真实麦克风），真机表现待实测。
- 脱敏为尽力而为的模式匹配：非常规格式的厂商字段/自定义名称可能未被识别，日志细节减少；默认导出与引擎错误弹窗“下载诊断包”仍为完整诊断信息。未逐一验证真实设备日志中的所有 ROM 定制字段。
- 真机 TalkBack、系统通知设置跳转、分享/诊断接收方、真机 150%/小屏/横屏确认框与小屏布局仍未验证（沿用 62 项真机清单）。
- `events.jsonl` 约 1 MiB 轮转与真实录音首字延迟未在设备上写满验证。

## v1.6.4 验证摘要（2026-12-29｜结构化阶段日志、英文完整文档、150% 字体与横屏）

最终 APK：`1,010,391` 字节，SHA-256 `1c18b01fc29f455946f674be2935398ceabc495a2a15fdf07a5a63731cd56ee2`（versionCode 17，versionName 1.6.4，证书指纹同 1.1.x，可覆盖升级）。权限保持 **7 项**；APK **36 条目**（新增 3 份英文文档）；Java 19 类 / **8,636 行**（`MainActivity` 3,948、`DiagLog` 535、`WebAssetServer` 1,079、`DiagnosticPack` 40、`LogFilter` 128 等）；WASM、模型清单与 v1.6.3 相同，中文/英文页面字节因 v1.6.4 事件钩子与英文标签调整而变化。`TinyASR-Android-1.6.3.apk` 已归档到 `dist/old/`。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，关键输出：

```
PATCH_TEST_OK page_sha256=33a6dd1fa4b81505622bc8d812623b8c588bde25cf2eddfde820d8f382c9895a bytes=107023 en_page_sha256=d15640a04a5eb2e0ab15318bed396e56080647f5d85b8e2bb9dc93ffd70dd091 en_bytes=106710
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
DiagnosticPackTest: passed=30 failed=0
LogFilterTest: passed=21 failed=0
UiTextTest: passed=33 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
[English-page] ui: {'title': 'TinyASR Offline Transcription', 'mic': '● Start recording', 'autoOption': True, 'charCount': '0 chars', 'hooks': True, 'cjk': False}
[English-page] after recovery: state=done chars=97
  build\app-unsigned.apk: identical
  build\app-with-dex.apk: identical
  build\app-aligned.apk: identical
  build\dex\classes.dex: identical
  dist\TinyASR-Android-1.6.4.apk: identical
[CI 4/5] reproducibility: identical across two builds (REPRODUCIBLE_OK)
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.4.apk size=1010391 sha256=1c18b01fc29f455946f674be2935398ceabc495a2a15fdf07a5a63731cd56ee2 entries=36
CI_OK version=1.6.4 (17) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.4.apk size=1010391 sha256=1c18b01fc29f455946f674be2935398ceabc495a2a15fdf07a5a63731cd56ee2 e2e=ok repro=identical
```

- **JVM：194 项断言**：重采样 9 / 续传决策 23 / 配额淘汰 8 / 录音命名 30 / 字幕 40 / **`DiagnosticPackTest` 30（23→30，新增 7 项）** / `LogFilterTest` 21 / `UiTextTest` 33；加 `MANIFEST_CHECK_OK`。`DiagnosticPackTest` 覆盖四条目顺序（`report.txt`、`page-diagnostic.json`、`tinyasr.log`、`events.jsonl`）、UTF-8 往返、事件字段/确定性字节、空/空白/null 事件、大文本/大日志/事件压缩；`JAVA_TESTS_OK`。
- **页面/i18n 契约**：中文页 107,023 字节 / `33a6dd1f…`（**56 必需 + 10 禁止**），英文页 106,710 字节 / `d15640a0…`（**21 必需**、无 CJK）；96 条英文替换、原生映射 523 条（515 中文文案 + 8 标点辅助）无缺失/无 CJK/占位符一致；中英文页各 6 个脚本块 `node --check` 通过；确定性两次生成一致。新增必需标记含 `window.__tinyasrDiagEvent`、`tinyasrAndroid.event`、`startedAt: Date.now()`、`rec._firstTextAt`、`phase: "first_text"`、`phase: "model_loaded"`。
- **Chrome E2E `E2E_OK`**：中文页中英文转写（97 字 / 38 字）、时间轴、识别上下文三路径、诊断快照、模拟引擎错误恢复并重转写继续通过；English 页 UI 钩子/无 CJK/`Auto-detect language` 选项、英文 TTS 97 字 3 句与时间轴、诊断快照计数、模拟错误后恢复重转写 97 字通过。
- **APK 静态校验**：`APK_CHECK_OK`（**36 条目**、**7 权限不变**、19 类、v2+v3 签名、`RecordingProvider`、`zipalign`、36 条目中包内页面/模型清单/8 份文档与仓库逐字节一致、英文页与三份英文文档无 CJK、中英文 CHANGELOG 当前版本行分别匹配 1.6.4/17）；`REPRODUCIBLE_OK` 两次构建 5 阶段全部 identical。新增英文文档 `CHANGELOG_en.md`、`PRIVACY_en.md`、`CHANGES_en.md` 均通过必需资产与 `DOC_MAP` 校验。

### B. 实现要点

- **事件日志**：`DiagLog` 新增 `events.jsonl` / `events.old.jsonl`（约 1 MiB 轮转），`event(kind, tag, fieldsJson)` 写 JSON 行（`ts`、`uptimeMs`、`sinceInitMs`、`kind`、`tag`、`fields`；解析失败放入 `raw`），`readEvents()` 读取当前文件，`clear()` 同时清空事件与旧轮转文件，`init()` 首次记录 `initElapsedMs`。`DiagnosticPack.buildZip` 改为 4 参数/4 条目；`buildDiagnosticReport` 末尾追加 `Structured events` 段；`buildDiagnosticZip` 读取日志、事件与页面快照。
- **阶段事件**：`MainActivity.NativeBridge.log` 首次识别 `page-status` 以“准备就绪”或 `Ready` 开头（用 Unicode 转义避免新增 Java 中文字面量）时写 `page_ready`；`NativeBridge.event(kind, fieldsJson)` 校验受信页并限制长度后调用 `DiagLog.event`。`WebAssetServer.openCached` 写 `model_cache_hit`；`startStreamingResponse` 从流开始计时，校验并改名后写 `model_download`（`file/bytes/durationMs/resumedFrom`）。`prepare_web_assets.py` 注入 `__tinyasrDiagEvent`、在录音赋值加 `startedAt`，`__tinyasrOnWorker` 对 `loaded` 上报 `model_loaded`、对实时录音中首个非空 `words/open/tail` 事件上报一次 `first_text`（`ms/lang/model`）。事件不含转写正文或音频。
- **英文完整文档**：根目录新增三份英文文档；`build-apk.ps1` 同步进 `assets/licenses/`；`MainActivity.docAsset()` 在 `UiText.isEnglish()` 时返回 `_en.md`，覆盖菜单隐私、版本更新与许可列表中的修改说明/隐私政策；`check_apk.py` 校验包内英文文档、无 CJK 与当前版本行。English 界面已验证三份文档均可打开（见 C）。
- **150%/横屏修复**：英文页 `model` 自动检测选项由 `Auto-detect language (recommended)` 缩短为 `Auto-detect language`（`web_i18n_en.json`、E2E、契约标记同步）；`showLogsDialog()` 日志区高度由固定 300dp 改为 `min(300dp, max(72dp, heightPixels - 360dp))` 并外层包 `ScrollView`，使横屏/矮屏两行按钮保持可见或可滚动到达。

### C. 模拟器实测（Android 15 / API 35 ATD，WebView 124，`-no-audio`，1080×1920，density 420）

1. **临时调试构建（仅加 `android:debuggable`，用于 WebView CDP，随后删除并恢复 Manifest）**：
   - 真实模型下载与转写：通过页面 `/shared/import` 测试流程导入本机 SAPI 合成的 16 秒英文 TTS WAV，自动检测 English（96%）；删除/缺失 `en-ru-uk.tzf.gz` 缓存后真实下载 33,400,935 字节，`model_download` 记录 `durationMs=6980`、`resumedFrom=0`；随后 `model_loaded` 记录 `ms=406`；转写完成 2 句，`__tinyasrLastTranscription.state=done`。
   - 事件样本（`run-as` 读取 `files/logs/events.jsonl`）：

```
{"ts":1798547976106,"uptimeMs":64106,"sinceInitMs":904,"kind":"phase","tag":"model","fields":{"phase":"model_cache_hit","file":"tinylid.bin.gz","bytes":3877996}}
{"ts":1798547978183,"uptimeMs":66183,"sinceInitMs":2981,"kind":"phase","tag":"app","fields":{"phase":"page_ready"}}
{"ts":1798548227067,"uptimeMs":315067,"sinceInitMs":25368,"kind":"phase","tag":"model","fields":{"phase":"model_download","file":"en-ru-uk.tzf.gz","bytes":33400935,"durationMs":6980,"resumedFrom":0}}
{"ts":1798548228518,"uptimeMs":316518,"sinceInitMs":26819,"kind":"phase","tag":"page","fields":{"phase":"model_loaded","file":"en-ru-uk.tzf","ms":406}}
{"ts":1798548252389,"uptimeMs":340389,"sinceInitMs":50690,"kind":"phase","tag":"page","fields":{"phase":"first_text","ms":1238,"lang":"en","model":"en-ru-uk.tzf"}}
```

   - `first_text` 用 CDP 构造实时录音状态（`recording={rec:{lang:"en",file:"en-ru-uk.tzf"},startedAt:Date.now()-1234}`）并投递含 `partial.open` 的 `events` 消息验证页面钩子；非真实麦克风录音，文件转写不触发该事件。
   - 环境注记：ATD 冷启动后 Wi-Fi 未自动连接，首次导入模型下载返回 503“当前无网络连接”；执行 `cmd wifi connect-network AndroidWifi open` 后真实下载成功（属模拟器网络状态，不是应用错误）。
2. **英文完整文档**：切换到 English（菜单 → Language → English → Switch；`ui_language=en`）后，在 150% 字体下打开 `Features & updates → Version updates (CHANGELOG...)`，显示 “Version updates · current 1.6.4 (17)” 与英文 `# Changelog` / `Current version: **1.6.4** (versionCode 17)`；在 `Open-source licenses & notices → Changes to the upstream web page (CHANGES)` 显示英文 `# Changes to the Upstream Web Page (CHANGES)`；直接菜单 `Privacy policy` 显示英文 `# Privacy Policy ...`。三份均来自 `*_en.md`。
3. **150% 字体与横屏**：
   - 150% 英文竖屏：修复前英文自动检测下拉显示到 `Auto-detect language (recommenc…` 截断；缩短后完整显示 `Auto-detect language`；底部四按钮两行文字完整（Copy transcript / Edit / paste / Timeline / Model cache）。诊断对话框搜索提示换行、`Total 285 entries`、两行三列 6 按钮（Copy/Download/Share、Clear/About/Close）全部可见可点。
   - 横屏（`user_rotation=1`，1080×1920 旋转为 1920×1080）：修复前诊断对话框内容超出屏幕高度、两行按钮完全不可见；改为动态日志区高度+外层 `ScrollView` 后，默认字体下六个按钮中心位于 y≈697 与 839，均完整可见；150% 横屏下主界面、菜单、诊断对话框（y≈729 与 871 的六个按钮）仍完整可点，日志区可滚动。
4. **最终非调试 APK 复验**：`adb install -r dist/TinyASR-Android-1.6.4.apk` 覆盖安装保留数据；`TinyASR Android version=1.6.4 (17), package=com.tinyasr.mobile`、English 页面 `Ready`；150% 竖屏打开诊断（`Total 285 entries`）并点击 Download 确认；导出 `/sdcard/Download/TinyASR/tinyasr-diagnostics-20261229-214547.zip` 为 **11,509 字节、4 条目**（`report.txt`、`page-diagnostic.json`、`tinyasr.log`、`events.jsonl`），`report.txt` 含 `Structured events` 与 1.6.4；`events.jsonl` **39 行均为合法 JSON** 且含 `ts/uptimeMs/sinceInitMs/kind/tag`，阶段计数：`page_ready` 9、`model_download` 1、`model_cache_hit` 27、`model_loaded` 1、`first_text` 1（`first_text` 为此前调试构建合成验证留下，最终包启动新增 `page_ready`/`model_cache_hit`）。最终包在 150% 字体下打开 English `Version updates · current 1.6.4 (17)` 正常。最终包未启用 WebView 调试（仅调试构建启用，`aapt2 dump xmltree` 无 `debuggable`）。

### D. 限制与待验证

- 模拟器 `-no-audio`：真实麦克风录音稳定性、真实首字延迟 `first_text`、实际听感与音频路由未验证；`first_text` 仅验证页面逻辑钩子。
- 无 TalkBack 服务、无系统 Settings 应用、无 ZIP 接收应用：真实 TalkBack 走查、系统通知设置跳转、分享/诊断 ZIP 接收方授权仍未验证（沿用 D-A1～D-A5）。
- 150%/横屏只验证 1080×1920/420dpi 模拟器；更小屏幕、分屏、200% 横屏与真机字体缩放未逐一覆盖。
- `events.jsonl` 轮转（超过 1 MiB）与 `events.old.jsonl` 行为仅由代码路径覆盖，未在设备上写满 1 MiB 验证；诊断包只包含当前 `events.jsonl`。
- 所有 62 项真机清单仍待实体设备执行，见 `DEVICE-VALIDATION.md`。

## v1.6.3 验证摘要（2026-12-29｜无障碍与诊断增强：日志搜索/筛选/分享、通知权限入口、大字体与英文页 E2E）

最终 APK：`969,204` 字节，SHA-256 `b0cea4407d4f231dfb918d7ca462d287e1eef261cfe23df84e87fd24da9373ec`（versionCode 16，versionName 1.6.3，证书指纹同 1.1.x，可覆盖升级）。权限保持 **7 项**；APK 33 条目；Java 19 类 / 8,527 行（新增 `LogFilter`）；WASM、模型清单、中文/英文页面字节与 v1.6.2 完全一致。`TinyASR-Android-1.6.2.apk` 已归档到 `dist/old/`。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，关键输出：

```
PATCH_TEST_OK page_sha256=1090437650fadf9179f70825bf417bfb4285ed504b12a28614f394886bebaa4e bytes=105698 en_page_sha256=c007d203f2ee217bccc82975dd764e6cab4e7b7b20c82972640e2597e6453fc9 en_bytes=105399
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
DiagnosticPackTest: passed=23 failed=0
LogFilterTest: passed=21 failed=0
UiTextTest: passed=33 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
[English-page] ui: {'title': 'TinyASR Offline Transcription', 'mic': '● Start recording', 'autoOption': True, 'charCount': '0 chars', 'hooks': True, 'cjk': False}
[English-page] transcript (97 chars), segments=3
[English-page] recovery status: Recognition engine recovered; recognized text was kept. Start recording or select a file again.
[English-page] after recovery: state=done chars=97
  build\app-unsigned.apk: identical
  build\app-with-dex.apk: identical
  build\app-aligned.apk: identical
  build\dex\classes.dex: identical
  dist\TinyASR-Android-1.6.3.apk: identical
[CI 4/5] reproducibility: identical across two builds (REPRODUCIBLE_OK)
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.3.apk size=969204 sha256=b0cea4407d4f231dfb918d7ca462d287e1eef261cfe23df84e87fd24da9373ec entries=33
CI_OK version=1.6.3 (16) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.3.apk size=969204 sha256=b0cea4407d4f231dfb918d7ca462d287e1eef261cfe23df84e87fd24da9373ec e2e=ok repro=identical
```

- **JVM：187 项断言**：重采样 9 / 续传决策 23 / 配额淘汰 8 / 录音命名 30 / 字幕 40 / `DiagnosticPackTest` 23 / **`LogFilterTest` 21（新增）** / `UiTextTest` 33；加 `MANIFEST_CHECK_OK`。`LogFilterTest` 覆盖空查询、关键词不区分大小写、`tag:` 精确/连字符/不子串匹配、`level:`、AND、矛盾条件、堆栈续行随条目保留、不匹配清除、CRLF、无时间戳首行、空/null 输入等。
- **页面/i18n 契约**：页面未改，中文页 105,698 字节 / `10904376…`（50 必需 + 10 禁止）、英文页 105,399 字节 / `c007d203…`（18 必需、无 CJK）、96 条英文替换；原生映射 523 条（515 中文文案 + 8 标点辅助），中文/英文新增文案全部覆盖、无 CJK、占位符一致；中英文页各 6 个脚本块 `node --check` 通过。
- **Chrome E2E `E2E_OK`**：原有中文页中英文转写（97 字 / 38 字）、时间轴、上下文三路径、诊断快照、模拟引擎错误恢复后重转写继续通过；新增 English 页：标题/按钮/自动检测选项/0 chars/无 CJK/钩子断言，英文 TTS 97 字 / 3 句、时间轴 3 段、诊断快照计数一致；模拟引擎错误后恢复并再次转写 97 字成功。
- **APK 静态校验**：`APK_CHECK_OK`（33 条目、**7 权限不变**、19 类含 `LogFilter`、v2+v3 签名、`RecordingProvider` 授权属性、`zipalign`、包内页面/模型清单/5 份文档与仓库一致、CHANGELOG 当前版本 1.6.3/16 匹配）；`REPRODUCIBLE_OK` 两次构建 5 阶段全部 identical。

### B. 实现要点

- **日志过滤**：纯 Java `LogFilter`（128 行）把每个时间戳条目的续行（堆栈等）归入同一条；查询支持普通关键词、`tag:<tag>`、`level:<level>` 以及多条件 AND。诊断对话框新增搜索框、`匹配 M / N 条日志` 计数与固定 300dp 日志区；按钮改两行三列（复制/下载诊断/分享诊断；清空/关于/关闭）；复制使用当前筛选文本，下载/分享始终为完整诊断包。
- **分享诊断包**：`DiagLog.buildDiagnosticZip()` 统一生成字节，`writeDiagnosticShareFile()` 写入 `cache/diagnostics/tinyasr-diagnostics-share-*.zip`；`RecordingProvider` 增加只读 `/diagnostics/<file>` 路径与 `application/zip` MIME；原生以 `ACTION_SEND` + `EXTRA_STREAM` + 临时读授权拉起系统分享选择器。不新增权限。
- **通知权限入口**：“录制与后台设置”改为列表（后台策略 ✓ / 通知权限：已允许或未允许或 Android 12- 无需授权，点按管理 / 录音文件设置…）；已允许打开系统通知设置，未允许请求运行时权限，拒绝后弹出说明并可跳系统设置。
- **无障碍与大字体**：底部四按钮 `wrap_content` 高度、`minHeight=48dp`、`maxLines=2`，菜单按钮、底部按钮与自定义对话框按钮均自动字号；标题 `accessibilityHeading`，WebView/加载进度 `contentDescription` 中英文同步；诊断搜索框在 200% 字体下提示换两行，按钮 9–13sp 自适应，结果计数为无障碍实时区域。英文资源 `webview_desc`/`loading_desc` 同步更新。
- **文档/截图**：README 更新至 1.6.3 并新增诊断截图 `12-diagnostics-zh.png`、`13-diagnostics-en.png`（均采集自最终 APK，清空日志后重启，日志首条显示 1.6.3 (16)）。

### C. 模拟器实测（Android 15 / API 35 ATD，WebView 124，`-no-audio`，`font_scale=1.0` 与 `2.0`）

1. 最终 APK 安装：`TinyASR Android version=1.6.3 (16)`、`page-status] 准备就绪`；默认字体主界面底部按钮高度≥48dp、文字完整（截图核对）。
2. 中文/English 诊断对话框（最终 APK）：搜索框提示、共 30 条日志、两行三列 6 个按钮均完整可见；英文菜单 `Diagnostic log (search / filter / download / share)`、按钮 `Copy / Download / Share`、`Clear / About / Close`、`Total 30 entries`。
3. 筛选（同一代码构建 4525ab0e）：`tag:app` → `匹配 33 / 348 条日志`；`level:error` → `匹配 2 / 376 条日志`；筛选后堆栈续行与条目一起保留，计数实时更新。
4. 分享（同一代码构建）：点击“分享诊断”出现确认框；确认后日志 `[diag] diagnostic share chooser opened: tinyasr-diagnostics-share-20261229-183351.zip (11595 bytes)`，系统事件显示 `START … CHOOSER … com.android.intentresolver/.ChooserActivityLauncher` 并转交 `BluetoothOppLauncherActivity`（ATD 无通用接收应用，未验证接收方读取）。
5. 通知权限（最终 APK）：授予时列表显示“通知权限：已允许（点按管理）”，点按尝试打开 `ACTION_APP_NOTIFICATION_SETTINGS`；撤销后显示“未允许”，点按弹出系统通知权限请求（`Allow TinyASR Voice to send you notifications?`）；拒绝后显示“通知权限未允许”说明与“通知设置/取消”按钮。ATD 无系统 Settings 应用，打开通知设置回退为“无法打开系统设置”（日志 `ActivityNotFoundException`），真机行为待验证 D-A5。
6. 200% 字体（同一代码构建）：主界面标题/副标题换行、底部四按钮两行完整、菜单可滚动至“诊断日志（搜索 / 筛选 / 下载 / 分享）”与“界面语言”；诊断对话框搜索提示换两行完整显示，六个按钮分两行完整显示/可点，日志区仍可滚动；录制与后台设置 4 行完整。
7. 限制：ATD 无 TalkBack 服务，未执行真实 TalkBack 走查（仅属性/触控目标/标签检查）；无系统 Settings 应用（D-A5 跳转未验证）；无第三方 ZIP 接收应用（D-A4 授权读取未验证）；未做小屏/分屏/横屏与 150% 字体组合。真实设备清单 62 项（含 v1.6.3 新增 D-A1～D-A5）见 `DEVICE-VALIDATION.md`。

## v1.6.2 验证摘要（2026-12-29｜长录音 WASM 修复、引擎出错恢复与诊断包下载）

最终 APK：`961,012` 字节，SHA-256 `bfef8bca1e60a5dcd89d08a4638b1e1f53a32cb14fe646cb3512f4c3e2eb7861`（versionCode 15，versionName 1.6.2，证书指纹同 1.1.x，可覆盖升级）。权限保持 **7 项**；APK 33 条目，Java 18 类 / 8,136 行（新增 `DiagnosticPack`）；`TinyASR-Android-1.6.1.apk` 已归档到 `dist/old/`。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，关键输出：

```
PATCH_TEST_OK page_sha256=1090437650fadf9179f70825bf417bfb4285ed504b12a28614f394886bebaa4e bytes=105698 en_page_sha256=c007d203f2ee217bccc82975dd764e6cab4e7b7b20c82972640e2597e6453fc9 en_bytes=105399
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
DiagnosticPackTest: passed=23 failed=0
UiTextTest: passed=33 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
  build\app-unsigned.apk: identical
  build\app-with-dex.apk: identical
  build\app-aligned.apk: identical
  build\dex\classes.dex: identical
  dist\TinyASR-Android-1.6.2.apk: identical
[CI 4/5] reproducibility: identical across two builds (REPRODUCIBLE_OK)
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.2.apk size=956916 sha256=bfef8bca1e60a5dcd89d08a4638b1e1f53a32cb14fe646cb3512f4c3e2eb7861 entries=33
CI_OK version=1.6.2 (15) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.2.apk size=956916 sha256=bfef8bca1e60a5dcd89d08a4638b1e1f53a32cb14fe646cb3512f4c3e2eb7861 e2e=ok repro=identical
```

- **JVM：166 项断言**：重采样 9 / 续传决策 23 / 配额淘汰 8 / 录音命名 30 / 字幕格式化 40 / **`DiagnosticPackTest` 23（新增）** / `UiTextTest` 33；加 `MANIFEST_CHECK_OK`。`DiagnosticPackTest` 覆盖 ZIP 条目与顺序、UTF-8 往返、确定性字节、空/空快照处理、大文本压缩、UTF-8 大日志压缩。
- **Web 补丁与 i18n 契约**：中文页 **50 必需 + 10 禁止**标记；英文页 **18 必需** + 无 CJK；`web_i18n_en.json` 96 条替换；原生映射 497 条（489 中文文案 + 8 标点辅助）；`UiTextTest` 33 项通过；中英文页各 6 个脚本块通过 `node --check`。中文页 105,698 字节 / `10904376…`；英文页 105,399 字节 / `c007d203…`。
- **引擎重建**：`tinyasr.wasm` 888,359 字节 / `695bb665c40e18a30579fcbe01fa753fda687ef22933d332fdd4cddfb3967df5`；`tinyasr-relaxed.wasm` 884,445 字节 / `bda9254db19b906ba47c950614d88dbb570094cb3e3a6da029bf3a999e2bfc67`（原 885,977 / 881,201 字节）。仅重编单线程 SIMD/relaxed SIMD 两个构建；模型与 JS API 未变。
- **Chrome E2E `E2E_OK`**：使用重建后的 WASM 与生成页面，英文 TTS 97 字 / 3 句、中文 TTS 38 字 / 2 句；时间轴、播放、自动滚动、`last-transcription`、error 状态、上下文三路径与清空全部通过。新增 `[diagnostics]` 快照（schema=1、ready、chars=38、无正文）；`[recovery]` 模拟引擎错误后 `recoveryCount=1`、状态为“识别引擎已恢复…”，随后真实 WASM 重新转写英文成功（97 字）。
- **APK 静态校验**：`APK_CHECK_OK`（33 条目、**7 权限不变**、18 类含 `DiagnosticPack`、v2+v3 签名、包内页面/页面英文版/模型清单/5 份文档与仓库一致、CHANGELOG 当前版本 1.6.2/15 匹配、`REPRODUCIBLE_OK`）。最终 CI 时已将最终版 `CHANGELOG.md`/`PRIVACY.md`/`CHANGES.md` 同步进 APK；此后仅更新不打包的 README/TEST-REPORT/DEVICE-VALIDATION/DEVELOPMENT/OPTIMIZATION-PLAN 中的校验和与说明，未改动 APK 内容；`check_apk.py` 已再次复验通过。

### B. 根因与实现要点

- **根因（上游 issue #72）**：实时 `Session` 的重解码间隔 `gap = mult × 上次解码耗时`；慢设备上全上下文重解码耗时逼近/超过新增音频时，等待期间未提交区持续增长，随后解码与内存呈放大循环（上游复现 5 分钟约 1.1 GB），最终在 WASM 编码器 `Layer::forward → pool::zeros` 的 `Vec` 扩容中触发 `capacity_overflow`。中文连续讲话、较少停顿与移动端 WASM 较慢解码会放大；这与真机堆栈（`Layer::forward → pool::zeros → capacity_overflow`）及“已提交停在 08:42、仍有大段未提交文字、录音计时仍在走”的现象一致。`capacity_overflow` 不是普通 OOM，也不是网络/磁盘/界面语言问题。
- **引擎修补**：`tools/patches/tinyasr-session-overdue.patch` 在 `tinyasr/src/session.rs` 的 `Session::frame()` 中加入 `overdue = pos - open0 >= CAP && pos - full_at >= CAP / 4`，当未提交区达到 CAP（20 s）且新增音频达到 5 s 时无论 `gap` 多大都触发重解码，让 `commit()` 按句末/最长停顿切回；补丁来自 issue #72 的建议版本，非上游已合并补丁。模型、API、输出格式、快速设备路径均不变。
- **页面恢复**：`worker-src` 错误附带 `diag`（WASM 内存字节数、session 状态、已加载模型数）；`engineWorker` 包装为 Worker 捕获 `error`/`messageerror`；`__tinyasrEngineError` 停止录音、`closeMic`（含原生 AudioRecord 桥）、把 `openW/tail` 合并进当前转写、移除“识别中”、保留回放/保存、通知原生弹窗、终止旧 Worker，并自动重建 Worker；恢复后按钮恢复且提示保留文字。`__tinyasrRecoverEngine` 重新取 WASM/VAD/tinypar 并重建；恢复期间再出错延迟重试。
- **诊断能力**：`__tinyasrDiagnosticSnapshot()` / `__tinyasrGetDiagnosticEncoded()` 仅输出状态/计数/错误（不含转写正文与音频）；`DiagnosticPack.buildZip()` 产出确定性的 `report.txt`、`page-diagnostic.json`、`tinyasr.log`；`DiagLog.exportDiagnostics()` 组合设备/Android/WebView/权限/RAM/应用状态、页面快照与日志，并在 Android 10+ 经 MediaStore 保存到“下载/TinyASR/”，旧系统/失败回退外部/内部目录。诊断日志对话框“保存”→“下载诊断/Download”；引擎出错时原生弹窗含“下载诊断包/Download bundle”。

### C. 模拟器实测（Android 15 / API 35 ATD，WebView 124，`-no-audio`）

1. 安装最终 APK，启动日志：`TinyASR Android version=1.6.2 (15)`、`page-status] Ready`；英文界面菜单项 `Diagnostic log (view / download / copy)`、对话框按钮 `Copy / Download / Clear / About / Close` 单行可点。
2. 英文“Download”确认框标题/正文/按钮英文完整；确认后生成 `tinyasr-diagnostics-20261229-174014.zip`（8,013 字节）到 `/sdcard/Download/TinyASR/`，日志记录 `[diag] Diagnostic bundle exported...`；解包验证 3 个条目与 UTF-8，`report.txt` 含 App 1.6.2 (15)、设备/Android/WebView、权限、RAM、App state、Page diagnostic 与 Application log，`page-diagnostic.json` 含 `ready=true`、`engineDead=false`、`recoveryCount=0`、`transcript` 计数且无正文/音频。
3. 手动切换到简体中文：菜单显示“诊断日志（查看 / 下载 / 复制）”，按钮“复制 / 下载诊断 / 清空 / 关于 / 关闭”，确认框“下载诊断包？”与“取消 / 下载”；下载生成 10,098 字节 ZIP，日志记录中文导出结果。
4. **引擎错误恢复（调试构建触发，仅额外启用 `android:debuggable` 以便通过 WebView CDP 调用 `__tinyasrSimulateEngineError`；调试包已删除，最终发布包未包含该标志）**：触发后日志 `ENGINE FAILURE wasRecording=false ... worker={"kind":"simulated"}`、`recovery worker created; attempt=1, recoveries=1`、`engine ready after recovery; recoveries=1`；页面快照 `ready=true, engineDead=false, recoveryCount=1`，状态“识别引擎已恢复，已保留已识别的文字。请重新开始录音或选择文件。”；原生弹窗标题 `Recognition engine error`、正文含 `Error summary: RuntimeError: unreachable at simulated capacity_overflow`，按钮 `Close / Download bundle`；点击 `Download bundle` 直接生成 9,430 字节诊断包，解包快照含 `lastError=RuntimeError...`、`recoveryCount=1`、`recovery worker created` 日志。
5. 最终（非调试）APK 安装后再次验证版本、英文菜单/对话框与下载、中文菜单/对话框与下载、中文偏好切换；调试构建已删除，未留在 `dist/`。
6. 限制：ATD `-no-audio` 下无真实麦克风/声音输出，无法在模拟器上连续录 10–15 分钟；长录音稳定性与真实 AudioRecord 释放/自动保存仍待真机 D-E1/D-E2。模拟器 ATD 的 `screencap` 在本轮再次出现全黑画面（`setprop debug.hwui.drawing_enabled 1` 后仍为黑），故 UI 证据以 `uiautomator dump` 文本与日志/ZIP 为准，未新增截图。

### D. 真机验证项

`DEVICE-VALIDATION.md` 新增 **D-E1～D-E5**（长中文录音稳定性、引擎出错恢复/释放麦克风、诊断包下载与内容、英文诊断流程、错误弹窗一键下载），总数 52→**57 项**，全部待实体设备执行。

## v1.6.1 验证摘要（历史｜2026-12-29｜界面多语言自动检测：简体中文 / English）

- 最终 APK：`924,148` 字节，SHA-256 `4557090c5543f0bc1db6308c012789e31cf2ac47111e730e42427e5b1ce99dc2`（versionCode 14，33 条目，7 权限），已归档 `dist/old/TinyASR-Android-1.6.1.apk`。
- 当轮门禁：`PATCH_TEST_OK`（中文页 93,148 B / `7186829c…`，40 必需 + 9 禁止；英文页 92,818 B / `a8535d92…`，14 标记无 CJK）、JVM **143 项**（含 `UiTextTest` 33）、`E2E_OK`、`REPRODUCIBLE_OK`、`APK_CHECK_OK`。
- 模拟器：en-US 自动英文（首启引导/主界面/失败页与重试/英文 TTS 转写 239 字 4 句）、zh-CN 自动中文、菜单手动中英切换与跟随系统、英文 About/标点与可滚动正文、英文主要对话框；最终 APK 复验版本/自动英文主界面/手动切中文并恢复跟随系统。真机 52 项待验证。

## v1.6.0 验证摘要（历史｜2026-12-29｜下载通知、暂停/继续、空间检查、首启失败页与三步引导）

最终 APK：`874,926` 字节，SHA-256 `9644ca768d197018b752d382f4e6b77c8becf4589b735f692dd48ecef3105480`（versionCode 13，versionName 1.6.0，证书指纹同 1.1.x，可覆盖升级）。权限由 6 项变为 **7 项**：新增 `android.permission.FOREGROUND_SERVICE_DATA_SYNC`（仅下载通知前台服务）；Manifest 新增 `.DownloadService`（`foregroundServiceType="dataSync"`）。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，关键输出：

```
PATCH_TEST_OK page_sha256=7186829cdc721cc9175259997a75a9c8e75a7222e278c27a8872bf67416607fe bytes=93148
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
SHA-256: 9644ca768d197018b752d382f4e6b77c8becf4589b735f692dd48ecef3105480   (第 1 次构建)
SHA-256: 9644ca768d197018b752d382f4e6b77c8becf4589b735f692dd48ecef3105480   (第 2 次构建)
build\app-unsigned.apk: identical
build\app-with-dex.apk: identical
build\app-aligned.apk: identical
build\dex\classes.dex: identical
dist\TinyASR-Android-1.6.0.apk: identical
REPRODUCIBLE_OK
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.0.apk size=874926 sha256=9644ca768d197018b752d382f4e6b77c8becf4589b735f692dd48ecef3105480 entries=32
CI_OK version=1.6.0 (13) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.6.0.apk size=874926 sha256=9644ca768d197018b752d382f4e6b77c8becf4589b735f692dd48ecef3105480 e2e=ok repro=identical
```

- **JVM：110 项断言**（重采样 9 / 续传决策 23 / 缓存淘汰 8 / 录音命名 30 / 字幕格式化 40）+ `MANIFEST_CHECK_OK`；本轮无新增纯 JVM 类（暂停/空间检查在 Android WebAssetServer 与 DownloadService 内）。
- **Web 补丁契约**：40 个必需标记（新增 `await plain.text()`）+ 9 个禁止的上游英文残留；6 个脚本块 `node --check`；生成确定性（两次一致、与仓库页面一致）。页面 93,148 字节，SHA-256 `7186829cdc721cc9175259997a75a9c8e75a7222e278c27a8872bf67416607fe`。
- **Chrome E2E**：`E2E_OK`——原有时间轴/点击回放/自动滚动/实时“识别中”行/录音时间轴 helper/`last-transcription`/`error` 状态/识别上下文 file+start+replay+清空断言全部通过（v1.6.0 只改了 `fetchModelFile` 的错误分支，成功路径与旧断言不受影响）。
- **APK 静态校验**：`APK_CHECK_OK` —— 版本 1.6.0 (13)、精确 **7 权限**（新增 `FOREGROUND_SERVICE_DATA_SYNC`）、`DownloadService` 已编译进 dex/清单 service 块、`RecordingProvider` 属性不变、v2+v3 签名与证书 `b2f72800…65c7`、zipalign、无模型、32 条目、包内页面/模型清单/5 份文档与仓库一致、包内 CHANGELOG 当前版本行匹配 1.6.0/13。
- **可复现构建**：两次构建 5 阶段全部 identical（`REPRODUCIBLE_OK`）；最终 874,926 字节 / `9644ca76…`。

### B. 实现要点

- **DownloadService.java（268 行，新增）**：`dataSync` 类型前台服务，通知渠道 `tinyasr_downloads`（IMPORTANCE_LOW、静音、无角标）、通知 ID 43；轮询 `WebAssetServer.downloadStates()`/`isDownloading()`/`isPaused()`（500 ms），显示单文件名与 `MiB / MiB (%)` 或聚合数量，进度条；动作“暂停 / 继续 / 取消下载”分别发送 `DOWNLOAD_PAUSE_ALL` / `DOWNLOAD_RESUME_ALL` / `DOWNLOAD_CANCEL_ALL` 到同一 Service，调用 WebAssetServer 的 pause/resume/cancel；下载全部结束后 `stopForeground` + `stopSelf`；`startForeground` 使用 `ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC`（API 29+）。
- **WebAssetServer（1066 行）**：`DlState` 新增 `PAUSED`（“已暂停”）；`DownloadHandle` 新增 `paused` + `pauseLock`，流式读取循环在暂停时等待、继续后沿同一连接恢复；`pauseDownload()/resumeDownload()/isPaused()/hasActiveDownloads()`；`getCurrent()` 供前台服务读取当前实例；`serveModel()` 在通过网络/仅 Wi‑Fi/空间检查后调用 `DownloadService.ensureRunning()`。下载前用 `StatFs` 检查 `文件大小 + 16 MiB` 余量，不足时返回 HTTP 507 中文消息并写日志。服务端对外可读错误（无网络、仅 Wi‑Fi、缓存清理中、取消、一般失败、无法创建缓存目录）改为中文。
- **MainActivity（3602 行）**：下载管理器每项新增“暂停/继续”按钮（与取消并列）；下载或重转写期间切后台不暂停 WebView（`handleLeavingForeground` / `pauseWebView` 检查 `assetServer.hasActiveDownloads()`）；首次 `page-download/page-status` 出现“正在下载”时请求 `POST_NOTIFICATIONS`（Android 13+，每进程一次）；NativeBridge 检测 `启动失败` 与 `模型下载失败` → 原生失败对话框（去重）；三步引导（`showOnboardingStep`）与失败页/重试/网络设置/离线说明方法。
- **页面（prepare_web_assets.py）**：`fetchModelFile` 先读取 `.gz` 错误体；`.gz` 非 404 时直接抛出可读错误（不再回退请求未打包的明文 `.onnx/.tzf`），仅 404 时才回退 plain 并同样读取错误体；`getModel` 下载失败提示对存储/Wi‑Fi/无网络/取消类错误不再追加“请检查网络后重试”。
- **Manifest / check_apk / 文档**：新增 `FOREGROUND_SERVICE_DATA_SYNC` 权限与 `.DownloadService`（exported=false，类型 dataSync）；`check_apk.py` 权限集由 6→7、必需类新增 `DownloadService`；PRIVACY/CHANGELOG/CHANGES 同步。

### C. 模拟器实测（Android 15 API 35、WebView 124、`-no-audio`、ATD）

**网络准备**：模拟器冷启动后 Wi‑Fi 未自动连接；用 `adb root` + `cmd wifi connect-network AndroidWifi open` 连接后 `ping 8.8.8.8` 通过。以下下载测试使用真实网络（模型源 `hf-mirror.com`）。

1. **通知栏进度与暂停/继续/取消动作**（中间构建；通知服务与下载状态机代码与最终构建相同）：
   - 删除缓存的 `en-ru-uk.tzf.gz`，用 `ACTION_SEND` 分享 `tl_en.wav` 触发真实 33,400,935 字节下载；日志 `[dl] download foreground service started; active=1`、`[model] downloading en-ru-uk.tzf.gz from hf-mirror.com (33400935 bytes, sha256 5215d4e6c90b…)`。
   - `dumpsys notification --noredact`：`pkg=com.tinyasr.mobile id=43`，`channel=tinyasr_downloads`，`flags=ONGOING_EVENT|ONLY_ALERT_ONCE|NO_CLEAR|FOREGROUND_SERVICE`，`actions=2`：`[0] "暂停"`、`[1] "取消下载"`，`android.text=String (en-ru-uk.tzf.gz  2.3 / 31.9 MiB (7%))`、`progress=7`、`progressMax=100`。`dumpsys activity services`：`DownloadService`，`isForeground=true foregroundId=43 types=0x00000001`（dataSync）。
   - 用 `adb shell am startservice -n com.tinyasr.mobile/.DownloadService -a com.tinyasr.mobile.action.DOWNLOAD_PAUSE_ALL` 触发与通知按钮相同的 service action（未实际用手点通知栏按钮）：日志 `[model] download paused by user: en-ru-uk.tzf.gz`、`[dl] download notification action=com.tinyasr.mobile.action.DOWNLOAD_PAUSE_ALL; active=1, running=0, paused=1`；通知文本停在 `30.0 / 31.9 MiB (94%)`，动作变为 `[0] "继续"`、`[1] "取消下载"`。
   - 同样方式触发 `DOWNLOAD_RESUME_ALL`：日志 `[model] download resumed by user`、`[dl] ... RESUME_ALL; active=1, running=1, paused=0`；随后 `100% (33400935/33400935)`、`model cached and verified: en-ru-uk.tzf.gz (33400935 bytes, sha256 5215d4e6c90b…)`；`dumpsys activity services` 无 `DownloadService`，`dumpsys notification` 中 id=43 计数为 **0**。
   - **未测试**：实际点击通知栏按钮、通知栏“取消下载”动作、实际 `POST_NOTIFICATIONS` 拒绝/重新授权、按 Home/锁屏后的后台下载。
2. **应用内下载管理器暂停/继续**（较早中间构建；暂停/继续代码与最终构建相同）：删除 `en-ru-uk.tzf.gz` 后触发下载，下载管理器显示活动项；点“暂停”后日志 `download paused by user`，UI 为 `已暂停 1.8/31.9 MiB · cas-bridge.xethub.hf.co`，3 秒后仍为 1.8 MiB；点“继续”后日志 `download resumed by user`，随后日志 25% → 50% → 75% → 100%，最终 `model cached and verified`（33,400,935 字节），缓存目录存在 `.gz` 与 `.verified`。
3. **断网首启失败页 / 离线说明 / 三步引导**：
   - `pm clear com.tinyasr.mobile`（清空模型、设置与首启标记）并关闭 Wi‑Fi/移动数据后启动：日志 `[ui] showing first-run onboarding (step 1/3)` 与 `启动失败：…`；界面出现原生“首次准备未完成”对话框（含错误摘要与“重试 / 网络设置 / 离线说明”）。
   - 点“离线说明”：显示“离线使用与网络说明”（首次准备、下载与存储、离线使用、隐私，含“关闭 / 重试”）；关闭后回到三步引导：`欢迎使用 TinyASR 语音转写（1/3）` → `麦克风与权限（2/3）` → `开始使用与隐私（3/3）`，有“下一步 / 跳过 / 完成”，第 3 步有“查看功能清单”；点“完成”后日志 `onboarding finished`。
   - 改进错误文案后重新构建并安装（保留 `onboardingDone=true`、模型目录为空），仍断网启动：失败页详情显示 `启动失败：当前无网络连接，无法下载模型（silero_vad.onnx.gz）；请联网后重试。请检查网络连接后重新打开应用。`（`.gz` 错误体不再被 404“unknown model file”覆盖）。
   - 重新连接 AndroidWifi，点失败页“重试”：日志 `[page] retrying page load after preparation failure`、`[dl] download foreground service started`、`[model] downloading silero_vad.onnx.gz …`、`model cached and verified: silero_vad.onnx.gz (1936861 bytes)`、`准备就绪`、`model cached and verified: tinylid.bin.gz (3877996 bytes)`、`[dl] download foreground service destroyed`；缓存目录有 `silero_vad.onnx.gz`、`silero_vad.onnx.gz.verified`、`tinylid.bin.gz`、`tinylid.bin.gz.verified`；通知与服务计数均为 0。
   - **未测试**：失败页“网络设置”按钮（应打开系统无线设置）、三步引导“跳过”和“查看功能清单”分支、拒绝通知权限后下载、真实磁盘不足（`StatFs` 507 分支仅通过代码路径/日志验证，未在设备上制造不足）、后台/锁屏下载。
4. **最终 APK 复验**（2026-12-29，最终 APK 874,926 字节 / `9644ca768d197018b752d382f4e6b77c8becf4589b735f692dd48ecef3105480`）：`adb install -r` 成功覆盖安装；启动后日志 `[app] TinyASR Android version=1.6.0 (13), package=com.tinyasr.mobile`、`[page-status] 准备就绪…`；菜单按钮在 (982,117) 打开菜单，点“功能与更新”后对话框标题为 `功能与更新 · 1.6.0 (13)`；点“版本更新信息（CHANGELOG…）”后日志 `[ui] changelog dialog opened`，标题为 `版本更新信息 · 当前 1.6.0 (13)`（正文为可滚动 TextView，未逐屏抓取；包内 CHANGELOG/PRIVACY/CHANGES 与仓库逐字节一致已由 `APK_CHECK_OK` 校验）。最终 APK 上未重复执行下载/失败页流程（相关代码与已测中间构建相同，最终新增为页面错误体读取与失败页/引导代码及文档同步）。

### D. 已知限制与待验证

- **真机验证未执行**：本环境无实体设备；以下新增项仅模拟器验证，均列入 `DEVICE-VALIDATION.md`（D-D1～D-D8，共 **47 项**）：真实通知栏点按、允许/拒绝通知权限、真实后台/锁屏下载、暂停期间网络中断、真实存储不足、失败页“网络设置”按钮、三步引导的跳过/功能清单分支等。
- 下载暂停保持上游连接；若网络在暂停期间中断/超时，继续可能失败，需要重新发起（保留 `.part` 续传）。通知动作为**聚合操作**（暂停/继续/取消全部活动下载），不支持单任务通知操作。
- 前台服务受 Android 后台启动限制；应用被强停/进程被杀后下载中断；Android 15 `dataSync` 前台服务有累计 6 小时/24 小时限制（普通模型下载远低于此）。拒绝通知权限时下载仍继续但不显示通知。
- 失败页“重试”重新加载页面，会丢失当前页面未保存的转写结果；适用于准备阶段/模型下载失败场景。错误详情以页面/网络层文本为准，可能含英文技术信息。
- 其余限制同 v1.5.1（识别上下文准确率未量化、重新转写替换页面结果、版本/字符上限、多片段合并固定 500 ms、字幕文件分享依赖接收应用、离线内置更新日志、单线程 WASM、可复现仅同机同工具链）。

## v1.5.1 验证摘要（历史｜2026-12-29｜热词 / 上下文偏置）

最终 APK：`866,734` 字节，SHA-256 `c9a93c7cf5171674bc6cbde765962a577b70b362c6a776401e76b29cabc2dc6f`（versionCode 12，versionName 1.5.1，证书指纹同 1.1.x，可覆盖升级；权限仍为原来的 6 项，未新增权限）。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，关键输出：

```
PASS  requires marker: window.__tinyasrGetContext
PASS  requires marker: window.__tinyasrSetContext
PASS  requires marker: tinyasr_file_set_context
PASS  requires marker: tinyasr_session_set_context
PATCH_TEST_OK page_sha256=4e23fe22bc261c8c9c0072f0b244dff9e51c76a240710efeda1df6c68fb3b682 bytes=92748
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
[English] last-transcription: state=done lang=en chars=97 timeline_segs=3
[English] context applied: {'kind': 'file', 'titleChars': 10, 'descriptionChars': 8, 'captionChars': 8, 'score': 2}
[Chinese] last-transcription: state=done lang=zh-Hans chars=38 timeline_segs=2
[Chinese] context applied: {'kind': 'file', 'titleChars': 10, 'descriptionChars': 8, 'captionChars': 8, 'score': 2}
[error-state] state=error error=Unable to decode audio data
[worker] start context: {'kind': 'session', 'titleChars': 10, 'descriptionChars': 8, 'captionChars': 8, 'score': 2}
[worker] replay context: {'kind': 'session', 'titleChars': 10, 'descriptionChars': 8, 'captionChars': 8, 'score': 2}
[context] cleared default: {'title': '', 'description': '', 'caption': '', 'score': 0}
E2E_OK
SHA-256: c9a93c7cf5171674bc6cbde765962a577b70b362c6a776401e76b29cabc2dc6f   (第 1 次构建)
SHA-256: c9a93c7cf5171674bc6cbde765962a577b70b362c6a776401e76b29cabc2dc6f   (第 2 次构建)
build\app-unsigned.apk: identical
build\app-with-dex.apk: identical
build\app-aligned.apk: identical
build\dex\classes.dex: identical
dist\TinyASR-Android-1.5.1.apk: identical
REPRODUCIBLE_OK
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.5.1.apk size=866734 sha256=c9a93c7cf5171674bc6cbde765962a577b70b362c6a776401e76b29cabc2dc6f entries=32
CI_OK version=1.5.1 (12) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.5.1.apk size=866734 sha256=c9a93c7cf5171674bc6cbde765962a577b70b362c6a776401e76b29cabc2dc6f e2e=ok repro=identical
```

- **JVM：110 项断言**（重采样 9 / 续传决策 23 / 缓存淘汰 8 / 录音命名 30 / 字幕格式化 40）+ `MANIFEST_CHECK_OK`。本轮没有新增纯 JVM 类，断言数与 v1.5.0 相同。
- **Web 补丁契约**：`test_web_patch.py` 必需标记 **35→39**（新增 `window.__tinyasrGetContext`、`window.__tinyasrSetContext`、`tinyasr_file_set_context`、`tinyasr_session_set_context`）+ 9 个禁止的上游英文残留；`node --check` 6 个脚本块；从上游生成两次字节一致并与仓库页面一致。页面 92,748 字节，SHA-256 `4e23fe22bc261c8c9c0072f0b244dff9e51c76a240710efeda1df6c68fb3b682`。
- **Chrome E2E（真实 WASM 引擎）**：
  - 通过页面 hook 设置上下文：`title='TinyASR 热词'`（10 字符）、`description='离线语音识别测试'`（8）、`caption='Hello 测试'`（8）、`score=2.0`；`ui-checks.contextHook=True`，`contextValue` 与设置一致。
  - 英文文件转写完成后 `window.__tinyasrLastContext = {kind:'file', titleChars:10, descriptionChars:8, captionChars:8, score:2}`；中文文件转写同样为 `kind:'file'` 且计数一致（真实 `tinyasr_file_set_context` 调用成功，识别结果保持 97 字 / 3 句与 38 字 / 2 句）。
  - 直接向 Worker 发送 `start`（`en-ru-uk.tzf`, lang=en, context=当前上下文）→ `window.__tinyasrLastContext.kind='session'` 且计数/强度一致；发送 `replay`（chunks=[], finish=true）→ 同样 `kind='session'`（真实 `tinyasr_session_set_context` 在两次 newSession 后调用）。
  - 清空：`__tinyasrSetContext(null)` 后 `__tinyasrGetContext()` 返回 `{title:'', description:'', caption:'', score:0}`（空上下文不启用偏置）。
  - 原有断言全部通过：中英文时间轴、点击回放、自动滚动、实时“识别中”行、录音时间轴 helper、`last-transcription` 完成状态、不可解码 WAV 的 `error` 状态。
- **APK 静态校验**：`APK_CHECK_OK` —— 包名/版本 1.5.1 (12)、targetSdk 35、精确 6 权限不变、`RecordingProvider` 属性不变、v2+v3 签名与证书 `b2f72800…65c7`、zipalign、无模型、32 条目、包内页面/模型清单/5 份文档与仓库一致、包内 CHANGELOG 当前版本行匹配 1.5.1/12。
- **可复现构建**：同一源码连续两次构建 5 个阶段与最终 APK 全部 identical（`REPRODUCIBLE_OK`）；最终 866,734 字节 / `c9a93c7c…`。

### B. 实现与数据流

- **原生设置**（`AppSettings.java`）：SharedPreferences `settings` 新增 `ctx_title`（上限 2,000）、`ctx_description`（10,000）、`ctx_caption`（10,000）、`ctx_score`（float，默认 1.5，允许 0.5–3.0）。保存/读取均 trim 与截断；越界强度回退 1.5；`clearRecognitionContext` 删除这 4 个键；`recognitionContextJson` 输出 `{title, description, caption, score}`。未新增任何权限。
- **设置界面**（`MainActivity.showRecognitionContextDialog`）：菜单新增“识别上下文（热词 / 术语）[· 已设置]”；对话框含本机处理说明、3 个多行输入框、强度输入框与“保存 / 清空已保存 / 取消”。强度为空/非数字/越界时提示且不关闭对话框；保存与清空均写诊断日志（仅字符数与强度）。
- **桥与页面**（`NativeBridge.getRecognitionContext` → `window.__tinyasrGetContext()`）：页面每次 start/replay/file 前通过 JS 桥实时读取本机设置，并把 `context` 放入 `worker.postMessage`。`__tinyasrSetContext(ctx)` 提供测试用覆盖值；无桥且无覆盖值时返回空上下文。
- **Worker**（`prepare_web_assets.py` 注入 `worker-src`）：`contextPtr`/`applyContext` 把字符串经 `cstr()` 写入 WASM 内存（空字段传 NULL），`score` 非正数传 0（引擎默认 1.5）；`start` 与 `replay` 在 `newSession()` 后、`file` 在 `tinyasr_file_new()` 后立即调用对应 `*_set_context`，并在 `finally` 释放临时字符串。应用后回传 `{type:"context", kind, titleChars, descriptionChars, captionChars, score}`；页面 `onWorker` 记录 `window.__tinyasrLastContext` 并通过 `__tinyasrLog` 写 `[context] engine applied; …`。WASM 二进制未改动。
- **日志与隐私**：日志只有字符数/强度/kind（如 `[ctx] page read recognition context; titleChars=18, descriptionChars=19, captionChars=13, score=2.0`、`[context] engine applied; kind=file, titleChars=18, descriptionChars=19, captionChars=13, score=2`），不记录上下文正文，也不写入录音文件或导出。

### C. 模拟器实测（Android 15 API 35、WebView 124、`-no-audio`、1080×2340、density 420）

1. **安装与版本**：`adb install -r dist\TinyASR-Android-1.5.1.apk`（覆盖旧 1.5.0）成功；启动日志 `TinyASR Android version=1.5.1 (12)`、`准备就绪`。
2. **菜单与对话框**：菜单显示“识别上下文（热词 / 术语）”（未设置无后缀）；打开后标题“识别上下文（热词 / 术语）”，含 4 段说明、3 个多行输入框（关键词 / 补充说明 / 相关文本）、强度输入框（预填 `1.5`）与按钮“清空已保存 / 取消 / 保存”，界面在 1080×2340 上完整可见。
3. **非法强度校验**：把强度改为 `9.0` 后点“保存”，对话框保持打开（未被关闭）——与应用校验 `0.5–3.0` 一致（提示 Toast 不进入 uiautomator 文本树）。
4. **保存**：用 adb 输入 ASCII 文本：关键词 `TinyASR alpha beta`（18 字符）、补充说明 `offline speech test`（19）、相关文本 `hello context`（13）、强度 `2.0`；点“保存”后对话框关闭，日志 `[ctx] recognition context saved; titleChars=18, descriptionChars=19, captionChars=13, score=2.0`；再次打开菜单显示 `识别上下文（热词 / 术语） · 已设置`。
5. **持久化**：强制停止并重启应用后菜单仍显示“已设置”，重新打开对话框 4 个字段值与保存时完全一致（`TinyASR alpha beta` / `offline speech test` / `hello context` / `2.0`）；覆盖安装后续构建（`adb install -r`）并重启后字段仍保留。
6. **文件转写实际生效**：用 `ACTION_SEND` 分享 `file:///data/data/com.tinyasr.mobile/files/tl_en.wav`（253,486 字节真实英文 TTS）到应用；日志依次出现
   - `[ctx] page read recognition context; titleChars=18, descriptionChars=19, captionChars=13, score=2.0`
   - `[context] engine applied; kind=file, titleChars=18, descriptionChars=19, captionChars=13, score=2`
   - `[page-status] 完成（English）：本机速度约为实时的 2.8 倍…`
   说明页面从原生设置读取的上下文经 Worker 传到了 WASM `tinyasr_file_set_context`，文件转写正常完成。
7. **清空**：重新打开对话框点“清空已保存”，对话框关闭，日志 `[ctx] recognition context cleared`；菜单项恢复为无“已设置”后缀。
8. **未在设备上执行**：真实麦克风录音的 `start` 路径与自动语言切换的 `replay` 路径（ATD 静音且无真实麦克风；由 Chrome E2E 直接向 Worker 发 `start`/`replay` 并在真实 WASM 上验证）；中文/Unicode 文本的设备端输入（设备对话框用 ASCII 字段验证，中文标题仅在 Chrome E2E 经页面 hook 验证）；识别准确率提升的人工样本对比（见 D）；输入框上限 2,000/10,000 字符的边界仅在代码层与读取逻辑保证（未在设备上粘贴超长文本）；设置界面在极小屏/大字体下的布局（默认字号验证）。

9. **最终构建复验**：安装最终 APK（`c9a93c7c…`）后启动，日志 `version=1.5.1 (12)`、`准备就绪`；应用内“版本更新信息”显示 `当前 1.5.1 (12)`；在“识别上下文”保存关键词 `final test`（10 字、强度默认 1.5）后分享导入 `tl_en.wav`，日志 `[ctx] page read recognition context; titleChars=10, descriptionChars=0, captionChars=0, score=1.5`、`[context] engine applied; kind=file, titleChars=10, descriptionChars=0, captionChars=0, score=1.5`、`完成（English）：本机速度约为实时的 3.6 倍…`。C 节第 2–7 项在中间构建 `b62f1052…` 上完成，该构建与最终构建的 Java 代码、页面（`4e23fe22…` / 92,748 字节）和权限完全相同，最终构建仅同步了包内 CHANGELOG / PRIVACY / CHANGES 文档。

### D. 已知限制与待验证

- **准确率收益未验证**：本版只保证“上下文保存/读取正确、三条路径都调用真实 WASM set_context、空上下文不启用、识别不崩溃/结果仍正常”。热词/术语偏置对真实语音（尤其专名、同音词）的准确率增益需按 `DEVICE-VALIDATION.md` D-C3 用 5–10 个专名样本人工对比（同一音频无上下文 vs 有上下文 score 1.5/2.0/2.5），模拟器与 E2E 不能量化收益。
- **生效时机**：上下文在会话/文件创建时应用；修改对下一次录音、语言切换重放、文件转写/重新转写生效，不改变正在进行的会话。
- **应用侧上限**：关键词 2,000 字符、补充说明与相关文本各 10,000 字符；偏置强度 0.5–3.0（非法输入被拒绝/读取时回退 1.5）；引擎会自动过滤单 BPE 片段常用词，不保证所有专名都能纠正。
- **隐私**：上下文仅保存在本机 SharedPreferences 并传给本机 WASM；不写入录音 `.json`、不导出、不上传；日志仅记录字符数与强度。
- **真机 39 项未执行**：本环境无实体设备，全部设备证据来自 Android 15 ATD 静音模拟器；真实麦克风、MediaPlayer 实际出声与路由、第三方应用接收分享、后台继续/通知、Android 8–9 回退、鸿蒙/卓易通原生回退及识别上下文真机行为均待实体设备确认（见 `DEVICE-VALIDATION.md`）。
- 其余限制同 v1.5.0：重新转写替换页面结果；版本上限 10、正文 200,000 字符、时间轴 4,000 条、超时 180 秒；多片段合并 SRT 固定 500 ms 间隔、不做静音对齐；单文件 SRT/VTT 仅当前片段；字幕文件分享依赖接收应用；离线内置更新日志；单线程 WASM；可复现构建仅同机同工具链验证。

## v1.5.0 验证摘要（历史｜2026-12-29｜语音记录工作台：转写版本、重新转写、批量字幕与字幕文件分享）

最终 APK：`858,542` 字节，SHA-256 `e25e10b44f70cd180f06fd98932c811c53036201ee2a31ac7b037ca5482722dd`（versionCode 11，versionName 1.5.0，证书指纹同 1.1.x，可覆盖升级；权限仍为原来的 6 项）。

### A. 自动化测试与发布门禁

命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，关键输出：

```
PATCH_TEST_OK page_sha256=c957b3c3d4618c520a3461711de605d69f6a65f22f92f6a3784b7f830f9f5ce5 bytes=90289
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=40 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
[English] last-transcription: state=done lang=en chars=97 timeline_segs=3
[Chinese] last-transcription: state=done lang=zh-Hans chars=38 timeline_segs=2
[error-state] state=error error=Unable to decode audio data
E2E_OK
SHA-256: e25e10b44f70cd180f06fd98932c811c53036201ee2a31ac7b037ca5482722dd   (第 1 次构建)
SHA-256: e25e10b44f70cd180f06fd98932c811c53036201ee2a31ac7b037ca5482722dd   (第 2 次构建)
build\app-unsigned.apk: identical
build\app-with-dex.apk: identical
build\app-aligned.apk: identical
build\dex\classes.dex: identical
dist\TinyASR-Android-1.5.0.apk: identical
REPRODUCIBLE_OK
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.5.0.apk size=858542 sha256=e25e10b44f70cd180f06fd98932c811c53036201ee2a31ac7b037ca5482722dd entries=32
CI_OK version=1.5.0 (11) apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.5.0.apk size=858542 sha256=e25e10b44f70cd180f06fd98932c811c53036201ee2a31ac7b037ca5482722dd e2e=ok repro=identical
```

- **JVM：110 项断言**（重采样 9 / 续传决策 23 / 缓存淘汰 8 / 录音命名 30 / 字幕格式化 40）+ `MANIFEST_CHECK_OK`。`SubtitleTest` 新增 `testMergeWithOffsets` **9 项**：结果条数保持、第二段起点 = 前段最后 end + 500 ms、首段不变、gap=0、跳过空段不移位、`null` 输入、单段不变、合并 SRT 连续编号与平移时间、合并 VTT 平移时间。
- **Chrome E2E**：既有时间轴断言（中英文分句、点击回放、自动滚动、实时“识别中”行、录音时间轴 helper）全部通过；v1.5.0 新增：
  - 英文文件转写完成：`__tinyasrGetLastTranscriptionEncoded()` 解析为 `state=done, lang=en, chars=97, timeline_segs=3`，正文等于页面纯文本、时间轴段落与句数等于 DOM；
  - 中文文件转写完成：`state=done, lang=zh-Hans, chars=38, timeline_segs=2`；
  - 不可解码的 `.wav`：`state=error, error=Unable to decode audio data`。
- **Web 补丁契约**：`test_web_patch.py` 35 个必需标记 + 9 个禁止的上游英文残留；有 Node 时 `node --check` 6 个脚本块；从上游生成两次字节一致并与仓库页面一致。页面 90,289 字节，SHA-256 `c957b3c3d4618c520a3461711de605d69f6a65f22f92f6a3784b7f830f9f5ce5`。
- **APK 静态校验**：`APK_CHECK_OK` —— 包名/版本 1.5.0 (11)、targetSdk 35、精确 6 权限不变、`RecordingProvider` 属性不变（manifest 未改，未新增权限）、v2+v3 签名与证书 `b2f72800…65c7`、zipalign、无模型（`.tzf/.gz/.onnx/.bin/.tpar`）、32 条目、14 个必需类（含 `RecordingStore$Revision` 内部类以外的类名检查不变）、包内页面/模型清单/5 份文档与仓库一致、包内 CHANGELOG 当前版本行匹配 1.5.0/11。
- **可复现构建**：同一源码连续两次构建，`app-unsigned.apk`、`app-with-dex.apk`、`app-aligned.apk`、`classes.dex` 与最终 APK 全部 identical（`REPRODUCIBLE_OK`）；最终 858,542 字节 / `e25e10b4…`。

### B. 数据格式核对（schema 2）

- 顶层仍保留 `transcript` 与 `segments`（当前版本镜像），新增 `schema: 2`、`current` 与 `revisions: [{id, createdAt, source, lang, transcript?, segments?}]`；`source` 为 `microphone`（保存时转写）或 `retranscribe`（重新转写）。
- 旧 schema 1（无 `revisions`）在内存中合成 1 个修订（`id="rev-0"`, `source="microphone"`, `createdAt=savedAt`），首次 `addRevision`/`setCurrentRevision`/`deleteOldRevisions` 写回 schema 2；无转写/无时间轴的静音录音不生成修订，也不写 `revisions`。
- 上限：最多 10 个修订（超出丢弃最旧）、单修订正文 200,000 字符、`segments` 4,000 条；元数据读取上限 12 MiB（避免多修订时被旧 512 KiB 截断）。
- 重命名只更新 `name`，不重建 JSON；`addRevision` 写入前转换旧格式，`current` 指向新版本。

### C. 模拟器实测（Android 15 API 35、WebView 124、`-no-audio`、1080×2340、`wm density 420`）

**测试数据**：把主机上真实英文语音 WAV（Windows TTS `Microsoft Zira Desktop.wav`，253,486 字节，约 7.9 s）`adb push` 并以 `rec-20261229-130000-en-8s.wav` 放入应用私有 `files/recordings/`；配套 `rec-20261229-130000-en-8s.json` 为**旧 schema 1**：`{"name":"Retranscribe_Test","lang":"en","durationSec":8,"savedAt":1766985000000,"transcript":"旧版本转写文本。","segments":[{"startMs":0,"endMs":1000,"text":"旧版本字幕。"}]}`。原有 `Timeline_Test`（22 s，注入 2 句）与静音 `rec-20261229-115411-en-26s` 保留。真机真实麦克风采集不在本环境（见 §D 与 `DEVICE-VALIDATION.md`）。

1. **安装/启动/版本**：`adb install -r dist\TinyASR-Android-1.5.0.apk` 成功；启动日志 `TinyASR Android version=1.5.0 (11)`、`准备就绪`；底部四按钮完整（复制转写 / 编辑·粘贴 / 时间轴 / 模型缓存）；“菜单 → 功能与更新 → 版本更新信息”标题与正文显示 `当前 1.5.0 (11)` 与 1.5.0 条目。
2. **录音库与旧数据兼容**：库列出 `Retranscribe_Test`（`含转写/时间轴`，无“版本数”后缀，因只有 1 个合成版本）、`rec-20261229-115411-en-26s`、`Timeline_Test`；打开 `Retranscribe_Test` 的操作列表含 `播放 / 时间轴`、`重新转写（WAV）`、`转写版本（1）`、`分享录音（WAV）`、`分享转写文本（.txt）`、`导出字幕（SRT / VTT）`、`导出到“音乐/TinyASR”`、`重命名`、`删除`；点“转写版本（1）”显示 `● 当前 · 12-29 13:10 · 录音时转写 · en · 8 字 · 1 句`（旧 JSON 的 `savedAt` 转为时间、顶层正文与 1 条时间轴合成 1 个版本）。
3. **重新转写成功路径**：点“重新转写（WAV）”→ 确认框（标题“重新转写该录音？”，正文说明将使用当前页面语言/模型设置、当前页面结果会被替换、保存为新版本并保留旧版本与音频）→ `开始重新转写` → 不可取消进度框“正在重新转写”。日志：`[rec] retranscription started; file=rec-20261229-130000-en-8s.wav, bytes=253486`；页面 `正在转写… 100%`、`完成（English）`；随后 `[rec] added revision rev-1798521687597 for rec-20261229-130000-en-8s.wav (source=retranscribe, lang=en, chars=97, segments=3, total=2)` 与 `[rec] retranscription saved: file=…, lang=en, chars=97, segments=3`。拉取 JSON：`schema:2`、`current:1`、`revisions` 长度 2（第 1 个 `source:"microphone"` 旧文本 8 字/1 句；第 2 个 `source:"retranscribe"` 正文 97 字符、3 条 segments：160–520 `Hello!`、1280–3880 `This is a test of offline speech recognition.`、4520–7200 `The quick brown fox jumps over the lazy dog.`），顶层 `transcript` 为新文本、`segments` 为 3 条；录音库列表该条显示 `· 2 个版本`。
4. **版本切换**：打开“转写版本（2）”，列表为 `● 当前 · 12-29 13:21 · 重新转写 · en · 97 字 · 3 句`、`○ 12-29 13:10 · 录音时转写 · en · 8 字 · 1 句`，另有 `删除旧版本（保留当前）`。点旧版本：日志 `[rec] switched revision for … -> 1/2`、`[rec] revision switched via UI; file=…, index=0/2`，库对话框重新打开；再打开版本列表点新版本：日志 `-> 2/2`。切回新版后拉取 JSON 为 `current:1`、顶层 `transcript` 97 字符、`segments` 3 条（旧版镜像的切换由同一 `mirrorCurrent` 代码路径完成；所有版本数据始终保留在 `revisions`）。
5. **重命名保留版本**：录音库 →“重命名”，在原名后追加 `R` 保存 → `Retranscribe_TestR`；日志 `renamed recording … -> Retranscribe_TestR`；拉取 JSON：`name` 已更新，`schema:2`、`current:1`、`revisions` 仍为 2（来源 `[microphone, retranscribe]`）、顶层 97 字符/3 条 segments 均未丢失。
6. **删除旧版本**：打开“转写版本（2）”→ `删除旧版本（保留当前）` → 确认框“将删除 1 个旧转写版本，仅保留当前版本。音频与其他录音不受影响。”→ `删除`；日志 `[rec] deleted old revisions for …; removed=1, kept=1`、`[rec] old revisions deleted via UI; … removed=1`；拉取 JSON：`revisions` 仅 1 项（`source:"retranscribe"`）、`current:0`、顶层 97 字符/3 条；库列表该条不再显示“2 个版本”。
7. **静音录音失败保护**：对无修订的 26 s 静音录音 `rec-20261229-115411-en-26s` 执行重新转写：页面很快“完成（English）”但无文字，日志 `[rec] retranscription produced no text; file=…, lang=en`；进度框关闭并弹出“重新转写失败 / 没有识别到文字（录音可能为静音，或模型未就绪）。旧版本未被修改。”；其 JSON 仍为 `{"name":"rec-20261229-115411-en-26s","lang":"en","durationSec":26,"savedAt":…}`（没有 `revisions`、未新增版本），之后录音库仍正常列出该条（无转写标记）。
8. **页面结果 → 时间轴菜单 → 批量字幕**：`adb shell am force-stop` 后用 `ACTION_SEND` 分享 `file:///data/data/com.tinyasr.mobile/files/tl_en.wav`（253,486 字节真实英文 TTS）启动；日志 `shared file copied`、`handed shared file to page`、`importing shared file`、`完成（English）`。底部“时间轴”菜单 6 项：复制带时间轴文本（全部片段）/ 导出 SRT（当前片段，3 句）/ 导出 VTT（当前片段，3 句）/ 分享字幕…（SRT / VTT 文本或文件）/ 导出全部片段字幕 ZIP（1 个片段）/ 导出合并字幕 SRT（按片段顺序累加）。
   - 导出 ZIP：日志 `[timeline] subtitle zip ok: tinyasr-20261229-132345-subtitles.zip (935 bytes, paragraphs=1, cues=3) -> 已导出字幕包：下载/TinyASR/tinyasr-20261229-132345-subtitles.zip`；`adb pull` 后 `zipfile` 检查条目为 `['part-01.srt', 'part-01.vtt', 'README.txt']`；`part-01.srt` 3 条 cue（`00:00:00,160 --> 00:00:00,520 Hello!` 等），`part-01.vtt` 以 `WEBVTT` 开头、时间戳用点号，`README.txt` 为 UTF-8 中文说明（片段数/句数/500 ms 合并说明）。
   - 导出合并 SRT：日志 `[timeline] merged subtitle ok: tinyasr-20261229-132355-merged.srt (197 bytes, cues=3, paragraphs=1) -> 已导出字幕：下载/TinyASR/tinyasr-20261229-132355-merged.srt`；拉取内容为 3 条连续编号 cue，时间与当前片段一致。设备上页面只有 1 个片段，多片段偏移合并由 JVM `testMergeWithOffsets` 覆盖（9 项断言），未在设备上实测多片段。
9. **字幕文件分享**：时间轴 → `分享字幕…` 列表 4 项（SRT 文本 / VTT 文本 / SRT 文件 / VTT 文件）；选“分享 SRT 字幕文件（.srt）”：日志 `[timeline] shared subtitle file: tinyasr-20261229-132417.srt (197 bytes, cues=3) path=/data/user/0/com.tinyasr.mobile/cache/subtitles/tinyasr-20261229-132417.srt`；`dumpsys activity` 显示 `com.android.intentresolver/.ChooserActivity` 被拉起（ATD 镜像无接收应用，界面显示 `No apps can perform this action.`）；`cache/subtitles/` 下文件 197 字节，内容为同一 3 条 cue 的 SRT。录音库 `Timeline_Test` 的动作含 `重新转写（WAV）`、`转写版本（1）`、`导出字幕（SRT / VTT）`；字幕菜单为 4 项（复制带时间轴文本 / 导出 SRT（2 句）/ 导出 VTT（2 句）/ 分享字幕…），分享子菜单 4 项显示正常（未逐项选择）。
10. **未在设备上执行**：真实麦克风录音后重新转写、重新转写期间切后台的完整流程、180 秒超时触发、损坏 WAV 在设备上的失败提示（由 E2E 覆盖页面 `error` 状态）、VTT 文件分享（本次选择 SRT 文件）、多片段 ZIP（≥2 个 part）与多片段合并时间轴在设备上的播放对齐、第三方应用实际接收字幕文件。`Timeline_Test` 等旧录音未重新执行为新版本（仅验证版本列表/菜单显示）。

### D. 已知限制（v1.5.0）

- **真机验证未执行**：本环境无实体设备；v1.5.0 全部设备证据来自 Android 15 ATD 静音模拟器（`-no-audio`），重新转写使用**预置的真实 TTS 英文 WAV 文件**而非真实麦克风采集。真实麦克风 → 重新转写 → 版本切换 → 分享的整链路、MediaPlayer 实际出声/路由、第三方应用接收分享、Android 8–9 导出回退、鸿蒙/卓易通原生回退等 **35 项**均列于 `DEVICE-VALIDATION.md`，状态为待验证。
- 重新转写会替换当前页面结果，使用当前页面语言/模型设置；正在录音时禁止重新转写；转写超时上限 180 秒，超时/静音/解码失败/保存失败均不修改旧版本。
- 每条录音最多 10 个转写版本、每版本正文 ≤200,000 字符、时间轴 ≤4,000 条；超出时丢弃最旧版本或截断；静音录音不生成版本。
- 单文件“导出 SRT/VTT 字幕”仍只导出当前片段；新增全部片段 ZIP（每片段 SRT+VTT+README）与合并 SRT（按片段顺序、固定 500 ms 间隔、不做静音对齐），合并仅针对页面时间轴且不写入音频文件。
- 字幕文件分享依赖设备已安装且声明可接收 `application/x-subrip` / `text/vtt` 的应用；ATD 模拟器无此类应用（仅系统选择器）。缓存字幕文件位于 `cache/subtitles/`（系统可清理），分享授权为临时只读授权。
- 相同边界同 v1.4.3：同一 Windows 机器/工具链下可复现构建；页面需 WebView ≥ 91（建议 110+）；推理为单线程 WASM；版本更新信息为离线内置；Android 8–9 回退路径与真机相关项未在实体设备验证。

## v1.4.3 验证摘要（历史｜2026-12-29｜发布工程、补丁契约、APK 校验与可复现构建）

最终 APK：`846,254` 字节，SHA-256 `014cbe66be17bf1410cc21f9eb879f71ec58dbc7cf9cde17cb21e3b26e646a47`（versionCode 10，versionName 1.4.3，证书指纹同 1.1.x，可覆盖升级）。本版应用代码与 1.4.2 相同，差异在构建/打包与工具脚本、文档。

### A. 一条命令的发布门禁（`tools/ci.ps1 -CheckRepro`）

执行：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro`（环境变量提供签名密钥）→ **退出码 0**，输出：

```
PATCH_TEST_OK page_sha256=80194fcf3b7887dc7081c4fe06427d70fff858805c6ca834234c1585f30438fa bytes=89092
PcmResamplerTest: passed=9 failed=0
ResumePlannerTest: passed=23 failed=0
QuotaPlannerTest: passed=8 failed=0
RecordingNamingTest: passed=30 failed=0
SubtitleTest: passed=31 failed=0
MANIFEST_CHECK_OK
JAVA_TESTS_OK
E2E_OK
SHA-256: 014cbe66be17bf1410cc21f9eb879f71ec58dbc7cf9cde17cb21e3b26e646a47   (第 1 次构建)
SHA-256: 014cbe66be17bf1410cc21f9eb879f71ec58dbc7cf9cde17cb21e3b26e646a47   (第 2 次构建)
build\app-unsigned.apk: identical
build\app-with-dex.apk: identical
build\app-aligned.apk: identical
build\dex\classes.dex: identical
dist\TinyASR-Android-1.4.3.apk: identical
REPRODUCIBLE_OK
APK_CHECK_OK apk=D:\codes\tinyasr-android\dist\TinyASR-Android-1.4.3.apk size=846254 sha256=014cbe66… entries=32
CI_OK version=1.4.3 (10) … e2e=ok repro=identical
```

各门禁明细：

| 门禁 | 工具 | 结果 |
|---|---|---|
| Web 补丁契约 | `tools/test_web_patch.py` | 从上游 `D:\codes\tinyasr\web` 生成两次，`index.html` 字节一致且与仓库 `assets/web/index.html`（89,092 字节）一致；33 个必需标记全部存在、9 个禁止的上游英文/旧按钮标记全部不存在；`node --check` 6 个脚本块通过；`PATCH_TEST_OK` |
| JVM 单测 + 模型清单 | `tools/run-java-tests.ps1` | 101 项断言（9+23+8+30+31）全过；`MANIFEST_CHECK_OK`；`JAVA_TESTS_OK` |
| 主机 E2E | `tools/e2e_web_test.py`（Chrome + 本地模型） | `E2E_OK`：英文 3 句/中文 2 句时间轴；点击第 2 句回放并高亮（1.77 s / 4.74 s）；自动滚动（英文 `scrollTop=106`、中文 `48`，当前句滚入 120 px 视口）；识别中行；录音时间轴 helper 3/2 条；页面未改动，与 v1.4.2 相同 |
| 可复现构建 | `build-apk.ps1` + `package_apk.py`，连续构建两次 | 5 个阶段（`app-unsigned.apk`、`app-with-dex.apk`、`app-aligned.apk`、`classes.dex`、最终 APK）哈希两次完全一致；最终 `014cbe66…` |
| APK 校验 | `tools/check_apk.py` | `APK_CHECK_OK`：32 条目、无模型文件；包名 `com.tinyasr.mobile`、versionCode 10、versionName 1.4.3、targetSdk 35；权限恰为 6 项（INTERNET、ACCESS_NETWORK_STATE、RECORD_AUDIO、FOREGROUND_SERVICE、FOREGROUND_SERVICE_MICROPHONE、POST_NOTIFICATIONS）；`RecordingProvider`（`.RecordingProvider`、authority `com.tinyasr.mobile.files`、`grantUriPermissions=true`、未导出）；`apksigner` v2+v3=true、签名证书 `b2f72800…65c7`；`zipalign -c -p 4` 通过；14 个必需类在 `classes.dex`；包内页面/模型清单/5 份许可文档与仓库逐字节一致；包内 CHANGELOG 当前版本行 = 1.4.3 / 10 |

### B. 可复现构建：问题定位与修复

1. **实验（修复前，1.4.2 源码）**：连续两次 `build-apk.ps1 -VersionName 1.4.2 -VersionCode 9`：
   - `app-unsigned.apk` 两次相同（`3d0f8679…`）——`aapt2` 资源条目时间戳本来就是固定的 1980-01-01；
   - `classes.dex` 两次相同（`b1044a82…`）；
   - `app-with-dex.apk`、`app-aligned.apk` 与最终签名 APK **两次不同**。
2. **根因**：`tools/package_apk.py` 用 `zipfile.write(dex, "classes.dex")` 写入 DEX，ZIP 头取的是 `build/dex/classes.dex` 的当前 mtime（两次构建相差数秒）；`aapt2` / `d8` / `zipalign` 本身是确定性的。签名密钥为 RSA/SHA-384（PKCS#1 v1.5 确定性），所以不是签名随机性问题。
3. **修复**：`classes.dex` 改为固定时间戳 `(1980,1,1,0,0,0)` 的 `ZipInfo` 写入并设置稳定属性。
4. **修复后验证**：
   - 同一 1.4.2 源码连续两次构建：5 个阶段全部一致，最终签名 APK `a33a99b6390b829f2b059af62df1478e9b589b53fbfd44b9efe2805b5f2459ec`。该重建包已归档为 `dist/old/TinyASR-Android-1.4.2.apk`。
   - v1.4.3：`ci.ps1 -CheckRepro` 的两次构建 5 个阶段全部一致，最终 `014cbe66…`。
5. **边界**：只在当前同一台 Windows 机器、同一 JDK / Android SDK build-tools 35.0.0 / Python / PowerShell 5.1 环境下验证；未验证不同 OS/工具链；若改用 ECDSA/DSA 签名密钥，签名随机数可能使最终 APK 字节变化；`zipalign` 与 `apksigner` 的版本升级也可能影响字节，需要在 CI 中重新跑 `-CheckRepro` 记录结果。

### C. 真机验证状态（未执行）

- 当前环境**没有实体 Android / 鸿蒙设备**，本轮仍未进行真机测试；已新增 `DEVICE-VALIDATION.md`（30 项检查 + 记录模板），逐项覆盖真实麦克风（中/英文）、**真实语音录音→自动保存 `.json` 含 `transcript`/`segments`**、MediaPlayer 实际出声与扬声器/蓝牙/耳机路由、后台继续录音与通知、通知权限拒绝、分享到第三方应用真实接收、Android 8–9 导出回退、鸿蒙/卓易通原生回退、字体 200%/TalkBack 等；当前状态均标记“待验证”。
- v1.4.3 最终 APK 的模拟器冒烟（Android 15 / API 35 / WebView 124 / `-no-audio`）：`install -r` 成功；日志 `TinyASR Android version=1.4.3 (10)`、`准备就绪`；底部四按钮 `复制转写`（163,1838）/`编辑 / 粘贴`（436,1838）/`时间轴`（684,1838）/`模型缓存`（934,1838）；应用内“版本更新信息 · 当前 1.4.3 (10)”显示 `## 1.4.3 — 2026-12-29｜发布工程与验证门禁`。
- 应用 Java/页面/资源代码与 v1.4.2 相同（仅 `build-apk.ps1` 默认版本、`strings/resources` 未变；`prepare_web_assets.py` 仅新增 `--src/--out` 参数，生成页面字节不变），因此 v1.4.2 的全部模拟器功能实测证据（录音保存/内置播放/字幕导出分享/时间轴等）继续适用；本轮未重复运行这些功能用例。

### D. 本轮未覆盖 / 已知限制

- 托管 CI（GitHub Actions 等）、Linux runner、Android Gradle/Lint/SAST 未接入；`tools/ci.ps1` 为 Windows PowerShell 5.1 本地/自托管脚本，E2E 需 Chrome 与约 37 MB 模型文件，`test_web_patch.py` 需上游 `D:\codes\tinyasr\web`（缺失时退化为仅检查已提交页面并输出提示）。
- 真机 30 项全部待验证（见上）。
- 可复现性未跨机器/跨工具版本验证；ECDSA/DSA 密钥与 mtime 无关的其它非确定性来源（若未来引入）需重新评估。
- 构建脚本仍非跨平台；`package_apk.py` 不校验输入 ZIP 是否按稳定顺序排列（当前 `aapt2` 输出顺序稳定）。

### E. 归档说明（v1.4.2）

- v1.4.2 原始交付 APK（`108ed6b4…`）在修复前的可复现性实验中被重建覆盖，且因当时打包非确定性无法重现，已无法恢复；`dist/old/TinyASR-Android-1.4.2.apk`（连同 `.idsig`）为**同一 1.4.2 源码**在修复 `package_apk.py` 后重建的可复现版本（`a33a99b6…`，846,254 字节），功能相同。v1.4.2 的文档哈希记录保留作为原始交付凭证；当前交付与后续请使用 v1.4.3。


## v1.4.2 验证摘要（历史｜2026-12-29｜录音库内置播放器、时间轴联动与体验打磨）

最终 APK：`846,254` 字节，SHA-256 `108ed6b414dc4af3488bc281489c11d631c5073267787e22ee20b632cfbdd58d`（versionCode 9，证书指纹同 1.1.x，可覆盖升级）。

设备验证主要在中间构建 `f4138485…`（842,158 字节，versionCode 9）上进行；随后补充了“当前句切换”诊断日志、播放器准备失败时释放 `MediaPlayer`、以及把结果区自动滚动改为持续跟随当前句（页面 89,092 字节）。最终构建 `108ed6b4…` 重新验证了安装/版本、底部按钮、内置播放器（含 `active row` 日志、跳句、暂停）、后台暂停、内置 1.4.2 更新日志与全部静态检查；中间构建已被最终 APK 覆盖。

### A. 自动化测试（无需 Gradle / 设备）

命令：`powershell -File tools\run-java-tests.ps1` → `JAVA_TESTS_OK`（**101 项断言** + `MANIFEST_CHECK_OK`；本轮无新增纯 Java 逻辑，断言数与 1.4.1 相同：重采样 9 / 续传 23 / 淘汰 8 / 录音命名 30 / 字幕格式化 31）。

主机 E2E：`python tools\e2e_web_test.py` → `E2E_OK`。在原有时间轴断言（英文 3 句 / 中文 2 句；时间标签、句子属于转写、点击第 2 句后跳到 1.28 s / 4.32 s 所在句并高亮、识别中行、录音时间轴 helper 3/2 条）之外，**新增 v1.4.2 自动滚动断言**：

| 语言 | 自动滚动测试（`#out` 缩到 120 px 高后点击最后一句的时间标签） | 结果 |
|---|---|---|
| 英文 | 当前句 3（`00:04`）；`scrollTop` 0 → **106**；当前句在 `#out` 内 top=49.17 / bottom=103.86 px（viewport 120） | 当前句完整可见，通过 |
| 中文 | 当前句 2（`00:04`）；`scrollTop` 0 → **48**；top=49.48 / bottom=104.17 px | 当前句完整可见，通过 |

（首次测试时中文因 2 句且此前已点过同一句，旧的“仅在 active 改变时滚动”逻辑未触发；已改为每次 `timeupdate` 都检查当前句是否在可见区，修复后两种语言均通过。）

### B. 静态检查（最终 APK）

| 验证项 | 结果 |
|---|---|
| 签名 / 对齐 | `apksigner verify`：v2=true、v3=true（v1=false 为预期）；`zipalign -c -p 4` 通过 |
| 版本 | `aapt2 dump badging`：`versionCode='9'`、`versionName='1.4.2'`、`targetSdkVersion=35` |
| 权限 | 与 1.4.1 相同（`INTERNET`、`ACCESS_NETWORK_STATE`、`RECORD_AUDIO`、`FOREGROUND_SERVICE`、`FOREGROUND_SERVICE_MICROPHONE`、`POST_NOTIFICATIONS`）；**未新增权限** |
| APK 内容 | 32 条目；模型文件扫描为空；包内页面 89,092 字节，含“also after resizes or manual scrolls”自动滚动标记，与仓库源文件 SHA-256 一致 |
| 包内文档 | `assets/licenses/CHANGELOG.md` 含 `## 1.4.2` 且“当前版本：1.4.2（versionCode 9）”；`PRIVACY.md`、`CHANGES.md` 含 v1.4.2 修订 |
| 布局/资源 | `activity_main.xml` 含 `btn_timeline`；`strings.xml` 含“时间轴”；安装后 uiautomator 层次中四个底部按钮文本完整 |

### C. 设备实测（Android 15 / API 35，ATD，`-no-audio`，WebView 124）

| 验证项 | 结果与证据 |
|---|---|
| 最终 APK 启动 / 版本 | `install -r` 成功；日志 `TinyASR Android version=1.4.2 (9)`、`准备就绪`；“功能与更新 → 版本更新信息”显示“当前 1.4.2 (9)”，正文首条 `## 1.4.2 — 2026-12-29｜录音库内置播放器与体验打磨` |
| 底部四个按钮 | uiautomator（最终 APK）：`[Button] 复制转写 @163,1838`、`[Button] 编辑 / 粘贴 @436,1838`、`[Button] 时间轴 @684,1838`、`[Button] 模型缓存 @934,1838`；文本完整、同一行；空结果点“时间轴”：日志 `[timeline] timeline menu; paragraphs=0, segments=0` |
| 录音库操作 | `Timeline_Test`（`rec-20261229-112631-en-22s.wav`，706,604 字节，真实时长 22,080 ms，注入 2 条测试 segments）操作列表：`播放 / 时间轴`、`分享录音（WAV）`、`分享转写文本（.txt）`、`导出字幕（SRT / VTT）`、`导出到“音乐/TinyASR”`、`重命名`、`删除` |
| 内置播放器打开 | 日志 `[rec] player opened; file=rec-20261229-112631-en-22s.wav, segments=2, durationMs=22080, via=MediaPlayer` → `player playing at 0 ms` → `player active row=0`；对话框：标题“播放 · Timeline_Test”，位置“00:00 / 00:22”，按钮“暂停”，提示“时间轴 · 共 2 句，点击句子从该处播放”，两行 `00:00 – 00:01  旧录音字幕测试。`、`00:01 – 00:03  Second cue & <test>.`，按钮“关闭” |
| 完整播放 | 开始 12:18:52 → `player completed` 12:19:14（约 22.3 s，与 22,080 ms 相符）；随后对话框显示 `00:22 / 00:22`、按钮变为“重新播放” |
| 句子跳转与高亮 | 点第 2 行：日志 `player active row=1`、`player seek row=1 at=1500 ms; playing=true`（0.7 s 后自动从第 1 句切到第 2 句）；约 0.9 s 后暂停：`player paused at 2358 ms`；对话框“00:02 / 00:22”、按钮“播放”；中间构建另验证续播：`player paused at 2572 ms` → 点播放 `player playing at 2573 ms` → `player paused at 3562 ms`、显示“00:03 / 00:22” |
| 切后台暂停 / 返回 | 播放中点 HOME：日志 `player paused at 734 ms`；回到应用后对话框仍在，显示“00:00 / 00:22”、按钮“播放”（未在后台继续播放） |
| 关闭释放 | 点“关闭”/返回：日志 `player closed: rec-20261229-112631-en-22s.wav`，回到主界面（“复制转写”可见）；`onDestroy` 也调用 `releasePlayer()` |
| 旧版无时间轴录音 | `rec-20261229-115411-en-26s`（841,772 字节，真实时长 26,304 ms，`segments=0`）：日志 `player opened; … segments=0, durationMs=26304, via=MediaPlayer`；完整播放至 `player completed`（约 26.3 s）；对话框显示“00:26 / 00:26”、“重新播放”、说明“该录音没有保存时间轴（旧版本录音，或录音时没有转写文本）。仍可播放、暂停与拖动进度；有转写后保存的新录音会在此显示逐句时间轴。” |
| 字幕分享（页面） | 用真实英文 TTS 再次分享导入转写（97 字，6.7× 实时），底部“时间轴”→ 对话框“转写时间轴 · 3 句”，5 项：复制带时间轴文本（全部片段）/ 导出 SRT（当前片段，3 句）/ 导出 VTT（当前片段，3 句）/ 分享 SRT 字幕文本（当前片段）/ 分享 VTT 字幕文本（当前片段）；点“分享 SRT”：日志 `[timeline] shared subtitle text: tinyasr-20261229-122129.srt (197 bytes, cues=3)`，系统 chooser 被拉起（`mLastPausedActivity: ChooserActivityLauncher`） |
| 字幕分享（录音库） | `Timeline_Test` → “导出字幕（SRT / VTT）”→ 对话框“字幕 · Timeline_Test”，5 项；点“分享 VTT”：日志 `[timeline] shared subtitle text: Timeline_Test.vtt (126 bytes, cues=2)`，系统 chooser 被拉起；ATD 无第三方文本应用，由系统自动交给 Bluetooth |
| 自动滚动（设备） | 说明：模拟器无窗口/截图全黑，自动滚动由 Chrome E2E 用 120 px 视口验证（见 A 节）；设备端验证了时间轴显示、回放、跳句与高亮日志 |

### D. 本轮未覆盖 / 已知限制（v1.4.2）

- 模拟器 `-no-audio` 没有实际声音输出：设备端验证的是 `MediaPlayer` 的真实时长、位置推进、跳句 seek、暂停/续播、完成与释放；**实际听感与真机音频路由（外放/蓝牙/耳机）未验证**。
- 内置播放器只播放应用保存的本地 16 kHz 单声道 PCM WAV；不支持后台/锁屏播放（切后台按设计自动暂停）；不提供倍速、循环或波形。
- 分享字幕是**纯文本**（`EXTRA_TEXT`，主题含文件名），不是 `.srt/.vtt` 文件附件；接收端的实际粘贴/使用方式取决于所选应用（ATD 上只能交给 Bluetooth，未验证第三方接收）。
- 录音库播放与字幕时间轴用注入的 `segments` 验证；真实语音文件的时间轴与字幕导出在 v1.4.1 已用 TTS 文件验证；**真机“真实麦克风录音→时间轴→保存→内置播放”整链路仍未在实体机验证**（模拟器麦克风静音）。
- 底部栏增加第 4 个按钮后，各按钮仍为单行完整文本（uiautomator 验证）；未在极小屏（<360 dp 宽）实机测试文字是否被压缩。
- Android 8–9 的导出回退路径、4,000 条 `segments` 上限、多片段仅导出当前片段字幕等限制与 v1.4.1 相同。


## v1.4.1 验证摘要（历史｜2026-12-29｜转写时间轴与字幕导出）

最终 APK：`838,062` 字节，SHA-256 `345ff09b71c5620cefe2b21af80f663fd6b7a94b737bc8d3fd5a0d5a5efccd98`（versionCode 8，证书指纹同 1.1.x，可覆盖升级）。

设备功能测试在中间构建 `fd199cc8…`（833,966 字节，versionCode 8，代码与页面与最终版相同，包内文档仍为 1.4.0）上进行；最终构建 `345ff09b…` 仅同步了包内 `CHANGELOG.md`/`CHANGES.md`/`PRIVACY.md`，重新安装后验证了版本号、空时间轴提示与内置 1.4.1 更新日志。中间构建已被最终 APK 覆盖，不单独保留。

### A. 自动化测试（无需 Gradle / 设备）

命令：`powershell -File tools\run-java-tests.ps1` → `JAVA_TESTS_OK`（**101 项断言** + `MANIFEST_CHECK_OK`）

| 套件 | 断言数 | 覆盖内容 |
|---|---:|---|
| `PcmResamplerTest` | 9 | 16 kHz 直通、48k/44.1k/32k 重采样长度、直流幅度、流式分块 == 整块、静音保持、无 NaN/Inf |
| `ResumePlannerTest` | 23 | 200/206/416/429/4xx 分支、ETag 缺失、长度不匹配、完整 `.part` 复用 |
| `QuotaPlannerTest` | 8 | 上限 0/未超限、LRU 顺序、必需组件与在途下载保护、够用即停、只剩必需组件不崩溃 |
| `RecordingNamingTest` | 30 | 文件命名、语种/显示名净化、时长格式化与解析、`rec-*.wav` 判定、大小格式化 |
| `SubtitleTest`（v1.4.1 新增） | **31** | `clock()`（0/59.999s/60s/61.5s/负值/1h02m03s）、`clockEnd()` 同秒结束标签进位、`srtTime()`（0/61.5s/1h02m03.004s/负值）、`vttTime()` 点号毫秒、Segment 结束 ≤ 开始抬升到 +300 ms、负起点归零、null 文本；`taggedText()` 起止标签/多行折叠/跳过空句/空列表；`toSrt()` 完整结构、编号从 1 连续（空句跳过）、多行保留且去空行、`& < >` 保持原样、空输入为空；`toVtt()` `WEBVTT` 头、点号时间、`&amp; &lt; &gt;` 转义、空输入/全空句为空 |
| `check_manifest.py` | 4 类校验 | 41 条与 `AllowedModels.FILES` 一一对应、size>0、sha256 64 位小写 hex、revision 一致 |

主机 E2E（v1.4.1 时间轴回归）：`python tools\e2e_web_test.py` → `E2E_OK`。原 UI 检查（重复标题隐藏、CSP、中文模型名、录音状态条、`charCount`、分享导入钩子、麦克风按钮 ≥48dp、两列布局）全部通过；新增 `timelineHook` 为 true。逐语种时间轴断言：

| 语言 | 转写 | 时间轴结果 | 点击第 2 句时间标签 | 识别中行 | 录音时间轴 helper |
|---|---|---|---|---|---|
| 英文（TTS 97 字） | 97 字，字数显示 97 | 3 句：`00:00 → 00:01` Hello!；`00:01 → 00:03` This is a test of offline speech recognition.；`00:04 → 00:07` The quick brown fox jumps over the lazy dog.；标题栏“片段 1 / 00:00 – 00:07 · 3 句” | 播放到 1.723 s，高亮当前句 data-s=1.28（第 2 句），当前词 1 个 | “识别中实时预览▍”，清空后消失 | 3 条 cue，均含 startMs/endMs/text |
| 中文（TTS 38 字） | 38 字，字数显示 38 | 2 句：`00:00 → 00:03` 你好，这是一个离线语音识别测试。；`00:04 → 00:09` 今天天气很好，我们一起来测试语音转文字功能。；标题栏“片段 1 / 00:00 – 00:09 · 2 句” | 播放到 4.768 s，高亮当前句 data-s=4.32（第 2 句），当前词 1 个 | 同上 | 2 条 cue |

补充断言：每句文字是纯文本转写的子串；`__tinyasrTimelineData().segmentCount == DOM 行数`、`paragraphs == 1`；时间标签符合 `mm:ss → mm:ss`；结果标题含“时间轴”；`#out` 不再显示空提示；点击后 `#player` 处于播放状态且高亮行与 `data-s` 对应；`openW/tail` 设置后出现 `.tl-live`、清空后消失；`__tinyasrGetPlainText()` 仍返回与 1.4.0 相同的纯文本。

### B. 静态检查（最终 APK）

| 验证项 | 结果 |
|---|---|
| 签名 / 对齐 | `apksigner verify`：v2=true、v3=true（v1=false 为预期）；`zipalign -c -p 4` 通过 |
| 版本 | `aapt2 dump badging`：`versionCode='8'`、`versionName='1.4.1'`、`targetSdkVersion=35` |
| 权限 | 与 1.4.0 相同（`INTERNET`、`ACCESS_NETWORK_STATE`、`RECORD_AUDIO`、`FOREGROUND_SERVICE`、`FOREGROUND_SERVICE_MICROPHONE`、`POST_NOTIFICATIONS`）；**未新增权限** |
| APK 内容 | 32 条目；模型文件扫描为空；`classes.dex` 含 `SubtitleFormatter`、`RecordingStore`、`RecordingProvider` |
| 包内文档 / 页面 | `assets/licenses/CHANGELOG.md` 含 `## 1.4.1` 且“当前版本：1.4.1（versionCode 8）”；`PRIVACY.md`/`CHANGES.md` 含 v1.4.1 修订；`assets/web/index.html` **88,605 字节**，含 `__tinyasrGetTimelineEncoded`/`__tinyasrRecordingTimelineEncoded`/`tlSegments`/`tl-live-wrap` 等，与仓库源文件 SHA-256 一致 |
| 设备清单 | 沿用 1.4.0 的 `RecordingProvider`（`com.tinyasr.mobile.files`，`exported=false`，`grantUriPermissions=true`）；本次未改动 Manifest |

### C. 设备实测（Android 15 / API 35，ATD，`-no-audio`，WebView 124）

为在静音模拟器上得到真实转写，本轮用主机 SAPI 合成的英文 TTS WAV（`Microsoft Zira Desktop.wav`，253,486 字节，与 E2E 同一段文本）通过 `ACTION_SEND` 分享导入（`file:///data/data/com.tinyasr.mobile/files/tl_en.wav`，测试前用 root 复制并 chown 为应用 uid；仅测试装置使用，不涉及产品代码改动）。系统 MediaStore URI 在 `am start` 未携带 ClipData 授权时被拒（`SecurityException`），属于 `am` 测试命令的限制；真实分享方会通过 ClipData 授权。日志显示共享文件被复制到应用私有缓存并交给页面，自动检测 English（72%）后转写完成（约 3.3× 实时）。

| 验证项 | 结果与证据 |
|---|---|
| 最终 APK 启动 / 版本 | `install -r` 成功；日志 `TinyASR Android version=1.4.1 (8)`、`准备就绪`；菜单含“转写时间轴（复制带时间 / 导出 SRT、VTT）”；空结果时点击：日志 `[timeline] timeline menu; paragraphs=0, segments=0`，提示“还没有可导出的转写时间轴…” |
| 最终 APK 内置更新日志 | “功能与更新 → 版本更新信息”标题“当前 1.4.1 (8)”，正文首条 `## 1.4.1 — 2026-12-29｜转写时间轴与字幕导出` |
| WebView 时间轴显示（真实英文转写） | 导入并转写后 UI dump 含：`时间轴 · 点击时间回放`、`00:00 – 00:07 · 3 句`、`从 00:00 播放`/`从 00:01 播放`/`从 00:04 播放`、`Hello!`、`This is a test of offline speech recognition.`、`The quick brown fox jumps over the lazy dog.`；转写前后状态日志：`正在解码 tl_en.wav…` → `检测到 English（72%）…` → `正在转写… 100%` → `完成（English）：本机速度约为实时的 3.3 倍…`；结果字数 97 |
| “转写时间轴”菜单 | 打开后日志 `[timeline] timeline menu; paragraphs=1, segments=3`；对话框标题“转写时间轴 · 3 句”，列表项：“复制带时间轴文本（全部片段）”“导出 SRT 字幕（当前片段，3 句）”“导出 VTT 字幕（当前片段，3 句）” |
| 导出 SRT | 日志 `[timeline] subtitle export ok: tinyasr-20261229-115131.srt (197 bytes, cues=3) -> 已导出字幕：下载/TinyASR/tinyasr-20261229-115131.srt`；`/sdcard/Download/TinyASR/tinyasr-20261229-115131.srt` 197 字节；内容：`1 / 00:00:00,160 --> 00:00:00,520 / Hello!`、`2 / 00:00:01,280 --> 00:00:03,880 / This is a test of offline speech recognition.`、`3 / 00:00:04,520 --> 00:00:07,200 / The quick brown fox jumps over the lazy dog.`（结构与时间戳正确） |
| 导出 VTT | 日志 `subtitle export ok: tinyasr-20261229-115158.vtt (199 bytes, cues=3)`；文件 199 字节；内容以 `WEBVTT` 开头，三条 cue 使用 `00:00:00.160 --> 00:00:00.520` 等点号毫秒时间，文字与 SRT 一致 |
| 复制带时间轴文本 | 日志 `[ui] copied 带时间轴文本 to clipboard (145 chars)` + `[timeline] copied timed text; paragraphs=1, segments=3`；打开“编辑 / 粘贴”点“粘贴”，编辑框由原 97 字变为 242 字（97+145），末尾三行内容为 `[00:00 - 00:01] Hello!`、`[00:01 - 00:03] This is a test of offline speech recognition.`、`[00:04 - 00:07] The quick brown fox jumps over the lazy dog.`（首行因光标在原文末尾与原文同一行，后两行以 `[` 开头；总长度一致，证明剪贴板内容完整） |
| 录音库字幕（注入测试 segments） | 向既有录音 `rec-20261229-112631-en-22s.json`（WAV 706,604 字节）注入 `segments`：`0–1200 ms 旧录音字幕测试。`、`1500–3200 ms Second cue & <test>.`（测试专用数据）。重启后录音列表显示 `rec-20261229-112631-en-22s · 0:22 · 690 KiB · en · 含转写/时间轴`；操作菜单 7 项（播放/分享 WAV/分享转写文本/导出字幕/导出到音乐/重命名/删除）；“导出字幕（SRT / VTT）”→ 对话框标题“字幕 · rec-…”，导出 SRT 日志 `subtitle export ok: rec-20261229-112631-en-22s.srt (112 bytes, cues=2)`；文件 112 字节，内容两条 cue，时间 `00:00:00,000 --> 00:00:01,200` 与 `00:00:01,500 --> 00:00:03,200`，SRT 中 `& < >` 保持原样，中文正确 |
| 录音重命名保留时间轴 | 重命名为 `Timeline_Test`：日志 `renamed recording … -> Timeline_Test`；`.json` 中 `name` 更新且 `segments` 原样保留；录音列表显示 `Timeline_Test · 0:22 · 690 KiB · en · 含转写/时间轴` |
| 新保存路径（静音自动保存） | 录音 26 秒静音，自动保存日志 `wav prep requested for 420864 samples (26 s, en)` → `wav prepared: 841772 bytes` → `recording saved: rec-20261229-115411-en-26s.wav (841772 bytes)`；同名 `.json` 90 字节（无 `transcript`、无 `segments`），列表显示该录音；说明新增的 `currentTimelineJsonOrNull()` 在无转写时返回 null，保存流程无异常 |
| 旧录音（无 segments） | 录音库对没有 `segments` 的条目只显示“含转写”（或普通信息），不显示“导出字幕”操作；与 1.4.0 数据兼容 |

### D. 本轮未覆盖 / 已知限制（v1.4.1）

- 模拟器麦克风为静音（采集峰值约 7），**实体机“真实语音录音 → 带时间轴转写 → 自动保存录音并在 `.json` 写入 segments”整链路未验证**：页面时间轴在设备上用真实 TTS 文件转写验证；“当前录音时间轴 helper”在 Chrome E2E 中通过注入 `recAudio` 验证；录音库字幕导出在设备上用注入的 `segments` 验证；三者组合的真实麦克风场景仍需真机确认。
- 模拟器 `-no-audio` 且 ATD 无媒体播放器：设备端未实际播放音频，时间标签点击回放/高亮/词级高亮由主机 Chrome E2E 验证；设备端验证了时间轴显示、对话框、导出内容与复制文本。
- 多片段时 SRT/VTT 仅导出当前片段（最后一段/最后一条录音）；“复制带时间轴文本”包含全部片段，各片段从 00:00 重新计时；“对已保存录音重新转写”与多轮转写历史仍不在范围（台账 N-07）。
- 每个录音的 `segments` 最多保存 4,000 条（超出部分不写入 `.json`；页面与本次导出不受此限制）。
- Android 8–9 的字幕导出回退路径（应用专属外部 `Download/TinyASR/`）与录音导出回退路径均未在设备验证（测试机 Android 15）。
- 字幕导出文件写入公共“下载/TinyASR/”；若同名文件已存在，MediaStore 会自动改名（`(1)` 等），应用不会覆盖旧字幕；应用删除录音不会删除已导出的字幕文件。


## v1.4.0 验证摘要（历史｜2026-12-29｜录音文件管理）

最终 APK：`825,774` 字节，SHA-256 `0f26bc36c45cf3d07df53c1487747fd9d8669b9ab8a2d6237e04ccfa3cbcced1`（versionCode 7，证书指纹同 1.1.x，可覆盖升级）。

设备功能验证先后在中间构建 `5d918267…`（825,842 字节，保存/库/重命名）、`f2c4dcc7…`（825,774 字节，修复设置对话框后：自动保存/裁剪/清理/转写分享）与最终构建 `0f26bc36…`（导出与内置更新日志）上进行；最终 APK 重新跑过静态检查、安装启动与导出验证。中间 APK 均已被最终 APK 覆盖，不单独保留。

### A. 自动化测试（无需 Gradle / 设备）

命令：`powershell -File tools\run-java-tests.ps1` → `JAVA_TESTS_OK`（70 项断言 + `MANIFEST_CHECK_OK`）

| 套件 | 断言数 | 覆盖内容 |
|---|---:|---|
| `PcmResamplerTest` | 9 | 16 kHz 直通、48k/44.1k/32k 重采样长度、直流幅度、流式分块 == 整块、静音保持、无 NaN/Inf |
| `ResumePlannerTest` | 23 | 200/206/416/429/4xx 分支、ETag 缺失、长度不匹配、完整 `.part` 复用 |
| `QuotaPlannerTest` | 8 | 上限 0/未超限、LRU 顺序、必需组件与在途下载保护、够用即停、只剩必需组件不崩溃 |
| `RecordingNamingTest` | **30**（v1.4.0 新增） | 文件名 `rec-yyyyMMdd-HHmmss[-lang]-<dur>s.wav`（有/无语种、非法字符去除、路径分隔符不进入文件名）、`sanitizeLang`（`zh-Hans` 保留、`zh.Hans`→`zhHans`）、`sanitizeDisplayName`（去 `/`、`\`、控制字符，中文保留）、时长 `m:ss`/`h:mm:ss`、超长时长、负数归零、从文件名解析秒数、`.wav`→`.json`、`rec-*.wav` 判定与 `.json` 排除、大小 `B/KiB/MiB` |
| `check_manifest.py` | 4 类校验 | 41 条与 `AllowedModels.FILES` 一一对应、size>0、sha256 为 64 位小写 hex、revision 与 `WebAssetServer.HF_REVISION` 一致 |

主机 E2E（v1.4.0 页面回归）：`python tools\e2e_web_test.py` → `E2E_OK`。页面 UI 检查 `h1Display=none`、`subDisplay=none`、`csp=true`、中文模型名、`recState/recTime/recLevel`、`charCount='0 字'`、`shareHook=true`、`micHeight=56`、`barColumns='409px 409px'`；英文 TTS 转写 97 字，中文 TTS 转写 38 字。E2E 使用最终 APK 内同一份 `assets/web`（解包对比与源文件一致）。

### B. 静态检查（最终 APK）

| 验证项 | 结果 |
|---|---|
| 签名 / 对齐 | `apksigner verify`：v2=true、v3=true（v1=false 为预期）；`zipalign -c -p 4` 通过 |
| 版本 | `aapt2 dump badging`：`versionCode='7'`、`versionName='1.4.0'`、`targetSdkVersion=35` |
| 权限 | 与 1.3.0 相同：`INTERNET`、`ACCESS_NETWORK_STATE`、`RECORD_AUDIO`、`FOREGROUND_SERVICE`、`FOREGROUND_SERVICE_MICROPHONE`、`POST_NOTIFICATIONS`；**未新增存储权限** |
| APK 内容 | 32 条目；模型文件（`.tzf/.gz/.onnx/.bin/.tpar`）扫描为空；`classes.dex` 含 `RecordingNaming`、`RecordingStore`、`RecordingProvider` |
| Manifest | `provider android:name=".RecordingProvider"`，`authorities="com.tinyasr.mobile.files"`，`exported=false`，`grantUriPermissions=true`（`aapt2 dump xmltree` 验证） |
| 包内文档 / 页面 | `assets/licenses/CHANGELOG.md` 含 `## 1.4.0` 且“当前版本：1.4.0（versionCode 7）”；`PRIVACY.md`/`CHANGES.md` 含 v1.4.0 修订；`assets/web/index.html` 77,984 字节，含 `__tinyasrRecordingMeta`/`__tinyasrStartWavPrep`/`__tinyasrWavStatus`/`__tinyasrWavChunk`/`__tinyasrClearWav`/`onRecordingStopped`；与源文件 SHA-256 一致 |

### C. 设备实测（Android 15 / API 35，ATD，`-no-audio`，WebView 124）

| 验证项 | 结果与证据 |
|---|---|
| 启动 / 版本 | 中间构建与最终构建均安装成功（覆盖安装）；日志 `TinyASR Android version=1.4.0 (7)`、`准备就绪`；最终构建应用内“功能与更新 → 版本更新信息”标题为“当前 1.4.0 (7)”，正文首条为 `## 1.4.0 — 2026-12-29｜录音文件管理` |
| 默认不自动保存 | 录音 2 s 后停止：日志 `[rec] recording finished; auto-save is off`，`files/recordings/` 无文件 |
| 保存为 WAV | 空录音库点“保存本次录音”：`wav prep requested for 34560 samples (2 s, en)` → `wav prepared: 69164 bytes` → `recording saved: rec-20261229-111519-en-2s.wav (69164 bytes)`；`wave` 模块验证：单声道、16 kHz、16-bit、34,560 帧、2.16 s、峰值 7（静音预期）；`.json` 88 字节：`name/lang/durationSec/savedAt`（无转写时不写 transcript） |
| 录音库列表 / 动作 | `录音文件（1）`，条目 `rec-20261229-111519-en-2s` / `0:02 · 68 KiB · en`；点击后 7 个动作齐全：播放、分享录音（WAV）、分享转写文本（.txt）、导出到“音乐/TinyASR”、重命名、删除、返回 |
| 重命名 | 输入 `Meeting_Test_1`：日志 `renamed recording rec-20261229-111519-en-2s.wav -> Meeting_Test_1`；`.json` 的 `name` 更新，磁盘 WAV 文件名保持原始 `rec-*.wav`（设计如此），库显示新名称 |
| 导出（API 29+ MediaStore） | 中间构建：`/sdcard/Music/TinyASR/Meeting_Test_1.wav`，69,164 字节；最终构建：`/sdcard/Music/TinyASR/rec-20261229-112631-en-22s.wav`，706,604 字节，设备端 SHA-256 与源 WAV 一致（`abefbda4…f847`） |
| 分享 WAV | 系统分享面板显示“Sharing 1 file / rec-20261229-111519-en-2s.wav / TinyASR 语音转写 / Bluetooth”；日志 `[rec] share recording … transcript=false`。中间构建的分享意图无 `ClipData`（Chooser 预览告警）；最终代码已补 `ClipData`（.txt 分享的 Chooser 日志显示 `clip={text/uri-list hasLabel(26)}`） |
| 分享转写文本（.txt） | 静音无法产生真实转写，故测试时向 `.json` 注入合成 `transcript`（仅测试数据）：库条目显示 `· 含转写`；日志 `share recording … transcript=true`；生成 `<wav>.txt` 33 字节，内容 `Synthetic transcript for UI test.`；Chooser 日志 `START … act=android.intent.action.SEND typ=text/plain … clip={text/uri-list hasLabel(26)}`，ATD 上仅 Bluetooth 可接收，系统自动启动 Bluetooth 分享 |
| 删除 | 动作 → 确认框“删除录音？”→ 删除：日志 `deleted recording rec-20261229-112328-en-1s.wav (44676 bytes freed)`（44,588 WAV + 88 JSON），目录清空；修复前曾记录 `(0 bytes freed)` |
| 设置对话框（修复后） | “菜单 → 录制与后台设置 → 录音文件设置”显示四个可点选项：自动保存：关/开、保留条数：100 条、立即保存本次录音、打开录音文件列表；点“自动保存”后日志 `auto-save recording = true` 且对话框重开显示“开”；“保留条数”单选项 10/50/100/300/不限制，选“保留 10 条”日志 `recording keep count = 10` 并自动回到设置显示“保留条数：10 条” |
| 自动保存 | 开启后录音并停止：日志 `recording finished; auto-save is on -> saving` → `wav prep requested for 22272 samples (1 s, en)` → `wav prepared: 44588 bytes` → `recording saved: rec-20261229-112328-en-1s.wav (44588 bytes)`；目录出现 WAV+JSON，库自动打开并显示 1 条 |
| 重启持久化 | `am force-stop` 后重新启动 →“录音文件（1）”仍列出已保存录音；删除/列表数据来自 `files/recordings/` |
| 保留条数裁剪 | 保留条数设为 10；另放置 10 条旧录音（测试用 4 字节 WAV + 58 字节 JSON，文件名 `rec-20261101-00000N-en-1s` 且 mtime 为 2026-11-01）后自动保存一段 22 s 录音（706,604 字节）：日志 `deleted recording rec-20261101-000000-en-1s.wav (62 bytes freed)`、`pruned 1 old recording(s); keeping newest 10`、`recording library opened; files=10, totalBytes=706640`（706,604 + 9×4）；库显示“录音文件（10）”最新一条在最前 |
| 清理全部 | “清理 → 删除全部录音”：日志逐条 `deleted recording … (62 bytes freed)`，随后 `recording library opened; files=0, totalBytes=0`；目录为空；再次进入为空库提示 |
| 合成转写保存字段 | 注入仅用于验证 `.json` 的 transcript 读取、“含转写”标记与 `.txt` 分享；真实转写文本随录音保存的链路未在设备上验证（模拟器麦克风为静音） |

> 说明：`-no-audio` 模拟器采集到的是静音，设备侧验证的是录音状态机、WAV 编码/分片传输/字节校验、文件与元数据读写、列表/设置/分享/导出/删除/清理；真实语音转写由主机 Chrome E2E 覆盖。ATD 无媒体播放器，“播放”动作未做实际播放验证（失败时会提示改用导出/其他应用打开）。

### D. 本轮发现并修复的问题

1. **“录音文件设置”选项不可见**：`AlertDialog.Builder` 同时调用 `setMessage` 与 `setItems`，Android 只显示 message，四项设置（自动保存/保留条数/立即保存/打开列表）不在界面上。已改为自定义垂直按钮列表（`setView`），设备复测四个按钮均可点、状态实时刷新。
2. **删除日志显示 `0 bytes freed`**：原先在删除后才读 `File.length()`；改为删除前统计 WAV + JSON + `.txt` 字节数，复测为 44,676。
3. **分享预览缺少 `ClipData`**：系统分享面板提示无法读取预览；已加 `ClipData.newRawUri(displayName, uri)` 与 `FLAG_GRANT_READ_URI_PERMISSION`。
4. **Android 8–9 导出无权限**：`minSdk 26` 下公共音乐目录需要存储权限而本应用不申请；android 10+ 的 MediaStore 路径不变，8–9 先尝试公共目录，失败则回退到应用专属外部 `Android/data/com.tinyasr.mobile/files/Music/TinyASR/`（此回退路径未在设备验证）。
5. 未使用的 `res/xml/file_paths.xml`（为 AndroidX FileProvider 准备，后改为自实现 Provider）已删除。

### E. 尚未覆盖 / 已知限制（v1.4.0）

- 未在实体手机验证真实语音的“转写→自动保存（含 transcript）→录音库”全链路；模拟器为静音采集，真实识别由主机 E2E 覆盖。
- “播放”动作未在设备验证（ATD 无媒体播放器）；“分享转写文本（.txt）”在 ATD 上只能交给 Bluetooth，未验证第三方接收应用实际读取内容。
- Android 8–9 导出回退路径未在设备验证（测试机为 Android 15）。
- 重命名只改 `.json` 显示名，不改磁盘文件名；录音库按显示名展示。
- 删除录音只删应用私有副本；此前已导出到公共“音乐/TinyASR”的副本需用户自行删除（设计如此，隐私政策已说明）。
- 转写历史与导出为 `.srt/.txt` 批量文件仍不在本版本范围；随录音只保存当前页面的转写文本（最多 200,000 字符）。


## v1.3.0 验证摘要（历史｜2026-12-29｜下载可控性、首启引导、自动化测试）

最终 APK：`809,390` 字节，SHA-256 `2acb41e8431d56648c64891de36c71c5b32c051fc073245d4fe95f3de3b7156e`（versionCode 6，证书指纹同 1.1.x，可覆盖升级）。

### A. 自动化测试（无需 Gradle / 设备）

命令：`powershell -File tools/run-java-tests.ps1` → `JAVA_TESTS_OK`

| 套件 | 断言数 | 覆盖内容 |
|---|---:|---|
| `PcmResamplerTest` | 9 | 16 kHz 直通（长度+数值）、48 kHz 静音保持、48k/44.1k 1 s→16000 样本、直流幅度保持、流式分块 == 整块（max diff 0.0）、32 kHz 噪声输入无 NaN/Inf 且在 [-1,1] |
| `ResumePlannerTest` | 23 | 200→DOWNLOAD_FULL、206+ETag→RESUME@offset、206 无 ETag→DISCARD_AND_RESTART、416→DISCARD、206 剩余长度不符→DISCARD、200 长度不符→NEXT_SOURCE、429/408/500/502/503/504→RETRY_LATER、401/403/404/410→NEXT_SOURCE、完整 `.part`→VERIFY_EXISTING |
| `QuotaPlannerTest` | 8 | 上限 0 不限、未超限不淘汰、LRU 先淘汰最旧、必需组件不淘汰、刚写入文件不淘汰、在途下载不淘汰、够用即停（90→60≤65 只删 1 个）、只剩必需组件时不崩溃 |
| `check_manifest.py` | 4 类校验 | 41 条与 `AllowedModels.FILES` 一一对应、size>0、sha256 为 64 位小写 hex、`revision` 与 `WebAssetServer.HF_REVISION` 一致（`MANIFEST_CHECK_OK`） |

### B. 设备实测（Android 15 / API 35，ATD，`-no-audio`）

| 验证项 | 结果 |
|---|---|
| 静态 | `versionCode=6`/`versionName=1.3.0`；32 条目、**无模型文件**；v2+v3 签名通过、`zipalign -c` 通过；dex 含 `PcmResampler`/`ResumePlanner`/`QuotaPlanner`/`AppSettings`/`BackgroundRecordingService` |
| 首启引导 | 全新安装（先 `pm uninstall`）启动：日志 `[ui] showing first-run onboarding`，弹窗含“三步即可开始…”与“查看功能清单/知道了”；点击后 `onboarding dismissed`，再次启动不再出现 |
| 下载管理 UI | 底部“模型缓存”打开“下载与缓存”：显示已缓存条目（含大小）、`已用 6.23 MiB / 上限 300 MiB · 仅 Wi‑Fi 下载：关`、按钮 `仅 Wi‑Fi：关` / `限额 300 MiB` / `清除全部` |
| 仅 Wi‑Fi 开关 | 点击后 `[ui] wifi-only downloads = true`，按钮与摘要同步为“开”；重启后 `[app] … wifiOnly=true` 保持 |
| 缓存上限 | 选择后日志 `[ui] cache quota set to 150 MiB`，按钮变“限额 150 MiB”，摘要 `已用 … / 上限 150 MiB` |
| 按项删除 | 点击条目 → 确认“删除” → `[model] deleted cached file tinypar.tpar.gz (714890 bytes)` + `[ui] deleted cached file …, freed=714890`；列表移除、摘要 6.23 → 5.55 MiB |
| 下载 + 校验 | 删除语言包后 `[model] downloading en-ru-uk.tzf.gz … (33400935 bytes, sha256 5215d4e6c90b…)` → 25/50/75/100% → `model cached and verified`；缓存 38.08 MiB，随后进入“正在聆听…” |
| 限流重试 | 镜像返回 429 时 `transient HTTP 429 … retrying in 1500 ms`，随后切换下一官方源；全部失败时给出可读错误（不再静默） |
| 设置持久化回归 | 重启后 `[app] background recording policy = stop, wifiOnly=true, cacheQuotaMb=150`；页面 `准备就绪` |

**说明**：模拟器无法可靠限速（`adb emu network speed gsm` 对本地 slirp 通道无效，33 MiB 仍在数秒内下完），因此“取消/续传”的**状态机分支**改由 `ResumePlannerTest` 23 项断言覆盖；设备侧验证了真实下载、进度、SHA-256 校验、429 退避与缓存/设置持久化。配额淘汰的**选择策略**同理由 `QuotaPlannerTest` 覆盖，设备侧验证了上限设置与摘要显示。

### C. 已知限制（本版）

- 取消/续传未在设备上做“中途取消→立即续传”的端到端演示（模拟器不可限速）；逻辑已由单测锁定，建议真机再验一次真实断网续传。
- 仅 Wi‑Fi 判定基于 `TRANSPORT_WIFI/ETHERNET`，不区分计费热点。
- 首启引导为单页说明，尚未拆成分步向导。
- 下载进度目前为应用内弹窗，未提供系统通知栏进度（后续可接前台服务通知）。



## v1.2.1 验证摘要（2026-12-29｜后台录音策略与功能信息）

构建：`build-apk.ps1 -VersionName 1.2.1 -VersionCode 5`（外部密钥库，证书指纹同 1.1.x）。
最终 APK：`797,102` 字节，SHA-256 `abaec56be34b6ae08d49b17b9a6242b5e669e073fb8f3c65637fca3bcb4b6965`。

### A. 后台录音行为分析结论（实现依据）

| 场景 | v1.2.0 及以前 | v1.2.1（默认“停止录音”） | v1.2.1（“继续录音”） |
|---|---|---|---|
| 按 Home / 切到其他应用 | 停止采集并释放麦克风 | 同左，并提示“录音已在后台停止，点开始录音可继续追加” | 继续录音与转写，状态栏常驻通知（可停止） |
| 锁屏 | 同 Home（`onPause`/`onStop`） | 同左 | 继续（前台服务保活；系统仍可能因省电策略限制） |
| 已转写文字 | 保留 | 保留（可继续追加） | 实时继续增长 |
| 来电/闹钟/其他应用播放 | 音频焦点丢失 → 停止 | 同左 | 同左（前台服务不阻止焦点策略） |
| 耳机拔出 | `ACTION_AUDIO_BECOMING_NOISY` → 停止 | 同左 | 同左 |
| 通知 | 无 | 无 | `FOREGROUND_SERVICE` 常驻通知，含“停止录音” |

关键实现点：Android 9+ 起后台应用访问麦克风受限、Android 14+ 要求前台服务声明 `microphone` 类型并提供 `FOREGROUND_SERVICE_MICROPHONE` 权限，因此“继续录音”必须依赖前台服务；`WebView` 在继续模式下不再 `onPause()`，保证 JS 侧继续接收原生音频块。

### B. 模拟器实测（Android 15 / API 35，ATD，`-no-audio`）

| 验证项 | 结果 |
|---|---|
| 静态 | `versionName=1.2.1`/`versionCode=5`；权限新增 `FOREGROUND_SERVICE`、`FOREGROUND_SERVICE_MICROPHONE`、`POST_NOTIFICATIONS`；`<service android:foregroundServiceType=0x80(microphone)>`；APK 32 条目、无模型文件；v2+v3 签名通过 |
| 菜单 | 顶部按钮由“诊断”变为“菜单”，标题 `菜单 · 1.2.1 (5)`，条目：功能与更新 / 诊断日志 / 录音设置 / 模型缓存 / 开源许可与声明 / 隐私政策 |
| 功能与更新 | 标题 `功能与更新 · 1.2.1 (5)`，含“版本更新信息（CHANGELOG）”“功能清单”“后台录音说明” |
| 功能清单 | 以 `当前版本 1.2.1 (5) 提供：` 开头，含语音转写/结果使用/体验与隐私/模型与诊断四组；底部“查看版本更新信息”可跳转 |
| 后台录音说明 | 中文说明两种策略、自动停止条件、前台服务原因，并显示 `当前设置：停止录音（默认）` |
| 版本更新信息 | 标题 `版本更新信息 · 当前 1.2.1 (5)`；正文含 `1.2.1 — 2026-12-29｜后台录音策略与功能信息`、`后台录音策略`、`菜单` 等条目 |
| 录音设置持久化 | 选择“继续录音”后日志 `[app] background recording policy set to continue`；重启应用读回 `background recording policy = continue`；改回后 `… set to stop` |
| 继续模式（实测） | 录音中按 Home：`[bg] onPause: keeping recording in background via foreground service` → `[bg] background recording foreground service started`；后台期间采样持续（`native mic streaming` chunks 50→550，约 8.8 s）；`dumpsys notification` 显示 `FOREGROUND_SERVICE`、`ONLY_ALERT_ONCE`、`actions=1`、channel `tinyasr_recording`；返回前台 `[bg] onResume: policy=continue, recordingActive=true, serviceRunning=true`，录音未中断（累计 22.05 s 后手动停止） |
| 停止模式（实测） | 改回默认后录音中按 Home：`[bg] onPause: stopping recording because background policy is stop` → `stopping active recording: 应用进入后台，已停止录音。` → `AudioRecord stopped; totalSamples=28416 (1.78 s)`；此后无新的 streaming 日志；通知记录已移除（仅保留通知渠道定义） |
| 手动停止 | 停止录音时前台服务一并销毁（`service destroyed` 出现在下一轮清理日志中），麦克风立即释放 |

### C. 回归

模型缓存命中与 `准备就绪`、复制/粘贴、`编辑 / 粘贴`、模型缓存弹窗、深色模式、分享导入等 v1.2.0 能力未受影响（同一套页面与原生壳，仅新增菜单与策略分支）。

### D. 已知限制

- “继续录音”依赖系统允许后台麦克风与前台服务；鸿蒙/卓易通等定制系统可能限制，失败会写诊断日志（`cannot start foreground service` / `cannot request background recording service`）并提示，可切回默认模式。
- 模拟器 `-no-audio` 无真实音频，后台“继续录音”验证的是采集与投递链路持续运行，而非识别质量。
- 未接入在线检查更新；“功能与更新”内容为随包内置文档（`CHANGELOG.md` + 内置功能清单）。



## v1.2.0 验证摘要（2026-12-29）

构建：`build-apk.ps1 -VersionName 1.2.0 -VersionCode 4`（外部密钥库，证书指纹与 1.1.x 相同）。
最终 APK：`793,006` 字节，SHA-256 `abaec56be34b6ae08d49b17b9a6242b5e669e073fb8f3c65637fca3bcb4b6965`。

| 验证项 | 结果 |
|---|---|
| 静态检查 | `versionName=1.2.0`/`versionCode=4`、minSdk 26、targetSdk 35、权限仍为 INTERNET/ACCESS_NETWORK_STATE/RECORD_AUDIO；32 条目、**无模型文件**；v2+v3 签名通过；`assets/model-manifest.json` 与 6 份许可/隐私/更新日志均在包内 |
| 清单 | 新增 `ACTION_SEND`（`audio/*`、`video/*`）过滤器；`configChanges` 移除 `uiMode` 以便深色切换重建界面 |
| 主机 E2E（APK 内页面） | `ui-checks`：`recState=True`、`recLevel=True`、`charCount='0 字'`、`shareHook=True`、`micHeight=56`、`barColumns='409px 409px'`、`csp=True`、`option0='英语 / 俄语 / 乌克兰语'`；英文转写 97 字、字数显示 `97 字`；中文转写 38 字、字数显示 `38 字`；`E2E_OK` |
| CSP 生效启动 | Chrome 未绕过 CSP 加载 APK 内页面 → `准备就绪`，DOM 含 `recState`、`charCount` |
| 分享导入（模拟器实测） | 系统分享面板选择本应用 → 日志 `ACTION_SEND received: candidates=[content://media/...]` → `shared file copied: share_test_en.wav (161006 bytes)` → `handed shared file to page` → `正在解码…` → `检测到 English（73%）…` → `完成（English）：7.2× 实时` |
| 分享转写内容 | 编辑弹窗读出：`Sharing a file into tiny ASR should start transcription automatically.`（70 字符，与 TTS 原文一致） |
| 深色模式 | `adb shell cmd uimode night yes` → Activity 重建（`MainActivity.onDestroy` → 新进程启动）→ 关于页显示 `当前状态：麦克风权限已授权；主题深色；缓存 38.08 MiB。` |
| 音频焦点 | 录音时日志 `[mic] audio focus requested: granted`；切后台日志 `stopping active recording: 应用进入后台…` + `AudioRecord stopped; totalSamples=26624 (1.66 s)` |
| 麦克风权限引导 | 撤销权限后点录音 → 系统权限框 → 选择拒绝 → 自定义弹窗“需要麦克风权限”，正文说明“系统已不再弹出权限窗口…”；日志 `mic guidance shown; canAskAgain=false`；页面第二次重试被抑制：`suppressed duplicate mic request while permission guidance is showing`（修复了 v1.2.0 开发中“两个权限框叠加”的问题） |
| 权限恢复后回归 | `pm grant` 后重启应用：基础组件缓存命中、`准备就绪`；录音/背景停录/复制粘贴全部正常 |
| 模型缓存弹窗 | 显示 4 个文件、合计 38.08 MiB |
| 复制/粘贴回归 | 输入 `v120` → 复制全部 → 清空 → 粘贴恢复 `v120`（日志 `copied 文本 to clipboard (4 chars)` / `pasted clipboard into editor (4 chars)`） |
| 应用内版本更新信息 | 最终包实测：标题 `版本更新信息 · 当前 1.2.0 (4)`；正文含 `1.2.0 — 2026-12-29｜体验优化`、`1.1.1`、`1.1.0`、`1.0.0`，并含“分享”“深色模式”条目 |

已知限制（v1.2.0 仍未覆盖）：实体鸿蒙/卓易通真机未测；模拟器无 DocumentsUI 与音频输入，真实麦克风语音与系统文件选择器交互未在模拟器验证；下载仍无断点续传/仅 Wi‑Fi/通知（v1.3 计划）；版本更新信息为离线内置日志，无在线检查更新。

测试日期：2026-12-29（Asia/Shanghai）
最终 APK：`dist/TinyASR-Android-1.2.0.apk`
大小：793,006 字节（0.76 MiB）
SHA-256：`abaec56be34b6ae08d49b17b9a6242b5e669e073fb8f3c65637fca3bcb4b6965`
versionName：1.2.0 / versionCode 4
签名证书 SHA-256：`b2f7280033e7a71af466f9129d1d3188e5d1d2434ffaf0508fcaec12994f65c7`（与 v1.1.0 相同，可覆盖安装）

> 本版为 `OPTIMIZATION-PLAN.md` 中 **v1.2.0 安全与合规热修** 的实现记录。v1.1.0 的模拟器实测（WebView `-no-audio` 复现 `NotReadableError: Could not start audio source` 后原生回退成功等）仍是本版行为的基础；本文件记录 v1.2.0 变更后的回归证据。

## 1. 构建环境

| 项目 | 版本 / 路径 |
|---|---|
| JDK | Microsoft OpenJDK 21.0.12（`javac --release 11`） |
| Android SDK | `D:\tools\android-sdk`（cmdline-tools 12.0；`platforms;android-35`、`build-tools;35.0.0`） |
| 模拟器 | emulator 37.3.10；`system-images;android-35;aosp_atd;x86_64`（Android 15 / API 35，WebView 124.0.6367.219），`-no-audio -no-window -gpu swiftshader_indirect` |
| 浏览器（E2E） | Google Chrome + Playwright；另用 Chrome `--headless=new --dump-dom` 在 CSP 生效下验证启动 |
| 签名 | 外部密钥库（`TINYASR_KS_PATH` 环境变量指向仓库外路径；口令仅经环境变量传入，不在仓库/文档中） |

## 2. 静态检查（v1.2.0 交付时的 APK；最新数据见 §v1.3.0）

```
package: name='com.tinyasr.mobile' versionCode='4' versionName='1.2.0'
minSdkVersion:'26'
targetSdkVersion:'35'
uses-permission: INTERNET, ACCESS_NETWORK_STATE, RECORD_AUDIO
application-label:'TinyASR 语音转写'
Verifies — APK Signature Scheme v2: true, v3: true
Signer #1 certificate SHA-256: b2f7280033e7a71af466f9129d1d3188e5d1d2434ffaf0508fcaec12994f65c7
```

- APK 条目：**32 个**（含 `META-INF` 签名文件），大小 780,718 字节。
- **模型类文件（`.tzf/.gz/.onnx/.bin/.tpar`）：0 个**。
- `assets/model-manifest.json` 存在：5,314 字节，revision `fd84d0d9d53869464859e521b7e783ddae89f056`，41 个文件条目。
- `assets/licenses/`：`tinyasr-LICENSE.txt`、`tinyasr-README.md`、`THIRD_PARTY_NOTICES.md`、`CHANGES.md`、`PRIVACY.md`、`CHANGELOG.md` 共 6 个。
- `assets/web/`：`index.html`（68,000 字节）、`tinyasr.wasm`（885,977）、`tinyasr-relaxed.wasm`（881,201）；与项目资产逐字节一致（解包对比通过）。
- 仓库无 `keystore/`、无 `samples/*.wav`；旧口令字符串已从仓库脚本/文档中移除（`.gitignore` 排除 `keystore/`、`*.jks`、`samples/` 等）。
- 页面内联脚本全部通过 `node --check`；包含 CSP meta、`__tinyasrNativeStopRecording`、`setRecordingActive`、38 个中文模型名映射。
- `aapt2` 清单验证：`allowBackup=false`、`usesCleartextTraffic=false`、仅 launcher Activity 导出、无 `debuggable=true`。

## 3. 主机端验证（v1.2.0 交付时的 APK 解包资产）

### 3.1 CSP 生效下的页面启动（Chrome headless --dump-dom）

用本地 HTTP 服务提供最终 APK 的 `assets/web` 与模型目录，Chrome 在**不绕过 CSP**的情况下加载页面并等待 25 秒虚拟时间：

```
status=准备就绪。模型不随应用打包；点击录音或选择语言后会自动检测并按需下载（约 30–38 MB）。
csp_active_ready=True
model option[0]=英语 / 俄语 / 乌克兰语
```

→ CSP 未阻止页面自身的内联脚本、Blob Worker、WASM（`wasm-unsafe-eval`）与模型获取。

### 3.2 Playwright E2E（从最终 APK 解出的同一套页面）

> 说明：页面自带无 `'unsafe-eval'` 的 CSP，而 Playwright 的 `wait_for_function/evaluate` 需要页面 eval；因此测试浏览器上下文使用 `bypass_csp=True`，CSP 本身是否可用由 3.1 的独立检查证明。

```
boot: 准备就绪。模型不随应用打包；点击录音或选择语言后会自动检测并按需下载（约 30–38 MB）。
ui-checks: {'h1Display': 'none', 'subDisplay': 'none', 'csp': True,
            'option0': '英语 / 俄语 / 乌克兰语', 'optionZh': '中文（简体 / 繁体）'}
[English] status: 完成（English）：本机速度约为实时的 6.3 倍。点击文字可从该处播放录音。
[English] transcript (97 chars): Hello! This is a test of offline speech recognition. The quick brown fox jumps over the lazy dog.
[English] encoded-length: 131
[Chinese] status: 完成（中文 (简体)）：本机速度约为实时的 6.3 倍。点击文字可从该处播放录音。
[Chinese] transcript (38 chars): 你好，这是一个离线语音识别测试。今天天气很好，我们一起来测试语音转文字功能。
[Chinese] encoded-length: 342
E2E_OK
```

- 测试音频：`tools/e2e_web_test.py` 运行时由本机 Windows SAPI 合成到系统临时目录（不入库、不随 APK/源码分发）；也可用 `--en-wav/--zh-wav` 指定自有录音。
- 同时验证：网页内重复的 h1/sub 被隐藏、下拉选项为中文、CSP meta 存在、helper 文本读取正常。

## 4. 模拟器实测（v1.2.0 交付时，Android 15 / API 35，WebView 124）

### 4.1 覆盖安装与旧缓存完整校验

从 v1.1.0 覆盖安装 v1.2.0（证书指纹相同，安装成功）。启动日志：

```
[model] model manifest loaded: 41 files, HF revision fd84d0d9d53869464859e521b7e783ddae89f056
[app] TinyASR Android version=1.2.0 (4), package=com.tinyasr.mobile
[model] cached file verified by SHA-256: tinylid.bin.gz
[model] cache hit: tinylid.bin.gz (3877996 bytes)
[model] cached file verified by SHA-256: silero_vad.onnx.gz
[model] cache hit: silero_vad.onnx.gz (1936861 bytes)
[model] cached file verified by SHA-256: tinypar.tpar.gz
[model] cache hit: tinypar.tpar.gz (714826 bytes)
[page-status] 准备就绪。模型不随应用打包；点击录音或选择语言后会自动检测并按需下载（约 30–38 MB）。
```

→ v1.1.0 留下的缓存文件没有 `.verified` 标记，v1.2.0 首次访问时按 manifest 计算 SHA-256 并补写标记；不匹配则删除重下。测试过程中发现并修复了 manifest JSON 嵌套解析错误（最初读成 0/41 条，页面报 `silero_vad.onnx: 404`；修复后 41/41，重新构建并复测通过），校验失败时应用不会下载未校验模型。

### 4.2 后台/锁屏停止录音

在模拟器 `-no-audio` 下再次触发完整回退链路（`WebView raw 失败 → 默认参数失败 → 原生 AudioRecord`）：

```
[perm] RECORD_AUDIO already granted -> grant WebView audio request
[mic] WebView openMic(true) failed: NotReadableError: Could not start audio source
[mic] WebView openMic(false) failed: NotReadableError: Could not start audio source
[mic] native AudioRecord started: source=MIC(1) rate=16000 bufferBytes=6400 readSamples=1600
[ui] recordingActive=true
[page-status] 正在聆听…（English，正在检测语言）
[mic] native mic first chunk delivered: 256 samples (capture rate 16000)
[mic] native mic streaming: chunks=100, deliveredSeconds=1.6, running=true
```

按 Home 切后台（onPause/onStop）：

```
[ui] stopping active recording: 应用进入后台，已停止录音。
[mic] native AudioRecord stopped; totalSamples=27648 (1.73 s)
[mic] foreground-loss stopNativeMic -> OK stopped samples=27648
[ui] recordingActive=false
[page-status] 应用进入后台，已停止录音。
```

之后等待 2 秒，`native mic streaming` 日志计数不再增加（2 → 2）；返回应用后页面复位，可重新开始录音。

### 4.3 清缓存与固定 revision + SHA-256 重新下载

通过“模型缓存 → 清除全部 → 确定清除”清除后（日志）：

```
[ui] model cache dialog: files=4, totalBytes=39930618
[model] cache cleared; freedBytes=39930874
[ui] model cache cleared; freedBytes=39930874
```

（释放字节含 `.verified` 标记；`.part` 亦被清理。测试中模拟器网络栈一度断开导致 `Active default network: none`，重启模拟器并执行 `adb emu network speed full` + 重连 Wi-Fi 后恢复，属于 AVD 环境问题，不是应用逻辑。）

强制停止并重启应用（缓存为空）后，日志显示按固定 revision 从 hf-mirror 下载并逐个校验：

```
[model] model manifest loaded: 41 files, HF revision fd84d0d9d53869464859e521b7e783ddae89f056
[model] downloading tinypar.tpar.gz from hf-mirror.com (714826 bytes, sha256 cc84c450dd4e…)
[model] downloading tinylid.bin.gz from hf-mirror.com (3877996 bytes, sha256 40237963d601…)
[model] downloading silero_vad.onnx.gz from hf-mirror.com (1936861 bytes, sha256 4f4fd094f7d0…)
[model] download progress: tinypar.tpar.gz 25% / 50% / 75% / 100% …
[model] model cached and verified: tinypar.tpar.gz (714826 bytes, sha256 cc84c450dd4e…)
[model] model cached and verified: silero_vad.onnx.gz (1936861 bytes, sha256 4f4fd094f7d0…)
[model] model cached and verified: tinylid.bin.gz (3877996 bytes, sha256 40237963d601…)
[page-status] 准备就绪。…
```

点击“开始录音”后按需下载英文包并校验：

```
[page-status] 正在下载模型…
[model] downloading en-ru-uk.tzf.gz from hf-mirror.com (33400935 bytes, sha256 5215d4e6c90b…)
[model] download progress: en-ru-uk.tzf.gz 25% (8357295/33400935) … 100% (33400935/33400935)
[model] model cached and verified: en-ru-uk.tzf.gz (33400935 bytes, sha256 5215d4e6c90b…)
[mic] native AudioRecord started: source=MIC(1) rate=16000 …
[page-status] 正在聆听…（English，正在检测语言）
```

→ 清空缓存后重新下载全链路使用固定 HF revision + SHA-256 校验（OPUS 等旧源已移除；不再使用 GitHub raw）。

### 4.4 诊断日志异步化与导出

诊断弹窗在最终包中显示 5 个按钮（`复制 / 保存 / 清空 / 关于 / 关闭`）。点击“保存”后（异步执行，不阻塞 UI）：

```
[diag] 日志已导出到 下载/TinyASR/tinyasr-log-20261229-094518.txt
[diag] export result: 日志已保存到：下载/TinyASR/tinyasr-log-20261229-094518.txt
```

`adb shell ls -lt /sdcard/Download/TinyASR/` 显示新文件 **64,269 字节**（`tinyasr-log-20261229-094518.txt`），包含上述启动、下载校验、麦克风回退与后台停录日志。查看/复制/清空均在 `ioExecutor` 执行，结果回主线程更新。

- 日志查看器增加了控制字符清理；此前诊断弹窗内容含异常控制字符时 `uiautomator dump` 报 `Illegal character (U+0)`，清理后界面树可正常解析（同时改善 TalkBack/无障碍兼容性）。

### 4.5 关于 / 版本更新信息 / 开源许可

通过 uiautomator 实测：
- “诊断”弹窗中第 4 个按钮为“关于”；点击后弹出“关于 TinyASR 语音转写”，正文首行 `TinyASR 语音转写 1.2.0 (4)`，含非官方声明、上游仓库/提交、HF revision、GPL 与源码说明、隐私摘要、第三方组件摘要；按钮：`版本更新信息 / 关闭 / 开源许可与声明`。
- 点击“版本更新信息”弹出标题 `版本更新信息 · 当前 1.2.0 (4)`，正文为 `assets/licenses/CHANGELOG.md`，界面树确认包含：
  - `# 版本更新日志 / 版本更新信息`
  - `当前版本：**1.2.0**（versionCode 4）`
  - `1.2.0 — 2026-12-29｜体验优化`
  - `1.1.1 — 2026-12-29｜安全与合规热修`
  - `1.1.0`、`1.0.0` 历史记录
- “开源许可与声明”列表包含 4 项：GPL-3.0 许可证、第三方组件通知、修改说明（CHANGES）、隐私政策；资源存在性由 APK 包内 6 个 licenses 文件验证。

### 4.6 复制 / 粘贴回归（最终包）

通过 uiautomator 按控件类型精确定位按钮：
- 打开“编辑 / 粘贴”→ 点击 EditText → 输入 `V111Final` → 点击“复制全部”→ 光标移到末尾并删除 10 个字符（界面树显示占位提示，已清空）→ 点击“粘贴”→ 界面树确认 `EditText text=V111Final`。
- 日志：`edit dialog opened; initialChars=0` → `copied 文本 to clipboard (9 chars)` → `pasted clipboard into editor (9 chars)`。
- 复制文本在 Android 13+ 使用 `ClipDescription.EXTRA_IS_SENSITIVE=true` 标记为敏感内容（代码路径）。

## 5. 与 v1.2.0 计划的对应关系（历史）

| 计划项 | 状态 |
|---|---|
| 切后台/锁屏停止录音并释放（onPause/onStop；原生直接停止 + JS 复位） | ✅ 实现并模拟器实测（§4.2） |
| 原生 `AudioRecord` 非阻塞读取 + 线程退出后再释放 | ✅ 实现；模拟器原生回退、静音重开、停止释放通过 |
| 模型 manifest（size+SHA-256）+ 固定 HF revision + 校验失败不落盘 | ✅ 实现并实测（§4.1、§4.3） |
| 单飞、取消、清缓存互斥、启动清 `.part` | ✅ 实现；清缓存日志通过（在途取消/至多等待 6 秒逻辑由代码+清理日志覆盖） |
| 旧缓存校验 / `.verified` 标记 | ✅ 实现并实测（§4.1） |
| 日志异步单写线程 + 有界队列 + JS 限频 + 后台读取/导出 | ✅ 实现；导出 64,269 字节实测（§4.4） |
| 版本单一来源（PackageManager） | ✅ 实现；日志/关于显示 1.2.0 (4) |
| 关于/许可/第三方通知/CHANGES/隐私/版本更新信息 | ✅ 实现并实测弹窗内容（§4.5） |
| 移除 TTS 测试样例与仓库密钥/口令；外部密钥注入 | ✅ 仓库无 samples/keystore；README/TEST-REPORT 不再含口令；构建使用环境变量 |
| WebView 加固（CSP、外部拦截、桥最小化+受信检查、安全设置、剪贴板标记） | ✅ 实现；CSP 生效启动实测（§3.1） |
| UI：去重标题、中文模型名、诊断按钮 48dp、非官方副标题 | ✅ 实现；E2E ui-checks 通过（§3.2） |
| 测试脚本不依赖提交的 TTS 音频 | ✅ E2E 运行时合成或 `--en-wav/--zh-wav` 指定 |

## 6. 尚未覆盖 / 已知限制

- 实体真机未执行：真实麦克风采集、MediaPlayer 实际出声与音频路由、第三方字幕文件接收、后台继续/通知、Android 8–9 回退、鸿蒙/卓易通原生回退、识别上下文准确率；v1.6.0 通知栏点按/通知权限拒绝/后台下载/真实存储不足/引导跳过等；v1.6.1 系统语言与区域切换（zh-Hant、en-GB、ja、fr 等）、手动切换阻止路径、英文界面完整流程、英文长文本与小屏/大字体；v1.6.2 真实长中文录音稳定性、真实引擎崩溃时麦克风释放与自动保存、Android 8–9 诊断包回退、真机英文诊断流程与弹窗；v1.6.3 真实 TalkBack 走查、真机系统通知设置跳转、分享诊断包接收方与授权、小屏/分屏/横屏与 150% 字体。共 **62 项**见 `DEVICE-VALIDATION.md`（状态均为待验证）。
- 模拟器（Android 15 ATD、`-no-audio`）无 DocumentsUI、无 SystemUI 状态栏、无声音输出；文件选择器交互、通知栏界面截图、实际听感、第三方分享接收未在模拟器验证。v1.6.1 英文界面截图覆盖自动英文主界面、英文 TTS 文件转写、Language 设置、英文首启引导与英文首启失败页；中文界面沿用 v1.6.0 截图（v1.6.1 中文页面字节与中文文案未变，仅菜单新增界面语言项）。
- v1.6.1 仅提供简体中文与 English；其他系统语言回退 English。English 模式下内置完整 `PRIVACY.md`/`CHANGELOG.md`/`CHANGES.md` 与许可正文仍为中文/上游原文。切换语言会重载界面与页面、丢失当前页面未保存的转写；录音、重新转写、活动下载中禁止切换（代码路径，模拟器未逐项触发）。英文页没有单独的英文 Playwright E2E；英文页由契约测试与模拟器实测覆盖。
- 模拟器/命令验证细节：v1.6.1 的英文转写示例使用本机合成 17.3 秒英文 TTS WAV（不上传、不在仓库）；语言自动检测在 Android 系统层通过修改 `persist.sys.locale` 后重启验证（en-US、zh-CN）；其余语言回退由 `UiTextTest` 的 `resolve` 断言覆盖。最终 APK（`4557090c…`）安装后复验了版本、自动英文主界面、About 英文标点与手动切换/跟随系统；英文首启引导/失败页、中文自动检测与手动切换完整走查在同一 v1.6.1 代码的紧邻构建上完成（其后仅同步标点与文档）。最终 APK 未再次执行完整下载/离线首启流程（模型与页面代码未变，页面/文档字节由 `APK_CHECK_OK` 校验）。
- 中文/English 界面下 `DiagLog` 日志会保留历史语言会话的日志行（例如切到 English 后仍能看到此前中文日志），这是历史数据，不是界面未翻译。
- 多片段合并 SRT 的片段间偏移（固定 500 ms、按片段顺序累加、不做静音对齐）由 JVM 单测覆盖，未在设备上做多片段播放对齐；ZIP 在设备上仅验证单片段（`part-01`）。
- 重新转写使用当前页面语言/模型设置并替换页面结果；上限 10 个版本/200,000 字符/4,000 条时间轴/180 秒超时；静音录音不生成版本。识别上下文仅验证传参与 WASM 调用成功，实际准确率增益未量化。
- v1.6.0 下载暂停保持上游连接（暂停期间网络中断/超时后继续可能失败）；通知动作为全部活动任务聚合；前台服务受后台启动限制与 Android 15 dataSync 6 小时限制；拒绝通知权限不显示通知但下载继续；失败页“重试”重载页面会丢弃当前页面未保存结果；剩余空间预检仅按检查时可用字节判断。
- 版本更新信息为离线内置 `CHANGELOG.md`，未接入在线检查更新；仍为单线程 WASM；可复现构建仅在当前机器/工具链/签名密钥下验证。v1.6.2 应用上游 issue #72 的 `overdue` 上限重编 WASM，并实现 Worker 出错恢复与诊断包；本环境无真实麦克风，长录音稳定性和极慢设备内存不足仍待真机 D-E1 验证。上游尚未合并该补丁，后续需跟踪上游正式修复并替换。

- v1.6.3：ATD 无 TalkBack 服务与系统 Settings 应用，真实 TalkBack、通知设置跳转未在模拟器验证；无 ZIP 接收应用，分享授权读取未验证；英文完整文档（PRIVACY/CHANGELOG/CHANGES 正文）仍为中文，结构化 JSON lines 日志未实现。

## 7. 最终校验和（当前 v1.7.0 交付）

| 文件 | 大小 | SHA-256 |
|---|---:|---|
| `dist/TinyASR-Android-1.7.0.apk` | 1,059,615 字节 | `b77e05b6fcc1ccfbc36c19198edcd8dc3e00626529f3a1e8c71c6e9fe314a942` |
| `dist/TinyASR-Android-1.7.0-source.zip` | 172 条目（Android 工程 + 上游源码快照 + README + 清单） | 大小/SHA-256 记录在 `dist/TinyASR-Android-1.7.0-release.json`（不写入包内文档，避免自引用） |
| `dist/TinyASR-Android-1.7.0-release.json` | 发布清单 JSON | 记录 APK、源码包、WASM、页面、模型清单、补丁的 SHA-256 与版本；写入后重新计算校验 |
| `assets/licenses/CHANGELOG.md`（包内） | 含 1.7.0 条目 | 与仓库 `CHANGELOG.md` 同步（“当前版本：**1.7.0**（versionCode 23）”） |
| `assets/licenses/CHANGELOG_en.md`（包内） | 含 1.7.0 条目 | 与仓库 `CHANGELOG_en.md` 同步（“Current version: **1.7.0** (versionCode 23)”），无 CJK |
| `assets/licenses/PRIVACY.md`、`CHANGES.md` 及 `PRIVACY_en.md`、`CHANGES_en.md`、`THIRD_PARTY_NOTICES.md`、`tinyasr-LICENSE.txt` | — | 与仓库对应文件逐字节同步（`APK_CHECK_OK` 校验；三份英文文档无 CJK） |
| `app/src/main/assets/model-manifest.json` | 5,314 字节 | 41 文件，HF revision `fd84d0d9…f056`（v1.7.0 未改） |
| `app/src/main/assets/web/index.html` | 108,508 字节 | 与包内一致；`d244edd66de52f939efa20d281477f19d24606e9319cd648dd26ace6682b30d2`（v1.6.5：检测优先；v1.6.6–v1.7.0 未改） |
| `app/src/main/assets/web/index_en.html` | 108,188 字节 | 与包内一致；`f8630f8887c3fb6d38bb30bc4499b3e4a584b1e0bad869723d80f20795bc328a`（v1.6.5：检测优先；v1.6.6–v1.7.0 未改） |
| `app/src/main/assets/web/tinyasr.wasm` | 888,328 字节 | `6963555c6aaf2720409b1b76457e1f27f4788b3d2ac61b2b00aa480ce1a7cb7f`（v1.6.6 重编：overdue + commit 修复；v1.6.7–v1.7.0 未改） |
| `app/src/main/assets/web/tinyasr-relaxed.wasm` | 884,414 字节 | `68450da63ff7145c1c41ec8846118ff53c1c1f94dc9559bf3693739e048e1650`（v1.6.6 重编；v1.6.7–v1.7.0 未改） |
| `app/src/main/assets/web/capability.html`（包内） | 2,023 字节 | 与仓库逐字节一致；`cd008191d2c890d8ddec833e3ed19f678cab7e12d576f9ab5560bb75957a9bec`（v1.6.9 新增本地只读能力探针） |
| 引擎源码补丁 | — | `tools/patches/tinyasr-session-overdue.patch`（v1.6.2）+ `tools/patches/tinyasr-session-commit.patch`（v1.6.6）；v1.7.0 未改 |
| 原生界面语言映射 | 579 条（571 中文文案 + 8 标点辅助） | `tools/ui_i18n_en.json` → `tools/gen_ui_text.py` → `UiText.java`（636 行，含 2 行 SPDX 头）；`test_web_patch.py` 全量校验（v1.7.0 未改） |
| 页面 i18n 替换 | 97 条 | `tools/web_i18n_en.json`；中文页 108,508 字节 / 英文页 108,188 字节（v1.7.0 未改） |
| 逻辑类（v1.7.0） | `MainActivity.java` 4,480 行；`WebAssetServer.java` 1,161 行；`OfflineModelImporter.java` 570 行；`OfflineImportPolicy.java` 155 行；`WebViewCapabilityPolicy.java` 88 行；`DiagLog.java` 646 行；`LogFilter.java` 174 行；`UiText.java` 636 行（均含 SPDX 头） | Java 合计 23 类 / 10,367 行；本版未改 Java |
| 结构化事件日志 | `events.jsonl` + `events.old.jsonl` + 四条目诊断包 | 自 v1.6.4；v1.6.8 合并当前/旧事件；v1.7.0 未改 |
| 截图 | 13 张 PNG（v1.7.0 未新增） | 均 1080×1920，最终 APK 或历史版本采集；v1.7.0 未改界面/页面，历史截图控件布局以实机为准 |
| 测试 | **271 项** JVM 断言 + E2E（含 4 个虚拟麦克风实时用例）+ 发布工具 52 项 + Lint 包装器 35 项 + 模型夹具 17 项 + 可选冒烟 `SMOKE_OK` | `PcmResamplerTest` 9 / `ResumePlannerTest` 23 / `QuotaPlannerTest` 8 / `RecordingNamingTest` 30 / `SubtitleTest` 40 / `DiagnosticPackTest` 50 / `LogFilterTest` 31 / `UiTextTest` 33 / `OfflineImportPolicyTest` 36 / `WebViewCapabilityPolicyTest` 11 + `MANIFEST_CHECK_OK` + `E2E_OK` + `SMOKE_OK` + `RELEASE_ARTIFACT_TESTS_OK passed=52` + `ANDROID_LINT_TESTS_OK passed=35` + `LINT_OK errors=0 warnings=41` + `FETCH_MODELS_TESTS_OK passed=17` |
| 发布门禁 | `tools/ci.ps1 -CheckRepro -WithLint -SmokeAvd <avd>`（默认 6 步；`-WithLint`/`-SmokeAvd` 可选） | `CI_OK ... e2e=ok repro=identical release=ok`：`PATCH_TEST_OK` + JVM 271 项 + `E2E_OK` + `REPRODUCIBLE_OK` + `APK_CHECK_OK`（7 权限、23 类、37 条目）+ `ANDROID_LINT_TESTS_OK passed=35` + `LINT_OK errors=0 warnings=41` + `SMOKE_OK` + `SPDX_OK files=62`/`SOURCE_PACKAGE_OK entries=172`/`RELEASE_MANIFEST_OK` + `RELEASE_ARTIFACT_TESTS_OK passed=52` |
| 签名证书（SHA-256） | — | `b2f7280033e7a71af466f9129d1d3188e5d1d2434ffaf0508fcaec12994f65c7`（同 1.1.x 起） |
| 归档：`dist/old/TinyASR-Android-1.6.9.apk` | 1,055,519 字节 | `85b4211545c193fa7a86f6b0258b0d5c0df0087d3aa62fb73f1d37e04b7a9dbd`（v1.6.9 原始交付） |
| 归档：`dist/old/TinyASR-Android-1.6.8.apk` | 1,030,871 字节 | `6a6a5ac0705ff9fe825125e96adf6269d81233754ce7920b2b39d660e7fdb290`（v1.6.8 原始交付） |
| 归档：`dist/old/TinyASR-Android-1.6.7.apk` | 1,022,679 字节 | `9bc4182d598b74cc62944f6a11e44a264987c60a53a98c62b0da6a2ef7739ae1`（v1.6.7 原始交付） |
| 归档：`dist/old/TinyASR-Android-1.6.6.apk` | 1,018,583 字节 | `6fe3d1fae6b6a21903eb7f06b5831d5143de1b743555cf233d7e7f0393885354`（v1.6.6 原始交付） |
| 归档：`dist/old/TinyASR-Android-1.6.5.apk` | 1,018,583 字节 | `9162ad5ecbbe5b4389fd2190a6e89e00392633c7ee10332752fb1ffb6107ed9f`（v1.6.5 原始交付） |
| 归档：`dist/old/TinyASR-Android-1.6.4.apk` | 1,010,391 字节 | `1c18b01fc29f455946f674be2935398ceabc495a2a15fdf07a5a63731cd56ee2`（v1.6.4 原始交付） |
| 归档：`dist/old/TinyASR-Android-1.6.3.apk` | 969,204 字节 | `b0cea4407d4f231dfb918d7ca462d287e1eef261cfe23df84e87fd24da9373ec`（v1.6.3 原始交付） |
| 归档：`dist/old/TinyASR-Android-1.6.2.apk` | 961,012 字节 | `bfef8bca1e60a5dcd89d08a4638b1e1f53a32cb14fe646cb3512f4c3e2eb7861`（v1.6.2 原始交付） |
| 归档：`dist/old/TinyASR-Android-1.6.1.apk` | 924,148 字节 | `4557090c5543f0bc1db6308c012789e31cf2ac47111e730e42427e5b1ce99dc2` |
| 归档：`dist/old/TinyASR-Android-1.6.0.apk` | 874,926 字节 | `9644ca768d197018b752d382f4e6b77c8becf4589b735f692dd48ecef3105480` |
| 归档：`dist/old/TinyASR-Android-1.5.1.apk` | 866,734 字节 | `c9a93c7cf5171674bc6cbde765962a577b70b362c6a776401e76b29cabc2dc6f` |
| 归档：`dist/old/TinyASR-Android-1.5.0.apk` | 858,542 字节 | `e25e10b44f70cd180f06fd98932c811c53036201ee2a31ac7b037ca5482722dd` |
| 归档：`dist/old/TinyASR-Android-1.4.3.apk` | 846,254 字节 | `014cbe66be17bf1410cc21f9eb879f71ec58dbc7cf9cde17cb21e3b26e646a47` |
| 归档：`dist/old/TinyASR-Android-1.4.2.apk` | 846,254 字节 | `a33a99b6390b829f2b059af62df1478e9b589b53fbfd44b9efe2805b5f2459ec`（同源 1.4.2 可复现重建） |
| 归档：`dist/old/TinyASR-Android-1.4.1.apk` | 838,062 字节 | `345ff09b71c5620cefe2b21af80f663fd6b7a94b737bc8d3fd5a0d5a5efccd98` |

历史版本校验和与验证记录见上文 §v1.6.9、§v1.6.8、§v1.6.7、§v1.6.6、§v1.6.5、§v1.6.4、§v1.6.3、§v1.6.2、§v1.6.1、§v1.6.0、§v1.5.1、§v1.5.0、§v1.4.3、§v1.4.2、§v1.4.1、§v1.4.0、§v1.3.0、§v1.2.1、§v1.2.0 各段；旧 APK（1.0.0–1.6.9）归档在 `dist/old/`。
