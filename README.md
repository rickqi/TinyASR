# TinyASR 安卓版

**把 [dkaraush/tinyasr](https://github.com/dkaraush/tinyasr) 的开源语音识别引擎装进 Android：离线语音转写、自动语种检测、模型按需下载、界面语言自动检测（简体中文 / English），长录音更稳（v1.6.6 修复连续语音只出草稿不提交），支持诊断日志搜索/筛选、下载与分享诊断包（可选脱敏），自动检测优先，并提供结构化阶段日志、完整英文文档，可复现源码包与发布清单（v1.6.7）、更可靠的诊断日志保存与检索（v1.6.8）、离线模型包导入与 WebView 启动前能力预检（v1.6.9），以及 GitHub Actions 托管 CI、跨平台构建与 Android Lint 工程加固（v1.7.0）、可选敏感模式与日志导出私有化收口（v1.8.2），并新增默认关闭、仅本机的页面级多轮转写历史（v1.8.7），同时将诊断日志核心抽出为纯 Java 组件并补齐 JVM 回归（v1.8.8），并补齐 Linux/Piper 跨平台 E2E 测试夹具与 Ubuntu 托管 CI E2E 配置（v1.8.9），并清零 Android Lint warning、整理图标与备份规则（v1.8.10），并接入固定版本 Semgrep 的只报告 SAST（v1.8.11），并完成原生颜色、间距、圆角与字号的设计 token 收口（v1.8.12），并新增可重复的 AVD 运行时检查脚本（v1.8.13），并为页面空状态加入 CSS 插画、入场动效与减弱动态适配（v1.8.14），并修复离线首启失败对话框的 200% 字体按钮裁切、新增可重复的大字体/触控目标检查（v1.8.15），将大字体按钮修复扩展到全部三按钮对话框、把引导最后一步与页面历史纳入 200% 字体自动化（v1.8.16），并将编辑/粘贴与识别上下文自定义视图对话框加入 200% 字体/≥48dp 自动化检查（v1.8.17），并把诊断日志面板（搜索框与 9 个操作按钮）及“关于”对话框三按钮纳入 200% 字体/≥48dp 自动化检查（v1.8.18），并将英文页面的 101 条替换收紧为按顺序校验精确出现次数（8 条多次源显式登记，v1.8.19），并把含已保存录音的录音库三按钮对话框（列表、清理/保存/关闭）纳入 200% 字体/≥48dp 自动化检查（v1.8.20），并为离线字体检查加入自动飞行模式/Wi‑Fi/数据隔离与网络恢复选项（v1.8.21），并修复系统 WebView 提供方缺失/禁用时的启动崩溃、把 WebView 兼容性三按钮对话框（重试 / 打开 WebView 设置 / 退出应用）纳入 200% 字体/≥48dp 自动化检查（v1.8.22），并把麦克风权限引导三按钮对话框纳入 200% 字体/≥48dp 自动化检查（9/9 个三按钮对话框全部覆盖，v1.8.23），并把页面历史清空确认与诊断日志清空确认两个双按钮 `AlertDialog` 纳入 200% 字体/≥48dp 自动化检查（v1.8.24），并进一步把诊断包下载/分享特殊确认框与清理录音列表对话框纳入 200% 字体/≥48dp 自动化检查（v1.8.25），并完成主界面信息层级与视觉改版、外观主题、诊断日志全屏控制台与级别配色/筛选增强，补齐界面语言、开源许可与外观主题自动化检查（v1.8.26），并让字体检查真实切换外观主题与界面语言、验证 WebView 同步、系统设置不变与进程重启持久化（v1.8.27），并新增分屏/折叠屏适配向导与首次进入自适应窗口时的一次性提示（v1.8.28），并将原生菜单改为圆角分组、带图标的双行卡片（v1.8.29），并将“编辑 / 粘贴”弹窗升级为文本工具，新增查找定位、TXT 导出与文本分享，以及录音时保持屏幕常亮的本地开关（v1.8.30）。**

![version](https://img.shields.io/badge/version-1.8.30-2f6feb)
[![CI](https://github.com/rickqi/TinyASR/actions/workflows/ci.yml/badge.svg)](https://github.com/rickqi/TinyASR/actions/workflows/ci.yml)
![platform](https://img.shields.io/badge/Android-8.0%2B-3ddc84)
![license](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)
![apk](https://img.shields.io/badge/APK-1.06%20MiB-informational)

> **非官方项目**：本应用是社区对 TinyASR 官方 WebAssembly 引擎与网页演示的原生 Android 封装，与 Telegram、dkaraush 及上游作者无隶属或背书关系；未使用 Telegram 名称或 Logo。应用及分发的 TinyASR 引擎、模型适用 **GPL-3.0-or-later**。

## 操作截屏

以下 24 张 PNG 展示当前 **1.8.30（versionCode 54）**界面（2027-01-02 采集并逐张核对）：Android 15（API 35）`aosp_atd` 模拟器、`adb shell screencap -p` 直接抓取、1080×1920、density 420、默认字体缩放 1.0；其中 8 张（4 张菜单图 `04-menu-zh`、`14-menu-en-top`、`15-menu-en-bottom`、`20-menu-zh-bottom`，2 张文本工具图 `21-text-tools-zh`、`22-text-tools-en`，以及 2 张“录制与后台设置”图 `23-recording-settings-zh`、`24-recording-settings-en`）在独立 `aosp_atd` AVD 上对最终 `dist/TinyASR-Android-1.8.30-debug.apk` 复采，其余 16 张来自 1.8.29 最终界面；1.8.30 仅扩展文本工具与录制设置，这些未改画面的主界面布局、菜单项数、对话框与配色继续有效。除深色主题外均为浅色主题，未做合成或拼接。该镜像不含系统状态栏/通知栏，因此截图不显示状态栏与通知栏下载进度（通知栏下载行为由自动化测试另行验证）。示例音频为本机 TTS 合成 WAV，不含真实个人数据。逐张清单与采集流程见 [docs/DEVELOPMENT.md §9 操作截图说明](docs/DEVELOPMENT.md#9-操作截图说明)。

### 中文界面

| 主界面 | 中文文件转写与时间轴 | 下载与缓存（下载中） |
|:---:|:---:|:---:|
| <img src="docs/screenshots/01-home.png" width="250" alt="中文主界面：品牌头、模型/语言胶囊、就绪状态芯片、径向录音卡与底部三按钮操作坞"> | <img src="docs/screenshots/02-transcription.png" width="250" alt="中文转写结果：自动检测中文 96%，9.9 秒音频得到 38 字、2 句与逐句时间轴"> | <img src="docs/screenshots/03-download-active.png" width="250" alt="下载与缓存对话框：中文语言包下载中，显示百分比、已下载大小与暂停/取消按钮"> |
| 顶部胶囊 + 状态芯片、径向录音卡与单一主按钮、底部悬浮操作坞 | Huihui 9.9 秒 TTS WAV：自动检测中文 96%，38 字 / 2 句，时间轴 00:00–00:09 | 实际下载中的中文语言包：59%（21.3/35.5 MiB），可暂停或取消 |
| **菜单（顶部）** | **菜单（滚动至底部）** | **“更多”内收“清空转写”** |
| <img src="docs/screenshots/04-menu-zh.png" width="250" alt="中文菜单：圆角分组卡片、图标、双行标题/副标题与右侧箭头，顶部显示版本 1.8.30 (54)"> | <img src="docs/screenshots/20-menu-zh-bottom.png" width="250" alt="中文菜单滚动到底部：隐私与安全、诊断日志、识别上下文、界面语言、外观主题与分屏提示"> | <img src="docs/screenshots/19-more-zh.png" width="250" alt="中文主界面展开“更多”，在录音卡内显示清空转写按钮"> |
| 14 个入口分为“功能与数据 / 工具与隐私 / 界面与提示”三组 | 第二、三组与“界面与提示”完整显示 | 空转写时“清空转写”禁用，有内容时可用 |
| **首次使用引导（1/3）** | **首次准备失败（离线）** | **中文诊断日志（全屏控制台）** |
| <img src="docs/screenshots/05-onboarding.png" width="250" alt="中文首次使用引导第 1 步：底部面板说明模型下载、存储空间与下载管理"> | <img src="docs/screenshots/06-failure.png" width="250" alt="中文首次准备未完成：底部面板显示离线错误、网络设置、离线说明与重试按钮"> | <img src="docs/screenshots/12-diagnostics-zh.png" width="250" alt="中文诊断日志全屏控制台：搜索框、全部/错误/警告/信息筛选 chips、日志着色区与两行操作按钮"> |
| 底部面板，底部“跳过 / 下一步”操作 | 底部面板，显示“网络设置 / 离线说明 / 重试” | 日志视口填满剩余空间；筛选与搜索可组合，9 个操作按钮保持可见 |

### English 界面

| English home | English file transcription | Language dialog |
|:---:|:---:|:---:|
| <img src="docs/screenshots/07-home-en.png" width="250" alt="English home: brand header, language pill, Ready status chip, record stage and three-button dock"> | <img src="docs/screenshots/08-transcription-en.png" width="250" alt="English transcription result: auto-detected English 72%, 7.9-second audio, 97 characters, three timestamped sentences"> | <img src="docs/screenshots/09-language-en.png" width="250" alt="Language dialog with Follow system, Simplified Chinese and English"> |
| System English or manual English | Zira 7.9 秒 TTS WAV：自动检测 English 72%，97 字 / 3 句，时间轴 00:00–00:07 | 可手动覆盖界面语言；切换前确认 |
| **English onboarding (1/3)** | **English startup failure (offline)** | **Appearance dialog** |
| <img src="docs/screenshots/10-onboarding-en.png" width="250" alt="English onboarding step 1 of 3 in a bottom panel"> | <img src="docs/screenshots/11-failure-en.png" width="250" alt="English first-time setup incomplete bottom panel with NETWORK, OFFLINE and RETRY"> | <img src="docs/screenshots/16-appearance-en.png" width="250" alt="Appearance dialog with Follow system, Light and Dark"> |
| 底部面板；三步引导的第 1 步 | 断网时给出原因与可操作建议 | 跟随系统 / 浅色 / 深色，原生界面与 WebView 同步 |
| **English menu (top)** | **English menu (scrolled)** | **English diagnostic log** |
| <img src="docs/screenshots/14-menu-en-top.png" width="250" alt="English menu top: grouped rounded cards with icons, concise titles and subtitles"> | <img src="docs/screenshots/15-menu-en-bottom.png" width="250" alt="English menu scrolled to bottom: privacy, diagnostics, language, appearance and split-screen tips"> | <img src="docs/screenshots/13-diagnostics-en.png" width="250" alt="English full-screen diagnostic console with search, filter chips, colored log panel and action buttons"> |
| 显示版本 1.8.30 (54) 与前两组的顶部条目 | 滚动到底部查看界面语言、外观主题与分屏提示 | 全屏控制台，日志分级着色，筛选 chips 与分页/搜索组合 |

### 深色主题

| English home · Dark | Diagnostic console · Dark | 说明 |
|:---:|:---:|:---:|
| <img src="docs/screenshots/17-home-dark-en.png" width="250" alt="English home in dark theme: navy surfaces, blue accent and floating three-button dock"> | <img src="docs/screenshots/18-diagnostics-dark-en.png" width="250" alt="English diagnostic console in dark theme with colored log levels and filter chips"> | 通过“菜单 → 外观主题 → 深色”切换；不修改系统夜间模式设置，原生资源、对话框与 WebView 同步。 |
| 深色主界面 | 深色诊断日志 | 200% 字体、控件尺寸与触控目标验证见 [TEST-REPORT.md](TEST-REPORT.md)。 |

### 文本工具（v1.8.30）

| 中文文本工具 | English Text tools |
|:---:|:---:|
| <img src="docs/screenshots/21-text-tools-zh.png" width="360" alt="中文文本工具：显示 38 字中文转写、关键词查找输入框、上一个/下一个、保存为 TXT、分享文本，以及复制全部/粘贴/关闭"> | <img src="docs/screenshots/22-text-tools-en.png" width="360" alt="English Text tools: 97-character transcript, search for the shows Match 1 of 2, first match highlighted, Save as TXT, Share text and Copy all/Paste/Close"> |
| 中文界面：窗口标题“文本工具”；编辑区显示中文转写，底部为查找、保存为 TXT、分享文本与复制全部 / 粘贴 / 关闭 | English：输入 `the` 命中 2 处并高亮，当前为“Match 1 of 2”；可保存为 TXT、分享文本或继续编辑/粘贴 |

### 录制与后台设置（v1.8.30）

| 中文：录制与后台设置 | English: Recording & background settings |
|:---:|:---:|
| <img src="docs/screenshots/23-recording-settings-zh.png" width="360" alt="中文“录制与后台设置”对话框：停止录音/继续录音后台策略、录音时保持屏幕常亮：开、通知权限与录音文件设置"> | <img src="docs/screenshots/24-recording-settings-en.png" width="360" alt="English Recording & background settings dialog: stop/continue background policy, Keep screen on while recording: On, notification permission and recording file settings"> |
| 中文界面：“录音时保持屏幕常亮：开 / 关”位于后台策略与通知权限之间；默认开启，录音时保持亮屏，停止录音后清除 | English 界面同一设置；后台策略（Stop / Continue）与通知权限入口保持不变 |

## 功能亮点

- **完全本机识别**：语音识别、时间轴与字幕生成都在本机完成，音频和转写文字不上传；无账号、无广告、无统计/追踪 SDK。
- **轻量 APK，模型按需下载**：APK 约 1.06 MiB（1.8.30 调试包，1,109,972 字节），不内置任何模型；内置 41 个官方模型清单（38 个语言包 + 3 个基础/可选组件），首次联网下载基础组件（约 6.23 MiB），语言包（30–38 MiB）在首次使用对应语种时下载，校验通过后缓存，可离线使用。
- **双语界面，自动检测系统语言（v1.6.1）**：简体中文系统（`zh*`）显示中文界面，其他系统语言自动显示 **English** 界面（非中文统一回退 English）；原生界面（菜单、对话框、Toast、通知）与 WebView 页面同步切换。菜单“界面语言（跟随系统 / 简体中文 / English）”可手动覆盖并持久化，默认“跟随系统”；无需新增权限或网络访问。
- **三种输入方式**：实时麦克风录音、选择音频/视频文件、从其他应用分享音频/视频直接转写（单文件 ≤300 MiB）。
- **时间轴与字幕**：转写结果按句显示起止时间，点击时间或文字回放并高亮；可复制带时间轴文本，导出 SRT/VTT、全部片段字幕 ZIP 或按片段顺序合并的 SRT，也可把字幕文本或 `.srt`/`.vtt` 文件分享给其他应用。
- **页面级多轮历史（v1.8.7，默认关闭、仅本机）**：菜单“页面转写历史（仅本机）”可开启；开启后自动保留最近 5 条文件/实时转写记录，每条只含时间、语种、文本与时间轴，**不保存音频、不联网、不新增权限**，数据仅写入 WebView `localStorage`（键 `tinyasr.pageHistory.v1`）。结果下方的历史面板可“复制”或“填入当前结果”；关闭只停止新增，已有记录仍保留，只有菜单中的“清空历史”（二次确认）才会删除。
- **录音库与转写版本**：可把本次录音保存为 WAV（16 kHz 单声道 16-bit PCM），也可开启“录音结束后自动保存”；录音库内置播放器（逐句跳转、高亮当前句、旧录音兼容）、重命名、删除、导出与分享；已保存录音可重新转写，每条最多保留 10 个转写版本并支持切换/删除旧版。
- **热词/术语偏置**：菜单“识别上下文（热词 / 术语）”支持关键词/人名/术语、补充说明、相关文本与偏置强度 0.5–3.0；仅保存在本机，对下一次录音、语言切换重放、文件转写/重新转写生效。
- **可控下载**：应用内显示进度，可暂停/继续/取消、断点续传、按项删除；支持仅 Wi‑Fi 下载、缓存上限（默认 300 MiB，LRU 淘汰语言包，基础组件与在途下载受保护）；下载前检查“文件大小 + 16 MiB”余量；下载期间由前台服务在通知栏显示进度并提供暂停/继续/取消下载（Android 13+ 首次下载会请求通知权限，拒绝后下载仍可继续但不显示通知）。
- **体验与兼容**：自动/手动选择语言、深色模式、实时录音计时与电平、三步首启引导；启动或模型下载失败时给出原生失败页（重试 / 网络设置 / 离线说明）；可选“后台继续录音”（前台服务 + 通知），默认切后台停止录音以释放麦克风；WebView 音频不可用时自动回退原生 `AudioRecord`（面向鸿蒙/卓易通等环境）；内置诊断日志、版本更新信息、功能清单与开源许可查看。
- **长录音修复与诊断包（v1.6.2）**：为 WASM 引擎应用上游 issue #72 的未提交区上限（`CAP` 后强制重解码），避免慢设备长时间中文录音的内存/解码区无界增长；引擎若仍出错，页面立即停录、释放麦克风、保留已识别文字并自动重建 Worker，原生弹窗提供一键“下载诊断包”。诊断包（ZIP）包含设备/Android/WebView 信息、应用状态、页面引擎状态与完整日志，保存到“下载/TinyASR/”。
- **无障碍与诊断增强（v1.6.3）**：诊断日志支持关键词、`tag:`、`level:` 多条件筛选（堆栈续行随条目保留，实时显示匹配/总条数），可复制当前筛选结果；“下载诊断”之外新增“分享诊断”（经只读 ContentProvider 将缓存 ZIP 交给系统分享面板）；“录制与后台设置”新增通知权限状态与管理入口；主界面/对话框支持大字体换行、自动字号与 ≥48dp 触控目标，补充标题/WebView/加载进度无障碍标签；英文页面新增自动 Playwright E2E。
- **结构化阶段日志与英文完整文档（v1.6.4）**：本机 `events.jsonl` 记录页面就绪、模型下载/缓存命中、模型加载与实时录音首字延迟（不记录转写正文/音频）；诊断包新增 `events.jsonl` 条目（`report.txt` 附 Structured events 段）。English 界面下“Privacy policy / Modification notes / Version updates”读取英文版 `PRIVACY_en.md` / `CHANGES_en.md` / `CHANGELOG_en.md`，简体中文界面保持中文版。150% 字体与横屏适配：英文自动检测选项缩短为 `Auto-detect language`；诊断对话框日志区按可用高度动态调整并加入外层滚动，横屏/大字体下两行按钮保持可见可点。
- **自动检测优先与诊断脱敏（v1.6.5）**：首次使用且尚未记住语种时，自动检测模式先在本机采集并缓冲录音，由 tinylid 检测出语种后再仅下载该语言模型并回填转写，避免错误语种下载与乱码预览；记住语种后仍即时预加载该语种，停止前无可信结果时回退到最可能/已记住/默认语种并转写缓冲音频。诊断“下载/分享”确认框新增“脱敏导出”复选框（默认不勾选），勾选后隐藏设备标识、系统属性、UA 及日志中的常见路径与文件名，保留 Android/WebView 版本、模型缓存诊断与 `events.jsonl`；确认框改为可滚动内容与页内按钮，150% 字体下可用。
- **长录音连续提交修复（v1.6.6）**：修复中文长句在 `Session.open` 只有一个词片时提交逻辑永不触发的问题（句末分支需至少 2 个词片、CAP 回退同样要求 >1 个词片），并避免最新句末未就绪时提前返回而跳过 CAP 回退；未提交区达到 20 秒即强制冻结整个词片，切点不携带左上下文以避免跨切点词片被过滤。录音过程中即可看到已提交段落与时间轴分段，Worker 不再因开放区反复扩大而落后于实时；补丁见 `tools/patches/tinyasr-session-commit.patch`。
- **发布工程与合规收尾（v1.6.7）**：全部自有源码（Java、Python、PowerShell，含生成器模板与新发布工具）统一加入 `SPDX-License-Identifier: GPL-3.0-or-later` 与版权行；`tools/ci.ps1` 新增第 6 步，运行发布工具单测并自动生成 `dist/TinyASR-Android-1.6.7-source.zip`（Android 工程 + 已应用 v1.6.2/v1.6.6 补丁的上游引擎源码快照，含 `SOURCE-README.md` 与 `SOURCE-MANIFEST.sha256`）和 `dist/TinyASR-Android-1.6.7-release.json`（APK、源码包、WASM、页面、模型清单与补丁的哈希/大小）；源码包两次生成字节一致，发布清单写入后重新计算结果校验。本版未改功能、页面、WASM 或模型。
- **日志保存与检索修复（v1.6.8）**：`tinyasr.log` 单段上限提高到 2 MiB，保留当前段与上一滚动段，查看/搜索/导出时合并读取（`events.jsonl` 同样合并 `events.old.jsonl`），长录音滚动后不再丢前半段；页面引擎/启动/模型下载错误改记为 `ERROR`，搜索提示改为实际存在的 `tag:page-status / level:error`；日志搜索改用可复用索引在后台执行（150 ms 防抖），新增“刷新”按钮；导出/清空后保持搜索筛选一致，清空增加二次确认，复制失败有提示与日志；对话框打开/关闭、刷新、筛选、复制、清空等操作写入日志摘要（不记录搜索原文）；每进程只记一次 `app process start`，并用 `clean exit marker`、`onTrimMemory`/`onLowMemory` 辅助区分正常退出、强停/系统杀进程或异常退出。
- **离线模型导入、WebView 启动预检与模拟器冒烟（v1.6.9）**：“下载与缓存”新增“导入离线模型”，可通过系统文件选择器选择一个或多个官方 `.gz` 文件或 ZIP；逐文件按内置清单校验精确大小与 SHA-256 后进入同一私有缓存（校验失败/未知文件/路径穿越/重复/超限/空间或限额不足不留残留），导入期间拒绝下载/删除/清空，已有有效缓存跳过，损坏缓存仅在成功后替换。启动主页面之前先用本地 `capability.html` 检查 WebAssembly、Worker、fetch、Blob、AudioWorklet 等必需能力；缺失或超时显示“重试 / 打开 WebView 设置 / 退出应用”指引，不加载主页面也不授予 JS 桥信任。新增 `tools/android_smoke.py` 与 `ci.ps1 -SmokeAvd`（可选，不改变默认六步），自动验证安装/启动/预检/主页面/诊断对话框与干净退出；无新增权限，页面/WASM/模型清单未变。
- **工程加固：托管 CI、跨平台构建与 Android Lint（v1.7.0）**：新增 `.github/workflows/ci.yml`（Windows/Ubuntu 主机门禁与 Ubuntu 临时密钥 APK 冒烟）；新增按清单固定 revision、大小与 SHA-256 的模型夹具下载器、无 Gradle 的 Android Lint 包装器（`ci.ps1 -WithLint`，Error/Fatal 阻断、Warning 报告；当前 **0 error / 0 warning**（1.8.10 清零；1.8.11 起 Ubuntu CI 增加固定版本 Semgrep 只报告 SAST））及 35+17 项 Python 单测。构建与门禁脚本支持 Windows PowerShell 5.1 与 PowerShell 7，Linux 已实测主机门禁与临时密钥 APK 构建；应用 Java 行为、页面、WASM、模型清单与权限未改，`-WithLint` 仍为可选，默认六步不变。
- **日志与诊断包 UI 缓存、分页与验证（v1.8.0）**：诊断日志改为增量缓存（正常追加只读新增尾部），日志区每页 100 条并提供“上一页 / 下一页”与页码指示，默认最新页；搜索回到第 1 页、清空搜索恢复最新页，刷新复用缓存；复制按钮改为“复制本页”。修复脱敏诊断包仍泄漏相对路径/文件名以及 Structured events/`events.jsonl` 未脱敏的问题。`tools/android_smoke.py` 扩展为 **93 次 UI 操作**，在 Android 15 ATD 上验证日志/诊断全部按钮、导出的 4 条目 ZIP、脱敏结果、剪贴板粘贴、清空后的日志内容与干净退出。版本号、`CHANGELOG`/`CHANGES` 与源码已升至 1.8.0（versionCode 24）；临时密钥验证构建 **1,063,711 字节 / `ed95ced5…`** 已通过完整门禁；正式签名发布按维护安排延后至 v2.0 前。详见 [TEST-REPORT.md](TEST-REPORT.md) 顶部“v1.8.0 验证构建与发布准备”。

- **下载与缓存体验（v1.8.1）**：下载管理器按刷新间隔估算剩余时间（ETA，样本不足或无进展时不显示）；失败、取消或遗留暂停的条目提供行内“重试”，复用原有校验/续传/单飞/配额流程；41 个模型/组件在下载列表、缓存列表、删除确认、提示与前台通知中使用中英文本地化名称；缓存条目显示本地化名称、大小、下载时间与校验状态（已校验/待校验）。网络下载要求活动网络同时具备 `NET_CAPABILITY_INTERNET`、`VALIDATED` 与 `NOT_SUSPENDED`。JVM **306 项**、UiText **629 条**；Android 15 ATD 实测 Wi‑Fi/缓存上限切换、本地化缓存列表、下载时间/校验状态与删除确认。临时密钥验证构建 **1,071,903 字节 / `b4d1b123…`** 已通过完整门禁；正式签名发布按维护安排延后至 v2.0 前。详见 [TEST-REPORT.md](TEST-REPORT.md) 顶部。

- **隐私与安全收口（v1.8.2）**：菜单新增“隐私与安全（敏感模式）”，默认关闭；开启后为主窗口设置 `FLAG_SECURE`，阻止截屏、录屏并在最近任务预览中隐藏内容，设置保存在本机 `secure_screen` 偏好，不联网、不新增权限。移除不再有界面入口的旧版原始日志公共导出（不再生成公共“下载/TinyASR/”的 `tinyasr-log-*.txt`），仅保留用户主动的诊断包下载/分享与日志复制。JVM **312 项**、UiText **633 条**；Android 15 ATD 实测敏感模式开关、状态持久化与 `SECURE` 窗口标志；后续测试补强将模拟器冒烟扩展至 **111 次 UI 操作**（下载管理器 Wi‑Fi/限额与后台策略 Stop↔Continue）。临时密钥验证构建 **1,071,903 字节 / `29475e3f…`** 已通过完整门禁。详见 [TEST-REPORT.md](TEST-REPORT.md) 顶部。

- **开发调试版（v1.8.6，非正式签名，E-02 第二阶段）**：版本升至 1.8.6/30。`tools/prepare_web_assets.py` 把 31 个可见标签替换也纳入命名注入钩子（`PATCH_HOOKS` 共 71 个，标签替换按精确出现次数校验，不再无条件 replace-all）；`test_web_patch.py` 新增钩子唯一/数量与英文 i18n schema 契约检查；**生成的中文/英文页面字节保持不变**。继续使用既有 Android Debug 证书，**不签发新证书**；`android:debuggable=true`。`dist/` 保留 1.8.6、1.8.5、1.8.4、1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。
- **开发调试版（v1.8.7，非正式签名，F-10 页面级多轮转写历史）**：版本升至 1.8.7/31。新增默认关闭的“页面转写历史（仅本机）”：开启后自动保存最近 5 条文件/实时转写记录（时间、语种、文本与时间轴，**不保存音频、不联网、不新增权限**，仅存页面 `localStorage`）；原生菜单支持开关与带确认的清空，结果下方历史面板支持复制与填入当前结果；关闭后已有记录仍保留。页面中英文文案、隐私政策与英文界面同步；E2E 新增文件与实时历史、复制/填入/关闭保留/刷新恢复/清空验证，Android 冒烟新增原生菜单流程。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.7、1.8.6、1.8.5、1.8.4、1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。
- **开发调试版（v1.8.8，非正式签名，E-01 诊断日志核心纯 Java 化）**：版本升至 1.8.8/32。从 `DiagLog` 抽出纯 Java `DiagLogPolicy`/`DiagLogQueue`/`DiagLogReader`（严格大于 2 MiB 轮转、旧段替换、旧段在前合并、4096 行有界队列与丢弃计数、仅追加尾部缓存与清空后失效重建）；`DiagLog` 保留 Android 适配层。新增 `DiagLogTest` **39 项**，JVM 合计 **351 项**；应用功能、页面、WASM、模型清单与 7 项权限未改。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.8、1.8.7、1.8.6、1.8.5、1.8.4、1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。

- **开发调试版（v1.8.9，非正式签名，E-01/E-06 跨平台 E2E 与托管 CI 配置）**：版本升至 1.8.9/33。新增 `tools/fetch_tts_assets.py`，按固定大小/SHA-256 校验下载 Piper 英文/中文语音、中文 g2pW 模型与查表文件并预热 `bert-base-chinese` tokenizer（仅本机缓存，**不提交仓库、不打包进 APK**）；`tools/e2e_web_test.py` 在未提供 `--en-wav/--zh-wav` 时于 Linux/macOS 使用 Piper、Windows 优先 SAPI，支持 `--piper-dir`/`TINYASR_TTS_DIR`，并增强实时检测与时间轴断言对 TTS 随机性的耐受。`.github/workflows/ci.yml` 为 Ubuntu 托管作业启用 Piper E2E（固定依赖版本、缓存资源），Windows 作业继续按 SAPI 语音条件运行；macOS 仍未接入。本机 WSL Ubuntu 22.04 已用自动 Piper 合成跑通 `E2E_OK`；GitHub Actions 托管运行尚未在本次本地验证中确认。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。应用功能、页面、WASM、模型清单与 7 项权限未改。`dist/` 保留 1.8.9、1.8.8、1.8.7、1.8.6、1.8.5、1.8.4、1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。

- **开发调试版（v1.8.10，非正式签名，U-06 Android Lint warning 清零）**：版本升至 1.8.10/34。Android Lint 从 **0 error / 41 warning** 降至 **0 error / 0 warning**：移除 minSdk 26 下不可达的 `SDK_INT` 分支，修复 Android 8.0/8.1 上 `NET_CAPABILITY_NOT_SUSPENDED` 误判导致下载被阻止的问题；移除未使用的颜色与旧版密度 launcher PNG，自适应图标统一为 `mipmap-anydpi` 并补充 Android 13+ `monochrome` 主题图标层；新增 `data_extraction_rules` 对云备份/设备迁移排除全部应用数据（并保留 `allowBackup=false`/`fullBackupContent=false`）；移除根布局重复背景，减少 overdraw，保留标题 `accessibilityHeading` 与既有行为/文案。页面、WASM、模型清单与 7 项权限未改。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.10、1.8.9、1.8.8、1.8.7、1.8.6、1.8.5、1.8.4、1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。

- **开发调试版（v1.8.11，非正式签名，S-07 专用 SAST）**：版本升至 1.8.11/35。新增 `tools/sast_scan.py` 与 `tools/sast_rules.yml`，固定 `semgrep==1.190.0`，仅使用仓库内 9 条本地规则、只读扫描 `app/src/main/java` 与 `tools`，JSON/摘要报告写入 `build/sast/`；启用 `--metrics=off`/`--disable-version-check`，不联网上传结果。`.github/workflows/ci.yml` 的 Ubuntu `host` 作业安装固定版本 Semgrep、运行只报告扫描并上传 `sast-ubuntu-latest` artifact；Windows 跳过。本机 WSL 实跑 `SAST_REPORT_ONLY semgrep=1.190.0 rules=9 findings=2`（0 ERROR；2 条 WARNING 为有意保留的 WebView JavaScript 与 JS 桥），**发现只报告、不阻断门禁、不引入 baseline**。应用代码、资源、页面、WASM、模型清单与 7 项权限与 1.8.10 相同（APK 仅版本/CHANGELOG 变化）；GitHub Actions 托管运行待推送后确认。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.11、1.8.10、1.8.9、1.8.8、1.8.7、1.8.6、1.8.5、1.8.4、1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。

- **开发调试版（v1.8.12，非正式签名，U-06 设计 token）**：版本升至 1.8.12/36。新增 `res/values/dimens.xml`，把原生间距（`space_2…space_20`）、触控目标（`touch_target_min=48dp`）、按钮圆角/描边、进度条/底栏高度与字号（`type_overline…type_title`、按钮自适应范围）集中为资源 token；`colors.xml`/`values-night/colors.xml` 新增 `on_accent`、`ripple_neutral`、`ripple_on_accent`。`activity_main.xml`、`bg_btn`/`bg_btn_primary` 与 `MainActivity` 引用同一套 token（87 处间距与 28 处字号字面量改为资源引用，`Color.WHITE`→`on_accent`，按钮自适应字号按字体缩放换算 px 等价 step）；浅色/深色视觉值、≥48dp 触控目标不变，页面/CSS/WASM/模型清单/7 项权限未改。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.12、1.8.11、1.8.10、1.8.9、1.8.8、1.8.7、1.8.6、1.8.5、1.8.4、1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。

- **开发调试版（v1.8.13，非正式签名，E-01/E-06 可重复 AVD 运行时检查）**：版本升至 1.8.13/37。新增 `tools/android_runtime_check.py`（Python 标准库 + adb/emulator，复用 `android_smoke.py` 的 adb/UI 辅助），在专用 `-no-audio` AVD 上自动完成：临时本地 204 captive-portal 探测与 `adb root`/AndroidWifi 连接并等待 `INTERNET&VALIDATED&NOT_SUSPENDED`；真实下载并校验 3 个基础组件与 `en-ru-uk.tzf.gz`（设备 SHA-256/`.verified` 对比 `model-manifest.json`）；关闭 Wi‑Fi 后离线重启验证基础组件 `cache hit`/Ready 与离线停止 `cache hit: en-ru-uk.tzf.gz`→`Done: English`；检查 `openMic NotReadableError`→原生 `AudioRecord` 16 kHz 启动/分块/停止释放；退出时恢复 captive-portal 设置与 Wi‑Fi 状态并停止其启动的模拟器（同步等待并回读验证持久化）。脚本仅支持 `emulator-*`/`--avd`，会清空测试 AVD 应用数据与模型，**不指向共享/实体设备，不纳入默认 CI**；真实下载需宿主网络。应用代码、资源、页面、WASM、模型清单与 7 项权限与 1.8.12 相同；本版只新增工具、版本、CHANGELOG 与文档。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.13、1.8.12、1.8.11、1.8.10、1.8.9、1.8.8、1.8.7、1.8.6、1.8.5、1.8.4、1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。

- **开发调试版（v1.8.14，非正式签名，U-06 空状态插画与小范围动效）**：版本升至 1.8.14/38。在 `tools/prepare_web_assets.py` 的 `mobile-css` 注入块为空状态增加纯 CSS/SVG 插画：`#out > .empty::before` 为 88px 圆角卡片与麦克风/声波图标（base64 data URI；浅色描边 `#2f6fde`、深色 `#6b9cf0`，卡片复用 `--surface`/`--line` 变量），不新增 DOM/JS/ARIA 文本或 i18n 词条；正文居中为 14px `--muted`。新增 `tinyasrEmptyIn` 0.32s 入场动画，并对 `prefers-reduced-motion: reduce` 关闭空状态入场、录音点与时间轴光标动画及音量/分段过渡。重新生成 `index.html`（124,076 字节 / `5a692266…`）与 `index_en.html`（123,781 字节 / `8eac343e…`，无 CJK）；CSP 仍只使用既有 `data:` 图片许可，WASM、模型清单、7 项权限与原生代码/资源未改；71 个命名钩子、101 条 web 映射与 643 条原生映射保持。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.14、1.8.13、1.8.12、1.8.11、1.8.10、1.8.9、1.8.8、1.8.7、1.8.6、1.8.5、1.8.4、1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。

- **开发调试版（v1.8.15，非正式签名，U-06 大字体按钮修复与 200% 字体/触控目标自动化）**：版本升至 1.8.15/39。修复离线首启失败对话框在 200% 字体下三按钮竖排被裁切的问题：对话框正文精简为联网需求、错误详情与“网络设置/离线说明”提示，四条“可以尝试”排查指引迁入可滚动正文的“离线使用与网络说明”；并在显示后由 `ensureAlertButtonPanelVisible` 按实际按钮行高度提高按钮栏最小高度，使“重试 / 网络设置 / 离线说明”完整可见、互不重叠且各 ≥48dp（旧版 `OFFLINE` 仅露出 68px / 约 26dp）。复用既有 `UiText` 词条，643 条原生映射不变；页面/WASM/模型清单/7 项权限未改；Java 28 个类 / 11,164 行。新增 `tools/android_font_scale_check.py`（Python 标准库 + adb/emulator，复用 `android_smoke.py` 的 adb/UI 辅助）：仅支持模拟器/`--avd`，安装 APK、清数据并临时设 `font_scale=2.0`，校验离线首启三按钮、离线说明、主界面标题/副标题与 Menu+4 按钮完整标签/≥48dp/无重叠/WebView 高度，以及菜单标题含版本、CLOSE、首屏 5 项与滚动后全部 12 项均 ≥48dp；退出恢复原 `font_scale`（4s + `sync` + 1s 回读）并停止其启动的模拟器。脚本默认要求离线 AVD（联网可加 `--allow-online`），会清应用数据；**不指向共享/实体设备，不纳入默认 CI**。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.15、1.8.14…1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。

- **开发调试版（v1.8.16，非正式签名，U-06 三按钮对话框大字体修复扩围与引导/页面历史自动化）**：版本升至 1.8.16/40。将 `ensureAlertButtonPanelVisible` 应用于应用内全部 9 个三按钮 `AlertDialog`（麦克风权限引导、编辑/粘贴、引导 3/3、WebView 兼容性、离线首启失败、录音库、页面转写历史、识别上下文、关于）；200% 字体下按钮栏按实际行高保留，避免按钮下沿被裁切或下方按钮被挤出（1.8.15 实测引导 3/3 的 `SKIP` 仅 210×68px、`FEATURES` 被挤出）。`tools/android_font_scale_check.py` 扩围：走完引导 1/3→3/3 并断言 DONE/SKIP/FEATURES 完整/不重叠/≥48dp；新增从菜单打开“页面转写历史（仅本机）”并断言开启/取消/清空历史三按钮；保留首启失败对话框、离线说明、主界面、菜单 12 项与 ≥48dp 断言。旧版 1.8.15 扩展检查按预期失败（`SKIP` 210×68px）；1.8.16 以 `--serial` 与 `--avd` 均 `FONT_SCALE_CHECK_OK ... onboarding=checked page_history=checked ui_actions=10`。页面/WASM/模型清单/7 项权限与 643 条 `UiText` 词条不变；Java 28 个类 / 11,172 行。脚本仅模拟器、清应用数据并临时改 `font_scale`，默认要求离线 AVD（`--allow-online` 可跳过首启断言），**不纳入默认 CI**。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.16、1.8.15…1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。

- **开发调试版（v1.8.30，非正式签名，文本工具与录音常亮设置）**：版本升至 1.8.30/54。“编辑 / 粘贴”弹窗升级为“文本工具”：不区分大小写实时查找（纯 Java `TranscriptSearch`，按字面量匹配、不解析正则）、全部匹配柔和高亮与当前匹配强调/选中、匹配计数与“上一个 / 下一个”循环定位；新增“保存为 TXT”（后台写入 `下载/TinyASR/tinyasr-transcript-yyyyMMdd-HHmmss.txt`，Android 10+ 经 MediaStore，空文本拒绝）与“分享文本”（系统分享面板，`text/plain`）；保留复制全部 / 粘贴 / 关闭。“录制与后台设置”新增“录音时保持屏幕常亮：开 / 关”（默认开，`keep_screen_on`），录音期间 `FLAG_KEEP_SCREEN_ON` 随偏好即时切换并在停止后清除。`UiText`/`ui_i18n_en.json` 683→**700** 条（新增 20、移除 3）；Java 29 个类 / 12,048 行（`MainActivity.java` 5,445 行）；JVM 351→**375**（`TranscriptSearchTest` 24）；页面/WASM/模型/7 项权限未改。最终调试 APK **1,109,972 字节 / 1.06 MiB**（SHA-256 `b3a42ca4ffe11f62211197fe8d72d1919379806bf7088e22c91807173782c2ce`，独立临时副本重建与 `dist/` 一致）；`dist/` 保留 1.8.30 及 1.8.29…1.8.3，**不能覆盖正式版 1.7.0**。README 更新 6 张截图（4 张菜单图版本号 1.8.30 与 2 张文本工具图）并保留其余 1.8.29 界面图。详见下方“开发调试版”与 [CHANGELOG.md](CHANGELOG.md)。
- **开发调试版（v1.8.29，非正式签名，原生菜单圆角分组卡片）**：版本升至 1.8.29/53。原生菜单由单列长文本改为圆角分组卡片：14 个入口按“功能与数据 / 工具与隐私 / 界面与提示”分组，每项包含图标、简洁标题、说明副标题与右侧箭头；菜单标题、底部“关闭”和 14 个动作顺序保持不变。`UiText`/`tools/ui_i18n_en.json` 增至 **683** 条；窗口宽度按最大窗口宽度与 560dp 上限自适应。最终调试 APK **1,101,780 字节 / 1.05 MiB**（SHA-256 `41d50befd4660e6559372ba3d8675461b7f6ec2070d33f36a06e75d81db5eb15`，在独立临时副本重建的结果与 `dist/` 字节一致）；`dist/` 保留 1.8.29 及 1.8.28…1.8.3，**不能覆盖正式版 1.7.0**。README 操作截图已全部更新为 1.8.29 新界面，详见下方“开发调试版”与 [CHANGELOG.md](CHANGELOG.md)。
- **开发调试版（v1.8.28，非正式签名，分屏/折叠屏适配向导）**：版本升至 1.8.28/52。新增 3 步原生底部面板“分屏与折叠屏使用提示”（菜单第 **14** 项）：说明 Android 分屏/自由窗口/折叠屏展开折叠与状态保留、录音与麦克风焦点（默认停止并释放；后台继续需通知权限与前台服务；来电/耳机拔出仍停止）、小屏/大字体下 ≥48dp 与可滚动可达性。`AppSettings` 新增 `adaptive_guide_seen`；进入多窗口或窗口/折叠形态变化且主页面空闲时自动提示一次（录音/重转录/下载中或已知对话框显示时不弹出），完成/关闭/返回取消写入已读，菜单入口始终可重开；不联网、不新增权限、不改系统设置。`UiText`/`tools/ui_i18n_en.json` 由 655 增至 **670** 条（+15，`UiText.java` 重新生成）；Java 28 个类 / **11,600 行**（`MainActivity.java` 5,084 行）；`tools/android_font_scale_check.py` **2301 行**，菜单 13→**14 项**，新增 `check_adaptive_guide()`（3 步标题/消息/按钮 Next/Close、Done/Close 完整不重叠 ≥48dp，完成写入已读），`adaptive_guide=checked`、`ui_actions` 75→**80**；页面（144,096/143,791 字节）、WASM、模型与 7 项权限未改。最终调试 APK **1,084,081 字节 / 37 条目**（SHA-256 `7efc0de38596d7dc3cb91ca39a8ddde6b7e387ebce94707ba3b46355022c2b00`）；`dist/` 保留 1.8.28 及 1.8.27…1.8.3，**不能覆盖正式版 1.7.0**。详见下方“开发调试版”。
- **开发调试版（v1.8.27，非正式签名，外观主题与界面语言真实切换/持久化验证）**：版本升至 1.8.27/51。只扩展 `tools/android_font_scale_check.py`（**2248 行**）、版本/CHANGELOG/文档；应用代码、资源、页面、WASM、模型与 7 项权限与 1.8.26 相同（Java 28 个类 / 11,464 行、`UiText` 655 条、`web_i18n_en.json` 103 条）。新增 `check_theme_switch()` 经真实菜单/选择/确认框切换深色/浅色/跟随系统：断言 `theme_mode` 偏好、WebView `prefers-color-scheme` 同步、`cmd uimode night` 系统设置不变；深色后 `am force-stop` 重启仍为深色并恢复跟随系统。新增 `check_language_switch()` 实际切换相反语言（本机 en-US→简体中文）：断言 `ui_language`、原生主界面四按钮标签、WebView `documentElement.lang` 同步、`persist.sys.locale` 不变；强制停止重启保持中文，恢复跟随系统还原英文标签与页面。DevTools 页面目标同时匹配 `index.html`/`index_en.html`，语言按 DOM `lang` 判断。结果行新增 `theme_cycle=checked theme_persist=checked language_cycle=checked language_persist=checked`，`ui_actions` 由 41 增至 **75**。最终调试 APK **1,075,889 字节 / 37 条目**（SHA-256 `f7accd17a2a20d2f177c77f3b6d2d2f537c9360e8a34ef826072df76b2b16ce7`）；`dist/` 保留 1.8.27 及 1.8.26…1.8.3，**不能覆盖正式版 1.7.0**。详见下方“开发调试版”。
- **开发调试版（v1.8.26，非正式签名，主界面视觉改版、外观主题与诊断日志增强）**：版本升至 1.8.26/50。主界面重排顶部模型/语言胶囊与状态芯片，录音区改为带径向电平环的卡片、底部为三按钮浮动操作坞；新增“更多”菜单收纳清空转写、结果标题栏复制按钮与原生桥 `copyTranscriptFromPage()`；时间轴当前句强调色高亮、语种芯片可展开原明细；浅/深色 CSS 与原生 `colors.xml` 同步。新增外观主题（跟随系统/浅色/深色，切换前确认并在录音/重转录/下载中阻止）、诊断日志全屏控制台（按视口自适应高度、级别着色、全部/错误/警告/信息筛选 chips），以及编辑/时间轴/模型缓存线性图标与欢迎引导/失败/离线说明底部面板。`UiText`/`tools/ui_i18n_en.json` 由 643 增至 **655** 条，`tools/web_i18n_en.json` 103 条；页面 144,096/143,791 字节（哈希 `63d4bdab…`/`942eb3f7…`），WASM/模型/7 项权限未改；Java 28 个类 / **11,464 行**。字体检查新增界面语言、开源许可列表与外观主题单选框断言，菜单 13 项、`ui_actions=41`；冒烟脚本对瞬时缺失 Refresh 的 UI 树最多重读 8 秒；Lint 清理后 **0 error / 0 warning**。最终调试 APK **1,075,889 字节 / 37 条目**（SHA-256 `c97266c48edeff481054f4d044249beeaf67d8fb254affcf28d72afc5091418c`）；`dist/` 保留 1.8.26 及 1.8.25…1.8.3，**不能覆盖正式版 1.7.0**。详见下方“开发调试版”。
- **开发调试版（v1.8.25，非正式签名，诊断导出/分享特殊确认框与清理录音列表自动化）**：版本升至 1.8.25/49。应用代码/资源/页面/WASM/模型/7 项权限与 1.8.24 相同，Java 仍为 28 个类 / 11,200 行；本版只扩展 `tools/android_font_scale_check.py`、版本/CHANGELOG/文档。脚本现为 **1699 行**，新增 `check_diagnostic_confirm()` 覆盖诊断包“下载诊断包？”/“分享诊断包？”两个特殊确认框：标题完整、长消息位于消息 ScrollView 内、脱敏 CheckBox ≥48dp、`CANCEL` 与行内 `DOWNLOAD`/`SHARE` 完整、不重叠且各 ≥48dp，标题/消息 ScrollView/复选框/按钮两两不重叠；点击 `CANCEL` 返回诊断面板，不生成或分享。新增 `check_prune_recordings_dialog()` 覆盖“清理录音”列表选择框：四个选项全部可见且每行 ≥48dp、唯一 `CANCEL` ≥48dp、标题/列表/按钮栏不重叠；点击 `CANCEL` 返回主界面，不清理。结果行新增 `diagnostic_download_confirm=checked diagnostic_share_confirm=checked recordings_prune_dialog=checked`，`ui_actions=34`；自动断言覆盖 **9/9** 三按钮、2 个双按钮、2 个诊断导出特殊确认框与 1 个清理录音列表对话框；其余特殊对话框/真机走查仍未逐项覆盖。`dist/` 保留 1.8.25、1.8.24…1.8.3；**不能覆盖正式版 1.7.0。** 详见下方“开发调试版”。
- **开发调试版（v1.8.24，非正式签名，双按钮确认框自动化：页面历史清空与诊断日志清空）**：版本升至 1.8.24/48。应用代码/资源/页面/WASM/模型/7 项权限与 1.8.23 相同，Java 仍为 28 个类 / 11,200 行；本版只扩展 `tools/android_font_scale_check.py`、版本/CHANGELOG/文档。脚本现为 **1537 行**，新增通用 `check_two_button_confirm()` 并覆盖两个双按钮 `AlertDialog`：页面历史对话框点“清空历史”打开“清空页面历史？”确认框，校验标题/消息/按钮栏不重叠与 `CLEAR` / `CANCEL` 完整、不重叠、各 ≥48dp，点 `CANCEL` 返回主界面（Android `AlertDialog` 中性按钮同时关闭外层页面历史对话框）；诊断日志面板点“清空”打开“清空诊断日志？”确认框，同样校验后点 `CANCEL` 返回面板并继续 About 检查。两处均不执行清空。结果行新增 `page_history_confirm=checked diagnostics_clear_confirm=checked`，`ui_actions=29`；自动断言仍覆盖 **9/9** 个三按钮 `AlertDialog`，并新增 2 个双按钮 `AlertDialog`；其余双按钮/其他特殊对话框未逐项覆盖。`dist/` 保留 1.8.24、1.8.23…1.8.3；**不能覆盖正式版 1.7.0。** 详见下方“开发调试版”。
- **开发调试版（v1.8.23，非正式签名，麦克风权限引导自动化与三按钮对话框 9/9 覆盖）**：版本升至 1.8.23/47。应用代码/资源/页面/WASM/模型/7 项权限与 1.8.22 相同，Java 仍为 28 个类 / 11,200 行；本版只扩展 `tools/android_font_scale_check.py`、版本/CHANGELOG/文档。脚本现为 **1463 行**，新增第 12 项麦克风权限引导检查：启动前在 `pm clear` 之外显式 `pm revoke --user 0` 并清除 `RECORD_AUDIO` 的 `user-set`/`user-fixed`/`review-required`/`revoked-compat`/`revoke-when-requested` 标志；通过调试 WebView DevTools（`adb forward tcp:<临时端口> localabstract:webview_devtools_remote_<pid>`）与仅用 Python 标准库的最小 WebSocket 客户端，在主页执行 `Runtime.evaluate` 调用 `navigator.mediaDevices.getUserMedia({audio:true})`（无需下载模型），等待系统录音权限弹窗并点击 `DON’T ALLOW` 拒绝一次，然后断言“需要麦克风权限”三按钮对话框的标题/说明/消息与按钮栏布局及 `GRANT` / `CANCEL` / `SETTINGS` 完整、不重叠、各 ≥48dp（200% 实测各高 143px），点击 `CANCEL` 返回主界面。结果行新增 `mic_dialog=checked`，`ui_actions=26`；自动断言覆盖 **9/9** 个三按钮 `AlertDialog`，双按钮/其他特殊对话框仍未逐项覆盖；检查后 `RECORD_AUDIO` 保持 denied（一次拒绝，`USER_SET`），下次运行启动前会再次重置。另修复启动时序假设：离线失败对话框与首启引导来自不同异步路径，`wait_launch_state()` 现识别引导态并循环验证两者直至主界面；最终 `--avd` 冷启动实际以“引导先于失败对话框”的顺序通过。`dist/` 保留 1.8.23、1.8.22…1.8.3；**不能覆盖正式版 1.7.0。** 详见下方“开发调试版”。
- **开发调试版（v1.8.22，非正式签名，修复 WebView 提供方缺失启动崩溃并覆盖 WebView 兼容性三按钮对话框）**：版本升至 1.8.22/46。修复系统 WebView 提供方缺失/禁用时 `setContentView()` 加载 WebView 布局抛异常导致启动崩溃的问题：`MainActivity` 捕获 WebView 布局加载异常（`MissingWebViewPackageException` 及对应 `InflateException`），改为显示原生“WebView 兼容性检查未通过”三按钮对话框，`loadingBar` 做空保护，WebView 尚未创建时“重试”调用 `recreate()`。`tools/android_font_scale_check.py`（1211 行）新增第 11 项检查：临时 `pm enable --user 0` 后再 `pm disable-user --user 0` 当前提供方，核对包状态 `enabled=3` 并等待 3 秒；冷启动 AVD 首次禁用可能仍使用缓存提供方，检查最多进行 3 轮重新启用→禁用→重启应用，直到出现兼容性对话框；断言标题、非空提示、消息与按钮栏不重叠，以及 RETRY / EXIT APP / OPEN WEBVIEW SETTINGS 三按钮完整、不重叠、各 ≥48dp，点击 EXIT APP 后确认对话框消失，恢复提供方并回读 `enabled=1`（`finally` 兜底）。结果行新增 `webview_dialog=checked`，`ui_actions=24`；自动断言覆盖 9 个三按钮对话框中的 8 个，剩余 1 个为麦克风权限引导；双按钮/其他特殊对话框仍未逐项覆盖。应用代码仅改 `MainActivity`（Java 28 个类 / 11,200 行）；资源/页面/WASM/模型/权限与 643 条 `UiText`、101/643 条映射未改。`dist/` 保留 1.8.22、1.8.21…1.8.3；**不能覆盖正式版 1.7.0。** 详见下方“开发调试版”。
- **开发调试版（v1.8.21，非正式签名，字体检查自动离线隔离与网络恢复）**：版本升至 1.8.21/45。应用代码/资源/页面/WASM/模型/权限与 1.8.20 相同；只扩展 `tools/android_font_scale_check.py` 与版本/CHANGELOG/文档。新增 `--isolate-offline`：运行前保存 `airplane_mode_on`/`wifi_on`/`mobile_data`，开启飞行模式并关闭 Wi‑Fi/移动数据，3 秒后校验飞行模式已开启；`finally` 在恢复 `font_scale` 后按原值恢复网络并回读校验一致；与 `--allow-online` 互斥，不传参数时行为不变；新增 `offline isolation`/`network state restored` 日志。1.8.20 APK 探针与最终 `--serial`/`--avd` 日志记录保存 `0/0/1`、隔离中 `1/0/0`、恢复 `0/0/1`，`FONT_SCALE_CHECK_OK ... recordings_dialog=checked ui_actions=23`。自动断言覆盖仍为 7/9 个三按钮对话框（其余 2 个已统一修复但未逐项断言）。脚本仍不纳入默认 CI，录音库检查要求可调试 APK。`dist/` 保留 1.8.21、1.8.20…1.8.3；**不能覆盖正式版 1.7.0。** 详见下方“开发调试版”。
- **开发调试版（v1.8.20，非正式签名，U-06 大字体检查扩展到含已保存录音的录音库三按钮对话框）**：版本升至 1.8.20/44。应用代码、资源、页面、WASM、模型清单与 7 项权限与 1.8.19 相同；本版只扩展 `tools/android_font_scale_check.py` 与版本/CHANGELOG/文档。脚本在可调试测试包上通过 `run-as` 向 `files/recordings/` 写入零字节合成录音 `rec-20270101-170000-en-1s.wav`（不修改应用实现），从菜单进入“录音文件”，断言标题 `Recordings (1)` / `录音文件（1）` 完整不省略、ListView 位于屏幕内且不与按钮栏重叠、列表行包含合成录音名、CLEAN UP / CLOSE / SAVE 三按钮完整/不重叠/各 ≥48dp，CLOSE 返回主界面并在 `finally` 删除合成文件。结果行新增 `recordings_dialog=checked`，`ui_actions=23`。自动断言现覆盖 9 个三按钮对话框中的 7 个（新增含已保存录音的录音库）；剩余 2 个（麦克风权限引导、WebView 兼容性）已统一调用修复但未逐项断言。脚本仍为模拟器/`--avd` 破坏性检查、默认要求离线 AVD、恢复并 4s+sync+1s 回读、**不纳入默认 CI**；新增 `run-as` 步骤要求可调试测试 APK。`dist/` 保留 1.8.20、1.8.19…1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。
- **开发调试版（v1.8.19，非正式签名，E-02 英文页面替换精确计数校验）**：版本升至 1.8.19/43。应用代码、资源、生成页面、WASM、模型清单与 7 项权限与 1.8.18 相同；本版只收紧 Web 补丁生成器的英文映射契约、增加契约/负向测试并更新版本/CHANGELOG/文档。`tools/prepare_web_assets.py` 的 `make_english_page()` 对 101 条 [中文, 英文] 映射按顺序校验精确出现次数：93 条要求恰好 1 次，8 条多次来源在 `WEB_I18N_OCCURRENCE_COUNTS` 中显式登记（2、4、3、2、2、2、2、2 次），新增 `load_web_i18n_occurrence_counts()` 校验登记源与次数；`tools/test_web_patch.py` 新增精确次数契约检查与负向测试（重复追加一个登记源时生成器必须失败）。页面字节/哈希不变（124,076/123,781 字节），71 个命名钩子、101 条映射、643 条原生映射未变。`dist/` 保留 1.8.19、1.8.18…1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。
- **开发调试版（v1.8.18，非正式签名，U-06 大字体检查扩展到诊断日志面板与“关于”对话框）**：版本升至 1.8.18/42。应用代码、资源、页面、WASM、模型清单与 7 项权限与 1.8.17 相同；本版只扩展 `tools/android_font_scale_check.py` 与版本/CHANGELOG/文档。新检查从菜单进入“诊断日志”，断言搜索框位于 `customPanel` 内且高度 ≥48dp，与 9 个操作按钮（复制本页、刷新、上一页、下一页、下载诊断、分享诊断、清空、关于、关闭）互不重叠；9 个按钮均完整、位于自定义视图内、相互不重叠且各 ≥48dp。再点“关于”断言标题完整、正文与按钮栏不重叠、LICENSES / CLOSE / UPDATES 三按钮完整/不重叠/≥48dp；CLOSE 返回诊断面板，关闭面板返回主界面。结果行新增 `diagnostics_dialog=checked about_dialog=checked`，`ui_actions=20`。自动断言现覆盖 9 个三按钮对话框中的 6 个（新增“关于”）；其余 3 个（麦克风权限引导、WebView 兼容性、录音库含已保存录音时的三按钮）已统一调用修复但未逐项断言。脚本仍仅支持模拟器/`--avd`、清应用数据并临时改 `font_scale`、默认要求离线 AVD（`--allow-online` 可跳过首启断言）、恢复并 4s+sync+1s 回读，**不纳入默认 CI**。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.18、1.8.17…1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。
- **开发调试版（v1.8.17，非正式签名，U-06 大字体检查扩展到编辑/粘贴与识别上下文）**：版本升至 1.8.17/41。应用代码、页面、WASM、模型清单与 7 项权限与 1.8.16 相同；本版只扩展 `tools/android_font_scale_check.py` 与版本/CHANGELOG/文档。新检查从主界面“编辑 / 粘贴”进入编辑/粘贴文本对话框，断言标题完整、`customPanel` 与 `buttonPanel` 不重叠、EditText 位于自定义视图内，COPY ALL / CLOSE / PASTE 三个按钮完整、不重叠、各 ≥48dp，再点 CLOSE 返回；从菜单进入“识别上下文（热词 / 术语）”，断言 SAVE / CANCEL / CLEAR SAVED 三按钮与自定义视图布局，再点 CANCEL 返回。结果行新增 `edit_dialog=checked context_dialog=checked`，`ui_actions=15`。自动断言现覆盖 9 个三按钮对话框中的 5 个（离线首启失败、引导 3/3、页面历史、编辑/粘贴、识别上下文）；其余 4 个（麦克风权限引导、WebView 兼容性、录音库含已保存录音时的三按钮、关于）仍未逐项自动断言，但均已统一调用按钮栏修复。脚本仍仅支持模拟器/`--avd`、清应用数据并临时改 `font_scale`、默认要求离线 AVD（`--allow-online` 可跳过首启断言）、恢复并 4s+sync+1s 回读，**不纳入默认 CI**。继续使用既有 Android Debug 证书（**不签发新证书**）；`android:debuggable=true`。`dist/` 保留 1.8.17、1.8.16…1.8.3 调试 APK；**不能覆盖安装正式版 1.7.0。** 详见下方“开发调试版”。

## 下载与安装

### 最新开发调试版（非正式签名）：1.8.30（versionCode 54）

> 2026-12-31：按用户决定**先不进行正式签名发布**，当前只提供开发调试 APK。正式签名待原发布密钥可用后再进行。调试包不能覆盖安装正式版 1.7.0。

| 项目 | 内容 |
|---|---|
| 调试 APK | [dist/TinyASR-Android-1.8.30-debug.apk](dist/TinyASR-Android-1.8.30-debug.apk)（1,109,972 字节 / 1.06 MiB） |
| SHA-256 | `b3a42ca4ffe11f62211197fe8d72d1919379806bf7088e22c91807173782c2ce` |
| 保留的调试版 | [1.8.29](dist/TinyASR-Android-1.8.29-debug.apk)（`41d50bef…`，保留用于 1.8.29→1.8.30 升级验证）、[1.8.28](dist/TinyASR-Android-1.8.28-debug.apk)（`7efc0de3…`，保留用于 1.8.28→1.8.29 升级验证）、[1.8.27](dist/TinyASR-Android-1.8.27-debug.apk)（`f7accd17…`，保留用于 1.8.27→1.8.28 升级验证）、[1.8.26](dist/TinyASR-Android-1.8.26-debug.apk)（`c97266c4…`，保留用于 1.8.26→1.8.27 升级验证）、[1.8.25](dist/TinyASR-Android-1.8.25-debug.apk)（`6fee6395…`，保留用于 1.8.25→1.8.26 升级验证）、[1.8.24](dist/TinyASR-Android-1.8.24-debug.apk)（`8c248fea…`，保留用于 1.8.24→1.8.25 升级验证）、[1.8.23](dist/TinyASR-Android-1.8.23-debug.apk)（`9954c711…`）、[1.8.22](dist/TinyASR-Android-1.8.22-debug.apk)（`a8fe5201…`）、[1.8.21](dist/TinyASR-Android-1.8.21-debug.apk)（`f1bd5d75…`）、[1.8.20](dist/TinyASR-Android-1.8.20-debug.apk)（`fc5b7c71…`）、[1.8.19](dist/TinyASR-Android-1.8.19-debug.apk)（`f0654145…`）、[1.8.18](dist/TinyASR-Android-1.8.18-debug.apk)（`28f67af4…`）、[1.8.17](dist/TinyASR-Android-1.8.17-debug.apk)（`18da0f0e…`）、[1.8.16](dist/TinyASR-Android-1.8.16-debug.apk)（`9eaa4191…`）、[1.8.15](dist/TinyASR-Android-1.8.15-debug.apk)（`72db11da…`）、[1.8.14](dist/TinyASR-Android-1.8.14-debug.apk)（`a6b0a49b…`）、[1.8.13](dist/TinyASR-Android-1.8.13-debug.apk)（`877c8223…`）、[1.8.12](dist/TinyASR-Android-1.8.12-debug.apk)（`499809c7…`）、[1.8.11](dist/TinyASR-Android-1.8.11-debug.apk)（`7a3efa66…`）、[1.8.10](dist/TinyASR-Android-1.8.10-debug.apk)（`f8e69e60…`）、[1.8.9](dist/TinyASR-Android-1.8.9-debug.apk)（`4b9557b3…`）、[1.8.8](dist/TinyASR-Android-1.8.8-debug.apk)（`7330cc28…`）、[1.8.7](dist/TinyASR-Android-1.8.7-debug.apk)（`6b691ce4…`）、[1.8.6](dist/TinyASR-Android-1.8.6-debug.apk)（`e76b075a…`）、[1.8.5](dist/TinyASR-Android-1.8.5-debug.apk)（`5abf0d6f…`）、[1.8.4](dist/TinyASR-Android-1.8.4-debug.apk)（`8d6902dd…`）、[1.8.3](dist/TinyASR-Android-1.8.3-debug.apk)（`a037e542…`） |
| 签名 / 调试标志 | Android Debug 调试证书 SHA-256 `35b3914b55b3c7ee465ea216d4ccb11f78f5c25cebba0cd25b1f9166707df36f`；`android:debuggable=true`（`aapt2 dump badging` 含 `application-debuggable`） |
| 安装提示 | 与正式版 1.7.0 签名证书不同，**不能 `adb install -r` 覆盖**；请先卸载旧版或使用独立测试设备（会清除应用本地数据）。首次安装后为正常调试包；1.8.28 调试版→1.8.29 调试版已实测可直接覆盖升级并保留 `firstInstallTime` 与 `settings.xml`（AVD 先以 `adb install -r -d` 回装 1.8.28 保留数据；此前 1.8.3→…→1.8.28 亦同）。1.8.29→1.8.30 同样沿用同一 Android Debug 证书，可保留应用数据覆盖安装。 |
| 发布产物边界 | 未生成 1.8.30（及 1.8.29/1.8.28/1.8.27/1.8.26/1.8.25/1.8.24/1.8.23/1.8.22/1.8.21/1.8.20/1.8.19/1.8.18/1.8.17/1.8.16/1.8.15/1.8.14/1.8.13/1.8.12/1.8.11/1.8.10/1.8.9/1.8.8/1.8.7/1.8.6/1.8.5/1.8.4/1.8.3）源码包与发布清单；`dist/` 的正式签名发布包仍为 1.7.0。不签发新证书。调试构建验证见 [TEST-REPORT.md](TEST-REPORT.md) 顶部。 |

### 最近已签名发布：1.7.0（versionCode 23）

| 项目 | 内容 |
|---|---|
| 安装包 | [dist/TinyASR-Android-1.7.0.apk](dist/TinyASR-Android-1.7.0.apk)（1,059,615 字节 / 1.01 MiB） |
| SHA-256 | `b77e05b6fcc1ccfbc36c19198edcd8dc3e00626529f3a1e8c71c6e9fe314a942` |
| 源码包 / 发布清单 | [dist/TinyASR-Android-1.7.0-source.zip](dist/TinyASR-Android-1.7.0-source.zip) / [dist/TinyASR-Android-1.7.0-release.json](dist/TinyASR-Android-1.7.0-release.json)（哈希与大小见发布清单） |
| 包名 / 签名 | `com.tinyasr.mobile`；v2+v3 签名；证书 SHA-256 `b2f7280033e7a71af466f9129d1d3188e5d1d2434ffaf0508fcaec12994f65c7`（与 1.1.x 相同，可直接覆盖升级并保留缓存、设置、已保存录音、时间轴、转写版本与识别上下文） |
| 系统要求 | Android 8.0+（minSdk 26，targetSdk 35）；系统 WebView 需支持 WebAssembly SIMD 与 `DecompressionStream`（Chromium/WebView 91+，建议 110+）；启动前会探测核心能力并给出升级指引 |

**安装步骤**

1. 下载 [APK](dist/TinyASR-Android-1.7.0.apk)，在系统提示中允许安装未知来源应用；或 `adb install -r dist/TinyASR-Android-1.7.0.apk`。
2. 首次打开保持联网：应用会自动下载并校验基础组件，状态变为“准备就绪”；也可在“模型缓存 → 导入离线模型”中选择本机官方 `.gz`/ZIP 文件离线准备。
3. 按三步引导了解模型下载、麦克风权限和隐私；首次录音时允许麦克风权限。默认可自动检测语种，也可手动选择语言。
4. 首次使用某种语言时将下载对应语言包；下载完成后即可离线使用。

> 本版本新增（1.7.0）：工程与自动化加固——GitHub Actions 托管 CI（Windows/Ubuntu 主机门禁、Ubuntu 临时密钥 APK 冒烟）、跨平台构建/门禁脚本、无 Gradle 的 Android Lint（`ci.ps1 -WithLint`，当前 **0 error / 0 warning**（1.8.10 清零；1.8.11 起 Ubuntu CI 增加固定版本 Semgrep 只报告 SAST））与固定校验的 CI 模型夹具下载器。应用功能与 v1.6.9 相同：离线模型导入、WebView 启动前能力预检与模拟器冒烟继续保留；JVM 仍为 **271 项**，`UiText` 仍为 579 条，发布工具单测 52 项，SPDX 62 个源码文件；页面、WASM、模型清单与 7 项权限未改。完整历史见 [CHANGELOG.md](CHANGELOG.md)，英文版见 [CHANGELOG_en.md](CHANGELOG_en.md)。

> **v1.8.2 验证构建（2026-12-30，暂未正式签名）**：源码版本已升至 **1.8.2（versionCode 26）**，`CHANGELOG`/`CHANGES`、隐私政策与验证文档已同步；包含 v1.8.0 的日志缓存/分页/脱敏、v1.8.1 的下载 ETA/行内重试/本地化缓存，以及 v1.8.2 的可选敏感模式（`FLAG_SECURE`）与旧版原始日志公共导出移除。JVM **312**、UiText **633**、SPDX **67**、源码包 **177** 条目，模拟器冒烟 **111 次 UI 操作**，Lint 0 error/41 warning；临时密钥验证构建通过完整门禁（`CI_OK version=1.8.2 (26) e2e=ok repro=identical release=ok`，APK **1,071,903 字节 / `29475e3f…`**，临时证书指纹 `9e822a3e…003f`，不可覆盖安装正式版）；WSL Ubuntu 22.04 以外部 SAPI WAV 夹具运行 Linux E2E 通过（`E2E_OK`）；截至 1.8.9，Ubuntu Piper 托管 E2E 已配置但尚未验证，macOS 仍未接入。正式签名发布尚未进行；当前可安装的正式包仍为 1.7.0，另见上方最新开发调试版（当前为 1.8.30）。详见 [TEST-REPORT.md](TEST-REPORT.md) 顶部。

## 快速上手

- **录音**：点击“● 开始录音”→ 说话 → “■ 停止”。结果逐句显示时间；点击时间或文字可从该处回放。
- **文件**：点击“选择音频/视频…”导入；或在相册/文件管理器中把文件“分享”给 TinyASR，应用会自动导入并转写。
- **使用结果**：底部“复制转写”复制全文；“编辑 / 粘贴”可粘贴或修改文本。
- **保存声音**：菜单 → 录音文件 → 保存本次录音；或在“录制与后台设置 → 录音文件设置”开启录音结束后自动保存。录音库中可播放、重命名、分享、导出、删除，或对已保存 WAV 重新转写。
- **字幕**：底部“时间轴”可复制带时间轴文本、导出当前片段 SRT/VTT、导出全部片段字幕 ZIP、导出合并 SRT，或分享字幕文本/文件。
- **热词**：菜单 → 识别上下文（热词 / 术语）；保存后对下一次识别生效，菜单会显示“已设置”。
- **页面转写历史**：菜单 → 页面转写历史（仅本机）；开启后自动保存最近 5 条转写记录，结果下方的历史面板可复制或填入当前结果。关闭后已有记录仍保留，菜单 → 清空历史（需二次确认）可删除全部记录；不保存音频。
- **下载管理**：底部“模型缓存”或菜单 → 下载与缓存；可暂停/继续/取消、按项删除、设置仅 Wi‑Fi 与缓存上限。下载期间切到后台，系统通知栏会显示进度。
- **离线模型**：底部“模型缓存”或菜单 → 下载与缓存 → “导入离线模型”，选择一个或多个官方 `.gz` 文件或含这些文件的 ZIP（根目录或单一顶层目录）。校验通过后写入私有模型缓存，无网络时也可使用；基础组件为 `silero_vad.onnx.gz`、`tinylid.bin.gz`、`tinypar.tpar.gz`，语言包按文件名对应语种。导入前请确保未在下载、空间与缓存限额充足；失败不会留下临时文件或污染已有有效缓存。
- **找不到文件选择器时**：Android 11+ 的 Manifest 已声明 `<queries>` 以发现系统选择器；部分精简或容器系统可能未提供文档选择器，此时页面会提示未找到系统文件选择器，应用无法读取本地 `/sdcard` 路径。可确认系统文档/文件提供者已启用，或改用联网下载模型。
- **WebView 兼容性**：应用启动时先运行本地能力探测；若系统 WebView 过旧或不可用，会显示缺失能力与可操作提示（重试 / 打开 WebView 设置 / 退出应用）。请通过系统更新 Android System WebView 或 Chrome。
- **界面语言**：菜单 → 界面语言（跟随系统 / 简体中文 / English）；选择后确认会重新加载界面与页面（当前页面未保存的转写文字会丢失），录音、重新转写或模型下载进行中时请先结束。
- **诊断**：菜单 → 诊断日志，可按关键词、`tag:`、`level:` 筛选并查看计数（多个条件用空格分隔并同时满足，如 `level:error tag:page-status`；不区分大小写），输入后稍候即可看到后台筛选结果；计数右侧点“刷新”可读取最新日志并保留当前搜索条件。“复制”只复制当前筛选结果；“下载诊断”生成 ZIP 到“下载/TinyASR/”或“分享诊断”交给其他应用（含 `report.txt`、`page-diagnostic.json`、`tinyasr.log`、`events.jsonl`，不受当前筛选影响，日志包含当前与上一滚动段）；确认框可勾选“脱敏导出”隐藏设备标识、系统属性及日志中的路径/文件名（默认不勾选；掩码为尽力而为）。“清空”会先要求确认，并同时清除滚动日志与结构化事件。求助时请附上诊断包，其中不含转写正文或音频。
- **通知权限**：菜单 → 录制与后台设置，可查看通知权限状态（已允许 / 未允许 / Android 12 及以下无需授权）；点按可申请权限或进入系统通知设置。

## 权限与隐私

**本应用只申请功能必需的权限，不申请存储、位置、通讯录、电话、短信或相机权限。**

| 权限 | 用途 | 说明 |
|---|---|---|
| `RECORD_AUDIO` | 实时录音转写 | 仅在点击“开始录音”时使用，可随时在系统设置撤销；拒绝后仍可尝试文件转写 |
| `INTERNET`、`ACCESS_NETWORK_STATE` | 下载模型/组件及判断网络 | 仅首次准备或新语种时联网；识别过程不联网 |
| `FOREGROUND_SERVICE`、`FOREGROUND_SERVICE_MICROPHONE` | 可选“后台继续录音”模式的前台服务 | 默认“切后台停止录音”不启动该服务 |
| `FOREGROUND_SERVICE_DATA_SYNC` | 下载模型期间的 `dataSync` 前台服务 | 用于系统通知栏显示下载进度、暂停/继续/取消下载 |
| `POST_NOTIFICATIONS` | Android 13+ 显示下载/录音通知 | 首次下载时请求；拒绝后下载仍继续，只是不显示通知 |

- **本机处理**：语音识别、转写、时间轴与字幕生成全部在本机完成，音频与转写文字不会上传；应用无账号、无广告、无统计或追踪 SDK。
- **界面语言（v1.6.1）**：应用读取系统语言以自动选择简体中文或 English 界面；手动选择仅保存在本机 SharedPreferences（`settings` 的 `ui_language`），不上传，不改变音频、转写或模型；切换语言会重新加载界面与页面。
- **离线模型导入与启动预检（v1.6.9）**：通过系统文件选择器选择的离线模型仅在本机校验并写入私有缓存，不联网、不上传；启动前能力探测只检查浏览器特性，不读取音频或转写正文。清单与 7 项权限未变（`AndroidManifest.xml` 仅增加 `<queries>` 以发现系统文件选择器，不新增权限）。
- **页面历史（v1.8.7，默认关闭）**：开启后仅在 WebView 本机 `localStorage`（`tinyasr.pageHistory.v1`）保存最近 5 条记录的时间、语种、文本与时间轴，**不保存音频**，不联网、不上传、不新增权限；关闭保留已有记录，菜单“清空历史”可删除。详见 [PRIVACY.md](PRIVACY.md)。
- **录音与导出**：默认不保存录音；只有点击“保存本次录音”或开启自动保存后，才以 WAV 写入应用私有目录并生成 `.json` 元数据。字幕/日志在您主动点击导出时写入公共“下载/TinyASR/”；录音导出在 Android 10+ 通过 MediaStore 写入“音乐/TinyASR/”，不新增存储权限。
- **诊断日志与诊断包**：仅在本机生成，包含设备/系统属性、WebView 版本、权限、下载、页面引擎状态（录音/音频统计、转写字数、恢复次数）、错误堆栈与 v1.6.4 结构化阶段事件（`events.jsonl`：启动就绪、模型下载/缓存/加载、首字延迟），不包含转写正文、录音音频、文件内容、位置或联系人；仅在您点击“下载诊断/复制/分享”时离开设备。v1.6.5 可在确认框勾选“脱敏导出”以隐藏设备标识、系统属性、UA、常见路径/文件名（尽力而为；默认不勾选，详细说明见 [PRIVACY.md](PRIVACY.md)）。
- **配置**：`allowBackup=false`、`usesCleartextTraffic=false`；WebView 启用 CSP、限制外部请求、关闭文件 URL 跨域/定位/表单保存，JS 桥仅保留必要方法并校验受信页面；复制文本在 Android 13+ 标记为敏感剪贴板内容。
- **彻底清除**：菜单中“清空已保存”可清除识别上下文，“页面转写历史 → 清空历史”可清除页面历史，“模型缓存”可清除模型，“诊断日志 → 清空”可清除日志与结构化事件；卸载应用会删除全部应用私有数据（已导出到公共目录或已分享出去的文件除外）。

完整说明见 [PRIVACY.md](PRIVACY.md)；第三方组件与数据许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 兼容性与已知限制

- **验证范围（1.8.30 开发调试版）**：1.8.30/54 为测试用调试包（**1,109,972 字节 / 1.06 MiB**，SHA-256 `b3a42ca4ffe11f62211197fe8d72d1919379806bf7088e22c91807173782c2ce`，复用既有 Android Debug 证书、非正式签名，**54 个条目**，`APK_CHECK_OK`）。本版将“编辑 / 粘贴”弹窗升级为“文本工具”：文本编辑区、不区分大小写的实时查找、匹配计数、全部匹配柔和高亮与当前匹配强调/选中、“上一个 / 下一个”循环、IME 搜索动作定位、保存为 TXT（`Download/TinyASR/tinyasr-transcript-yyyyMMdd-HHmmss.txt`，后台线程，日志不记正文，Android 8–9 回退应用专属外部 Downloads）与纯文本系统分享（`ACTION_SEND` `text/plain`，主题为文件名）；空文本保存/分享被拒绝，保留复制全部 / 粘贴 / 关闭。新增“录音时保持屏幕常亮”设置（默认开），录音中窗口设置 `FLAG_KEEP_SCREEN_ON`，关闭偏好或停止录音时清除。Java **29 个类 / 12,048 行**（`MainActivity.java` 5,445 行）；`UiText`/`tools/ui_i18n_en.json` **700** 条（新增 20、移除 3；`UiText.java` 757 行）；`TranscriptSearchTest` 24 项；`tools/android_font_scale_check.py` 2343 行（仅将标题期望扩为“Text tools / 文本工具”，**未自动断言新控件**）、`tools/android_smoke.py` 1235 行；`tools/web_i18n_en.json` 103 条、页面 144,096/143,791 字节、WASM/模型/7 项权限未改。最终源码在仓库与独立临时副本两次构建字节一致（1,109,972 字节 / SHA-256 同上）；JVM **375**、`PATCH_TEST_OK`（700 映射 / 692 个独立中文文案）、发布工具 52、模型夹具 17、`SPDX_OK files=78`、Android Lint 0/0（包装器 35）；最终 APK 的 `--serial --isolate-offline` 200% 字体检查通过：`FONT_SCALE_CHECK_OK ... main_buttons=4 menu_items=14 ... edit_dialog=checked ... ui_actions=80`，字体回读 1.0、网络恢复 `0/1/0`；`SMOKE_OK ... ui_actions=91`（font_scale=1.0、Android 15 AVD）。Android 15 ATD 手动实测：导入英文 TTS WAV 后查找 `test`（1 处）/`the`（2 处）、高亮、下一个循环 `Match 1→2→1` 与上一个回退；保存 TXT 得 97 字节完整转写并可从 `Download/TinyASR/` 拉取；分享拉起系统 IntentResolver；录音中 `dumpsys window` 可见 `KEEP_SCREEN_ON`，切换常亮偏好移除/恢复，停止录音清除；中文转写文本工具界面与 38 字文稿可见。早期手动交互、4 张菜单图与 2 张文本工具图在英文 CHANGELOG 修正前的同代码构建（`1bac7388…`）上完成；最终包 `b3a42ca4…` 补拍了 23/24 两张“录制与后台设置”截图，除包内 `CHANGELOG_en.md` 两处表述外与该构建相同，并已重新通过 `APK_CHECK_OK`、91 步冒烟与 200% 字体检查。**限制/未覆盖**：中文查询词受 `adb shell input text` 不支持 CJK 限制未在界面输入（由 JVM 中文用例覆盖）；空文本保存/分享保护仅代码审查；第三方分享接收方、Android 8–9 外部 Downloads 回退、真机锁屏常亮/录音与真实 IME 待验证；200% 字体下新文本工具控件未单独脚本断言或手测；未重跑 Chrome E2E、SAST、`--avd` 自启停、1.8.13 运行时检查；普通字体 24 张截图（8 张在最终 APK 复采，其余 16 张沿用 1.8.29）。实体真机 **71 项**（新增 D-U5～D-U7）与真实 TalkBack/小屏/分屏仍待验证。最近正式签名发布仍为 1.7.0（23）。
- **验证范围（1.8.29 开发调试版）**：1.8.29/53 为测试用调试包（**1,101,780 字节 / 1.05 MiB**，SHA-256 `41d50befd4660e6559372ba3d8675461b7f6ec2070d33f36a06e75d81db5eb15`，复用既有 Android Debug 证书、非正式签名，**54 个条目**，`APK_CHECK_OK`）。本版将原生菜单重做为圆角分组卡片：3 个分组标题（功能与数据 / 工具与隐私 / 界面与提示）、14 项双行条目（40dp 图标底 + 22dp accent 矢量图标、简洁标题、说明副标题、右侧箭头），宽度按最大窗口宽度 94% 与 560dp 上限自适应；菜单标题、底部“关闭”和 14 个动作索引不变。Java **28 个类 / 11,767 行**（`MainActivity.java` 5,238 行）；`UiText`/`tools/ui_i18n_en.json` 683 条（新增 21 条简洁标题/副标题/分组文案、移除 8 条旧长菜单标签；`UiText.java` 740 行）；`tools/android_font_scale_check.py` 2343 行、`tools/android_smoke.py` 1235 行；`tools/web_i18n_en.json` 103 条、页面 144,096/143,791 字节、WASM/模型/7 项权限未改。两次构建一致；JVM 351（`UiTextTest` 的隐私菜单断言已更新为新标签“隐私与安全”）、`PATCH_TEST_OK`、发布工具 52、模型夹具 17、`SPDX_OK files=76`、Lint 0/0（包装器 35）、`CI_OK version=1.8.29 (53)`、SAST（Semgrep 1.190.0、9 规则、73 文件、0 ERROR、2 条有意保留 WARNING：`MainActivity.java:693` 与 `:725`）。Windows SAPI E2E `E2E_OK`：英文 97 字/3 段、中文 38 字/2 段、`live-zh` 18、`live-en` 52、`live-saved` 29、长中文 26s 音频/92 字/5 段/27.2s；WSL Ubuntu 22.04 Piper E2E `E2E_OK`：英文 100 字/1 段、中文 38 字/2 段、`live-zh` 15、`live-en` 33、`live-saved` 33、长中文 25s 音频/105 字/6 段/26.2s。最终 APK 的 `--serial --isolate-offline` 200% 字体检查通过：`FONT_SCALE_CHECK_OK ... main_buttons=4 menu_items=14 ... theme_cycle=checked theme_persist=checked language_cycle=checked language_persist=checked adaptive_guide=checked ... ui_actions=80`，日志含 `menu top: 5/14 items fully visible`、`menu scroll: all 14/14 items fully visible at >=48dp across 3 section headers; CLOSE remained visible`（`visible_menu_items()` 以整行容器高度校验，而非标题 TextView 高度；`check_menu()` 收集 3 个分组标题并允许首屏 5 项），字体回读 1.0、网络恢复 `0/1/1`。普通字体 20 张新截图见 `docs/screenshots/`（含中文/English 菜单顶部与底部、深色主题；4 张菜单图在最终 `dist/` APK 上复采）。1.8.28/52→1.8.29/53 覆盖升级保留 `firstInstallTime=2026-12-31 09:12:15` 与 **261 字节** `settings.xml`（内容一致：`onboarded=true`、`theme_mode=auto`、`ui_language=auto`、`adaptive_guide_seen=true`）；`SMOKE_OK ... ui_actions=91`（font_scale=1.0、网络 `0/1/1`）。本版未重跑 `--avd` 自启停与独立冷启动检查（字体检查以既有 `emulator-5554` 的 `--serial` 模式完成；`docs/DEVELOPMENT.md` 截图表说明 20 张图由 AVD 采集）。**限制**：200% 字体检查仍为仅模拟器、破坏性、非默认 CI；自动断言覆盖 14 项/3 个分组标题/整行 ≥48dp，但未覆盖所有主题/语言组合下的菜单视觉像素对比；普通字体截图由手工/并发截屏流程采集，不是回归自动门禁；主题/语言真实切换不触发禁止保护分支、不改系统夜间/语言，持久化仅验证进程强制停止/重启；诊断下载/分享仅验证确认框并取消；9/9 三按钮、2 双按钮、2 诊断导出确认框、1 清理录音列表、1 语言单选框、1 许可列表、1 外观主题单选框与 1 分屏/折叠屏向导仍覆盖；1.8.13 运行时检查未重跑；实体真机 64 项、真实 TalkBack/小屏/分屏、Material 3、托管 CI/SAST 实际运行、macOS E2E 与 E-02 上游 i18n 化仍待。最近正式签名发布仍为 1.7.0（23）。
- **WebView 要求**：系统 WebView 需支持 WebAssembly SIMD 与 `DecompressionStream`（Chromium/WebView 91+，建议 110+）；启动前先探测 WebAssembly（Module/Instance/Memory/validate）、Worker、fetch/Response、Blob、TextDecoder、AudioContext、AudioWorkletNode/addModule、OfflineAudioContext 等必需能力，缺失时给出升级指引；`getUserMedia` 非必需（可回退原生 AudioRecord），SharedArrayBuffer/crossOriginIsolated 非必需（单线程回退）。
- **离线与模型**：首次使用及新语种可联网下载对应模型，也可通过“导入离线模型”提供本地官方文件（仅接受内置清单中的 41 个名称与对应大小/SHA-256）；38 个语言包合计约 1.26 GiB，全部就绪后可离线使用所有语言。在线下载仍只走 `hf-mirror.com` 与 `huggingface.co` 的固定 revision；均不可达时需自行添加可达镜像并重新发布。
- **界面语言**：界面仅提供简体中文与 English，其他系统语言统一回退 English；手动切换会重新加载界面与页面并丢失当前未保存的转写，录音、重新转写或下载进行中禁止切换。English 界面下内置的 `PRIVACY_en.md`、`CHANGELOG_en.md`、`CHANGES_en.md` 提供完整英文正文，简体中文界面显示对应中文版；GPL 与上游第三方通知保持英文原文；真机系统语言/区域与各厂商 ROM 行为待验证。
- **下载与通知的边界**：通知栏的暂停/继续/取消动作作用于**全部活动下载**，不能单独操作某一个任务；暂停期间保持上游连接，如网络中断/超时，继续可能失败并需重新发起（保留 `.part` 尽可能续传）；应用被强停/进程被杀会中断下载；Android 15 `dataSync` 前台服务有累计时长限制；通知权限被拒或系统设置关闭通知后不再显示通知。真实磁盘不足、后台/锁屏下载与拒绝通知权限的完整体验尚待真机确认。
- **首启失败页**：“重试”会重新加载页面，当前页面尚未保存的转写结果会丢失；该页用于首次准备或模型下载失败阶段。
- **识别上下文**：仅验证保存/读取、三条引擎路径调用和清空；热词/术语偏置对实际识别准确率的增益尚未量化，需用专名样本人工对比；修改仅对下一次录音/重放/文件转写生效。
- **长录音崩溃与连续提交（v1.6.2 应用 `overdue` 上限，v1.6.6 修复连续提交；待真机长录音复验）**：真机 1.6.2 诊断包显示，长中文录音可只显示 330 字未提交草稿、`paragraphs=0`、`timelineSegments=0`，日志无报错但 Worker 落后于实时；旧版 1.5.1/1.6.0 的 `RuntimeError: unreachable` / `pool::zeros` `capacity_overflow` / `rust_oom` 属于同一未提交区增长链条。v1.6.2 的 `overdue` 补丁限制了重解码等待（`tools/patches/tinyasr-session-overdue.patch`），但中文长句只有一个词片时 `commit` 仍无法冻结开放区；v1.6.6 追加 `tools/patches/tinyasr-session-commit.patch` 并重编 WASM，使未提交区约 20 秒内强制提交，保留页面出错停录、释放麦克风、保留文字与 Worker 重建。若仍遇到，请用 1.6.6 或更新版本的“下载诊断”导出 ZIP 并附设备型号、Android/WebView 版本、录音时长、是否持续说话及前后台状态；极慢设备仍可能因内存不足中止。
- **自动检测、脱敏与真机边界（v1.6.5）**：真实 TalkBack 服务走查、真机系统通知设置跳转、第三方接收应用读取分享/诊断 ZIP、真机 200%/小屏/横屏尚未验证（模拟器无 TalkBack/系统设置/接收应用）；真实麦克风的 `first_text` 首字延迟与检测优先的耗时/误判率因模拟器 `-no-audio` 未实测（检测优先由 Chrome 虚拟麦克风 WAV 注入验证，`first_text` 仅验证页面钩子与合成状态）；脱敏为模式匹配的尽力而为，非常规格式的厂商字段或自定义名称可能未被识别，日志细节也会减少；默认导出与引擎错误弹窗“下载诊断包”不脱敏；`events.jsonl` 在 v1.6.8 起合并当前与上一滚动段（更早的旧段在下次滚动时被覆盖）。v1.6.6 连续提交修复仅由桌面 Chrome 虚拟麦克风与回归 E2E 验证，真机长时间连续中文、后台/锁屏与 150% 字体尚待复测。
- **诊断日志保存与检索边界（v1.6.8）**：日志最多保留当前段 + 上一滚动段（每段约 2 MiB，超过后写新段；更早内容会被覆盖），清空（有确认）会同时删除两段日志与结构化事件；对话框是打开/刷新时的快照，录音等持续写日志时需点“刷新”。`previous exit marker` 只能在 Activity 正常 `onDestroy(isFinishing)` 时写入干净标记；无标记只表示上次进程未正常结束，不能区分强制停止、系统杀进程、原生崩溃或 ANR，原生崩溃仍需 `logcat -b crash`/系统日志。自动化覆盖 JVM 与模拟器实测；真实设备上的日志对话框布局、刷新/清空确认与长时滚动保留仍待真机复验。
- **离线导入边界（v1.6.9）**：仅接受官方原始 `.gz` 或 ZIP（根或单一顶层目录），不会解压/重打包模型，也不提供“导出离线包”；ZIP 需整包通过名称/路径/重复条目预检。校验与写入在后台线程进行，导入期间其他下载被拒绝、删除/清空缓存被拒绝；已有有效缓存跳过，损坏缓存仅在导入文件完整校验成功后替换。完整语言包较大（30–38 MiB），低端机校验/写入耗时仍待真机量化；ATD 镜像不含系统文件选择器，模拟器验证使用了临时测试选择器，真实设备仍待验证。
- **启动预检与冒烟边界（v1.6.9）**：预检在加载主页面之前运行（3 秒超时），不会读取音频/转写内容；无法在启动前逐项验证 SIMD 等所有引擎特性，若页面随后仍失败继续使用原有准备失败页/引擎恢复。真实旧 WebView 的负向对话框仅由策略单测覆盖；`android_smoke.py` 首版不覆盖模型下载与转写，且不进入默认六步 CI。
- **工程与 CI 边界（v1.7.0）**：首次托管运行（run [#9](https://github.com/rickqi/TinyASR/actions/runs/52721840366)，提交 `bcdf130…`）三个作业已通过；Windows 托管 E2E 依赖镜像中安装 Zira 与 Huihui SAPI 语音，本次因缺少而自动跳过并写 notice；Ubuntu 仅运行主机门禁（跳过 E2E）与临时密钥 APK 冒烟，不产出发布签名 APK；macOS 未验证。Android Lint 仅以 Error/Fatal 为阻断条件，41 条 Warning 当时待评估（已在 1.8.10 清零为 0/0）；本版未接入专用 SAST。CI 模型下载器依赖 `hf-mirror.com`/`huggingface.co` 与 GitHub 网络，离线环境需预先提供模型或 `-SkipE2e`。
- **页面历史边界（v1.8.7）**：历史仅保存在页面 WebView `localStorage`，清除应用数据或卸载应用会删除；关闭只停止新增并保留已有记录，只有“清空历史”才会删除；最多 5 条，文本上限 200,000 字符、时间轴上限 1,000 段，不保存音频。自动化已覆盖文件/实时保存、复制/填入、关闭保留、刷新恢复、清空与原生菜单流程；真实 TalkBack、200% 字体/小屏和系统剪贴板跨应用粘贴仍待实体设备验证。
- **发布制品边界（v1.6.7）**：
- 其他细节（可复现构建边界、模拟器无音频限制、导出回退、合并字幕偏移、版本与字符上限、第三方分享接收等）见 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)（“已知限制与验证边界”一节）。

## 构建与测试

**环境要求**：Windows PowerShell 5.1+ 或 PowerShell 7（Windows/Linux/macOS）、JDK 17+、Android SDK `platforms;android-35` + `build-tools;35.0.0`、Python 3；Android Lint 需要 SDK `cmdline-tools;latest`（提供独立 `lint`）。Node.js（可选，用于页面脚本语法检查）；主机 E2E 需要 Playwright 与 Chrome、官方模型目录，Windows 上可自动合成 TTS 测试音频，Linux 需通过 `--en-wav/--zh-wav` 提供 16 kHz 单声道 WAV。本项目无 Gradle 构建，直接使用 `aapt2`、`javac`、`d8`、`zipalign`、`apksigner` 与独立 `lint`。已实测 Windows PowerShell 5.1 与 WSL Linux 上的 PowerShell 7（主机门禁、临时密钥 APK 构建）；macOS 未实测。

```powershell
# 需签名的构建：密钥与口令只通过环境变量或参数提供，切勿写入仓库
$env:TINYASR_KS_PATH = '<密钥库路径>'
$env:TINYASR_KS_PASS = '<密钥库口令>'
$env:TINYASR_KEY_ALIAS = '<密钥别名，默认 tinyasr>'

# Windows 一条命令跑完整发布门禁：页面补丁契约 → JVM 375 项 + 模型清单 → Chrome E2E → 构建 → 二次构建比对 → APK 校验 → Android Lint → 模拟器冒烟 → SPDX/源码包/发布清单
powershell -NoProfile -ExecutionPolicy Bypass -File tools\ci.ps1 -CheckRepro -WithLint -SmokeAvd tinyasr_test

# PowerShell 7：Linux（WSL Ubuntu 22.04 已实测主机门禁与临时密钥 APK 构建）
# -SkipE2e 因 Linux 默认无 SAPI 合成音频；可用 --en-wav/--zh-wav 指定 WAV 后单独运行 E2E
pwsh -NoProfile -File tools/ci.ps1 -SkipE2e -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint
pwsh -NoProfile -File build-apk.ps1

# 模型夹具（按清单校验大小/SHA-256；也可直接用已有官方模型目录）
python tools\fetch_ci_models.py --dest "$env:TEMP\tinyasr-models"

# 或分步执行（Windows 示例）
python tools\test_web_patch.py
powershell -NoProfile -ExecutionPolicy Bypass -File tools\run-java-tests.ps1
python tools\e2e_web_test.py
powershell -NoProfile -ExecutionPolicy Bypass -File build-apk.ps1
python tools\check_apk.py --apk dist\TinyASR-Android-1.7.0.apk --root . --version-name 1.7.0 --version-code 23
python tools\test_android_lint.py
python tools\android_lint.py --root . --sdk "$env:ANDROID_HOME"
python tools\test_fetch_ci_models.py
python tools\android_smoke.py --apk dist\TinyASR-Android-1.7.0.apk --avd tinyasr_test --sdk "$env:ANDROID_HOME"
python tools\test_release_artifacts.py
python tools\release_artifacts.py --root .
```

- 上述命令行中的 `1.7.0`/`1.7.0 (23)` 为当前已签名正式发布包的示例；**默认构建版本已升至 1.8.30 / versionCode 54**。`-CheckRepro` 在同机同工具链同签名密钥下验证两次构建 5 个阶段与最终 APK 字节一致。正式发布第 6 步同时产出 `-source.zip` 与 `-release.json`（当前正式发布 1.7.0：APK 1,059,615 字节 / `b77e05b6…`，源码包 172 条目、SPDX 62 个源码文件、发布工具 52 项）；为避免包内文档自引用，源码包与发布清单自身的哈希只写入发布清单，不写入源码包内文档。
- **开发调试构建（非正式签名）**：设置独立调试密钥库环境变量后运行 `powershell -NoProfile -ExecutionPolicy Bypass -File build-apk.ps1 -Debuggable`（默认 1.8.30/54），输出 `dist/TinyASR-Android-1.8.30-debug.apk`。该开关会追加 `aapt2 link --debug-mode`，使 `android:debuggable=true`；**绝不能使用原发布密钥进行可调试构建**。按 2026-12-31 用户规则，**每个版本递增后都生成并保留一份 `<version>-debug.apk` 与 `.sha256`**，复用既有 Android Debug 证书、不签发新证书，只用于测试。1.8.30 调试包在仓库与独立临时副本两次构建一致（1,109,972 字节 / 1.06 MiB / `b3a42ca4ffe11f62211197fe8d72d1919379806bf7088e22c91807173782c2ce`，Debug 证书 `35b3914b…`，54 条目），通过 `APK_CHECK_OK`、JVM **375**（`TranscriptSearchTest` 24）、`PATCH_TEST_OK`（700 native 映射、692 个独立中文文案；页面 144,096/143,791 字节未改）、发布工具 52、模型夹具 17、`SPDX_OK files=78`、Android Lint 0 error / 0 warning（包装器 35）、`FONT_SCALE_CHECK_OK ... main_buttons=4 menu_items=14 ... ui_actions=80`（最终 1.8.30 APK、`--serial --isolate-offline`，字体恢复 1.0、网络 `0/1/0`）与 `SMOKE_OK ... ui_actions=91`（Android 15 AVD）；普通字体 24 张截图见 `docs/screenshots/`（8 张在最终 `dist/` APK 复采：4 张菜单图、2 张文本工具图与 2 张“录制与后台设置”图；其余 16 张沿用 1.8.29）。上一版 1.8.29 调试包（1,101,780 字节 / `41d50bef…`）历史通过 `APK_CHECK_OK`、JVM 351、`PATCH_TEST_OK`（683 映射）、`SPDX_OK files=76`、Lint 0/0、`FONT_SCALE_OK`（`ui_actions=80`）、`SMOKE_OK ui_actions=91`、Windows SAPI 与 WSL Piper E2E；`build/verification/DEBUG-1.8.29-README.txt` 仅作历史记录。本版未运行完整 `ci.ps1`（未重跑 Chrome E2E、SAST、源码包；页面、WASM 与模型未改），也未重跑 `--avd` 自启停、独立冷启动检查或 1.8.13 破坏性运行时检查。调试包不生成发布源码包/发布清单，也不能覆盖安装正式版 1.7.0。
- **GitHub Actions 托管 CI（v1.7.0）**：`.github/workflows/ci.yml` 的 `host` 作业在 `windows-latest` 与 `ubuntu-latest` 上运行模型夹具下载、CI 辅助工具单测及 `tools/ci.ps1 -SkipBuild -SkipApkCheck -SkipReleaseArtifacts -WithLint`（Windows 为 `tts: sapi`，仅当 Zira+Huihui 语音都存在时运行 E2E；Ubuntu 自 1.8.9 起为 `tts: piper`，安装固定版本 `piper-tts==1.9.3`、`transformers==5.13.0`、`sentence-stream==1.4.0`、`unicode-rbnf==2.5.2`，缓存 `~/tinyasr-tts` 后运行 E2E；macOS 未接入）；`apk-smoke` 在 Ubuntu 上用临时测试密钥构建 APK 并调用 `check_apk.py --cert-sha256` 校验，不使用发布密钥、不上传 APK。工作流权限为只读且不需要 Secret；首次托管运行（run [#9](https://github.com/rickqi/TinyASR/actions/runs/52721840366)，2026-12-30，提交 `bcdf130…`）三个作业均通过：Windows/Ubuntu host（Windows 因 runner 无 Zira+Huihui 语音跳过 E2E；Ubuntu 跳过 E2E）与 Ubuntu apk-smoke（临时测试密钥构建 + check_apk 校验，约 35 秒）；实际记录见 [Actions 运行记录](https://github.com/rickqi/TinyASR/actions/workflows/ci.yml) 与 [TEST-REPORT.md](TEST-REPORT.md)。1.8.9 已把工作流更新为 Ubuntu Piper + Windows SAPI 条件矩阵；1.8.11 起 Ubuntu `host` 作业还安装 `semgrep==1.190.0`、运行 `python tools/sast_scan.py --out build/sast`（只报告）并上传 `sast-ubuntu-latest` artifact，Windows 跳过。本机通过 YAML 解析、WSL 自动 Piper E2E 与本地 SAST 扫描；托管运行结果待推送后确认。
- **Android Lint（v1.7.0）**：`tools/android_lint.py` 在无 Gradle 工程上通过临时 manifest 注入 minSdk 26/targetSdk 35，使用 SDK 独立 `lint` 分析源码、资源与平台 jar；Error/Fatal 失败、Warning 报告。`ci.ps1 -WithLint` 先运行 35 项包装器单测再运行 lint；报告写入 `build/lint/lint-results.txt` 与 `.xml`。当前 0 error / 0 warning（1.8.10 清零；v1.7.0 基线 41 条 warning 的明细见 `TEST-REPORT.md` §v1.7.0）。`-WithLint` 仍为可选，不改变默认六步。
- `prepare_web_assets.py` 默认从本仓库同级的 `tinyasr/web` 读取上游页面与单线程 WASM（也可用 `--src/--out` 指定）；当前 WASM 由同级 `tinyasr/src/session.rs` 依次应用 `tools/patches/tinyasr-session-overdue.patch`（v1.6.2）与 `tools/patches/tinyasr-session-commit.patch`（v1.6.6）后，用 `web/build.sh` 的单线程命令重编（仅 `tinyasr.wasm` 与 `tinyasr-relaxed.wasm`；`tinyasr-mt*` 未改）。`ci.ps1` 默认从同级 `tinyasr/models` 取模型（`-ModelsDir` 可覆盖；无模型时 `-SkipE2e`），并从同级 `tinyasr` 收集源码包所需的上游源码快照（`-UpstreamDir` 可覆盖；`-SkipReleaseArtifacts` 可跳过第 6 步，需自行保证发布合规检查）。页面补丁规则与契约测试需与上游版本同步维护，详见 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)。
- 签名密钥已移出仓库；请把密钥与口令保存在密码管理器或 CI Secret 中。构建脚本会把 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`CHANGES.md`、`PRIVACY.md`、`CHANGELOG.md` 及其英文版 `*_en.md` 同步进 APK 的 `assets/licenses/`。`tools/release_artifacts.py` 会为源码包写入 `SOURCE-README.md` 与 `SOURCE-MANIFEST.sha256`，并核验全部自有源码的 SPDX 头与发布清单。源码包同时纳入 `.github/workflows/ci.yml` 与 `AGENTS.md`。

## 开发与贡献

- 维护者与编码代理开始修改前请阅读 [AGENTS.md](AGENTS.md)：其中列出构建/测试命令、必须保留的约束、版本发布与文档同步流程，以及未验证项的报告要求。
- 架构、页面补丁、WASM 重建、模型下载与限制详见 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)；验证记录与历史哈希见 [TEST-REPORT.md](TEST-REPORT.md)。
- **仓库对象格式**：本仓库使用 Git SHA-256（commit 为 64 位十六进制），请使用 Git 2.29+ 操作。托管 CI 不通过 `actions/checkout` 按提交 SHA 拉取，而是用按 `GITHUB_REF` 的内联 `git fetch` 重试并校验 `GITHUB_SHA`（原因与细节见 [AGENTS.md](AGENTS.md)）。
- 托管 CI 为 [.github/workflows/ci.yml](.github/workflows/ci.yml)：在 push/PR 时运行 Windows/Ubuntu 主机门禁与 Ubuntu 临时密钥 APK 冒烟，不需要仓库 Secret；发布签名仍需本地密钥。提交前至少运行相关测试并同步文档计数，不要提交密钥、模型权重、TTS 语音样例、`build/` 或 `dist/old/`。

## 项目文档

| 文档 | 内容 |
|---|---|
| [AGENTS.md](AGENTS.md) | 维护者/编码代理指南：目录、常用命令、硬性约束、发布流程、CI 与证据记录规则 |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | 架构与源码结构、WASM 长录音补丁与重建、引擎出错恢复、诊断包、Web 补丁与英文页面生成、界面语言检测、模型下载与校验、下载通知、安全实现、发布门禁、完整限制与截图说明 |
| [CHANGELOG.md](CHANGELOG.md) / [CHANGELOG_en.md](CHANGELOG_en.md) | 全部版本更新日志（应用内“功能与更新 → 版本更新信息”按界面语言离线查看对应版本） |
| [PRIVACY.md](PRIVACY.md) / [PRIVACY_en.md](PRIVACY_en.md) | 隐私政策（本地处理、权限、数据、日志与删除；中英文版本） |
| [DEVICE-VALIDATION.md](DEVICE-VALIDATION.md) | 真机验证清单（71 项，含 v1.6.1 界面语言 5 项、v1.6.2 长录音/诊断包 5 项、v1.6.3 无障碍/诊断 5 项、v1.6.6/1.6.7 连续提交复验、v1.6.8 日志保存/检索、v1.8.30 文本工具/常亮 3 项与 v1.6.9 离线导入/WebView 预检验证说明，当前均待实体设备执行） |
| [TEST-REPORT.md](TEST-REPORT.md) | 构建、自动化测试、模拟器验证记录与最终校验和（含历史版本） |
| [OPTIMIZATION-PLAN.md](OPTIMIZATION-PLAN.md) | 代码审计与实施状态台账、后续路线 |
| [CHANGES.md](CHANGES.md) / [CHANGES_en.md](CHANGES_en.md) | 对上游 Web 页面的修改说明（GPLv3 §5(a)；中英文版本） |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | 第三方组件、模型与数据许可通知 |
| [LICENSE](LICENSE) | GPL-3.0-or-later 许可文本 |

## 许可与声明

- 本项目及新增代码以 **GPL-3.0-or-later** 发布；v1.6.7 起全部自有 Java/Python/PowerShell 源码带 SPDX 许可头与版权行。上游 TinyASR 引擎、网页演示与模型适用 GPL-3.0-or-later（见 [LICENSE](LICENSE) 与上游仓库）。
- 每次发布由第 6 步门禁自动生成 `dist/TinyASR-Android-<version>-source.zip`（含 Android 工程与已打补丁的上游引擎源码快照，不含模型与签名密钥）与 `dist/TinyASR-Android-<version>-release.json`（记录 APK、源码包、WASM、页面、模型清单与补丁的 SHA-256）。
- Silero VAD、Whisper-tiny encoder 为 MIT；YODAS v3 为 CC BY 3.0；完整署名与通知见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
- 本仓库包含生成当前 APK 的完整对应源码与构建脚本；若向他人分发 APK，请同时提供对应源码/源码获取方式以及本许可与通知文档。
- 本应用为**非官方**开源客户端，与 Telegram、dkaraush 及 TinyASR 上游作者无隶属、赞助或背书关系；未使用 Telegram 名称或 Logo。软件按 GPL 条款“按现状”提供，不附带任何担保。
