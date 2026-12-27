# 定义数据模型
from datetime import datetime
from pydantic import BaseModel
from pydantic import Field

class Note(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1)
    tags: list[str] = []

class NoteInDb(Note):
    id: str
    owner: str
    created_at: datetime | None = None
    updated_at: datetime | None = None

class User(BaseModel):
    username: str

class UserIn(User):
    password: str

class UserInDb(User):
    hashed_password: str

class Token(BaseModel):
    access_token: str
    token_type: str
