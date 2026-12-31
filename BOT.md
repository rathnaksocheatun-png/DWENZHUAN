# Telegram Bot Documentation

## ១. Runtime និង Environment

កម្មវិធីចាប់ផ្ដើម `bot_runtime.py` ក្នុង Thread មួយនៅពេល Flask ចាប់ផ្ដើមលើ Railway។ កុំបើក Bot polling ដាច់ដោយឡែកទៀត។

| Variable | មុខងារ |
|---|---|
| BOT_TOKEN | Token សម្ងាត់របស់ Bot |
| ADMIN_CHAT_ID | Chat ID ដែល Bot ផ្ញើរូបបង្កាន់ដៃទៅ |
| ADMIN_IDS | Telegram User ID របស់ Admin ដែលអាចចុចអនុម័ត/បដិសេធ |
| TELEGRAM_BOT_USERNAME | Username របស់ Bot ដោយគ្មាន @ |

## ២. Commands

| Command | មុខងារ |
|---|---|
| /start | សារស្វាគមន៍ |
| /start order_<order_id> | ភ្ជាប់ Order ទៅ Telegram |
| /help | ជំនួយ |
| /status | ពិនិត្យស្ថានភាពសោ |

## ៣. Flow

1. អ្នកប្រើចូលគណនី Website ហើយបង្កើត Order។
2. Website បង្កើត Telegram deep link ដែលមាន Order ID។
3. អ្នកប្រើបើក Link ហើយចុច Start។
4. Bot ភ្ជាប់ Order ទៅ Telegram ID បន្ទាប់ពីពិនិត្យថាគណនីមិនបានភ្ជាប់ជាមួយអ្នកផ្សេង។
5. អ្នកប្រើផ្ញើរូបបង្កាន់ដៃក្នុង Private Chat។
6. Bot ផ្ញើរូបទៅ ADMIN_CHAT_ID ជាមួយប៊ូតុងអនុម័ត/បដិសេធ។
7. Admin ID ត្រូវមានក្នុង ADMIN_IDS។
8. Approve បង្កើត Session; Reject បិទ Order។

Bot រក្សា Order ID ដែលអ្នកប្រើបានបើក ដើម្បីជៀសវាងភ្ជាប់រូបបង្កាន់ដៃទៅ Order ខុស។ ប្រសិនបើមាន Order pending ច្រើន ហើយមិនបានជ្រើស Order ច្បាស់ Bot នឹងស្នើឱ្យបើក Link របស់ Order ម្ដងទៀត។

## ៤. Payment review

- Callback អនុម័ត៖ `pay:approve:<order_id>`
- Callback បដិសេធ៖ `pay:reject:<order_id>`
- អនុញ្ញាតតែ Admin ID ក្នុង ADMIN_IDS។
- Order ត្រូវនៅ pending និងមាន Telegram ID។
- Approve/Reject អាចដំណើរការបានតែម្តង។
- ពេល Approve រយៈពេលថ្មីបូកបន្តពីសោដែលនៅសល់។

**សុវត្ថិភាព៖** OCR មិនទាន់បានភ្ជាប់ក្នុង Runtime នេះទេ។ រូបភាព ឬ OCR confidence មិនអាចបញ្ជាក់ថាប្រាក់បានចូលគណនីទេ។ Admin ត្រូវពិនិត្យប្រតិបត្តិការពិតប្រាកដដោយដៃ។

## ៥. ដោះស្រាយបញ្ហា

- Bot មិនឆ្លើយ៖ ពិនិត្យ BOT_TOKEN និង Railway Logs។
- Admin មិនទទួលរូប៖ កំណត់ ADMIN_CHAT_ID ហើយបន្ថែម Bot ទៅ Chat ដែលអាចទទួលសារ។
- Admin ចុចហើយគ្មានសិទ្ធិ៖ ពិនិត្យ Telegram numeric ID ក្នុង ADMIN_IDS។
- Conflict៖ ត្រូវមាន Polling instance តែមួយ; កុំបើក Worker ដាច់ដោយឡែក។
- កុំបង្ហោះ Bot Token ក្នុង Chat, Screenshot ឬ GitHub។
