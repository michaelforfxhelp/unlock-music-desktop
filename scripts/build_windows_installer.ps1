Param(
    [string]$CompilerPath
)

$ErrorActionPreference = "Stop"
$projectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $projectRoot

$appDirectory = Join-Path $projectRoot "dist\UnlockMusicDesktop"
if (-not (Test-Path (Join-Path $appDirectory "UnlockMusicDesktop.exe"))) {
    throw "Build the Windows application first: .\scripts\build_windows_x64.ps1"
}

$projectToml = Get-Content (Join-Path $projectRoot "pyproject.toml") -Raw
$projectSection = [regex]::Match($projectToml, '(?ms)^\[project\]\s*(.*?)(?=^\[|\z)')
$versionMatch = [regex]::Match($projectSection.Groups[1].Value, '(?m)^version\s*=\s*"([^"]+)"\s*$')
if (-not $projectSection.Success -or -not $versionMatch.Success) {
    throw "Could not read the project version from pyproject.toml"
}
$appVersion = $versionMatch.Groups[1].Value

if (-not $CompilerPath) {
    $compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($compiler) {
        $CompilerPath = $compiler.Source
    }
}
if (-not $CompilerPath -or -not (Test-Path $CompilerPath)) {
    throw "Inno Setup compiler not found. Install Inno Setup or pass -CompilerPath."
}

$outputDirectory = Join-Path $projectRoot "dist"
$scriptPath = Join-Path $projectRoot "packaging\UnlockMusicDesktop.iss"
& $CompilerPath "/DMyAppVersion=$appVersion" "/O$outputDirectory" $scriptPath
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup compilation failed"
}

$installerPath = Join-Path $outputDirectory "UnlockMusicDesktop-Setup-windows-x64.exe"
if (-not (Test-Path $installerPath)) {
    throw "Inno Setup did not create the expected installer: $installerPath"
}

Write-Host "Windows x64 installer: $installerPath"
