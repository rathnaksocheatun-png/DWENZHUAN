# API Documentation

ឯកសារនេះផ្អែកលើ routes ក្នុង app.py និង auth.py នៅ main។

## ១. Flask Routes

| Method | Path | Login | មុខងារ |
|---|---|---|---|
| GET | / | មិនចាំបាច់ | ទំព័រដើម |
| GET | /health | មិនចាំបាច់ | Healthcheck JSON |
| GET, POST | /register | មិនចាំបាច់ | បង្ហាញ form និងបង្កើតគណនី |
| GET, POST | /login | មិនចាំបាច់ | បង្ហាញ form និងចូលគណនី |
| POST | /logout | ត្រូវការ | ចាកចេញ |
| GET | /dashboard | ត្រូវការ | ស្ថានភាព Unlock និង Conversion history |
| GET | /tool/word | ត្រូវការ | ទំព័រ Word |
| GET | /tool/excel | ត្រូវការ | ទំព័រ Excel |
| GET | /tool/ppt | ត្រូវការ | ទំព័រ PowerPoint |
| POST | /api/create-order | ត្រូវការ | បង្កើត Payment Order |
| POST | /convert/pdf-to-docx | ត្រូវការ + Unlock | Upload PDF និងទាញ DOCX |

Routes DOCX → PDF, PDF → PPTX និង PPTX → PDF មានក្នុង source code សកម្ម។

## ២. POST /api/create-order

Authentication: ត្រូវ Login ដោយ Flask-Login។ Request ជា JSON។ Endpoint នេះ CSRF exempt ក្នុងកូដបច្ចុប្បន្ន។

Request example៖

```json
{
  "package": "starter",
  "bank_account_name": "Example Account Name"
}
```

Package ដែលទទួល៖

| package | amount USD | duration_minutes |
|---|---:|---:|
| starter | 0.24 | 30 |
| standard | 0.49 | 360 |
| pro | 0.99 | 720 |

Server មិនទទួល amount ឬ duration ពី Client ទេ។ bank_account_name ត្រូវមានតម្លៃ និងមិនលើស 100 តួអក្សរ។ កូដបច្ចុប្បន្នពិនិត្យ field នេះ ប៉ុន្តែមិនរក្សាទុកក្នុង Payment row ទេ។

Success HTTP 201៖

```json
{
  "success": true,
  "order_id": "a1b2c3d4e5f6",
  "package": "starter",
  "amount": 0.24,
  "status": "pending",
  "telegram_link": "https://t.me/dwenzhuan_payment_bot?start=order_a1b2c3d4e5f6",
  "qr_code_base64": null
}
```

Order ID និង URL ខាងលើជាឧទាហរណ៍។ qr_code_base64 បច្ចុប្បន្ន null; API មិនទាន់បង្កើត KHQR image ទេ។

Error responses៖
- 400 — package មិនត្រឹមត្រូវ។
- 400 — bank_account_name ទទេ ឬលើស 100 តួ។
- 401/302 — មិនបាន Login; Flask-Login អាច redirect ទៅ Login page។
- 500 — បង្កើត Order បរាជ័យ; API ត្រឡប់ success=false និង error message ទូទៅ។

Payment flow៖ Website បង្កើត Payment pending → Telegram link ភ្ជាប់ Order → User ផ្ញើបង្កាន់ដៃ → Admin ពិនិត្យ → Approve បង្កើត Session ឬ Reject បិទ Order។

## ៣. POST /convert/pdf-to-docx

- Login និង Unlock ត្រូវសកម្ម។
- multipart/form-data field ឈ្មោះ file។
- Extension ត្រូវជា .pdf។
- MAX_CONTENT_LENGTH = 25 MiB។
- Success: DOCX file attachment។
- 400: file មិនបានផ្ញើ ឬ extension ខុស។
- 403: គណនីកំពុងចាក់សោ។
- 413: file ធំពេក។
- 422: PDF មិនត្រឹមត្រូវ ឬបម្លែងបរាជ័យ។
- កត់ Conversion history ជា done ឬ failed។

## ៤. Healthcheck

GET /health ត្រឡប់ HTTP 200 និង JSON៖

```json
{"status":"ok","app":"DWENZHUAN"}
```

## ៥. ចំណាំ Client
កុំទុកចិត្ត amount/duration ពី Browser។ កុំបង្ហាញការទូទាត់ជោគជ័យមុន Admin អនុម័ត។ Endpoint create-order មិនមាន KHQR payload ពិតក្នុងកំណែបច្ចុប្បន្ន។

## ៥. POST /convert/pdf-to-pptx

- Login និង Unlock ត្រូវសកម្ម។
- multipart/form-data field ឈ្មោះ `file` និង extension `.pdf`។
- អនុញ្ញាតឯកសាររហូតដល់ 25 MiB តាម Flask upload limit។
- Success: PowerPoint (.pptx) attachment; អត្ថបទក្នុង PDF ត្រូវបានបង្កើតជា Text Box ដែលអាចកែបាន។
- រូបភាព PDF ត្រូវបានបញ្ចូលជារូបភាព PowerPoint ដែលអាចផ្លាស់ទី/ប្ដូរទំហំបាន។
- ទម្រង់អក្សរ និងទីតាំងអាចខុសពី PDF ដើមបន្តិច; តារាង/គំនូរវ៉ិចទ័រមិនត្រូវបានធានាថាអាចកែជាធាតុដាច់ដោយឡែក។
- PDF ជាប់ពាក្យសម្ងាត់ ឯកសារមិនត្រឹមត្រូវ ឬមានលើស 200 ទំព័រ ត្រូវបានបដិសេធ។
- 403: គណនីកំពុងចាក់សោ; 400: file/extension មិនត្រឹមត្រូវ; 413: លើស 25 MiB; 422: បម្លែងបរាជ័យ។
- កត់ Conversion history ជា done ឬ failed។
