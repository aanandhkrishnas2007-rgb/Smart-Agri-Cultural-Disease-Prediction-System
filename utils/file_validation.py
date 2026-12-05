"""Secure file validation and saving helpers for uploaded plant leaf images."""

from io import BytesIO
from pathlib import Path
from typing import Optional, Set, Tuple
from uuid import uuid4

from PIL import Image, UnidentifiedImageError
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG"}


def is_allowed_extension(filename: str, allowed_extensions: Set[str]) -> bool:
    """Return True if filename has an allowed image extension."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in allowed_extensions


def _validate_image_bytes(raw_bytes: bytes) -> Tuple[bool, Optional[str], Optional[str]]:
    """Verify that raw_bytes represent a valid, non-corrupt JPEG or PNG image."""
    if not raw_bytes:
        return False, "The uploaded file is empty.", None

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img_format = (img.format or "").upper()
            img.verify()
        if img_format not in ALLOWED_IMAGE_FORMATS:
            return False, "Invalid image content. Only JPEG and PNG images are allowed.", None

        # Re-open and force pixel decoding to catch truncated/corrupt files.
        with Image.open(BytesIO(raw_bytes)) as img:
            img.convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError):
        return False, "The uploaded file is corrupted or not a valid image.", None

    extension = "jpg" if img_format == "JPEG" else "png"
    return True, None, extension


def validate_and_save_image(
    file_storage: Optional[FileStorage],
    upload_folder: str,
    allowed_extensions: Set[str],
    max_bytes: int,
) -> Tuple[bool, str, Optional[str]]:
    """Validate an uploaded image and save it safely with a unique filename.

    Returns:
        (True, saved_filename, static_relative_path) on success, or
        (False, error_message, None) on validation failure.
    """
    if file_storage is None or not file_storage.filename:
        return False, "Please choose a plant leaf image to upload.", None

    original_name = secure_filename(file_storage.filename)
    if not original_name or not is_allowed_extension(original_name, allowed_extensions):
        return False, "Unsupported file type. Please upload a JPG, JPEG, or PNG image.", None

    raw_bytes = file_storage.read()
    if len(raw_bytes) > max_bytes:
        max_mb = max_bytes / (1024 * 1024)
        return False, f"File exceeds the maximum allowed size of {max_mb:.0f} MB.", None

    is_valid, error_msg, verified_ext = _validate_image_bytes(raw_bytes)
    if not is_valid or verified_ext is None:
        return False, error_msg or "Invalid image file.", None

    stem = Path(original_name).stem[:40] or "leaf"
    safe_name = f"{stem}_{uuid4().hex[:12]}.{verified_ext}"

    target_dir = Path(upload_folder)
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / safe_name

    target_path.write_bytes(raw_bytes)
    return True, safe_name, f"uploads/{safe_name}"
