"""Page objects: one class per page of ForkMart.

Import them from here::

    from framework.pages import CartPage, CataloguePage
"""

from .account_pages import AccountPage, LoginPage, RegisterPage
from .base_page import BasePage
from .cart_page import CartLine, CartPage
from .catalogue_page import CataloguePage
from .checkout_page import CheckoutPage
from .home_page import HomePage
from .order_page import OrderPage
from .product_page import ProductPage
from .support_pages import StoresPage, SupportPage

__all__ = [
    "AccountPage",
    "BasePage",
    "CartLine",
    "CartPage",
    "CataloguePage",
    "CheckoutPage",
    "HomePage",
    "LoginPage",
    "OrderPage",
    "ProductPage",
    "RegisterPage",
    "StoresPage",
    "SupportPage",
]
