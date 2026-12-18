"""Local web UI for Epistemic Explorer.

    python app.py      then open http://localhost:5000
"""

import json
import threading
import uuid

from flask import Flask, jsonify, render_template, request

from explorer import explore
from explorer.pipeline import RUNS_DIR
from explorer.report import to_markdown

app = Flask(__name__)
jobs = {}  # job id -> {"status", "log", "result", "error"}


def _run(job_id, claim, baselines):
    job = jobs[job_id]
    try:
        job["result"] = explore(claim, with_baselines=baselines,
                                progress=lambda m: job["log"].append(m))
        job["status"] = "done"
    except Exception as e:
        job["error"] = str(e)
        job["status"] = "error"


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/explore")
def start():
    body = request.get_json(force=True)
    claim = (body.get("claim") or "").strip()
    if not claim:
        return jsonify(error="empty claim"), 400
    job_id = uuid.uuid4().hex[:8]
    jobs[job_id] = {"status": "running", "log": [], "result": None, "error": None}
    threading.Thread(target=_run, args=(job_id, claim, bool(body.get("baselines"))),
                     daemon=True).start()
    return jsonify(job=job_id)


@app.get("/api/job/<job_id>")
def status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify(error="unknown job"), 404
    return jsonify(job)


@app.get("/api/runs")
def runs():
    out = []
    for f in sorted(RUNS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            out.append({"id": f.stem, "claim": json.loads(f.read_text(encoding="utf-8"))["claim"]})
        except (KeyError, json.JSONDecodeError):
            pass
    return jsonify(out)


@app.get("/api/runs/<run_id>")
def run(run_id):
    f = RUNS_DIR / f"{run_id}.json"
    if not f.exists() or f.parent != RUNS_DIR:
        return jsonify(error="not found"), 404
    return jsonify(json.loads(f.read_text(encoding="utf-8")))


@app.post("/api/markdown")
def markdown():
    r = request.get_json(force=True)
    return to_markdown(r["claim"], r["report"], r["selected"], r.get("strong_evidence")), 200, {
        "Content-Type": "text/markdown; charset=utf-8"}


if __name__ == "__main__":
    app.run(debug=False, port=5000)
