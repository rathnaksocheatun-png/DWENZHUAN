# DWENZHUAN — Document Convert, Every Format

DWENZHUAN ជា Web Application ប្រើ Flask សម្រាប់បម្លែងឯកសារ PDF, Word និង PowerPoint។ UI ជាភាសាខ្មែរ ហើយការប្រើប្រាស់ឧបករណ៍ត្រូវការ Login និង Unlock។

## ១. មុខងារបម្លែង

- PDF → DOCX: ប្រើ Google Cloud Vision AI OCR លើរាល់ទំព័រ ដោយកំណត់ភាសា Khmer (km) និង English (en) រួចបង្កើត Word ដែលអាចកែបាន។
- DOCX → PDF: LibreOffice headless។
- PDF → PPTX: អត្ថបទក្លាយជា Text Box ដែលអាចកែបាន និងរូបភាពក្លាយជា Picture Shapes។
- PPTX → PDF: LibreOffice headless។

ចំណាំ៖ PDF និង Office មានរបៀបរៀបចំប្លង់ខុសគ្នា។ មិនអាចធានាថាឯកសារស្មុគស្មាញទាំងអស់រក្សា layout 100% ឬបម្លែងតារាង/វ៉ិចទ័រទៅជាធាតុដាច់ដោយឡែកដែលអាចកែបានទាំងស្រុងទេ។

## ២. តម្រូវការមុនដំឡើង
- Python 3.11
- LibreOffice Writer/Impress និង Khmer OS fonts
- libmagic
- SQLite សម្រាប់ local; Production ត្រូវមាន Persistent Volume ឬ PostgreSQL
- Telegram Bot token និង Admin configuration សម្រាប់ Payment flow

## ៣. Local setup

```bash
git clone https://github.com/rathnaksocheatun-png/DWENZHUAN.git
cd DWENZHUAN
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
python app.py
```

បើក `http://127.0.0.1:8080`។ Local mode មិនចាប់ផ្ដើម Bot ដោយស្វ័យប្រវត្តិទេ លុះត្រាតែមាន `RAILWAY_ENVIRONMENT`។

## ៤. Environment Variables

| ឈ្មោះ | អត្ថន័យ |
|---|---|
| SECRET_KEY | សោ Flask session/CSRF; ត្រូវមានតម្លៃចៃដន្យ និងសម្ងាត់ |
| DATABASE_URL | SQLite URL ឬ PostgreSQL URL |
| BOT_TOKEN | Token របស់ Telegram Bot |
| ADMIN_CHAT_ID | Chat ID សម្រាប់ទទួលបង្កាន់ដៃ |
| ADMIN_IDS | Telegram User ID របស់ Admin; ច្រើន ID បំបែកដោយ comma |
| TELEGRAM_BOT_USERNAME | Username របស់ Bot ដោយគ្មាន @ |
| COOKIE_SECURE | ដាក់ 1 នៅ HTTPS |
| FLASK_DEBUG | ដាក់ 0 នៅ Production |
| PORT | Railway កំណត់ដោយស្វ័យប្រវត្តិ |
| RAILWAY_ENVIRONMENT | Railway កំណត់ដោយស្វ័យប្រវត្តិ ហើយ app ប្រើសម្រាប់ចាប់ផ្ដើម Bot |\n| VISION_API_KEY | Google Cloud Vision API key សម្រាប់ AI OCR PDF → Word; រក្សាទុកជា Secret នៅ Railway |\n| PDF_OCR_MAX_PAGES | ចំនួនទំព័រអតិបរមាក្នុង PDF មួយ (លំនាំដើម 200) ដើម្បីគ្រប់គ្រងការចំណាយ |

កុំ Commit `.env` ឬផ្ញើ Token, Password, Database URL និង Secret Key ទៅអ្នកដទៃ។

## ៥. Payment packages

| Package | តម្លៃ | រយៈពេល |
|---|---:|---:|
| starter | $0.24 | 30 នាទី |
| standard | $0.49 | 6 ម៉ោង |
| pro | $0.99 | 12 ម៉ោង |

តម្លៃកំណត់នៅ Server។ Order រក្សាឈ្មោះគណនីធនាគារដែលអ្នកប្រើបញ្ចូល។ Bot បញ្ជូនបង្កាន់ដៃទៅ Admin សម្រាប់ពិនិត្យដោយដៃ។ OCR មិនត្រូវប្រើជាភស្តុតាងទូទាត់ ឬអនុម័តស្វ័យប្រវត្តិទេ។

## ៦. រចនាសម្ព័ន្ធសំខាន់
- `app.py` — Flask routes, payment order និង conversion endpoints
- `auth.py` — Register/Login/Logout
- `config.py` — Environment configuration
- `database.py` — SQLAlchemy models, expiry និង additive schema migration
- `bot_runtime.py` — Telegram polling ក្នុង Thread របស់ Web Service
- `core/detector.py` — magic MIME, PDF signature និង OOXML validation
- `core/pdf_to_docx.py` — PDF → DOCX
- `core/docx_to_pdf.py`, `core/pptx_to_pdf.py` — LibreOffice conversion
- `core/pdf_to_pptx.py` — editable text boxes និង picture shapes
- `templates/`, `static/` — Khmer UI និង JavaScript

## ៧. Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

Tests ដែល SKIPPED ព្រោះ module មិនទាន់មាន មិនមែនជាការធានាថាមុខងារនោះដំណើរការទេ។

## ៨. Railway deployment

1. បើក [Railway Project](https://railway.com/project/0542c566-9690-45da-bc60-767de7f19156)។
2. ភ្ជាប់ Repository `rathnaksocheatun-png/DWENZHUAN`, branch `main` និង Dockerfile។
3. កំណត់ Variables: `SECRET_KEY`, `BOT_TOKEN`, `ADMIN_CHAT_ID`, `ADMIN_IDS`, `TELEGRAM_BOT_USERNAME`, `DATABASE_URL`, `COOKIE_SECURE=1`, `FLASK_DEBUG=0`។
4. ប្រសិនបើប្រើ SQLite ត្រូវភ្ជាប់ Railway Persistent Volume នៅ `/data` ហើយកំណត់ `DATABASE_URL=sqlite:////data/dwenzhuan.db`។ បើមិនដូច្នោះទេ DB ក្នុង Container មិនមានការធានាថារក្សាទុកឆ្លង Deploy ទេ។
5. Dockerfile ប្រើ Gunicorn worker 1 និង timeout 600 វិនាទី។ Procfile ក៏មាន Web process តែមួយ; កុំបើក Bot worker ដាច់ដោយឡែក។
6. Healthcheck path គឺ `/health`។ ត្រូវបាន HTTP 200 នៅពេល Database អាចឆ្លើយតប។
7. Bot ត្រូវមាន BOT_TOKEN និង ADMIN_CHAT_ID។ ADMIN_IDS ត្រូវមាន Telegram numeric ID របស់អ្នកដែលចុច Approve/Reject។

## ៩. KHQR image

រូប KHQR ពិតមិនត្រូវបានបង្កើតជារូបក្លែងក្លាយទេ។ ដាក់រូប Merchant KHQR ដែលបានបញ្ជាក់ក្នុង `static/images/khqr.png`។ បើមិនទាន់មាន រូបភាពនឹងបង្ហាញសារជំនួស។

## ១០. AI OCR សម្រាប់ PDF → Word

- រាល់ទំព័រនៃ PDF ត្រូវ render ជារូបភាព ហើយផ្ញើទៅ Google Cloud Vision `DOCUMENT_TEXT_DETECTION` ដោយ language hints `km` និង `en`។
- API key ត្រូវដាក់ជា `VISION_API_KEY` នៅ Railway Variables ឬ `.env` ក្នុង local development; កុំ Commit key ទៅ GitHub។
- កំណត់អតិបរមាលំនាំដើម 200 ទំព័រក្នុងឯកសារមួយ (`PDF_OCR_MAX_PAGES`) ដើម្បីគ្រប់គ្រងថ្លៃ។
- Google Cloud Vision បង្ហាញ 1,000 units ដំបូងក្នុងមួយខែឥតគិតថ្លៃសម្រាប់ OCR; បន្ទាប់មកតម្លៃ Document Text Detection បច្ចុប្បន្នគឺ $1.50 ក្នុង 1,000 units។ PDF គិតមួយទំព័រជា 1 unit។ សូមពិនិត្យតម្លៃបច្ចុប្បន្នមុនប្រើប្រាស់ពិត។
- OCR ជួយស្គាល់អក្សរខ្មែរ ប៉ុន្តែមិនធានាថា 100% ត្រឹមត្រូវ ឬរក្សាទម្រង់ PDF ទាំងអស់ទេ។ តារាង/columns និង layout ស្មុគស្មាញត្រូវពិនិត្យក្នុង Editor មុន Export។
- API OCR មិនប្រើ AI ដើម្បីសរសេរឡើងវិញ ឬបង្កើតព័ត៌មានថ្មីទេ; វាប្រើអត្ថបទ OCR ដែលបានទទួលដើម្បីកាត់បន្ថយការបំភាន់។
