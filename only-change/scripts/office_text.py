"""Read text from common OOXML parts without extracting files or following URLs."""

import io
import posixpath
import re
import stat
import xml.etree.ElementTree as ET
import zipfile
import zlib


_MIB = 1024 * 1024


def _check_archive(archive):
    entries = archive.infolist()
    if len(entries) > 2048 or sum(e.file_size for e in entries) > 64 * _MIB:
        raise ValueError("Office archive exceeds 2048 entries or 64 MiB uncompressed")
    seen = set()
    for entry in entries:
        name = entry.orig_filename
        if (name != entry.filename or "\\" in name or ":" in name
                or any(p in ("", ".", "..") for p in name.removesuffix("/").split("/"))
                or stat.S_ISLNK(entry.external_attr >> 16) or entry.flag_bits & 1
                or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                or name.casefold().endswith("/vbaproject.bin")):
            raise ValueError("Unsafe or unsupported Office archive entry")
        key = name.removesuffix("/").casefold()
        if key in seen:
            raise ValueError("Duplicate Office archive entry")
        seen.add(key)
        if entry.file_size > 16 * _MIB:
            raise ValueError("Office part exceeds 16 MiB")


class _Tree(ET.TreeBuilder):
    """Bound the tree and reject DTDs before entity expansion."""

    nodes = 0

    def start(self, tag, attrs):
        self.nodes += 1
        if self.nodes > 400_000:
            raise ValueError("Office XML part exceeds 400,000 elements")
        return super().start(tag, attrs)

    def doctype(self, name, pubid, system):
        raise ValueError("Office XML cannot contain a DTD")


def _xml(archive, path, expected):
    root = ET.fromstring(archive.read(path), parser=ET.XMLParser(target=_Tree()))
    if root.tag.rsplit("}", 1)[-1] != expected:
        raise ValueError(f"Expected {expected} in {path}")
    return root


def _paragraphs(root):
    # Word and DrawingML both use p/r/t. A single walk includes text boxes once.
    parts = []
    breaks = {"br": "\n", "cr": "\n", "tab": "\t", "noBreakHyphen": "\u2011"}
    for node in root.iter():
        tag = node.tag.rsplit("}", 1)[-1]
        if tag == "p":
            parts.append("\n")
        elif tag == "t":
            parts.append(node.text or "")
        elif tag in breaks and not (tag == "tab" and node.attrib):
            parts.append(breaks[tag])
    return "".join(parts).removeprefix("\n")


def _word(archive):
    body = _xml(archive, "word/document.xml", "document").find("{*}body")
    if body is None:
        raise ValueError("Missing Word document body")
    yield "body", _paragraphs(body)
    for path in sorted(archive.namelist()):
        match = re.fullmatch(r"word/(header\d+|footer\d+|footnotes|endnotes|comments)\.xml", path)
        if match:
            key = match[1]
            tag = "hdr" if key.startswith("header") else "ftr" if key.startswith("footer") else key
            yield key, _paragraphs(_xml(archive, path, tag))


def _relationships(archive, source):
    folder, file = posixpath.split(source)
    path = f"{folder}/_rels/{file}.rels"
    targets = {}
    for rel in _xml(archive, path, "Relationships").findall("{*}Relationship"):
        if rel.get("TargetMode") == "External":
            continue
        rid, target = rel.attrib["Id"], rel.attrib["Target"]
        if rid in targets or ":" in target or "\\" in target:
            raise ValueError(f"Invalid relationship in {path}")
        targets[rid] = posixpath.normpath(posixpath.join(folder, target)).lstrip("/")
    return targets


def _ref(node):
    # PowerPoint uses both a plain numeric id and a namespaced relationship id.
    for name, value in node.attrib.items():
        if name.endswith("}id"):
            return value
    raise ValueError("Missing Office relationship ID")


def _powerpoint(archive):
    path = "ppt/presentation.xml"
    presentation = _xml(archive, path, "presentation")
    targets = _relationships(archive, path)
    paths = set(archive.namelist())
    used = set()
    for number, item in enumerate(presentation.findall("{*}sldIdLst/{*}sldId"), 1):
        slide = targets[_ref(item)]
        if slide in used or not re.fullmatch(r"ppt/slides/slide\d+\.xml", slide):
            raise ValueError("Invalid or repeated slide")
        used.add(slide)
        yield f"slide {number}", _paragraphs(_xml(archive, slide, "sld"))
        if f"ppt/slides/_rels/{posixpath.basename(slide)}.rels" in paths:
            for target in _relationships(archive, slide).values():
                if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", target):
                    yield f"notes {number}", _paragraphs(_xml(archive, target, "notes"))


def _rich_text(node):
    # Phonetic annotations (rPh) are not part of the actual cell value.
    return "".join(t.text or "" for t in node.findall("{*}t") + node.findall("{*}r/{*}t"))


def _cell_text(cell, strings):
    formula = cell.find("{*}f")
    if formula is not None:
        if not formula.text:
            raise ValueError("Unsupported implicit or shared Excel formula")
        return "=" + formula.text
    kind = cell.get("t", "n")
    if kind == "inlineStr":
        inline = cell.find("{*}is")
        return _rich_text(inline) if inline is not None else None
    value = cell.findtext("{*}v")
    if kind == "s":
        if not value or not value.isdecimal() or int(value) >= len(strings):
            raise ValueError("Invalid shared string index")
        return strings[int(value)]
    if kind not in ("n", "str", "b", "e", "d"):
        raise ValueError("Unsupported Excel cell type")
    return value


def _excel(archive):
    book = _xml(archive, "xl/workbook.xml", "workbook")
    targets = _relationships(archive, "xl/workbook.xml")
    strings = []
    if "xl/sharedStrings.xml" in archive.namelist():
        table = _xml(archive, "xl/sharedStrings.xml", "sst")
        strings = [_rich_text(item) for item in table.findall("{*}si")]
    sheets, used = set(), set()
    for sheet in book.findall("{*}sheets/{*}sheet"):
        name = sheet.attrib["name"]
        path = targets[_ref(sheet)]
        if not name or len(name) > 31 or name.casefold() in sheets or path in used:
            raise ValueError("Invalid or repeated worksheet")
        sheets.add(name.casefold())
        used.add(path)
        page = _xml(archive, path, "worksheet")
        seen = set()
        for cell in page.iterfind("{*}sheetData/{*}row/{*}c"):
            ref = cell.attrib["r"]
            if not re.fullmatch("[A-Z]{1,3}[1-9][0-9]{0,6}", ref) or ref in seen:
                raise ValueError("Invalid or repeated cell reference")
            seen.add(ref)
            value = _cell_text(cell, strings)
            if value is not None:
                yield f"{name}!{ref}", value


def read_office(blob: bytes, suffix: str) -> dict[str, str]:
    """Return ordered locations and plain text. Reject unreadable or empty inputs."""
    reader = {".docx": _word, ".pptx": _powerpoint, ".xlsx": _excel}.get(suffix)
    if reader is None or not isinstance(blob, bytes) or len(blob) > 32 * _MIB:
        raise ValueError("Expected a DOCX, PPTX or XLSX file of at most 32 MiB")
    result = {}
    size = 0
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            _check_archive(archive)
            for key, text in reader(archive):
                size += len(text)
                if size > 16 * _MIB or len(result) >= 100_000:
                    raise ValueError("Too much Office text or too many locations")
                if key in result:
                    raise ValueError("Duplicate Office text location")
                result[key] = text
    except (zipfile.BadZipFile, ET.ParseError, LookupError, OSError, RuntimeError,
            EOFError, zlib.error, OverflowError) as exc:
        raise ValueError(f"Invalid or incomplete {suffix} file: {exc}") from exc
    if not any(text.strip() for text in result.values()):
        raise ValueError("No readable Office text found")
    return result
