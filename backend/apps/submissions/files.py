"""Private file storage with content checks. Nothing uploaded is ever executed or extracted to disk."""
import hashlib
import re
import stat
import uuid
import zipfile
from pathlib import Path

from django.conf import settings
from rest_framework.exceptions import ValidationError

OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
TYPES = {
    "pdf": "application/pdf",
    "ppt": "application/vnd.ms-powerpoint",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "doc": "application/msword",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "zip": "application/zip",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "mp4": "video/mp4",
    "webm": "video/webm",
    "txt": "text/plain",
    "md": "text/markdown",
}
MAX_ENTRIES = 5000
MAX_UNPACKED = 500 * 1024 * 1024
MAX_RATIO = 120


def fail(message):
    raise ValidationError({"file": [message]})


def extension(name):
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def clean_name(name):
    name = re.sub(r"[^\w .()-]", "_", Path(name.replace("\\", "/")).name).strip(" .")
    return name[-150:] or "file"


def check_archive(handle, required_prefix=None):
    try:
        with zipfile.ZipFile(handle) as archive:
            entries = archive.infolist()
    except (zipfile.BadZipFile, OSError, ValueError):
        fail("That archive is damaged or not a real archive.")
    if len(entries) > MAX_ENTRIES:
        fail("The archive has too many files.")
    total = 0
    for entry in entries:
        path = entry.filename.replace("\\", "/")
        if path.startswith("/") or ".." in path.split("/") or re.match(r"^[A-Za-z]:", path):
            fail("The archive contains unsafe file paths.")
        if stat.S_ISLNK(entry.external_attr >> 16):
            fail("The archive contains symbolic links.")
        if entry.flag_bits & 0x1:
            fail("Password-protected archives cannot be reviewed.")
        total += entry.file_size
        if entry.file_size > 1024 * 1024 and entry.file_size > MAX_RATIO * max(entry.compress_size, 1):
            fail("The archive expands suspiciously and was rejected.")
    if total > MAX_UNPACKED:
        fail("The archive is too large when unpacked.")
    if required_prefix and not any(e.filename.startswith(required_prefix) for e in entries):
        fail("The file content does not match its extension.")


def check_content(upload, ext):
    upload.seek(0)
    head = upload.read(16)
    ok = {
        "pdf": head.startswith(b"%PDF-"),
        "png": head.startswith(b"\x89PNG\r\n\x1a\n"),
        "jpg": head.startswith(b"\xff\xd8\xff"),
        "jpeg": head.startswith(b"\xff\xd8\xff"),
        "webp": head[:4] == b"RIFF" and head[8:12] == b"WEBP",
        "mp4": head[4:8] == b"ftyp",
        "webm": head.startswith(b"\x1a\x45\xdf\xa3"),
        "doc": head.startswith(OLE),
        "ppt": head.startswith(OLE),
        "zip": head.startswith(b"PK"),
        "docx": head.startswith(b"PK"),
        "pptx": head.startswith(b"PK"),
    }.get(ext)
    if ext in ("txt", "md"):
        upload.seek(0)
        sample = upload.read(1024 * 1024)
        ok = b"\x00" not in sample
    if not ok:
        fail("The file content does not match its extension.")
    if ext in ("zip", "docx", "pptx"):
        upload.seek(0)
        check_archive(upload, {"docx": "word/", "pptx": "ppt/"}.get(ext))


def store(upload, root, allowed, max_mb):
    """Validate and write an upload under a random name. Returns its metadata."""
    name = clean_name(upload.name)
    ext = extension(name)
    if ext not in TYPES or ext not in allowed:
        fail(f"That file type is not accepted. Allowed: {', '.join(sorted(allowed))}.")
    if upload.size == 0:
        fail("The file is empty.")
    if upload.size > max_mb * 1024 * 1024:
        fail(f"Files can be at most {max_mb} MB.")
    check_content(upload, ext)
    stored = f"{uuid.uuid4().hex}.{ext}"
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    upload.seek(0)
    with open(root / stored, "xb") as out:
        for chunk in upload.chunks():
            digest.update(chunk)
            out.write(chunk)
    (root / stored).chmod(0o640)
    return {"name": name, "stored_name": stored, "size": upload.size, "sha256": digest.hexdigest(), "content_type": TYPES[ext]}


def private_path(stored_name):
    return Path(settings.PRIVATE_STORAGE_ROOT) / Path(stored_name).name
