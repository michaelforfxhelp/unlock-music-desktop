# Unlock Music Desktop

Python desktop application using PySide6 and qasync to process local music files.

## Run from source

From the `unlock-music-desktop` directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m unlock_music_desktop
```

## Build on Windows

From the project directory, run the existing x64 build script:

```powershell
.\scripts\build_windows_x64.ps1 -Clean
```

The portable application folder is written to `dist\UnlockMusicDesktop`.
To create the Windows installer after building the application, install Inno
Setup 6.4.3 and run:

```powershell
.\scripts\build_windows_installer.ps1
```

The installer is written to
`dist\UnlockMusicDesktop-Setup-windows-x64.exe`. It installs for the current
Windows user, creates a Start Menu shortcut, offers an optional desktop
shortcut, and registers an uninstaller. The portable application folder
remains available separately.

## GitHub Actions releases

The Windows workflow runs the test suite and builds the x64 application on
pull requests to `main`, pushes to `main`, and version tags. Each successful
build uploads the portable ZIP and Windows installer as a downloadable Actions
artifact. Pushing a version tag creates a GitHub Release with both packages
attached.

Keep the tag version equal to the `version` in `pyproject.toml`. For example:

```powershell
git tag v0.1.0
git push origin v0.1.0
```

KGM/KGMA/VPR and QMC decoding use native Python implementations. The portable
ZIP does not require Node.js or a WebAssembly runtime.
