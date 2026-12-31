# Changelog

## Unreleased — Production paywall and conversion integration
- ភ្ជាប់ Paywall Modal និង JavaScript ទៅ base layout ហើយបន្ថែម QRCode.js និង CSRF token។
- បង្កើត UI upload សម្រាប់ conversion ទាំងបួន និងភ្ជាប់ routes ទៅ converter។
- បង្កើន Upload limit ដល់ 50 MiB និងពិនិត្យ MIME/magic bytes និង OOXML structure។
- បន្ថែម payment payer name និង fields សម្រាប់ verification audit។
- បន្ថែម auto-lock ដែលធ្វើបច្ចុប្បន្នភាព Session ផុតកំណត់។
- កែ Telegram Bot ឱ្យរក្សា Order ដែលបានជ្រើស និងបង្ហាញព័ត៌មានទៅ Admin។
- ដក Procfile Bot worker ដាច់ដោយឡែក ដើម្បីកុំឱ្យ polling ស្ទួន។
- បន្ថែម CSRF protection, order rate limit និង Database healthcheck។
- OCR Khmer នៅមិនទាន់ភ្ជាប់; Admin manual review នៅតែជាការអនុម័តចុងក្រោយ។

## 2026-12-31 — Editable PDF → PPTX (PR #8; merged)
- បង្កើតអត្ថបទជា Text Box ដែលអាចកែបាន និងរូបភាពជា Picture Shapes។
- បន្ថែម route POST /convert/pdf-to-pptx និង tests។
- Merge commit: cb85d3b695d8217a7b7c91828ccc86324f887a3a។

## 2026-12-31 — DOCX/PPTX → PDF (PR #7; merged)
- បន្ថែម shared LibreOffice wrapper និង routes DOCX → PDF, PPTX → PDF។
- បន្ថែម timeout handling និង tests។

## 2026-12-31 — Test suite Step 10 (PR #5; merged)
- បង្កើត pytest config, fixtures និង GitHub Actions CI។
- Tests សម្រាប់ modules ដែលមិនទាន់មានត្រូវបាន skip; skipped tests មិនបញ្ជាក់មុខងារដំណើរការទេ។

## 2026-12-31 — Archive and documentation
- រក្សា ZIP ប្រភព និងពន្លាទៅ archive/extracted។
- បន្ថែម README, API, BOT និង DB documentation។
