"""កម្មវិធី DWENZHUAN Flask — ចាប់ផ្ដើមជំហានដំបូង។"""
from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path

from flask import Flask, abort, render_template_string, request, send_file
from werkzeug.utils import secure_filename

from converters.pdf_to_docx import convert, PdfConversionError

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-in-railway")
logging.basicConfig(level=logging.INFO)

PAGE = """<!doctype html>
<html lang="km"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DWENZHUAN — បម្លែងឯកសារ</title>
<style>
body{margin:0;background:#0f172a;color:#f8fafc;font-family:system-ui,sans-serif}
main{max-width:760px;margin:8vh auto;padding:24px}
header{font-size:28px;font-weight:800;color:#fff} header span{color:#f59e0b}
p{color:#cbd5e1;line-height:1.7}.panel{margin-top:28px;padding:24px;background:#1e293b;border:1px solid #334155;border-radius:18px}
button{background:#3b82f6;color:white;border:0;border-radius:10px;padding:12px 20px;font-weight:700}
input{display:block;margin:18px 0;color:#e2e8f0}small{color:#94a3b8}
</style></head><body><main>
<header>DWENZHUAN <span>文</span></header>
<p>បម្លែងឯកសាររបស់អ្នកយ៉ាងងាយស្រួល។</p>
<div class="panel"><h2>PDF ទៅ Word (DOCX)</h2>
<p>បញ្ចូលឯកសារ PDF ដើម្បីទទួលបានឯកសារ Word ដែលអាចកែសម្រួលបាន។</p>
<form action="/convert/pdf-to-docx" method="post" enctype="multipart/form-data">
<input type="file" name="file" accept=".pdf,application/pdf" required>
<button type="submit">បម្លែងទៅ DOCX</button></form>
<small>ទំហំឯកសារអតិបរមា 25MB។ មុខងារផ្សេងៗកំពុងរៀបចំ។</small></div>
</main></body></html>"""

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.get("/health")
def health():
    return {"status": "ok", "app": "DWENZHUAN"}, 200

@app.post("/convert/pdf-to-docx")
def pdf_to_docx():
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        abort(400, "សូមជ្រើសរើសឯកសារ PDF។")
    filename = secure_filename(uploaded.filename)
    if Path(filename).suffix.lower() != ".pdf":
        abort(400, "អាចបញ្ចូលតែឯកសារ PDF ប៉ុណ្ណោះ។")
    with tempfile.TemporaryDirectory(prefix="dwenzhuan-") as tmp:
        source = Path(tmp) / filename
        output = Path(tmp) / "output"
        uploaded.save(source)
        try:
            result = convert(str(source), str(output))
        except PdfConversionError as exc:
            abort(422, str(exc))
        return send_file(result, as_attachment=True,
                         download_name=f"{Path(filename).stem}.docx",
                         mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

@app.errorhandler(413)
def too_large(_error):
    return {"error": "ឯកសារធំពេក។ អនុញ្ញាតអតិបរមា 25MB។"}, 413

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
