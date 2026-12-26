Param(
    [switch]$Clean,
    [switch]$SkipTests
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

if ($Clean) {
    Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
}

if (-not $env:VIRTUAL_ENV) {
    if (-not (Test-Path .venv\Scripts\python.exe)) {
        py -3.12 -m venv .venv
    }
}

$python = Resolve-Path .venv\Scripts\python.exe
& $python -m pip install -e ".[packaging,test]"

if (-not $SkipTests) {
    & $python -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw "Tests failed" }
}

& $python -m PyInstaller --noconfirm packaging\UnlockMusicDesktop.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

Write-Host "Windows x64 build output: $PWD\dist\UnlockMusicDesktop"
