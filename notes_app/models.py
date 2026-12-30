# 定义数据模型
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, field_validator

Tag = Annotated[str, Field(min_length=1, max_length=50)]


class Note(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1, max_length=10000)
    tags: list[Tag] = Field(default_factory=list, max_length=20)


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    content: str | None = Field(default=None, min_length=1, max_length=10000)
    tags: list[Tag] | None = Field(default=None, max_length=20)

    @field_validator("title", "content", "tags", mode="before")
    @classmethod
    def reject_explicit_null(cls, value):
        if value is None:
            raise ValueError("must not be null; omit the field instead")
        return value


class NoteInDb(Note):
    id: str
    owner: str
    created_at: datetime
    updated_at: datetime


class User(BaseModel):
    username: str = Field(min_length=1, max_length=50)


class UserIn(User):
    password: str = Field(min_length=6, max_length=128)


class UserInDb(User):
    hashed_password: str


class Token(BaseModel):
    access_token: str
    token_type: str = Field(min_length=1)
