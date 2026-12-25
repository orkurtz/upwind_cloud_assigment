import logging
import time

from flask import Flask, abort, redirect, render_template, request

from database import create_table, get_scan, get_scans, save_scan
from detector import analyze_email

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 1 MB

create_table()
logging.info("app started, database is ready")


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        start = time.time()
        file = request.files["email_file"]
        text = file.read().decode("utf-8", errors="replace")
        result = analyze_email(text)
        scan_id = save_scan(file.filename, result)

        indicators = [name for name, items in result["findings"].items() if items]
        duration_ms = round((time.time() - start) * 1000)
        logging.info("scan saved id=%s score=%s verdict=%s indicators=%s duration_ms=%s",
                     scan_id, result["score"], result["verdict"], indicators, duration_ms)
        return redirect(f"/scans/{scan_id}")
    return render_template("index.html", result=None, scans=get_scans())


@app.route("/scans/<int:scan_id>")
def show_scan(scan_id):
    result = get_scan(scan_id)
    if result is None:
        abort(404)
    return render_template("index.html", result=result, scans=get_scans())


@app.route("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(port=8080)