# 路径参数
from enum import Enum

from fastapi import FastAPI

app = FastAPI()

# 类型限制
@app.get("/items/{item_id}")
async def read_item(item_id: int):
    return {"item_id": item_id}

# 枚举
class ModelName(str, Enum):
    alexnet = 'alexnet'
    resnet = 'resnet'
    lenet = 'lenet'


@app.get("/models/{model_name}")
async def get_model(model_name: ModelName):
    if model_name is ModelName.alexnet:
        pass
    
    if model_name.name == 'resnet':
        pass

    return {"model_name": mode_name}

# 路径
@app.get('/files/{file_path:path}')
async def read_file(file_path: str):
    return {"file_path": file_path}
