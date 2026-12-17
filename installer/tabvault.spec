# PyInstaller: gera dist/TabVault/TabVault.exe (não precisa de Python instalado).
# Correr na pasta principal:  pyinstaller installer/tabvault.spec
from pathlib import Path

RAIZ = Path(SPECPATH).parent

a = Analysis(
    [str(RAIZ / "app" / "server.py")],
    pathex=[str(RAIZ / "app")],
    datas=[
        (str(RAIZ / "app" / "static"), "static"),
        (str(RAIZ / "exemplos"), "exemplos"),
    ],
    hiddenimports=["pypdf", "local", "atualizar", "db", "metadata", "organizar"],
    excludes=["tkinter", "unittest", "pydoc", "test"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="TabVault",
    icon=str(RAIZ / "installer" / "tabvault.ico"),
    console=False,
    version=str(RAIZ / "installer" / "versao-windows.txt"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="TabVault")
