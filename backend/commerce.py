"""Local food catalog and ordering workflows."""
import json
import math
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from functools import lru_cache
from pathlib import Path
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.getenv('TWIGGY_DB', str(ROOT / 'twiggy.db')))
STAGES = ['PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY', 'DELIVERED']


@lru_cache(maxsize=8)
def engine(path):
    return create_engine('sqlite://', creator=lambda: sqlite3.connect(path, timeout=20, check_same_thread=False), pool_pre_ping=True)


@contextmanager
def database():
    pooled = engine(str(DB)).raw_connection()
    connection = pooled.driver_connection
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        pooled.close()


def initialize():
    with database() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS restaurants(id TEXT PRIMARY KEY, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS dishes(id TEXT PRIMARY KEY, restaurant_id TEXT NOT NULL, data TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS dish_restaurant ON dishes(restaurant_id);
        CREATE TABLE IF NOT EXISTS profile(id INTEGER PRIMARY KEY, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS cart(dish_id TEXT PRIMARY KEY, quantity INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS previews(id TEXT PRIMARY KEY, snapshot TEXT NOT NULL, expires REAL NOT NULL, consumed INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY, snapshot TEXT NOT NULL, created REAL NOT NULL, cancelled INTEGER DEFAULT 0);
        ''')
        for filename, table in [('restaurants.json', 'restaurants'), ('dishes.json', 'dishes')]:
            for item in json.loads((ROOT / 'dataset' / filename).read_text(encoding='utf-8')):
                if table == 'restaurants':
                    db.execute('INSERT OR REPLACE INTO restaurants VALUES (?,?)', (item['id'], json.dumps(item)))
                else:
                    db.execute('INSERT OR REPLACE INTO dishes VALUES (?,?,?)', (item['id'], item['restaurant_id'], json.dumps(item)))
        default = dict(name='Local user', city='Bengaluru', diet='veg', allergens=[], budget=500, address='', lat=None, lng=None)
        db.execute('INSERT OR IGNORE INTO profile VALUES (1,?)', (json.dumps(default),))


def profile():
    with database() as db:
        return json.loads(db.execute('SELECT data FROM profile WHERE id=1').fetchone()[0])


def save_profile(data):
    with database() as db:
        db.execute('UPDATE profile SET data=? WHERE id=1', (json.dumps(data),))
    return data


def records(table):
    if table not in ('restaurants', 'dishes'):
        raise ValueError('Unknown catalog')
    with database() as db:
        return [json.loads(r[0]) for r in db.execute(f'SELECT data FROM {table} ORDER BY id')]


def record(table, id):
    if table not in ('restaurants', 'dishes'):
        raise ValueError('Unknown catalog')
    with database() as db:
        row = db.execute(f'SELECT data FROM {table} WHERE id=?', (id,)).fetchone()
    if not row:
        raise ValueError(f'{table[:-1].title()} not found')
    return json.loads(row[0])


def distance_km(a, b, c, d):
    p, q = math.radians(a), math.radians(c)
    h = math.sin((q-p)/2)**2 + math.cos(p)*math.cos(q)*math.sin(math.radians(d-b)/2)**2
    return 6371 * 2 * math.asin(min(1, math.sqrt(h)))


def available(r):
    if not r['is_open']:
        return False
    try:
        start, end = r['open_hours'].split('-')
        now = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime('%H:%M')
        return start <= now < end if start <= end else now >= start or now < end
    except (ValueError, KeyError):
        return False


def eta(dish, restaurant, user):
    if user.get('lat') is not None and user.get('lng') is not None:
        km = distance_km(restaurant['lat'], restaurant['lng'], user['lat'], user['lng'])
        return dish['prep_minutes'] + max(3, math.ceil(km / 18 * 60))
    return dish['prep_minutes'] + 15


def fits(d, user):
    diet = user['diet']
    if diet in ('veg', 'jain') and d['veg_type'] != 'veg':
        return False
    if diet == 'eggetarian' and d['veg_type'] not in ('veg', 'egg'):
        return False
    if diet == 'jain' and not d.get('jain_friendly'):
        return False
    allergens = d.get('allergens')
    if user['allergens'] and not isinstance(allergens, list):
        return False
    normalize = lambda s: s.strip().casefold().replace('_', ' ').removesuffix('s')
    return not ({normalize(a) for a in user['allergens']} & {normalize(a) for a in (allergens or [])})


def search(city=None, cuisine=None, vegetarian=False, max_price=None, min_rating=0, max_eta=None, open_only=True):
    user = profile()
    city = city or user['city']
    dishes = records('dishes')
    result = []
    for r in records('restaurants'):
        if r['city'].casefold() != city.casefold() or (cuisine and cuisine.casefold() not in r['cuisine'].casefold()):
            continue
        if r['rating'] < min_rating or (open_only and not available(r)):
            continue
        candidates = [d for d in dishes if d['restaurant_id'] == r['id'] and fits(d, user)
                      and (not vegetarian or d['veg_type'] == 'veg')
                      and (max_price is None or d['price'] <= max_price)
                      and (max_eta is None or eta(d, r, user) <= max_eta)]
        if candidates:
            result.append({**r, 'available': available(r), 'matching_dishes': len(candidates),
                           'starting_price': min(d['price'] for d in candidates)})
    return result


def menu(restaurant_id):
    r = record('restaurants', restaurant_id)
    user = profile()
    return [{**d, 'fits_profile': fits(d, user), 'eta_minutes': eta(d, r, user)}
            for d in records('dishes') if d['restaurant_id'] == restaurant_id]


def cart():
    with database() as db:
        rows = db.execute('SELECT * FROM cart ORDER BY dish_id').fetchall()
    items = []
    for row in rows:
        d = record('dishes', row['dish_id'])
        items.append({**d, 'quantity': row['quantity'], 'line_total': d['price'] * row['quantity']})
    subtotal = sum(i['line_total'] for i in items)
    charge = 30 if items else 0
    return dict(items=items, subtotal=subtotal, delivery_charge=charge, total=subtotal+charge)


def validate(d, user):
    r = record('restaurants', d['restaurant_id'])
    if not available(r):
        raise ValueError('Restaurant is closed')
    if not fits(d, user):
        raise ValueError('Dish conflicts with dietary or allergen preferences')


def set_quantity(dish_id, quantity, add=False):
    if not 0 <= quantity <= 20:
        raise ValueError('Quantity must be between 0 and 20')
    d = record('dishes', dish_id)
    if quantity:
        validate(d, profile())
    current = cart()
    old = next((i['quantity'] for i in current['items'] if i['id'] == dish_id), 0)
    quantity = old + quantity if add else quantity
    if quantity > 20:
        raise ValueError('Maximum quantity is 20')
    others = [i for i in current['items'] if i['id'] != dish_id]
    if quantity and any(i['restaurant_id'] != d['restaurant_id'] for i in others):
        raise ValueError('Choose dishes from one restaurant per order')
    total = sum(i['line_total'] for i in others) + d['price'] * quantity + (30 if others or quantity else 0)
    if total > profile()['budget']:
        raise ValueError('Cart exceeds your budget')
    with database() as db:
        if quantity:
            db.execute('INSERT OR REPLACE INTO cart VALUES (?,?)', (dish_id, quantity))
        else:
            db.execute('DELETE FROM cart WHERE dish_id=?', (dish_id,))
    return cart()


def snapshot():
    c, user = cart(), profile()
    if not c['items']:
        raise ValueError('Cart is empty')
    for d in c['items']:
        validate(d, user)
    if c['total'] > user['budget']:
        raise ValueError('Cart exceeds your budget')
    r = record('restaurants', c['items'][0]['restaurant_id'])
    return {**c, 'restaurant': r['name'], 'address': user.get('address', ''),
            'eta_minutes': max(eta(d, r, user) for d in c['items'])}


def preview():
    s = snapshot()
    id = str(uuid.uuid4())
    with database() as db:
        db.execute('INSERT INTO previews(id,snapshot,expires) VALUES (?,?,?)', (id, json.dumps(s, sort_keys=True), time.time()+300))
    return {**s, 'confirmation_id': id, 'expires_in_seconds': 300, 'additional_confirmation_required': s['total'] > 2000}


def place(confirmation_id, confirm_large=False):
    s = snapshot()
    if s['total'] > 2000 and not confirm_large:
        raise ValueError('Additional confirmation required for totals above ₹2,000')
    with database() as db:
        p = db.execute('SELECT * FROM previews WHERE id=?', (confirmation_id,)).fetchone()
        if not p or p['consumed'] or p['expires'] < time.time() or p['snapshot'] != json.dumps(s, sort_keys=True):
            raise ValueError('Preview is invalid, expired, or cart has changed')
        id = str(uuid.uuid4())
        db.execute('UPDATE previews SET consumed=1 WHERE id=?', (confirmation_id,))
        db.execute('INSERT INTO orders(id,snapshot,created) VALUES (?,?,?)', (id, json.dumps(s), time.time()))
        db.execute('DELETE FROM cart')
    return order(id)


def order(id, interval=30):
    with database() as db:
        row = db.execute('SELECT * FROM orders WHERE id=?', (id,)).fetchone()
    if not row:
        raise ValueError('Order not found')
    stage = min(4, int((time.time()-row['created']) / max(1, interval)))
    return {**json.loads(row['snapshot']), 'id': id, 'created': row['created'],
            'status': 'CANCELLED' if row['cancelled'] else STAGES[stage]}


def orders(interval=30):
    with database() as db:
        ids = [r[0] for r in db.execute('SELECT id FROM orders ORDER BY created DESC')]
    return [order(id, interval) for id in ids]


def cancel(id, interval=30):
    if order(id, interval)['status'] not in ('PLACED', 'ACCEPTED'):
        raise ValueError('Only placed or accepted orders can be cancelled')
    with database() as db:
        db.execute('UPDATE orders SET cancelled=1 WHERE id=?', (id,))
    return order(id, interval)
