import time
import pytest
from backend import commerce as c
from backend.main import app
from fastapi.testclient import TestClient


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    monkeypatch.setattr(c, 'DB', tmp_path / 'test.db')
    c.initialize()
    return c


def open_dish(c):
    restaurants = {r['id']: r for r in c.records('restaurants')}
    return next(d for d in c.records('dishes') if c.available(restaurants[d['restaurant_id']]) and c.fits(d, c.profile()))


def test_catalog(catalog):
    assert len(c.records('restaurants')) == 120
    assert len(c.records('dishes')) == 3000
    assert c.record('restaurants', 'R001')['id'] == 'R001'
    assert c.record('dishes', 'D0001')['restaurant_id'] == 'R001'


def test_order_workflow(catalog):
    d = open_dish(c)
    c.set_quantity(d['id'], 1, add=True)
    p = c.preview()
    o = c.place(p['confirmation_id'])
    assert o['status'] == 'PLACED'
    assert c.cart()['items'] == []
    assert c.order(o['id'], interval=1)['id'] == o['id']
    assert c.cancel(o['id'])['status'] == 'CANCELLED'


def test_profile_food_preferences(catalog):
    p = c.profile()
    p['diet'] = 'jain'
    p['allergens'] = ['peanut']
    c.save_profile(p)
    for d in c.records('dishes'):
        if c.fits(d, p):
            assert d['veg_type'] == 'veg' and d['jain_friendly']
            assert 'peanut' not in [a.lower().removesuffix('s') for a in d['allergens']]


def test_api_catalog(catalog):
    with TestClient(app) as client:
        assert client.get('/api/profile').status_code == 200
        assert len(client.get('/api/restaurants/R001/menu').json()) == 25
        assert client.get('/api/restaurants/R001').json()['id'] == 'R001'
