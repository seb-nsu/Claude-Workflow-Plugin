"""Word, Excel, PowerPoint and EPUB files as Markdown (extra "office", microsoft/markitdown, MIT).

markitdown can also fetch addresses and load plugins. Neither is used here: only its converters for these file types
see the bytes that net.py has already fetched. They always run in a worker process without network (prepare.py), so
an image, template or schema that a document links to is never loaded.
"""

from __future__ import annotations

import io
import re
import zipfile
from typing import Optional

from .result import NEED_SETUP, UNSUPPORTED, UPSTREAM_BROKEN, ReachError

#: kind -> (converter in markitdown.converters, file extension)
CONVERTERS = {"docx": "DocxConverter", "xlsx": "XlsxConverter", "xls": "XlsConverter", "pptx": "PptxConverter",
              "epub": "EpubConverter"}
KINDS = tuple(CONVERTERS)
# A small file can unpack to gigabytes. The size of every part is known before anything is unpacked.
MAX_UNPACKED = 128 * 1024 * 1024
MAX_PARTS = 10_000
_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # container of the formats before 2007 and of encrypted files


def sniff(body: bytes) -> Optional[str]:
    """Kind of file by its content (servers often send application/octet-stream); None if it is something else."""
    if body.startswith(_OLE):
        return "xls" if "Workbook".encode("utf-16-le") in body else None
    if not body.startswith(b"PK\x03\x04"):
        return None
    try:
        names = zipfile.ZipFile(io.BytesIO(body)).namelist()
    except (zipfile.BadZipFile, ValueError, NotImplementedError):
        return None
    for prefix, kind in (("word/", "docx"), ("xl/", "xlsx"), ("ppt/", "pptx"), ("META-INF/container.xml", "epub")):
        if any(n.startswith(prefix) for n in names):
            return kind
    return None


def is_container(body: bytes) -> bool:
    return body.startswith((_OLE, b"PK\x03\x04"))


def _check_size(body: bytes) -> None:
    parts = zipfile.ZipFile(io.BytesIO(body)).infolist()
    if len(parts) > MAX_PARTS or sum(p.file_size for p in parts) > MAX_UNPACKED:
        raise ReachError(UNSUPPORTED, f"the file unpacks to more than {MAX_UNPACKED // 2**20} MB or {MAX_PARTS} parts")


def _properties(body: bytes, kind: str) -> dict:
    """Title, author and date from the document's own properties."""
    from lxml import etree

    archive = zipfile.ZipFile(io.BytesIO(body))
    wanted = (lambda n: n.endswith(".opf")) if kind == "epub" else (lambda n: n == "docProps/core.xml")
    name = next((n for n in archive.namelist() if wanted(n)), None)
    root = etree.fromstring(archive.read(name), etree.XMLParser(recover=True, resolve_entities=False, no_network=True)) \
        if name else None
    if root is None:
        return {}
    found: dict = {}
    for el in root.iter():
        if isinstance(el.tag, str) and el.text and el.text.strip():
            found.setdefault(el.tag.rsplit("}", 1)[-1], el.text.strip())
    return {"title": found.get("title"), "author": found.get("creator"),
            "published_at": found.get("created") or found.get("date")}


def to_doc(body: bytes, kind: str, url: str) -> dict:
    from . import prepare

    if not prepare.IN_WORKER:  # called directly: go through a worker, where there is no network
        from .net import Response
        return prepare.body(Response(url, 200, {}, body))
    try:
        from markitdown import StreamInfo, converters
        from markitdown._exceptions import MissingDependencyException
    except ImportError as exc:
        raise ReachError(NEED_SETUP, 'Office and EPUB files need the extra: pip install "spuernase[office]"') from exc
    if kind != "xls":
        _check_size(body)
    try:
        text = getattr(converters, CONVERTERS[kind])().convert(io.BytesIO(body), StreamInfo(extension="." + kind)).markdown
    except MissingDependencyException:
        raise ReachError(NEED_SETUP, 'Office and EPUB files need the extra: pip install "spuernase[office]"') from None
    except Exception as exc:  # noqa: BLE001 - the parsers raise many types on broken files
        raise ReachError(UPSTREAM_BROKEN, f"unreadable {kind} file: {type(exc).__name__}: {str(exc)[:200]}") from None
    text = re.sub(r"!\[[^\]]*\]\(data:[^)]*\)", "", text)  # embedded images say nothing in text form
    if kind in ("xlsx", "xls"):  # pandas' names for empty cells and missing headings
        text = re.sub(r"(?<=\| )(NaN|Unnamed: \d+)(?= \|)", "", text)
    return {"kind": kind, "text": text.strip(), "meta": _properties(body, kind) if kind != "xls" else {}}
