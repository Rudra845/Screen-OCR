# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path


tesseract_dir = Path("Tesseract-OCR")
tesseract_dlls = [
    (str(path), "Tesseract-OCR")
    for path in sorted(tesseract_dir.glob("*.dll"))
]
tesseract_files = [
    (str(tesseract_dir / "tesseract.exe"), "Tesseract-OCR"),
    (
        str(tesseract_dir / "tessdata" / "eng.traineddata"),
        str(tesseract_dir / "tessdata"),
    ),
    (str(tesseract_dir / "doc" / "LICENSE"), "Tesseract-OCR/doc"),
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=tesseract_dlls + tesseract_files,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pandas"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ScreenOCR',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ScreenOCR',
)
