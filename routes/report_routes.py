"""Error report CRUD, log upload and AI analysis."""
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ai_service import analyze, analyze_in_background, find_duplicate, fingerprint
from database import get_db
from jwt_handler import current_user
from models import ErrorReport, User
from responses import AppError, ok, report_dict, to_dict
from schemas import ReportCreate, ReportUpdate


router = APIRouter(prefix="/api")


def owned(report_id: str, user: User, db: Session) -> ErrorReport:
    report = db.get(ErrorReport, report_id)
    if not report or report.user_id != user.id:  # same 404, so ids cannot be probed
        raise AppError(404, "REPORT_NOT_FOUND", "Error report not found")
    return report


def save_report(body: ReportCreate, tasks: BackgroundTasks, user: User, db: Session):
    report = ErrorReport(**body.model_dump(), user_id=user.id,
                         fingerprint=fingerprint(body.language, body.raw_error))
    db.add(report)
    db.commit()
    twin = find_duplicate(db, report)
    tasks.add_task(analyze_in_background, report.id)
    return ok({**report_dict(report), "duplicateOf": twin.id if twin else None},
              "Error report created successfully", 201)


@router.post("/errors", status_code=201)
def create_report(body: ReportCreate, tasks: BackgroundTasks,
                  user: User = Depends(current_user), db: Session = Depends(get_db)):
    return save_report(body, tasks, user, db)


@router.post("/errors/upload", status_code=201)
def upload_log(tasks: BackgroundTasks, file: UploadFile = File(),
               title: str = Form(), language: str = Form(),
               user: User = Depends(current_user), db: Session = Depends(get_db)):
    content = file.file.read(20001)  # bounded read protects memory
    if len(content) > 20000:
        raise AppError(413, "FILE_TOO_LARGE", "Log file must be 20 KB or smaller")
    try:
        body = ReportCreate(title=title, language=language,
                            raw_error=content.decode("utf-8", errors="replace"))
    except ValueError:
        raise AppError(400, "VALIDATION_ERROR", "Invalid title, language or file content")
    return save_report(body, tasks, user, db)


@router.get("/errors")
def list_reports(page: int = Query(1, ge=1), limit: int = Query(10, ge=1, le=100),
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    mine = ErrorReport.user_id == user.id
    total = db.scalar(select(func.count()).select_from(ErrorReport).where(mine))
    rows = db.scalars(select(ErrorReport).where(mine).order_by(ErrorReport.created_at.desc())
                      .offset((page - 1) * limit).limit(limit)).all()
    return ok({"reports": [report_dict(r) for r in rows],
               "pagination": {"page": page, "limit": limit, "total": total,
                              "totalPages": -(-total // limit)}})


@router.get("/errors/{report_id}")
def get_report(report_id: str, user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    return ok(report_dict(owned(report_id, user, db)))


@router.put("/errors/{report_id}")
@router.patch("/errors/{report_id}")
def update_report(report_id: str, body: ReportUpdate, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    report = owned(report_id, user, db)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(report, key, value)
    db.commit()
    return ok(report_dict(report), "Report updated successfully")


@router.delete("/errors/{report_id}")
def delete_report(report_id: str, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    db.delete(owned(report_id, user, db))
    db.commit()
    return ok({"deleted": True}, "Report deleted successfully")


@router.post("/errors/{report_id}/analyze")
def analyze_report(report_id: str, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    result = analyze(db, owned(report_id, user, db))
    return ok(to_dict(result), "AI analysis generated successfully")
