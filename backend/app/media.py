import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile

from .models import Attachment

MAX_FILE_SIZE = 24 * 1024 * 1024
MAX_FILES = 3
MAX_REQUEST_SIZE = MAX_FILES * MAX_FILE_SIZE + 1024 * 1024


def content_type(extension: str, header: bytes):
    match extension:
        case ".png" if header.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        case ".jpg" | ".jpeg" if header.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        case ".gif" if header.startswith((b"GIF87a", b"GIF89a")):
            return "image/gif"
        case ".webp" if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
            return "image/webp"
        case ".mp3" if header.startswith(b"ID3") or (
            len(header) >= 3 and header[0] == 0xFF and header[1] & 0xE0 == 0xE0 and header[1] & 0x06
        ):
            return "audio/mpeg"
        case ".wav" if header.startswith(b"RIFF") and header[8:12] == b"WAVE":
            return "audio/wav"
        case ".ogg" if header.startswith(b"OggS"):
            return "audio/ogg"
        case ".m4a" if header[4:8] == b"ftyp":
            return "audio/mp4"
        case ".mp4" if header[4:8] == b"ftyp":
            return "video/mp4"
        case ".webm" if header.startswith(b"\x1a\x45\xdf\xa3") and b"webm" in header:
            return "video/webm"
    return None


def validated_attachments(files: list[UploadFile]):
    if len(files) > MAX_FILES:
        raise HTTPException(422, f"最多上传 {MAX_FILES} 个附件。")
    attachments = []
    for position, upload in enumerate(files):
        filename = (upload.filename or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
        if not upload.size or upload.size > MAX_FILE_SIZE:
            raise HTTPException(422, "每个附件须大于 0 字节且不超过 24 MB。")
        extension = Path(filename).suffix.lower()
        mime_type = content_type(extension, upload.file.read(512))
        upload.file.seek(0)
        if not mime_type:
            raise HTTPException(422, f"无法识别附件格式：{filename[:70]}")
        record = Attachment(id=uuid4().hex, filename=filename[:180], mime_type=mime_type, position=position)
        attachments.append((record, upload))
    return attachments


def save_entry(db, attachments, media_dir: Path):
    paths = []
    try:
        for record, upload in attachments:
            path = media_dir / record.id
            with path.open("xb") as dest:
                paths.append(path)
                shutil.copyfileobj(upload.file, dest)
            db.add(record)
        db.commit()
    except Exception:
        db.rollback()
        for path in paths:
            path.unlink(missing_ok=True)
        raise
