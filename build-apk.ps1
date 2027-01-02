#requires -Version 5.1
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
<#
.SYNOPSIS
  Builds, aligns and signs the TinyASR Android APK using only Android SDK build-tools + JDK
  (no Gradle / Android Studio required).

.DESCRIPTION
  Prerequisites:
    - JDK 17+ (javac, jar) on PATH
    - Android SDK with platforms;android-35 and build-tools;35.0.0
      (set ANDROID_HOME or pass -Sdk D:\tools\android-sdk)
    - Python 3 on PATH (only used to add classes.dex to the APK zip)
    - Signing key configured OUT of the repository:
        $env:TINYASR_KS_PATH  = path to your keystore (never commit it)
        $env:TINYASR_KS_PASS  = keystore/key password
        $env:TINYASR_KEY_ALIAS = optional, default "tinyasr"
      Alternatively pass -KsPath / -KsPass / -KeyAlias. No key is generated or stored here.

  Development debug builds:
    Pass -Debuggable to add android:debuggable="true" via aapt2 --debug-mode and write
    dist/TinyASR-Android-<version>-debug.apk. Use a separate debug keystore; never use
    the release key for a debuggable build.

  Library document sync: LICENSE, THIRD_PARTY_NOTICES.md, CHANGES.md, PRIVACY.md, CHANGELOG.md
  and their English copies (*_en.md) from the project root are copied into
  app/src/main/assets/licenses/ before packaging so the in-app About/license/update dialogs
  always show the current documents in the selected UI language.
#>
param(
    [string]$Sdk = $(if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { 'D:\tools\android-sdk' }),
[string]$VersionName = '1.8.30',
[int]$VersionCode = 54,
    [string]$KsPath = $env:TINYASR_KS_PATH,
    [string]$KsPass = $env:TINYASR_KS_PASS,
    [string]$KeyAlias = $(if ($env:TINYASR_KEY_ALIAS) { $env:TINYASR_KEY_ALIAS } else { 'tinyasr' }),
    [switch]$Debuggable
)
# Native tools (javac, apksigner) may write notes/deprecation warnings to stderr; PowerShell 5
# would turn those into terminating errors under 'Stop'. Keep Continue and check $LASTEXITCODE after every call.
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$src = Join-Path $root 'app/src/main'
$build = Join-Path $root 'build'
$dist = Join-Path $root 'dist'
$bt = Join-Path $Sdk 'build-tools/35.0.0'
$platformJar = Join-Path $Sdk 'platforms/android-35/android.jar'
$isWindowsHost = ($env:OS -eq 'Windows_NT') -or ($IsWindows -eq $true)
$exeSuffix = if ($isWindowsHost) { '.exe' } else { '' }
$batSuffix = if ($isWindowsHost) { '.bat' } else { '' }
$aapt2 = Join-Path $bt ('aapt2' + $exeSuffix)
$zipalign = Join-Path $bt ('zipalign' + $exeSuffix)
$apksigner = Join-Path $bt ('apksigner' + $batSuffix)
$d8 = Join-Path $bt ('d8' + $batSuffix)
# Python launcher differs between Windows (python) and Linux/macOS (python3).
$py = if ($isWindowsHost) { 'python' } else { 'python3' }

foreach ($p in @($platformJar, $aapt2, $zipalign, $apksigner, $d8)) {
    if (-not (Test-Path $p)) { throw "Missing Android build tool: $p (install platforms;android-35 and build-tools;35.0.0)" }
}
if ([string]::IsNullOrWhiteSpace($KsPath) -or [string]::IsNullOrWhiteSpace($KsPass)) {
    throw 'Signing key not configured. Set TINYASR_KS_PATH and TINYASR_KS_PASS (or pass -KsPath/-KsPass). Keystores/passwords must NOT be stored in this repository.'
}
if (-not (Test-Path $KsPath)) { throw "Keystore not found: $KsPath" }
if (-not (Test-Path (Join-Path $src 'assets/model-manifest.json'))) { throw 'Missing app/src/main/assets/model-manifest.json (run tools/build_model_manifest.py)' }

if (Test-Path $build) { Remove-Item -Recurse -Force $build }
New-Item -ItemType Directory -Force -Path $build, (Join-Path $build 'res'), (Join-Path $build 'gen'),
    (Join-Path $build 'classes'), (Join-Path $build 'dex'), $dist, (Join-Path $src 'assets/licenses') | Out-Null

# Keep the packaged license/notice/privacy/changelog documents in sync with the project root.
$licenseAssets = @{
    'LICENSE'                = 'tinyasr-LICENSE.txt'
    'THIRD_PARTY_NOTICES.md' = 'THIRD_PARTY_NOTICES.md'
    'CHANGES.md'             = 'CHANGES.md'
    'PRIVACY.md'             = 'PRIVACY.md'
    'CHANGELOG.md'           = 'CHANGELOG.md'
    'CHANGES_en.md'          = 'CHANGES_en.md'
    'PRIVACY_en.md'          = 'PRIVACY_en.md'
    'CHANGELOG_en.md'        = 'CHANGELOG_en.md'
}
foreach ($srcName in $licenseAssets.Keys) {
    $srcPath = Join-Path $root $srcName
    if (-not (Test-Path $srcPath)) { throw "Missing required document: $srcPath" }
    Copy-Item -Force $srcPath (Join-Path $src ("assets/licenses/{0}" -f $licenseAssets[$srcName]))
}

$apkSuffix = if ($Debuggable) { '-debug' } else { '' }
$apkOut = Join-Path $dist ("TinyASR-Android-{0}{1}.apk" -f $VersionName, $apkSuffix)

Write-Host '[1/7] aapt2 compile resources...'
& $aapt2 compile --dir (Join-Path $src 'res') -o (Join-Path $build 'res')
if ($LASTEXITCODE -ne 0) { throw 'aapt2 compile failed' }
$flats = @(Get-ChildItem (Join-Path $build 'res') -Recurse -Filter *.flat | ForEach-Object { $_.FullName })
if ($flats.Count -eq 0) { throw 'no compiled resources' }

Write-Host '[2/7] aapt2 link (manifest + resources + assets)...'
$linkArgs = @(
    'link',
    '-o', (Join-Path $build 'app-unsigned.apk'),
    '-I', $platformJar,
    '--manifest', (Join-Path $src 'AndroidManifest.xml'),
    '--java', (Join-Path $build 'gen'),
    '-A', (Join-Path $src 'assets'),
    '--min-sdk-version', '26',
    '--target-sdk-version', '35',
    '--version-code', "$VersionCode",
    '--version-name', "$VersionName"
)
if ($Debuggable) { $linkArgs += '--debug-mode' }
$linkArgs += '--auto-add-overlay'
$linkArgs += $flats
& $aapt2 @linkArgs
if ($LASTEXITCODE -ne 0) { throw 'aapt2 link failed' }

Write-Host '[3/7] javac...'
$sources = @()
$sources += Get-ChildItem (Join-Path $src 'java') -Recurse -Filter *.java | ForEach-Object { $_.FullName }
$sources += Get-ChildItem (Join-Path $build 'gen') -Recurse -Filter *.java | ForEach-Object { $_.FullName }
$sourcesFile = Join-Path $build 'sources.txt'
Set-Content -Path $sourcesFile -Value $sources -Encoding ASCII
& javac -encoding UTF-8 --release 11 -classpath $platformJar -d (Join-Path $build 'classes') "@$sourcesFile"
if ($LASTEXITCODE -ne 0) { throw 'javac failed' }

Write-Host '[4/7] jar + d8 (dex)...'
& jar --create --file (Join-Path $build 'classes.jar') -C (Join-Path $build 'classes') .
if ($LASTEXITCODE -ne 0) { throw 'jar failed' }
& $d8 --release --min-api 26 --lib $platformJar --output (Join-Path $build 'dex') (Join-Path $build 'classes.jar')
if ($LASTEXITCODE -ne 0) { throw 'd8 failed' }

Write-Host '[5/7] add classes.dex + zipalign...'
& $py (Join-Path $root 'tools/package_apk.py') (Join-Path $build 'app-unsigned.apk') (Join-Path $build 'dex/classes.dex') (Join-Path $build 'app-with-dex.apk')
if ($LASTEXITCODE -ne 0) { throw 'package_apk.py failed' }
& $zipalign -f -p 4 (Join-Path $build 'app-with-dex.apk') (Join-Path $build 'app-aligned.apk')
if ($LASTEXITCODE -ne 0) { throw 'zipalign failed' }

Write-Host '[6/7] signing (keystore from TINYASR_KS_PATH, never from the repo)...'
& $apksigner sign --ks $KsPath --ks-key-alias $KeyAlias --ks-pass "pass:$KsPass" --key-pass "pass:$KsPass" `
    --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true `
    --out $apkOut (Join-Path $build 'app-aligned.apk')
if ($LASTEXITCODE -ne 0) { throw 'apksigner sign failed' }

Write-Host '[7/7] verifying...'
& $apksigner verify --verbose --print-certs $apkOut
if ($LASTEXITCODE -ne 0) { throw 'apksigner verify failed' }
& $zipalign -c -p 4 $apkOut
if ($LASTEXITCODE -ne 0) { throw 'zipalign check failed' }

$f = Get-Item $apkOut
$hash = (Get-FileHash $apkOut -Algorithm SHA256).Hash.ToLower()
Write-Host ''
Write-Host ("APK:     {0}" -f $f.FullName)
Write-Host ("Size:    {0:N2} MiB ({1:N0} bytes)" -f ($f.Length / 1MB), $f.Length)
Write-Host ("SHA-256: {0}" -f $hash)
