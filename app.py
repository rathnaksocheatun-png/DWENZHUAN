"""DWENZHUAN - Flask app មូលដ្ឋាន"""
import logging
import os
import tempfile
from datetime import timedelta
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_file
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from auth import auth
from config import Config
from core.pdf_to_docx import PdfConversionError, convert as convert_pdf_to_docx
from core.errors import ConversionError
from core.docx_to_pdf import convert as convert_docx_to_pdf
from core.pptx_to_pdf import convert as convert_pptx_to_pdf
from core.pdf_to_pptx import convert as convert_pdf_to_pptx
from database import Conversion, Payment, create_order, is_unlocked, unlock_expiry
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


# កញ្ចប់ និងតម្លៃផ្លូវការកំណត់នៅ Server (មិនទុកចិត្តតម្លៃពី Browser)
PAYMENT_PACKAGES = {
    "starter": {"amount": 0.24, "duration_minutes": 30},
    "standard": {"amount": 0.49, "duration_minutes": 360},
    "pro": {"amount": 0.99, "duration_minutes": 720},
}


@app.post("/api/create-order")
@login_required
@csrf.exempt
def api_create_order():
    """បង្កើត Order ដែលភ្ជាប់ទៅគណនី Website របស់អ្នកប្រើប្រាស់។"""
    payload = request.get_json(silent=True) or {}
    package = str(payload.get("package", "")).strip().lower()
    if package not in PAYMENT_PACKAGES:
        return jsonify(success=False, error="កញ្ចប់មិនត្រឹមត្រូវទេ។"), 400
    bank_name = str(payload.get("bank_account_name", "")).strip()
    if not bank_name or len(bank_name) > 100:
        return jsonify(success=False, error="សូមបញ្ចូលឈ្មោះគណនីធនាគារឱ្យបានត្រឹមត្រូវ។"), 400

    # តម្លៃ និងរយៈពេលយកពី Server ផ្ទាល់ មិនយកពី Client។
    details = PAYMENT_PACKAGES[package]
    try:
        order = create_order(
            user_id=current_user.id,
            package=package,
            amount=details["amount"],
            duration_minutes=details["duration_minutes"],
        )
        bot_username = os.getenv("TELEGRAM_BOT_USERNAME", "dwenzhuan_payment_bot").lstrip("@")
        telegram_link = f"https://t.me/{bot_username}?start=order_{order.order_id}"
        return jsonify(
            success=True,
            order_id=order.order_id,
            package=package,
            amount=details["amount"],
            status="pending",
            telegram_link=telegram_link,
            qr_code_base64=None,
        ), 201
    except Exception:
        db.session.rollback()
        logging.exception("Failed to create DWENZHUAN payment order.")
        return jsonify(success=False, error="មិនអាចបង្កើតការបញ្ជាទិញបានទេ។ សូមព្យាយាមម្ដងទៀត។"), 500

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


@app.post("/convert/pdf-to-pptx")
@login_required
def pdf_to_pptx():
    """បម្លែង PDF ទៅ PowerPoint ដែលអត្ថបទអាចកែបាន។"""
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
            result = convert_pdf_to_pptx(str(source), str(output))
        except ConversionError as exc:
            db.session.add(Conversion(
                user_id=current_user.id, tool="pdf_ppt",
                filename=original_name[:255], status="failed",
            ))
            db.session.commit()
            abort(422, str(exc))
        except Exception:
            db.session.rollback()
            logging.exception("Unexpected PDF-to-PPTX conversion error.")
            abort(422, "បម្លែងឯកសារមិនបានសម្រេច។")

        db.session.add(Conversion(
            user_id=current_user.id, tool="pdf_ppt",
            filename=original_name[:255], status="done",
        ))
        db.session.commit()
        return send_file(
            result, as_attachment=True,
            download_name=f"{Path(filename).stem}.pptx",
            mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        )


def office_to_pdf(converter, extension, tool_key, mime_type):
    """ផ្លូវរួមសម្រាប់បម្លែង Office ទៅ PDF និងកត់ត្រាប្រវត្តិ។"""
    if not is_unlocked(current_user.telegram_id):
        abort(403, "គណនីរបស់អ្នកកំពុងចាក់សោ។")
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        abort(400, "សូមជ្រើសរើសឯកសារដែលត្រូវបម្លែង។")
    original_name = uploaded.filename
    if Path(original_name).suffix.lower() != extension:
        abort(400, f"អាចបញ្ចូលតែឯកសារ {extension.upper()} ប៉ុណ្ណោះ។")
    filename = secure_filename(original_name)
    if not filename or Path(filename).suffix.lower() != extension:
        filename = f"document{extension}"

    with tempfile.TemporaryDirectory(prefix="dwenzhuan-") as tmp:
        source = Path(tmp) / filename
        output = Path(tmp) / "output"
        uploaded.save(source)
        try:
            result = converter(str(source), str(output))
        except ConversionError as exc:
            db.session.add(Conversion(
                user_id=current_user.id, tool=tool_key,
                filename=original_name[:255], status="failed",
            ))
            db.session.commit()
            abort(422, str(exc))
        except Exception:
            db.session.rollback()
            logging.exception("Unexpected Office conversion error.")
            abort(422, "បំប្លែងឯកសារមិនបានសម្រេច។")

        db.session.add(Conversion(
            user_id=current_user.id, tool=tool_key,
            filename=original_name[:255], status="done",
        ))
        db.session.commit()
        return send_file(
            result, as_attachment=True,
            download_name=f"{Path(filename).stem}.pdf",
            mimetype=mime_type,
        )


@app.post("/convert/docx-to-pdf")
@login_required
def docx_to_pdf():
    """បម្លែង Word (.docx) ទៅ PDF។"""
    return office_to_pdf(
        convert_docx_to_pdf, ".docx", "doc_pdf", "application/pdf"
    )


@app.post("/convert/pptx-to-pdf")
@login_required
def pptx_to_pdf():
    """បម្លែង PowerPoint (.pptx) ទៅ PDF។"""
    return office_to_pdf(
        convert_pptx_to_pdf, ".pptx", "ppt_pdf", "application/pdf"
    )


@app.errorhandler(413)
def too_large(_error):
    return {"error": "ឯកសារធំពេក។ អនុញ្ញាតអតិបរមា 25MB។"}, 413


if __name__ == "__main__":
    # សម្រាប់សាកល្បងលើម៉ាស៊ីនខ្លួនឯងប៉ុណ្ណោះ
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)), debug=app.config["DEBUG"])
