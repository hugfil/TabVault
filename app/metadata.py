"""Extração de metadados (artista, título, texto) de ficheiros de tablaturas.

Todas as funções aqui só LEEM ficheiros (modo 'rb'). Nunca escrevem nada.
"""
import io
import re
import struct
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

TEXT_EXT = {".txt", ".tab", ".crd", ".chopro", ".cho", ".chordpro", ".pro"}
CHORDPRO_EXT = {".chopro", ".cho", ".chordpro", ".pro", ".crd"}
GP_OLD_EXT = {".gp3", ".gp4", ".gp5"}
GP_NEW_EXT = {".gp"}          # Guitar Pro 7/8 (zip)
GP_OTHER_EXT = {".gpx"}       # Guitar Pro 6 (formato próprio comprimido)
MUSICXML_EXT = {".musicxml", ".xml", ".mxl"}
PDF_EXT = {".pdf"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}

ALL_EXT = TEXT_EXT | GP_OLD_EXT | GP_NEW_EXT | GP_OTHER_EXT | MUSICXML_EXT | PDF_EXT | IMAGE_EXT

MAX_TEXT_BYTES = 300_000
MAX_INDEX_CHARS = 60_000


def kind_for(ext: str) -> str:
    ext = ext.lower()
    if ext in CHORDPRO_EXT:
        return "chordpro"
    if ext in TEXT_EXT:
        return "texto"
    if ext in GP_OLD_EXT | GP_NEW_EXT | GP_OTHER_EXT:
        return "guitarpro"
    if ext in MUSICXML_EXT:
        return "musicxml"
    if ext in PDF_EXT:
        return "pdf"
    if ext in IMAGE_EXT:
        return "imagem"
    return "outro"


def decode_text(raw: bytes) -> str:
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    for enc in ("utf-8", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def read_text_file(path: Path) -> str:
    with open(path, "rb") as f:
        return decode_text(f.read(MAX_TEXT_BYTES))


# ---------------------------------------------------------------- nomes

_NOISE = re.compile(r"\s*[\(\[](?:tab|tabs|chords|acordes|ver\.?\s*\d+|v\d+|\d+)[\)\]]\s*$", re.I)


def clean(s: str) -> str:
    s = s.replace("_", " ")
    s = re.sub(r"\s+", " ", s).strip(" -.")
    return s


# pastas que não são nomes de artistas (ignoradas ao adivinhar o artista)
GENERIC_FOLDERS = {
    "tabs", "tab", "tablaturas", "tablatura", "acordes", "cifras", "chords",
    "guitar pro", "guitarpro", "gp", "gp5", "gpx", "pdf", "pdfs", "txt", "texto",
    "musicxml", "xml", "imagens", "images", "scans", "outros", "varios", "vários",
    "diversos", "misc", "a-z", "novos",
}


def guess_from_path(relpath: str):
    """Adivinha (artista, título) a partir do caminho.

    Regras:
      'Artista - Música.ext'          -> do nome do ficheiro
      'Artista/Música.ext'            -> pasta = artista
      'Artista/Álbum/Música.ext'      -> pasta de topo = artista
    """
    p = Path(relpath)
    stem = clean(_NOISE.sub("", p.stem))
    parts = [clean(x) for x in p.parts[:-1]]
    if " - " in stem:
        a, t = stem.split(" - ", 1)
        return clean(a), clean(t)
    useful = [x for x in parts if x.lower() not in GENERIC_FOLDERS and len(x) > 1
              and not re.fullmatch(r"[\d\s._-]+", x)]  # ignora pastas tipo '2026-12-17'
    artist = useful[0] if useful else ""
    return artist, stem


# ---------------------------------------------------------------- Guitar Pro

def _gp_string(f):
    """IntByteSizeString do formato GP3/4/5."""
    total = struct.unpack("<i", f.read(4))[0]
    if total < 0 or total > 10_000:
        raise ValueError("string inválida")
    data = f.read(total)
    if not data:
        return ""
    n = data[0]
    return data[1:1 + n].decode("cp1252", errors="replace").strip()


def read_gp_old(path: Path) -> dict:
    with open(path, "rb") as fh:
        head = fh.read(4096)
    f = io.BytesIO(head)
    n = f.read(1)[0]
    version = f.read(30)[:n].decode("ascii", errors="replace")
    if "GUITAR PRO" not in version.upper():
        return {}
    title = _gp_string(f)
    subtitle = _gp_string(f)
    artist = _gp_string(f)
    album = _gp_string(f)
    return {"title": title, "artist": artist, "album": album, "extra": subtitle}


def _cdata(root, tag):
    el = root.find(tag)
    return (el.text or "").strip() if el is not None and el.text else ""


def read_gp_new(path: Path) -> dict:
    with zipfile.ZipFile(path) as z:
        name = next((n for n in z.namelist() if n.endswith("score.gpif")), None)
        if not name:
            return {}
        with z.open(name) as f:
            data = f.read(2_000_000)
    root = ET.fromstring(data)
    score = root.find("Score")
    if score is None:
        return {}
    return {
        "title": _cdata(score, "Title"),
        "artist": _cdata(score, "Artist"),
        "album": _cdata(score, "Album"),
        "extra": _cdata(score, "SubTitle"),
    }


# ---------------------------------------------------------------- MusicXML

def _strip_ns(root):
    for el in root.iter():
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    return root


def _musicxml_from_bytes(data: bytes) -> dict:
    root = _strip_ns(ET.fromstring(data))
    if root.tag not in ("score-partwise", "score-timewise"):
        return {}
    title = _cdata(root, "work/work-title") or _cdata(root, "movement-title")
    artist = ""
    for c in root.findall("identification/creator"):
        if c.get("type") in ("composer", "artist", None) and (c.text or "").strip():
            artist = c.text.strip()
            break
    lyrics = " ".join((t.text or "") for t in root.iter("text"))
    return {"title": title, "artist": artist, "content": lyrics[:MAX_INDEX_CHARS], "ok": True}


def read_musicxml(path: Path) -> dict:
    ext = path.suffix.lower()
    if ext == ".mxl":
        with zipfile.ZipFile(path) as z:
            target = None
            if "META-INF/container.xml" in z.namelist():
                c = _strip_ns(ET.fromstring(z.read("META-INF/container.xml")))
                rf = c.find(".//rootfile")
                if rf is not None:
                    target = rf.get("full-path")
            if not target:
                target = next((n for n in z.namelist()
                               if n.lower().endswith((".xml", ".musicxml")) and not n.startswith("META-INF")), None)
            if not target:
                return {}
            return _musicxml_from_bytes(z.read(target))
    with open(path, "rb") as f:
        data = f.read(5_000_000)
    return _musicxml_from_bytes(data)


# ---------------------------------------------------------------- ChordPro / texto

_CP_DIRECTIVE = re.compile(r"^\s*\{\s*([a-zA-Z_]+)\s*[:\s]\s*(.*?)\s*\}\s*$")


def read_textlike(path: Path, kind: str) -> dict:
    text = read_text_file(path)
    meta = {}
    for line in text.splitlines()[:40]:
        m = _CP_DIRECTIVE.match(line)
        if not m:
            continue
        key, val = m.group(1).lower(), m.group(2)
        if key in ("title", "t") and not meta.get("title"):
            meta["title"] = val
        elif key in ("artist", "subtitle", "st") and not meta.get("artist"):
            meta["artist"] = val
        elif key == "album":
            meta["album"] = val
    plain = re.sub(r"\[[^\]]*\]", "", text)          # tira acordes [Am]
    plain = re.sub(r"^\s*\{.*\}\s*$", "", plain, flags=re.M)
    meta["content"] = plain[:MAX_INDEX_CHARS]
    return meta


# ---------------------------------------------------------------- PDF

def read_pdf(path: Path) -> dict:
    try:
        from pypdf import PdfReader  # opcional
    except ImportError:
        return {}
    import logging
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    reader = PdfReader(str(path))
    out = []
    for page in reader.pages[:6]:
        try:
            out.append(page.extract_text() or "")
        except Exception:
            pass
        if sum(len(x) for x in out) > MAX_INDEX_CHARS:
            break
    return {"content": "\n".join(out)[:MAX_INDEX_CHARS]}


# ---------------------------------------------------------------- principal

def extract(path: Path, relpath: str) -> dict:
    """Devolve dict com artist, title, album, kind, content. Nunca falha."""
    ext = path.suffix.lower()
    kind = kind_for(ext)
    artist, title = guess_from_path(relpath)
    meta = {}
    try:
        if kind in ("texto", "chordpro"):
            meta = read_textlike(path, kind)
        elif ext in GP_OLD_EXT:
            meta = read_gp_old(path)
        elif ext in GP_NEW_EXT:
            meta = read_gp_new(path)
        elif kind == "musicxml":
            meta = read_musicxml(path)
            if ext == ".xml" and not meta.get("ok"):
                return None  # XML que não é partitura: ignorar
        elif kind == "pdf":
            meta = read_pdf(path)
    except Exception:
        meta = {}
    return {
        "kind": kind,
        "artist": (meta.get("artist") or artist or "").strip(),
        "title": (meta.get("title") or title or path.stem).strip(),
        "album": (meta.get("album") or "").strip(),
        "content": meta.get("content") or "",
    }
