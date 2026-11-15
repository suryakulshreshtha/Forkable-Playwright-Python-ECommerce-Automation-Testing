"""ForkMart HTML pages: what a shopper sees in the browser.

The pages are a deliberate mix of two styles you will meet on real shops:

* **Server-rendered** pages (home, product detail, sign in, register, account,
  order confirmation, support). The HTML arrives complete.
* **Client-rendered** pages (catalogue, cart, checkout). The HTML arrives as a
  shell and JavaScript fills it in from the REST API a moment later.

The second style is where naive tests become flaky, and where Playwright's
auto-waiting earns its keep (Module 09).
"""

from __future__ import annotations

import hashlib
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from . import bugs, domain
from .domain import DomainError
from .helpers import current_user, session_id, shop
from .state import CATEGORIES, SORT_OPTIONS, Order

web = Blueprint("web", __name__)

#: name, latitude, longitude of each click-and-collect point (FR-STORE-01)
PICKUP_POINTS: tuple[dict[str, object], ...] = (
    {"name": "ForkMart London", "lat": 51.5072, "lng": -0.1276},
    {"name": "ForkMart Berlin", "lat": 52.5200, "lng": 13.4050},
    {"name": "ForkMart New York", "lat": 40.7128, "lng": -74.0060},
    {"name": "ForkMart Bengaluru", "lat": 12.9716, "lng": 77.5946},
)

SUPPORT_TOPICS: tuple[str, ...] = ("Order problem", "Returns", "Product question", "Other")
ATTACHMENT_TYPES: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".pdf")
ATTACHMENT_MAX_BYTES = 1024 * 1024  # 1 MB (FR-SUP-02)


@web.app_context_processor
def template_globals() -> dict[str, object]:
    """Values every template can use without being passed them explicitly."""
    cart = shop().cart(session_id())
    # SEEDED DEFECT "cart-badge": count lines instead of units.
    badge = len(cart.lines) if bugs.is_on("cart-badge") else cart.item_count
    return {
        "user": current_user(),
        "cart_count": badge,
        "categories": CATEGORIES,
        "label_newsletter": not bugs.is_on("a11y-label"),
    }


def _safe_next(target: str | None, fallback: str) -> str:
    """Only follow ``?next=`` to a path on this site (prevents open redirects)."""
    if target:
        parts = urlsplit(target)
        if not parts.scheme and not parts.netloc and target.startswith("/"):
            return target
    return fallback


def _owned_order_or_404(order_id: str) -> Order:
    order = shop().orders.get(order_id)
    user = current_user()
    if order is None or not (
        (user is not None and order.user_id == user.id) or order.session_id == session_id()
    ):
        abort(404)
    return order


# --------------------------------------------------------------------------
# Shopping
# --------------------------------------------------------------------------


@web.get("/")
def home():
    featured = [product for product in shop().search() if product.featured]
    return render_template("home.html", featured=featured)


@web.get("/products")
def catalogue():
    return render_template("catalogue.html", sort_options=SORT_OPTIONS)


@web.get("/products/<slug>")
def product_detail(slug: str):
    product = shop().product_by_slug(slug)
    if product is None:
        abort(404)
    return render_template("product.html", product=product, max_qty=domain.MAX_QTY_PER_LINE)


@web.get("/cart")
def cart():
    return render_template("cart.html")


@web.get("/checkout")
def checkout():
    if not shop().cart(session_id()).lines:
        flash("Your cart is empty. Add something before checking out.")
        return redirect(url_for("web.cart"))
    return render_template(
        "checkout.html",
        countries=domain.COUNTRIES,
        shipping_methods=domain.SHIPPING_METHODS,
    )


@web.get("/payment/card-frame")
def card_frame():
    """The card form. The checkout page embeds this in an ``<iframe>``."""
    return render_template("card_frame.html")


@web.get("/payment/wallet")
def wallet_popup():
    """The ForkPay approval page. The checkout page opens this in a pop-up."""
    quote = shop().quote(
        shop().cart(session_id()),
        request.args.get("shipping_method") or "standard",
        request.args.get("country") or None,
    )
    return render_template("wallet.html", total=quote.total)


@web.get("/orders/<order_id>")
def order_detail(order_id: str):
    order = _owned_order_or_404(order_id)
    return render_template(
        "order.html",
        order=order,
        delivery_label=domain.SHIPPING_METHODS[order.quote.shipping_method][0],
        can_cancel=domain.can_cancel(order.status),
    )


@web.get("/orders/<order_id>/invoice")
def order_invoice(order_id: str):
    """Download a plain-text invoice (FR-ORDER-06)."""
    order = _owned_order_or_404(order_id)
    quote = order.quote
    lines = [
        "ForkMart invoice",
        "================",
        f"Order: {order.id}",
        f"Date: {order.created_at:%Y-%m-%d}",
        f"Billed to: {order.full_name} <{order.email}>",
        f"Deliver to: {order.address['line1']}, {order.address['city']}, "
        f"{order.address['postcode']}, {order.address['country_name']}",
        f"Paid with: {order.payment['label']}",
        "",
        "Items",
        "-----",
    ]
    for item in order.items:
        lines.append(
            f"{item['quantity']} x {item['name']} @ ${item['unit_price']} = ${item['line_total']}"
        )
    lines += [
        "",
        f"Subtotal: {domain.format_money(quote.subtotal)}",
        f"Discount: -{domain.format_money(quote.discount)}",
        f"Delivery: {domain.format_money(quote.shipping)}",
        f"Tax: {domain.format_money(quote.tax)}",
        f"Total: {domain.format_money(quote.total)}",
        "",
    ]
    return Response(
        "\n".join(lines),
        mimetype="text/plain",
        headers={"Content-Disposition": f'attachment; filename="invoice-{order.id}.txt"'},
    )


# --------------------------------------------------------------------------
# Accounts
# --------------------------------------------------------------------------


@web.route("/login", methods=["GET", "POST"])
def login():
    error = None
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "")
        try:
            user = shop().authenticate(email, request.form.get("password", ""))
        except DomainError as problem:
            error = problem.message
        else:
            session_id()
            session["user_id"] = user.id
            return redirect(_safe_next(request.args.get("next"), url_for("web.account")))
    status = 401 if error else 200
    return render_template("login.html", error=error, email=email), status


@web.route("/register", methods=["GET", "POST"])
def register():
    error = None
    form = {"name": "", "email": ""}
    if request.method == "POST":
        form = {"name": request.form.get("name", ""), "email": request.form.get("email", "")}
        password = request.form.get("password", "")
        try:
            if password != request.form.get("confirm_password", ""):
                raise DomainError("password_mismatch", "Passwords do not match.")
            user = shop().create_user(form["name"], form["email"], password)
        except DomainError as problem:
            error = problem.message
        else:
            session_id()
            session["user_id"] = user.id
            flash(f"Welcome to ForkMart, {user.name}!")
            return redirect(url_for("web.account"))
    status = 422 if error else 200
    return render_template("register.html", error=error, form=form), status


@web.post("/logout")
def logout():
    session.pop("user_id", None)
    flash("You have been signed out.")
    return redirect(url_for("web.home"))


@web.get("/account")
def account():
    user = current_user()
    if user is None:
        return redirect(url_for("web.login", next="/account"))  # FR-AUTH-06
    return render_template("account.html", orders=shop().orders_for_user(user.id))


# --------------------------------------------------------------------------
# Support and pickup points
# --------------------------------------------------------------------------


@web.route("/support", methods=["GET", "POST"])
def support():
    errors: dict[str, str] = {}
    ticket = None
    form = {"name": "", "email": "", "topic": "", "order_id": "", "message": ""}
    if request.method == "POST":
        form = {key: request.form.get(key, "").strip() for key in form}
        if len(form["name"]) < 2:
            errors["name"] = "Enter your name."
        if not domain.is_valid_email(form["email"]):
            errors["email"] = "Enter a valid email address."
        if form["topic"] not in SUPPORT_TOPICS:
            errors["topic"] = "Choose a topic."
        if len(form["message"]) < 10:
            errors["message"] = "Tell us a little more (at least 10 characters)."

        attachment = None
        upload = request.files.get("attachment")
        if upload and upload.filename:
            data = upload.read()
            if not upload.filename.lower().endswith(ATTACHMENT_TYPES):
                errors["attachment"] = "Attach a PNG, JPG or PDF file."
            elif len(data) > ATTACHMENT_MAX_BYTES:
                errors["attachment"] = "The attachment must be 1 MB or smaller."
            else:
                attachment = {"name": upload.filename, "size": len(data)}

        if not errors:
            ticket = {
                "id": f"SUP-{len(shop().support_tickets) + 1:04d}",
                "attachment": attachment,
                **form,
            }
            shop().support_tickets.append(ticket)
    status = 422 if errors else 200
    return render_template(
        "support.html", errors=errors, form=form, ticket=ticket, topics=SUPPORT_TOPICS
    ), status


@web.get("/stores")
def stores():
    return render_template("stores.html", pickup_points=PICKUP_POINTS)


# --------------------------------------------------------------------------
# Product images
# --------------------------------------------------------------------------


@web.get("/img/<slug>.svg")
def product_image(slug: str):
    """Draw a simple placeholder picture, so the repository needs no image files."""
    product = shop().product_by_slug(slug)
    if product is None:
        abort(404)
    hue = int(hashlib.sha256(slug.encode()).hexdigest()[:4], 16) % 360
    initials = "".join(word[0] for word in product.name.split()[:2]).upper()
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200" role="img">'
        f'<rect width="320" height="200" fill="hsl({hue} 55% 88%)"/>'
        f'<circle cx="160" cy="100" r="62" fill="hsl({hue} 55% 42%)"/>'
        '<text x="160" y="118" font-family="Arial, sans-serif" font-size="52" '
        f'font-weight="700" text-anchor="middle" fill="#ffffff">{initials}</text>'
        "</svg>"
    )
    return Response(svg, mimetype="image/svg+xml", headers={"Cache-Control": "max-age=3600"})
