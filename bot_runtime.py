"""Telegram Bot runtime សម្រាប់ DWENZHUAN (Polling)"""
import asyncio
import logging
import os
import threading

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from database import User
from extensions import db

logger = logging.getLogger(__name__)
_bot_thread = None
_bot_lock = threading.Lock()


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ឆ្លើយតបពេលអ្នកប្រើចុច START"""
    telegram_user = update.effective_user
    with context.application.bot_data["flask_app"].app_context():
        user = User.query.filter_by(telegram_id=telegram_user.id).first()
        if user:
            message = (
                "សូមស្វាគមន៍មកកាន់ DWENZHUAN!\n"
                f"គណនី Website របស់អ្នក៖ {user.username}\n"
                "សូមប្រើ /status ដើម្បីពិនិត្យការភ្ជាប់គណនី។"
            )
        else:
            message = (
                "សូមស្វាគមន៍មកកាន់ DWENZHUAN! 👋\n\n"
                "Bot កំពុងដំណើរការ។ ដើម្បីភ្ជាប់គណនី Website សូមចូល DWENZHUAN "
                "ហើយយក Link Code របស់អ្នក បន្ទាប់មកផ្ញើ៖\n"
                "/link លេខកូដរបស់អ្នក\n\n"
                "ប្រើ /help ដើម្បីមើលជំនួយ។"
            )
    await update.effective_message.reply_text(message)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """បង្ហាញរបៀបប្រើ Bot"""
    await update.effective_message.reply_text(
        "ជំនួយ DWENZHUAN Bot\n\n"
        "/start - ចាប់ផ្ដើម Bot\n"
        "/link CODE - ភ្ជាប់គណនី Website\n"
        "/status - ពិនិត្យការភ្ជាប់គណនី\n\n"
        "សូមកុំផ្ញើពាក្យសម្ងាត់ ឬព័ត៌មានសម្ងាត់តាម Chat។"
    )


async def link_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ភ្ជាប់ Telegram ID ទៅគណនីដោយ Link Code មួយដង"""
    telegram_id = update.effective_user.id
    if not context.args:
        await update.effective_message.reply_text(
            "សូមប្រើទម្រង់៖ /link លេខកូដរបស់អ្នក"
        )
        return

    code = context.args[0].strip()
    flask_app = context.application.bot_data["flask_app"]
    with flask_app.app_context():
        existing = User.query.filter_by(telegram_id=telegram_id).first()
        if existing:
            await update.effective_message.reply_text(
                f"គណនីរបស់អ្នកបានភ្ជាប់រួចហើយ៖ {existing.username}"
            )
            return

        user = User.query.filter_by(link_code=code).first()
        if not user:
            await update.effective_message.reply_text(
                "Link Code មិនត្រឹមត្រូវ ឬត្រូវបានប្រើរួចហើយ។ សូមពិនិត្យម្ដងទៀត។"
            )
            return
        if user.telegram_id and user.telegram_id != telegram_id:
            await update.effective_message.reply_text(
                "គណនីនេះបានភ្ជាប់ Telegram ផ្សេងរួចហើយ។"
            )
            return

        user.telegram_id = telegram_id
        db.session.commit()
        username = user.username
        db.session.remove()

    await update.effective_message.reply_text(
        f"ភ្ជាប់គណនី {username} បានជោគជ័យ! ✅"
    )


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """ពិនិត្យថា Telegram បានភ្ជាប់គណនី Website ឬនៅ"""
    telegram_id = update.effective_user.id
    flask_app = context.application.bot_data["flask_app"]
    with flask_app.app_context():
        user = User.query.filter_by(telegram_id=telegram_id).first()
        username = user.username if user else None
        db.session.remove()

    if username:
        await update.effective_message.reply_text(
            f"បានភ្ជាប់គណនី DWENZHUAN៖ {username} ✅"
        )
    else:
        await update.effective_message.reply_text(
            "មិនទាន់ភ្ជាប់គណនីទេ។ សូមប្រើ /link CODE"
        )


def _run_bot(flask_app, token):
    """ដំណើរការ Telegram long polling នៅក្នុង thread ដាច់ដោយឡែក"""
    try:
        # បង្កើត Event Loop ផ្ទាល់ខ្លួន ព្រោះ Bot រត់ក្នុង thread មួយផ្សេងពី Gunicorn។
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        application = Application.builder().token(token).build()
        application.bot_data["flask_app"] = flask_app
        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("link", link_command))
        application.add_handler(CommandHandler("status", status_command))
        logger.info("DWENZHUAN Telegram Bot is starting with polling.")
        # បិទការប្រើ signal handler ព្រោះ Bot ដំណើរការនៅក្នុង thread។
        application.run_polling(stop_signals=None)
    except Exception:
        logger.exception("DWENZHUAN Telegram Bot stopped unexpectedly.")


def start_bot(flask_app):
    """ចាប់ផ្ដើម Bot តែម្តងក្នុង process នីមួយៗ"""
    global _bot_thread
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        logger.warning("BOT_TOKEN មិនទាន់បានកំណត់។ Telegram Bot មិនបានចាប់ផ្ដើមទេ។")
        return

    with _bot_lock:
        if _bot_thread and _bot_thread.is_alive():
            return
        _bot_thread = threading.Thread(
            target=_run_bot,
            args=(flask_app, token),
            name="dwenzhuan-telegram-bot",
            daemon=True,
        )
        _bot_thread.start()
