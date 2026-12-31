"""DWENZHUAN - Flask app មូលដ្ឋាន"""
from flask import Flask, render_template

from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# បញ្ជីឧបករណ៍ (កែនៅទីនេះតែមួយកន្លែង)
TOOLS = {
    "word": {"name": "បង្កើតឯកសារ Word", "icon": "📄", "desc": "រៀបចំលិខិត និងរបាយការណ៍"},
    "excel": {"name": "បង្កើតតារាង Excel", "icon": "📊", "desc": "រៀបចំតារាង និងគណនាទិន្នន័យ"},
    "ppt": {"name": "បង្កើតស្លាយ PowerPoint", "icon": "📽️", "desc": "រៀបចំស្លាយសម្រាប់បទបង្ហាញ"},
}


@app.route("/")
def index():
    """ទំព័រដើម"""
    return render_template("index.html", tools=TOOLS)


def locked_page(key):
    """ទំព័រឧបករណ៍ដែលកំពុងចាក់សោ (ការពារនៅ server)"""
    return render_template("tool.html", tool=TOOLS[key])


@app.route("/tool/word")
def tool_word():
    return locked_page("word")


@app.route("/tool/excel")
def tool_excel():
    return locked_page("excel")


@app.route("/tool/ppt")
def tool_ppt():
    return locked_page("ppt")


if __name__ == "__main__":
    # សម្រាប់សាកល្បងលើម៉ាស៊ីនខ្លួនឯងប៉ុណ្ណោះ
    app.run(debug=app.config["DEBUG"])
