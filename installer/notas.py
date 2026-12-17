"""Tira do NOVIDADES.md o texto da versão pedida (para a página da Release)."""
import re
import sys
from pathlib import Path

v = sys.argv[1]
texto = (Path(__file__).resolve().parent.parent / "NOVIDADES.md").read_text(encoding="utf-8")
m = re.search(rf"(?ms)^## {re.escape(v)}\b.*?\n(.*?)(?=^## |\Z)", texto)
print((m.group(1).strip() if m else f"TabVault {v}") +
      "\n\n**Instalar:** descarregue `TabVault-Setup-" + v + ".exe` e faça duplo clique. "
      "Se já tem o TabVault instalado, ele atualiza-se sozinho (Definições → Atualizações).")
