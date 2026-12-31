"""Telegram Bot runtime សម្រាប់ DWENZHUAN: Order, receipt និង Admin approval."""
import asyncio
import logging
import os
import threading

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application, CallbackQueryHandler, CommandHandler, ContextTypes,
    MessageHandler, filters,
)

from database import Payment, User, approve_order, reject_order, unlock_expiry
from extensions import db

logger = logging.getLogger(__name__)
_bot_thread = None
_bot_lock = threading.Lock()


def _admin_user_ids():
    raw = os.getenv("ADMIN_IDS", "")
    values = {item.strip() for item in raw.split(",") if item.strip()}
    chat_id = os.getenv("ADMIN_CHAT_ID", "").strip()
    if chat_id and not chat_id.startswith("-"):
        values.add(chat_id)
    return values


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_user = update.effective_user
    flask_app = context.application.bot_data["flask_app"]
    args = context.args or []
    selected_order_id = None
    if args and args[0].startswith("order_"):
        order_id = args[0][6:]
        with flask_app.app_context():
            order = Payment.query.filter_by(order_id=order_id, status="pending").first()
            if not order:
                message = "រកមិនឃើញ Order ឬ Order នេះមិនស្ថិតក្នុងស្ថានភាពរង់ចាំទេ។"
            else:
                account = db.session.get(User, order.user_id)
                other_account = User.query.filter_by(telegram_id=telegram_user.id).first()
                if account.telegram_id and account.telegram_id != telegram_user.id:
                    message = "គណនី Website នេះបានភ្ជាប់ Telegram ផ្សេងរួចហើយ។ សូមទាក់ទង Admin។"
                elif other_account and other_account.id != account.id:
                    message = "Telegram នេះបានភ្ជាប់ជាមួយគណនី Website ផ្សេងរួចហើយ។ សូមទាក់ទង Admin។"
                else:
                    order.telegram_id = telegram_user.id
                    db.session.commit()
                    selected_order_id = order.order_id
                    message = (
                        f"បានភ្ជាប់ Order #{order.order_id} ជាមួយ Telegram របស់អ្នក។\n"
                        f"កញ្ចប់៖ {order.package} | តម្លៃ៖ ${order.amount}\n"
                        f"ឈ្មោះគណនីដែលបានបញ្ចូល៖ {order.bank_account_name or 'មិនបានបញ្ចូល'}\n"
                        "សូមស្កេន KHQR នៅលើ Website ហើយផ្ញើរូបបង្កាន់ដៃនៅក្នុង Chat នេះ។"
                    )
            db.session.remove()
        if selected_order_id:
            context.user_data["order_id"] = selected_order_id
        await update.effective_message.reply_text(message)
        return

    with flask_app.app_context():
        user = User.query.filter_by(telegram_id=telegram_user.id).first()
        username = user.username if user else None
        db.session.remove()
    if username:
        message = f"សូមស្វាគមន៍មកកាន់ DWENZHUAN! គណនី Website៖ {username}\nប្រើ /status ដើម្បីពិនិត្យស្ថានភាព។"
    else:
        message = (
            "សូមស្វាគមន៍មកកាន់ DWENZHUAN! 👋\n"
            "សូមបើក Telegram តាមតំណ Order ពី Website ដើម្បីភ្ជាប់ការទូទាត់។\n"
            "ប្រើ /help ដើម្បីមើលជំនួយ។"
        )
    await update.effective_message.reply_text(message)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "ជំនួយ DWENZHUAN Bot\n\n"
        "• បើកតំណ Telegram ពី Order នៅ Website\n"
        "• ផ្ញើរូបបង្កាន់ដៃ KHQR នៅក្នុង Chat នេះ\n"
        "/status - ពិនិត្យស្ថានភាពគណនី\n"
        "សូមកុំផ្ញើពាក្យសម្ងាត់ ឬ Bot Token។"
    )


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_user.id
    flask_app = context.application.bot_data["flask_app"]
    with flask_app.app_context():
        user = User.query.filter_by(telegram_id=telegram_id).first()
        expiry = unlock_expiry(telegram_id)
        username = user.username if user else None
        db.session.remove()
    if expiry:
        await update.effective_message.reply_text(
            f"គណនី {username or ''} កំពុងដោះសោ។ ផុតកំណត់ (UTC)៖ {expiry:%Y-%m-%d %H:%M}"
        )
    elif username:
        await update.effective_message.reply_text(f"គណនី {username} បានភ្ជាប់ហើយ ប៉ុន្តែមិនមានម៉ោងដោះសោសកម្មទេ។")
    else:
        await update.effective_message.reply_text("មិនទាន់មាន Order ភ្ជាប់ទេ។ សូមបង្កើត Order នៅ Website។")


async def receipt_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_user.id
    flask_app = context.application.bot_data["flask_app"]
    photo = update.effective_message.photo[-1]
    if update.effective_chat.type != "private":
        await update.effective_message.reply_text("សូមផ្ញើបង្កាន់ដៃក្នុង Chat ផ្ទាល់ខ្លួនជាមួយ DWENZHUAN Bot ប៉ុណ្ណោះ។")
        return

    with flask_app.app_context():
        selected_order_id = context.user_data.get("order_id")
        pending_query = Payment.query.filter_by(telegram_id=telegram_id, status="pending")
        if selected_order_id:
            order = pending_query.filter_by(order_id=selected_order_id).first()
        else:
            pending_orders = pending_query.order_by(Payment.created_at.desc()).limit(2).all()
            order = pending_orders[0] if len(pending_orders) == 1 else None
        if not order:
            db.session.remove()
            await update.effective_message.reply_text(
                "មិនអាចជ្រើស Order បានទេ។ សូមបើកតំណ Telegram របស់ Order ដែលអ្នកចង់ផ្ញើបង្កាន់ដៃម្ដងទៀត។"
            )
            return
        if order.receipt_file_id:
            db.session.remove()
            await update.effective_message.reply_text(
                "បានទទួលបង្កាន់ដៃសម្រាប់ Order នេះរួចហើយ។ សូមរង់ចាំ Admin ពិនិត្យ។"
            )
            return
        order.receipt_file_id = photo.file_id
        order_id = order.order_id
        amount = str(order.amount)
        package = order.package
        bank_account_name = order.bank_account_name or "មិនបានបញ្ចូល"
        db.session.commit()
        db.session.remove()

    admin_chat_id = os.getenv("ADMIN_CHAT_ID", "").strip()
    if not admin_chat_id:
        with flask_app.app_context():
            pending = Payment.query.filter_by(order_id=order_id, status="pending").first()
            if pending and pending.receipt_file_id == photo.file_id:
                pending.receipt_file_id = None
                db.session.commit()
            db.session.remove()
        await update.effective_message.reply_text(
            "ប្រព័ន្ធមិនទាន់កំណត់ Admin Chat ទេ។ សូមទាក់ទង Admin ហើយផ្ញើបង្កាន់ដៃម្ដងទៀតក្រោយកំណត់រួច។"
        )
        logger.warning("ADMIN_CHAT_ID is not configured; receipt %s was not queued.", order_id)
        return

    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("អនុម័ត", callback_data=f"pay:approve:{order_id}"),
        InlineKeyboardButton("បដិសេធ", callback_data=f"pay:reject:{order_id}"),
    ]])
    caption = (f"ការពិនិត្យការទូទាត់ DWENZHUAN\nលេខ Order៖ {order_id}\n"
               f"កញ្ចប់៖ {package}\nចំនួនទឹកប្រាក់៖ ${amount}\n"
               f"ឈ្មោះគណនី៖ {bank_account_name}\nTelegram ID៖ {telegram_id}")
    try:
        await context.bot.send_photo(
            chat_id=admin_chat_id, photo=photo.file_id, caption=caption, reply_markup=keyboard
        )
    except Exception:
        logger.exception("Failed to forward receipt for order %s to Admin.", order_id)
        with flask_app.app_context():
            failed_order = Payment.query.filter_by(order_id=order_id, status="pending").first()
            if failed_order and failed_order.receipt_file_id == photo.file_id:
                failed_order.receipt_file_id = None
                db.session.commit()
            db.session.remove()
        await update.effective_message.reply_text(
            "មិនអាចបញ្ជូនបង្កាន់ដៃទៅ Admin បានទេ។ សូមពិនិត្យការកំណត់ Admin ហើយផ្ញើម្ដងទៀត។"
        )
        return
    await update.effective_message.reply_text(
        f"បានទទួលបង្កាន់ដៃសម្រាប់ Order #{order_id}។ កំពុងរង់ចាំ Admin ពិនិត្យ។"
    )


async def review_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    allowed = _admin_user_ids()
    if str(query.from_user.id) not in allowed:
        await query.answer("គ្មានសិទ្ធិ Admin ទេ។", show_alert=True)
        return

    parts = (query.data or "").split(":")
    if len(parts) != 3:
        await query.answer("ទិន្នន័យមិនត្រឹមត្រូវ។", show_alert=True)
        return
    action, order_id = parts[1], parts[2]
    if action not in {"approve", "reject"}:
        await query.answer("សកម្មភាពមិនត្រឹមត្រូវ។", show_alert=True)
        return
    await query.answer()
    flask_app = context.application.bot_data["flask_app"]
    with flask_app.app_context():
        order = Payment.query.filter_by(order_id=order_id).first()
        if not order or order.status != "pending" or not order.telegram_id:
            db.session.remove()
            await query.edit_message_caption(caption=f"Order {order_id}: មិនអាចដំណើរការបាន (បានបិទ ឬមិនត្រឹមត្រូវ)។")
            return
        telegram_id = order.telegram_id
        payment_id = order.id
        if action == "approve":
            result = approve_order(payment_id)
        elif action == "reject":
            result = reject_order(payment_id)
        else:
            db.session.remove()
            return
        db.session.remove()

    if not result:
        await query.edit_message_caption(caption=f"Order {order_id}: បានដំណើរការរួចហើយ។")
        return
    if action == "approve":
        await context.bot.send_message(
            chat_id=telegram_id,
            text=f"ការទូទាត់ Order #{order_id} ត្រូវបានអនុម័ត! ✅\nគណនីរបស់អ្នកត្រូវបានដោះសោ។"
        )
        await query.edit_message_caption(caption=f"Order {order_id}: APPROVED ✅")
    else:
        await context.bot.send_message(
            chat_id=telegram_id,
            text=f"ការទូទាត់ Order #{order_id} មិនត្រូវបានអនុម័តទេ។ សូមពិនិត្យបង្កាន់ដៃ ហើយទាក់ទង Admin។"
        )
        await query.edit_message_caption(caption=f"Order {order_id}: REJECTED")


def _run_bot(flask_app, token):
    # Railway may briefly fail to establish an outbound TLS connection to
    # api.telegram.org during startup. Keep retrying instead of letting the
    # daemon thread exit permanently after the first bootstrap failure.
    while True:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            application = Application.builder().token(token).build()
            application.bot_data["flask_app"] = flask_app
            application.add_handler(CommandHandler("start", start_command))
            application.add_handler(CommandHandler("help", help_command))
            application.add_handler(CommandHandler("status", status_command))
            application.add_handler(MessageHandler(filters.PHOTO, receipt_photo))
            application.add_handler(CallbackQueryHandler(review_payment, pattern=r"^pay:(approve|reject):"))
            logger.info("DWENZHUAN Telegram Bot polling is starting.")
            # -1 means retry bootstrap/network failures indefinitely.
            application.run_polling(stop_signals=None, bootstrap_retries=-1)
        except Exception:
            logger.exception("DWENZHUAN Telegram Bot stopped unexpectedly; retrying in 15 seconds.")
        finally:
            if not loop.is_closed():
                loop.close()
            asyncio.set_event_loop(None)
        import time
        time.sleep(15)


def start_bot(flask_app):
    global _bot_thread
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        logger.warning("BOT_TOKEN is not configured; Telegram Bot was not started.")
        return
    # httpx logs request URLs containing bot tokens; suppress them to protect credentials.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.WARNING)
    with _bot_lock:
        if _bot_thread and _bot_thread.is_alive():
            return
        _bot_thread = threading.Thread(
            target=_run_bot, args=(flask_app, token),
            name="dwenzhuan-telegram-bot", daemon=True,
        )
        _bot_thread.start()
