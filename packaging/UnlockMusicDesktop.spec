# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

PROJECT_ROOT = Path(SPECPATH).parent

block_cipher = None

hiddenimports = collect_submodules("unlock_music_desktop")


a = Analysis(
    [str(PROJECT_ROOT / "src" / "unlock_music_desktop" / "__main__.py")],
    pathex=[str(PROJECT_ROOT / "src")],
    binaries=[],
    datas=[
        (str(PROJECT_ROOT / "app.png"), "."),
        (str(PROJECT_ROOT / "vendor" / "kgm"), "vendor/kgm"),
        (
            str(PROJECT_ROOT / "src" / "unlock_music_desktop" / "formats" / "kgm_runtime" / "worker.cjs"),
            "unlock_music_desktop/formats/kgm_runtime",
        ),
        (str(PROJECT_ROOT / "vendor" / "qmc"), "vendor/qmc"),
        (
            str(PROJECT_ROOT / "src" / "unlock_music_desktop" / "formats" / "qmc_runtime" / "worker.cjs"),
            "unlock_music_desktop/formats/qmc_runtime",
        ),
    ],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="UnlockMusicDesktop",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    icon=str(PROJECT_ROOT / "app.ico"),
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="UnlockMusicDesktop",
)
