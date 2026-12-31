"""Register, Login, Logout"""
import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from database import User
from extensions import bcrypt, db, login_manager

auth = Blueprint("auth", __name__)
login_manager.login_view = "auth.login"
login_manager.login_message = "សូមចូលគណនីជាមុនសិន។"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@auth.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        if not re.fullmatch(r"[a-z0-9_]{3,32}", username):
            flash("ឈ្មោះត្រូវមាន 3-32 តួ (a-z, 0-9, _)។")
        elif len(password) < 8 or len(password.encode()) > 72:
            flash("ពាក្យសម្ងាត់ត្រូវមានយ៉ាងតិច 8 តួ និងមិនវែងពេក។")
        elif password != request.form.get("confirm"):
            flash("ពាក្យសម្ងាត់ទាំងពីរមិនដូចគ្នា។")
        else:
            hashed = bcrypt.generate_password_hash(password).decode()
            db.session.add(User(username=username, password_hash=hashed))
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("ឈ្មោះនេះមានគេប្រើរួចហើយ។")
            else:
                flash("បង្កើតគណនីបានជោគជ័យ។ សូមចូលគណនី។")
                return redirect(url_for("auth.login"))
    return render_template("register.html")


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and len(password.encode()) <= 72 and bcrypt.check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("ឈ្មោះ ឬពាក្យសម្ងាត់មិនត្រឹមត្រូវ។")
    return render_template("login.html")


@auth.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))
