# 第三方组件与许可通知（THIRD-PARTY NOTICES）

本应用（TinyASR 语音转写 Android 版）是 **非官方** 的 GPL-3.0-or-later 衍生作品，基于 dkaraush/tinyasr。以下列出分发内容涉及的第三方组件、数据与许可；完整许可证文本亦随应用提供。

## 1. TinyASR 引擎、模型与 Web 演示页

- 项目：tinyasr（https://github.com/dkaraush/tinyasr），本次基于提交 `39021c5`（main，2026-12-23 前）
- 模型：TelegramMessenger/TinyASR（https://huggingface.co/TelegramMessenger/TinyASR），固定 revision `fd84d0d9d53869464859e521b7e783ddae89f056`
- 许可：**GNU General Public License v3.0 or later（GPL-3.0-or-later）**；库代码与 `models/` 模型文件均适用
- 版权：归上游 tinyasr 作者及贡献者所有
- 本应用打包了上游未修改的 `tinyasr.wasm`、`tinyasr-relaxed.wasm`（由上游 `web/` 目录提供），并基于上游 `web/index.html` 生成了修改版页面（详见 `CHANGES.md`）
- 上游完整许可文本见 `tinyasr-LICENSE.txt`；上游 README 见 `tinyasr-README.md`

## 2. Silero VAD

- 组件：语音活动检测（VAD）模型 `silero_vad.onnx`（在应用内通过 WebAssembly 引擎加载）
- 项目：https://github.com/snakers4/silero-vad
- 许可：**MIT License**
- 版权：Copyright (c) Silero Team

## 3. OpenAI Whisper（Whisper-tiny encoder）

- 用途：上游 `tinylid` 语种识别模型基于 4-bit 量化的 Whisper-tiny encoder（据上游 README 及源码说明）
- 项目：https://github.com/openai/whisper
- 许可：**MIT License**
- 版权：Copyright (c) 2022 OpenAI

### MIT License（适用于 Silero VAD 与 OpenAI Whisper）

```
MIT License

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 4. lvdou-tts（实验性离线中文朗读）

- 组件：最小离线中文 TTS 引擎与权重：`engine.js`（改编自上游 `web/js/engine.js`，MIT）；`lvdou.wasm` 16,114 字节（上游 `src/lvdou.cpp` 构建）、`lvdou.lvd` 89,163 字节（语音模型）、`g2p.wasm` 18,225 字节与 `g2p-dict.zg2u` 50,204 字节（G2P 运行时与词库），随 APK 的 `assets/web/tts/` 分发；`tools/read-aloud.js` 对应的页面 UI 脚本 `assets/web/tts/read-aloud.js` 为本项目新增，按 GPL-3.0-or-later 发布。
- 项目：https://github.com/di404/lvdou-tts，commit `2f427a5bcfcb6b857290e76d648d9ec1ae8505b8`；作者 di404。
- 许可：上游源码与文档为 MIT（Copyright (c) 2026-2027 di404），完整文本随应用提供为 `lvdou-MIT-LICENSE.txt`。语音模型 `lvdou.lvd`、G2P 运行时/词库 `g2p.wasm`/`g2p-dict.zg2u` **不属于 MIT 授权范围**：语音模型基于 DataBaker BZNSYP（CSMSC）语料训练，该语料仅限非商业用途；G2P 模型使用 BZNSYP 文本/拼音标注与 pypinyin 词典。按上游 `MODEL_LICENSE.md`（随应用提供为 `lvdou-MODEL-LICENSE.md`），在作者有权授权的范围内，这些模型可用于非商业用途、可修改及再分发，但须保留本说明、来源声明与相关第三方许可；商业使用须另行确认权利与授权。该模型许可不改变本项目自有代码的 GPL-3.0-or-later 许可，但再分发包含这些权重的 APK 时必须遵守上述非商业与署名限制。
- 说明：实验性离线朗读仅在设备 WebView 内存中把中文转写文本合成为 24 kHz PCM 并经 WebAudio 播放，不联网、不上传、不保存音频、不新增权限；G2P 为词典/规则方案，可能误读多音字或专有名词、跳过未登录字符，音质与自然度未经第三方主观评测；具体声明见 `lvdou-NOTICE.md` 与本项目 `THIRD_PARTY_NOTICES.md`。

## 5. Kanti Tiny（实验性离线英文朗读）

- 组件：Kanti Tiny 1.0.4 英文 TTS（英语、单女声、约 556,153 参数、24 kHz、Apache-2.0）。随 APK 以未修改形式打包官方 npm 包 `kanti-tts@1.0.4` 的三个文件：`assets/web/tts/kanti/index.js`（1,906 字节）、`core.js`（3,939 字节）、`voice.js`（559,591 字节，内嵌官方 worker 与 scalar/SIMD/relaxed SIMD 三档压缩 WASM/权重）；本项目新增页面适配层 `assets/web/tts/kanti-client.js`（2,905 字节，GPL-3.0-or-later）只调用官方 `say()`，不修改上游代码。
- 项目：https://github.com/kantiai/kanti-tts （npm `kanti-tts@1.0.4`），commit `70a6d6342f0a8f19655e18e04bbc768c529ebca4`；版权 Copyright 2026 Kanti AI（https://kantiai.com）。
- 许可：官方代码、权重与文档为 **Apache License 2.0**；完整文本随应用提供为 `assets/licenses/kanti-LICENSE.txt`。官方 `NOTICE` 以 `assets/licenses/kanti-NOTICE.txt` 原样保留；官方要求随每个副本提供 `CMUDICT-LICENSE`，已作为 `assets/licenses/kanti-CMUDICT-LICENSE.txt` 打包。
- 词典与训练来源（据官方 `NOTICE`）：发音词典由 CMU Pronouncing Dictionary 制作（Copyright (C) 1993-2015 Carnegie Mellon University；许可文本见 `kanti-CMUDICT-LICENSE.txt`）；语音训练使用 Ming-3.0-tts-0.5B（MIT，Copyright (c) 2025 inclusionAI）生成的语音，并以 Kokoro 82M（Apache-2.0）辅助对齐训练片段；二者代码与权重均不随本应用分发。WebAssembly SIMD 浏览器内核改编自 Warp（warp-tts，Copyright 2026 Chuanqi Sun，Apache-2.0）。据官方 README，Kanti 名称与标志不在 Apache-2.0 授权范围内，此处仅作事实性署名。
- 说明：实验性离线朗读仅在设备 WebView 内存中把符合英文路由的转写文本合成为 24 kHz PCM 并经 WebAudio 播放，不联网、不上传、不保存音频、不新增权限；G2P 为词典/规则方案，官方说明生僻词与生僻人名可能误读（本项目未做主观听感评测）。与第 4 节 lvdou-tts 不同，Kanti Tiny 的代码、权重与文档为 Apache-2.0（非商业限制不适用于 Kanti Tiny）；CMUdict 声明仍须随副本保留。

## 6. YODAS v3 训练数据（署名）

- 数据集：YODAS v3（https://huggingface.co/datasets/espnet/yodas3），由 ESPnet 维护
- 许可：**Creative Commons Attribution 3.0（CC BY 3.0）** — https://creativecommons.org/licenses/by/3.0/
- 说明：据上游 README，TinyASR 模型主要使用 YODAS v3（以 Creative Commons 许可发布的 YouTube 音频语料）训练；上游提示逐来源署名信息见数据集卡片。本应用未对训练数据做修改，仅分发上游模型，并按上游要求保留署名。
- 版权/署名：ESPnet / YODAS v3 贡献者

## 7. 其他上游署名

- 乌兹别克语（Uzbek）模型：与 kotib.ai（https://kotib.ai/）合作训练；数据集采集与基准测试由 kotib.ai 参与贡献（据上游 README）。
- 其他语言模型与数据来源的归属以上游 README 和 Hugging Face 模型卡为准。

## 8. 系统组件与未打包内容

- 应用依赖设备系统提供的 Android System WebView / Chromium 运行 WebAssembly 页面；该组件不随本 APK 分发，受其自身开源许可（BSD 等）约束。
- 本应用未集成任何第三方广告、统计、分析或登录 SDK。
- 应用图标与原生壳代码为本项目原创（以 GPL-3.0-or-later 发布）。
- 早期测试目录中的 TTS 音频样例已从仓库移除；E2E 测试如需合成语音，由运行环境在本地临时生成，不随应用或源码分发。v1.8.31 的实验性朗读随 APK 分发的是上述 `assets/web/tts/` 微型模型权重与运行时（非音频样例），受独立的非商业模型许可约束。

## 9. 如何获取对应源码与更多许可信息

- 上游 tinyasr：https://github.com/dkaraush/tinyasr（提交 `39021c5`，含引擎、Web 演示页、构建脚本与模型导出说明）
- 上游模型：https://huggingface.co/TelegramMessenger/TinyASR（revision `fd84d0d9d53869464859e521b7e783ddae89f056`）
- 本应用源码与构建脚本位于项目目录（`app/src/main`、`tools/`、`build-apk.ps1`），并在与 APK 一并分发时提供。任何再分发本 APK 的行为也应遵守上述 GPL-3.0-or-later、MIT、CC BY 3.0 与 lvdou-tts 模型非商业条款。
