#requires -Version 5.1
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
<#
.SYNOPSIS
  Runs the plain-JVM tests that do not need the Android SDK or a device.

.DESCRIPTION
  Currently:
    - PcmResamplerTest: streaming resampler arithmetic (16k passthrough, 48k/44.1k/32k downsampling,
      DC amplitude, streaming == whole-buffer, no NaN/Inf).
    - DiagLogTest: pure-Java log rotation threshold/old-segment replacement, old+current merge,
      bounded queue drop-on-full and snapshot-cache append/invalidation.
    - ManifestCheck: assets/model-manifest.json must match AllowedModels.FILES (one entry per file,
      size > 0, 64-hex SHA-256) - catches a stale or hand-edited model manifest before shipping.

  Only the JDK is required (no Gradle, no Android SDK, no emulator).
#>
param(
    [string]$ProjectRoot = (Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent)
)
$ErrorActionPreference = 'Continue'
$root = (Resolve-Path $ProjectRoot).Path
$isWindowsHost = ($env:OS -eq 'Windows_NT') -or ($IsWindows -eq $true)
$py = if ($isWindowsHost) { 'python' } else { 'python3' }
$src = Join-Path $root 'app/src/main/java/com/tinyasr/mobile'
$testSrc = Join-Path $root 'tools/java-tests'
$out = Join-Path $root 'build/java-tests'

if (Test-Path $out) { Remove-Item -Recurse -Force $out }
New-Item -ItemType Directory -Force -Path $out | Out-Null

Write-Host '[1/3] javac (PcmResampler + UiText + DiagnosticPack + LogFilter + bridges + tests)...'
$files = @(
    (Join-Path $src 'PcmResampler.java'),
    (Join-Path $src 'DownloadProgress.java'),
    (Join-Path $src 'ModelNames.java'),
    (Join-Path $src 'ResumePlanner.java'),
    (Join-Path $src 'QuotaPlanner.java'),
    (Join-Path $src 'RecordingNaming.java'),
    (Join-Path $src 'TranscriptSearch.java'),
    (Join-Path $src 'SubtitleFormatter.java'),
    (Join-Path $src 'UiText.java'),
    (Join-Path $src 'DiagnosticPack.java'),
    (Join-Path $src 'DiagnosticRedactor.java'),
    (Join-Path $src 'DiagLogPolicy.java'),
    (Join-Path $src 'DiagLogQueue.java'),
    (Join-Path $src 'DiagLogReader.java'),
    (Join-Path $src 'LogFilter.java'),
    (Join-Path $src 'OfflineImportPolicy.java'),
    (Join-Path $src 'WebViewCapabilityPolicy.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/PcmResamplerBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/DownloadProgressBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/ModelNamesBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/ResumePlannerBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/QuotaPlannerBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/RecordingNamingBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/SubtitleBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/UiTextBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/DiagnosticPackBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/DiagLogBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/LogFilterBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/OfflineImportPolicyBridge.java'),
    (Join-Path $testSrc 'com/tinyasr/mobile/WebViewCapabilityBridge.java'),
    (Join-Path $testSrc 'PcmResamplerTest.java'),
    (Join-Path $testSrc 'DownloadProgressTest.java'),
    (Join-Path $testSrc 'ResumePlannerTest.java'),
    (Join-Path $testSrc 'QuotaPlannerTest.java'),
    (Join-Path $testSrc 'RecordingNamingTest.java'),
    (Join-Path $testSrc 'TranscriptSearchTest.java'),
    (Join-Path $testSrc 'SubtitleTest.java'),
    (Join-Path $testSrc 'DiagnosticPackTest.java'),
    (Join-Path $testSrc 'DiagLogTest.java'),
    (Join-Path $testSrc 'LogFilterTest.java'),
    (Join-Path $testSrc 'UiTextTest.java'),
    (Join-Path $testSrc 'OfflineImportPolicyTest.java'),
    (Join-Path $testSrc 'WebViewCapabilityPolicyTest.java')
)
& javac -encoding UTF-8 --release 11 -d $out @files
if ($LASTEXITCODE -ne 0) { throw 'javac failed' }

Write-Host '[2/3] PcmResamplerTest + ... + SubtitleTest + DiagnosticPackTest + LogFilterTest + UiTextTest...'
& java -cp $out PcmResamplerTest
$resamplerExit = $LASTEXITCODE
& java -cp $out DownloadProgressTest
$downloadProgressExit = $LASTEXITCODE
& java -cp $out ResumePlannerTest
$plannerExit = $LASTEXITCODE
& java -cp $out QuotaPlannerTest
$quotaExit = $LASTEXITCODE
& java -cp $out RecordingNamingTest
$recordingExit = $LASTEXITCODE
& java -cp $out TranscriptSearchTest
$searchExit = $LASTEXITCODE
& java -cp $out SubtitleTest
$subtitleExit = $LASTEXITCODE
& java -cp $out DiagnosticPackTest
$diagnosticPackExit = $LASTEXITCODE
& java -cp $out DiagLogTest
$diagLogExit = $LASTEXITCODE
& java -cp $out LogFilterTest
$logFilterExit = $LASTEXITCODE
& java -cp $out UiTextTest
$uiTextExit = $LASTEXITCODE
& java -cp $out OfflineImportPolicyTest
$offlineImportExit = $LASTEXITCODE
& java -cp $out WebViewCapabilityPolicyTest
$webViewCapabilityExit = $LASTEXITCODE
$unitExit = if ($resamplerExit -eq 0 -and $downloadProgressExit -eq 0 -and $plannerExit -eq 0 -and $quotaExit -eq 0 -and $recordingExit -eq 0 -and $searchExit -eq 0 -and $subtitleExit -eq 0 -and $diagnosticPackExit -eq 0 -and $diagLogExit -eq 0 -and $logFilterExit -eq 0 -and $uiTextExit -eq 0 -and $offlineImportExit -eq 0 -and $webViewCapabilityExit -eq 0) { 0 } else { 1 }

Write-Host '[3/3] model manifest consistency (python)...'
& $py (Join-Path $root 'tools/check_manifest.py')
$manifestExit = $LASTEXITCODE

Write-Host ''
if ($unitExit -eq 0 -and $manifestExit -eq 0) {
    Write-Host 'JAVA_TESTS_OK'
    exit 0
}
Write-Host ("JAVA_TESTS_FAILED (resampler={0}, downloadProgress={1}, planner={2}, quota={3}, recording={4}, search={5}, subtitle={6}, diagnosticPack={7}, diagLog={8}, logFilter={9}, uiText={10}, offlineImport={11}, webViewCapability={12}, manifest={13})" -f $resamplerExit, $downloadProgressExit, $plannerExit, $quotaExit, $recordingExit, $searchExit, $subtitleExit, $diagnosticPackExit, $diagLogExit, $logFilterExit, $uiTextExit, $offlineImportExit, $webViewCapabilityExit, $manifestExit)
exit 1
