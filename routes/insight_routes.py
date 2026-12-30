"""Search, search history and analytics."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from database import get_db
from jwt_handler import current_user
from models import Analysis, ApiUsage, ErrorReport, SearchHistory, User
from responses import AppError, ok, report_dict, to_dict


router = APIRouter(prefix="/api")


@router.get("/search")
def search(q: str = Query("", max_length=200), query: str = Query("", max_length=200),
           user: User = Depends(current_user), db: Session = Depends(get_db)):
    term = (q or query).strip()
    if not term:
        raise AppError(400, "VALIDATION_ERROR", "Provide a search term with ?q=")
    columns = (ErrorReport.title, ErrorReport.description, ErrorReport.raw_error,
               ErrorReport.language, ErrorReport.framework)
    rows = db.scalars(select(ErrorReport).where(
        ErrorReport.user_id == user.id,
        # autoescape makes % and _ literal characters instead of wildcards
        or_(*(c.icontains(term, autoescape=True) for c in columns)),
    ).order_by(ErrorReport.created_at.desc()).limit(100)).all()
    db.add(SearchHistory(user_id=user.id, query=term))
    db.commit()
    return ok([report_dict(r) for r in rows])


@router.get("/search/history")
def history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(SearchHistory).where(SearchHistory.user_id == user.id)
                      .order_by(SearchHistory.created_at.desc()).limit(50)).all()
    return ok([to_dict(r) for r in rows])


@router.get("/analytics")
def analytics(user: User = Depends(current_user), db: Session = Depends(get_db)):
    by_status = dict(db.execute(
        select(ErrorReport.status, func.count()).where(ErrorReport.user_id == user.id)
        .group_by(ErrorReport.status)).all())
    analyses = db.scalar(select(func.count(Analysis.id)).join(
        ErrorReport, Analysis.report_id == ErrorReport.id).where(ErrorReport.user_id == user.id))
    searches = db.scalar(select(func.count(SearchHistory.id))
                         .where(SearchHistory.user_id == user.id))
    tokens, ms = db.execute(select(
        func.coalesce(func.sum(ApiUsage.total_tokens), 0),
        func.coalesce(func.sum(ApiUsage.processing_time_ms), 0),
    ).where(ApiUsage.user_id == user.id)).one()
    return ok({"totalReports": sum(by_status.values()),
               "openReports": by_status.get("OPEN", 0),
               "resolvedReports": by_status.get("RESOLVED", 0),
               "ignoredReports": by_status.get("IGNORED", 0),
               "totalAnalyses": analyses, "totalSearches": searches,
               "totalTokens": tokens, "totalProcessingTimeMs": ms})
