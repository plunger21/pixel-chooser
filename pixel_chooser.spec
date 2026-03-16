# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ["launch.py"],
    pathex=[],
    binaries=[],
    datas=[("templates", "templates")],
    hiddenimports=["bs4", "requests", "flask", "werkzeug", "jinja2", "click"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="PixelChooser",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,   # shows a small terminal window so user can see status
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

# Mac .app bundle
app = BUNDLE(
    exe,
    name="PixelChooser.app",
    icon=None,
    bundle_identifier="com.grapheneos.pixelchooser",
)
