"""In-memory data for ForkMart: catalogue, shoppers, carts, orders.

A real shop would use a database. ForkMart keeps everything in Python
dictionaries on purpose:

* there is nothing to install or migrate, so the store starts in milliseconds;
* every test worker can own a private copy of the whole shop (see the
  ``live_store`` fixture in the root ``conftest.py``), which removes an entire
  class of "tests interfering with each other" problems;
* ``Shop.reset()`` returns the world to a known state in one call.

All mutation goes through methods of :class:`Shop`, guarded by one lock, so
the threaded development server cannot corrupt a cart half-way through an
update.
"""

from __future__ import annotations

import secrets
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal

from werkzeug.security import check_password_hash, generate_password_hash

from . import bugs, domain
from .domain import DomainError, OrderStatus, Quote

# --------------------------------------------------------------------------
# Records
# --------------------------------------------------------------------------


@dataclass
class Product:
    id: int
    slug: str
    name: str
    category: str
    price: Decimal
    rating: float
    review_count: int
    stock: int
    description: str
    featured: bool = False

    @property
    def in_stock(self) -> bool:
        return self.stock > 0

    @property
    def stock_label(self) -> str:
        """The availability message shown on product pages (FR-CAT-06)."""
        if self.stock <= 0:
            return "Out of stock"
        if self.stock <= 5:
            return f"Only {self.stock} left"
        return "In stock"

    def as_json(self) -> dict[str, object]:
        return {
            "id": self.id,
            "slug": self.slug,
            "name": self.name,
            "category": self.category,
            "price": f"{self.price:.2f}",
            "rating": self.rating,
            "review_count": self.review_count,
            "stock": self.stock,
            "in_stock": self.in_stock,
            "stock_label": self.stock_label,
            "description": self.description,
            "featured": self.featured,
            "url": f"/products/{self.slug}",
            "image": f"/img/{self.slug}.svg",
        }


@dataclass
class User:
    id: int
    name: str
    email: str
    password_hash: str

    def as_json(self) -> dict[str, object]:
        # The password hash never leaves the server.
        return {"id": self.id, "name": self.name, "email": self.email}


@dataclass
class Cart:
    #: product id -> quantity. Insertion order is display order.
    lines: dict[int, int] = field(default_factory=dict)
    promo_code: str | None = None

    @property
    def item_count(self) -> int:
        return sum(self.lines.values())


@dataclass
class Order:
    id: str
    user_id: int | None
    session_id: str
    email: str
    full_name: str
    address: dict[str, str]
    items: list[dict[str, object]]
    quote: Quote
    payment: dict[str, str]
    status: OrderStatus
    created_at: datetime

    def as_json(self) -> dict[str, object]:
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "address": self.address,
            "items": self.items,
            "totals": self.quote.as_json(),
            "payment": self.payment,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "can_cancel": domain.can_cancel(self.status),
        }


# --------------------------------------------------------------------------
# Seed data
# --------------------------------------------------------------------------

CATEGORIES: tuple[str, ...] = ("Electronics", "Home & Kitchen", "Apparel", "Books & Stationery")

#: Plenty of stock, so ordinary tests can buy freely without running a product dry.
PLENTY = 250

# (id, slug, name, category, price, rating, reviews, stock, featured, description)
_SEED_PRODUCTS: tuple[tuple, ...] = (
    (
        1,
        "aurora-wireless-headphones",
        "Aurora Wireless Headphones",
        "Electronics",
        "129.00",
        4.6,
        214,
        PLENTY,
        True,
        "Over-ear wireless headphones with 30 hours of battery life and a foldable frame.",
    ),
    (
        2,
        "pulse-fitness-tracker",
        "Pulse Fitness Tracker",
        "Electronics",
        "79.50",
        4.2,
        131,
        PLENTY,
        False,
        "Slim activity band that tracks steps, sleep and heart rate. Water resistant to 50 m.",
    ),
    (
        3,
        "nimbus-bluetooth-speaker",
        "Nimbus Bluetooth Speaker",
        "Electronics",
        "49.99",
        4.4,
        96,
        PLENTY,
        True,
        "Pocket-sized speaker with surprisingly deep bass and a 12-hour battery.",
    ),
    (
        4,
        "volt-usb-c-charger-65w",
        "Volt USB-C Charger 65W",
        "Electronics",
        "34.00",
        4.7,
        302,
        PLENTY,
        False,
        "Compact three-port charger that powers a laptop, tablet and phone together.",
    ),
    (
        5,
        "lumen-4k-webcam",
        "Lumen 4K Webcam",
        "Electronics",
        "99.00",
        3.9,
        58,
        0,
        False,
        "Ultra-sharp webcam with auto-focus and a privacy shutter.",
    ),
    (
        6,
        "ember-ceramic-mug",
        "Ember Ceramic Mug",
        "Home & Kitchen",
        "14.50",
        4.8,
        412,
        PLENTY,
        True,
        "Hand-glazed stoneware mug that keeps a generous 350 ml of coffee warm.",
    ),
    (
        7,
        "drift-pour-over-coffee-set",
        "Drift Pour-Over Coffee Set",
        "Home & Kitchen",
        "59.00",
        4.5,
        77,
        PLENTY,
        False,
        "Glass carafe, ceramic dripper and 40 paper filters for slow, clean coffee.",
    ),
    (
        8,
        "haven-linen-throw-blanket",
        "Haven Linen Throw Blanket",
        "Home & Kitchen",
        "68.00",
        4.3,
        45,
        3,
        False,
        "Stone-washed linen throw, woven in small batches. Softer with every wash.",
    ),
    (
        9,
        "sprout-herb-planter-trio",
        "Sprout Herb Planter Trio",
        "Home & Kitchen",
        "27.25",
        4.1,
        63,
        PLENTY,
        False,
        "Three self-watering windowsill planters for basil, mint and parsley.",
    ),
    (
        10,
        "trailhead-rain-jacket",
        "Trailhead Rain Jacket",
        "Apparel",
        "149.00",
        4.4,
        88,
        PLENTY,
        True,
        "Fully taped, breathable shell that packs into its own pocket.",
    ),
    (
        11,
        "everyday-cotton-tee",
        "Everyday Cotton Tee",
        "Apparel",
        "19.99",
        4.0,
        520,
        PLENTY,
        False,
        "Heavyweight organic cotton T-shirt with a classic relaxed fit.",
    ),
    (
        12,
        "summit-merino-beanie",
        "Summit Merino Beanie",
        "Apparel",
        "24.00",
        4.6,
        140,
        PLENTY,
        False,
        "Fine-gauge merino wool beanie: warm, light and never itchy.",
    ),
    (
        13,
        "waypoint-dot-grid-notebook",
        "Waypoint Dot-Grid Notebook",
        "Books & Stationery",
        "12.00",
        4.7,
        198,
        PLENTY,
        False,
        "A5 lay-flat notebook with 160 numbered dot-grid pages.",
    ),
    (
        14,
        "the-testing-mindset-paperback",
        "The Testing Mindset (Paperback)",
        "Books & Stationery",
        "32.00",
        4.9,
        67,
        PLENTY,
        False,
        "A practical guide to thinking like a tester, from first bug to release day.",
    ),
)

_SEED_REVIEWS: dict[int, list[dict[str, object]]] = {
    1: [
        {"author": "Priya", "rating": 5, "text": "Comfortable for a full working day."},
        {"author": "Marcus", "rating": 4, "text": "Great sound, the case is a little bulky."},
    ],
    6: [
        {"author": "Elena", "rating": 5, "text": "My favourite mug. Bought a second one."},
        {"author": "Tom", "rating": 5, "text": "Lovely glaze and a good weight."},
        {"author": "Aiko", "rating": 4, "text": "Slightly smaller than I expected."},
    ],
    14: [
        {"author": "Sam", "rating": 5, "text": "Changed how I write test cases."},
    ],
}

DEMO_USER = {"name": "Demo Shopper", "email": "demo@forkmart.test", "password": "Demo1234!"}

#: sort code -> label shown in the "Sort by" list (FR-CAT-04)
SORT_OPTIONS: dict[str, str] = {
    "featured": "Featured",
    "price-asc": "Price: low to high",
    "price-desc": "Price: high to low",
    "name": "Name: A to Z",
    "rating": "Top rated",
}

FIRST_ORDER_NUMBER = 100001


# --------------------------------------------------------------------------
# The shop
# --------------------------------------------------------------------------


class Shop:
    """All of ForkMart's data, plus the operations that change it."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.reset()

    # -- lifecycle --------------------------------------------------------

    def reset(self) -> None:
        """Return the whole shop to its freshly opened state."""
        with self._lock:
            self.products: dict[int, Product] = {
                row[0]: Product(
                    id=row[0],
                    slug=row[1],
                    name=row[2],
                    category=row[3],
                    price=Decimal(row[4]),
                    rating=row[5],
                    review_count=row[6],
                    stock=row[7],
                    featured=row[8],
                    description=row[9],
                )
                for row in _SEED_PRODUCTS
            }
            self.reviews = {pid: list(items) for pid, items in _SEED_REVIEWS.items()}
            self.users: dict[int, User] = {}
            self.carts: dict[str, Cart] = {}
            self.orders: dict[str, Order] = {}
            self.payment_tokens: dict[str, dict[str, str]] = {}
            self.newsletter: set[str] = set()
            self.support_tickets: list[dict[str, object]] = []
            self._next_user_id = 1
            self._next_order_number = FIRST_ORDER_NUMBER
            #: Changes on every reset, so cookies issued before a reset stop
            #: matching and cannot be mistaken for a newly created shopper.
            self.epoch = secrets.token_hex(4)
            self.create_user(**DEMO_USER)

    # -- catalogue --------------------------------------------------------

    def product(self, product_id: int) -> Product:
        try:
            return self.products[int(product_id)]
        except (KeyError, ValueError, TypeError):
            raise DomainError("product_not_found", "Product not found.") from None

    def product_by_slug(self, slug: str) -> Product | None:
        return next((p for p in self.products.values() if p.slug == slug), None)

    def search(
        self,
        q: str = "",
        category: str = "",
        sort: str = "featured",
        in_stock_only: bool = False,
    ) -> list[Product]:
        """Filter and sort the catalogue (FR-CAT-02 to FR-CAT-04)."""
        if sort not in SORT_OPTIONS:
            raise DomainError("invalid_sort", "Unknown sort option.")

        def fold(text: str) -> str:
            # SEEDED DEFECT "search-case": the search stops ignoring case.
            return text if bugs.is_on("search-case") else text.lower()

        needle = fold(q.strip())
        results = [
            p
            for p in self.products.values()
            if (not needle or needle in fold(p.name) or needle in fold(p.description))
            and (not category or p.category == category)
            and (not in_stock_only or p.in_stock)
        ]
        sorters = {
            "featured": lambda p: (not p.featured, p.id),
            "price-asc": lambda p: (p.price, p.id),
            "price-desc": lambda p: (-p.price, p.id),
            "name": lambda p: p.name.lower(),
            "rating": lambda p: (-p.rating, p.id),
        }
        if sort == "price-desc" and bugs.is_on("sort-price-desc"):
            sort = "price-asc"  # SEEDED DEFECT: descending returns ascending.
        return sorted(results, key=sorters[sort])

    def recommendations(self, limit: int = 3) -> list[Product]:
        """The highest-rated products that can actually be bought."""
        buyable = [p for p in self.products.values() if p.in_stock]
        return sorted(buyable, key=lambda p: (-p.rating, p.id))[:limit]

    def set_stock(self, product_id: int, stock: int) -> Product:
        with self._lock:
            product = self.product(product_id)
            product.stock = max(0, int(stock))
            return product

    # -- shoppers ---------------------------------------------------------

    def create_user(self, name: str, email: str, password: str) -> User:
        name, email = (name or "").strip(), (email or "").strip().lower()
        if len(name) < 2:
            raise DomainError("invalid_name", "Enter your name.")
        if not domain.is_valid_email(email):
            raise DomainError("invalid_email", "Enter a valid email address.")
        problems = domain.password_problems(password)
        if problems:
            raise DomainError("weak_password", " ".join(problems))
        with self._lock:
            if any(u.email == email for u in self.users.values()):
                raise DomainError("email_taken", "An account with this email already exists.")
            user = User(self._next_user_id, name, email, generate_password_hash(password))
            self.users[user.id] = user
            self._next_user_id += 1
            return user

    def authenticate(self, email: str, password: str) -> User:
        """Return the user, or raise one deliberately vague error.

        The same message is used for "no such account" and "wrong password" so
        that the login form cannot be used to discover who has an account.
        """
        email = (email or "").strip().lower()
        user = next((u for u in self.users.values() if u.email == email), None)
        if user is None or not check_password_hash(user.password_hash, password or ""):
            raise DomainError("invalid_credentials", "Invalid email or password.")
        return user

    # -- carts ------------------------------------------------------------

    def cart(self, session_id: str) -> Cart:
        with self._lock:
            return self.carts.setdefault(session_id, Cart())

    def add_to_cart(self, session_id: str, product_id: int, quantity: int) -> Cart:
        with self._lock:
            cart, product = self.cart(session_id), self.product(product_id)
            domain.validate_quantity(quantity, product.stock)
            domain.validate_quantity(cart.lines.get(product.id, 0) + quantity, product.stock)
            cart.lines[product.id] = cart.lines.get(product.id, 0) + quantity
            return cart

    def set_quantity(self, session_id: str, product_id: int, quantity: int) -> Cart:
        with self._lock:
            cart, product = self.cart(session_id), self.product(product_id)
            if product.id not in cart.lines:
                raise DomainError("not_in_cart", "That item is not in your cart.")
            if quantity == 0:
                del cart.lines[product.id]
                return cart
            domain.validate_quantity(quantity, product.stock)
            cart.lines[product.id] = quantity
            return cart

    def remove_from_cart(self, session_id: str, product_id: int) -> Cart:
        with self._lock:
            cart = self.cart(session_id)
            cart.lines.pop(int(product_id), None)
            return cart

    def clear_cart(self, session_id: str) -> Cart:
        with self._lock:
            self.carts[session_id] = Cart()
            return self.carts[session_id]

    def apply_promo(self, session_id: str, raw_code: str) -> Cart:
        with self._lock:
            cart = self.cart(session_id)
            promo = domain.find_promo(raw_code)
            subtotal = self.quote(cart).subtotal
            # SEEDED DEFECT "promo-min-spend" lets the code through regardless.
            if subtotal < promo.min_subtotal and not bugs.is_on("promo-min-spend"):
                raise DomainError(
                    "promo_min_subtotal",
                    f"{promo.code} needs a subtotal of "
                    f"{domain.format_money(promo.min_subtotal)} or more.",
                )
            cart.promo_code = promo.code
            return cart

    def remove_promo(self, session_id: str) -> Cart:
        with self._lock:
            cart = self.cart(session_id)
            cart.promo_code = None
            return cart

    def quote(
        self, cart: Cart, shipping_method: str = "standard", country: str | None = None
    ) -> Quote:
        lines = [(self.products[pid].price, qty) for pid, qty in cart.lines.items()]
        return domain.price_cart(lines, cart.promo_code, shipping_method, country)

    def cart_lines(self, cart: Cart) -> list[dict[str, object]]:
        """Cart lines joined with product data, ready for a template or JSON."""
        lines = []
        for product_id, quantity in cart.lines.items():
            product = self.products[product_id]
            lines.append(
                {
                    "product_id": product.id,
                    "slug": product.slug,
                    "name": product.name,
                    "unit_price": f"{product.price:.2f}",
                    "quantity": quantity,
                    "line_total": f"{domain.money(product.price * quantity):.2f}",
                    "stock": product.stock,
                    "url": f"/products/{product.slug}",
                    "image": f"/img/{product.slug}.svg",
                }
            )
        return lines

    # -- payments ---------------------------------------------------------

    def issue_payment_token(self, session_id: str, method: str, label: str) -> str:
        """Record an authorised payment and hand back an opaque single-use token."""
        token = "tok_" + secrets.token_hex(12)
        with self._lock:
            self.payment_tokens[token] = {
                "session_id": session_id,
                "method": method,
                "label": label,
            }
        return token

    # -- orders -----------------------------------------------------------

    def place_order(
        self,
        session_id: str,
        user_id: int | None,
        form: dict[str, str],
        payment_token: str,
    ) -> Order:
        """Turn the session's cart into an order (FR-ORDER-01 to FR-ORDER-03).

        Everything is checked again here, on the server, even though the page
        already checked it. Client-side validation is a convenience for the
        shopper; server-side validation is the actual rule.
        """
        with self._lock:
            cart = self.cart(session_id)
            if not cart.lines:
                raise DomainError("empty_cart", "Your cart is empty.")

            errors = domain.validate_checkout(form)
            if errors:
                error = DomainError("invalid_checkout", "Please correct the highlighted fields.")
                error.fields = errors  # type: ignore[attr-defined]
                raise error

            payment = self.payment_tokens.get(payment_token or "")
            if payment is None or payment["session_id"] != session_id:
                raise DomainError("payment_required", "Authorise a payment method to continue.")

            # Stock may have changed since the item was added to the cart.
            for product_id, quantity in cart.lines.items():
                domain.validate_quantity(quantity, self.products[product_id].stock)

            quote = self.quote(cart, form["shipping_method"], form["country"])
            order = Order(
                id=f"FM-{self._next_order_number}",
                user_id=user_id,
                session_id=session_id,
                email=form["email"].strip().lower(),
                full_name=form["full_name"].strip(),
                address={
                    "line1": form["address_line1"].strip(),
                    "city": form["city"].strip(),
                    "postcode": form["postcode"].strip().upper(),
                    "country": form["country"],
                    "country_name": domain.COUNTRIES[form["country"]],
                },
                items=self.cart_lines(cart),
                quote=quote,
                payment={"method": payment["method"], "label": payment["label"]},
                status=OrderStatus.CONFIRMED,
                created_at=datetime.now(UTC),
            )
            # Commit: take stock, burn the token, empty the cart.
            for product_id, quantity in cart.lines.items():
                self.products[product_id].stock -= quantity
            del self.payment_tokens[payment_token]
            self._next_order_number += 1
            self.orders[order.id] = order
            self.carts[session_id] = Cart()
            return order

    def orders_for_user(self, user_id: int) -> list[Order]:
        mine = [o for o in self.orders.values() if o.user_id == user_id]
        return sorted(mine, key=lambda o: o.id, reverse=True)

    def transition_order(self, order_id: str, event: str) -> Order:
        with self._lock:
            order = self.orders.get(order_id)
            if order is None:
                raise DomainError("order_not_found", "Order not found.")
            order.status = domain.next_order_status(order.status, event)
            if order.status is OrderStatus.CANCELLED:
                # FR-ORDER-05: cancelling puts the goods back on the shelf.
                for item in order.items:
                    self.products[int(item["product_id"])].stock += int(item["quantity"])
            return order
