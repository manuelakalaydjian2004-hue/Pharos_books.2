"""Pharos Books - E-Commerce Order Processing System (customer-facing routes).

Introduction to Database Systems, Fall 2026 - Alexandria National University.
Stack: Flask + PyMySQL + MySQL/MariaDB.
"""
from datetime import date, datetime
from flask import Flask, session, render_template, request, redirect, url_for, flash, g

import db as database
from db import query, execute
from auth import (current_user, login_required, admin_required, hash_password,
                  verify_password, login_user, logout_user)
from admin import admin_bp


def create_app():
    app = Flask(__name__)
    app.secret_key = "pharos-books-demo-secret-key-change-me"
    app.permanent_session_lifetime = __import__("datetime").timedelta(days=7)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024   # uploads ≤ 5 MB + form fields

    # one connection per request, closed afterwards
    app.teardown_appcontext(database.close_db)
    app.register_blueprint(admin_bp)

    # ---- template helpers ------------------------------------------------
    @app.template_filter("egp")
    def egp(value):
        try:
            return f"{float(value):,.2f}"
        except (TypeError, ValueError):
            return "0.00"

    @app.template_filter("dmy")
    def dmy(value):
        if value is None:
            return "-"
        if isinstance(value, str):
            value = datetime.fromisoformat(value)
        return value.strftime("%d %b %Y")

    @app.template_filter("dmy_hm")
    def dmy_hm(value):
        if value is None:
            return "-"
        if isinstance(value, str):
            value = datetime.fromisoformat(value)
        return value.strftime("%d %b %Y, %H:%M")

    @app.context_processor
    def inject_globals():
        cats = query("SELECT category_id, name FROM categories ORDER BY name")
        return dict(current_user=current_user(), categories=cats,
                    cart_count=cart_count())

    def cart_count():
        user = current_user()
        if not user:
            return 0
        row = query(
            "SELECT COALESCE(SUM(qty), 0) AS n FROM cart_items WHERE user_id = %s",
            (user["user_id"],), one=True)
        return int(row["n"])

    # =====================================================================
    # C2 - Home, browse and search
    # =====================================================================
    @app.route("/")
    def home():
        featured = query(
            """SELECT p.product_id, p.title, p.author, p.price, p.stock_qty,
                      p.category_id, p.image_path, c.name AS category
               FROM products p JOIN categories c ON c.category_id = p.category_id
               WHERE p.is_active = 1
               ORDER BY p.created_at DESC, p.product_id DESC
               LIMIT 8""")
        stats = query(
            """SELECT (SELECT COUNT(*) FROM products WHERE is_active = 1) AS n_products,
                      (SELECT COUNT(*) FROM categories) AS n_categories""", one=True)
        return render_template("home.html", featured=featured, stats=stats)

    @app.route("/products")
    def products():
        q = request.args.get("q", "").strip()
        cat = request.args.get("category", "")
        where = ["p.is_active = 1"]
        args = []
        if q:
            where.append("(p.title LIKE %s OR p.author LIKE %s OR p.isbn LIKE %s)")
            like = f"%{q}%"
            args += [like, like, like]
        if cat:
            where.append("p.category_id = %s")
            args.append(cat)
        rows = query(
            f"""SELECT p.product_id, p.title, p.author, p.price, p.stock_qty,
                       p.category_id, p.image_path, c.name AS category
                FROM products p JOIN categories c ON c.category_id = p.category_id
                WHERE {' AND '.join(where)}
                ORDER BY p.title""",
            tuple(args))
        counts = query(
            "SELECT category_id, COUNT(*) AS n FROM products "
            "WHERE is_active = 1 GROUP BY category_id")
        n_by_cat = {r["category_id"]: r["n"] for r in counts}
        return render_template("products.html", products=rows, q=q, cat=cat,
                               n_by_cat=n_by_cat)

    @app.route("/product/<int:pid>")
    def product_detail(pid):
        p = query(
            """SELECT p.*, c.name AS category, s.name AS supplier
               FROM products p
               JOIN categories c ON c.category_id = p.category_id
               JOIN suppliers  s ON s.supplier_id = p.supplier_id
               WHERE p.product_id = %s AND p.is_active = 1""", (pid,), one=True)
        if not p:
            flash("Product not found.", "error")
            return redirect(url_for("products"))
        return render_template("product_detail.html", p=p)

    # =====================================================================
    # C1 - Account: register, login, logout, profile, addresses
    # =====================================================================
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            phone = request.form.get("phone", "").strip() or None
            pw1 = request.form.get("password", "")
            pw2 = request.form.get("password2", "")
            errors = []
            if len(name) < 2:
                errors.append("Please enter your full name.")
            if "@" not in email or "." not in email:
                errors.append("Please enter a valid email address.")
            if len(pw1) < 6:
                errors.append("Password must be at least 6 characters.")
            if pw1 != pw2:
                errors.append("The two passwords do not match.")
            if not errors and query(
                    "SELECT user_id FROM users WHERE email = %s", (email,), one=True):
                errors.append("This email is already registered.")
            if errors:
                for e in errors:
                    flash(e, "error")
                return render_template("register.html", form=request.form)
            _n, new_id = execute(
                """INSERT INTO users (full_name, email, password_hash, phone, role)
                   VALUES (%s, %s, %s, %s, 'customer')""",
                (name, email, hash_password(pw1), phone))
            login_user(new_id)
            flash(f"Welcome to Pharos Books, {name.split()[0]}!", "success")
            return redirect(url_for("home"))
        return render_template("register.html", form={})

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = query(
                "SELECT * FROM users WHERE email = %s AND is_active = 1",
                (email,), one=True)
            if not user or not verify_password(user["password_hash"], password):
                flash("Wrong email or password.", "error")
                return render_template("login.html", form=request.form)
            login_user(user["user_id"])
            flash(f"Welcome back, {user['full_name'].split()[0]}!", "success")
            nxt = request.args.get("next") or request.form.get("next")
            if nxt and nxt.startswith("/"):
                return redirect(nxt)
            return redirect(url_for("admin.dashboard") if user["role"] == "admin"
                            else url_for("home"))
        return render_template("login.html", form={})

    @app.route("/logout", methods=["POST"])
    def logout():
        logout_user()
        flash("You have been logged out.", "success")
        return redirect(url_for("home"))

    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        user = current_user()
        if request.method == "POST":
            action = request.form.get("action", "")
            if action == "update_info":
                name = request.form.get("full_name", "").strip()
                phone = request.form.get("phone", "").strip() or None
                if len(name) < 2:
                    flash("Please enter your full name.", "error")
                else:
                    execute("UPDATE users SET full_name = %s, phone = %s "
                            "WHERE user_id = %s", (name, phone, user["user_id"]))
                    flash("Your information has been updated.", "success")
            elif action == "change_password":
                old = request.form.get("current_password", "")
                new = request.form.get("new_password", "")
                new2 = request.form.get("new_password2", "")
                row = query("SELECT password_hash FROM users WHERE user_id = %s",
                            (user["user_id"],), one=True)
                if not verify_password(row["password_hash"], old):
                    flash("Your current password is not correct.", "error")
                elif len(new) < 6:
                    flash("New password must be at least 6 characters.", "error")
                elif new != new2:
                    flash("The two new passwords do not match.", "error")
                else:
                    execute("UPDATE users SET password_hash = %s WHERE user_id = %s",
                            (hash_password(new), user["user_id"]))
                    flash("Password changed.", "success")
            elif action == "add_address":
                street = request.form.get("street", "").strip()
                city = request.form.get("city", "").strip()
                gov = request.form.get("governorate", "").strip()
                label = request.form.get("label", "Home").strip() or "Home"
                if len(street) < 4 or len(city) < 2 or len(gov) < 2:
                    flash("Please fill in street, city and governorate.", "error")
                else:
                    execute(
                        """INSERT INTO addresses (user_id, label, street, city,
                                                  governorate, is_default)
                           VALUES (%s, %s, %s, %s, %s, 0)""",
                        (user["user_id"], label, street, city, gov))
                    flash("Address added.", "success")
            elif action == "delete_address":
                addr_id = request.form.get("address_id", "")
                # orders reference addresses with RESTRICT, so an address that
                # was used in an order cannot be deleted - the DB keeps history
                try:
                    n, _ = execute(
                        "DELETE FROM addresses WHERE address_id = %s AND user_id = %s",
                        (addr_id, user["user_id"]))
                    flash("Address deleted." if n else "Address not found.",
                          "success" if n else "error")
                except Exception:
                    flash("This address is used by past orders and cannot be deleted.",
                          "error")
            return redirect(url_for("profile"))
        addresses = query(
            "SELECT * FROM addresses WHERE user_id = %s ORDER BY is_default DESC, address_id",
            (user["user_id"],))
        return render_template("profile.html", user=user, addresses=addresses)

    # =====================================================================
    # C3 - Cart
    # =====================================================================
    def get_cart_items(user_id):
        return query(
            """SELECT ci.cart_item_id, ci.qty, p.product_id, p.title, p.author,
                      p.price, p.stock_qty
               FROM cart_items ci
               JOIN products p ON p.product_id = ci.product_id
               WHERE ci.user_id = %s
               ORDER BY ci.added_at, ci.cart_item_id""", (user_id,))

    @app.route("/cart")
    @login_required
    def cart():
        items = get_cart_items(current_user()["user_id"])
        subtotal = sum(i["qty"] * float(i["price"]) for i in items)
        return render_template("cart.html", items=items, subtotal=subtotal)

    @app.route("/cart/add/<int:pid>", methods=["POST"])
    @login_required
    def cart_add(pid):
        user = current_user()
        if user["role"] == "admin":
            flash("Admins run the store and do not shop - use a customer account.", "error")
            return redirect(url_for("product_detail", pid=pid))
        p = query("SELECT title, stock_qty FROM products "
                  "WHERE product_id = %s AND is_active = 1", (pid,), one=True)
        if not p:
            flash("Product not found.", "error")
            return redirect(url_for("products"))
        try:
            qty = max(1, min(99, int(request.form.get("qty", "1"))))
        except ValueError:
            qty = 1
        if p["stock_qty"] < 1:
            flash(f"'{p['title']}' is out of stock right now.", "error")
            return redirect(url_for("product_detail", pid=pid))
        qty = min(qty, p["stock_qty"])
        existing = query(
            "SELECT cart_item_id, qty FROM cart_items WHERE user_id = %s AND product_id = %s",
            (user["user_id"], pid), one=True)
        if existing:
            new_qty = min(existing["qty"] + qty, p["stock_qty"])
            execute("UPDATE cart_items SET qty = %s WHERE cart_item_id = %s",
                    (new_qty, existing["cart_item_id"]))
        else:
            execute("INSERT INTO cart_items (user_id, product_id, qty) VALUES (%s, %s, %s)",
                    (user["user_id"], pid, qty))
        flash(f"Added '{p['title']}' to your cart.", "success")
        return redirect(url_for("cart"))

    @app.route("/cart/update/<int:item_id>", methods=["POST"])
    @login_required
    def cart_update(item_id):
        user = current_user()
        try:
            qty = int(request.form.get("qty", "1"))
        except ValueError:
            qty = 1
        if qty <= 0:
            execute("DELETE FROM cart_items WHERE cart_item_id = %s AND user_id = %s",
                    (item_id, user["user_id"]))
            flash("Item removed from cart.", "success")
            return redirect(url_for("cart"))
        p = query(
            """SELECT p.stock_qty FROM cart_items ci
               JOIN products p ON p.product_id = ci.product_id
               WHERE ci.cart_item_id = %s AND ci.user_id = %s""",
            (item_id, user["user_id"]), one=True)
        if not p:
            flash("Cart item not found.", "error")
            return redirect(url_for("cart"))
        execute("UPDATE cart_items SET qty = %s WHERE cart_item_id = %s AND user_id = %s",
                (min(qty, p["stock_qty"]), item_id, user["user_id"]))
        return redirect(url_for("cart"))

    @app.route("/cart/remove/<int:item_id>", methods=["POST"])
    @login_required
    def cart_remove(item_id):
        execute("DELETE FROM cart_items WHERE cart_item_id = %s AND user_id = %s",
                (item_id, current_user()["user_id"]))
        flash("Item removed from cart.", "success")
        return redirect(url_for("cart"))

    # =====================================================================
    # C4 - Checkout (D3 - one transaction: all or nothing)
    # =====================================================================
    @app.route("/checkout", methods=["GET", "POST"])
    @login_required
    def checkout():
        user = current_user()
        if user["role"] == "admin":
            flash("Admins run the store and do not shop.", "error")
            return redirect(url_for("home"))

        addresses = query(
            "SELECT * FROM addresses WHERE user_id = %s ORDER BY is_default DESC, address_id",
            (user["user_id"],))

        if request.method == "GET":
            items = get_cart_items(user["user_id"])
            if not items:
                flash("Your cart is empty.", "error")
                return redirect(url_for("products"))
            if not addresses:
                flash("Add a shipping address before checking out.", "error")
                return redirect(url_for("profile"))
            subtotal = sum(i["qty"] * float(i["price"]) for i in items)
            return render_template("checkout.html", items=items, subtotal=subtotal,
                                   addresses=addresses, promo_code="",
                                   method="card", discount=None, total=subtotal)

        # ---- POST: run the checkout as ONE transaction -------------------
        addr = query("SELECT * FROM addresses WHERE address_id = %s AND user_id = %s",
                     (request.form.get("address_id"), user["user_id"]), one=True)
        if not addr:
            flash("Please choose a valid shipping address.", "error")
            return redirect(url_for("checkout"))
        method = request.form.get("method", "card")
        if method not in ("card", "cash_on_delivery"):
            method = "card"
        promo_code = request.form.get("promo_code", "").strip().upper()

        conn = database.get_db()
        try:
            cur = conn.cursor()
            cur.execute("START TRANSACTION")

            # lock the cart rows + the product rows we are about to buy
            cur.execute(
                """SELECT ci.qty, p.product_id, p.title, p.price, p.stock_qty
                   FROM cart_items ci JOIN products p ON p.product_id = ci.product_id
                   WHERE ci.user_id = %s
                   FOR UPDATE""",
                (user["user_id"],))
            items = cur.fetchall()
            if not items:
                raise ValueError("Your cart is empty.")

            # validate stock for every line (row locks are already held)
            for it in items:
                if it["stock_qty"] < it["qty"]:
                    raise ValueError(
                        f"Not enough stock for '{it['title']}' "
                        f"({it['stock_qty']} left).")

            subtotal = sum(i["qty"] * float(i["price"]) for i in items)

            # optional promo code
            promo_id = None
            discount = 0.0
            if promo_code:
                cur.execute("SELECT * FROM promo_codes WHERE code = %s", (promo_code,))
                promo = cur.fetchone()
                if not promo:
                    raise ValueError(f"Promo code '{promo_code}' does not exist.")
                if not promo["is_active"]:
                    raise ValueError(f"Promo code '{promo_code}' is not active.")
                today = date.today()
                if not (promo["valid_from"] <= today <= promo["valid_to"]):
                    raise ValueError(f"Promo code '{promo_code}' is outside its "
                                     "validity dates.")
                if promo["usage_limit"] is not None and \
                        promo["times_used"] >= promo["usage_limit"]:
                    raise ValueError(f"Promo code '{promo_code}' has reached its "
                                     "usage limit.")
                if subtotal < float(promo["min_order_total"]):
                    raise ValueError(f"'{promo_code}' needs a minimum order of "
                                     f"EGP {float(promo['min_order_total']):,.2f}.")
                promo_id = promo["promo_id"]
                discount = subtotal * float(promo["discount_percent"]) / 100.0
                if promo["max_discount"] is not None:
                    discount = min(discount, float(promo["max_discount"]))
                discount = round(discount, 2)
            total = round(subtotal - discount, 2)

            # 1. create the order (triggers validate the promo row again)
            cur.execute(
                """INSERT INTO orders (user_id, address_id, status, subtotal,
                                       discount_amount, total, promo_id)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (user["user_id"], addr["address_id"],
                 "paid" if method == "card" else "pending",
                 subtotal, discount, total, promo_id))
            order_id = cur.lastrowid

            # 2. order lines (trigger trg_order_items_bi_stock_guard
            #    re-checks the stock inside the database itself)
            for it in items:
                cur.execute(
                    """INSERT INTO order_items (order_id, product_id, qty, unit_price)
                       VALUES (%s, %s, %s, %s)""",
                    (order_id, it["product_id"], it["qty"], it["price"]))

            # 3. decrease the stock (guarded UPDATE: rowcount must match)
            for it in items:
                cur.execute(
                    """UPDATE products SET stock_qty = stock_qty - %s
                       WHERE product_id = %s AND stock_qty >= %s""",
                    (it["qty"], it["product_id"], it["qty"]))
                if cur.rowcount != 1:
                    raise ValueError(f"Stock changed for '{it['title']}' - "
                                     "order cancelled.")

            # 4. record the payment
            cur.execute(
                """INSERT INTO payments (order_id, method, amount, status, paid_at)
                   VALUES (%s, %s, %s, %s, %s)""",
                (order_id, method, total,
                 "paid" if method == "card" else "pending",
                 datetime.now() if method == "card" else None))

            # 5. empty the cart
            cur.execute("DELETE FROM cart_items WHERE user_id = %s", (user["user_id"],))

            conn.commit()
            flash("Order placed successfully - thank you!", "success")
            return redirect(url_for("order_detail", order_id=order_id, placed=1))
        except ValueError as e:
            conn.rollback()
            flash(str(e), "error")
            return redirect(url_for("checkout"))
        except Exception as e:
            # the database rejected something (a trigger SIGNAL, a CHECK ...)
            conn.rollback()
            msg = str(e)
            if "(1644," in msg:
                msg = msg.split("(1644,")[-1].strip(" )'\"")
                msg = msg.split("'")[1] if "'" in msg else msg
            flash(f"Checkout failed: {msg}", "error")
            return redirect(url_for("checkout"))

    # =====================================================================
    # C5 - Past orders
    # =====================================================================
    @app.route("/orders")
    @login_required
    def orders():
        user = current_user()
        rows = query(
            """SELECT o.*, COUNT(oi.order_item_id) AS line_count,
                      COALESCE(SUM(oi.qty), 0) AS units
               FROM orders o
               LEFT JOIN order_items oi ON oi.order_id = o.order_id
               WHERE o.user_id = %s
               GROUP BY o.order_id
               ORDER BY o.ordered_at DESC""", (user["user_id"],))
        return render_template("orders.html", orders=rows)

    @app.route("/order/<int:order_id>")
    @login_required
    def order_detail(order_id):
        user = current_user()
        o = query(
            """SELECT o.*, u.full_name AS customer_name, u.email AS customer_email,
                      a.label AS addr_label, a.street, a.city, a.governorate,
                      pr.code AS promo_code
               FROM orders o
               JOIN users u ON u.user_id = o.user_id
               JOIN addresses a ON a.address_id = o.address_id
               LEFT JOIN promo_codes pr ON pr.promo_id = o.promo_id
               WHERE o.order_id = %s""", (order_id,), one=True)
        if not o or (user["role"] != "admin" and o["user_id"] != user["user_id"]):
            flash("Order not found.", "error")
            return redirect(url_for("orders"))
        items = query(
            """SELECT oi.*, p.title, p.author
               FROM order_items oi JOIN products p ON p.product_id = oi.product_id
               WHERE oi.order_id = %s""", (order_id,))
        payment = query("SELECT * FROM payments WHERE order_id = %s", (order_id,),
                        one=True)
        return render_template("order_detail.html", o=o, items=items,
                               payment=payment, placed=request.args.get("placed"))

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000, debug=False)
