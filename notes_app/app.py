# fastapi app.
import asyncio
import os
import time
import uuid
from collections.abc import AsyncIterable
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash


from .models import Note, NoteInDb, NoteUpdate, Token, User, UserIn, UserInDb

# fake db
fake_users_db = {} # username -> UserInDb

fake_notes_db = {} # note_id -> NoteInDb

# functions
ACCESS_TOKEN_EXPIRE_MINUTES = 30
SECRET_KEY = os.getenv("SECRET_KEY", "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7")
ALGORITHM = "HS256"
password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("dummypassword")
oauth2_schema = OAuth2PasswordBearer(tokenUrl="/auth/login")


def verify_password(
    plain_password: str,
    hashed_password: str,
):
    return password_hash.verify(plain_password, hashed_password)

def authenticate_user(
    fake_db,
    username: str,
    password: str,
) -> UserInDb | None:
    user = fake_db.get(username)
    if not user:
        verify_password(password, DUMMY_HASH)
        return None
    
    if not verify_password(password, user.hashed_password):
        return None
    
    return user

def create_access_token(data, expires_delta: timedelta | None = None) -> str:
    if not expires_delta:
        expires = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    else:
        expires = datetime.now(timezone.utc) + expires_delta
    
    to_encode = data.copy()
    to_encode.update({"exp": expires})
    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    return encoded_jwt

def fake_archive_note_by_id(note_id: str):
    """
    模拟归档操作
    """
    time.sleep(1)

# fastapi.
app = FastAPI()

# middlewares
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    process_time = time.perf_counter() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

# depends
async def get_current_user(
    token: Annotated[str, Depends(oauth2_schema)]
) -> UserInDb:
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get('sub')
        if username is None:
            raise credentials_exception
    except InvalidTokenError:
        raise credentials_exception
    
    user = fake_users_db.get(username)
    if not user:
        raise credentials_exception
    
    return user

async def get_current_user_notes(
    current_user: Annotated[UserInDb, Depends(get_current_user)],
) -> dict[str, NoteInDb]:
    user_notes = {
        k:v for k, v in fake_notes_db.items()
        if v.owner == current_user.username
    }
    return user_notes

async def get_current_user_note_by_id(
    user_notes: Annotated[dict[str, NoteInDb], Depends(get_current_user_notes)],
    note_id: str,
) -> NoteInDb:
    note = user_notes.get(note_id)
    if not note:
        raise HTTPException(
            status_code=404,
            detail="Note not found."
        )
    return note

# auth
@app.post("/auth/register", response_model = User)
async def register(user: UserIn) -> User:
    if user.username in fake_users_db:
        raise HTTPException(
            status_code=409,
            detail="Username already registered.",
        )

    hashed_password = password_hash.hash(user.password)
    user_in_db = UserInDb(
        username = user.username,
        hashed_password=hashed_password
    )
    fake_users_db[user.username] = user_in_db
    return user_in_db

@app.post("/auth/login")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends()
):
    user = authenticate_user(fake_users_db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrent username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # generate token.
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires,
    )
    return Token(
        access_token = access_token,
        token_type = 'bearer',
    )

@app.post("/notes")
async def create_note(
    current_user: Annotated[UserInDb, Depends(get_current_user)],
    note: Note,
) -> NoteInDb:
    note_id = str(uuid.uuid4())
    while note_id in fake_notes_db:
        note_id = str(uuid.uuid4())
    
    note_in_db = NoteInDb(
        id = note_id,
        created_at = datetime.now(timezone.utc),
        updated_at = datetime.now(timezone.utc),
        owner = current_user.username,
        **note.model_dump(),
    )

    fake_notes_db[note_id] = note_in_db
    return note_in_db

@app.get("/notes")
async def get_notes(
    user_notes: Annotated[dict[str, NoteInDb], Depends(get_current_user_notes)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[NoteInDb]:
    return list(user_notes.values())[skip:skip + limit]

@app.get("/notes/search")
async def search_notes(
    user_notes: Annotated[dict[str, NoteInDb], Depends(get_current_user_notes)],
    q: Annotated[str | None, Query(max_length=100)] = None,
    tag: Annotated[str | None, Query(max_length=50)] = None,
) -> list[NoteInDb]:
    filtered_notes = user_notes
    if q:
        filtered_notes = {
            k:v for k,v in filtered_notes.items()
            if q.lower() in v.title.lower() or q.lower() in v.content.lower()
        }
    
    if tag:
        filtered_notes = {
            k:v for k,v in filtered_notes.items()
            if tag.lower() in [x.lower() for x in v.tags]
        }
    
    return list(filtered_notes.values())

@app.get("/notes/export/stream")
async def export_notes_stream(
    user_notes: Annotated[dict[str, NoteInDb], Depends(get_current_user_notes)]
) -> AsyncIterable[NoteInDb]:
    for i, note in enumerate(user_notes.values()):
        if i > 0:
            await asyncio.sleep(0.5)
        yield note

@app.get("/notes/{note_id}")
async def get_note_by_id(
    note: Annotated[NoteInDb, Depends(get_current_user_note_by_id)],
) -> NoteInDb:
    return note

@app.put("/notes/{note_id}")
async def full_update_note_by_id(
    note_in_db: Annotated[NoteInDb, Depends(get_current_user_note_by_id)],
    note: Note,
) -> NoteInDb:
    updated_note = note_in_db.model_copy(
        update={
            **note.model_dump(),
            "updated_at": datetime.now(timezone.utc),
        }
    )
    fake_notes_db[note_in_db.id] = updated_note
    return updated_note

@app.patch("/notes/{note_id}")
async def partial_update_note_by_id(
    note_in_db: Annotated[NoteInDb, Depends(get_current_user_note_by_id)],
    note: NoteUpdate,
) -> NoteInDb:
    updated_note = note_in_db.model_copy(
        update={
            **note.model_dump(exclude_unset=True),
            "updated_at": datetime.now(timezone.utc),
        }
    )
    fake_notes_db[note_in_db.id] = updated_note
    return updated_note

@app.delete("/notes/{note_id}")
async def delete_note_by_id(
    note: Annotated[NoteInDb, Depends(get_current_user_note_by_id)],
):
    del fake_notes_db[note.id]
    return {"message": "note deleted"}

@app.post("/notes/{note_id}/archive")
async def archive_note_by_id(
    note: Annotated[NoteInDb, Depends(get_current_user_note_by_id)],
    background_tasks: BackgroundTasks,
):
    background_tasks.add_task(
        fake_archive_note_by_id,
        note.id,
    )
    return {"message": "note archived"}
