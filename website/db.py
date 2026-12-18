"""Database access helpers for the Pharos Books website.

Every page talks to MySQL/MariaDB through PyMySQL. autocommit is OFF:
write operations call commit() explicitly, and the checkout route uses an
explicit transaction (see app.py) so that an order either fully succeeds
or fully fails (database requirement D3).
"""
import pymysql
from flask import g

DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "pharos",
    "password": "pharos_pass",
    "database": "pharos_books",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": False,
}


def get_db():
    """One connection per request, stored on the Flask request context."""
    if "db" not in g:
        g.db = pymysql.connect(**DB_CONFIG)
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        try:
            db.rollback()   # roll back anything the request left open
        except Exception:
            pass
        db.close()


def query(sql, args=(), one=False):
    """Run a SELECT and return a list of dict rows (or a single row)."""
    cur = get_db().cursor()
    try:
        cur.execute(sql, args)
        rows = cur.fetchall()
    finally:
        cur.close()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, args=()):
    """Run one INSERT/UPDATE/DELETE and commit. Returns (rowcount, lastrowid)."""
    db = get_db()
    cur = db.cursor()
    try:
        cur.execute(sql, args)
        affected, last_id = cur.rowcount, cur.lastrowid
        db.commit()
    finally:
        cur.close()
    return affected, last_id
