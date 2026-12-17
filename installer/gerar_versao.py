"""Lê a versão de app/server.py e escreve installer/versao-windows.txt (detalhes do .exe)."""
import re
import sys
from pathlib import Path

raiz = Path(__file__).resolve().parent.parent
v = re.search(r'^VERSION = "([\d.]+)"', (raiz / "app" / "server.py").read_text(encoding="utf-8"), re.M).group(1)
n = tuple(int(x) for x in (v.split(".") + ["0"] * 4)[:4])
(raiz / "installer" / "versao-windows.txt").write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={n}, prodvers={n}),
  kids=[StringFileInfo([StringTable('041604B0', [
    StringStruct('CompanyName', 'TabVault'),
    StringStruct('FileDescription', 'TabVault - tablaturas de guitarra'),
    StringStruct('FileVersion', '{v}'),
    StringStruct('ProductName', 'TabVault'),
    StringStruct('ProductVersion', '{v}')])]),
    VarFileInfo([VarStruct('Translation', [0x0816, 1200])])]
)
""", encoding="utf-8")
print(v)
if len(sys.argv) > 1:
    with open(sys.argv[1], "a", encoding="utf-8") as f:   # GITHUB_OUTPUT
        f.write(f"versao={v}\n")
