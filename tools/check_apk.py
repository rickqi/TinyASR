#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Release gate for a built TinyASR APK (v1.4.3).

Verifies, without a device:
  - package name / versionName / versionCode (aapt2 dump badging)
  - exact permission set (any change must be an explicit edit here + in the docs)
  - RecordingProvider present with authority/exported/grant flags (aapt2 xmltree)
  - v2 + v3 signatures valid, expected signing certificate, zipalign 4-byte page alignment
  - ZIP entries: no bundled ASR models; the experimental tiny TTS runtime assets
    (lvdou-tts under assets/web/tts, non-commercial weights; Kanti Tiny under
    assets/web/tts/kanti, Apache-2.0) and their notices/licenses are present
  - classes.dex contains the expected classes
  - packaged page/manifest/licenses are byte-identical to the repository sources
  - boot CHANGELOG current-version line matches versionName / versionCode

Prints "APK_CHECK_OK ..." and exits 0 when everything passes.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import zipfile

ROOT_DEFAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGE = "com.tinyasr.mobile"
CERT_SHA256 = "b2f7280033e7a71af466f9129d1d3188e5d1d2434ffaf0508fcaec12994f65c7"
EXPECTED_PERMISSIONS = {
    "android.permission.INTERNET",
    "android.permission.ACCESS_NETWORK_STATE",
    "android.permission.RECORD_AUDIO",
    "android.permission.FOREGROUND_SERVICE",
    "android.permission.FOREGROUND_SERVICE_MICROPHONE",
    "android.permission.FOREGROUND_SERVICE_DATA_SYNC",
    "android.permission.POST_NOTIFICATIONS",
}
MODEL_EXTS = (".tzf", ".gz", ".onnx", ".bin", ".tpar")
REQUIRED_CLASSES = [
    "MainActivity", "WebAssetServer", "RecordingStore", "RecordingProvider",
    "SubtitleFormatter", "RecordingNaming", "ResumePlanner", "QuotaPlanner",
    "PcmResampler", "NativeMic", "BackgroundRecordingService", "DownloadService", "AppSettings",
    "AllowedModels", "DiagLog", "DiagLogPolicy", "DiagLogQueue", "DiagLogReader",
    "UiText", "UiLocale", "DiagnosticPack", "DiagnosticRedactor", "LogFilter",
    "OfflineImportPolicy", "OfflineModelImporter", "WebViewCapabilityPolicy",
]
REQUIRED_ASSETS = [
    "assets/web/index.html", "assets/web/index_en.html", "assets/web/capability.html",
    "assets/web/tinyasr.wasm", "assets/web/tinyasr-relaxed.wasm",
    "assets/web/tts/engine.js", "assets/web/tts/kanti-client.js", "assets/web/tts/read-aloud.js",
    "assets/web/tts/lvdou.wasm", "assets/web/tts/g2p.wasm",
    "assets/web/tts/lvdou.lvd", "assets/web/tts/g2p-dict.zg2u",
    "assets/web/tts/kanti/index.js", "assets/web/tts/kanti/core.js", "assets/web/tts/kanti/voice.js",
    "assets/model-manifest.json", "assets/licenses/CHANGELOG.md", "assets/licenses/PRIVACY.md",
    "assets/licenses/CHANGES.md", "assets/licenses/THIRD_PARTY_NOTICES.md",
    "assets/licenses/tinyasr-LICENSE.txt", "assets/licenses/CHANGELOG_en.md",
    "assets/licenses/PRIVACY_en.md", "assets/licenses/CHANGES_en.md",
    "assets/licenses/lvdou-MIT-LICENSE.txt", "assets/licenses/lvdou-MODEL-LICENSE.md",
    "assets/licenses/lvdou-NOTICE.md",
    "assets/licenses/kanti-LICENSE.txt", "assets/licenses/kanti-NOTICE.txt",
    "assets/licenses/kanti-CMUDICT-LICENSE.txt",
]
DOC_MAP = [
    ("CHANGELOG.md", "assets/licenses/CHANGELOG.md"),
    ("PRIVACY.md", "assets/licenses/PRIVACY.md"),
    ("CHANGES.md", "assets/licenses/CHANGES.md"),
    ("CHANGELOG_en.md", "assets/licenses/CHANGELOG_en.md"),
    ("PRIVACY_en.md", "assets/licenses/PRIVACY_en.md"),
    ("CHANGES_en.md", "assets/licenses/CHANGES_en.md"),
    ("THIRD_PARTY_NOTICES.md", "assets/licenses/THIRD_PARTY_NOTICES.md"),
    ("LICENSE", "assets/licenses/tinyasr-LICENSE.txt"),
]
PAGE_MARKERS = [
    "__tinyasrGetPlainText", "__tinyasrGetTextEncoded", "__tinyasrStartWavPrep",
    "__tinyasrWavChunk", "__tinyasrRecordingMeta", "__tinyasrImportSharedFile",
    "__tinyasrNativeStopRecording", "__tinyasrGetTimelineEncoded",
    "__tinyasrRecordingTimelineEncoded", "__tinyasrTimelineData",
    "__tinyasrDiagEvent", 'phase: "first_text"', 'phase: "model_loaded"',
    "also after resizes or manual scrolls",
    'src="tts/engine.js"', 'src="tts/kanti-client.js"', 'src="tts/read-aloud.js"',
]
OLD_PERMISSION_CHECK_NOTE = "If a permission is added/removed, update EXPECTED_PERMISSIONS here and the docs/PRIVACY.md."


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    out = (r.stdout or b"") + (r.stderr or b"")
    return r.returncode, out.decode("utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apk", required=True)
    ap.add_argument("--root", default=ROOT_DEFAULT)
    ap.add_argument("--sdk", default=os.environ.get("ANDROID_HOME") or r"D:\tools\android-sdk")
    ap.add_argument("--build-tools", default=None, help="build-tools dir (default: <sdk>/build-tools/35.0.0)")
    ap.add_argument("--version-name", default=None)
    ap.add_argument("--version-code", type=int, default=None)
    ap.add_argument("--cert-sha256", default=CERT_SHA256)
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    apk = os.path.abspath(args.apk)
    bt = args.build_tools or os.path.join(args.sdk, "build-tools", "35.0.0")
    win = os.name == "nt"
    aapt2 = os.path.join(bt, "aapt2.exe" if win else "aapt2")
    apksigner = os.path.join(bt, "apksigner.bat" if win else "apksigner")
    zipalign = os.path.join(bt, "zipalign.exe" if win else "zipalign")
    failures = []

    def check(name, ok, detail=""):
        print(("  PASS  " if ok else "  FAIL  ") + name + ((" — " + detail) if detail and not ok else ""))
        if not ok:
            failures.append(name)

    if not os.path.isfile(apk):
        print("APK_CHECK_FAILED: APK not found: " + apk)
        return 1
    for tool in (aapt2, apksigner, zipalign):
        if not os.path.isfile(tool):
            print("APK_CHECK_FAILED: missing build tool: " + tool)
            return 1

    # ---- ZIP content ----
    try:
        z = zipfile.ZipFile(apk)
        names = z.namelist()
    except Exception as e:
        print("APK_CHECK_FAILED: cannot open APK as ZIP: %s" % e)
        return 1
    model_entries = [n for n in names if n.lower().endswith(MODEL_EXTS)]
    check("no ASR model files bundled (%s)" % ", ".join(MODEL_EXTS), not model_entries, str(model_entries[:5]))
    check("assets/web/index.html present", "assets/web/index.html" in names)
    for asset in REQUIRED_ASSETS:
        check("asset present: " + asset, asset in names)
    for asset in REQUIRED_ASSETS:
        if asset.startswith("assets/web/tts/") or "lvdou-" in asset or "kanti-" in asset:
            rp = os.path.join(root, "app", "src", "main", *asset.split("/"))
            if asset in names and os.path.isfile(rp):
                check("packaged %s identical to repo" % asset,
                      sha256_bytes(z.read(asset)) == sha256(rp))

    # ---- packaged page / manifest / docs vs repo ----
    repo_page = os.path.join(root, "app", "src", "main", "assets", "web", "index.html")
    if "assets/web/index.html" in names and os.path.isfile(repo_page):
        page = z.read("assets/web/index.html").decode("utf-8", errors="replace")
        check("packaged page byte-identical to repo page", sha256_bytes(z.read("assets/web/index.html")) == sha256(repo_page))
        for m in PAGE_MARKERS:
            check("page marker: " + m, m in page)
    repo_page_en = os.path.join(root, "app", "src", "main", "assets", "web", "index_en.html")
    if "assets/web/index_en.html" in names and os.path.isfile(repo_page_en):
        page_en = z.read("assets/web/index_en.html").decode("utf-8", errors="replace")
        check("packaged English page byte-identical to repo page",
              sha256_bytes(z.read("assets/web/index_en.html")) == sha256(repo_page_en))
        for m in PAGE_MARKERS:
            check("English page marker: " + m, m in page_en)
        check("English page contains no CJK characters", not re.search(r"[\u4e00-\u9fff]", page_en))
    repo_capability = os.path.join(root, "app", "src", "main", "assets", "web", "capability.html")
    if "assets/web/capability.html" in names and os.path.isfile(repo_capability):
        check("packaged capability probe byte-identical to repo",
              sha256_bytes(z.read("assets/web/capability.html")) == sha256(repo_capability))
    repo_manifest = os.path.join(root, "app", "src", "main", "assets", "model-manifest.json")
    if "assets/model-manifest.json" in names and os.path.isfile(repo_manifest):
        check("packaged model-manifest.json identical to repo", sha256_bytes(z.read("assets/model-manifest.json")) == sha256(repo_manifest))
    for repo_name, asset_name in DOC_MAP:
        rp = os.path.join(root, repo_name)
        if asset_name in names and os.path.isfile(rp):
            check("packaged %s identical to repo %s" % (asset_name, repo_name),
                  sha256_bytes(z.read(asset_name)) == sha256(rp))
    for en_name in ("CHANGELOG_en.md", "PRIVACY_en.md", "CHANGES_en.md"):
        asset_name = "assets/licenses/" + en_name
        if asset_name in names:
            en_doc = z.read(asset_name).decode("utf-8", errors="replace")
            check("packaged %s contains no CJK characters" % en_name, not re.search(r"[\u4e00-\u9fff]", en_doc))
    if "assets/licenses/CHANGELOG.md" in names:
        ch = z.read("assets/licenses/CHANGELOG.md").decode("utf-8", errors="replace")
        m = re.search(r"当前版本：\*\*([^*]+)\*\*（versionCode (\d+)）", ch)
        check("packaged CHANGELOG has a current-version line", bool(m), ch[:80])
        if m and args.version_name:
            check("CHANGELOG current versionName matches %s" % args.version_name, m.group(1) == args.version_name, m.group(1))
        if m and args.version_code:
            check("CHANGELOG current versionCode matches %s" % args.version_code, int(m.group(2)) == args.version_code, m.group(2))
    if "assets/licenses/CHANGELOG_en.md" in names:
        ch_en = z.read("assets/licenses/CHANGELOG_en.md").decode("utf-8", errors="replace")
        m_en = re.search(r"Current version: \*\*([^*]+)\*\* \(versionCode (\d+)\)", ch_en)
        check("packaged English CHANGELOG has a current-version line", bool(m_en), ch_en[:100])
        if m_en and args.version_name:
            check("English CHANGELOG current versionName matches %s" % args.version_name, m_en.group(1) == args.version_name, m_en.group(1))
        if m_en and args.version_code:
            check("English CHANGELOG current versionCode matches %s" % args.version_code, int(m_en.group(2)) == args.version_code, m_en.group(2))

    # ---- classes.dex ----
    if "classes.dex" in names:
        dex = z.read("classes.dex")
        for c in REQUIRED_CLASSES:
            check("classes.dex contains " + c, c.encode() in dex)
    else:
        check("classes.dex present", False)

    # ---- badging / permissions ----
    rc, badging = run([aapt2, "dump", "badging", apk])
    check("aapt2 dump badging exits 0", rc == 0, badging[:300])
    if rc == 0:
        m = re.search(r"package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'", badging)
        check("badging package line parsed", bool(m))
        if m:
            pkg, code, name = m.group(1), int(m.group(2)), m.group(3)
            check("package name is " + PACKAGE, pkg == PACKAGE, pkg)
            if args.version_name:
                check("versionName matches %s" % args.version_name, name == args.version_name, name)
            if args.version_code:
                check("versionCode matches %s" % args.version_code, code == args.version_code, str(code))
        m_target = re.search(r"targetSdkVersion:'(\d+)'", badging)
        check("targetSdkVersion is 35", bool(m_target and m_target.group(1) == "35"), m_target.group(1) if m_target else "missing")
        perms = set(re.findall(r"uses-permission: name='([^']+)'", badging))
        check("permission set matches expected (%d)" % len(EXPECTED_PERMISSIONS), perms == EXPECTED_PERMISSIONS,
              "extra=%s missing=%s; %s" % (sorted(perms - EXPECTED_PERMISSIONS), sorted(EXPECTED_PERMISSIONS - perms), OLD_PERMISSION_CHECK_NOTE))

    # ---- manifest provider ----
    rc, tree = run([aapt2, "dump", "xmltree", apk, "--file", "AndroidManifest.xml"])
    check("aapt2 dump xmltree exits 0", rc == 0, tree[:200])
    if rc == 0:
        # Split into XML element blocks so attributes are checked on the provider itself (other
        # components legitimately use android:exported="true").
        blocks = re.split(r"\n(?=\s*E: )", tree)
        prov_blocks = [b for b in blocks if "RecordingProvider" in b]
        check("provider manifest entry: RecordingProvider", len(prov_blocks) == 1, "found %d" % len(prov_blocks))
        if prov_blocks:
            pb = prov_blocks[0]
            check("provider name .RecordingProvider", 'name(0x01010003)=".RecordingProvider"' in pb)
            check("provider authority com.tinyasr.mobile.files",
                  'authorities(0x01010018)="com.tinyasr.mobile.files"' in pb)
            check("provider grantUriPermissions=true", "grantUriPermissions(0x0101001b)=true" in pb)
            check("provider not exported (exported!=true)", "exported(0x01010010)=true" not in pb)
        else:
            for label in ("provider name .RecordingProvider", "provider authority com.tinyasr.mobile.files",
                          "provider grantUriPermissions=true", "provider not exported (exported!=true)"):
                check(label, False, "provider block missing")

    # ---- signature + zipalign ----
    rc, sig = run([apksigner, "verify", "--verbose", "--print-certs", apk])
    check("apksigner verify exits 0", rc == 0, sig[:300])
    if rc == 0:
        check("v2 signature valid", "Verified using v2 scheme (APK Signature Scheme v2): true" in sig)
        check("v3 signature valid", "Verified using v3 scheme (APK Signature Scheme v3): true" in sig)
        m_cert = re.search(r"Signer #1 certificate SHA-256 digest:\s*([0-9a-fA-F]+)", sig)
        check("signer certificate digest matches", bool(m_cert and m_cert.group(1).lower() == args.cert_sha256.lower()),
              m_cert.group(1) if m_cert else "not found")
    rc, za = run([zipalign, "-c", "-p", "4", apk])
    check("zipalign -c -p 4 passes", rc == 0, za[:200])

    digest = sha256(apk)
    size = os.path.getsize(apk)
    if failures:
        print("APK_CHECK_FAILED (%d): %s" % (len(failures), "; ".join(failures[:10])))
        return 1
    print("APK_CHECK_OK apk=%s size=%d sha256=%s entries=%d" % (apk, size, digest, len(names)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
