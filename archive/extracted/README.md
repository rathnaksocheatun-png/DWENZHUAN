# DWENZHUAN ZIP Archive Extraction

All five ZIP archives found in the repository have been extracted into this folder for review. The original ZIP files are preserved.

## Extracted archives

| Source archive | Extracted folder | Files |
|---|---|---:|
| `archive/dwenzhuan-skeleton.zip` | `dwenzhuan-skeleton/` | 10 |
| `archive/dwenzhuan-step3.zip` | `dwenzhuan-step3/` | 17 |
| `archive/dwenzhuan-step4.zip` | `dwenzhuan-step4/` | 19 |
| `archive/dwenzhuan-step8.zip` | `dwenzhuan-step8/` | 20 |
| `archive/dwenzhuan-step9.zip` | `dwenzhuan-step9/` | 24 |
| **Total** | | **90** |

The root-level `dwenzhuan-step9.zip` is the source for the `dwenzhuan-step9/` folder; it will be kept with the other original archives under `archive/`.

## Important integration notes

- These are historical snapshots, not replacements for the current application.
- Do not copy an extracted `app.py`, `database.py`, `config.py`, or `bot.py` over the live root files without reviewing the differences.
- Step 8/9 contain a separate Telegram polling bot implementation. The current live app already starts `bot_runtime.py`; running both polling implementations together could create competing Telegram pollers.
- Step 9 OCR expects `Payment.ocr_text` and `Payment.ocr_confidence`, plus `RECEIVER_NAME` and `AUTO_APPROVE` settings. Those fields/settings are not present in the current live database/config snapshot.
- Step 9 OCR dependencies are listed separately in `requirements-ocr.txt`; they are not installed by the current main `requirements.txt`.
- OCR matching is only a screening aid. Keep human Admin review as the final payment decision; do not enable automatic unlocking from OCR alone.
- The current root application and Telegram runtime remain authoritative. These extracted files are preserved for a controlled integration pass.

## Extraction safety

The extraction skipped environment secret files, Git metadata, symlinks, unsafe paths, and oversized entries. Nothing from these archives has been copied over the live application files.
