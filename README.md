# Pharos Books — E-Commerce Order Processing System

Introduction to Database Systems — Project, Fall 2026
Alexandria National University, Faculty of Engineering

Pharos Books is an online bookstore with its own stock management. Two kinds of
users: **admins** run the store (products, stock, supplier orders, promo codes,
reports) and **customers** buy books (account, search, cart, checkout with promo
codes, order history).

```
project-<group-id>/
├── report.pdf          # features, ERD, schema, normalization, every screen
├── database_DDL.sql    # DDL script: tables, constraints, triggers, views, procedure
├── database_DML.sql    # sample data: enough rows to demo every feature
├── upgrade_add_images.sql  # one-time upgrade for databases created before the photo feature
├── website/            # Flask website connected to the database
│   ├── app.py          # customer routes (C1-C5) + checkout transaction
│   ├── admin.py        # admin routes (A1-A5) + product photo uploads
│   ├── db.py           # PyMySQL connection + query helpers  <-- DB credentials here
│   ├── auth.py         # sessions, login required / admin required
│   ├── templates/      # Jinja2 templates (storefront + admin area)
│   ├── static/covers/  # cover images shipped for the 24 demo books
│   ├── static/uploads/ # photos you upload land here (created automatically)
│   └── requirements.txt
├── test_website.py     # end-to-end test: every feature A1-A5, C1-C5 (46 checks)
├── test_photos.py      # end-to-end test of the cover-photo feature (18 checks)
├── verify_db.py        # database-only sanity check (counts, views, totals)
└── README.md
```

---

## 1. Prerequisites

| Software | Version | Notes |
|---|---|---|
| MySQL **or** MariaDB | MySQL 8.0+ / MariaDB 10.4+ | any edition; XAMPP's MariaDB works |
| Python | 3.10 or newer | only for the website |
| pip | — | installs Flask and PyMySQL |

The project was tested on MariaDB 11.4; the SQL is written in the common
MySQL/MariaDB dialect, so either server works unchanged.

## 2. Create the database (step by step)

1. Start your MySQL/MariaDB server
   (XAMPP: open the Control Panel and press *Start* next to MySQL).
2. Import the two scripts **in this order**:

```bash
mysql -u root -p < database_DDL.sql
mysql -u root -p < database_DML.sql
```

On Windows (XAMPP), open a terminal in the project folder and use:

```bat
C:\xampp\mysql\bin\mysql.exe -u root < database_DDL.sql
C:\xampp\mysql\bin\mysql.exe -u root < database_DML.sql
```

(or import both files with phpMyAdmin: *Import* tab → choose file → Go.)

The DDL script creates the database **pharos_books** with 12 tables, all
constraints, 4 triggers, 6 views and the stored procedure
`sp_receive_supplier_order`. The DML script fills it with demo data
(all demo passwords are `123456`).

3. Create the account the website logs in with (one-time):

```sql
CREATE USER 'pharos'@'localhost' IDENTIFIED BY 'pharos_pass';
GRANT ALL PRIVILEGES ON pharos_books.* TO 'pharos'@'localhost';
FLUSH PRIVILEGES;
```

If you choose a different user/password, edit the matching values at the top of
`website/db.py` (`DB_CONFIG`).

## 3. Run the website

```bash
cd website
pip install -r requirements.txt     # Flask + PyMySQL
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

## 4. Demo accounts

| Email | Password | Role |
|---|---|---|
| admin@pharosbooks.com | 123456 | admin |
| omar.admin@pharosbooks.com | 123456 | admin |
| aya@example.com | 123456 | customer (cart ready to check out) |
| kareem@example.com | 123456 | customer (cart holds an out-of-stock book) |
| mona@example.com | 123456 | customer |

All other seeded customers (`nour`, `salma`, `tamer`, ...) use `123456` too.

## 5. Feature checklist (where to click)

**Admin (log in as admin@pharosbooks.com)**

- **A1 Products** — Admin → Products: search, *+ Add product*, *Edit*.
- **A2 Stock** — Admin → Stock: red list = products below reorder level
  (SQL view `v_low_stock`); press *Reorder* to create a supplier order.
- **A3 Supplier orders** — Admin → Supplier orders: open a pending order and
  press *Confirm arrival* — the stored procedure increases the stock in one
  transaction. Confirming twice is rejected; cancelling is also available.
- **A4 Promo codes** — Admin → Promo codes: create a code, disable/enable it.
- **A5 Reports** — Admin → Reports: sales per month, top customers, best
  sellers, pending supplier orders, promo code usage (five SQL views).

**Customer (log in as aya@example.com)**

- **C1 Account** — Sign up, log in/out, Profile: update info, change password,
  add/delete addresses.
- **C2 Search** — top-bar search (title / author / ISBN) + category filter;
  stock availability shown everywhere. Admins can search too.
- **C3 Cart** — add from a product page, change quantities, remove lines;
  out-of-stock lines are flagged.
- **C4 Checkout** — choose address + payment (card / cash on delivery),
  enter promo `SAVE10` (10%, min 300 EGP, max 100 EGP discount) or
  `WELCOME15` (15%, min 500 EGP). Checkout is one database transaction:
  order + items + stock update + payment + emptying the cart all commit
  together or not at all. Try `EXPIRED5` to watch it roll back.
- **C5 Orders** — My orders → order detail (items, prices at purchase time,
  discount, payment, address).

### Product cover photos (extra feature)

Every book can have a cover photo. The 24 demo books ship with styled cover
images in `website/static/covers/`; products without a photo fall back to
the colored placeholder automatically.

- **Upload / replace** — Admin → Products → *Edit* → *Cover photo* →
  choose a JPG/PNG/GIF/WEBP file (up to 5 MB) → *Save changes*. The file is
  stored as `website/static/uploads/p<id>.<ext>` and the product row points
  to it (`products.image_path`).
- **Remove** — in the same form, tick *Remove this photo* and save; the file
  is deleted and the placeholder returns.
- **Invalid files are rejected** (wrong type or over 5 MB) with a flash
  message; the product itself is still saved and the previous photo kept.

**Upgrading an existing database:** if your `pharos_books` was created with an
older `database_DDL.sql`, run once:

```sql
mysql -u root -p pharos_books < upgrade_add_images.sql
```

A fresh import of `database_DDL.sql` + `database_DML.sql` already includes the
column and the demo covers, so fresh installs can ignore that script.

## 6. Automated tests

Two self-contained test scripts ship with the project. Both need the `pharos`
MySQL login from section 2 and `pip install pymysql requests` (requests is
only needed for the second one).

**Level 1 — `verify_db.py`: database only, no website needed**

```bash
python verify_db.py
```

Prints the row counts of all 12 tables, the row count of each of the six
views, trigger/procedure behaviour, and recomputes every order's total from
its items to prove the stored arithmetic is consistent. Run it right after
importing the two SQL scripts as a quick sanity check.

**Level 2 — `test_website.py`: full end-to-end pass (46 checks)**

Start the website first (section 3), then open a **second terminal**:

```bash
python test_website.py
```

It walks every requirement over HTTP — register/login, search, cart, checkout
with a promo code, past orders, admin product/stock/supplier-order/promo/
report flows — and verifies the database side effects of each step (the
checkout transaction, the stock-guard triggers, the promo-guard trigger and
`sp_receive_supplier_order`, including the rejection paths). It ends with
`===== 46 passed, 0 failed =====`.

**Level 3 — `test_photos.py`: cover-photo feature (18 checks)**

Same setup as level 2 (website running, `pip install pillow`):

```bash
python test_photos.py
```

Uploads a photo as the admin, replaces it, removes it, checks the database
row and the files on disk, and verifies invalid uploads are rejected. Ends
with `===== 18 passed, 0 failed =====`.

Note: the suite registers a test customer and places a test order, so after
running it, re-import `database_DDL.sql` + `database_DML.sql` to restore the
pristine demo data.

## 7. Database objects implemented in the DDL

| Object | Name | Purpose |
|---|---|---|
| Trigger | `trg_products_bu_stock_guard` | stock can never go negative |
| Trigger | `trg_order_items_bi_stock_guard` | rejects order lines above available stock |
| Trigger | `trg_orders_bi_promo_guard` | re-validates promo code at order insert |
| Trigger | `trg_orders_ai_promo_usage` | keeps `promo_codes.times_used` up to date |
| Procedure | `sp_receive_supplier_order` | confirm supplier order, update stock (transaction) |
| View | `v_low_stock` | products below reorder level |
| View | `v_best_sellers` / `v_top_customers` / `v_sales_monthly` | A5 reports |
| View | `v_promo_usage` / `v_pending_supplier_orders` | A5 reports |

The normalization walkthrough (1NF → 2NF → 3NF) is in **report.pdf**, Chapter 5.

## 8. Troubleshooting

- **Access denied for 'pharos'** — run the CREATE USER statement in section 2.3,
  or match `website/db.py` to your own credentials.
- **Port 5000 already in use** — change the last line of `website/app.py`
  (`app.run(..., port=5001)`).
- **Can't connect to MySQL** — check that the server is running and that
  `host/port` in `db.py` match (XAMPP uses port 3306 by default).
- **Re-running the SQL** — `database_DDL.sql` drops and recreates the whole
  database, so you can always start from a clean state; then re-import
  `database_DML.sql`.
