#!/usr/bin/env python3
"""End-to-end test of the product cover-photo feature (upload / replace / remove)
plus a regression check of the rest of the suite's key flows."""
import io
import os
import sys
import requests
import pymysql
from PIL import Image

BASE = "http://127.0.0.1:5000"
STATIC = "/home/z/my-project/download/project-GROUP-ID/website/static"
PASS, FAIL = 0, 0


def check(name, ok, extra=""):
    global PASS, FAIL
    mark = "PASS" if ok else "FAIL"
    if ok:
        PASS += 1
    else:
        FAIL += 1
    print(f"[{mark}] {name}" + (f" — {extra}" if extra else ""))


def db():
    return pymysql.connect(host="127.0.0.1", port=3306, user="pharos",
                           password="pharos_pass", database="pharos_books",
                           cursorclass=pymysql.cursors.DictCursor, autocommit=True)


def make_tiny_jpeg(color=(200, 30, 30)):
    buf = io.BytesIO()
    Image.new("RGB", (60, 80), color).save(buf, "JPEG")
    buf.seek(0)
    return buf.getvalue()


s = requests.Session()

# ---------- login as admin ----------
r = s.post(f"{BASE}/login", data={"email": "admin@pharosbooks.com", "password": "123456"},
           allow_redirects=True)
check("admin login", r.status_code == 200 and "Dashboard" in r.text)

# ---------- storefront shows seeded covers ----------
r = s.get(f"{BASE}/")
check("home page shows cover images", r.status_code == 200 and 'covers/p' in r.text)
r = s.get(f"{BASE}/product/3")
check("product detail shows cover image", 'covers/p3.jpg' in r.text)
img = s.get(f"{BASE}/static/covers/p3.jpg")
check("cover image is served", img.status_code == 200 and img.headers["Content-Type"].startswith("image"))

# ---------- edit form shows current photo + file input ----------
r = s.get(f"{BASE}/admin/products/3/edit")
check("edit form has file input", 'type="file"' in r.text and 'name="image"' in r.text)
check("edit form shows current photo", "covers/p3.jpg" in r.text)
check("edit form has remove checkbox", 'name="remove_image"' in r.text)

# ---------- upload replaces the cover ----------
before = s.get(f"{BASE}/product/3").text
r = s.post(f"{BASE}/admin/products/3/edit", files={"image": ("myphoto.jpg", make_tiny_jpeg())},
           data={"title": "Python Programming in Practice", "author": "Mariam Adel",
                 "isbn": "9789770100003", "category_id": "2", "supplier_id": "3",
                 "description": "Hands-on Python projects with worked examples and exercises.",
                 "price": "450.00", "stock_qty": "32", "reorder_level": "8", "is_active": "on"},
           allow_redirects=True)
check("upload accepted", "Product updated." in r.text or "Cover photo updated." in r.text, r.text[:0])

conn = db()
row = conn.cursor()
row.execute("SELECT image_path FROM products WHERE product_id = 3")
path = row.fetchone()["image_path"]
check("DB points to uploaded file", path == "uploads/p3.jpg", str(path))
check("uploaded file exists on disk", os.path.isfile(os.path.join(STATIC, path)))
after = s.get(f"{BASE}/product/3").text
check("product page now uses uploaded photo", "uploads/p3.jpg" in after)

# old seeded file must still exist (uploads never delete seeded covers)
check("seeded cover kept on disk", os.path.isfile(os.path.join(STATIC, "covers/p3.jpg")))

# ---------- remove checkbox clears photo ----------
r = s.post(f"{BASE}/admin/products/3/edit",
           data={"title": "Python Programming in Practice", "author": "Mariam Adel",
                 "isbn": "9789770100003", "category_id": "2", "supplier_id": "3",
                 "description": "Hands-on Python projects with worked examples and exercises.",
                 "price": "450.00", "stock_qty": "32", "reorder_level": "8", "is_active": "on",
                 "remove_image": "on"},
           allow_redirects=True)
row.execute("SELECT image_path FROM products WHERE product_id = 3")
path = row.fetchone()["image_path"]
check("remove clears image_path", path is None, str(path))
check("uploaded file deleted from disk", not os.path.isfile(os.path.join(STATIC, "uploads/p3.jpg")))
after = s.get(f"{BASE}/product/3").text
check("product page falls back to placeholder", 'class="cover big cat-2"' in after)

# ---------- invalid type rejected ----------
r = s.post(f"{BASE}/admin/products/3/edit",
           files={"image": ("virus.exe", b"MZ99999999")},
           data={"title": "Python Programming in Practice", "author": "Mariam Adel",
                 "isbn": "9789770100003", "category_id": "2", "supplier_id": "3",
                 "description": "x", "price": "450.00", "stock_qty": "32",
                 "reorder_level": "8", "is_active": "on"},
           allow_redirects=True)
check("non-image extension rejected", "Only JPG" in r.text)
row.execute("SELECT image_path FROM products WHERE product_id = 3")
check("DB unchanged after bad upload", row.fetchone()["image_path"] is None)

# ---------- new product with photo ----------
r = s.post(f"{BASE}/admin/products/new",
           files={"image": ("new.jpg", make_tiny_jpeg((30, 120, 30)))},
           data={"title": "Test Photo Book", "author": "Test Author",
                 "isbn": "9789770100999", "category_id": "1", "supplier_id": "1",
                 "description": "A book created by the photo test.",
                 "price": "99.00", "stock_qty": "5", "reorder_level": "2", "is_active": "on"},
           allow_redirects=True)
row.execute("SELECT product_id, image_path FROM products WHERE title = 'Test Photo Book'")
new = row.fetchone()
check("new product has photo", new and new["image_path"] == f"uploads/p{new['product_id']}.jpg",
      str(new))

# restore product 3 seeded cover path for the demo
row.execute("UPDATE products SET image_path = 'covers/p3.jpg' WHERE product_id = 3")
conn.close()

# cleanup test product + its image
if new:
    try:
        os.remove(os.path.join(STATIC, "uploads", f"p{new['product_id']}.jpg"))
    except OSError:
        pass
    c = db()
    cur = c.cursor()
    cur.execute("DELETE FROM products WHERE product_id = %s", (new["product_id"],))
    c.close()

print(f"\n===== {PASS} passed, {FAIL} failed =====")
sys.exit(1 if FAIL else 0)
