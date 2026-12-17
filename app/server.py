"""TabVault — servidor local de tablaturas.

Corre no PC Windows, indexa o arquivo e serve a app web para o telemóvel
Android na rede de casa.

Regras de ouro:
  * NUNCA apaga nada no arquivo e NUNCA escreve por cima de um ficheiro.
  * O conteúdo dos ficheiros do arquivo nunca é alterado (só lido).
  * O arquivo só muda quando o utilizador pede explicitamente para criar uma
    pasta, mover ou mudar o nome (ver organizar.py), e tudo fica no histórico.
  * Índice, listas, tags, pastas virtuais e ficheiros vindos do telemóvel
    ficam em Documentos\\TabVault (ver local.py), separados do programa:
    as atualizações nunca lhes mexem.
"""
import configparser
import json
import mimetypes
import os
import re
import socket
import sys
import tempfile
import threading
import time
import traceback
import unicodedata
import zipfile
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import local  # noqa: E402
from atualizar import Atualizador  # noqa: E402
from db import DB  # noqa: E402
from metadata import decode_text  # noqa: E402
from organizar import Organizer, OrgError  # noqa: E402

VERSION = "0.5.0"
BASE_DIR = local.USER_DIR          # caminhos relativos do config.ini partem daqui
STATIC_DIR = local.STATIC_DIR
CONFIG_FILE = local.CONFIG_FILE

MAX_UPLOAD = 200 * 1024 * 1024


# ====================================================================== config

def load_config():
    cp = configparser.ConfigParser(interpolation=None)
    cp.read(CONFIG_FILE, encoding="utf-8-sig")
    g = cp["geral"] if cp.has_section("geral") else {}
    arquivo = (g.get("arquivo") or "").strip().strip('"')
    dados = (g.get("dados") or "dados").strip().strip('"')
    porta = int(g.get("porta") or 8765)
    a = cp["atualizacoes"] if cp.has_section("atualizacoes") else {}
    procurar = (a.get("procurar") or "sim").strip().lower() not in ("nao", "não", "no", "0", "false")
    chave = (a.get("chave_github") or "").strip()
    organizar = (g.get("organizar_disco") or "sim").strip().lower() not in ("nao", "não", "no", "0", "false")
    dados_p = Path(dados)
    if not dados_p.is_absolute():
        dados_p = BASE_DIR / dados_p
    if os.sep == "/":
        arquivo = arquivo.replace("\\", "/")
    if arquivo and not Path(arquivo).is_absolute():
        arquivo = str((BASE_DIR / arquivo).resolve())
    return {"arquivo": arquivo, "dados": dados_p.resolve(), "porta": porta, "organizar_disco": organizar,
            "procurar_atualizacoes": procurar, "chave_github": chave}


def save_config(arquivo: str):
    """Muda só a linha 'arquivo = …' do config.ini (mantém os comentários)."""
    local.mudar_valor("arquivo", arquivo, path=CONFIG_FILE)


def is_inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


class State:
    def __init__(self):
        self.cfg = load_config()
        self.data_dir: Path = self.cfg["dados"]
        self.archive: Path | None = Path(self.cfg["arquivo"]) if self.cfg["arquivo"] else None
        if self.archive and (is_inside(self.data_dir, self.archive)):
            sys.exit("ERRO: a pasta 'dados' não pode ficar dentro do arquivo (o arquivo é só de leitura).")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.inbox = self.data_dir / "recebidos"
        self.inbox.mkdir(exist_ok=True)
        self.db = DB(self.data_dir / "indice.db")
        self.index_lock = threading.Lock()
        self.org = Organizer(self)
        self.upd = Atualizador(VERSION, self.cfg.get("chave_github", ""))
        self.server = None

    def roots(self):
        return {"arquivo": self.archive, "recebidos": self.inbox}

    def set_archive(self, path: str):
        p = Path(path)
        if is_inside(self.data_dir, p):
            raise ValueError("A pasta de dados da app não pode ficar dentro do arquivo.")
        save_config(path)
        self.archive = p

    def reindex_async(self):
        if self.index_lock.locked():
            return False
        threading.Thread(target=self._reindex, daemon=True).start()
        return True

    def _reindex(self):
        with self.index_lock:
            st = self.db.status
            st.update(a_indexar=True, processados=0, mensagem="A indexar…")
            t0 = time.time()
            try:
                res = [self.db.index_root(src, root) for src, root in self.roots().items() if root]
                st["resultado"] = res
                st["mensagem"] = f"Concluído em {time.time() - t0:.1f}s"
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                st["mensagem"] = f"Erro ao indexar: {e}"
            finally:
                st["a_indexar"] = False
                st["ultimo"] = time.time()

    def file_path(self, rec) -> Path | None:
        root = self.roots().get(rec["source"])
        if not root:
            return None
        p = (root / rec["relpath"]).resolve()
        if not is_inside(p, root):
            return None
        return p

    def write_to_inbox(self, name: str, data: bytes) -> Path:
        """Única função que grava ficheiros. Grava SEMPRE uma cópia nova em dados/recebidos."""
        name = safe_filename(name)
        day = time.strftime("%Y-%m-%d")
        folder = self.inbox / day
        target = folder / name
        stem, ext = target.stem, target.suffix
        i = 2
        while target.exists():                   # nunca substitui: acrescenta (2), (3)…
            target = folder / f"{stem} ({i}){ext}"
            i += 1
        if not is_inside(target, self.inbox):
            raise ValueError("caminho inválido")
        if self.archive and is_inside(target, self.archive):
            raise ValueError("recusado: dentro do arquivo")
        folder.mkdir(parents=True, exist_ok=True)
        with open(target, "xb") as f:            # 'x' = falha se já existir
            f.write(data)
        return target


def safe_filename(name: str) -> str:
    name = unicodedata.normalize("NFC", name or "")
    name = name.replace("\\", "/").split("/")[-1]
    name = re.sub(r'[<>:"|?*\x00-\x1f]', "_", name).strip(" .")
    if not name:
        name = "ficheiro.txt"
    stem, ext = os.path.splitext(name)
    if not ext:
        ext = ".txt"
    return stem[:140] + ext[:10]


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # não envia nada; só descobre a interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


STATE: State = None  # type: ignore


# ====================================================================== HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "TabVault/" + VERSION
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if "--verbose" in sys.argv:
            super().log_message(fmt, *args)

    # ---------------------------------------------------------- utilitários
    def send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def error_json(self, status, msg):
        self.send_json({"erro": msg}, status)

    def read_body(self, limit=MAX_UPLOAD) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        self._body_read = True
        if n > limit:
            raise ValueError("ficheiro demasiado grande")
        return self.rfile.read(n) if n else b""

    def read_json(self):
        raw = self.read_body(1_000_000)
        return json.loads(raw.decode("utf-8")) if raw else {}

    def is_local(self):
        return self.client_address[0] in ("127.0.0.1", "::1")

    def send_file(self, path: Path, ctype=None, download_name=None, cache="no-cache"):
        try:
            size = path.stat().st_size
            f = open(path, "rb")                 # só leitura
        except OSError:
            return self.error_json(404, "Ficheiro não encontrado (o disco está ligado?)")
        with f:
            self.send_response(200)
            self.send_header("Content-Type", ctype or mimetypes.guess_type(path.name)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(size))
            self.send_header("Cache-Control", cache)
            if download_name:
                from urllib.parse import quote
                self.send_header("Content-Disposition", f"inline; filename*=UTF-8''{quote(download_name)}")
            self.end_headers()
            while chunk := f.read(256 * 1024):
                self.wfile.write(chunk)

    # ---------------------------------------------------------- dispatch
    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def do_DELETE(self):
        self.dispatch("DELETE")

    def do_PUT(self):
        self.dispatch("PUT")

    def dispatch(self, method):
        self._body_read = False
        try:
            self._dispatch(method)
        finally:
            # corpo do pedido que ninguém leu: descartar, para não estragar o pedido seguinte (keep-alive)
            n = int(self.headers.get("Content-Length") or 0)
            if not self._body_read and 0 < n <= MAX_UPLOAD:
                try:
                    self.rfile.read(n)
                except OSError:
                    pass
            elif not self._body_read and n > MAX_UPLOAD:
                self.close_connection = True

    def _dispatch(self, method):
        url = urlparse(self.path)
        path = unquote(url.path)
        qs = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            for m, pattern, fn in ROUTES:
                if m != method:
                    continue
                mt = re.fullmatch(pattern, path)
                if mt:
                    return fn(self, qs, *mt.groups())
            if method == "GET":
                return self.static(path)
            self.error_json(404, "não encontrado")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except ValueError as e:
            self.error_json(400, str(e))
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            try:
                self.error_json(500, f"erro interno: {e}")
            except Exception:  # noqa: BLE001
                pass

    def static(self, path):
        if path in ("/", ""):
            path = "/index.html"
        p = (STATIC_DIR / path.lstrip("/")).resolve()
        if not is_inside(p, STATIC_DIR) or not p.is_file():
            # app de página única: qualquer outro caminho mostra a app
            p = STATIC_DIR / "index.html"
        ctype = None
        if p.suffix == ".webmanifest":
            ctype = "application/manifest+json"
        elif p.suffix == ".js":
            ctype = "text/javascript; charset=utf-8"
        self.send_file(p, ctype=ctype)

    # ---------------------------------------------------------- API
    def api_status(self, qs):
        st = STATE
        arch = st.archive
        self.send_json({
            "versao": VERSION,
            "arquivo": str(arch) if arch else "",
            "arquivo_ligado": bool(arch and arch.is_dir()),
            "recebidos": str(st.inbox),
            "indexacao": {k: v for k, v in st.db.status.items()},
            "contagens": st.db.counts(),
            "endereco": f"http://{lan_ip()}:{st.cfg['porta']}",
            "local": self.is_local(),
            "organizar_disco": st.cfg.get("organizar_disco", True),
            "pasta_utilizador": str(local.USER_DIR),
            "dados": str(st.data_dir),
            "instalada": local.FROZEN,
        })

    def api_reindex(self, qs):
        started = STATE.reindex_async()
        self.send_json({"ok": True, "iniciado": started})

    def api_config(self, qs):
        if not self.is_local():
            return self.error_json(403, "Só é possível mudar a configuração no próprio PC.")
        body = self.read_json()
        path = (body.get("arquivo") or "").strip().strip('"')
        if not path or not Path(path).is_dir():
            return self.error_json(400, f"A pasta não existe: {path}")
        STATE.set_archive(path)
        STATE.reindex_async()
        self.send_json({"ok": True})

    # ---------------------------------------------------------- atualizações
    def api_update_check(self, qs):
        if not STATE.cfg.get("procurar_atualizacoes", True) and qs.get("forcar") != "1":
            return self.send_json({"atual": VERSION, "ha_nova": False, "desligado": True})
        res = Atualizador.publico(STATE.upd.verificar(forcar=qs.get("forcar") == "1"))
        res["pode_instalar"] = STATE.upd.pode_instalar()
        res["tem_chave"] = bool(STATE.upd.chave)
        res["estado"] = STATE.upd.estado
        self.send_json(res)

    def api_update_install(self, qs):
        if not self.is_local():
            return self.error_json(403, "Só é possível atualizar no próprio PC.")
        if not STATE.upd.pode_instalar():
            return self.error_json(400, "A atualização automática só funciona na versão instalada (TabVault-Setup).")
        self.send_json({"ok": STATE.upd.instalar(parar_servidor)})

    def api_update_key(self, qs):
        if not self.is_local():
            return self.error_json(403, "Só é possível mudar a configuração no próprio PC.")
        chave = str(self.read_json().get("chave") or "").strip()
        if chave and not re.fullmatch(r"[A-Za-z0-9_]{20,255}", chave):
            return self.error_json(400, "Esta chave não parece válida (deve começar por github_pat_…).")
        local.mudar_valor("chave_github", chave, "atualizacoes", path=CONFIG_FILE)
        STATE.cfg["chave_github"] = chave
        STATE.upd.chave = chave
        self.send_json(Atualizador.publico(STATE.upd.verificar(forcar=True)))

    def api_quit(self, qs):
        if not self.is_local():
            return self.error_json(403, "Só é possível fechar a app no próprio PC.")
        self.send_json({"ok": True})
        threading.Timer(0.5, parar_servidor).start()

    # ---------------------------------------------------------- versões antigas
    def api_old_find(self, qs):
        if not self.is_local():
            return self.error_json(403, "Só no próprio PC.")
        self.send_json([{"pasta": str(p), "dados": str(d)} for p, _, d in local.procurar_instalacoes_antigas()])

    def api_old_import(self, qs):
        if not self.is_local():
            return self.error_json(403, "Só no próprio PC.")
        pasta = Path(str(self.read_json().get("pasta") or "").strip().strip('"'))
        r = local._instalacao_antiga(pasta)
        if not r:
            return self.error_json(400, "Não encontrei aí uma versão anterior (pasta com config.ini e dados\\indice.db).")
        destino = local.USER_DIR / ("dados-importados-" + time.strftime("%Y%m%d-%H%M%S"))
        local.importar_de(pasta, r[0], r[1], destino)
        local.mudar_valor("dados", destino.name)
        self.send_json({"ok": True, "mensagem": "Dados importados. A app vai reiniciar."})
        threading.Timer(0.5, reiniciar).start()

    def api_search(self, qs):
        res = STATE.db.search(qs.get("q", ""), qs.get("tipo", ""), int(qs.get("limite", 200)))
        self.send_json(res)

    def api_browse(self, qs):
        src = qs.get("fonte", "arquivo")
        if src not in ("arquivo", "recebidos"):
            return self.error_json(400, "fonte inválida")
        pasta = qs.get("pasta", "")
        dirs = STATE.org.subdirs(pasta) if src == "arquivo" else None
        self.send_json(STATE.db.browse(src, pasta, dirs))

    def api_info(self, qs, key):
        rec = STATE.db.get(key)
        if not rec:
            return self.error_json(404, "não encontrado")
        rec["tags"] = STATE.db.tags_for(key)
        rec["editado"] = STATE.db.meta_overrides(key)
        rec["pastas_virtuais"] = STATE.db.vfolders_for(key)
        self.send_json(rec)

    def api_file(self, qs, key):
        rec = STATE.db.get(key)
        if not rec:
            return self.error_json(404, "não encontrado")
        p = STATE.file_path(rec)
        if not p:
            return self.error_json(404, "não encontrado")
        self.send_file(p, download_name=rec["filename"])

    def api_text(self, qs, key):
        rec = STATE.db.get(key)
        if not rec or rec["kind"] not in ("texto", "chordpro"):
            return self.error_json(404, "não encontrado")
        p = STATE.file_path(rec)
        try:
            with open(p, "rb") as f:
                text = decode_text(f.read(2_000_000))
        except OSError:
            return self.error_json(404, "Ficheiro não encontrado (o disco está ligado?)")
        body = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def api_upload(self, qs):
        name = unquote(self.headers.get("X-Nome") or "")
        data = self.read_body()
        if not data:
            return self.error_json(400, "ficheiro vazio")
        target = STATE.write_to_inbox(name, data)
        STATE.reindex_async()
        self.send_json({"ok": True, "guardado_como": str(target.relative_to(STATE.inbox).as_posix())})

    # listas
    def api_lists(self, qs):
        self.send_json(STATE.db.lists())

    def api_list_create(self, qs):
        name = (self.read_json().get("nome") or "").strip() or "Nova lista"
        self.send_json({"id": STATE.db.list_create(name[:100])})

    def api_list_get(self, qs, lid):
        data = STATE.db.list_get(int(lid))
        if not data:
            return self.error_json(404, "lista não encontrada")
        self.send_json(data)

    def api_list_update(self, qs, lid):
        body = self.read_json()
        if "nome" in body:
            STATE.db.list_rename(int(lid), str(body["nome"])[:100])
        if "ordem" in body:
            STATE.db.list_reorder(int(lid), [str(k) for k in body["ordem"]])
        self.send_json({"ok": True})

    def api_list_delete(self, qs, lid):
        STATE.db.list_delete(int(lid))
        self.send_json({"ok": True})

    def api_list_add(self, qs, lid):
        keys = self.read_json().get("chaves") or []
        n = sum(1 for k in keys if STATE.db.list_add(int(lid), str(k)))
        self.send_json({"ok": True, "adicionados": n})

    def api_list_remove(self, qs, lid, key):
        STATE.db.list_remove(int(lid), key)
        self.send_json({"ok": True})

    def api_list_zip(self, qs, lid):
        data = STATE.db.list_get(int(lid))
        if not data:
            return self.error_json(404, "lista não encontrada")
        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
                used = set()
                for i, it in enumerate(data["itens"], 1):
                    if not it["disponivel"]:
                        continue
                    p = STATE.file_path(it)
                    if not p or not p.is_file():
                        continue
                    arc = safe_filename(f"{i:02d} - {it['label']}{it['ext']}")
                    while arc in used:
                        arc = "_" + arc
                    used.add(arc)
                    z.write(p, arc)
            size = tmp.tell()
            tmp.seek(0)
            from urllib.parse import quote
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Length", str(size))
            self.send_header("Content-Disposition",
                             f"attachment; filename*=UTF-8''{quote(safe_filename(data['name'] + '.zip'))}")
            self.end_headers()
            while chunk := tmp.read(256 * 1024):
                self.wfile.write(chunk)

    # árvore e dados da música
    def api_tree(self, qs):
        vista = qs.get("vista", "artista")
        if vista not in ("artista", "genero", "album", "alfabetica", "pastas", "virtuais"):
            return self.error_json(400, "vista inválida")
        self.send_json(STATE.db.tree(vista))

    def api_genres(self, qs):
        self.send_json(STATE.db.genres())

    def api_meta(self, qs):
        """Corrige/acrescenta artista, título, álbum ou género. Fica só na app; o ficheiro não é tocado."""
        b = self.read_json()
        keys = [str(k) for k in b.get("chaves") or []]
        valores = b.get("valores") or {}
        n = 0
        for k in keys:
            rec = STATE.db.get(k)
            if not rec:
                continue
            STATE.db.set_meta(k, valores)
            root = STATE.roots().get(rec["source"])
            try:
                STATE.db.reindex_one(rec["source"], root, rec["relpath"])
            except (OSError, TypeError):   # disco desligado: atualiza só o índice
                STATE.db.apply_overrides_row(k)
            n += 1
        self.send_json({"ok": True, "alterados": n})

    # tags
    def api_tags(self, qs):
        self.send_json(STATE.db.all_tags())

    def api_tag_files(self, qs):
        self.send_json(STATE.db.files_with_tag(qs.get("tag", "")))

    def api_tag_add(self, qs):
        b = self.read_json()
        STATE.db.tag_add([str(k) for k in b.get("chaves") or []], str(b.get("tag") or ""))
        self.send_json({"ok": True})

    def api_tag_remove(self, qs):
        b = self.read_json()
        STATE.db.tag_remove(str(b.get("chave")), str(b.get("tag")))
        self.send_json({"ok": True})

    # pastas virtuais
    def api_vf_all(self, qs):
        self.send_json(STATE.db.vf_all())

    def api_vf_get(self, qs, fid):
        data = STATE.db.vf_get(int(fid))
        if data is None:
            return self.error_json(404, "pasta virtual não encontrada")
        self.send_json(data)

    def api_vf_create(self, qs):
        b = self.read_json()
        self.send_json({"id": STATE.db.vf_create(b.get("pai") or None, str(b.get("nome") or ""))})

    def api_vf_update(self, qs, fid):
        b = self.read_json()
        if "nome" in b:
            STATE.db.vf_rename(int(fid), str(b["nome"]))
        if "pai" in b:
            STATE.db.vf_move(int(fid), b["pai"] or None)
        self.send_json({"ok": True})

    def api_vf_delete(self, qs, fid):
        STATE.db.vf_delete(int(fid))
        self.send_json({"ok": True})

    def api_vf_add(self, qs, fid):
        STATE.db.vf_add(int(fid), [str(k) for k in self.read_json().get("chaves") or []])
        self.send_json({"ok": True})

    def api_vf_remove(self, qs, fid, key):
        STATE.db.vf_remove(int(fid), key)
        self.send_json({"ok": True})

    # organizar o disco
    def api_disk_dirs(self, qs):
        self.send_json(STATE.org.list_dirs())

    def api_disk_mkdir(self, qs):
        b = self.read_json()
        self.send_json(STATE.org.create_folder(str(b.get("pasta") or ""), str(b.get("nome") or "")))

    def api_disk_rename(self, qs):
        b = self.read_json()
        self.send_json(STATE.org.rename(str(b.get("caminho") or ""), str(b.get("nome") or "")))

    def api_disk_move(self, qs):
        b = self.read_json()
        self.send_json(STATE.org.move([str(x) for x in b.get("caminhos") or []], str(b.get("destino") or "")))

    def api_history(self, qs):
        self.send_json(STATE.db.ops())

    def api_undo(self, qs, op_id):
        self.send_json(STATE.org.undo(int(op_id)))


ROUTES = [
    ("GET", r"/api/estado", Handler.api_status),
    ("POST", r"/api/reindexar", Handler.api_reindex),
    ("POST", r"/api/config", Handler.api_config),
    ("GET", r"/api/atualizacao", Handler.api_update_check),
    ("POST", r"/api/atualizacao/instalar", Handler.api_update_install),
    ("POST", r"/api/atualizacao/chave", Handler.api_update_key),
    ("POST", r"/api/sair", Handler.api_quit),
    ("GET", r"/api/versao-antiga", Handler.api_old_find),
    ("POST", r"/api/versao-antiga/importar", Handler.api_old_import),
    ("GET", r"/api/pesquisa", Handler.api_search),
    ("GET", r"/api/pastas", Handler.api_browse),
    ("GET", r"/api/info/([0-9a-f]{16})", Handler.api_info),
    ("GET", r"/api/ficheiro/([0-9a-f]{16})", Handler.api_file),
    ("GET", r"/api/texto/([0-9a-f]{16})", Handler.api_text),
    ("POST", r"/api/enviar", Handler.api_upload),
    ("GET", r"/api/listas", Handler.api_lists),
    ("POST", r"/api/listas", Handler.api_list_create),
    ("GET", r"/api/listas/(\d+)", Handler.api_list_get),
    ("PUT", r"/api/listas/(\d+)", Handler.api_list_update),
    ("DELETE", r"/api/listas/(\d+)", Handler.api_list_delete),
    ("POST", r"/api/listas/(\d+)/itens", Handler.api_list_add),
    ("DELETE", r"/api/listas/(\d+)/itens/([0-9a-f]{16})", Handler.api_list_remove),
    ("GET", r"/api/listas/(\d+)/zip", Handler.api_list_zip),
    ("GET", r"/api/arvore", Handler.api_tree),
    ("GET", r"/api/generos", Handler.api_genres),
    ("POST", r"/api/dados-musica", Handler.api_meta),
    ("GET", r"/api/tags", Handler.api_tags),
    ("GET", r"/api/tags/ficheiros", Handler.api_tag_files),
    ("POST", r"/api/tags", Handler.api_tag_add),
    ("POST", r"/api/tags/remover", Handler.api_tag_remove),
    ("GET", r"/api/virtuais", Handler.api_vf_all),
    ("GET", r"/api/virtuais/(\d+)", Handler.api_vf_get),
    ("POST", r"/api/virtuais", Handler.api_vf_create),
    ("PUT", r"/api/virtuais/(\d+)", Handler.api_vf_update),
    ("DELETE", r"/api/virtuais/(\d+)", Handler.api_vf_delete),
    ("POST", r"/api/virtuais/(\d+)/itens", Handler.api_vf_add),
    ("DELETE", r"/api/virtuais/(\d+)/itens/([0-9a-f]{16})", Handler.api_vf_remove),
    ("GET", r"/api/disco/pastas", Handler.api_disk_dirs),
    ("POST", r"/api/disco/criar-pasta", Handler.api_disk_mkdir),
    ("POST", r"/api/disco/mudar-nome", Handler.api_disk_rename),
    ("POST", r"/api/disco/mover", Handler.api_disk_move),
    ("GET", r"/api/historico", Handler.api_history),
    ("POST", r"/api/historico/(\d+)/desfazer", Handler.api_undo),
]


def parar_servidor():
    """Fecha a app (usado ao atualizar e no botão «Fechar o TabVault»)."""
    srv = STATE.server if STATE else None
    if srv:
        threading.Thread(target=srv.shutdown, daemon=True).start()


def reiniciar():
    """Volta a arrancar a app (depois de importar dados)."""
    import subprocess
    if local.FROZEN:
        cmd = [sys.executable, "--sem-browser"]
    else:
        cmd = [sys.executable, str(Path(__file__).resolve()), *[a for a in sys.argv[1:] if a != "--abrir"]]
    parar_servidor()
    time.sleep(1.5)
    subprocess.Popen(cmd, close_fds=True)


def ja_a_correr(porta) -> bool:
    """Há outro TabVault nesta porta? (duplo clique no atalho com a app já aberta)"""
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/estado", timeout=2) as r:
            return r.headers.get("Server", "").startswith(("TabVault/", "Tablaturas/"))
    except Exception:  # noqa: BLE001
        return False


def preparar_registo():
    """Na versão instalada não há janela: as mensagens vão para tabvault.log."""
    if not local.FROZEN:
        return
    try:
        local.USER_DIR.mkdir(parents=True, exist_ok=True)
        if local.LOG_FILE.exists() and local.LOG_FILE.stat().st_size > 2_000_000:
            local.LOG_FILE.replace(local.LOG_FILE.with_suffix(".log.1"))
        f = open(local.LOG_FILE, "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = f
    except OSError:
        import io
        sys.stdout = sys.stderr = io.StringIO()


def main():
    global STATE
    mimetypes.add_type("text/plain", ".cho")
    mimetypes.add_type("text/plain", ".chopro")
    mimetypes.add_type("text/plain", ".chordpro")
    mimetypes.add_type("text/plain", ".tab")
    mimetypes.add_type("application/vnd.recordare.musicxml+xml", ".musicxml")
    mimetypes.add_type("application/vnd.recordare.musicxml", ".mxl")
    preparar_registo()
    print(time.strftime("%Y-%m-%d %H:%M:%S"), f"TabVault {VERSION}")
    abrir = "--abrir" in sys.argv or (local.FROZEN and "--sem-browser" not in sys.argv)
    porta = int(load_config()["porta"]) if CONFIG_FILE.exists() else 8765
    if "--porta" in sys.argv:
        porta = int(sys.argv[sys.argv.index("--porta") + 1])
    if ja_a_correr(porta):
        print("O TabVault já está a correr: só abro o browser.")
        if abrir:
            import webbrowser
            webbrowser.open(f"http://localhost:{porta}")
        return
    migrado = local.preparar()
    if migrado:
        print(f" Dados da versão anterior copiados de {migrado} (a pasta antiga não foi alterada).")
    STATE = State()
    STATE.cfg["porta"] = porta
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", porta), Handler)
    except OSError as e:
        print(f"ERRO: a porta {porta} está ocupada por outro programa ({e}).")
        if local.FROZEN:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, f"A porta {porta} está ocupada por outro programa.\n"
                                             f"Muda a porta em {CONFIG_FILE}.", "TabVault", 0x10)
        sys.exit(1)
    srv.daemon_threads = True
    STATE.server = srv
    print("=" * 60)
    print(f" TabVault {VERSION} — servidor local")
    print("=" * 60)
    print(f" Arquivo (só leitura): {STATE.archive or '(ainda não configurado)'}")
    print(f" Dados da app:         {STATE.data_dir}")
    print()
    print(f" No PC:        http://localhost:{porta}")
    print(f" No telemóvel: http://{lan_ip()}:{porta}   (mesma rede Wi-Fi)")
    print()
    print(" Para parar: fechar esta janela ou Ctrl+C")
    print("=" * 60)
    STATE.reindex_async()
    if abrir:
        import webbrowser
        threading.Timer(1.0, webbrowser.open, (f"http://localhost:{porta}",)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        print("O servidor parou.")


if __name__ == "__main__":
    main()
