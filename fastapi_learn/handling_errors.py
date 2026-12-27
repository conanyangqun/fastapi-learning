# 处理错误
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse

app = FastAPI()

fake_items_db = {
    "foo": "FOO",
}

@app.get('/items/{item_id}')
async def read_item(item_id: str):
    if item_id not in fake_items_db:
        raise HTTPException(
            status_code=404,
            detail='Item not found',
            headers={"X-Error": "There goes my error"},

        )
    
    return fake_items_db[item_id]

# 自定义异常
class UnicornException(Exception):
    def __init__(self, name: str):
        self.name = name


@app.exception_handler(UnicornException)
async def unicorn_exception_handler(request, exec):
    return JSONResponse(
        status_code = 418,
        content = {'message': f"Oop! {exec.name} xxx"}
    )

@app.get('/unicorns/{name}')
async def read_unicorn(name: str):
    if name == 'yolo':
        raise UnicornException(name=name)
    return {"unicorn_name": name}

# 重写默认异常处理器
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exec):
    message = "Validation errors:"
    for error in exec.errors():
        message += f"\nField: {error['loc']}, Error: {error['msg']}"
    return PlainTextResponse(
        message,
        status_code=400,
    )
