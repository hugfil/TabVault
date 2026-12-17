"""Onde ficam as coisas do TabVault no PC.

A app (programa) e os dados do utilizador ficam separados:

  * Programa: a pasta onde está instalado (ou esta pasta, se correr a partir
    do código). As atualizações substituem SÓ esta parte.
  * Dados do utilizador: Documentos\\TabVault  (config.ini, índice, listas,
    tags, pastas virtuais, histórico, ficheiros vindos do telemóvel).
    As atualizações nunca mexem aqui.

O arquivo de tablaturas é outra coisa: fica onde o utilizador disser (ex.:
E:\\Tablaturas) e nunca é apagado nem escrito por cima.

Migração: na primeira vez que esta versão arranca, procura uma instalação
antiga (pasta com config.ini + dados\\indice.db, das versões 0.1 a 0.4.x) e
COPIA os dados para Documentos\\TabVault. A instalação antiga fica intacta.
"""
import configparser
import os
import re
import shutil
import sqlite3
import sys
import time
from pathlib import Path

APP_NAME = "TabVault"
FROZEN = bool(getattr(sys, "frozen", False))

if FROZEN:                                   # .exe feito pelo PyInstaller
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    STATIC_DIR = BUNDLE_DIR / "static"
    EXEMPLOS_DIR = BUNDLE_DIR / "exemplos" / "arquivo"
    BASE_DIR = Path(sys.executable).resolve().parent
else:                                        # a correr a partir do código (iniciar.bat)
    BASE_DIR = Path(__file__).resolve().parent.parent
    STATIC_DIR = BASE_DIR / "app" / "static"
    EXEMPLOS_DIR = BASE_DIR / "exemplos" / "arquivo"

CONFIG_MODELO = """[geral]
# Pasta do arquivo de tablaturas (no disco externo).
# Exemplo: arquivo = E:\\Tablaturas
# Enquanto não mudares, usa as tablaturas de exemplo.
arquivo = {arquivo}

# Pasta onde a app guarda o índice, as listas e os ficheiros vindos do telemóvel.
# Caminho relativo = dentro desta pasta (Documentos\\TabVault).
dados = dados

# Porta do servidor (endereço http://<ip-do-pc>:8765)
porta = {porta}

# Permitir organizar o arquivo no disco (criar pastas, mover, mudar nomes)?
# A app nunca apaga nem substitui ficheiros. Muda para "nao" para a app ficar só de leitura.
organizar_disco = {organizar}

[atualizacoes]
# Procurar versões novas no GitHub (sim/nao)
procurar = sim
# Só é preciso se o repositório do GitHub for privado: chave só de leitura.
chave_github =
"""


# ------------------------------------------------------------------ pastas

def _documentos() -> Path:
    """Pasta Documentos verdadeira (no Windows pode ter sido mudada de sítio)."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            import uuid
            fid = uuid.UUID("{FDD39AD0-238F-46AF-ADB4-6C85480369C7}")  # FOLDERID_Documents

            class GUID(ctypes.Structure):
                _fields_ = [("d1", wintypes.DWORD), ("d2", wintypes.WORD),
                            ("d3", wintypes.WORD), ("d4", ctypes.c_ubyte * 8)]
            g = GUID(fid.fields[0], fid.fields[1], fid.fields[2],
                     (ctypes.c_ubyte * 8).from_buffer_copy(fid.bytes[8:]))
            p = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(p)) == 0:
                res = Path(p.value)
                ctypes.windll.ole32.CoTaskMemFree(p)
                return res
        except Exception:  # noqa: BLE001
            pass
    for nome in ("Documents", "Documentos"):
        d = Path.home() / nome
        if d.is_dir():
            return d
    return Path.home()


def pasta_utilizador() -> Path:
    """Documentos\\TabVault, ou a pasta em TABVAULT_PASTA (útil para testes)."""
    env = os.environ.get("TABVAULT_PASTA")
    if env:
        return Path(env).resolve()
    return _documentos() / APP_NAME


USER_DIR = pasta_utilizador()
CONFIG_FILE = USER_DIR / "config.ini"
LOG_FILE = USER_DIR / "tabvault.log"


# ------------------------------------------------------------------ config

def ler_config(path: Path = None) -> configparser.ConfigParser:
    cp = configparser.ConfigParser(interpolation=None)
    cp.read(path or CONFIG_FILE, encoding="utf-8-sig")
    return cp


def mudar_valor(chave: str, valor: str, seccao: str = "geral", path: Path = None):
    """Muda só a linha 'chave = …' da secção (mantém os comentários)."""
    path = path or CONFIG_FILE
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        text = ""
    linha = f"{chave} = {valor}"
    m = re.search(rf"(?ms)^\[{re.escape(seccao)}\][^\[]*", text)
    if not m:
        text = text.rstrip("\n") + f"\n\n[{seccao}]\n{linha}\n"
    else:
        bloco = m.group(0)
        if re.search(rf"(?m)^\s*{re.escape(chave)}\s*=.*$", bloco):
            novo = re.sub(rf"(?m)^\s*{re.escape(chave)}\s*=.*$", lambda _: linha, bloco, count=1)
        else:
            novo = bloco.replace(f"[{seccao}]", f"[{seccao}]\n{linha}", 1)
        text = text[:m.start()] + novo + text[m.end():]
    path.write_text(text, encoding="utf-8")


def _copiar_db(orig: Path, dest: Path):
    """Copia uma base SQLite de forma segura (mesmo com ficheiros -wal)."""
    src = sqlite3.connect(f"file:{orig.as_posix()}?mode=ro", uri=True)
    dst = sqlite3.connect(dest)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


def copiar_dados(orig_dados: Path, dest_dados: Path):
    """Copia a pasta 'dados' antiga para o sítio novo. A origem não é alterada."""
    dest_dados.mkdir(parents=True, exist_ok=True)
    for item in orig_dados.iterdir():
        alvo = dest_dados / item.name
        if alvo.exists():
            continue                                  # nunca escreve por cima
        if item.name == "indice.db":
            _copiar_db(item, alvo)
        elif item.name.startswith("indice.db-"):
            continue                                  # -wal/-shm já vão dentro da cópia
        elif item.is_dir():
            shutil.copytree(item, alvo)
        else:
            shutil.copy2(item, alvo)


# ------------------------------------------------------------------ migração

def _instalacao_antiga(pasta: Path):
    """Se 'pasta' for uma instalação antiga (zip v0.1–v0.4.x), devolve (config, dados)."""
    cfg = pasta / "config.ini"
    if not cfg.is_file() or not (pasta / "app" / "server.py").is_file():
        return None
    cp = ler_config(cfg)
    g = cp["geral"] if cp.has_section("geral") else {}
    dados = Path((g.get("dados") or "dados").strip().strip('"'))
    if not dados.is_absolute():
        dados = pasta / dados
    if not (dados / "indice.db").is_file():
        return None
    return cfg, dados


def procurar_instalacoes_antigas(limite_s: float = 8.0):
    """Procura instalações antigas nos sítios habituais (até 3 níveis de pastas)."""
    inicio = time.time()
    sitios = [BASE_DIR, Path.home() / "Desktop", Path.home() / "Downloads", _documentos(), Path.home()]
    if os.name == "nt":
        sitios += [Path(f"{d}:\\") for d in "CD" if Path(f"{d}:\\").exists()]
    vistos, achados = set(), []

    def visitar(p: Path, nivel: int):
        if time.time() - inicio > limite_s or nivel > 3:
            return
        try:
            rp = p.resolve()
        except OSError:
            return
        if rp in vistos or rp == USER_DIR:
            return
        vistos.add(rp)
        r = _instalacao_antiga(rp)
        if r:
            achados.append((rp, *r))
            return
        if nivel == 3:
            return
        try:
            filhos = [c for c in rp.iterdir() if c.is_dir() and not c.name.startswith((".", "$"))
                      and c.name not in ("Windows", "Program Files", "Program Files (x86)", "ProgramData",
                                         "AppData", "node_modules", "dados")]
        except OSError:
            return
        for c in filhos:
            visitar(c, nivel + 1)

    for s in sitios:
        if s.is_dir():
            visitar(s, 0)
    # a mais usada recentemente primeiro
    achados.sort(key=lambda a: (a[2] / "indice.db").stat().st_mtime, reverse=True)
    return achados


def importar_de(pasta_antiga: Path, cfg_antigo: Path, dados_antigos: Path, dest_dados: Path = None) -> Path:
    """Copia dados e definições de uma instalação antiga. Devolve a pasta de dados nova."""
    dest_dados = dest_dados or USER_DIR / "dados"
    copiar_dados(dados_antigos, dest_dados)
    cp = ler_config(cfg_antigo)
    g = cp["geral"] if cp.has_section("geral") else {}
    arquivo = (g.get("arquivo") or "").strip().strip('"')
    # o arquivo de exemplo antigo vinha com a app: passa a usar os exemplos novos
    if arquivo and not Path(arquivo.replace("\\", os.sep)).is_absolute():
        arquivo = ""
    for chave, valor in (("arquivo", arquivo), ("porta", g.get("porta")),
                         ("organizar_disco", g.get("organizar_disco"))):
        if valor:
            mudar_valor(chave, valor.strip())
    with open(USER_DIR / "migracao.txt", "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M')}  Dados copiados de {pasta_antiga} "
                f"(a pasta antiga ficou intacta; pode apagá-la quando quiser).\n")
    return dest_dados


def preparar(log=print):
    """Cria Documentos\\TabVault na primeira vez e traz os dados de uma versão antiga."""
    primeira_vez = not CONFIG_FILE.exists()
    USER_DIR.mkdir(parents=True, exist_ok=True)
    exemplos = USER_DIR / "exemplos"
    if not exemplos.exists() and EXEMPLOS_DIR.is_dir():
        shutil.copytree(EXEMPLOS_DIR, exemplos)
    if not primeira_vez:
        return None
    cp_antigo = None
    CONFIG_FILE.write_text(CONFIG_MODELO.format(arquivo=exemplos, porta=8765, organizar="sim"), encoding="utf-8")
    if os.environ.get("TABVAULT_SEM_MIGRACAO"):
        return None
    try:
        achados = procurar_instalacoes_antigas()
    except Exception as e:  # noqa: BLE001
        log(f"Aviso: não consegui procurar versões antigas: {e}")
        achados = []
    if achados:
        pasta, cfg, dados = achados[0]
        log(f"Encontrei uma versão anterior em {pasta}. A copiar os dados…")
        try:
            importar_de(pasta, cfg, dados)
            cp_antigo = pasta
        except Exception as e:  # noqa: BLE001
            log(f"Aviso: não consegui copiar os dados antigos: {e}")
    if not ler_config()["geral"].get("arquivo", "").strip():
        mudar_valor("arquivo", str(exemplos))
    return cp_antigo
