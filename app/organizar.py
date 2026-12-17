"""Organizar o arquivo no disco: criar pastas, mover e mudar nomes.

Regras (garantidas aqui e verificadas nos testes):
  * NUNCA apaga ficheiros nem pastas. Não existe nenhuma função para isso.
  * NUNCA substitui: se o destino já existir, a operação é recusada.
  * Só trabalha dentro da pasta do arquivo (nada sai nem entra de fora).
  * Usa só os.rename / os.mkdir (nunca copiar+apagar).
  * Cada operação fica no histórico e pode ser desfeita (exceto criar pasta,
    porque desfazer isso seria apagar a pasta).
"""
import os
import re
import time
from pathlib import Path

from db import file_key

INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


class OrgError(ValueError):
    pass


def validate_name(name: str) -> str:
    name = (name or "").strip()
    if not name or name in (".", ".."):
        raise OrgError("O nome não pode ficar vazio.")
    if INVALID.search(name):
        raise OrgError('O nome não pode ter nenhum destes caracteres: \\ / : * ? " < > |')
    if name.endswith((".", " ")):
        raise OrgError("O nome não pode acabar em ponto ou espaço (o Windows não aceita).")
    if name.split(".")[0].lower() in RESERVED:
        raise OrgError("Esse nome é reservado pelo Windows.")
    if len(name) > 150:
        raise OrgError("Nome demasiado comprido.")
    return name


def clean_rel(rel: str) -> str:
    rel = (rel or "").replace("\\", "/").strip("/")
    parts = [p for p in rel.split("/") if p]
    if any(p in (".", "..") for p in parts):
        raise OrgError("Caminho inválido.")
    return "/".join(parts)


class Organizer:
    def __init__(self, state):
        self.st = state

    # ------------------------------------------------------------ utilitários
    @property
    def root(self) -> Path:
        a = self.st.archive
        if not a or not a.is_dir():
            raise OrgError("O arquivo não está acessível (o disco está ligado?).")
        if not self.st.cfg.get("organizar_disco", True):
            raise OrgError("Organizar o disco está desligado no config.ini (organizar_disco = nao).")
        return a.resolve()

    def path(self, rel: str) -> Path:
        root = self.root
        p = (root / clean_rel(rel)) if rel else root
        p = Path(os.path.abspath(p))
        try:
            p.relative_to(root)
        except ValueError:
            raise OrgError("Fora do arquivo.") from None
        return p

    def rel(self, p: Path) -> str:
        return Path(os.path.abspath(p)).relative_to(self.root).as_posix()

    def _locked(self):
        if not self.st.index_lock.acquire(timeout=10):
            raise OrgError("A app está a indexar o arquivo. Tenta outra vez daqui a pouco.")
        return self.st.index_lock

    def _rename(self, src: Path, dst: Path):
        """Muda o nome/move sem nunca substituir nada."""
        if not src.exists():
            raise OrgError(f"Já não existe: {self.rel(src)}")
        if not dst.parent.is_dir():
            raise OrgError("A pasta de destino não existe.")
        if dst.exists() or dst.is_symlink():
            same = False
            try:
                same = os.path.samefile(src, dst)   # só muda maiúsculas/minúsculas (Windows)
            except OSError:
                pass
            if not same:
                raise OrgError(f"Já existe «{dst.name}» nesse sítio. Nada foi alterado.")
        os.rename(src, dst)

    def _log_txt(self, text):
        try:
            with open(self.st.data_dir / "historico.txt", "a", encoding="utf-8") as f:
                f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "  " + text + "\n")
        except OSError:
            pass

    def _after_move(self, old_rel, new_rel, is_dir):
        return self.st.db.relocate("arquivo", self.root, old_rel, new_rel, is_dir)

    # ------------------------------------------------------------ operações
    def list_dirs(self, limit=20000):
        root = self.root
        out = []
        for dirpath, dirnames, _ in os.walk(root):
            dirnames[:] = sorted((d for d in dirnames if not d.startswith((".", "$"))), key=str.lower)
            rel = Path(dirpath).relative_to(root).as_posix()
            out.append("" if rel == "." else rel)
            if len(out) >= limit:
                break
        return sorted(out, key=str.lower)

    def subdirs(self, rel):
        try:
            p = self.path(rel)
            return [e.name for e in os.scandir(p) if e.is_dir() and not e.name.startswith((".", "$"))]
        except (OrgError, OSError):
            return []

    def create_folder(self, parent_rel, name):
        name = validate_name(name)
        lock = self._locked()
        try:
            parent = self.path(parent_rel)
            if not parent.is_dir():
                raise OrgError("A pasta de destino não existe.")
            target = parent / name
            if target.exists():
                raise OrgError(f"Já existe «{name}» nessa pasta.")
            os.mkdir(target)
            rel = self.rel(target)
            op = self.st.db.op_log("criar_pasta", "pasta", "", rel)
            self._log_txt(f"criar pasta  {rel}")
            return {"id": op, "caminho": rel}
        finally:
            lock.release()

    def rename(self, rel, new_name):
        new_name = validate_name(new_name)
        lock = self._locked()
        try:
            src = self.path(rel)
            if src == self.root:
                raise OrgError("Não é possível mudar o nome da pasta principal do arquivo.")
            is_dir = src.is_dir()
            if not is_dir and not Path(new_name).suffix:
                new_name += src.suffix            # mantém a extensão se o utilizador a tirar
            dst = src.parent / new_name
            self._rename(src, dst)
            old_rel, new_rel = self.rel(src), self.rel(dst)
            n = self._after_move(old_rel, new_rel, is_dir)
            op = self.st.db.op_log("mudar_nome", "pasta" if is_dir else "ficheiro", old_rel, new_rel)
            self._log_txt(f"mudar nome   {old_rel}  ->  {new_rel}")
            return {"id": op, "caminho": new_rel, "ficheiros": n,
                    "chave": None if is_dir else file_key("arquivo", new_rel)}
        finally:
            lock.release()

    def move(self, rels, dest_rel):
        lock = self._locked()
        try:
            dest = self.path(dest_rel)
            if not dest.is_dir():
                raise OrgError("A pasta de destino não existe.")
            results, errors = [], []
            for rel in rels:
                try:
                    src = self.path(rel)
                    if src == self.root:
                        raise OrgError("Não é possível mover a pasta principal.")
                    is_dir = src.is_dir()
                    if is_dir and (dest == src or src in dest.parents):
                        raise OrgError("Não é possível mover uma pasta para dentro dela própria.")
                    dst = dest / src.name
                    if dst == src:
                        continue
                    self._rename(src, dst)
                    old_rel, new_rel = self.rel(src), self.rel(dst)
                    n = self._after_move(old_rel, new_rel, is_dir)
                    op = self.st.db.op_log("mover", "pasta" if is_dir else "ficheiro", old_rel, new_rel)
                    self._log_txt(f"mover        {old_rel}  ->  {new_rel}")
                    results.append({"id": op, "de": old_rel, "para": new_rel, "ficheiros": n,
                                    "chave": None if is_dir else file_key("arquivo", new_rel)})
                except OrgError as e:
                    errors.append({"caminho": rel, "erro": str(e)})
            return {"feitos": results, "erros": errors}
        finally:
            lock.release()

    def undo(self, op_id):
        op = self.st.db.op_get(op_id)
        if not op:
            raise OrgError("Operação não encontrada.")
        if op["desfeita_por"]:
            raise OrgError("Esta operação já foi desfeita.")
        if op["op"] == "criar_pasta":
            raise OrgError("Criar pasta não se desfaz na app (seria preciso apagar a pasta). "
                           "Se estiver vazia, podes apagá-la no Explorador do Windows.")
        lock = self._locked()
        try:
            src, dst = self.path(op["destino"]), self.path(op["origem"])
            self._rename(src, dst)
            is_dir = op["tipo"] == "pasta"
            n = self._after_move(op["destino"], op["origem"], is_dir)
            new = self.st.db.op_log("desfazer", op["tipo"], op["destino"], op["origem"], desfaz=op_id)
            self._log_txt(f"desfazer #{op_id}  {op['destino']}  ->  {op['origem']}")
            return {"id": new, "caminho": op["origem"], "ficheiros": n}
        finally:
            lock.release()
