"""Testes da separação programa/dados, da migração e das atualizações.
Correr na pasta principal com:  py -3 -m unittest discover testes"""
import hashlib
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "app"))
os.environ.setdefault("TABVAULT_PASTA", tempfile.mkdtemp(prefix="tabvault-teste-"))

import local  # noqa: E402
from atualizar import Atualizador, versao_tuplo  # noqa: E402


def hash_pasta(p: Path):
    h = hashlib.sha256()
    for f in sorted(p.rglob("*")):
        if f.name.endswith("-shm"):      # memória partilhada temporária do SQLite
            continue
        h.update(f.relative_to(p).as_posix().encode())
        if f.is_file():
            h.update(f.read_bytes())
            h.update(str(f.stat().st_mtime_ns).encode())
    return h.hexdigest()


def fazer_instalacao_antiga(pasta: Path, arquivo: str):
    (pasta / "app").mkdir(parents=True)
    (pasta / "app" / "server.py").write_text("# v0.4.1\n")
    (pasta / "config.ini").write_text(f"[geral]\narquivo = {arquivo}\ndados = dados\nporta = 9000\n"
                                      "organizar_disco = nao\n", encoding="utf-8")
    (pasta / "dados" / "recebidos" / "2026-12-17").mkdir(parents=True)
    (pasta / "dados" / "recebidos" / "2026-12-17" / "nova.txt").write_text("Am C G")
    (pasta / "dados" / "historico.txt").write_text("mover a -> b\n")
    con = sqlite3.connect(pasta / "dados" / "indice.db")
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("create table listas(nome)")
    con.execute("insert into listas values ('Ensaio')")
    con.commit()
    return con   # fica aberta, como se a versão antiga estivesse a correr


class TestConfig(unittest.TestCase):
    def test_mudar_valor_mantem_comentarios(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.ini"
            p.write_text(local.CONFIG_MODELO.format(arquivo="x", porta=8765, organizar="sim"), encoding="utf-8")
            local.mudar_valor("arquivo", r"E:\Tablaturas", path=p)
            local.mudar_valor("chave_github", "github_pat_abc", "atualizacoes", path=p)
            local.mudar_valor("novo", "1", "outra", path=p)
            cp = local.ler_config(p)
            self.assertEqual(cp["geral"]["arquivo"], r"E:\Tablaturas")
            self.assertEqual(cp["geral"]["porta"], "8765")
            self.assertEqual(cp["atualizacoes"]["chave_github"], "github_pat_abc")
            self.assertEqual(cp["outra"]["novo"], "1")
            self.assertIn("# Pasta do arquivo", p.read_text(encoding="utf-8"))


class TestMigracao(unittest.TestCase):
    def test_copia_sem_alterar_a_antiga(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            arquivo = d / "arquivo"
            arquivo.mkdir()
            antiga = d / "Tablaturas-app" / "tablaturas"
            con = fazer_instalacao_antiga(antiga, str(arquivo))
            antes = hash_pasta(antiga)
            r = local._instalacao_antiga(antiga)
            self.assertIsNotNone(r)
            user = d / "Documentos" / "TabVault"
            user.mkdir(parents=True)
            cfg = user / "config.ini"
            cfg.write_text(local.CONFIG_MODELO.format(arquivo="exemplos", porta=8765, organizar="sim"), encoding="utf-8")
            old_user, old_cfg = local.USER_DIR, local.CONFIG_FILE
            local.USER_DIR, local.CONFIG_FILE = user, cfg
            try:
                dest = local.importar_de(antiga, r[0], r[1])
            finally:
                local.USER_DIR, local.CONFIG_FILE = old_user, old_cfg
            self.assertEqual(hash_pasta(antiga), antes, "a instalação antiga não pode mudar")
            con.close()
            self.assertEqual((dest / "recebidos" / "2026-12-17" / "nova.txt").read_text(), "Am C G")
            c2 = sqlite3.connect(dest / "indice.db")
            self.assertEqual(c2.execute("select nome from listas").fetchall(), [("Ensaio",)])
            c2.close()
            cp = local.ler_config(cfg)
            self.assertEqual(cp["geral"]["arquivo"], str(arquivo))
            self.assertEqual(cp["geral"]["porta"], "9000")
            self.assertEqual(cp["geral"]["organizar_disco"], "nao")

    def test_nao_escreve_por_cima(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            orig, dest = d / "a", d / "b"
            orig.mkdir(); dest.mkdir()
            (orig / "historico.txt").write_text("antigo")
            (dest / "historico.txt").write_text("novo")
            local.copiar_dados(orig, dest)
            self.assertEqual((dest / "historico.txt").read_text(), "novo")

    def test_exemplo_relativo_passa_a_usar_os_novos(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            antiga = d / "velha"
            fazer_instalacao_antiga(antiga, r"exemplos\arquivo").close()
            user = d / "TabVault"
            user.mkdir()
            cfg = user / "config.ini"
            cfg.write_text(local.CONFIG_MODELO.format(arquivo=user / "exemplos", porta=8765, organizar="sim"),
                           encoding="utf-8")
            old_user, old_cfg = local.USER_DIR, local.CONFIG_FILE
            local.USER_DIR, local.CONFIG_FILE = user, cfg
            try:
                r = local._instalacao_antiga(antiga)
                local.importar_de(antiga, r[0], r[1])
            finally:
                local.USER_DIR, local.CONFIG_FILE = old_user, old_cfg
            self.assertEqual(local.ler_config(cfg)["geral"]["arquivo"], str(user / "exemplos"))


class TestAtualizador(unittest.TestCase):
    def test_versoes(self):
        self.assertGreater(versao_tuplo("v0.10.0"), versao_tuplo("0.9.3"))
        self.assertGreater(versao_tuplo("0.5.0"), versao_tuplo("0.4.1"))
        self.assertEqual(versao_tuplo("0.5.0"), versao_tuplo("v0.5.0"))

    def test_sem_rede_nao_rebenta(self):
        a = Atualizador("0.5.0", repositorio="hugfil/tablaturas")
        a._pedido = lambda *x, **k: (_ for _ in ()).throw(OSError("sem rede"))
        res = a.verificar()
        self.assertFalse(res["ha_nova"])
        self.assertIn("erro", res)
        self.assertFalse(a.pode_instalar())   # a correr do código, nunca instala


if __name__ == "__main__":
    unittest.main()
