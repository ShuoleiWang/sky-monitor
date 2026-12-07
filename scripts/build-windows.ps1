<#
.SYNOPSIS
    Builds the Sky Monitor product for Windows: a folder with sky-monitor.exe,
    sky-monitor-tray.exe (PyInstaller) and an ffmpeg executable, zipped as a portable
    copy, and an installer made from it (Inno Setup 6.3 or later, when ISCC.exe is found).

.PARAMETER Python
    The Python 3.12 that makes the build environment; by default "py -3.12".
.PARAMETER FfmpegUrl
    A zip of an ffmpeg build whose bin\ffmpeg.exe is shipped with the product. The
    default is BtbN's LGPL build, so that the product keeps its own licence terms, from
    a month's last release, which BtbN keeps for two years.
.PARAMETER FfmpegSha256
    The SHA-256 the download must have (empty: not checked); the script prints the hash
    of what it downloaded so that it can be pinned.
.PARAMETER SkipFfmpeg
    Reuse packaging\ffmpeg\ffmpeg.exe from an earlier run.

Run from anywhere; paths are taken from the script. Writes build\SkyMonitor-<version>-windows-x64.zip
and build\SkyMonitor-Setup-<version>.exe.
#>
param(
    [string]$Python = "",
    [string]$FfmpegUrl = "https://github.com/BtbN/FFmpeg-Builds/releases/download/autobuild-2026-11-30-12-45/ffmpeg-n8.1.3-1018-g945159fc5b-win64-lgpl-8.1.zip",
    [string]$FfmpegSha256 = "a38f0e8a61686838186ac51e7b81afe3e23a5950b5e9346b38114689da8e02bc",
    [switch]$SkipFfmpeg
)
$ErrorActionPreference = "Stop"
# The progress bar slows Invoke-WebRequest down many times in Windows PowerShell.
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
trap {
    Write-Host "RESULT: build failed: $_"
    exit 1
}

$PyInstaller = "pyinstaller==6.22.3"
# Inno Setup 7.0.2 and later carry Simplified Chinese messages; for Inno Setup 6, the
# translation kept with its sources.
$ChineseMessagesUrl = "https://raw.githubusercontent.com/jrsoftware/issrc/is-6_7_1/Files/Languages/Unofficial/ChineseSimplified.isl"
$ChineseMessagesSha256 = "7d544b9bb1d142cfa11f2e5d3cc8abe2e55f8e066c5124e3772675aa236e1278"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$pack = Join-Path $root "packaging"
$build = Join-Path $root "build"
$venv = Join-Path $build "sky-monitor-venv"
$ffmpegDir = Join-Path $pack "ffmpeg"
New-Item -ItemType Directory -Force -Path $build, $ffmpegDir | Out-Null

function Get-Download([string]$Url, [string]$Sha256, [string]$OutFile) {
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $OutFile
    $hash = (Get-FileHash -Algorithm SHA256 $OutFile).Hash.ToLower()
    Write-Host "   sha256 $hash"
    if ($Sha256 -and $hash -ne $Sha256.ToLower()) { throw "$Url does not have the SHA-256 $Sha256" }
}

function Find-Iscc {
    # The installed copy first: one found on PATH may be a Chocolatey shim, away from its Languages folder.
    foreach ($base in @(${env:ProgramFiles(x86)}, $env:ProgramFiles, (Join-Path $env:LOCALAPPDATA "Programs"))) {
        foreach ($name in @("Inno Setup 7", "Inno Setup 6")) {
            if ($base -and (Test-Path (Join-Path $base "$name\ISCC.exe"))) { return (Join-Path $base "$name\ISCC.exe") }
        }
    }
    $command = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    return $null
}

Write-Host "== Python environment"
$venvPython = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    if ($Python) { & $Python -m venv $venv } else { & py -3.12 -m venv $venv }
    if ($LASTEXITCODE) { throw "could not make the build environment $venv" }
}
& $venvPython -m pip install --quiet --upgrade pip
if ($LASTEXITCODE) { throw "pip could not update itself" }
& $venvPython -m pip install --quiet -e "$root[tray]" $PyInstaller
if ($LASTEXITCODE) { throw "pip could not install Sky Monitor and PyInstaller" }
$version = "$(& $venvPython -c 'import skymonitor; print(skymonitor.__version__)')".Trim()
if ($LASTEXITCODE -or -not $version) { throw "could not read the package version" }
# Windows file versions are four numbers: 0.1.0a1 is 0.1.0.0.
$numbers = @([regex]::Match($version, '^\d+(\.\d+){0,3}').Value.Split('.')) + @("0", "0", "0", "0")
$fileVersion = $numbers[0..3] -join "."
Write-Host "   Sky Monitor $version (file version $fileVersion), PyInstaller $(& $venvPython -m PyInstaller --version)"

if (-not $SkipFfmpeg) {
    Write-Host "== ffmpeg: $FfmpegUrl"
    $zip = Join-Path $build "ffmpeg-download.zip"
    Get-Download $FfmpegUrl $FfmpegSha256 $zip
    $extract = Join-Path $build "ffmpeg-extract"
    if (Test-Path $extract) { Remove-Item -Recurse -Force $extract }
    Expand-Archive -Path $zip -DestinationPath $extract
    $exe = Get-ChildItem -Path $extract -Recurse -Filter "ffmpeg.exe" | Select-Object -First 1
    if (-not $exe) { throw "no ffmpeg.exe in the download" }
    Get-ChildItem -Path $ffmpegDir | Remove-Item -Recurse -Force
    Copy-Item $exe.FullName (Join-Path $ffmpegDir "ffmpeg.exe")
    # Named for what they cover: the program folder also holds Sky Monitor's own LICENSE.
    Get-ChildItem -Path $exe.Directory.Parent.FullName -Filter "LICENSE*" | ForEach-Object { Copy-Item $_.FullName (Join-Path $ffmpegDir "ffmpeg-$($_.Name)") }
}
if (-not (Test-Path (Join-Path $ffmpegDir "ffmpeg.exe"))) { throw "packaging\ffmpeg\ffmpeg.exe is missing" }
if (-not (Get-ChildItem -Path $ffmpegDir -Filter "ffmpeg-LICENSE*")) { throw "packaging\ffmpeg holds no ffmpeg-LICENSE file" }

Write-Host "== PyInstaller"
& $venvPython -m PyInstaller --noconfirm --clean `
    --distpath (Join-Path $build "sky-monitor-dist") --workpath (Join-Path $build "sky-monitor-work") `
    (Join-Path $pack "sky-monitor.spec")
if ($LASTEXITCODE) { throw "PyInstaller failed" }
$dist = Join-Path $build "sky-monitor-dist\sky-monitor"
foreach ($name in @("sky-monitor-tray.exe", "ffmpeg.exe", "sky-monitor.ico", "LICENSE")) {
    if (-not (Test-Path (Join-Path $dist $name))) { throw "$name is missing from $dist" }
}
$reported = "$(& (Join-Path $dist "sky-monitor.exe") --version)".Trim()
if ($LASTEXITCODE -or $reported -ne $version) { throw "sky-monitor.exe --version says '$reported', not $version" }

Write-Host "== Portable zip"
$zipOut = Join-Path $build "SkyMonitor-$version-windows-x64.zip"
if (Test-Path $zipOut) { Remove-Item $zipOut }
Compress-Archive -Path "$dist\*" -DestinationPath $zipOut
Write-Host "zip: $zipOut"

$iscc = Find-Iscc
if ($iscc) {
    # ISCC.exe carries no usable version resource; the compiler prints its version as it starts.
    Write-Host "== Inno Setup: $iscc"
    $utf8 = New-Object System.Text.UTF8Encoding($true)
    $page = (Get-Content -Raw -Encoding UTF8 (Join-Path $root "LICENSE")).TrimEnd() + "`n`n" + (Get-Content -Raw -Encoding UTF8 (Join-Path $pack "license-note.txt"))
    [IO.File]::WriteAllText((Join-Path $build "license.txt"), ($page -replace "`r?`n", "`r`n"), $utf8)
    $defines = @("/DAppVersion=$version", "/DFileVersion=$fileVersion")
    if (-not (Test-Path (Join-Path (Split-Path -Parent $iscc) "Languages\ChineseSimplified.isl"))) {
        Write-Host "   Simplified Chinese messages: $ChineseMessagesUrl"
        $messages = Join-Path $build "ChineseSimplified.isl"
        Get-Download $ChineseMessagesUrl $ChineseMessagesSha256 $messages
        $defines += "/DChineseMessages=$messages"
    }
    $installer = Join-Path $build "SkyMonitor-Setup-$version.exe"
    if (Test-Path $installer) { Remove-Item $installer }
    & $iscc @defines (Join-Path $pack "installer.iss")
    if ($LASTEXITCODE -or -not (Test-Path $installer)) { throw "Inno Setup did not make $installer" }
    Write-Host "installer: $installer"
} else {
    Write-Host "== Inno Setup (ISCC.exe) not found: no installer, the zip only"
}
Write-Host "RESULT: build finished"
exit 0
