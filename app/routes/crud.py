"""One router factory gives every resource the same secure CRUD behaviour."""
from typing import Literal
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from .. import schemas as s
from ..database import get_db
from ..models import Category, ChatMessage, Conversation, Note, Task, User
from ..security import current_user, owned


def check_refs(db, data: dict, user: User):
    """Stop a user linking their rows to someone else's category or conversation."""
    for key, model in (("category_id", Category), ("conversation_id", Conversation)):
        if data.get(key) is not None:
            owned(db, model, data[key], user)


def crud(path, model, create, patch, out, search):
    router = APIRouter(prefix=f"/{path}", tags=[path.title()],
                       responses={401: {"description": "Not authenticated"}, 404: {"description": "Not found"}})

    @router.post("", response_model=out, status_code=201)
    def add(body: create, user=Depends(current_user), db: Session = Depends(get_db)):
        data = body.model_dump()
        check_refs(db, data, user)
        item = model(**data, user_id=user.id)
        db.add(item)
        db.commit()
        return item

    @router.get("")
    def list_items(
        q: str | None = Query(None, max_length=100), category_id: int | None = None,
        completed: bool | None = None, conversation_id: int | None = None,
        sort: Literal["id", "created_at", "updated_at"] = "id", order: Literal["asc", "desc"] = "desc",
        page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100),
        user=Depends(current_user), db: Session = Depends(get_db),
    ):
        """Search (`q`), filter, sort and paginate. Filters a resource lacks are ignored."""
        where = [model.user_id == user.id]
        if q:
            where.append(or_(*[getattr(model, f).icontains(q, autoescape=True) for f in search]))
        for key, value in dict(category_id=category_id, completed=completed,
                               conversation_id=conversation_id).items():
            if value is not None and hasattr(model, key):
                where.append(getattr(model, key) == value)
        column = getattr(model, sort)
        rows = db.scalars(select(model).where(*where).order_by(getattr(column, order)(), model.id)
                          .offset((page - 1) * size).limit(size))
        total = db.scalar(select(func.count()).select_from(model).where(*where))
        return {"items": [out.model_validate(r) for r in rows], "total": total, "page": page, "size": size}

    @router.get("/{item_id}", response_model=out)
    def read(item_id: int, user=Depends(current_user), db: Session = Depends(get_db)):
        return owned(db, model, item_id, user)

    def apply(db, item_id, data, user):
        item = owned(db, model, item_id, user)
        check_refs(db, data, user)
        for key, value in data.items():
            setattr(item, key, value)
        db.commit()
        return item

    @router.put("/{item_id}", response_model=out)
    def replace(item_id: int, body: create, user=Depends(current_user), db: Session = Depends(get_db)):
        return apply(db, item_id, body.model_dump(), user)

    @router.patch("/{item_id}", response_model=out)
    def update(item_id: int, body: patch, user=Depends(current_user), db: Session = Depends(get_db)):
        return apply(db, item_id, body.model_dump(exclude_unset=True), user)

    @router.delete("/{item_id}", status_code=204)
    def delete(item_id: int, user=Depends(current_user), db: Session = Depends(get_db)):
        db.delete(owned(db, model, item_id, user))
        db.commit()
        return Response(status_code=204)

    return router


routers = [
    crud("categories", Category, s.CategoryIn, s.CategoryPatch, s.CategoryOut, ["name"]),
    crud("notes", Note, s.NoteIn, s.NotePatch, s.NoteOut, ["title", "content"]),
    crud("tasks", Task, s.TaskIn, s.TaskPatch, s.TaskOut, ["title", "description"]),
    crud("conversations", Conversation, s.ConversationIn, s.ConversationPatch, s.ConversationOut, ["title"]),
    crud("messages", ChatMessage, s.MessageIn, s.MessagePatch, s.MessageOut, ["content"]),
]
