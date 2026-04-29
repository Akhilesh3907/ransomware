import os
import time
import logging
import threading
from datetime import datetime

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from entropy import calculate_entropy, classify_entropy

# ── Logging setup ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── Shared state (thread-safe via lock) ────────────────────────────────────────
_lock = threading.Lock()
alerts: list[dict] = []          # All file events
_observer: Observer | None = None
_is_running = False

# Default config (can be overridden via set_config)
_config = {
    "threshold": 4.5,
    "watched_folder": os.path.join(os.path.dirname(__file__), "watched_folder"),
}


def set_config(threshold: float = 4.5, watched_folder: str | None = None):
    """Update monitoring configuration."""
    _config["threshold"] = threshold
    if watched_folder:
        _config["watched_folder"] = watched_folder


def get_status() -> dict:
    return {
        "running": _is_running,
        "threshold": _config["threshold"],
        "watched_folder": _config["watched_folder"],
        "total_events": len(alerts),
        "suspicious_count": sum(1 for a in alerts if a["status"] == "Suspicious"),
    }


def clear_alerts():
    with _lock:
        alerts.clear()
    logger.info("Alert log cleared.")


# ── Event handler ──────────────────────────────────────────────────────────────
class EntropyEventHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            self._process(event.src_path, "created")

    def on_modified(self, event):
        if not event.is_directory:
            self._process(event.src_path, "modified")

    def _process(self, path: str, event_type: str):
        # Brief wait so the file write is flushed
        time.sleep(0.1)

        entropy = calculate_entropy(path)
        threshold = _config["threshold"]
        status = classify_entropy(entropy, threshold)
        filename = os.path.basename(path)

        record = {
            "id": int(time.time() * 1000),
            "filename": filename,
            "path": path,
            "entropy": entropy,
            "threshold": threshold,
            "status": status,
            "event": event_type,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        with _lock:
            alerts.insert(0, record)     # newest first
            if len(alerts) > 500:        # cap memory usage
                alerts.pop()

        level = logging.WARNING if status == "Suspicious" else logging.INFO
        logger.log(
            level,
            "%-12s | entropy=%.4f | status=%-10s | %s",
            event_type.upper(),
            entropy,
            status,
            filename,
        )


# ── Observer lifecycle ─────────────────────────────────────────────────────────
def start_monitoring() -> bool:
    global _observer, _is_running

    if _is_running:
        logger.warning("Monitor already running.")
        return False

    folder = _config["watched_folder"]
    os.makedirs(folder, exist_ok=True)

    handler = EntropyEventHandler()
    _observer = Observer()
    _observer.schedule(handler, folder, recursive=True)
    _observer.start()
    _is_running = True
    logger.info("Monitoring started → %s  (threshold=%.1f)", folder, _config["threshold"])
    return True


def stop_monitoring() -> bool:
    global _observer, _is_running

    if not _is_running or _observer is None:
        logger.warning("Monitor is not running.")
        return False

    _observer.stop()
    _observer.join()
    _observer = None
    _is_running = False
    logger.info("Monitoring stopped.")
    return True
