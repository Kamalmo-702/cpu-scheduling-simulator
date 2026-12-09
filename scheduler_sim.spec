# PyInstaller spec: builds a single-file, windowed executable.
#   Windows:  build.bat        ->  dist\CPU-Scheduling-Simulator.exe
#   Linux:    ./build.sh       ->  dist/CPU-Scheduling-Simulator
# PyInstaller cannot cross-compile: build the Windows .exe on Windows.

block_cipher = None

# Qt modules the app never uses: excluding them keeps the .exe much smaller.
EXCLUDES = [
    "tkinter", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtMultimedia", "PySide6.Qt3DCore",
    "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtBluetooth", "PySide6.QtPositioning",
    "PyQt5", "PyQt6", "IPython", "pytest",
]

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=[("assets/icon.png", "assets"), ("docs/LECTURE_NOTES.md", "docs")],
    hiddenimports=["matplotlib.backends.backend_qtagg", "matplotlib.backends.backend_pdf"],
    hookspath=[],
    runtime_hooks=[],
    excludes=EXCLUDES,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="CPU-Scheduling-Simulator",
    debug=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,          # windowed app: no terminal window
    icon="assets/icon.ico",
)
