"""DWENZHUAN - Flask app មូលដ្ឋាន"""
from datetime import timedelta

from flask import Flask, render_template
from flask_login import current_user, login_required

from auth import auth
from config import Config
from database import Conversion, is_unlocked, unlock_expiry
from extensions import bcrypt, csrf, db, login_manager

app = Flask(__name__)
app.config.from_object(Config)
for ext in (db, bcrypt, csrf, login_manager):
    ext.init_app(app)
app.register_blueprint(auth)

# បញ្ជីឧបករណ៍ (កែនៅទីនេះតែមួយកន្លែង)
TOOLS = {
    "word": {"name": "បង្កើតឯកសារ Word", "icon": "📄", "desc": "រៀបចំលិខិត និងរបាយការណ៍"},
    "excel": {"name": "បង្កើតតារាង Excel", "icon": "📊", "desc": "រៀបចំតារាង និងគណនាទិន្នន័យ"},
    "ppt": {"name": "បង្កើតស្លាយ PowerPoint", "icon": "📽️", "desc": "រៀបចំស្លាយសម្រាប់បទបង្ហាញ"},
}


@app.route("/")
def index():
    """ទំព័រដើម"""
    return render_template("index.html", tools=TOOLS)


def tool_page(key):
    """ពិនិត្យសិទ្ធិនៅ server"""
    return render_template("tool.html", tool=TOOLS[key],
                           unlocked=is_unlocked(current_user.telegram_id))


@app.route("/dashboard")
@login_required
def dashboard():
    expires = unlock_expiry(current_user.telegram_id)
    if expires:
        expires += timedelta(hours=7)  # UTC ទៅម៉ោងកម្ពុជា
    history = (Conversion.query.filter_by(user_id=current_user.id)
               .order_by(Conversion.created_at.desc()).limit(20).all())
    return render_template("dashboard.html", expires=expires, history=history)


@app.route("/tool/word")
@login_required
def tool_word():
    return tool_page("word")


@app.route("/tool/excel")
@login_required
def tool_excel():
    return tool_page("excel")


@app.route("/tool/ppt")
@login_required
def tool_ppt():
    return tool_page("ppt")


if __name__ == "__main__":
    # សម្រាប់សាកល្បងលើម៉ាស៊ីនខ្លួនឯងប៉ុណ្ណោះ
    app.run(debug=app.config["DEBUG"])
