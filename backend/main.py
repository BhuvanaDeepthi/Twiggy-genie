import os
import json
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from . import commerce as c, tools as t
from .mcp_adapter import mcp

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')


@asynccontextmanager
async def lifespan(app):
    c.initialize()
    async with mcp.session_manager.run():
        yield


app = FastAPI(title='Twiggy Genie', lifespan=lifespan)


def run(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


class Profile(BaseModel):
    name: str = 'Local user'
    city: str = 'Bengaluru'
    diet: str = 'veg'
    allergens: list[str] = []
    budget: float = Field(default=500, gt=0, le=100000)
    address: str = ''
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)


class Quantity(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=0, le=20)


class Placement(BaseModel):
    confirmation_id: str
    confirm_large: bool = False


@app.get('/api/profile')
def get_profile():
    return c.profile()


@app.put('/api/profile')
def update_profile(p: Profile):
    if p.diet not in ('veg', 'nonveg', 'jain', 'eggetarian'):
        raise HTTPException(400, 'Unknown diet')
    return c.save_profile(p.model_dump())


@app.get('/api/restaurants')
def restaurants(city: str | None = None, cuisine: str | None = None, max_price: float | None = None,
                min_rating: float = 0, max_eta: int | None = None, open_only: bool = True):
    return run(c.search, city=city, cuisine=cuisine, max_price=max_price, min_rating=min_rating,
               max_eta=max_eta, open_only=open_only)


@app.get('/api/restaurants/{restaurant_id}')
def restaurant(restaurant_id: str):
    return run(c.record, 'restaurants', restaurant_id)


@app.get('/api/restaurants/{restaurant_id}/menu')
def menu(restaurant_id: str):
    return run(c.menu, restaurant_id)


@app.get('/api/dishes')
def dishes():
    return c.records('dishes')


@app.get('/api/cart')
def cart():
    return c.cart()


@app.post('/api/cart/items')
def add(q: Quantity):
    return run(c.set_quantity, q.dish_id, q.quantity, add=True)


@app.put('/api/cart/items/{dish_id}')
def update(dish_id: str, q: Quantity):
    return run(c.set_quantity, dish_id, q.quantity)


@app.delete('/api/cart/items/{dish_id}')
def remove(dish_id: str):
    return run(c.set_quantity, dish_id, 0)


@app.post('/api/orders/preview')
def preview():
    return run(c.preview)


@app.post('/api/orders')
def place(p: Placement):
    return run(c.place, p.confirmation_id, p.confirm_large)


@app.get('/api/orders')
def orders():
    return c.orders(int(os.getenv('ORDER_STAGE_SECONDS', '30')))


@app.get('/api/orders/{order_id}')
def order(order_id: str):
    return run(c.order, order_id, int(os.getenv('ORDER_STAGE_SECONDS', '30')))


@app.post('/api/orders/{order_id}/cancel')
def cancel(order_id: str):
    return run(c.cancel, order_id, int(os.getenv('ORDER_STAGE_SECONDS', '30')))


class ChatMessage(BaseModel):
    role: str
    content: str


class Chat(BaseModel):
    messages: list[ChatMessage]


@app.post('/api/chat')
def chat(body: Chat):
    from .genie import stream_response
    if not os.getenv('GEMINI_API_KEY'):
        raise HTTPException(400, 'Gemini is not configured. Set GEMINI_API_KEY in .env. You can still browse and order manually.')
    def events():
        try:
            for event in stream_response([m.model_dump() for m in body.messages]):
                yield json.dumps(event) + chr(10)
        except Exception:
            yield json.dumps({'type': 'error', 'text': 'Gemini could not complete the request. Check the model configuration and try again.'}) + chr(10)
    return StreamingResponse(events(), media_type='application/x-ndjson')


# Serve the Vite production build from the same origin as the API on Render.
WEB_DIST = ROOT / 'frontend' / 'dist'


@app.get('/', include_in_schema=False)
def web_home():
    index = WEB_DIST / 'index.html'
    if index.is_file():
        return FileResponse(index)
    return {'service': 'Twiggy Genie API', 'docs': '/docs', 'frontend': 'Run the Vite dev server or build frontend.'}


if (WEB_DIST / 'assets').is_dir():
    app.mount('/assets', StaticFiles(directory=WEB_DIST / 'assets'), name='web-assets')


# The MCP application handles Streamable HTTP at /mcp.
app.mount('/', mcp.streamable_http_app())
