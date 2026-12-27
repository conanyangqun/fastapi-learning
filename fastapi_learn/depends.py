from typing import Annotated

from fastapi import Header, Cookie, Depends, FastAPI, HTTPException

app = FastAPI()

# 函数依赖
async def common_parameters(
    q: str | None = None,
    skip: int = 0,
    limit: int = 100,
):
    return {
        "q": q,
        "skip": skip,
        "limit": limit,
    }

CommonDeps = Annotated[dict, Depends(common_parameters)] # 类型别名

@app.get("/users")
async def read_users(common: Annotated[dict, Depends(common_parameters)]):
    return common

@app.get("/items1")
async def read_items(common: CommonDeps):
    return common

# 类依赖
class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items2")
async def read_items2(common: Annotated[CommonQueryParams, Depends(CommonQueryParams)]):
    return common

# 子依赖
def query_extractor(q: str | None = None):
    return q

def query_or_cookie_extractor(
    q: Annotated[str, Depends(query_extractor)],
    last_query: Annotated[str | None, Cookie()] = None,
):
    if not q:
        return last_query
    return q

@app.get("/items3")
async def read_items3(query_or_default: Annotated[str | None, Depends(query_or_cookie_extractor)]):
    return {"q_or_cookie": query_or_default}

# 路径操作装饰器中的依赖
async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(
            status_code=400,
            detail="X-Token header invalid",
        )

async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(
            status_code=400,
            detail="X-Key header invalid",
        )
    return x_key

@app.get("/items4", dependencies=[Depends(verify_token), Depends(verify_key)])
async def read_items4():
    return [
        {"item": "Foo"},
        {"item": "Bar"},
    ]

# 全局依赖
# app = FastAPI(dependencies=[Depends(verify_token), Depends(verify_key)])

# 带yield的依赖

class InternalError(Exception):
    pass

async def get_username():
    try:
        yield "Rick"
    except InternalError as e:
        print("Internal Error")
        raise

@app.get("/items/{item_id}")
async def read_items(item_id: str, username: Annotated[str, Depends(get_username)]):
    if item_id == "portal-gun":
	    raise InternalError(
            f"The portal gun is too dangerous to be owner by {username}"
        )
    
    if item_id != "plumbus":
        raise HTTPException(
            status_code=404, detail="Item not found, there's only a plumbs here."
        )

    return item_id
