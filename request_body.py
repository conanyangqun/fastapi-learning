# 请求体

from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    price: float
    description: str | None = None
    tax: float | None = None

app = FastAPI()

@app.post('/items')
async def create_item(item: Item):
    item_dict = Item.mode_dump()
    if item.tax is not None:
        price_with_tax = item.price + item.tax
        item_dict.update({'price_with_tax': price_with_tax})
    return item_dict


@app.put('/items/{item_id}')
async def update_item(
    item_id: int,
    item: Item,
    q: str | None = None,    
):
    result = {
        'item_id': item_id,
        **item.model_dump(),
    }
    if q:
        result.update({
            'q': q,
        })
    return result
