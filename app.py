import os

from flask import Flask, render_template, send_from_directory


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)


@app.route("/")
def home() -> str:
    return render_template("index.html")


@app.route("/questions.json")
def serve_questions_json():
    # Frontend-only mode: expose question file directly to browser game logic.
    return send_from_directory(BASE_DIR, "questions.json")


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
