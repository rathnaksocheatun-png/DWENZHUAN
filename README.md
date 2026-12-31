# DWENZHUAN — Document Convert, Every Format

DWENZHUAN ជា Web Application ប្រើ Flask សម្រាប់គ្រប់គ្រងគណនី កម្មង់កញ្ចប់ប្រើប្រាស់ និងបម្លែងឯកសារ PDF/Word/PowerPoint។

> ស្ថានភាពកូដក្នុង PR នេះ៖ PDF → DOCX, DOCX → PDF, PPTX → PDF និង PDF → PPTX មាន converter និង Flask route។ PDF → PPTX បង្កើត Text Box ដែលអាចកែអត្ថបទបាន និងរក្សារូបភាពជារូបភាព PowerPoint; layout អាចខុសពី PDF ដើម ហើយមិនធានាថាតារាង/គំនូរវ៉ិចទ័រទាំងអស់កែបានដាច់ដោយឡែក។

## ១. តម្រូវការមុនដំឡើង
- Python 3.11 និង Git
- PostgreSQL សម្រាប់ Production; SQLite សម្រាប់ local test
- Telegram Bot token ពី @BotFather សម្រាប់ Payment flow
- Dockerfile ដំឡើង LibreOffice និង Khmer OS fonts សម្រាប់ Railway

## ២. ដំឡើង Local

```bash
git clone https://github.com/rathnaksocheatun-png/DWENZHUAN.git
cd DWENZHUAN
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Windows PowerShell ប្រើ .venv\\Scripts\\Activate.ps1 ជំនួស source។ បង្កើត .env ពី .env.example រួចកំណត់តម្លៃចាំបាច់។ បន្ទាប់មក៖

```bash
python migrate.py
python app.py
```

បើក http://127.0.0.1:8080។ Local mode មិនចាប់ផ្ដើម Telegram Bot ដោយស្វ័យប្រវត្តិទេ លុះត្រាតែ RAILWAY_ENVIRONMENT មានតម្លៃ។

## ៣. Environment Variables

| ឈ្មោះ | ចាំបាច់ | អត្ថន័យ |
|---|---|---|
| SECRET_KEY | Production | សោ Flask session/CSRF; ត្រូវចៃដន្យ និងសម្ងាត់ |
| DATABASE_URL | ណែនាំ | PostgreSQL URL; default SQLite |
| BOT_TOKEN | Bot | Token ពី @BotFather |
| ADMIN_CHAT_ID | Bot | Chat ID សម្រាប់ទទួលបង្កាន់ដៃ |
| ADMIN_IDS | Bot Admin | Telegram User IDs ដែលអាច Approve/Reject; ច្រើន ID បំបែកដោយ comma |
| TELEGRAM_BOT_USERNAME | អត់ | Username គ្មាន @; default dwenzhuan_payment_bot |
| COOKIE_SECURE | ណែនាំ | ដាក់ 1 សម្រាប់ HTTPS |
| FLASK_DEBUG | ទេ | ដាក់ 1 សម្រាប់ local debugging ប៉ុណ្ណោះ |
| PORT | Host | Port របស់ Gunicorn; default 8080 |
| RAILWAY_ENVIRONMENT | Railway | Railway កំណត់ស្វ័យប្រវត្តិ ហើយ app ប្រើវាដើម្បីចាប់ផ្ដើម Bot runtime |

កុំ Commit .env ឬផ្ញើ BOT_TOKEN, Password, Database URL ពេញលេញ និង Secret Key ទៅអ្នកដទៃ។ បើ Token លេចធ្លាយ ត្រូវប្ដូរតាម BotFather។

## ៤. Packages

| Package | តម្លៃ | រយៈពេល |
|---|---:|---:|
| starter | $0.24 | 30 នាទី |
| standard | $0.49 | 6 ម៉ោង |
| pro | $0.99 | 12 ម៉ោង |

តម្លៃ និងរយៈពេលកំណត់នៅ Server ក្នុង app.py។ API create-order បច្ចុប្បន្នត្រឡប់ qr_code_base64 = null; KHQR image generation មិនទាន់ភ្ជាប់តាម endpoint នេះ។ Admin ត្រូវពិនិត្យបង្កាន់ដៃដោយដៃ; OCR មិនមែនជាភស្តុតាងទូទាត់ទេ។

## ៥. រចនាសម្ព័ន្ធសំខាន់
- app.py — Flask app និង routes
- auth.py — Register/Login/Logout
- config.py — Environment configuration
- database.py — SQLAlchemy models និង Order/Unlock logic
- bot_runtime.py — Telegram polling runtime ដែល app.py ចាប់ផ្ដើមលើ Railway
- core/pdf_to_docx.py — PDF → DOCX\n- core/docx_to_pdf.py និង core/pptx_to_pdf.py — Office → PDF តាម LibreOffice\n- core/pdf_to_pptx.py — PDF → PPTX ដោយ Text Box ដែលអាចកែបាន
- extensions.py — Flask extensions
- templates/ និង static/ — UI
- Dockerfile — Python 3.11, LibreOffice packages, Khmer OS fonts និង Gunicorn

## ៦. Deploy លើ Railway
1. បើក Railway Project: https://railway.com/project/0542c566-9690-45da-bc60-767de7f19156
2. ភ្ជាប់ Repository rathnaksocheatun-png/DWENZHUAN និង branch main។
3. ប្រើ Dockerfile ដែលមានស្រាប់។
4. Service → Variables បន្ថែម SECRET_KEY, DATABASE_URL, BOT_TOKEN, ADMIN_CHAT_ID, ADMIN_IDS, TELEGRAM_BOT_USERNAME, COOKIE_SECURE=1 និង FLASK_DEBUG=0។
5. ភ្ជាប់ PostgreSQL សម្រាប់ទិន្នន័យ Production។ កុំទុកចិត្ត SQLite ក្នុង container ជា persistent storage។
6. Deploy រួចពិនិត្យ /health និង Railway Logs។
7. សាកល្បង Bot commands /start, /help និង /status។

ចំណាំ៖ app.py ហៅ start_bot(app) នៅពេល RAILWAY_ENVIRONMENT មានតម្លៃ។ ដូច្នេះ Bot polling ដំណើរការក្នុង Web service process។ bot.py និង Procfile worker ជា legacy implementation; កុំបើក worker នោះជាមួយ bot_runtime.py ដោយមិនបានរៀបចំជាមុន ព្រោះមិនគួរមាន pollers ពីរប្រើ token តែមួយ។

## ៧. Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

Tests ដែលបង្ហាញ SKIPPED ព្រោះ module មិនទាន់មាន មិនមែនជាការធានាថាមុខងារនោះដំណើរការទេ។ ពិនិត្យ GitHub Actions មុន Merge។

## ៨. ឯកសារផ្សេង
- API.md — Flask routes និង API contract
- BOT.md — Telegram commands និង Admin flow
- DB.md — Database schema និង migration
- CHANGELOG.md — ប្រវត្តិការផ្លាស់ប្ដូរ
