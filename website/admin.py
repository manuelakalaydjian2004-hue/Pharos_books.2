"""Admin area of Pharos Books - features A1 to A5.

A1 Products     /admin/products (+ new / edit) - product cover photos can be
                 uploaded, replaced or removed here (multipart upload)
A2 Stock        /admin/stock (low stock from the v_low_stock view) + reorder
A3 Supplier     /admin/supplier-orders (+ new / detail / confirm arrival /
   orders         cancel, which calls the stored procedure)
A4 Promo codes  /admin/promos (+ create / toggle)
A5 Reports      /admin/reports (sales, top customers, best sellers,
                   pending supplier orders, promo usage)
"""
import os
import re
from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
import db as database
from db import query, execute
from auth import current_user, admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

# ---------------------------------------------------------------- image upload
UPLOAD_DIR_NAME = "uploads"          # lives under website/static/
ALLOWED_IMAGE_EXT = {"jpg", "jpeg", "png", "gif", "webp"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024    # 5 MB


def _save_product_image(file_storage, product_id):
    """Validate and store an uploaded cover photo.

    Returns (rel_path, error): exactly one of the two is set. The file is
    saved as static/uploads/p<product_id>.<ext> so replacing a photo simply
    overwrites the previous file (the name stays stable and the browser's
    cache is busted with ?v=<size> in the templates).
    """
    if not file_storage or not file_storage.filename:
        return None, None                       # nothing uploaded - not an error
    ext = file_storage.filename.rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_IMAGE_EXT:
        return None, "Only JPG, PNG, GIF and WEBP images are allowed."
    data = file_storage.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        return None, "The image is too large - please keep it under 5 MB."
    if not data:
        return None, "The selected image file is empty."
    upload_dir = os.path.join(current_app.static_folder, UPLOAD_DIR_NAME)
    os.makedirs(upload_dir, exist_ok=True)
    fname = f"p{product_id}.{ext}"
    with open(os.path.join(upload_dir, fname), "wb") as out:
        out.write(data)
    return f"{UPLOAD_DIR_NAME}/{fname}", None


def _delete_product_image(rel_path):
    """Remove the old image file from static/ (best effort - never fatal).
    Only plain 'uploads/<filename>' paths are considered, to make path
    traversal through a forged image_path impossible."""
    if not rel_path or not rel_path.startswith(UPLOAD_DIR_NAME + "/"):
        return
    fname = rel_path[len(UPLOAD_DIR_NAME) + 1:]
    if not fname or ".." in rel_path or "/" in fname:
        return
    try:
        os.remove(os.path.join(current_app.static_folder, rel_path))
    except OSError:
        pass


@admin_bp.before_request
def require_admin():
    user = current_user()
    if user is None:
        flash("Please log in first.", "error")
        return redirect(url_for("login", next=request.path))
    if user["role"] != "admin":
        flash("This area is for store admins only.", "error")
        return redirect(url_for("home"))
    return None


@admin_bp.route("/")
def dashboard():
    stats = query(
        """SELECT (SELECT COUNT(*) FROM products WHERE is_active = 1)              AS n_products,
                  (SELECT COUNT(*) FROM v_low_stock)                               AS n_low_stock,
                  (SELECT COUNT(*) FROM supplier_orders WHERE status = 'pending')  AS n_pending_sorders,
                  (SELECT COUNT(*) FROM orders WHERE DATE(ordered_at) = CURDATE()) AS n_orders_today,
                  (SELECT COALESCE(SUM(total), 0) FROM orders
                     WHERE status <> 'cancelled')                                  AS revenue_all,
                  (SELECT COUNT(*) FROM users WHERE role = 'customer')             AS n_customers""",
        one=True)
    latest_orders = query(
        """SELECT o.order_id, o.total, o.status, o.ordered_at, u.full_name
           FROM orders o JOIN users u ON u.user_id = o.user_id
           ORDER BY o.ordered_at DESC LIMIT 5""")
    return render_template("admin/dashboard.html", stats=stats,
                           latest_orders=latest_orders)


# ---------------------------------------------------------------- A1 products
@admin_bp.route("/products")
def products():
    q = request.args.get("q", "").strip()
    where = "1=1"
    args = ()
    if q:
        where = "(p.title LIKE %s OR p.author LIKE %s OR p.isbn LIKE %s)"
        like = f"%{q}%"
        args = (like, like, like)
    rows = query(
        f"""SELECT p.*, c.name AS category, s.name AS supplier
            FROM products p
            JOIN categories c ON c.category_id = p.category_id
            JOIN suppliers  s ON s.supplier_id = p.supplier_id
            WHERE {where}
            ORDER BY p.product_id""", args)
    return render_template("admin/products.html", products=rows, q=q)


@admin_bp.route("/products/new", methods=["GET", "POST"])
def product_new():
    if request.method == "POST":
        f = request.form
        try:
            price = round(float(f.get("price", "0")), 2)
            stock = int(f.get("stock_qty", "0"))
            reorder = int(f.get("reorder_level", "5"))
            if price < 0 or stock < 0 or reorder < 0:
                raise ValueError("Price, stock and reorder level cannot be negative.")
            if not f.get("title", "").strip() or not f.get("category_id") \
                    or not f.get("supplier_id"):
                raise ValueError("Title, category and supplier are required.")
            isbn = f.get("isbn", "").strip() or None
            _n, pid = execute(
                """INSERT INTO products (title, author, isbn, category_id,
                         supplier_id, description, price, stock_qty, reorder_level,
                         is_active)
                 VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (f.get("title").strip(), f.get("author", "").strip() or None, isbn,
                 f.get("category_id"), f.get("supplier_id"),
                 f.get("description", "").strip() or None,
                 price, stock, reorder, 1 if f.get("is_active") else 0))
            # optional cover photo, saved after the product exists so the
            # file can be named after its product_id
            rel, err = _save_product_image(request.files.get("image"), pid)
            if err:
                flash(err + " The product was saved without a photo.", "error")
            elif rel:
                execute("UPDATE products SET image_path = %s WHERE product_id = %s",
                        (rel, pid))
            flash("Product added.", "success")
            return redirect(url_for("admin.products"))
        except ValueError as e:
            flash(str(e), "error")
        except Exception as e:
            flash(f"Could not add product: {_db_error(e)}", "error")
    cats = query("SELECT * FROM categories ORDER BY name")
    sups = query("SELECT * FROM suppliers ORDER BY name")
    return render_template("admin/product_form.html", p=None, cats=cats, sups=sups)


@admin_bp.route("/products/<int:pid>/edit", methods=["GET", "POST"])
def product_edit(pid):
    if request.method == "POST":
        f = request.form
        try:
            price = round(float(f.get("price", "0")), 2)
            stock = int(f.get("stock_qty", "0"))
            reorder = int(f.get("reorder_level", "5"))
            if price < 0 or stock < 0 or reorder < 0:
                raise ValueError("Price, stock and reorder level cannot be negative.")
            execute(
                """UPDATE products SET title = %s, author = %s, isbn = %s,
                       category_id = %s, supplier_id = %s, description = %s,
                       price = %s, stock_qty = %s, reorder_level = %s,
                       is_active = %s
                   WHERE product_id = %s""",
                (f.get("title").strip(), f.get("author", "").strip() or None,
                 f.get("isbn", "").strip() or None, f.get("category_id"),
                 f.get("supplier_id"), f.get("description", "").strip() or None,
                 price, stock, reorder, 1 if f.get("is_active") else 0, pid))
            # cover photo: replace, remove or leave as it is
            old = query("SELECT image_path FROM products WHERE product_id = %s",
                        (pid,), one=True)
            old_path = old["image_path"] if old else None
            if f.get("remove_image"):
                _delete_product_image(old_path)
                execute("UPDATE products SET image_path = NULL WHERE product_id = %s",
                        (pid,))
                flash("Cover photo removed.", "success")
            else:
                rel, err = _save_product_image(request.files.get("image"), pid)
                if err:
                    flash(err + " The previous photo was kept.", "error")
                elif rel:
                    if rel != old_path:
                        _delete_product_image(old_path)
                    execute("UPDATE products SET image_path = %s WHERE product_id = %s",
                            (rel, pid))
                    flash("Cover photo updated.", "success")
            flash("Product updated.", "success")
            return redirect(url_for("admin.products"))
        except ValueError as e:
            flash(str(e), "error")
        except Exception as e:
            flash(f"Could not update product: {_db_error(e)}", "error")
    p = query("SELECT * FROM products WHERE product_id = %s", (pid,), one=True)
    if not p:
        flash("Product not found.", "error")
        return redirect(url_for("admin.products"))
    cats = query("SELECT * FROM categories ORDER BY name")
    sups = query("SELECT * FROM suppliers ORDER BY name")
    return render_template("admin/product_form.html", p=p, cats=cats, sups=sups)


# ------------------------------------------------------------------ A2 stock
@admin_bp.route("/stock")
def stock():
    q = request.args.get("q", "").strip()
    where, args = "1=1", ()
    if q:
        where = "(p.title LIKE %s OR p.author LIKE %s)"
        like = f"%{q}%"
        args = (like, like)
    rows = query(
        f"""SELECT p.product_id, p.title, p.author, p.price, p.stock_qty,
                   p.reorder_level, c.name AS category, s.name AS supplier,
                   (p.stock_qty < p.reorder_level) AS is_low
            FROM products p
            JOIN categories c ON c.category_id = p.category_id
            JOIN suppliers  s ON s.supplier_id = p.supplier_id
            WHERE {where}
            ORDER BY is_low DESC, p.product_id""", args)
    low = query("SELECT * FROM v_low_stock ORDER BY stock_qty")
    return render_template("admin/stock.html", products=rows, low=low, q=q)


# ---------------------------------------------------------- A3 supplier orders
@admin_bp.route("/supplier-orders")
def supplier_orders():
    rows = query(
        """SELECT so.*, s.name AS supplier,
                  (SELECT COUNT(*) FROM supplier_order_items soi
                     WHERE soi.supplier_order_id = so.supplier_order_id) AS line_count,
                  (SELECT COALESCE(SUM(soi.qty_ordered), 0) FROM supplier_order_items soi
                     WHERE soi.supplier_order_id = so.supplier_order_id) AS total_units
           FROM supplier_orders so
           JOIN suppliers s ON s.supplier_id = so.supplier_id
           ORDER BY so.created_at DESC""")
    return render_template("admin/supplier_orders.html", orders=rows)


@admin_bp.route("/supplier-orders/new", methods=["GET", "POST"])
def supplier_order_new():
    if request.method == "POST":
        supplier_id = request.form.get("supplier_id")
        expected = request.form.get("expected_date", "") or None
        notes = request.form.get("notes", "").strip() or None
        product_ids = request.form.getlist("product_id")
        qtys = request.form.getlist("qty")
        costs = request.form.getlist("unit_cost")
        lines = []
        for pid, qty, cost in zip(product_ids, qtys, costs):
            if not pid or not qty:
                continue
            try:
                qty = int(qty)
                cost = round(float(cost or 0), 2)
            except ValueError:
                continue
            if qty > 0:
                lines.append((pid, qty, cost))
        if not supplier_id or not lines:
            flash("Choose a supplier and at least one order line.", "error")
        else:
            conn = database.get_db()
            try:
                cur = conn.cursor()
                cur.execute("START TRANSACTION")
                cur.execute(
                    """INSERT INTO supplier_orders (supplier_id, status,
                           expected_date, notes)
                       VALUES (%s, 'pending', %s, %s)""",
                    (supplier_id, expected, notes))
                soid = cur.lastrowid
                for pid, qty, cost in lines:
                    cur.execute(
                        """INSERT INTO supplier_order_items
                               (supplier_order_id, product_id, qty_ordered, unit_cost)
                           VALUES (%s, %s, %s, %s)""", (soid, pid, qty, cost))
                conn.commit()
                flash("Supplier order created.", "success")
                return redirect(url_for("admin.supplier_order_detail", soid=soid))
            except Exception as e:
                conn.rollback()
                flash(f"Could not create the order: {_db_error(e)}", "error")
    soid = request.args.get("product_id")
    prefill_qty = request.args.get("qty", "")
    prefill = None
    if soid:
        prefill = query(
            """SELECT p.product_id, p.title, p.author, s.supplier_id, s.name
               FROM products p JOIN suppliers s ON s.supplier_id = p.supplier_id
               WHERE p.product_id = %s""", (soid,), one=True)
    products = query(
        """SELECT p.product_id, p.title, p.author, s.supplier_id, s.name AS supplier
           FROM products p JOIN suppliers s ON s.supplier_id = p.supplier_id
           ORDER BY p.title""")
    suppliers = query("SELECT * FROM suppliers ORDER BY name")
    return render_template("admin/supplier_order_new.html", suppliers=suppliers,
                           products=products, prefill=prefill,
                           prefill_qty=prefill_qty)


@admin_bp.route("/supplier-orders/<int:soid>")
def supplier_order_detail(soid):
    o = query(
        """SELECT so.*, s.name AS supplier, s.contact_person, s.phone
           FROM supplier_orders so JOIN suppliers s ON s.supplier_id = so.supplier_id
           WHERE so.supplier_order_id = %s""", (soid,), one=True)
    if not o:
        flash("Supplier order not found.", "error")
        return redirect(url_for("admin.supplier_orders"))
    items = query(
        """SELECT soi.*, p.title, p.author
           FROM supplier_order_items soi
           JOIN products p ON p.product_id = soi.product_id
           WHERE soi.supplier_order_id = %s""", (soid,))
    total_cost = sum(i["qty_ordered"] * float(i["unit_cost"]) for i in items)
    return render_template("admin/supplier_order_detail.html", o=o, items=items,
                           total_cost=total_cost)


@admin_bp.route("/supplier-orders/<int:soid>/receive", methods=["POST"])
def supplier_order_receive(soid):
    """Confirm the arrival of a supplier order (A3) by calling the stored
    procedure, which runs its own transaction inside the database (D3)."""
    conn = database.get_db()
    try:
        cur = conn.cursor()
        cur.execute("CALL sp_receive_supplier_order(%s)", (soid,))
        conn.commit()
        flash("Supplier order confirmed - stock has been updated.", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Could not confirm arrival: {_db_error(e)}", "error")
    return redirect(url_for("admin.supplier_order_detail", soid=soid))


@admin_bp.route("/supplier-orders/<int:soid>/cancel", methods=["POST"])
def supplier_order_cancel(soid):
    _n, _ = execute(
        "UPDATE supplier_orders SET status = 'cancelled' "
        "WHERE supplier_order_id = %s AND status = 'pending'", (soid,))
    flash("Supplier order cancelled.", "success")
    return redirect(url_for("admin.supplier_order_detail", soid=soid))


# -------------------------------------------------------------- A4 promo codes
@admin_bp.route("/promos")
def promos():
    rows = query(
        """SELECT pr.*,
                  (SELECT COALESCE(SUM(o.discount_amount), 0) FROM orders o
                     WHERE o.promo_id = pr.promo_id AND o.status <> 'cancelled') AS given
           FROM promo_codes pr ORDER BY pr.promo_id""")
    return render_template("admin/promos.html", promos=rows, today=date.today())


@admin_bp.route("/promos/new", methods=["POST"])
def promo_new():
    f = request.form
    try:
        code = f.get("code", "").strip().upper()
        pct = round(float(f.get("discount_percent", "0")), 2)
        min_total = round(float(f.get("min_order_total", "0") or 0), 2)
        max_disc = f.get("max_discount", "").strip()
        max_disc = round(float(max_disc), 2) if max_disc else None
        valid_from = f.get("valid_from", "")
        valid_to = f.get("valid_to", "")
        usage_limit = f.get("usage_limit", "").strip()
        usage_limit = int(usage_limit) if usage_limit else None
        if not code:
            raise ValueError("A promo code is required.")
        if not (0 < pct <= 100):
            raise ValueError("Discount percent must be between 0 and 100.")
        if not valid_from or not valid_to or valid_to < valid_from:
            raise ValueError("Validity dates are not correct.")
        execute(
            """INSERT INTO promo_codes (code, discount_percent, min_order_total,
                    max_discount, valid_from, valid_to, usage_limit, times_used,
                    is_active)
               VALUES (%s, %s, %s, %s, %s, %s, %s, 0, 1)""",
            (code, pct, min_total, max_disc, valid_from, valid_to, usage_limit))
        flash(f"Promo code {code} created.", "success")
    except ValueError as e:
        flash(str(e), "error")
    except Exception as e:
        flash(f"Could not create the promo code: {_db_error(e)}", "error")
    return redirect(url_for("admin.promos"))


@admin_bp.route("/promos/<int:promo_id>/toggle", methods=["POST"])
def promo_toggle(promo_id):
    _n, _ = execute(
        "UPDATE promo_codes SET is_active = 1 - is_active WHERE promo_id = %s",
        (promo_id,))
    return redirect(url_for("admin.promos"))


# ----------------------------------------------------------------- A5 reports
@admin_bp.route("/reports")
def reports():
    overall = query(
        """SELECT COUNT(*) AS n_orders,
                  COALESCE(SUM(total), 0) AS revenue,
                  COALESCE(AVG(total), 0) AS avg_order,
                  COALESCE(SUM(discount_amount), 0) AS discounts_given
           FROM orders WHERE status <> 'cancelled'""", one=True)
    monthly = query("SELECT * FROM v_sales_monthly")
    top_customers = query("SELECT * FROM v_top_customers LIMIT 5")
    best_sellers = query("SELECT * FROM v_best_sellers LIMIT 5")
    pending_sorders = query("SELECT * FROM v_pending_supplier_orders")
    promo_usage = query("SELECT * FROM v_promo_usage")
    return render_template("admin/reports.html", overall=overall, monthly=monthly,
                           top_customers=top_customers,
                           best_sellers=best_sellers,
                           pending_sorders=pending_sorders,
                           promo_usage=promo_usage)


def _db_error(e):
    """Human-friendly message for a MariaDB SIGNAL (error 1644) or others."""
    msg = str(e)
    if "(1644," in msg:
        part = msg.split("(1644,")[1]
        try:
            return part.split("'")[1]
        except IndexError:
            return msg
    return msg
