#!/usr/bin/env python3
"""End-to-end test of the Pharos Books website: every feature A1-A5, C1-C5.
Verifies both the HTTP responses and the database side effects."""
import requests
import pymysql

BASE = "http://127.0.0.1:5000"
PASS, FAIL = 0, 0

def check(name, ok, extra=""):
    global PASS, FAIL
    mark = "PASS" if ok else "FAIL"
    if ok: PASS += 1
    else: FAIL += 1
    print(f"[{mark}] {name}" + (f" — {extra}" if extra else ""))

def db():
    return pymysql.connect(host="127.0.0.1", user="pharos", password="pharos_pass",
                           database="pharos_books", cursorclass=pymysql.cursors.DictCursor,
                           autocommit=True)

def one(conn, sql, args=()):
    with conn.cursor() as c:
        c.execute(sql, args)
        return c.fetchone()

# ---------------------------------------------------------------- public pages
s = requests.Session()
r = s.get(f"{BASE}/")
check("home page loads", r.status_code == 200 and "Pharos Books" in r.text)

r = s.get(f"{BASE}/products", params={"q": "data"})
check("C2 search 'data' finds DB book", r.status_code == 200 and "Databases Made Simple" in r.text)

r = s.get(f"{BASE}/products", params={"category": 4})
check("C2 filter by category", r.status_code == 200 and "Lighthouse Keeper" in r.text)

r = s.get(f"{BASE}/product/5")
check("C2 product detail shows out-of-stock", r.status_code == 200 and "Out of stock" in r.text)

r = s.get(f"{BASE}/product/1")
check("product detail (in stock)", r.status_code == 200 and "Add to cart" in r.text)

# ---------------------------------------------------------------- C1 account
r = s.post(f"{BASE}/register", data={"full_name": "Test Person", "email": "testperson@example.com",
                                     "phone": "01000000000", "password": "secret1", "password2": "secret1"},
           allow_redirects=True)
check("C1 register new customer", r.status_code == 200 and "Welcome to Pharos Books" in r.text)

conn = db()
u = one(conn, "SELECT * FROM users WHERE email='testperson@example.com'")
check("C1 registered user in DB with customer role", u and u["role"] == "customer")
uid = u["user_id"]

r = s.get(f"{BASE}/profile")
check("C1 profile page", r.status_code == 200)

r = s.post(f"{BASE}/profile", data={"action": "update_info", "full_name": "Test Person II",
                                    "phone": "01000000001"}, allow_redirects=True)
u = one(conn, "SELECT * FROM users WHERE user_id=%s", (uid,))
check("C1 update info", u["full_name"] == "Test Person II" and u["phone"] == "01000000001")

r = s.post(f"{BASE}/profile", data={"action": "add_address", "label": "Home",
                                    "street": "1 Test Street", "city": "Alexandria",
                                    "governorate": "Alexandria"}, allow_redirects=True)
a = one(conn, "SELECT * FROM addresses WHERE user_id=%s", (uid,))
check("C1 add address", a is not None)
addr_id = a["address_id"]

# logout, wrong login, right login
s.post(f"{BASE}/logout")
r = s.post(f"{BASE}/login", data={"email": "testperson@example.com", "password": "WRONG"})
check("C1 wrong password rejected", "Wrong email or password" in r.text)
r = s.post(f"{BASE}/login", data={"email": "testperson@example.com", "password": "secret1"},
           allow_redirects=True)
check("C1 login works", r.status_code == 200)

# ---------------------------------------------------------------- C3 cart
s.post(f"{BASE}/cart/add/3", data={"qty": 2})
s.post(f"{BASE}/cart/add/12", data={"qty": 1})
r = s.get(f"{BASE}/cart")
check("C3 cart shows items", "Python Programming in Practice" in r.text)
row = one(conn, "SELECT qty FROM cart_items WHERE user_id=%s AND product_id=3", (uid,))
check("C3 qty stored in DB", row and row["qty"] == 2)
s.post(f"{BASE}/cart/add/3", data={"qty": 1})
row = one(conn, "SELECT qty FROM cart_items WHERE user_id=%s AND product_id=3", (uid,))
check("C3 add again merges lines", row and row["qty"] == 3)

# ---------------------------------------------------------------- C4 checkout
stock3 = one(conn, "SELECT stock_qty FROM products WHERE product_id=3")["stock_qty"]
stock12 = one(conn, "SELECT stock_qty FROM products WHERE product_id=12")["stock_qty"]
times_save10 = one(conn, "SELECT times_used FROM promo_codes WHERE code='SAVE10'")["times_used"]

# subtotal: 3*450 + 1*240 = 1590 ; SAVE10 = 159 -> capped? max 100 -> 100
r = s.post(f"{BASE}/checkout", data={"address_id": addr_id, "method": "card", "promo_code": "SAVE10"},
           allow_redirects=True)
check("C4 checkout with promo succeeds", "thank you" in r.text.lower() or "Thank you" in r.text)

o = one(conn, "SELECT * FROM orders WHERE user_id=%s ORDER BY order_id DESC", (uid,))
oi = one(conn, "SELECT * FROM order_items WHERE order_id=%s AND product_id=3", (o["order_id"],))
p = one(conn, "SELECT * FROM payments WHERE order_id=%s", (o["order_id"],))
check("C4 order in DB with correct total", o and abs(float(o["subtotal"]) - 1590.0) < 0.01
      and abs(float(o["discount_amount"]) - 100.0) < 0.01,   # max_discount cap applied
      f"subtotal={o['subtotal']} discount={o['discount_amount']} total={o['total']}")
check("C4 order total = subtotal - discount", abs(float(o["total"]) - 1490.0) < 0.01)
check("C4 order line unit price snapshot", oi and float(oi["unit_price"]) == 450.00)
check("C4 payment recorded (card, paid)", p and p["method"] == "card" and p["status"] == "paid")
n3 = one(conn, "SELECT stock_qty FROM products WHERE product_id=3")["stock_qty"]
n12 = one(conn, "SELECT stock_qty FROM products WHERE product_id=12")["stock_qty"]
check("C4 stock decremented", n3 == stock3 - 3 and n12 == stock12 - 1)
t10 = one(conn, "SELECT times_used FROM promo_codes WHERE code='SAVE10'")["times_used"]
check("C4 promo times_used incremented by trigger", t10 == times_save10 + 1)
cart_left = one(conn, "SELECT COUNT(*) n FROM cart_items WHERE user_id=%s", (uid,))
check("C4 cart emptied after checkout", cart_left["n"] == 0)

# promo rejections
for code, marker in [("EXPIRED5", "outside its validity dates"),
                     ("INACTIVE20", "is not active"),
                     ("NOPE99", "does not exist")]:
    s.post(f"{BASE}/cart/add/12", data={"qty": 1})
    r = s.post(f"{BASE}/checkout", data={"address_id": addr_id, "method": "card", "promo_code": code},
               allow_redirects=True)
    check(f"C4 promo '{code}' rejected", marker in r.text, marker)
    with conn.cursor() as c:
        c.execute("DELETE FROM cart_items WHERE user_id=%s", (uid,))
    conn.commit()

# COD payment -> order pending
s.post(f"{BASE}/cart/add/12", data={"qty": 1})
r = s.post(f"{BASE}/checkout", data={"address_id": addr_id, "method": "cash_on_delivery"},
           allow_redirects=True)
o2 = one(conn, "SELECT * FROM orders WHERE user_id=%s ORDER BY order_id DESC", (uid,))
p2 = one(conn, "SELECT * FROM payments WHERE order_id=%s", (o2["order_id"],))
check("C4 COD order stays pending", o2["status"] == "pending" and p2["status"] == "pending")

# out-of-stock add to cart rejected
r = s.post(f"{BASE}/cart/add/5", data={"qty": 1}, allow_redirects=True)
check("C4/C3 out-of-stock add rejected", "out of stock" in r.text.lower())

# ---------------------------------------------------------------- C5 orders
r = s.get(f"{BASE}/orders")
check("C5 past orders list", "My past orders" in r.text and f"#{o['order_id']}" in r.text)
r = s.get(f"{BASE}/order/{o['order_id']}")
check("C5 order detail", "Summary" in r.text and "SAVE10" in r.text)

# security: another customer cannot see this order
s2 = requests.Session()
s2.post(f"{BASE}/login", data={"email": "kareem@example.com", "password": "123456"})
r = s2.get(f"{BASE}/order/{o['order_id']}", allow_redirects=True)
check("C5 order privacy enforced", "Order not found" in r.text)

# admin login required for admin area
r = s2.get(f"{BASE}/admin/", allow_redirects=True)
check("customer blocked from admin area", "admins only" in r.text.lower())

# ---------------------------------------------------------------- admin A1-A5
adm = requests.Session()
r = adm.post(f"{BASE}/login", data={"email": "admin@pharosbooks.com", "password": "123456"},
             allow_redirects=True)
check("admin login lands on dashboard", "Dashboard" in r.text)

r = adm.get(f"{BASE}/admin/products?q=python")
check("A1 admin product search", "Python Programming" in r.text)

r = adm.post(f"{BASE}/admin/products/new", data={
    "title": "Testing With Confidence", "author": "Nadia Nabil", "isbn": "9789770100099",
    "category_id": 2, "supplier_id": 3, "price": "399.99", "stock_qty": "25",
    "reorder_level": "6", "description": "QA book", "is_active": "on"}, allow_redirects=True)
np = one(conn, "SELECT * FROM products WHERE isbn='9789770100099'")
check("A1 add product", np is not None and float(np["price"]) == 399.99)

r = adm.post(f"{BASE}/admin/products/{np['product_id']}/edit", data={
    "title": "Testing With Confidence", "author": "Nadia Nabil", "isbn": "9789770100099",
    "category_id": 2, "supplier_id": 3, "price": "379.99", "stock_qty": "25",
    "reorder_level": "6", "description": "QA book", "is_active": "on"}, allow_redirects=True)
np2 = one(conn, "SELECT * FROM products WHERE product_id=%s", (np["product_id"],))
check("A1 edit product", float(np2["price"]) == 379.99)

r = adm.get(f"{BASE}/admin/stock")
check("A2 stock page lists low stock", "Lighthouses of the World" in r.text)

# A3: confirm pending supplier order #3 (products 2, 7, 14)
before = {pid: one(conn, "SELECT stock_qty FROM products WHERE product_id=%s", (pid,))["stock_qty"]
          for pid in (2, 7, 14)}
r = adm.post(f"{BASE}/admin/supplier-orders/3/receive", allow_redirects=True)
after = {pid: one(conn, "SELECT stock_qty FROM products WHERE product_id=%s", (pid,))["stock_qty"]
         for pid in (2, 7, 14)}
check("A3 confirm arrival updates stock (+12/+10/+12)",
      after[2] == before[2] + 12 and after[7] == before[7] + 10 and after[14] == before[14] + 12,
      f"{before} -> {after}")
so3 = one(conn, "SELECT * FROM supplier_orders WHERE supplier_order_id=3")
check("A3 supplier order marked received", so3["status"] == "received")
r = adm.post(f"{BASE}/admin/supplier-orders/3/receive", allow_redirects=True)
after2 = one(conn, "SELECT stock_qty FROM products WHERE product_id=2")["stock_qty"]
check("A3 double receive rejected by procedure", after2 == after[2] and "already received" in r.text)

# A3: create a new supplier order
r = adm.post(f"{BASE}/admin/supplier-orders/new", data={
    "supplier_id": 1, "expected_date": "2027-01-15", "notes": "test order",
    "product_id": [np["product_id"], "3"], "qty": ["10", "5"],
    "unit_cost": ["180", "220"]}, allow_redirects=True)
so_new = one(conn, "SELECT * FROM supplier_orders WHERE notes='test order'")
lines = one(conn, "SELECT COUNT(*) n FROM supplier_order_items WHERE supplier_order_id=%s",
            (so_new["supplier_order_id"],))
check("A2/A3 create supplier order with 2 lines", so_new is not None and lines["n"] == 2)

r = adm.post(f"{BASE}/admin/supplier-orders/{so_new['supplier_order_id']}/cancel", allow_redirects=True)
soc = one(conn, "SELECT status FROM supplier_orders WHERE supplier_order_id=%s",
          (so_new["supplier_order_id"],))
check("A3 cancel pending supplier order", soc["status"] == "cancelled")

# A4 promo create + toggle
r = adm.post(f"{BASE}/admin/promos/new", data={
    "code": "EID25", "discount_percent": "25", "min_order_total": "200",
    "max_discount": "150", "valid_from": "2026-12-01", "valid_to": "2027-01-31",
    "usage_limit": ""}, allow_redirects=True)
npromo = one(conn, "SELECT * FROM promo_codes WHERE code='EID25'")
check("A4 create promo code", npromo is not None and float(npromo["discount_percent"]) == 25)
adm.post(f"{BASE}/admin/promos/{npromo['promo_id']}/toggle")
toggled = one(conn, "SELECT is_active FROM promo_codes WHERE promo_id=%s", (npromo["promo_id"],))
check("A4 toggle promo state", toggled["is_active"] == 0)
adm.post(f"{BASE}/admin/promos/{npromo['promo_id']}/toggle")

r = adm.get(f"{BASE}/admin/reports")
check("A5 reports page renders all five reports",
      "Sales per month" in r.text and "Top customers" in r.text and "Best sellers" in r.text
      and "Pending supplier orders" in r.text and "Promo code usage" in r.text)

# trigger defense: direct DB insert of an order line without stock must fail
with conn.cursor() as c:
    try:
        c.execute("INSERT INTO order_items (order_id, product_id, qty, unit_price) "
                  "VALUES (%s, 5, 1, 320)", (o["order_id"],))
        conn.commit()
        check("D2 trigger blocks out-of-stock direct insert", False)
    except Exception as e:
        conn.rollback()
        check("D2 trigger blocks out-of-stock direct insert", "Insufficient stock" in str(e))

print(f"\n===== {PASS} passed, {FAIL} failed =====")
conn.close()
