"""Assignment Submission Portal (CSC418 DevOps Lab Mid).

Students enter name, registration number, assignment title and a submission URL.
Valid submissions are saved to a JSON file and shown in a list.
"""
import json
import os
from datetime import datetime
from urllib.parse import urlparse

from flask import Flask, render_template, request

import pipeline

app = Flask(__name__)

# Both settings come from environment variables so the portal runs the same way everywhere.
DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PORT = int(os.environ.get("PORT", "5000"))
app.config["DATA_FILE"] = os.path.join(DATA_DIR, "submissions.json")

# The midterm GitHub Actions panel needs Git on the host, so containers switch it off.
PANEL = os.environ.get("PIPELINE_PANEL", "1") == "1"
app.config["PIPELINE_PANEL"] = PANEL
if PANEL:
    app.register_blueprint(pipeline.bp)

REQUIRED_FIELDS = {
    "name": "Name",
    "reg_no": "Registration number",
    "title": "Assignment title",
    "url": "Submission URL",
}


def is_valid_url(url):
    """A valid URL must start with http:// or https:// and have a domain."""
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def validate(form):
    """Return a list of error messages. Empty list means the data is valid."""
    errors = []
    for field, label in REQUIRED_FIELDS.items():
        if not form.get(field, "").strip():
            errors.append(f"{label} is required.")
    url = form.get("url", "").strip()
    if url and not is_valid_url(url):
        errors.append("Submission URL is not valid. It must start with http:// or https://")
    return errors


def load_submissions():
    path = app.config["DATA_FILE"]
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_submission(entry):
    submissions = load_submissions()
    submissions.append(entry)
    os.makedirs(os.path.dirname(app.config["DATA_FILE"]), exist_ok=True)
    with open(app.config["DATA_FILE"], "w", encoding="utf-8") as f:
        json.dump(submissions, f, indent=2)


@app.route("/", methods=["GET", "POST"])
def index():
    errors = []
    message = ""
    status = 200
    if request.method == "POST":
        errors = validate(request.form)
        if errors:
            status = 400
        else:
            save_submission({
                "name": request.form["name"].strip(),
                "reg_no": request.form["reg_no"].strip(),
                "title": request.form["title"].strip(),
                "url": request.form["url"].strip(),
                "submitted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })
            message = "Submission saved successfully."
            # Start the CI checks automatically (not while testing or inside CI itself).
            if PANEL and not app.config.get("TESTING") and not os.environ.get("GITHUB_ACTIONS"):
                try:
                    pipeline.trigger_run()
                    message += " Checks started on GitHub Actions."
                except Exception:
                    message += " (Could not start the checks automatically - use Run Tests.)"
    return render_template(
        "index.html",
        errors=errors,
        message=message,
        form=request.form,
        submissions=load_submissions(),
        panel=app.config["PIPELINE_PANEL"],
    ), status


@app.route("/health")
def health():
    """Used by the Docker health check and the pipeline."""
    load_submissions()  # fails if the data file cannot be read
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
