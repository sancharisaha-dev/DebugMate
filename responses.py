"""JSON response format and application errors."""
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic.alias_generators import to_camel

from models import ErrorReport


def to_dict(row, hide=("password_hash", "user_id")) -> dict:
    return {to_camel(c.name): getattr(row, c.name)
            for c in row.__table__.columns if c.name not in hide}


def report_dict(r: ErrorReport) -> dict:
    return {**to_dict(r), "analysis": to_dict(r.analysis) if r.analysis else None,
            "tags": [t.name for t in r.tags]}


def ok(data, message: str | None = None, status: int = 200):
    body = {"success": True, "data": data, **({"message": message} if message else {})}
    return JSONResponse(jsonable_encoder(body), status_code=status)


def fail(status: int, code: str, message: str, details=None):
    error = {"code": code, "message": message, **({"details": details} if details else {})}
    return JSONResponse(jsonable_encoder({"success": False, "error": error}), status_code=status)


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message
