"""Commerce operations shared by the web application and MCP adapter."""
from . import commerce as c


def search_restaurants(city: str | None = None, cuisine: str | None = None, vegetarian: bool = False,
                       max_price: float | None = None, min_rating: float = 0,
                       max_eta: int | None = None, open_only: bool = True) -> dict:
    return {'restaurants': c.search(city, cuisine, vegetarian, max_price, min_rating, max_eta, open_only)}


def get_menu(restaurant_id: str) -> dict:
    return {'dishes': c.menu(restaurant_id)}


def add_to_cart(dish_id: str, quantity: int = 1) -> dict:
    return c.set_quantity(dish_id, quantity, add=True)


def view_cart() -> dict:
    return c.cart()


def preview_order() -> dict:
    return c.preview()


def place_order(confirmation_id: str, confirm_large: bool = False) -> dict:
    return c.place(confirmation_id, confirm_large)


def track_order(order_id: str) -> dict:
    return c.order(order_id)


def cancel_order(order_id: str) -> dict:
    return c.cancel(order_id)


TOOLS = {f.__name__: f for f in (search_restaurants, get_menu, add_to_cart, view_cart,
         preview_order, place_order, track_order, cancel_order)}
