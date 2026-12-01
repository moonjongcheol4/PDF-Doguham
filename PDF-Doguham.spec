# PyInstaller 설정 파일 - "PDF 도구함" 실행 파일(.exe) 하나로 묶기
# 사용법:  pyinstaller PDF-Doguham.spec
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

datas = [("icon.ico", "."), ("splash.png", "."), ("icon.png", "."), ("check.png", "."),
         ("라이선스 안내.txt", ".")]
datas += collect_data_files("pypdfium2")
datas += collect_data_files("pypdfium2_raw")
binaries = collect_dynamic_libs("pypdfium2_raw")

# 쓰지 않는 Qt 기능은 빼서 용량 줄이기
excludes = [
    "tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtQml",
    "PySide6.QtQuick", "PySide6.Qt3DCore", "PySide6.QtMultimedia", "PySide6.QtCharts",
    "PySide6.QtDataVisualization", "PySide6.QtNetwork", "PySide6.QtSql", "PySide6.QtPdf",
    "PySide6.QtOpenGL", "PySide6.QtSvg", "numpy",
]

a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=["pypdfium2_raw"],
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)

# 더블클릭하자마자 뜨는 "켜는 중" 화면 (프로그램 압축을 푸는 동안 보여 줌)
splash_parts = []
try:
    splash = Splash("splash.png", binaries=a.binaries, datas=a.datas,
                    text_pos=None, always_on_top=True)
    splash_parts = [splash, splash.binaries]
except BaseException as e:  # 컴퓨터에 따라 만들 수 없으면 켜는 중 화면 없이 진행
    print("[알림] 켜는 중 화면을 넣지 못했어요:", e)

exe = EXE(
    pyz,
    a.scripts,
    *splash_parts,
    a.binaries,
    a.datas,
    [],
    name="PDF-Doguham",
    icon="icon.ico",
    console=False,      # 검은 콘솔 창 없이 실행
    upx=False,
    version="version_info.txt",
)
