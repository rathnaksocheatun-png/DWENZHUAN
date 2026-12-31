# API Documentation

ឯកសារនេះពិពណ៌នាអំពី Flask routes ដែលភ្ជាប់ក្នុងកម្មវិធី។

## ១. Routes

| Method | Path | សិទ្ធិ | មុខងារ |
|---|---|---|---|
| GET | / | សាធារណៈ | ទំព័រឧបករណ៍ទាំងបួន |
| GET | /health | សាធារណៈ | ពិនិត្យ Flask និង Database |
| GET, POST | /register | សាធារណៈ | បង្កើតគណនី |
| GET, POST | /login | សាធារណៈ | ចូលគណនី |
| POST | /logout | Login | ចាកចេញ |
| GET | /dashboard | Login | ស្ថានភាពសោ និងប្រវត្តិបម្លែង |
| GET | /tool/<key> | Login | ទំព័រឧបករណ៍ |
| POST | /api/create-order | Login + CSRF | បង្កើត Payment Order |
| POST | /convert/pdf-to-docx | Login + Unlock | PDF ទៅ DOCX |
| POST | /convert/docx-to-pdf | Login + Unlock | DOCX ទៅ PDF |
| POST | /convert/pdf-to-pptx | Login + Unlock | PDF ទៅ PPTX |
| POST | /convert/pptx-to-pdf | Login + Unlock | PPTX ទៅ PDF |

## ២. POST /api/create-order

Authentication: Flask-Login និង CSRF token តាម header `X-CSRFToken`។

Request JSON៖

```json
{
  "package": "starter",
  "bank_account_name": "Example Account Name",
  "amount": 0.24
}
```

Package និងតម្លៃផ្លូវការ៖

| package | amount USD | duration_minutes |
|---|---:|---:|
| starter | 0.24 | 30 |
| standard | 0.49 | 360 |
| pro | 0.99 | 720 |

Server ជាអ្នកកំណត់តម្លៃ។ ប្រសិនបើ Client ផ្ញើ amount មក វាត្រូវតែត្រូវគ្នានឹងតម្លៃ package។ ឈ្មោះគណនីត្រូវបានរក្សាទុកក្នុង Payment row។ កំណត់អតិបរមា 5 Order ក្នុង 10 នាទីសម្រាប់គណនីមួយ។

Success HTTP 201 ត្រឡប់ order_id, package, amount, status និង telegram_link។ QR Telegram ត្រូវបានបង្កើតនៅ Browser ដោយ QRCode.js។ `qr_code_base64` នៅតែ null ព្រោះ KHQR ទទួលប្រាក់ជារូបភាពឋិតិវន្ត មិនមែន QR របស់ Telegram។

## ៣. Conversion Upload

គ្រប់ endpoint ប្រើ multipart/form-data field `file`។ កំណត់អតិបរមា 50 MiB។ Server ពិនិត្យ magic MIME, PDF signature និងរចនាសម្ព័ន្ធ OOXML សម្រាប់ DOCX/PPTX មិនទុកចិត្ត extension តែមួយទេ។ ZIP ខាងក្នុងក៏មានកំណត់ទំហំ និងចំនួនធាតុ។

- PDF → DOCX: អត្ថបទ តារាង និងរូបភាពត្រូវបានបង្កើតជាធាតុ Word តាមការស្រង់ចេញដែលអាចធ្វើបាន។
- DOCX → PDF និង PPTX → PDF: ប្រើ LibreOffice headless។
- PDF → PPTX: អត្ថបទក្លាយជា Text Box ដែលអាចកែបាន; រូបភាពក្លាយជា Picture Shapes។ មិនធានាថាតារាង/វ៉ិចទ័រទាំងអស់ក្លាយជាធាតុដែលកែបានដាច់ដោយឡែក ឬ layout ត្រូវគ្នា 100% ទេ។

Error៖
- 400 — ឯកសារមិនត្រឹមត្រូវ ឬប្រភេទមិនត្រូវគ្នា។
- 403 — សោផុតកំណត់ ឬមិនទាន់ដោះសោ។
- 413 — លើស 50 MiB។
- 422 — converter បរាជ័យ។

ឯកសារដំណើរការក្នុង TemporaryDirectory ហើយកត់ Conversion history ជា done/failed។

## ៤. Healthcheck

GET /health ប្រើ `SELECT 1` ដើម្បីពិនិត្យ Database។ HTTP 200 មានន័យថា Flask និង Database អាចឆ្លើយតប; HTTP 503 មានន័យថា Database មិនអាចប្រើបាន។

## ៥. Payment security

Order មិនត្រូវបានអនុម័តដោយស្វ័យប្រវត្តិតាម OCR confidence ទេ។ Bot បញ្ជូនបង្កាន់ដៃទៅ Admin ហើយ Admin ត្រូវផ្ទៀងផ្ទាត់ការទទួលប្រាក់ពិតប្រាកដ មុនចុចអនុម័ត។ OCR មិនមែនជាភស្តុតាងទូទាត់។
