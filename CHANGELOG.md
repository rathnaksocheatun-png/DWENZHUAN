# Changelog\n\n## Unreleased — Editable PDF → PPTX\n- បង្កើត PDF → PPTX ដោយបម្លែងអត្ថបទនីមួយៗទៅជា Text Box ដែលអាចកែបាន។\n- រក្សារូបភាព PDF ជា Picture Shapes ក្នុង PowerPoint។\n- បន្ថែម route ដែលទាមទារ Login និង Unlock ព្រមទាំងកត់ Conversion history។\n- កំណត់អតិបរមា 200 ទំព័រ និងបន្ថែម Tests សម្រាប់អត្ថបទ រូបភាព និង PDF មិនត្រឹមត្រូវ។\n

កត់ត្រាការផ្លាស់ប្ដូរដែលអាចបញ្ជាក់បានពី Repository។ កូដដែលស្ថិតក្នុង Archive មិនមានន័យថាបានភ្ជាប់ទៅ Production រួចទេ។

## Unreleased — Documentation Step 12
- រៀបចំ README.md ជាភាសាខ្មែរ សម្រាប់ Local setup, Environment Variables និង Railway deploy។
- បន្ថែម API.md សម្រាប់ Flask routes និង create-order contract។
- បន្ថែម BOT.md សម្រាប់ Telegram commands និង Admin flow។
- បន្ថែម DB.md សម្រាប់ Schema និង migration limitations។
- បន្ថែម CHANGELOG.md។

## 2026-12-31 — Archive organization
- ពន្លា ZIP archives ទៅ archive/extracted/ ដោយរក្សា ZIP ប្រភពដើម។
- បន្ថែម Inventory និង Integration Audit។
- កត់សម្គាល់ថា OCR Step 9 មិនអាចជំនួស Database/API សកម្មដោយផ្ទាល់បានទេ។

## 2026-12-31 — Telegram runtime hardening
- ការពារការភ្ជាប់ Telegram ID ទៅគណនី Website ច្រើន។
- កំណត់ការទទួលបង្កាន់ដៃក្នុង Private Chat។
- ការពារការផ្ញើបង្កាន់ដៃស្ទួនសម្រាប់ Pending Order។
- បើបញ្ជូនទៅ Admin បរាជ័យ អាចកំណត់ receipt file ID ឡើងវិញ។
- កែ Admin callback response និងសិទ្ធិ Approve/Reject។

## 2026-12-31 — Test suite Step 10 (PR #5; merged)
- បង្កើត pytest config, dev requirements, fixtures និង test modules ចំនួន 7។
- បន្ថែម GitHub Actions workflow ហើយ CI បង្ហាញ Success មុនពេល Merge។
- កែ PDF fixture ឱ្យប្រើ body text ដែល portable សម្រាប់ការធ្វើតេស្ត ដោយមិនពឹង Khmer font ដែលមិនបាន embed។
- Tests ដែលទាក់ទង detector, router, DOCX→PDF និង OCR ត្រូវបាន skip ព្រោះ production modules ទាំងនោះមិនទាន់មានក្នុង main។
- Merge commit: f359e115b9dc2b775ad11c9d5915832e772b533d។

## Release policy
- Production branch: main។
- មិនកំណត់ version number រហូតដល់មាន release tag។
- ការផ្លាស់ប្ដូរបន្ទាប់ត្រូវកត់ Added, Changed, Fixed, Security និង PR/commit ដែលពាក់ព័ន្ធ។
