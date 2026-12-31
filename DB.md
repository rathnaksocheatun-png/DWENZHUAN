# Database Documentation

ប្រើ Flask-SQLAlchemy។ ពេលវេលារក្សាទុកជា UTC ដោយ `utcnow()`។

## ១. Tables

### users
- `id`: Primary Key
- `username`: Unique, Not Null
- `password_hash`: Flask-Bcrypt hash
- `telegram_id`: Unique, Nullable
- `link_code`: Unique random code
- `created_at`: UTC timestamp

### payments
- `id`: Primary Key
- `order_id`: UUID hex 32 តួ, Unique
- `user_id`: FK users.id
- `telegram_id`: Telegram ID ក្រោយ /start
- `package`, `duration_minutes`, `amount`: កញ្ចប់ និងតម្លៃដែល Server កំណត់
- `bank_account_name`: ឈ្មោះគណនីដែលអ្នកប្រើបញ្ចូល
- `receipt_file_id`: Telegram file ID
- `ocr_text`, `ocr_confidence`: fields សម្រាប់ការរួមបញ្ចូល OCR នៅពេលក្រោយ
- `reference`: លេខប្រតិបត្តិការ
- `status`: pending/approved/rejected
- `created_at`, `verified_at`, `expires_at`: ពេលវេលា UTC
- `notes`: កំណត់ចំណាំ Admin

### sessions
- `id`: Primary Key
- `telegram_id`: Telegram ID
- `payment_id`: FK payments.id, Unique
- `is_unlocked`: ស្ថានភាពសោ
- `package`, `unlocked_at`, `expires_at`, `last_check`, `created_at`: ប្រវត្តិសម័យ

### conversions
- `id`: Primary Key
- `user_id`: FK users.id
- `tool`: pdf_docx/docx_pdf/pdf_ppt/ppt_pdf
- `filename`: ឈ្មោះឯកសារដើម
- `status`: done/failed
- `created_at`: UTC timestamp

## ២. Unlock logic
- `create_order()` បង្កើត Payment pending។
- `approve_order()` ប្តូរ pending → approved និងបង្កើត Session ក្នុង transaction តែមួយ។
- `reject_order()` ប្តូរ pending → rejected។
- `unlock_expiry()` មិនរាប់ Session ដែលផុតកំណត់ ហើយកំណត់ `is_unlocked=false`។
- រាល់ conversion endpoint ពិនិត្យ Unlock ម្តងទៀតនៅ Server។

## ៣. Migration
`db.create_all()` មិនកែ Table ចាស់ទេ។ `migrate_schema()` បន្ថែម column ថ្មីដែលខ្វះក្នុង payments និង sessions ដោយមិនលុបទិន្នន័យចាស់។ វាមិនជំនួស Alembic សម្រាប់ការផ្លាស់ប្តូរ constraint/index ធំៗទេ។

មុន schema change ត្រូវ Backup Database និងសាកល្បងលើ staging។ SQLite Production ត្រូវភ្ជាប់ Persistent Volume; បើមិនដូច្នោះទេ filesystem ក្នុង Container អាចបាត់ទិន្នន័យនៅ Deploy ថ្មី។
