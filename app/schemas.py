from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


class Register(In):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=72)


class ProfileUpdate(In):
    full_name: str = Field(min_length=1, max_length=100)


class UserOut(Out):
    email: str
    full_name: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CategoryIn(In):
    name: str = Field(min_length=1, max_length=100, examples=["Work"])


class CategoryPatch(In):
    name: str = Field(None, min_length=1, max_length=100)


class CategoryOut(Out):
    name: str


class NoteIn(In):
    title: str = Field(min_length=1, max_length=200, examples=["Meeting notes"])
    content: str = Field("", max_length=50000)
    category_id: int | None = None


class NotePatch(NoteIn):
    title: str = Field(None, min_length=1, max_length=200)


class NoteOut(Out):
    title: str
    content: str
    category_id: int | None


class TaskIn(In):
    title: str = Field(min_length=1, max_length=200, examples=["Write report"])
    description: str = Field("", max_length=10000)
    completed: bool = False
    priority: int = Field(3, ge=1, le=5)
    category_id: int | None = None


class TaskPatch(TaskIn):
    title: str = Field(None, min_length=1, max_length=200)


class TaskOut(Out):
    title: str
    description: str
    completed: bool
    priority: int
    category_id: int | None


class ConversationIn(In):
    title: str = Field(min_length=1, max_length=200)


class ConversationPatch(In):
    title: str = Field(None, min_length=1, max_length=200)


class ConversationOut(Out):
    title: str
    document_id: int | None


class MessageIn(In):
    conversation_id: int
    content: str = Field(min_length=1, max_length=8000)


class MessagePatch(In):
    content: str = Field(None, min_length=1, max_length=8000)


class MessageOut(Out):
    conversation_id: int
    role: str
    content: str
    sources: list | None


class Ask(In):
    question: str = Field(min_length=1, max_length=4000, examples=["What is FastAPI?"])
    conversation_id: int | None = None


class Source(BaseModel):
    document_id: int
    filename: str
    page: int
    excerpt: str


class Answer(BaseModel):
    conversation_id: int
    answer: str
    sources: list[Source] = []


class DocumentOut(Out):
    filename: str
    pages: int
