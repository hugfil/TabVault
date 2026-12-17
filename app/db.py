"""Base de dados SQLite (índice + listas). Fica SEMPRE na pasta de dados da app,
nunca dentro do arquivo."""
import hashlib
import os
import re
import sqlite3
import threading
import time
from pathlib import Path

from metadata import ALL_EXT, extract

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    key TEXT PRIMARY KEY,
    source TEXT NOT NULL,           -- 'arquivo' ou 'recebidos'
    relpath TEXT NOT NULL,
    folder TEXT NOT NULL,
    filename TEXT NOT NULL,
    ext TEXT NOT NULL,
    kind TEXT NOT NULL,
    artist TEXT NOT NULL,
    title TEXT NOT NULL,
    album TEXT NOT NULL,
    size INTEGER NOT NULL,
    mtime REAL NOT NULL,
    seen INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS files_folder ON files(source, folder);
CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING fts5(
    key UNINDEXED, title, artist, album, filename, folder, content, tags,
    tokenize = 'unicode61 remove_diacritics 2'
);
CREATE TABLE IF NOT EXISTS lists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created REAL NOT NULL,
    updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS list_items (
    list_id INTEGER NOT NULL REFERENCES lists(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    pos INTEGER NOT NULL,
    label TEXT NOT NULL,            -- 'Artista - Título' (para mostrar se o ficheiro desaparecer)
    PRIMARY KEY (list_id, key)
);
-- organização virtual (só existe na app; o disco não é tocado)
CREATE TABLE IF NOT EXISTS tags (
    key TEXT NOT NULL,
    tag TEXT NOT NULL COLLATE NOCASE,
    PRIMARY KEY (key, tag)
);
CREATE TABLE IF NOT EXISTS vfolders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_id INTEGER REFERENCES vfolders(id) ON DELETE CASCADE,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS vfolder_items (
    folder_id INTEGER NOT NULL REFERENCES vfolders(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    added REAL NOT NULL,
    PRIMARY KEY (folder_id, key)
);
-- histórico das alterações feitas no disco (criar pasta, mover, mudar nome)
CREATE TABLE IF NOT EXISTS ops (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    time REAL NOT NULL,
    op TEXT NOT NULL,               -- 'criar_pasta' | 'mover' | 'mudar_nome' | 'desfazer'
    tipo TEXT NOT NULL,             -- 'ficheiro' | 'pasta'
    origem TEXT NOT NULL,           -- caminho relativo antes ('' em criar_pasta)
    destino TEXT NOT NULL,          -- caminho relativo depois
    desfeita_por INTEGER,           -- id da operação que a desfez
    desfaz INTEGER                  -- se esta operação é um 'desfazer', qual desfaz
);
"""

REF_TABLES = (("list_items", "list_id"), ("vfolder_items", "folder_id"), ("tags", "tag"))


FILE_COLS = "f.key, f.source, f.relpath, f.folder, f.filename, f.ext, f.kind, f.artist, f.title, f.album, f.size"


def file_key(source: str, relpath: str) -> str:
    """Identificador estável: não muda ao reindexar."""
    norm = relpath.replace("\\", "/").lower()
    return hashlib.sha1(f"{source}:{norm}".encode("utf-8")).hexdigest()[:16]


class DB:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(str(path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA journal_mode = WAL")
        self._migrate()
        self.conn.executescript(SCHEMA)
        self.status = {"a_indexar": False, "ultimo": None, "mensagem": "", "processados": 0}

    def _migrate(self):
        """v0.1 -> v0.2: o índice de pesquisa ganhou a coluna 'tags'. Refaz só o índice
        (listas mantêm-se, porque as chaves dos ficheiros são as mesmas)."""
        cols = [r[1] for r in self.conn.execute("PRAGMA table_info(files_fts)").fetchall()]
        if cols and "tags" not in cols:
            self.conn.execute("DROP TABLE files_fts")
            self.conn.execute("DELETE FROM files")
            self.conn.commit()

    def q(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def x(self, sql, args=()):
        with self.lock:
            cur = self.conn.execute(sql, args)
            self.conn.commit()
            return cur

    # ------------------------------------------------------------ indexação

    def index_root(self, source: str, root: Path):
        """Percorre `root` (só leitura) e atualiza o índice. Incremental."""
        if not root or not root.is_dir():
            # disco desligado: NÃO apaga o índice, para a pesquisa continuar a funcionar
            return {"fonte": source, "ok": False, "erro": f"Pasta não encontrada: {root}"}
        stamp = int(time.time() * 1000)
        novos = atualizados = 0
        unchanged = []
        fresh = []   # ficheiros novos nesta passagem (para detetar ficheiros movidos fora da app)
        existing = {r["key"]: (r["size"], r["mtime"]) for r in
                    self.q("SELECT key, size, mtime FROM files WHERE source=?", (source,))}
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith((".", "$")))
            for fn in filenames:
                p = Path(dirpath) / fn
                ext = p.suffix.lower()
                if ext not in ALL_EXT or fn.startswith((".", "~$")):
                    continue
                try:
                    st = p.stat()
                except OSError:
                    continue
                rel = p.relative_to(root).as_posix()
                key = file_key(source, rel)
                old = existing.get(key)
                self.status["processados"] += 1
                if old and old[0] == st.st_size and abs(old[1] - st.st_mtime) < 1:
                    unchanged.append((stamp, key))
                    continue
                if not self._index_file(source, rel, p, st, stamp):
                    continue
                if not old:
                    fresh.append((key, st.st_size, st.st_mtime, ext))
                if (novos + atualizados) % 200 == 0:
                    with self.lock:
                        self.conn.commit()
                if old:
                    atualizados += 1
                else:
                    novos += 1
        with self.lock:
            self.conn.executemany("UPDATE files SET seen=? WHERE key=?", unchanged)
            self.conn.commit()
        # ficheiros que desapareceram (só porque a pasta existe e foi percorrida)
        gone_rows = self.q("SELECT key, size, mtime, ext FROM files WHERE source=? AND seen<>?", (source, stamp))
        gone = [r["key"] for r in gone_rows]
        # ficheiro que "desapareceu" e outro igual (tamanho, data, extensão) que "apareceu":
        # foi movido/renomeado fora da app -> listas, tags e pastas virtuais seguem-no
        for r in gone_rows:
            if not self.has_refs(r["key"]):
                continue
            cands = [f for f in fresh if f[1] == r["size"] and f[3] == r["ext"] and abs(f[2] - r["mtime"]) < 2]
            if len(cands) == 1:
                self.remap_key(r["key"], cands[0][0])
        with self.lock:
            for k in gone:
                self.conn.execute("DELETE FROM files WHERE key=?", (k,))
                self.conn.execute("DELETE FROM files_fts WHERE key=?", (k,))
            self.conn.commit()
        return {"fonte": source, "ok": True, "novos": novos, "atualizados": atualizados, "removidos": len(gone)}

    def _index_file(self, source, rel, p: Path, st, stamp) -> bool:
        meta = extract(p, rel)
        if meta is None:
            return False
        key = file_key(source, rel)
        fn = p.name
        folder = Path(rel).parent.as_posix()
        folder = "" if folder == "." else folder
        with self.lock:
            self.conn.execute("DELETE FROM files_fts WHERE key=?", (key,))
            self.conn.execute(
                "INSERT OR REPLACE INTO files(key, source, relpath, folder, filename, ext, kind, artist,"
                " title, album, size, mtime, seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (key, source, rel, folder, fn, p.suffix.lower(), meta["kind"], meta["artist"], meta["title"],
                 meta["album"], st.st_size, st.st_mtime, stamp))
            self.conn.execute(
                "INSERT INTO files_fts(key, title, artist, album, filename, folder, content, tags)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (key, meta["title"], meta["artist"], meta["album"], Path(fn).stem,
                 folder.replace("/", " "), meta["content"], self._tags_text(key)))
        return True

    # ------------------------------------------------------------ referências (listas, tags, pastas virtuais)

    def has_refs(self, key) -> bool:
        return any(self.q(f"SELECT 1 FROM {t} WHERE key=? LIMIT 1", (key,)) for t, _ in REF_TABLES)

    def remap_key(self, old, new):
        """O ficheiro mudou de sítio/nome: passa as referências da chave antiga para a nova."""
        if old == new:
            return
        with self.lock:
            for table, _ in REF_TABLES:
                self.conn.execute(f"UPDATE OR IGNORE {table} SET key=? WHERE key=?", (new, old))
                self.conn.execute(f"DELETE FROM {table} WHERE key=?", (old,))
            self.conn.commit()
        self._refresh_fts_tags(new)

    def relocate(self, source, root: Path, old_rel: str, new_rel: str, is_dir: bool):
        """Atualiza o índice depois de um ficheiro/pasta ter sido movido no disco."""
        if is_dir:
            rows = self.q("SELECT key, relpath FROM files WHERE source=? AND relpath LIKE ? ESCAPE '\\'",
                          (source, like_escape(old_rel + "/") + "%"))
            pairs = [(r["key"], new_rel + r["relpath"][len(old_rel):]) for r in rows]
        else:
            r = self.q("SELECT key FROM files WHERE source=? AND relpath=?", (source, old_rel))
            pairs = [(r[0]["key"], new_rel)] if r else []
        stamp = int(time.time() * 1000)
        for old_key, rel in pairs:
            with self.lock:
                self.conn.execute("DELETE FROM files WHERE key=?", (old_key,))
                self.conn.execute("DELETE FROM files_fts WHERE key=?", (old_key,))
            p = root / rel
            try:
                self._index_file(source, rel, p, p.stat(), stamp)
            except OSError:
                pass
            self.remap_key(old_key, file_key(source, rel))
        with self.lock:
            self.conn.commit()
        return len(pairs)

    # ------------------------------------------------------------ tags

    def _tags_text(self, key):
        return " ".join(r["tag"] for r in self.q("SELECT tag FROM tags WHERE key=? ORDER BY tag", (key,)))

    def _refresh_fts_tags(self, key):
        self.x("UPDATE files_fts SET tags=? WHERE key=?", (self._tags_text(key), key))

    def tags_for(self, key):
        return [r["tag"] for r in self.q("SELECT tag FROM tags WHERE key=? ORDER BY tag COLLATE NOCASE", (key,))]

    def tag_add(self, keys, tag):
        tag = re.sub(r"\s+", " ", tag).strip()[:40]
        if not tag:
            raise ValueError("tag vazia")
        for k in keys:
            self.x("INSERT OR IGNORE INTO tags(key, tag) VALUES (?,?)", (k, tag))
            self._refresh_fts_tags(k)

    def tag_remove(self, key, tag):
        self.x("DELETE FROM tags WHERE key=? AND tag=?", (key, tag))
        self._refresh_fts_tags(key)

    def all_tags(self):
        return self.q("SELECT tag, COUNT(*) n FROM tags GROUP BY tag COLLATE NOCASE ORDER BY tag COLLATE NOCASE")

    def files_with_tag(self, tag):
        return self.q(f"SELECT {FILE_COLS} FROM tags t JOIN files f ON f.key=t.key WHERE t.tag=?"
                      " ORDER BY f.artist COLLATE NOCASE, f.title COLLATE NOCASE", (tag,))

    # ------------------------------------------------------------ pastas virtuais

    def vf_all(self):
        rows = self.q("SELECT v.id, v.parent_id, v.name, (SELECT COUNT(*) FROM vfolder_items i WHERE i.folder_id=v.id) n"
                      " FROM vfolders v")
        by_id = {r["id"]: r for r in rows}
        for r in rows:
            names, cur, guard = [], r, 0
            while cur and guard < 50:
                names.append(cur["name"])
                cur = by_id.get(cur["parent_id"])
                guard += 1
            r["caminho"] = " › ".join(reversed(names))
        return sorted(rows, key=lambda r: r["caminho"].lower())

    def vf_get(self, folder_id):
        allf = {r["id"]: r for r in self.vf_all()}
        if folder_id and folder_id not in allf:
            return None
        trail, cur = [], allf.get(folder_id)
        while cur:
            trail.insert(0, {"id": cur["id"], "name": cur["name"]})
            cur = allf.get(cur["parent_id"])
        subs = [r for r in allf.values() if r["parent_id"] == (folder_id or None)]
        subs.sort(key=lambda r: r["name"].lower())
        items = []
        if folder_id:
            items = self.q(f"SELECT i.key, {FILE_COLS.replace('f.key, ', '')}, f.relpath IS NOT NULL disponivel"
                           " FROM vfolder_items i LEFT JOIN files f ON f.key=i.key WHERE i.folder_id=?"
                           " ORDER BY f.artist COLLATE NOCASE, f.title COLLATE NOCASE", (folder_id,))
        return {"id": folder_id, "trilho": trail, "pastas": subs, "ficheiros": items}

    def vf_create(self, parent_id, name):
        name = name.strip()[:80]
        if not name:
            raise ValueError("nome vazio")
        return self.x("INSERT INTO vfolders(parent_id, name) VALUES (?,?)", (parent_id or None, name)).lastrowid

    def vf_rename(self, folder_id, name):
        if not name.strip():
            raise ValueError("nome vazio")
        self.x("UPDATE vfolders SET name=? WHERE id=?", (name.strip()[:80], folder_id))

    def vf_move(self, folder_id, parent_id):
        # impede pôr uma pasta dentro dela própria
        cur = parent_id
        allf = {r["id"]: r for r in self.vf_all()}
        while cur:
            if cur == folder_id:
                raise ValueError("Não é possível pôr uma pasta dentro dela própria.")
            cur = allf.get(cur, {}).get("parent_id")
        self.x("UPDATE vfolders SET parent_id=? WHERE id=?", (parent_id or None, folder_id))

    def vf_delete(self, folder_id):
        """Apaga só a pasta VIRTUAL (e as subpastas virtuais). Nenhum ficheiro é tocado."""
        self.x("DELETE FROM vfolders WHERE id=?", (folder_id,))

    def vf_add(self, folder_id, keys):
        now = time.time()
        for k in keys:
            self.x("INSERT OR IGNORE INTO vfolder_items(folder_id, key, added) VALUES (?,?,?)", (folder_id, k, now))

    def vf_remove(self, folder_id, key):
        self.x("DELETE FROM vfolder_items WHERE folder_id=? AND key=?", (folder_id, key))

    def vfolders_for(self, key):
        ids = {r["folder_id"] for r in self.q("SELECT folder_id FROM vfolder_items WHERE key=?", (key,))}
        return [{"id": r["id"], "caminho": r["caminho"]} for r in self.vf_all() if r["id"] in ids]

    # ------------------------------------------------------------ histórico

    def op_log(self, op, tipo, origem, destino, desfaz=None):
        cur = self.x("INSERT INTO ops(time, op, tipo, origem, destino, desfaz) VALUES (?,?,?,?,?,?)",
                     (time.time(), op, tipo, origem, destino, desfaz))
        if desfaz:
            self.x("UPDATE ops SET desfeita_por=? WHERE id=?", (cur.lastrowid, desfaz))
        return cur.lastrowid

    def ops(self, limit=200):
        return self.q("SELECT * FROM ops ORDER BY id DESC LIMIT ?", (limit,))

    def op_get(self, op_id):
        r = self.q("SELECT * FROM ops WHERE id=?", (op_id,))
        return r[0] if r else None

    # ------------------------------------------------------------ pesquisa

    @staticmethod
    def fts_query(text: str) -> str:
        words = re.findall(r"\w+", text, flags=re.UNICODE)
        return " ".join(f'"{w}"*' for w in words)

    def search(self, text: str, kind: str = "", limit: int = 200):
        cols = FILE_COLS
        args = []
        kind_sql = ""
        if kind:
            kind_sql = " AND f.kind = ?"
        fq = self.fts_query(text)
        if not fq:
            if kind:
                args.append(kind)
            args.append(limit)
            return self.q(f"SELECT {cols} FROM files f WHERE 1=1{kind_sql}"
                          " ORDER BY f.artist COLLATE NOCASE, f.title COLLATE NOCASE LIMIT ?", args)
        args = [fq] + ([kind] if kind else []) + [limit]
        return self.q(
            f"SELECT {cols}, snippet(files_fts, -1, '«', '»', '…', 10) AS trecho"
            f" FROM files_fts JOIN files f ON f.key = files_fts.key"
            f" WHERE files_fts MATCH ?{kind_sql}"
            # pesos: título e artista contam mais do que o conteúdo
            " ORDER BY bm25(files_fts, 0, 10.0, 8.0, 3.0, 4.0, 2.0, 1.0, 6.0) LIMIT ?", args)

    def get(self, key):
        r = self.q("SELECT * FROM files WHERE key=?", (key,))
        return r[0] if r else None

    def browse(self, source: str, folder: str, disk_dirs=None):
        folder = folder.strip("/")
        files = self.q("SELECT key, source, relpath, folder, filename, ext, kind, artist, title, album, size"
                       " FROM files WHERE source=? AND folder=? ORDER BY filename COLLATE NOCASE",
                       (source, folder))
        prefix = folder + "/" if folder else ""
        subs = {}
        for r in self.q("SELECT folder, COUNT(*) n FROM files WHERE source=? AND folder LIKE ? ESCAPE '\\'"
                        " GROUP BY folder", (source, like_escape(prefix) + "%")):
            rest = r["folder"][len(prefix):]
            if not rest:
                continue
            name = rest.split("/", 1)[0]
            subs[name] = subs.get(name, 0) + r["n"]
        for d in disk_dirs or []:        # pastas que existem no disco mas ainda sem tablaturas
            subs.setdefault(d, 0)
        return {"pasta": folder,
                "pastas": [{"nome": k, "n": v} for k, v in sorted(subs.items(), key=lambda kv: kv[0].lower())],
                "ficheiros": files}

    def counts(self):
        return self.q("SELECT source, kind, COUNT(*) n FROM files GROUP BY source, kind")

    # ------------------------------------------------------------ listas

    def lists(self):
        return self.q("SELECT l.id, l.name, l.updated, (SELECT COUNT(*) FROM list_items i WHERE i.list_id=l.id) n"
                      " FROM lists l ORDER BY l.name COLLATE NOCASE")

    def list_get(self, list_id):
        info = self.q("SELECT * FROM lists WHERE id=?", (list_id,))
        if not info:
            return None
        items = self.q(
            "SELECT i.key, i.pos, i.label, f.source, f.relpath, f.filename, f.ext, f.kind, f.artist, f.title, f.size,"
            " f.mtime FROM list_items i LEFT JOIN files f ON f.key = i.key WHERE i.list_id=? ORDER BY i.pos",
            (list_id,))
        for it in items:
            it["disponivel"] = it["relpath"] is not None
        return {**info[0], "itens": items}

    def list_create(self, name):
        now = time.time()
        cur = self.x("INSERT INTO lists(name, created, updated) VALUES (?,?,?)", (name, now, now))
        return cur.lastrowid

    def list_rename(self, list_id, name):
        self.x("UPDATE lists SET name=?, updated=? WHERE id=?", (name, time.time(), list_id))

    def list_delete(self, list_id):
        self.x("DELETE FROM lists WHERE id=?", (list_id,))

    def list_add(self, list_id, key):
        f = self.get(key)
        if not f:
            return False
        label = f"{f['artist']} - {f['title']}" if f["artist"] else f["title"]
        pos = self.q("SELECT COALESCE(MAX(pos), 0) + 1 p FROM list_items WHERE list_id=?", (list_id,))[0]["p"]
        self.x("INSERT OR IGNORE INTO list_items(list_id, key, pos, label) VALUES (?,?,?,?)",
               (list_id, key, pos, label))
        self.x("UPDATE lists SET updated=? WHERE id=?", (time.time(), list_id))
        return True

    def list_remove(self, list_id, key):
        self.x("DELETE FROM list_items WHERE list_id=? AND key=?", (list_id, key))
        self.x("UPDATE lists SET updated=? WHERE id=?", (time.time(), list_id))

    def list_reorder(self, list_id, keys):
        with self.lock:
            for i, k in enumerate(keys):
                self.conn.execute("UPDATE list_items SET pos=? WHERE list_id=? AND key=?", (i + 1, list_id, k))
            self.conn.execute("UPDATE lists SET updated=? WHERE id=?", (time.time(), list_id))
            self.conn.commit()


def like_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
