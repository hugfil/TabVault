"""Atualização automática a partir das versões publicadas no GitHub (Releases).

Só mexe no programa: descarrega o instalador novo e corre-o em modo
silencioso. Os dados do utilizador (Documentos\\TabVault) e o arquivo de
tablaturas não são tocados.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

REPOSITORIO = "hugfil/tablaturas"     # o GitHub redireciona se o nome mudar
API = "https://api.github.com"
INTERVALO = 6 * 3600                  # procurar no máximo de 6 em 6 horas


def versao_tuplo(v: str):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:4]) or (0,)


class Atualizador:
    def __init__(self, versao_atual: str, chave: str = "", repositorio: str = REPOSITORIO):
        self.versao_atual = versao_atual
        self.chave = (chave or "").strip()
        self.repositorio = repositorio
        self.cache = None
        self.cache_t = 0.0
        self.estado = {"a_instalar": False, "progresso": 0, "mensagem": ""}
        self._lock = threading.Lock()

    # -------------------------------------------------------------- GitHub
    def _pedido(self, url, accept="application/vnd.github+json"):
        req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "TabVault-atualizador",
                                                   "X-GitHub-Api-Version": "2022-11-28"})
        if self.chave:
            req.add_header("Authorization", f"Bearer {self.chave}")
        return urllib.request.urlopen(req, timeout=20)

    def verificar(self, forcar=False):
        """Devolve {'atual', 'nova', 'ha_nova', 'notas', ...}. Nunca lança erro."""
        if not forcar and self.cache and time.time() - self.cache_t < INTERVALO:
            return self.cache
        res = {"atual": self.versao_atual, "ha_nova": False}
        try:
            with self._pedido(f"{API}/repos/{self.repositorio}/releases/latest") as r:
                rel = json.load(r)
            nova = rel.get("tag_name", "").lstrip("v")
            inst = next((a for a in rel.get("assets", []) if a["name"].lower().endswith(".exe")), None)
            sha = next((a for a in rel.get("assets", []) if a["name"].lower().endswith(".sha256")), None)
            res.update(nova=nova, notas=rel.get("body") or "", pagina=rel.get("html_url"),
                       ha_nova=bool(inst) and versao_tuplo(nova) > versao_tuplo(self.versao_atual),
                       _inst=inst, _sha=sha)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404) and not self.chave:
                res["erro"] = "O repositório do GitHub é privado: é preciso uma chave de leitura (Definições)."
                res["precisa_chave"] = True
            elif e.code in (401, 403, 404):
                res["erro"] = "A chave do GitHub não foi aceite (pode ter expirado)."
                res["precisa_chave"] = True
            else:
                res["erro"] = f"GitHub respondeu {e.code}"
        except Exception as e:  # noqa: BLE001
            res["erro"] = f"Sem ligação ao GitHub ({e.__class__.__name__})"
        self.cache, self.cache_t = res, time.time()
        return res

    @staticmethod
    def publico(res):
        return {k: v for k, v in (res or {}).items() if not k.startswith("_")}

    # -------------------------------------------------------------- instalar
    def pode_instalar(self):
        return bool(getattr(sys, "frozen", False)) and os.name == "nt"

    def instalar(self, ao_terminar):
        """Descarrega e corre o instalador numa thread. ao_terminar() fecha a app."""
        with self._lock:
            if self.estado["a_instalar"]:
                return False
            self.estado.update(a_instalar=True, progresso=0, mensagem="A descarregar…")
        threading.Thread(target=self._instalar, args=(ao_terminar,), daemon=True).start()
        return True

    def _descarregar(self, asset, destino: Path):
        url = asset["url"] if self.chave else asset["browser_download_url"]
        total = asset.get("size") or 0
        h = hashlib.sha256()
        with self._pedido(url, accept="application/octet-stream") as r, open(destino, "wb") as f:
            feito = 0
            while chunk := r.read(256 * 1024):
                f.write(chunk)
                h.update(chunk)
                feito += len(chunk)
                if total:
                    self.estado["progresso"] = int(feito * 100 / total)
        if total and destino.stat().st_size != total:
            raise IOError("o download ficou incompleto")
        return h.hexdigest()

    def _instalar(self, ao_terminar):
        try:
            res = self.verificar(forcar=True)
            if not res.get("ha_nova"):
                raise RuntimeError(res.get("erro") or "Já tem a versão mais recente.")
            pasta = Path(tempfile.mkdtemp(prefix="tabvault-"))
            exe = pasta / res["_inst"]["name"]
            digest = self._descarregar(res["_inst"], exe)
            if res.get("_sha"):
                with self._pedido(res["_sha"]["url"] if self.chave else res["_sha"]["browser_download_url"],
                                  accept="application/octet-stream") as r:
                    esperado = r.read().decode("ascii", "ignore").split()[0].lower()
                if esperado != digest:
                    raise IOError("o ficheiro descarregado não confere (assinatura SHA-256 diferente)")
            self.estado["mensagem"] = "A instalar… a app volta a abrir sozinha."
            flags = 0x00000008 | 0x00000200   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
            subprocess.Popen([str(exe), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"], creationflags=flags, close_fds=True)
            threading.Timer(1.5, ao_terminar).start()
        except Exception as e:  # noqa: BLE001
            self.estado.update(a_instalar=False, mensagem=f"Não foi possível atualizar: {e}")
