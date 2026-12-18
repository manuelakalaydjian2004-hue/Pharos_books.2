"""Authentication helpers: session login, current user, route guards."""
from functools import wraps
from flask import session, redirect, url_for, flash, request
from werkzeug.security import check_password_hash, generate_password_hash
from db import query

__all__ = ["current_user", "login_required", "admin_required",
           "hash_password", "verify_password", "login_user", "logout_user"]


def current_user():
    """The logged-in user row (or None). Fresh from the DB every request."""
    uid = session.get("user_id")
    if not uid:
        return None
    return query(
        "SELECT user_id, full_name, email, phone, role FROM users "
        "WHERE user_id = %s AND is_active = 1", (uid,), one=True)


def login_user(user_id):
    session.clear()
    session["user_id"] = user_id


def logout_user():
    session.clear()


def hash_password(password):
    return generate_password_hash(password)


def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            flash("Please log in first.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()
        if user is None:
            flash("Please log in first.", "error")
            return redirect(url_for("login", next=request.path))
        if user["role"] != "admin":
            flash("This area is for store admins only.", "error")
            return redirect(url_for("home"))
        return view(*args, **kwargs)
    return wrapped
