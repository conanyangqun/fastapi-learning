# 响应模型-返回类型
from typing import Any

from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, EmailStr

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list[str] | None = None

# 注释返回类型
@app.post("/items/")
async def create_item(item: Item) -> Item:
    return item

# 响应模型
@app.post("/items2/", response_model=Item)
async def create_item(item: Item) -> Any:
    return item

# 类继承
class BaseUser(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None

class UserIn(BaseUser):
    password: str

@app.post("/user/")
async def create_user(user: UserIn) -> BaseUser:
    return user

# 其他返回值
@app.get("/portal")
async def get_portal(teleport: bool = False) -> Response:
    if teleport:
        return RedirectResponse(url="https://www.baidu.com")
    return JSONResponse(content={"message": "xxx"})

# 禁用响应模型
@app.get("/portal2", response_model=None)
async def get_portal2(teleport: bool = False) -> Response | dict:
    if teleport:
        return RedirectResponse(url="https://www.baidu.com")
    return {"message": "xxx"}

# 模型编码参数
class Item2(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float  = 10.5
    tags: list[str] = []

items = {
    'foo': {'name': 'FOO', 'price': 50.2},
    'bar': {'name': 'Bar', 'description': 'xxx', 'price': 62, 'tax': 20.2},
    'baz': {'name': 'BAZ', 'description': None, 'price': 50.2, 'tax': 10.5, 'tags': []},
}

@app.get(
    '/items/{item_id}',
    response_model=Item2,
    response_model_include={'name', 'description'},
    response_model_exclude_unset=True,
)
async def read_item(item_id: str):
    return items[item_id]
