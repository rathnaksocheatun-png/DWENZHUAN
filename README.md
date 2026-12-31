# DWENZHUAN — Document Convert, Every Format

កម្មវិធីបម្លែងឯកសារ PDF និង Office សម្រាប់អ្នកប្រើភាសាខ្មែរ។

## រចនាសម្ព័ន្ធគម្រោង

បានពន្លា (extract) និងរៀបចំពីកំណែចុងក្រោយ `dwenzhuan-step8.zip`៖

- `app.py` — កម្មវិធី Flask ចម្បង (`/`, `/health`, `/dashboard`, `/tool/word`, `/tool/excel`, `/tool/ppt`, `/convert/pdf-to-docx`) និងបង្កើតតារាង DB ស្វ័យប្រវត្តិពេលចាប់ផ្ដើម។
- `auth.py` — Blueprint សម្រាប់ `/register`, `/login`, `/logout` (Flask-Login + Flask-Bcrypt + CSRFProtect)។
- `config.py` — ការកំណត់អានពី Environment Variables (`SECRET_KEY`, `BOT_TOKEN`, `ADMIN_CHAT_ID`, `DATABASE_URL`, `COOKIE_SECURE`, `FLASK_DEBUG`)។
- `database.py` — SQLAlchemy models (`User`, `Payment`, `Session`, `Conversion`) និងមុខងារគ្រប់គ្រង Order/Unlock (`create_order`, `approve_order`, `reject_order`, `is_unlocked`, `unlock_expiry`)។
- `extensions.py` — Flask extensions រួម (`db`, `bcrypt`, `csrf`, `login_manager`)។
- `migrate.py` — Script បង្កើតតារាង DB ដំបូង (`python migrate.py`)។
- `bot.py` — Telegram Bot worker សម្រាប់ទទួលវិក្កយបត្រ និងឲ្យ Admin អនុម័ត/បដិសេធ (`worker: python bot.py`)។
- `core/pdf_to_docx.py` — ម៉ូឌុលបំប្លែង PDF ទៅ Word (`.docx`)។
- `templates/` — Jinja2 templates (`base.html`, `index.html`, `dashboard.html`, `login.html`, `register.html`, `tool.html`, និង `payment_modal.html` ដែលមិនទាន់ភ្ជាប់)។
- `static/` — CSS (`static/css/style.css`) និង JavaScript (`static/js/main.js` សម្រាប់ payment modal)។
- `Dockerfile` — Python 3.11 + LibreOffice + Khmer OS fonts + Gunicorn សម្រាប់ Railway។
- `Procfile` — កំណត់ដំណើរការ `web` និង `worker`។
- `drafts/payment_backend_draft.py` — កូដ payment backend draft (រក្សាទុកសម្រាប់យោង)។
- `archive/` — ឯកសារប្រភពដើម (`dwenzhuan-skeleton.zip`, `dwenzhuan-step3.zip`, `dwenzhuan-step4.zip`, `dwenzhuan-step8.zip`, `pdf_to_docx.py`, `converters/`)។

## ការកំណត់ Environment Variables លើ Railway

- `SECRET_KEY` — សោសម្ងាត់ Flask (បានកំណត់រួច)។
- `COOKIE_SECURE=1` — បើកសុវត្ថិភាព Cookie សម្រាប់ HTTPS។
- `DATABASE_URL` — (ណែនាំ) ភ្ជាប់ Railway PostgreSQL ដើម្បីរក្សាទិន្នន័យអចិន្ត្រៃយ៍។ បើមិនទាន់ភ្ជាប់ កម្មវិធីប្រើ SQLite (`sqlite:///dwenzhuan.db`) បណ្ដោះអាសន្ន។
- `BOT_TOKEN` និង `ADMIN_CHAT_ID` — សម្រាប់ដំណើរការ Telegram Bot service ដាច់ដោយឡែក (`python bot.py`)។
