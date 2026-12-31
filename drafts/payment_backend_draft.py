# app.py
# Flask Backend សម្រាប់ទទួលការបញ្ជាទិញតាម /api/create-order
import base64
import io
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from flask import Flask, jsonify, request

# ពិនិត្យមើលថាតើមាន Library qrcode ឬអត់ (សម្រាប់បង្កើត QR នៅខាង Server)
try:
    import qrcode
    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False

app = Flask(__name__)

DB_PATH = os.environ.get("DATABASE_PATH", "app.db")
TELEGRAM_BOT_USERNAME = os.environ.get("TELEGRAM_BOT_USERNAME", "YourBotUsername")

# តារាងកញ្ចប់និងតម្លៃផ្លូវការនៅខាង Server (មិនទុកចិត្តតម្លៃផ្ញើពី Client ឡើយ)
PACKAGES = {
    "starter": {"label": "Starter", "amount": 0.24, "duration_minutes": 30},
    "standard": {"label": "Standard", "amount": 0.49, "duration_minutes": 360},
    "pro": {"label": "Pro", "amount": 0.99, "duration_minutes": 720},
}


def init_payments_table():
    """បង្កើតតារាង payments ប្រសិនបើមិនទាន់មាន"""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                bank_account_name TEXT NOT NULL,
                package_code TEXT NOT NULL,
                amount REAL NOT NULL,
                duration_minutes INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                telegram_link TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def generate_qr_base64(data: str) -> str | None:
    """បង្កើតរូបភាព QR Code ជាទម្រង់ Data URL (Base64 PNG)"""
    if not HAS_QRCODE:
        return None
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=8,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1E40AF", back_color="#FFFFFF")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{encoded}"


@app.route("/api/create-order", methods=["POST"])
def create_order():
    """បង្កើតការបញ្ជាទិញថ្មី រក្សាទុកក្នុងតារាង payments (pending) និងត្រឡប់ telegram_link"""
    payload = request.get_json(silent=True) or {}

    bank_account_name = str(payload.get("bank_account_name", "")).strip()
    package_code = str(payload.get("package", "")).strip().lower()

    # ផ្ទៀងផ្ទាត់ឈ្មោះគណនីធនាគារ
    if not bank_account_name:
        return jsonify({"success": False, "error": "សូមបញ្ចូលឈ្មោះគណនីធនាគារ។"}), 400
    if len(bank_account_name) > 100:
        return jsonify({"success": False, "error": "ឈ្មោះគណនីធនាគារវែងពេក (អតិបរមា ១០០ តួអក្សរ)។"}), 400

    # ផ្ទៀងផ្ទាត់កញ្ចប់
    package_info = PACKAGES.get(package_code)
    if not package_info:
        return jsonify({"success": False, "error": "កញ្ចប់ដែលបានជ្រើសមិនត្រឹមត្រូវទេ។"}), 400

    # ប្រើតម្លៃនិងរយៈពេលពី Server ផ្ទាល់
    amount = package_info["amount"]
    duration_minutes = package_info["duration_minutes"]

    # បង្កើត Order ID ជា UUID
    order_id = str(uuid.uuid4())
    telegram_link = f"https://t.me/{TELEGRAM_BOT_USERNAME}?start=order_{order_id}"
    created_at = datetime.now(timezone.utc).isoformat()

    # រក្សាទុកចូល Database ជាមួយស្ថានភាព pending
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                INSERT INTO payments (
                    order_id, bank_account_name, package_code,
                    amount, duration_minutes, status, telegram_link, created_at
                )
                VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)
                """,
                (
                    order_id,
                    bank_account_name,
                    package_code,
                    amount,
                    duration_minutes,
                    telegram_link,
                    created_at,
                ),
            )
            conn.commit()
    except sqlite3.Error:
        return jsonify({"success": False, "error": "មិនអាចរក្សាទុកទិន្នន័យការបញ្ជាទិញបានទេ។"}), 500

    # បង្កើត QR Code នៃ Telegram Link (បើមានកញ្ចប់ qrcode)
    qr_code_base64 = generate_qr_base64(telegram_link)

    return jsonify(
        {
            "success": True,
            "order_id": order_id,
            "package": package_code,
            "amount": amount,
            "status": "pending",
            "telegram_link": telegram_link,
            "qr_code_base64": qr_code_base64,
        }
    ), 201


if __name__ == "__main__":
    init_payments_table()
    app.run(debug=True)