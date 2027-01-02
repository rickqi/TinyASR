#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Download pinned Piper TTS models and Chinese g2pW data for end-to-end tests.

The files are third-party test fixtures for tools/e2e_web_test.py only and are
never committed to the repository or included in the APK. Each download is
verified by exact size and SHA-256 before use; existing valid files are reused
so the destination can be cached in hosted CI.

Expected tools on PATH (installed separately, not by this script):
  piper, and Python packages piper-tts, transformers, sentence-stream,
  unicode-rbnf. The script also runs `python -m pip download --no-deps
  g2pW==0.1.2` to obtain the three small g2pW lookup tables without pulling in
  PyTorch, and warms the `bert-base-chinese` tokenizer used by Piper's Chinese
  phonemizer.

Usage:
  python tools/fetch_tts_assets.py --dest "$HOME/tinyasr-tts"
  HF_ENDPOINT=https://hf-mirror.com python tools/fetch_tts_assets.py \
      --dest /tmp/tinyasr-tts --mirror https://hf-mirror.com --mirror https://huggingface.co
"""
import argparse
import glob
import hashlib
import os
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

DEFAULT_MIRRORS = ("https://hf-mirror.com", "https://huggingface.co")
CHUNK = 1 << 20

VOICE_FILES = (
    ("en_US-lessac-medium.onnx",
     "rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx",
     63201294, "5efe09e69902187827af646e1a6e9d269dee769f9877d17b16b1b46eeaaf019f"),
    ("en_US-lessac-medium.onnx.json",
     "rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json",
     4885, "efe19c417bed055f2d69908248c6ba650fa135bc868b0e6abb3da181dab690a0"),
    ("zh_CN-huayan-medium.onnx",
     "rhasspy/piper-voices/resolve/main/zh/zh_CN/huayan/medium/zh_CN-huayan-medium.onnx",
     63221984, "ffa9ef7e80d8fc87e7b867a731c19f8dc1345b074e6ef2c5929661499e9ab1fc"),
    ("zh_CN-huayan-medium.onnx.json",
     "rhasspy/piper-voices/resolve/main/zh/zh_CN/huayan/medium/zh_CN-huayan-medium.onnx.json",
     4433, "f28b7365a5998cbb83b3e951cf13ef4830b559bf103c28fe4b0477ffab7dc169"),
)

G2PW_ARCHIVE = (
    "datasets/rhasspy/piper-checkpoints/resolve/main/zh/zh_CN/_resources/g2pw.tar.gz",
    112991734,
    "252c6f561c11014fbb243d70aec993a816d82109887b91edcda0261ab9967060",
)
G2PW_EXTRACTED = {
    "g2pw.onnx": (159287362, "367b87bfb59826590d1d85bd19a21d46aad3332fb364eca0c61d93cabe1d0323"),
    "config.py": (347, "b6154e494355d14a8d2c8a38d07720f77b34479e26aab21a5f63495ae904da76"),
    "POLYPHONIC_CHARS.txt": (102449, "b63cd02d842dbaea32ca55b3fbbdef986a617854967cc2fb9ec1f2126715b747"),
    "MONOPHONIC_CHARS.txt": (120779, "e46c9190330e95757573159eef921a577849426728e72c0e6a427f9e4c00b31e"),
}
G2PW_WHEEL = {
    "version": "g2pW==0.1.2",
    "name": "g2pw-0.1.2-py3-none-any.whl",
    "size": 283632,
    "sha256": "88e1252efbdc56fe7efef6368266129628926afac2797f87cb5a059ce4b3ff65",
    "members": {
        "bert-base-chinese_s2t_dict.txt": (13999, "394822822c43f53adc258aaf7feca6e8bd82a84ff7d02ee4a6adcf70b572f447"),
        "bopomofo_to_pinyin_wo_tune_dict.json": (7739, "0fe90e26be7653023772b3ad2d08952961bbf295fb39ba685c7172d3d9769f52"),
        "char_bopomofo_dict.json": (1851164, "fbde8d392453612c814bb6728c6d5f52a1f9d38135a602ef98f821fa22d7f005"),
    },
}


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_ok(path, size, sha256):
    if not os.path.isfile(path) or os.path.getsize(path) != size:
        return False
    return sha256_file(path) == sha256


def download_one(mirrors, rel_path, dest_path, size, sha256, timeout, retries):
    if file_ok(dest_path, size, sha256):
        print("[tts] present  %s size=%d" % (os.path.basename(dest_path), size))
        return
    os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    part = dest_path + ".part"
    errors = []
    for attempt in range(1, retries + 1):
        for base in mirrors:
            url = base.rstrip("/") + "/" + urllib.parse.quote(rel_path, safe="/")
            print("[tts] GET %s (attempt %d)" % (url, attempt))
            try:
                if os.path.exists(part):
                    os.remove(part)
                req = urllib.request.Request(url, headers={"User-Agent": "tinyasr-tts-assets/1.0"})
                with urllib.request.urlopen(req, timeout=timeout) as response, open(part, "wb") as out:
                    while True:
                        chunk = response.read(CHUNK)
                        if not chunk:
                            break
                        out.write(chunk)
                if not file_ok(part, size, sha256):
                    raise RuntimeError("verification failed (size=%s sha256=%s)" % (
                        os.path.getsize(part) if os.path.exists(part) else "missing",
                        sha256_file(part) if os.path.exists(part) else "missing"))
                os.replace(part, dest_path)
                print("[tts] saved    %s size=%d sha256=%s" % (
                    os.path.basename(dest_path), size, sha256))
                return
            except Exception as exc:  # noqa: BLE001 - report and try the next mirror/attempt
                errors.append("%s: %s" % (url, exc))
                if os.path.exists(part):
                    try:
                        os.remove(part)
                    except OSError:
                        pass
    raise RuntimeError("could not download %s:\n  %s" % (
        rel_path, "\n  ".join(errors[-8:])))


def ensure_voices(dest, mirrors, timeout, retries):
    for name, rel_path, size, sha256 in VOICE_FILES:
        download_one(mirrors, rel_path, os.path.join(dest, name), size, sha256, timeout, retries)


def extract_g2pw(archive_path, g2p_dir):
    os.makedirs(g2p_dir, exist_ok=True)
    print("[tts] extracting g2pW model files")
    with tarfile.open(archive_path, "r:gz") as tf:
        members = {m.name: m for m in tf.getmembers() if m.isfile()}
        for name in G2PW_EXTRACTED:
            member = members.get(name)
            if member is None:
                raise RuntimeError("g2pW archive is missing %s" % name)
            src = tf.extractfile(member)
            if src is None:
                raise RuntimeError("g2pW archive member %s is not readable" % name)
            target = os.path.join(g2p_dir, name)
            tmp = target + ".tmp"
            with src, open(tmp, "wb") as out:
                while True:
                    chunk = src.read(CHUNK)
                    if not chunk:
                        break
                    out.write(chunk)
            os.replace(tmp, target)


def ensure_g2pw(dest, mirrors, timeout, retries):
    g2p_dir = os.path.join(dest, "g2pW")
    if all(file_ok(os.path.join(g2p_dir, name), size, sha)
           for name, (size, sha) in G2PW_EXTRACTED.items()):
        print("[tts] present  g2pW model files")
    else:
        archive = os.path.join(dest, "g2pw.tar.gz")
        rel_path, size, sha = G2PW_ARCHIVE
        download_one(mirrors, rel_path, archive, size, sha, timeout, retries)
        extract_g2pw(archive, g2p_dir)
        try:
            os.remove(archive)
        except OSError:
            pass
    for name, (size, sha) in G2PW_EXTRACTED.items():
        path = os.path.join(g2p_dir, name)
        if not file_ok(path, size, sha):
            raise RuntimeError("extracted g2pW file is invalid: %s" % name)
    ensure_g2pw_lookup(g2p_dir)


def ensure_g2pw_lookup(g2p_dir):
    if all(file_ok(os.path.join(g2p_dir, name), size, sha)
           for name, (size, sha) in G2PW_WHEEL["members"].items()):
        print("[tts] present  g2pW lookup tables")
        return
    print("[tts] fetching g2pW lookup tables from the %s wheel" % G2PW_WHEEL["version"])
    with tempfile.TemporaryDirectory(prefix="tinyasr-g2pw-") as td:
        cmd = [sys.executable, "-m", "pip", "download", "--no-deps", "--only-binary=:all:",
               "--disable-pip-version-check", "-q", "-d", td, G2PW_WHEEL["version"]]
        result = subprocess.run(cmd, text=True, capture_output=True)
        if result.returncode != 0:
            raise RuntimeError("pip download %s failed: %s" % (
                G2PW_WHEEL["version"], (result.stderr or result.stdout).strip()[-500:]))
        wheels = glob.glob(os.path.join(td, "g2pw-*.whl"))
        if len(wheels) != 1 or not file_ok(wheels[0], G2PW_WHEEL["size"], G2PW_WHEEL["sha256"]):
            raise RuntimeError("unexpected g2pW wheel content or checksum")
        os.makedirs(g2p_dir, exist_ok=True)
        with zipfile.ZipFile(wheels[0]) as zf:
            for name, (size, sha) in G2PW_WHEEL["members"].items():
                data = zf.read("g2pw/" + name)
                if len(data) != size or hashlib.sha256(data).hexdigest() != sha:
                    raise RuntimeError("g2pW lookup table checksum failed: %s" % name)
                tmp = os.path.join(g2p_dir, name + ".tmp")
                with open(tmp, "wb") as out:
                    out.write(data)
                os.replace(tmp, os.path.join(g2p_dir, name))
    print("[tts] saved    g2pW lookup tables")


def warm_tokenizer(hf_endpoint):
    env = os.environ.copy()
    if hf_endpoint:
        env["HF_ENDPOINT"] = hf_endpoint
    code = ("from transformers import BertTokenizer; "
            "BertTokenizer.from_pretrained('bert-base-chinese'); "
            "print('tokenizer ready')")
    print("[tts] warming bert-base-chinese tokenizer via %s" % (hf_endpoint or "default endpoint"))
    result = subprocess.run([sys.executable, "-c", code], env=env, text=True, capture_output=True)
    if result.returncode != 0:
        tail = (result.stderr or result.stdout).strip()[-700:]
        raise RuntimeError(
            "Chinese tokenizer warm-up failed (install the Piper zh dependencies and check "
            "network/HF_ENDPOINT): " + tail)
    print("[tts] ready    bert-base-chinese tokenizer")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fetch pinned Piper TTS fixtures for E2E tests.")
    ap.add_argument("--dest", default=os.path.join(os.path.expanduser("~"), "tinyasr-tts"),
                    help="asset cache directory (default: %(default)s)")
    ap.add_argument("--mirror", action="append", default=None,
                    help="Hugging Face mirror, may be repeated (default: hf-mirror, huggingface)")
    ap.add_argument("--hf-endpoint", default=os.environ.get("HF_ENDPOINT") or "https://hf-mirror.com",
                    help="Hugging Face endpoint used to warm the bert-base-chinese tokenizer")
    ap.add_argument("--timeout", type=float, default=120.0, help="network read timeout in seconds")
    ap.add_argument("--retries", type=int, default=2, help="download attempts per mirror")
    args = ap.parse_args(argv)
    mirrors = tuple(args.mirror) if args.mirror else DEFAULT_MIRRORS
    os.makedirs(args.dest, exist_ok=True)
    ensure_voices(args.dest, mirrors, args.timeout, args.retries)
    ensure_g2pw(args.dest, mirrors, args.timeout, args.retries)
    warm_tokenizer(args.hf_endpoint)
    print("[tts] READY %s" % os.path.abspath(args.dest))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001 - user-facing setup tool
        print("[tts] ERROR %s" % exc, file=sys.stderr)
        sys.exit(1)
