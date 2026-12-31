"""Telegram Bot សម្រាប់ទទួលវិក្កយបត្រ និងអនុម័ត (python-telegram-bot v20+)"""
import asyncio
import logging
import os
import tempfile

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from sqlalchemy.exc import IntegrityError
from telegram.error import TelegramError
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)

from app import app
from bot_modules.verification import verify
from core.ocr_khmer import extract_text
from database import Payment, User, approve_order, reject_order
from extensions import db

logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)  # កុំឲ្យ token ចេញក្នុង log
log = logging.getLogger(__name__)

ADMIN_ID = int(app.config["ADMIN_CHAT_ID"] or 0)
STATUS = {"pending": "⏳ រង់ចាំ", "approved": "✅ អនុម័ត", "rejected": "❌ បដិសេធ"}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/start <order_id>"""
    message, tg_id = update.effective_message, update.effective_user.id
    if not context.args:
        await message.reply_text("សួស្ដី! សូមកម្មង់ពី website រួចចុច link ដើម្បីមកទីនេះ។\n/help")
        return
    with app.app_context():
        order = Payment.query.filter_by(order_id=context.args[0]).first()
        if not order or order.status != "pending" or order.telegram_id not in (None, tg_id):
            await message.reply_text("រក Order មិនឃើញ ឬមិនអាចប្រើបានទេ។")
            return
        user = db.session.get(User, order.user_id)
        other = User.query.filter_by(telegram_id=tg_id).first()
        if (user.telegram_id not in (None, tg_id)) or (other and other.id != user.id):
            await message.reply_text("គណនី ឬ Telegram នេះបានភ្ជាប់ជាមួយផ្សេងរួចហើយ។ សូមទាក់ទង Admin។")
            return
        order.telegram_id = tg_id
        db.session.commit()
        context.user_data["order_id"] = order.order_id
        text = (f"សូមស្វាគមន៍មកកាន់ DWENZHUAN 🙏\n\nOrder: {order.order_id}\n"
                f"ឈ្មោះគណនី: {user.username}\nPackage: {order.package}\n"
                f"ចំនួនលុយ: ${order.amount:.2f}\nរយៈពេល: {order.duration_minutes} នាទី\n\n"
                "ពិនិត្យឈ្មោះគណនីឲ្យត្រូវ រួចផ្ញើ រូបភាពវិក្កយបត្រ 📷")
    await message.reply_text(text)


async def check_receipt(context, order) -> tuple[str, bool]:
    """OCR + ផ្ទៀងផ្ទាត់។ បើបរាជ័យ ផ្ញើទៅ Admin ធម្មតា"""
    try:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "receipt.jpg")
            await (await context.bot.get_file(order.receipt_file_id)).download_to_drive(path)
            text = await asyncio.to_thread(extract_text, path)
        result = verify(text, app.config["RECEIVER_NAME"], order.amount)
    except Exception:
        log.exception("OCR បរាជ័យ")
        return "OCR: បរាជ័យ សូមពិនិត្យដោយដៃ", False
    order.ocr_text, order.ocr_confidence = text, result.confidence
    db.session.commit()
    passed, note = result.passed, f"OCR: {result.confidence}% (ឈ្មោះ {result.name_score:.0f}, លុយ {result.amount_score})"
    if result.reference:
        order.reference = result.reference
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            passed, note = False, note + "\n⚠️ លេខប្រតិបត្តិការនេះធ្លាប់ប្រើរួចហើយ!"
    return note, passed


async def receipt(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ទទួលរូបវិក្កយបត្រ ហើយផ្ញើទៅ Admin"""
    message, tg_id = update.effective_message, update.effective_user.id
    file_id = message.photo[-1].file_id  # រូបច្បាស់ជាងគេ
    with app.app_context():
        query = Payment.query.filter_by(telegram_id=tg_id, status="pending")
        current = context.user_data.get("order_id")
        order = (query.filter_by(order_id=current).first() if current
                 else query.order_by(Payment.id.desc()).first())
        if not order:
            await message.reply_text("មិនមាន Order កំពុងរង់ចាំទេ។")
            return
        if order.receipt_file_id:
            await message.reply_text("បានទទួលវិក្កយបត្ររួចហើយ សូមរង់ចាំ Admin។")
            return
        order.receipt_file_id = file_id
        db.session.commit()
        await message.reply_text("⏳ កំពុងពិនិត្យវិក្កយបត្រ...")
        note, passed = await check_receipt(context, order)
        approved = None
        if passed and app.config["AUTO_APPROVE"]:
            approved = approve_order(order.id)
        if approved:
            await message.reply_text(f"✅ បានអនុម័ត! ដោះសោរហូតដល់ {approved[1]:%d/%m/%Y %H:%M} (ម៉ោងកម្ពុជា)")
            try:
                await context.bot.send_photo(ADMIN_ID, file_id, caption=f"🤖 អនុម័តស្វ័យប្រវត្តិ\nOrder: {order.order_id}\n{note}")
            except TelegramError:
                log.exception("ជូនដំណឹង Admin មិនបាន")
            return
        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ អនុម័ត", callback_data=f"ok:{order.id}"),
            InlineKeyboardButton("❌ បដិសេធ", callback_data=f"no:{order.id}"),
        ]])
        caption = (f"វិក្កយបត្រថ្មី\nOrder: {order.order_id}\nTelegram ID: {tg_id}\n"
                   f"Package: {order.package}\nចំនួន: ${order.amount:.2f}\n{note}")
        try:
            await context.bot.send_photo(ADMIN_ID, file_id, caption=caption, reply_markup=keyboard)
        except TelegramError:
            log.exception("ផ្ញើទៅ Admin មិនបាន")
            order.receipt_file_id = None
            db.session.commit()
            await message.reply_text("មានបញ្ហា សូមផ្ញើរូបម្ដងទៀតនៅពេលក្រោយ។")
            return
    await message.reply_text("✅ បានផ្ញើទៅ Admin ហើយ សូមរង់ចាំ។")


async def decide(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin ចុចប៊ូតុង"""
    query = update.callback_query
    if query.from_user.id != ADMIN_ID:
        await query.answer("អ្នកគ្មានសិទ្ធិ។", show_alert=True)
        return
    action, payment_id = query.data.split(":")
    with app.app_context():
        if action == "ok":
            result = approve_order(int(payment_id))
        else:
            result = reject_order(int(payment_id))
    if not result:
        await query.answer("Order នេះបានដោះស្រាយរួចហើយ។", show_alert=True)
        return
    await query.answer()
    tg_id, expires = result
    if action == "ok":
        label = STATUS["approved"]
        text = f"✅ បានអនុម័ត! ដោះសោរហូតដល់ {expires:%d/%m/%Y %H:%M} (ម៉ោងកម្ពុជា)"
    else:
        label = STATUS["rejected"]
        text = "❌ វិក្កយបត្រត្រូវបានបដិសេធ។ សូមទាក់ទង Admin ឬកម្មង់ថ្មី។"
    try:
        await context.bot.send_message(tg_id, text)
    except TelegramError:
        log.exception("ផ្ញើទៅ User មិនបាន")
        label += " (ផ្ញើសារទៅ User មិនបាន)"
    await query.edit_message_caption(f"{query.message.caption}\n\n{label}")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "របៀបប្រើ៖\n1. កម្មង់ពី website\n2. ចុច link មក Bot\n3. ផ្ញើរូបវិក្កយបត្រ\n\n/myorders មើល Order")


async def my_orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    with app.app_context():
        orders = (Payment.query.filter_by(telegram_id=update.effective_user.id)
                  .order_by(Payment.id.desc()).limit(10).all())
        lines = [f"{o.order_id} | {o.package} | ${o.amount:.2f} | {STATUS[o.status]}" for o in orders]
    await update.effective_message.reply_text("\n".join(lines) or "មិនទាន់មាន Order ទេ។")


def main() -> None:
    if not app.config["BOT_TOKEN"] or not ADMIN_ID:
        raise SystemExit("សូមកំណត់ BOT_TOKEN និង ADMIN_CHAT_ID ក្នុង .env")
    bot = Application.builder().token(app.config["BOT_TOKEN"]).build()
    private = filters.ChatType.PRIVATE  # ដំណើរការតែក្នុង chat ផ្ទាល់ខ្លួន
    bot.add_handler(CommandHandler("start", start, filters=private))
    bot.add_handler(CommandHandler("help", help_command, filters=private))
    bot.add_handler(CommandHandler("myorders", my_orders, filters=private))
    bot.add_handler(MessageHandler(filters.PHOTO & private, receipt))
    bot.add_handler(CallbackQueryHandler(decide, pattern=r"^(ok|no):\d+$"))
    bot.run_polling()


if __name__ == "__main__":
    main()
