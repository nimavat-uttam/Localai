import logging
from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Conversation, Document, Note, Task, User
from ..security import current_user
from ..services import ollama

router = APIRouter(tags=["System"])


def db_ok(db) -> bool:
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        logging.getLogger("localai").exception("Database check failed")
        return False


@router.get("/health", responses={503: {"description": "Database down"}})
def health(response: Response, db: Session = Depends(get_db)):
    database, ai = db_ok(db), ollama.status()
    if not database:
        response.status_code = 503
    healthy = database and ai["llm_ready"] and ai["embed_ready"]
    return {"status": "ok" if healthy else "degraded", "database": database, "ollama": ai}


@router.get("/dashboard")
def dashboard(user=Depends(current_user), db: Session = Depends(get_db)):
    """Your own counts, plus the platform-wide user total."""
    def count(model, *where):
        if model is not User:
            where += (model.user_id == user.id,)
        return db.scalar(select(func.count()).select_from(model).where(*where))

    return {"total_users": count(User), "notes": count(Note), "tasks": count(Task),
            "completed_tasks": count(Task, Task.completed.is_(True)),
            "pending_tasks": count(Task, Task.completed.is_(False)),
            "conversations": count(Conversation), "documents": count(Document),
            "ai": ollama.status(), "api_status": "ok"}
