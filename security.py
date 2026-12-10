from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

# user db
fake_users_db = {
    "yangqun": {
        "username": "yangqun",
        "full_name": "yangqun",
        "email": "yangqun@test.com",
        "hashed_password": "fakehashed+secret",
        "disabled": False,
    },
    "test": {
        "username": "test",
        "full_name": "test",
        "email": "test@test.com",
        "hashed_password": "fakehashed+secret2",
        "disabled": True,
    },
}

# models.
class User(BaseModel):
    username: str
    full_name: str | None = None
    email: str | None = None
    disabled: bool | None = None

class UserInDb(User):
    hashed_password: str

def fake_hash_password(password: str):
    return "fakehashed+" + password

def get_user(db, username: str):
    if username in db:
        user_dict = db.get(username)
        return UserInDb(**user_dict)

def fake_decode_token(token: str):
    user = get_user(fake_users_db, token)
    return user

# 依赖

oauth2_schema = OAuth2PasswordBearer(tokenUrl="token")

async def get_current_user(token: Annotated[str, Depends(oauth2_schema)]):
    user = fake_decode_token(token)
    if not user:
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Unauthorized.",
            headers = {"WWW-Authenticate": "Bearer"},
        )
    
    return user

async def get_current_active_user(current_user: Annotated[User, Depends(get_current_user)]):
    if current_user.disabled:
        raise HTTPException(
            status_code = 400,
            detail = "Inactive user."
        )
    
    return current_user

# API接口

app = FastAPI()

@app.post("/token")
async def login(form_data: Annotated[str, Depends(OAuth2PasswordRequestForm)]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(
            status_code = 400,
            detail = "Incorrect username or password",
        )
    user = UserInDb(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(
            status_code = 400,
            detail = "Incorrect username or password",
        )
    
    # generate token.
    return {
        "access_token": user.username,
        "token_type": "bearer",
    }

@app.get("/users/me")
async def read_users_me(current_active_user: Annotated[User, Depends(get_current_active_user)]):
    return current_active_user
