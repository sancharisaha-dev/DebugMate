"""Entry point. Run: uvicorn app:app --reload"""
import logging
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from database import Base, engine
from models import now
from responses import AppError, fail, ok
from routes import auth_routes, insight_routes, report_routes


log = logging.getLogger("debugmate")
Base.metadata.create_all(engine)  # creates missing tables only; it does not migrate


app = FastAPI(title="DebugMate AI", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_methods=["*"], allow_headers=["*"],
                   allow_origins=[os.getenv("CORS_ORIGIN", "http://localhost:3000")])
for module in (auth_routes, report_routes, insight_routes):
    app.include_router(module.router)


@app.get("/")
def root():
    return {"success": True, "message": "Welcome to DebugMate AI API", "documentation": "/docs"}


@app.get("/health")
@app.get("/api/health")
def health():
    return ok({"status": "ok", "timestamp": now()})


@app.exception_handler(AppError)
def on_app_error(_: Request, e: AppError):
    return fail(e.status, e.code, e.message)


@app.exception_handler(RequestValidationError)
def on_validation_error(_: Request, e: RequestValidationError):
    # only field and message: echoing the input would leak passwords
    details = [{"field": ".".join(map(str, x["loc"])), "message": x["msg"]} for x in e.errors()]
    return fail(400, "VALIDATION_ERROR", "Invalid request data", details)


@app.exception_handler(StarletteHTTPException)
def on_http_error(_: Request, e: HTTPException):
    return fail(e.status_code, "NOT_FOUND" if e.status_code == 404 else "HTTP_ERROR", str(e.detail))


@app.exception_handler(Exception)
def on_unhandled(_: Request, e: Exception):
    log.error("Unhandled error", exc_info=e)
    return fail(500, "INTERNAL_SERVER_ERROR", "Something went wrong")
