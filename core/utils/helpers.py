"""
Utility functions used across the project.
"""
import uuid
import os
import mimetypes


def generate_unique_filename(original_name: str) -> str:
    """
    Generate a unique filename while preserving the extension.
    Example: 'photo.jpg' -> 'a1b2c3d4-e5f6-..._photo.jpg'
    """
    ext = os.path.splitext(original_name)[1]
    unique_name = f"{uuid.uuid4().hex}{ext}"
    return unique_name


def get_storage_path(user_id: str, folder_path: str = "", filename: str = "") -> str:
    """
    Build a hierarchical storage path: <user_id>/<folder_path>/<filename>
    """
    parts = [str(user_id)]
    if folder_path:
        parts.append(folder_path)
    if filename:
        parts.append(filename)
    return "/".join(parts)


def guess_mime_type(filename: str) -> str:
    """Guess MIME type from filename. Defaults to 'application/octet-stream'."""
    mime_type, _ = mimetypes.guess_type(filename)
    return mime_type or 'application/octet-stream'


def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"
