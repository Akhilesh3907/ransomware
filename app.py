import os
from flask import Flask, jsonify, render_template, request
import monitor

app = Flask(__name__)

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def dashboard():
    return render_template("index.html")


@app.route("/api/alerts")
def get_alerts():
    """Return all file-event records as JSON."""
    with monitor._lock:
        data = list(monitor.alerts)
    return jsonify(data)


@app.route("/api/status")
def get_status():
    """Return current monitor status and config."""
    return jsonify(monitor.get_status())


@app.route("/api/start", methods=["POST"])
def start():
    body = request.get_json(silent=True) or {}
    threshold = float(body.get("threshold", 4.5))
    watched_folder = body.get(
        "watched_folder",
        os.path.join(os.path.dirname(__file__), "watched_folder"),
    )
    monitor.set_config(threshold=threshold, watched_folder=watched_folder)
    ok = monitor.start_monitoring()
    return jsonify({"success": ok, "status": monitor.get_status()})


@app.route("/api/stop", methods=["POST"])
def stop():
    ok = monitor.stop_monitoring()
    return jsonify({"success": ok, "status": monitor.get_status()})


@app.route("/api/clear", methods=["POST"])
def clear():
    monitor.clear_alerts()
    return jsonify({"success": True})


# ── Bootstrap ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Auto-start monitoring on launch
    monitor.start_monitoring()
    app.run(debug=True, use_reloader=False, port=5000)
