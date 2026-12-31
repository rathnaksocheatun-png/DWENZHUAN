"""DWENZHUAN - Flask app មូលដ្ឋាន"""
import logging
import os
import tempfile
from datetime import timedelta
from pathlib import Path

from flask import Flask, abort, render_template, request, send_file
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from auth import auth
from config import Config
from core.pdf_to_docx import PdfConversionError, convert as convert_pdf_to_docx
from database import Conversion, is_unlocked, unlock_expiry
from extensions import bcrypt, csrf, db, login_manager
from bot_runtime import start_bot

logging.basicConfig(level=logging.INFO)

app = Flask(__name__)
app.config.from_object(Config)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024
for ext in (db, bcrypt, csrf, login_manager):
    ext.init_app(app)
app.register_blueprint(auth)

with app.app_context():
    db.create_all()

# ចាប់ផ្ដើម Telegram Bot លើ Railway ដោយឡែកពី Flask request
if os.getenv("RAILWAY_ENVIRONMENT"):
    start_bot(app)

# បញ្ជីឧបករណ៍ (កែនៅទីនេះតែមួយកន្លែង)
TOOLS = {
    "word": {"name": "បង្កើតឯកសារ Word", "icon": "📄", "desc": "រៀបចំលិខិត និងរបាយការណ៍"},
    "excel": {"name": "បង្កើតតារាង Excel", "icon": "📊", "desc": "រៀបចំតារាង និងគណនាទិន្នន័យ"},
    "ppt": {"name": "បង្កើតស្លាយ PowerPoint", "icon": "📽️", "desc": "រៀបចំស្លាយសម្រាប់បទបង្ហាញ"},
}


@app.route("/health")
def health():
    """Healthcheck សម្រាប់ Railway"""
    return {"status": "ok", "app": "DWENZHUAN"}, 200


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


@app.post("/convert/pdf-to-docx")
@login_required
def pdf_to_docx():
    """បម្លែងឯកសារ PDF ទៅ Word (.docx)"""
    if not is_unlocked(current_user.telegram_id):
        abort(403, "គណនីរបស់អ្នកកំពុងចាក់សោ។")
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        abort(400, "សូមជ្រើសរើសឯកសារ PDF។")
    original_name = uploaded.filename
    if Path(original_name).suffix.lower() != ".pdf":
        abort(400, "អាចបញ្ចូលតែឯកសារ PDF ប៉ុណ្ណោះ។")
    filename = secure_filename(original_name)
    if not filename or Path(filename).suffix.lower() != ".pdf":
        filename = "document.pdf"
    with tempfile.TemporaryDirectory(prefix="dwenzhuan-") as tmp:
        source = Path(tmp) / filename
        output = Path(tmp) / "output"
        uploaded.save(source)
        try:
            result = convert_pdf_to_docx(str(source), str(output))
        except PdfConversionError as exc:
            db.session.add(Conversion(user_id=current_user.id, tool="word",
                                      filename=original_name[:255], status="failed"))
            db.session.commit()
            abort(422, str(exc))
        db.session.add(Conversion(user_id=current_user.id, tool="word",
                                  filename=original_name[:255], status="done"))
        db.session.commit()
        return send_file(
            result,
            as_attachment=True,
            download_name=f"{Path(filename).stem}.docx",
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )


@app.errorhandler(413)
def too_large(_error):
    return {"error": "ឯកសារធំពេក។ អនុញ្ញាតអតិបរមា 25MB។"}, 413


if __name__ == "__main__":
    # សម្រាប់សាកល្បងលើម៉ាស៊ីនខ្លួនឯងប៉ុណ្ណោះ
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)), debug=app.config["DEBUG"])
