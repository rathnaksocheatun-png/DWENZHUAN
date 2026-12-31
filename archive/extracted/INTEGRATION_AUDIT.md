# DWENZHUAN Archive Integration Audit

## Current application remains authoritative

The active root application contains newer integration work than the historical ZIP snapshots, including the current `/api/create-order` endpoint and `bot_runtime.py`. The archive copies are kept separate.

## Step 9 OCR integration blockers

1. `archive/extracted/dwenzhuan-step9/bot.py` reads/writes `Payment.ocr_text` and `Payment.ocr_confidence`; the active `database.py` does not define those columns.
2. Step 9 `config.py` expects `RECEIVER_NAME` and `AUTO_APPROVE`; the active `config.py` does not define them.
3. `requirements-ocr.txt` adds Pillow, Torch, safetensors, Hugging Face Hub, and RapidFuzz. These are not in the active deployment dependencies.
4. Step 9 bot has its own `Application.run_polling()`. The active Railway app starts `bot_runtime.py` in a background thread. Do not start both polling processes for the same bot token.
5. The OCR check is not a payment-provider confirmation. A high OCR score does not prove that a transfer settled or that a receipt is genuine. Admin must verify payment in the bank/payment app before approving.

## Recommended next integration stage

Integrate the useful OCR extraction and duplicate-reference checks into the existing `bot_runtime.py` only after adding a safe database migration, pinning OCR dependencies, validating receiver-name and reference extraction against sample receipts, and retaining manual Admin approval. Do not replace the active Flask app or database wholesale with Step 9 snapshots.
