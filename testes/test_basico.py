"""Testes automáticos. Correr na pasta principal com:  py -3 -m unittest discover testes"""
import hashlib
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "app"))

import metadata  # noqa: E402
from db import DB  # noqa: E402

EXEMPLOS = BASE / "exemplos" / "arquivo"


def gp_string(s):
    b = s.encode("cp1252")
    return struct.pack("<i", len(b) + 1) + bytes([len(b)]) + b


def fazer_gp5(path, titulo, artista):
    versao = b"FICHIER GUITAR PRO v5.00"
    data = bytes([len(versao)]) + versao.ljust(30, b"\0")
    data += gp_string(titulo) + gp_string("") + gp_string(artista) + gp_string("Álbum")
    path.write_bytes(data + b"\0" * 64)


def hash_pasta(p: Path):
    h = hashlib.sha256()
    for f in sorted(p.rglob("*")):
        h.update(f.relative_to(p).as_posix().encode())
        if f.is_file():
            st = f.stat()
            h.update(f.read_bytes())
            h.update(str(st.st_mtime_ns).encode())
    return h.hexdigest()


class TestMetadados(unittest.TestCase):
    def test_nomes(self):
        self.assertEqual(metadata.guess_from_path("Xutos & Pontapés/À Minha Maneira.txt"),
                         ("Xutos & Pontapés", "À Minha Maneira"))
        self.assertEqual(metadata.guess_from_path("Guitar Pro/Metallica - One.gp5"), ("Metallica", "One"))
        self.assertEqual(metadata.guess_from_path("M/Madredeus/Haja o Que Houver (tab).pdf"),
                         ("Madredeus", "Haja o Que Houver"))
        self.assertEqual(metadata.guess_from_path("2026-12-17/Solta.txt"), ("", "Solta"))

    def test_gp5(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.gp5"
            fazer_gp5(p, "Canção", "Artista Teste")
            m = metadata.extract(p, "pasta/x.gp5")
            self.assertEqual((m["title"], m["artist"], m["album"]), ("Canção", "Artista Teste", "Álbum"))

    def test_exemplos(self):
        m = metadata.extract(EXEMPLOS / "Beethoven" / "Ode à Alegria.gp", "Beethoven/Ode à Alegria.gp")
        self.assertEqual((m["title"], m["artist"]), ("Ode à Alegria", "Beethoven"))
        m = metadata.extract(EXEMPLOS / "Tradicional" / "Greensleeves.cho", "Tradicional/Greensleeves.cho")
        self.assertEqual(m["kind"], "chordpro")
        self.assertNotIn("[Am]", m["content"])


class TestServidor(unittest.TestCase):
    """Arranca o servidor numa cópia temporária e confirma que o arquivo nunca é alterado."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.arquivo = cls.tmp / "arquivo"
        shutil.copytree(EXEMPLOS, cls.arquivo)
        fazer_gp5(cls.arquivo / "Teste - Solo.gp5", "Solo de Teste", "Banda X")
        cls.hash_antes = hash_pasta(cls.arquivo)
        import server
        server.CONFIG_FILE = cls.tmp / "config.ini"
        server.CONFIG_FILE.write_text(f"[geral]\narquivo = {cls.arquivo}\ndados = {cls.tmp / 'dados'}\n", encoding="utf-8")
        server.STATE = server.State()
        server.STATE._reindex()
        cls.srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.server = server

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.server.STATE.db.conn.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def get(self, path):
        with urllib.request.urlopen(self.base + path) as r:
            return json.loads(r.read())

    def send(self, path, body=b"", method="POST", headers=None):
        req = urllib.request.Request(self.base + path, data=body, method=method, headers=headers or {})
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())

    def test_1_pesquisa(self):
        self.assertEqual(self.get("/api/pesquisa?q=solo")[0]["artist"], "Banda X")
        r = self.get("/api/pesquisa?q=pentatonica%20la")          # sem acentos encontra "pentatónica de Lá"
        self.assertTrue(any("pentatónica" in x["title"] for x in r))
        self.assertEqual(self.get("/api/pesquisa?q=orleans")[0]["title"], "House of the Rising Sun")
        self.assertTrue(all(x["kind"] == "guitarpro" for x in self.get("/api/pesquisa?q=&tipo=guitarpro")))

    def test_2_listas_e_envios(self):
        lid = self.send("/api/listas", json.dumps({"nome": "Ensaio"}).encode())["id"]
        chave = self.get("/api/pesquisa?q=greensleeves")[0]["key"]
        self.send(f"/api/listas/{lid}/itens", json.dumps({"chaves": [chave]}).encode())
        self.assertEqual(len(self.get(f"/api/listas/{lid}")["itens"]), 1)
        nome = urllib.parse.quote("Greensleeves.cho")
        a = self.send("/api/enviar", b"{title: Copia}", headers={"X-Nome": nome})["guardado_como"]
        b = self.send("/api/enviar", b"{title: Copia 2}", headers={"X-Nome": nome})["guardado_como"]
        self.assertNotEqual(a, b)                                    # nunca substitui
        mal = self.send("/api/enviar", b"x", headers={"X-Nome": "..%2F..%2F..%2Farquivo%2Fmau.txt"})
        self.assertNotIn("..", mal["guardado_como"])

    def test_3_arquivo_intacto(self):
        # depois de indexar, pesquisar, criar listas, enviar ficheiros e descarregar zip:
        urllib.request.urlopen(self.base + "/api/listas/1/zip").read()
        self.server.STATE._reindex()
        self.assertEqual(hash_pasta(self.arquivo), self.hash_antes, "o arquivo foi alterado!")
        self.assertFalse(any(self.arquivo.rglob("*.db")))

    def test_4_dados_dentro_do_arquivo_recusado(self):
        with self.assertRaises(ValueError):
            self.server.STATE.set_archive(str(self.tmp))  # a pasta 'dados' ficaria dentro do arquivo


import urllib.parse  # noqa: E402

if __name__ == "__main__":
    unittest.main()
