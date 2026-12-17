"""Tira do NOVIDADES.md o texto da versão pedida (para a página da Release)."""
import re
import sys
from pathlib import Path

v = sys.argv[1]
texto = (Path(__file__).resolve().parent.parent / "NOVIDADES.md").read_text(encoding="utf-8")
m = re.search(rf"(?ms)^## {re.escape(v)}\b.*?\n(.*?)(?=^## |\Z)", texto)
notas = ((m.group(1).strip() if m else f"TabVault {v}") +
      "\n\n**Instalar:** descarregue `TabVault-Setup-" + v + ".exe` e faça duplo clique. "
      "Se já tem o TabVault instalado, ele atualiza-se sozinho (Definições → Atualizações).")
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(notas, encoding="utf-8")
else:
    sys.stdout.buffer.write(notas.encode("utf-8"))
