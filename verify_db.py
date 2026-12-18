#!/usr/bin/env python3
"""Verify the seeded pharos_books database: counts, views, triggers, procedure,
and arithmetic consistency of order totals."""
import pymysql

conn = pymysql.connect(host='127.0.0.1', user='pharos', password='pharos_pass',
                       database='pharos_books', cursorclass=pymysql.cursors.DictCursor)
cur = conn.cursor()

def q(sql, args=None, many=False):
    cur.execute(sql, args or ())
    rows = cur.fetchall()
    if many:
        return rows
    return rows

print("== table row counts ==")
counts = q("""SELECT (SELECT COUNT(*) FROM users) users, (SELECT COUNT(*) FROM addresses) addresses,
 (SELECT COUNT(*) FROM categories) cats, (SELECT COUNT(*) FROM suppliers) suppliers,
 (SELECT COUNT(*) FROM products) products, (SELECT COUNT(*) FROM supplier_orders) sorders,
 (SELECT COUNT(*) FROM supplier_order_items) soitems, (SELECT COUNT(*) FROM promo_codes) promos,
 (SELECT COUNT(*) FROM cart_items) carts, (SELECT COUNT(*) FROM orders) orders,
 (SELECT COUNT(*) FROM order_items) oitems, (SELECT COUNT(*) FROM payments) payments""", many=True)
print(counts[0])

print("\n== views ==")
for v in ['v_low_stock', 'v_best_sellers', 'v_top_customers', 'v_sales_monthly', 'v_promo_usage', 'v_pending_supplier_orders']:
    cur.execute(f"SELECT COUNT(*) c FROM {v}")
    print(v, cur.fetchone()['c'])

print("\n== triggers & procedure ==")
cur.execute("SELECT TRIGGER_NAME FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA='pharos_books'")
print([r['TRIGGER_NAME'] for r in cur.fetchall()])
cur.execute("SELECT ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA='pharos_books'")
print([r['ROUTINE_NAME'] for r in cur.fetchall()])

print("\n== arithmetic consistency of orders ==")
cur.execute("""
SELECT o.order_id, o.subtotal, o.discount_amount, o.total,
       (SELECT COALESCE(SUM(oi.qty * oi.unit_price),0) FROM order_items oi WHERE oi.order_id = o.order_id) calc_subtotal,
       (SELECT COALESCE(SUM(p.amount),0) FROM payments p WHERE p.order_id = o.order_id) pay_amount
FROM orders o""")
bad = 0
for r in cur.fetchall():
    ok_sub = abs(float(r['subtotal']) - float(r['calc_subtotal'])) < 0.01
    disc = float(r['discount_amount'])
    ok_total = abs(float(r['total']) - (float(r['subtotal']) - disc)) < 0.01
    ok_pay = abs(float(r['pay_amount']) - float(r['total'])) < 0.01
    if not (ok_sub and ok_total and ok_pay):
        bad += 1
        print("MISMATCH", r)
print("all consistent" if bad == 0 else f"{bad} mismatches")

print("\n== promo times_used vs seeded usage ==")
cur.execute("SELECT code, times_used, (SELECT COUNT(*) FROM orders o WHERE o.promo_id = pr.promo_id) actual FROM promo_codes pr")
for r in cur.fetchall():
    print(r)

print("\n== low stock view rows ==")
cur.execute("SELECT product_id, title, stock_qty, reorder_level, suggested_qty, supplier FROM v_low_stock")
for r in cur.fetchall():
    print(r)

print("\n== monthly sales ==")
cur.execute("SELECT * FROM v_sales_monthly")
for r in cur.fetchall():
    print(r)

conn.close()
