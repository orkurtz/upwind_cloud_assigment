from flask import Flask, render_template, request

from detector import analyze_email

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 1 MB


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    if request.method == "POST":
        file = request.files["email_file"]
        text = file.read().decode("utf-8", errors="replace")
        result = analyze_email(text)
    return render_template("index.html", result=result)

@app.route("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(port=8080)