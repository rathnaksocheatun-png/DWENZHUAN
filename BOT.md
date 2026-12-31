# Telegram Bot Documentation

## ១. Runtime និង Configuration
Runtime ដែល app.py ប្រើគឺ bot_runtime.py។ វាចាប់ផ្ដើមពេល RAILWAY_ENVIRONMENT មានតម្លៃ។ Library គឺ python-telegram-bot v20+។

| Variable | អត្ថន័យ |
|---|---|
| BOT_TOKEN | Token សម្ងាត់ពី @BotFather |
| ADMIN_CHAT_ID | Chat ID ដែល Bot ផ្ញើរូបបង្កាន់ដៃ និងប៊ូតុង Review ទៅ |
| ADMIN_IDS | Telegram User ID របស់ Admin ដែលអាច Approve/Reject; ច្រើន ID បំបែកដោយ comma |
| TELEGRAM_BOT_USERNAME | Username ដែល Website ប្រើបង្កើត Telegram deep link |

bot.py និង Procfile worker ជា legacy implementation ដែល callback format ខុសពី bot_runtime.py។ កុំដំណើរការ pollers ទាំងពីរជាមួយ token តែមួយ។

## ២. Commands

| Command | មុខងារ |
|---|---|
| /start | សារស្វាគមន៍ និងបង្ហាញជំនួយ |
| /start order_<order_id> | ភ្ជាប់ Pending Order ទៅ Telegram User |
| /help | របៀបប្រើ Bot |
| /status | ពិនិត្យគណនីដែលបានភ្ជាប់ និង Unlock |

## ៣. User flow
1. Login នៅ Website។
2. បង្កើត Order តាម POST /api/create-order។
3. បើក Telegram link ដែលមាន payload order_<order_id>។
4. ចុច Start ដើម្បីភ្ជាប់ Order។
5. ផ្ញើរូបបង្កាន់ដៃក្នុង Private Chat។
6. Bot រក Pending Order ចុងក្រោយដែលភ្ជាប់ Telegram ID រួចបញ្ជូនរូបទៅ Admin Chat។

## ៤. Admin review
- Approve callback: pay:approve:<order_id>
- Reject callback: pay:reject:<order_id>
- Bot ពិនិត្យ User ID ក្នុង Admin allow-list មុនដំណើរការ។
- Approve ហៅ approve_order(payment_id) ប្ដូរ pending → approved និងបង្កើត Session។
- Reject ហៅ reject_order(payment_id) ប្ដូរ pending → rejected។
- ការបិទ Order មានលក្ខខណ្ឌ status=pending ដើម្បីការពារចុចសម្រេចពីរដង។
- ពេល Approve រយៈពេលថ្មីបូកបន្តពី Unlock ដែលនៅសល់។

## ៥. Troubleshooting
- Bot មិនឆ្លើយ៖ ពិនិត្យ BOT_TOKEN, Railway Logs និង RAILWAY_ENVIRONMENT។
- Admin មិនទទួលបង្កាន់ដៃ៖ ពិនិត្យ ADMIN_CHAT_ID និងសិទ្ធិ Bot ក្នុង Chat។
- Admin គ្មានសិទ្ធិ៖ ពិនិត្យ numeric Telegram User ID ក្នុង ADMIN_IDS; មិនមែន username។
- Order រកមិនឃើញ៖ ពិនិត្យ order_id, pending status និង deep link។
- កុំដំណើរការ Bot polling ពីរ instance ជាមួយ token តែមួយ។
- កុំបង្ហោះ Token ក្នុង Screenshot, GitHub issue ឬ Chat។ បើលេចធ្លាយ ត្រូវ rotate តាម BotFather។

សុវត្ថិភាពការទូទាត់៖ Bot បញ្ជូនបង្កាន់ដៃទៅ Admin ប៉ុណ្ណោះ។ Admin ត្រូវផ្ទៀងផ្ទាត់ការទូទាត់ដោយផ្ទាល់ មុន Approve។ OCR និងរូបភាពមិនមែនជាភស្តុតាងថាប្រាក់បានចូលគណនីទេ។
