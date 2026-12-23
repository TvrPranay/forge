"""Text extraction from submitted files, in memory and bounded. Nothing is written to disk or executed."""
import io
import logging
import re
import zipfile

from pypdf import PdfReader

PER_SOURCE = 30_000
MEMBER_LIMIT = 2 * 1024 * 1024
CODE_EXT = {"py", "js", "ts", "tsx", "jsx", "java", "kt", "go", "rs", "c", "h", "cpp", "cs", "rb", "php", "swift", "dart",
            "sql", "sh", "md", "txt", "toml", "yaml", "yml", "json", "html", "css", "sol", "ipynb", "gradle", "xml"}
SKIP_DIRS = ("node_modules/", "vendor/", "dist/", "build/", ".git/", "venv/", "__pycache__/", ".next/", "target/")
SECRET_FILES = re.compile(r"(^|/)(\.env[^/]*|id_rsa|[^/]*\.pem|[^/]*\.key|credentials[^/]*)$", re.I)


def extension(name: str) -> str:
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def readable(path: str) -> bool:
    lower = path.lower()
    return (extension(lower) in CODE_EXT and not any(d in lower for d in SKIP_DIRS)
            and not lower.endswith(("package-lock.json", "yarn.lock", ".min.js")) and not SECRET_FILES.search(lower))


def priority(path: str):
    lower = path.lower()
    return (0 if "readme" in lower else 1 if lower.rsplit("/", 1)[-1] in ("package.json", "requirements.txt", "pyproject.toml", "go.mod", "cargo.toml") else 2,
            lower.count("/"), lower)


def _xml_text(raw: bytes) -> str:
    # Tag stripping, not XML parsing: no entity expansion is possible.
    text = re.sub(r"</(w:p|a:p)>", "\n", raw.decode("utf-8", "replace"))
    return re.sub(r"<[^>]*>", "", text)


def _member(archive: zipfile.ZipFile, name: str) -> bytes:
    with archive.open(name) as handle:
        return handle.read(MEMBER_LIMIT)


def extract(name: str, raw: bytes) -> str | None:
    """Plain text, or None when the format cannot be analysed."""
    ext = extension(name)
    try:
        if ext == "pdf":
            pages = PdfReader(io.BytesIO(raw)).pages
            out = ""
            for page in pages[:60]:
                out += (page.extract_text() or "") + "\n"
                if len(out) > PER_SOURCE:
                    break
            return out[:PER_SOURCE].strip() or None
        if ext in ("docx", "pptx"):
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                wanted = sorted(n for n in archive.namelist() if n == "word/document.xml" or re.match(r"ppt/slides/slide\d+\.xml$", n))
                return "\n".join(_xml_text(_member(archive, n)) for n in wanted[:80])[:PER_SOURCE].strip() or None
        if ext in ("txt", "md"):
            return raw.decode("utf-8", "replace")[:PER_SOURCE]
        if ext == "zip":
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                names = sorted((i.filename for i in archive.infolist() if not i.is_dir() and readable(i.filename)), key=priority)
                out = f"Archive contains {len(archive.namelist())} entries.\n"
                for member in names[:40]:
                    out += f"\n--- {member} ---\n" + _member(archive, member).decode("utf-8", "replace")[:4000]
                    if len(out) > PER_SOURCE:
                        break
                return out[:PER_SOURCE]
    except Exception:
        logging.getLogger("ai_agent").warning("Could not extract %s", ext)
    return None
