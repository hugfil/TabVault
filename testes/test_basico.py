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


def conteudos(p: Path):
    """Multiconjunto dos conteúdos de todos os ficheiros (ignora onde estão)."""
    return sorted(hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob("*") if f.is_file())


class TestOrganizar(unittest.TestCase):
    """Mover / mudar nome / criar pasta / desfazer: nada é apagado nem substituído."""

    def setUp(self):
        import server
        self.server = server
        self.tmp = Path(tempfile.mkdtemp())
        self.arquivo = self.tmp / "arquivo"
        shutil.copytree(EXEMPLOS, self.arquivo)
        server.CONFIG_FILE = self.tmp / "config.ini"
        server.CONFIG_FILE.write_text(f"[geral]\narquivo = {self.arquivo}\ndados = {self.tmp / 'dados'}\n", encoding="utf-8")
        self.st = server.State()
        self.st._reindex()
        self.db, self.org = self.st.db, self.st.org
        self.antes = conteudos(self.arquivo)

    def tearDown(self):
        self.db.conn.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def chave(self, q):
        return self.db.search(q)[0]["key"]

    def test_mover_mudar_nome_desfazer(self):
        k = self.chave("greensleeves")
        lid = self.db.list_create("L"); self.db.list_add(lid, k)
        self.db.tag_add([k], "Drop D")
        vf = self.db.vf_create(None, "Folk"); self.db.vf_add(vf, [k])

        self.org.create_folder("", "Folk")
        self.org.move(["Tradicional"], "Folk")
        r = self.org.rename("Folk/Tradicional/Greensleeves.cho", "Greensleeves v2")
        self.assertEqual(r["caminho"], "Folk/Tradicional/Greensleeves v2.cho")   # extensão mantida
        novo = r["chave"]
        self.assertTrue((self.arquivo / "Folk/Tradicional/Greensleeves v2.cho").is_file())
        # listas, tags e pastas virtuais seguem o ficheiro
        self.assertEqual(self.db.list_get(lid)["itens"][0]["key"], novo)
        self.assertEqual(self.db.tags_for(novo), ["Drop D"])
        self.assertEqual(self.db.vf_get(vf)["ficheiros"][0]["key"], novo)
        self.assertEqual(self.db.search("drop")[0]["key"], novo)               # tag pesquisável
        self.assertEqual(conteudos(self.arquivo), self.antes)

        # desfazer tudo pela ordem inversa
        for op in [o for o in self.db.ops() if o["op"] != "criar_pasta"]:
            self.org.undo(op["id"])
        self.assertTrue((self.arquivo / "Tradicional/Greensleeves.cho").is_file())
        self.assertEqual(self.db.list_get(lid)["itens"][0]["relpath"], "Tradicional/Greensleeves.cho")
        self.assertEqual(conteudos(self.arquivo), self.antes)
        with self.assertRaises(ValueError):
            self.org.undo(self.db.ops()[-1]["id"])                              # criar pasta não se desfaz

    def test_recusas(self):
        org = self.org
        with self.assertRaises(ValueError):    # destino já existe: nunca substitui
            org.rename("Tradicional/Scarborough Fair.txt", "Greensleeves.cho")
        (self.arquivo / "Exercícios" / "Greensleeves.cho").write_text("outra versão", encoding="utf-8")
        self.antes = conteudos(self.arquivo)
        r = org.move(["Tradicional/Greensleeves.cho"], "Exercícios")
        self.assertEqual(len(r["erros"]), 1)
        for mau in ("../fora.txt", "a/b", "x:y", "CON", "nome.", ""):
            with self.assertRaises(ValueError):
                org.rename("Tradicional/Scarborough Fair.txt", mau)
        with self.assertRaises(ValueError):
            org.move(["Tradicional/Scarborough Fair.txt"], "../..")
        self.assertEqual(org.move(["Tradicional"], "Tradicional")["erros"][0]["caminho"], "Tradicional")
        with self.assertRaises(ValueError):
            org.create_folder("", "Tradicional")
        self.assertEqual(conteudos(self.arquivo), self.antes)
        self.assertTrue(all(o["op"] for o in self.db.ops()) and not self.db.ops())  # nada foi registado

    def test_movido_fora_da_app(self):
        k = self.chave("greensleeves")
        self.db.tag_add([k], "Dedilhado")
        os.rename(self.arquivo / "Tradicional" / "Greensleeves.cho", self.arquivo / "Beethoven" / "Greens.cho")
        self.st._reindex()
        novo = self.db.search("dedilhado")[0]
        self.assertEqual(novo["relpath"], "Beethoven/Greens.cho")

    def test_pastas_virtuais(self):
        a = self.db.vf_create(None, "Rock"); b = self.db.vf_create(a, "Anos 80")
        self.assertEqual(self.db.vf_all()[1]["caminho"], "Rock › Anos 80")
        with self.assertRaises(ValueError):
            self.db.vf_move(a, b)                                               # dentro de si própria
        self.db.vf_add(b, [self.chave("ode")])
        self.db.vf_delete(a)                                                    # apaga só o virtual
        self.assertEqual(self.db.vf_all(), [])
        self.assertEqual(conteudos(self.arquivo), self.antes)


    def test_dados_e_arvore(self):
        k = self.chave("greensleeves")
        antes = conteudos(self.arquivo)
        self.db.set_meta(k, {"genre": "Folk", "album": "Antigas", "artist": "Anónimo"})
        self.db.reindex_one("arquivo", self.arquivo, "Tradicional/Greensleeves.cho")
        f = self.db.get(k)
        self.assertEqual((f["genre"], f["album"], f["artist"]), ("Folk", "Antigas", "Anónimo"))
        self.assertEqual(self.db.search("folk")[0]["key"], k)                   # género pesquisável
        t = self.db.tree("genero")
        folk = next(c for c in t["filhos"] if c["nome"] == "Folk")
        self.assertEqual(folk["filhos"][0]["nome"], "Anónimo")
        self.assertEqual(t["n"], len(self.db.search("")))
        for v in ("artista", "album", "alfabetica", "pastas", "virtuais"):
            self.db.tree(v)
        # correções seguem o ficheiro quando muda de nome, e voltar ao automático
        r = self.org.rename("Tradicional/Greensleeves.cho", "Green")
        self.assertEqual(self.db.get(r["chave"])["genre"], "Folk")
        self.db.set_meta(r["chave"], {"artist": ""})
        self.db.reindex_one("arquivo", self.arquivo, r["caminho"])
        self.assertEqual(self.db.get(r["chave"])["artist"], "Tradicional")       # da etiqueta {artist:}
        self.assertEqual(conteudos(self.arquivo), antes)                        # conteúdo nunca muda


if __name__ == "__main__":
    unittest.main()
