# Database Documentation

ប្រើ Flask-SQLAlchemy និង SQLAlchemy models ក្នុង database.py។ ពេលវេលារក្សាទុកជា UTC (datetime naive ដែលបង្កើតដោយ utcnow())។

## ១. Tables

### users
| Column | Type | Constraint | អត្ថន័យ |
|---|---|---|---|
| id | Integer | Primary Key | User ID |
| username | String(32) | Unique, Not Null | ឈ្មោះចូល |
| password_hash | String(128) | Not Null | Password hash ពី Flask-Bcrypt |
| telegram_id | BigInteger | Unique, Nullable | Telegram User ID |
| link_code | String(32) | Unique, generated | Link code ចៃដន្យ |
| created_at | DateTime | UTC default, Not Null | ពេលបង្កើត |

### payments
| Column | Type | Constraint | អត្ថន័យ |
|---|---|---|---|
| id | Integer | Primary Key | Internal ID |
| order_id | String(32) | Unique, Not Null, random default | Public Order ID |
| user_id | Integer | FK users.id, Not Null | ម្ចាស់ Order |
| telegram_id | BigInteger | Indexed, Nullable | Telegram ID ពេលភ្ជាប់ |
| package | String(50) | Not Null | starter/standard/pro |
| duration_minutes | Integer | Not Null | រយៈពេល Unlock |
| receipt_file_id | String(255) | Nullable | Telegram file_id |
| amount | Numeric(10,2) | Not Null | តម្លៃ |
| reference | String(100) | Unique, Nullable | លេខប្រតិបត្តិការ |
| status | String(10) | Not Null, default pending | pending/approved/rejected |
| created_at | DateTime | UTC default, Not Null | ពេលបង្កើត |

### sessions
| Column | Type | Constraint | អត្ថន័យ |
|---|---|---|---|
| id | Integer | Primary Key | Session ID |
| telegram_id | BigInteger | Indexed, Not Null | Telegram ID |
| payment_id | Integer | FK payments.id, Unique, Nullable | Payment ដែលផ្ដល់សិទ្ធិ |
| is_unlocked | Boolean | Not Null, default true | ស្ថានភាព Unlock |
| expires_at | DateTime | Not Null | ពេលផុតកំណត់ UTC |
| created_at | DateTime | UTC default, Not Null | ពេលបង្កើត |

### conversions
| Column | Type | Constraint | អត្ថន័យ |
|---|---|---|---|
| id | Integer | Primary Key | Conversion ID |
| user_id | Integer | FK users.id, Indexed, Not Null | ម្ចាស់ |
| tool | String(10) | Not Null | word/excel/ppt |
| filename | String(255) | Not Null | ឈ្មោះឯកសារ |
| status | String(10) | Not Null, default done | done/failed |
| created_at | DateTime | UTC default, Not Null | ពេលបម្លែង |

## ២. Logic
- users.id ត្រូវបានយោងដោយ payments.user_id និង conversions.user_id។
- payments.id ត្រូវបានយោងដោយ sessions.payment_id។
- User.telegram_id និង Payment.order_id មាន Unique constraints។
- create_order() បង្កើត Payment pending។
- approve_order() ប្ដូរ status និងបង្កើត Session។
- reject_order() ប្ដូរ status ទៅ rejected។
- unlock_expiry() រក Session ដែល is_unlocked និងមិនទាន់ផុតកំណត់។

## ៣. Migration Notes

បច្ចុប្បន្នមិនទាន់ប្រើ Alembic/Flask-Migrate។ app.py និង migrate.py ហៅ db.create_all()។

ចំណុចសំខាន់៖ create_all() បង្កើតតែ Table ដែលមិនទាន់មាន។ វាមិន ALTER column, constraint ឬ index នៅ Table ចាស់ទេ។ ដូច្នេះការកែ Model មិនមានន័យថា Production DB ត្រូវបាន migrate រួចទេ។

មុន Schema change៖
1. Backup PostgreSQL។
2. បង្កើត migration script មាន version ឬបន្ថែម Alembic/Flask-Migrate។
3. សាកល្បងលើ staging database។
4. ពិនិត្យ rows, constraints និង application health។
5. Deploy migration តាមលំដាប់ដែលបានសាកល្បង។
6. កុំ reset ឬលុប Production DB ដោយគ្មាន backup និងការអនុម័តច្បាស់លាស់។

Local អាចប្រើ SQLite dwenzhuan.db។ Production Railway គួរប្រើ PostgreSQL ព្រោះ filesystem container មិនគួរត្រូវបានចាត់ទុកថាជា persistent storage។
