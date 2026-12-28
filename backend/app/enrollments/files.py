"""Entrega de ficheiros reservados pelo Nginx ou diretamente no Flask local (ADR-0004)."""

from pathlib import Path
from urllib.parse import quote, unquote

from flask import Response, current_app, send_file
from werkzeug.utils import secure_filename

from app.errors import ApiError

VIDEO_TYPES = {".mp4": "video/mp4", ".webm": "video/webm", ".ogv": "video/ogg"}


def stored_path(value: str | None) -> str | None:
    """Aceita caminhos relativos ao volume e o prefixo /uploads/ do backoffice."""
    if not value:
        return None
    path = unquote(value.removeprefix("/uploads/"))
    if (
        any(character in path for character in "\\:%?#")
        or any(ord(character) < 32 or ord(character) == 127 for character in path)
        or any(part in {"", ".", ".."} for part in path.split("/"))
    ):
        return None
    return path


def video_path(value: str | None) -> str | None:
    path = stored_path(value)
    if path and Path(path).suffix.lower() in VIDEO_TYPES:
        return path
    return None


def deliver(path: str | None, *, attachment: bool) -> Response:
    root = Path(current_app.config["UPLOADS_ROOT"]).resolve()
    file = (root / path).resolve() if path else root
    if not file.is_relative_to(root) or not file.is_file():
        raise ApiError(404, "not_found", "O ficheiro não existe.")

    mimetype = "application/octet-stream" if attachment else VIDEO_TYPES[Path(path).suffix.lower()]
    if current_app.config["UPLOADS_ACCEL_REDIRECT"]:
        response = Response(mimetype=mimetype)
        response.headers["X-Accel-Redirect"] = "/protected-uploads/" + quote(path)
        if attachment:
            response.headers.set(
                "Content-Disposition",
                "attachment",
                filename=secure_filename(file.name) or "ficheiro",
            )
        return response
    return send_file(file, mimetype=mimetype, as_attachment=attachment, conditional=True)
