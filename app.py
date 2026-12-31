"""កម្មវិធី Flask សម្រាប់ DWENZHUAN។"""
import logging
import os
import tempfile
import uuid
import shutil
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_file, redirect, url_for
from flask_login import current_user, login_required
from sqlalchemy import text

from auth import auth
from config import Config
from core.detector import FileValidationError, save_validated_upload
from core.errors import ConversionError
from core.pdf_to_docx import PdfConversionError, convert as convert_pdf_to_docx
from core.docx_to_pdf import convert as convert_docx_to_pdf
from core.pdf_to_pptx import convert as convert_pdf_to_pptx
from core.pptx_to_pdf import convert as convert_pptx_to_pdf
from database import (
    Artifact, Conversion, Payment, create_order, is_unlocked, migrate_schema,
    unlock_expiry, utcnow,
)
from extensions import bcrypt, csrf, db, login_manager
from bot_runtime import start_bot
from core.editor import extract_text, export_text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024
for extension in (db, bcrypt, csrf, login_manager):
    extension.init_app(app)
app.register_blueprint(auth)

with app.app_context():
    db.create_all()
    migrate_schema()

# ចាប់ផ្ដើម Bot តែមួយក្នុង Thread របស់ Web Service លើ Railway។
if os.getenv("RAILWAY_ENVIRONMENT"):
    start_bot(app)


PAYMENT_PACKAGES = {
    "starter": {"amount": Decimal("0.24"), "duration_minutes": 30},
    "standard": {"amount": Decimal("0.49"), "duration_minutes": 360},
    "pro": {"amount": Decimal("0.99"), "duration_minutes": 720},
}

CONVERSIONS = {
    "pdf-to-docx": {
        "name": "PDF ទៅ Word", "input_type": "pdf", "output_type": "docx",
        "tool": "pdf_docx", "endpoint": "pdf_to_docx",
        "converter": convert_pdf_to_docx,
        "mime": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    },
    "docx-to-pdf": {
        "name": "Word ទៅ PDF", "input_type": "docx", "output_type": "pdf",
        "tool": "docx_pdf", "endpoint": "docx_to_pdf",
        "converter": convert_docx_to_pdf, "mime": "application/pdf",
    },
    "pdf-to-pptx": {
        "name": "PDF ទៅ PowerPoint", "input_type": "pdf", "output_type": "pptx",
        "tool": "pdf_ppt", "endpoint": "pdf_to_pptx",
        "converter": convert_pdf_to_pptx,
        "mime": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    },
    "pptx-to-pdf": {
        "name": "PowerPoint ទៅ PDF", "input_type": "pptx", "output_type": "pdf",
        "tool": "ppt_pdf", "endpoint": "pptx_to_pdf", "converter": convert_pptx_to_pdf,
        "mime": "application/pdf",
    },
}


@app.get("/health")
def health():
    """ពិនិត្យថា Flask និង Database អាចប្រើបាន។"""
    try:
        db.session.execute(text("SELECT 1"))
        db.session.remove()
        return {"status": "ok", "app": "DWENZHUAN", "database": "ok"}, 200
    except Exception:
        db.session.rollback()
        logger.exception("ការពិនិត្យសុខភាព Database បរាជ័យ។")
        return {"status": "error", "database": "unavailable"}, 503


@app.get("/")
def index():
    """បង្ហាញឧបករណ៍បម្លែងទាំងបួន។"""
    authenticated = current_user.is_authenticated
    unlocked = is_unlocked(current_user.telegram_id) if authenticated else False
    return render_template(
        "index.html", conversions=CONVERSIONS, authenticated=authenticated,
        unlocked=unlocked,
    )


@app.get("/dashboard")
@login_required
def dashboard():
    """បង្ហាញស្ថានភាពសោ និងប្រវត្តិបម្លែង។"""
    expires = unlock_expiry(current_user.telegram_id)
    if expires:
        expires += timedelta(hours=7)
    history = (Conversion.query.filter_by(user_id=current_user.id)
               .order_by(Conversion.created_at.desc()).limit(20).all())
    return render_template("dashboard.html", expires=expires, history=history)


def _tool_page(key):
    """បង្ហាញទំព័រឧបករណ៍ និងពិនិត្យសិទ្ធិប្រើប្រាស់។"""
    tool = CONVERSIONS[key]
    unlocked = is_unlocked(current_user.telegram_id)
    return render_template("tool.html", tool=tool, unlocked=unlocked)


@app.get("/tool/<key>")
@login_required
def conversion_tool(key):
    if key not in CONVERSIONS:
        abort(404)
    return _tool_page(key)


# ផ្លូវចាស់សម្រាប់តំណភ្ជាប់ដែលមានអ្នកប្រើរួច។
@app.get("/tool/word")
@login_required
def tool_word():
    return _tool_page("pdf-to-docx")


@app.get("/tool/excel")
@login_required
def tool_excel():
    return _tool_page("docx-to-pdf")


@app.get("/tool/ppt")
@login_required
def tool_ppt():
    return _tool_page("pdf-to-pptx")


@app.post("/api/create-order")
@login_required
def api_create_order():
    """បង្កើត Order ដោយប្រើតម្លៃដែលកំណត់នៅ Server។"""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(success=False, error="ទិន្នន័យមិនត្រឹមត្រូវទេ។"), 400

    package = str(payload.get("package", "")).strip().lower()
    details = PAYMENT_PACKAGES.get(package)
    if not details:
        return jsonify(success=False, error="កញ្ចប់មិនត្រឹមត្រូវទេ។"), 400

    bank_name = str(payload.get("bank_account_name", payload.get("bank_account", ""))).strip()
    if not bank_name or len(bank_name) > 100:
        return jsonify(success=False, error="សូមបញ្ចូលឈ្មោះគណនីធនាគារឱ្យបានត្រឹមត្រូវ។"), 400

    # បើ Client ផ្ញើចំនួនទឹកប្រាក់មក ត្រូវផ្ទៀងផ្ទាត់នឹងតម្លៃផ្លូវការ។
    if payload.get("amount") not in (None, ""):
        try:
            submitted_amount = Decimal(str(payload["amount"]))
        except (InvalidOperation, ValueError):
            return jsonify(success=False, error="ចំនួនទឹកប្រាក់មិនត្រឹមត្រូវទេ។"), 400
        if submitted_amount != details["amount"]:
            return jsonify(success=False, error="ចំនួនទឹកប្រាក់មិនត្រូវនឹងកញ្ចប់ដែលបានជ្រើសទេ។"), 400

    recent_count = Payment.query.filter(
        Payment.user_id == current_user.id,
        Payment.created_at >= utcnow() - timedelta(minutes=10),
    ).count()
    if recent_count >= 5:
        return jsonify(success=False, error="អ្នកបានបង្កើត Order ច្រើនពេក។ សូមរង់ចាំ ១០ នាទី។"), 429

    bot_username = os.getenv("TELEGRAM_BOT_USERNAME", "dwenzhuan_payment_bot").strip().lstrip("@")
    if not bot_username or len(bot_username) > 32:
        return jsonify(success=False, error="ប្រព័ន្ធ Telegram មិនទាន់កំណត់ត្រឹមត្រូវទេ។"), 503

    try:
        order = create_order(
            user_id=current_user.id,
            package=package,
            amount=details["amount"],
            duration_minutes=details["duration_minutes"],
            bank_account_name=bank_name,
        )
        telegram_link = f"https://t.me/{bot_username}?start=order_{order.order_id}"
        return jsonify(
            success=True, order_id=order.order_id, package=package,
            amount=str(details["amount"]), status="pending",
            telegram_link=telegram_link, qr_code_base64=None,
        ), 201
    except Exception:
        db.session.rollback()
        logger.exception("បង្កើត Order មិនបានសម្រេច។")
        return jsonify(success=False, error="មិនអាចបង្កើតការបញ្ជាទិញបានទេ។ សូមព្យាយាមម្ដងទៀត។"), 500


def _run_conversion(key):
    """ផ្ទៀងផ្ទាត់ឯកសារ បម្លែង និងកត់ត្រាប្រវត្តិ។"""
    tool = CONVERSIONS[key]
    if not is_unlocked(current_user.telegram_id):
        abort(403, "សោផុតកំណត់ សូមបង់ម្តងទៀត។")

    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        abort(400, "សូមជ្រើសរើសឯកសារដែលត្រូវបម្លែង។")

    original_name = uploaded.filename[:255]
    try:
        with tempfile.TemporaryDirectory(prefix="dwenzhuan-") as temporary:
            source, safe_name = save_validated_upload(
                uploaded, temporary, tool["input_type"]
            )
            output = Path(temporary) / "output"
            try:
                result = tool["converter"](str(source), str(output))
            except (ConversionError, PdfConversionError) as error:
                db.session.add(Conversion(
                    user_id=current_user.id, tool=tool["tool"],
                    filename=original_name, status="failed",
                ))
                db.session.commit()
                abort(422, str(error))
            except Exception:
                db.session.rollback()
                logger.exception("ការបម្លែង %s បរាជ័យ។", key)
                abort(422, "បម្លែងឯកសារមិនបានសម្រេច។ សូមពិនិត្យឯកសាររបស់អ្នក។")

            # Keep converted files on Railway's persistent /data volume, not /tmp.
            storage_root = Path(os.getenv("DWENZHUAN_STORAGE", "/data/dwenzhuan-artifacts"))
            storage_root.mkdir(parents=True, exist_ok=True)
            token = uuid.uuid4().hex
            stored_name = f"{token}.{tool['output_type']}"
            stored_path = storage_root / stored_name
            shutil.copy2(result, stored_path)
            try:
                editable_content = extract_text(str(stored_path), tool["output_type"])
            except Exception:
                logger.exception("មិនអាចទាញយកអត្ថបទសម្រាប់ Editor បានទេ។")
                editable_content = ""
            artifact = Artifact(
                token=token, user_id=current_user.id,
                filename=f"{Path(safe_name).stem}.{tool['output_type']}",
                output_type=tool["output_type"], file_path=str(stored_path),
                content=editable_content,
            )
            db.session.add(artifact)
            db.session.add(Conversion(
                user_id=current_user.id, tool=tool["tool"],
                filename=original_name, status="done",
            ))
            db.session.commit()
            return redirect(url_for("edit_artifact", token=token))
    except FileValidationError as error:
        db.session.add(Conversion(
            user_id=current_user.id, tool=tool["tool"],
            filename=original_name, status="failed",
        ))
        db.session.commit()
        abort(400, str(error))



@app.route("/editor/<token>", methods=["GET", "POST"])
@login_required
def edit_artifact(token):
    """Edit extracted document text in the browser and save it to persistent storage."""
    artifact = Artifact.query.filter_by(token=token, user_id=current_user.id).first_or_404()
    if request.method == "POST":
        content = request.form.get("content", "")
        if len(content) > 2_000_000:
            abort(413)
        artifact.content = content
        db.session.commit()
        return redirect(url_for("edit_artifact", token=token, saved="1"))
    return render_template("editor.html", artifact=artifact, saved=request.args.get("saved") == "1")


@app.post("/editor/<token>/export")
@login_required
def export_artifact(token):
    """Export the latest edited text in the original converted format."""
    artifact = Artifact.query.filter_by(token=token, user_id=current_user.id).first_or_404()
    output_type = artifact.output_type
    storage_root = Path(os.getenv("DWENZHUAN_STORAGE", "/data/dwenzhuan-artifacts"))
    storage_root.mkdir(parents=True, exist_ok=True)
    export_path = storage_root / f"{artifact.token}-edited.{output_type}"
    try:
        export_text(artifact.content or "", output_type, str(export_path))
    except Exception:
        logger.exception("ការនាំចេញឯកសារបរាជ័យ។")
        abort(422, "មិនអាច Export ឯកសារបានទេ។ សូមសាកល្បងម្ដងទៀត។")
    return send_file(export_path, as_attachment=True,
                     download_name=f"{Path(artifact.filename).stem}-edited.{output_type}")


@app.post("/convert/pdf-to-docx")
@login_required
def pdf_to_docx():
    return _run_conversion("pdf-to-docx")


@app.post("/convert/docx-to-pdf")
@login_required
def docx_to_pdf():
    return _run_conversion("docx-to-pdf")


@app.post("/convert/pdf-to-pptx")
@login_required
def pdf_to_pptx():
    return _run_conversion("pdf-to-pptx")


@app.post("/convert/pptx-to-pdf")
@login_required
def pptx_to_pdf():
    return _run_conversion("pptx-to-pdf")


@app.errorhandler(403)
def forbidden(error):
    return {"error": str(error.description or "សោផុតកំណត់ សូមបង់ម្តងទៀត។")}, 403


@app.errorhandler(413)
def too_large(_error):
    return {"error": "ឯកសារធំពេក។ អនុញ្ញាតអតិបរមា 50MB។"}, 413


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8080)),
        debug=app.config["DEBUG"],
    )
