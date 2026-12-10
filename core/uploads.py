"""Upload validation: extension allow-list, content signature, size, malware scan."""
import io
import os
import shlex
import subprocess
import tempfile
import uuid
import zipfile

from django.conf import settings
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404

# extension -> accepted leading bytes
SIGNATURES = {
    ".pdf": [b"%PDF-"],
    ".png": [b"\x89PNG\r\n\x1a\n"],
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
    ".docx": [b"PK\x03\x04"],
    ".xlsx": [b"PK\x03\x04"],
}
DOCUMENT_TYPES = (".pdf", ".png", ".jpg", ".jpeg", ".docx", ".xlsx")
IMAGE_TYPES = (".png", ".jpg", ".jpeg")
_ZIP_MEMBER = {".docx": "word/", ".xlsx": "xl/"}


def validate_upload(upload, allowed=DOCUMENT_TYPES):
    extension = os.path.splitext(upload.name)[1].lower()
    if extension not in allowed:
        raise ValidationError(f"File type not allowed. Allowed: {', '.join(allowed)}")
    if upload.size > settings.MAX_UPLOAD_BYTES:
        raise ValidationError(f"File is larger than {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    upload.seek(0)
    data = upload.read()
    upload.seek(0)
    if not any(data.startswith(sig) for sig in SIGNATURES[extension]):
        raise ValidationError("The file content does not match its extension.")
    if extension in _ZIP_MEMBER:
        try:
            names = zipfile.ZipFile(io.BytesIO(data)).namelist()
        except zipfile.BadZipFile:
            raise ValidationError("The file is damaged or not a real Office document.")
        if not any(n.startswith(_ZIP_MEMBER[extension]) for n in names):
            raise ValidationError("The file content does not match its extension.")
        if any(n.lower().endswith("vbaproject.bin") for n in names):
            raise ValidationError("Files containing macros are not allowed.")
    if extension in IMAGE_TYPES:
        from PIL import Image

        try:
            Image.open(io.BytesIO(data)).verify()
        except Exception:
            raise ValidationError("The image is damaged or not a real image.")
    _scan(data)
    return upload


def _scan(data):
    command = settings.MALWARE_SCAN_COMMAND
    if not command:
        return
    handle, path = tempfile.mkstemp()
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        result = subprocess.run(shlex.split(command) + [path], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        # Fail closed: a configured scanner that cannot run blocks the upload.
        raise ValidationError("The file could not be scanned. Please try again later.")
    finally:
        if os.path.exists(path):
            os.remove(path)
    if result.returncode != 0:
        raise ValidationError("The file was rejected by the malware scanner.")


def random_name(prefix, filename):
    """Server-generated file name; the user's name never reaches the filesystem."""
    return f"{prefix}/{uuid.uuid4().hex}{os.path.splitext(filename)[1].lower()}"


def private_file_response(field_file, download_name, as_attachment=True):
    """Stream a private file. Callers must check permission first."""
    if not field_file:
        raise Http404
    try:
        handle = field_file.open("rb")
    except FileNotFoundError:
        raise Http404("File is missing from storage.")
    extension = os.path.splitext(field_file.name)[1]
    return FileResponse(handle, as_attachment=as_attachment, filename=f"{download_name}{extension}")
