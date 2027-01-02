# lvdou-tts attribution and licensing notice

Experimental offline Chinese read-aloud uses the minimal lvdou-tts engine and bundled weights:

- Upstream project: https://github.com/di404/lvdou-tts (commit 2f427a5bcfcb6b857290e76d648d9ec1ae8505b8)
- Upstream author: di404; Copyright (c) 2026-2027 di404
- MIT-licensed parts: the upstream LICENSE covers source and related documentation; `engine.js` here is adapted from upstream `web/js/engine.js` and `lvdou.wasm` is the upstream build of `src/lvdou.cpp`. Full MIT text: `lvdou-MIT-LICENSE.txt`.
- Not covered by the MIT License: voice model `lvdou.lvd`, G2P runtime `g2p.wasm` and G2P dictionary `g2p-dict.zg2u` (upstream `web/models/lvdou.lvd`, `web/models/g2p-dict.zg2u`, and the zhima-tts G2P runtime). The voice model was trained on DataBaker BZNSYP (CSMSC), which is provided for non-commercial use; the G2P model uses BZNSYP text/pronunciation data and the pypinyin dictionary. To the extent of the upstream author's rights, non-commercial use, modification and redistribution of these models are permitted with this notice and attribution retained. Commercial use requires separate clearance from the relevant rights holders; see `lvdou-MODEL-LICENSE.md`.
- The G2P is dictionary/rule based and may misread rare or polyphonic words; unsupported characters may be skipped. This feature is experimental and local-only: it synthesizes Chinese transcript text in the device WebView and plays it through WebAudio without network access or new Android permissions.
- Bundled runtime asset sizes (bytes): lvdou.wasm 16114, lvdou.lvd 89163, g2p.wasm 18225, g2p-dict.zg2u 50204; total 173706.
