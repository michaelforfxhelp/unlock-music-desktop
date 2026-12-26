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

## GitHub Actions releases

The Windows workflow runs the test suite and builds the x64 application on
pull requests to `main`, pushes to `main`, and version tags. Each successful
build is also uploaded as a downloadable Actions artifact. Pushing a version
tag creates a GitHub Release with a portable ZIP attached.

Keep the tag version equal to the `version` in `pyproject.toml`. For example:

```powershell
git tag v0.1.0
git push origin v0.1.0
```

The KGM and QMC decoders currently require Node.js to be installed and available
on `PATH`; the portable ZIP does not bundle Node.js.
