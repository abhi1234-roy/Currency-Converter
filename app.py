from flask import Flask, request, jsonify, send_from_directory
import requests
import json
import os
from datetime import datetime, timezone

APP_ROOT = os.path.dirname(os.path.abspath(__file__))
CACHE_FILE = os.path.join(APP_ROOT, "rates.json")
CACHE_TTL_SECONDS = 60 * 60  # 1 hour

app = Flask(__name__, static_folder="static", static_url_path="/static")


def load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_cache(cache):
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f)
    except Exception:
        pass


def fetch_rate(from_cc: str, to_cc: str, cache: dict):
    """
    Return tuple (rate: float, source: str)
    source: "live", "cache", or "cache-stale"
    Raises ValueError on failure if no cached rate available.
    """
    key = f"{from_cc}_{to_cc}"
    now_ts = int(datetime.now(tz=timezone.utc).timestamp())

    # check cache
    if key in cache:
        item = cache[key]
        try:
            ts = int(item.get("timestamp", 0))
            rate = float(item.get("rate"))
            if now_ts - ts < CACHE_TTL_SECONDS:
                return rate, "cache"
        except Exception:
            pass

    # fetch live
    try:
        url = f"https://api.exchangerate.host/convert?from={from_cc}&to={to_cc}&amount=1"
        resp = requests.get(url, timeout=8)
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, dict):
            info = data.get("info") or {}
            rate = info.get("rate")
            if rate is None:
                rate = data.get("result")
            if rate is None:
                raise ValueError("Unexpected API response structure")
            rate = float(rate)
            cache[key] = {"rate": rate, "timestamp": now_ts}
            save_cache(cache)
            return rate, "live"
        else:
            raise ValueError("Unexpected API response format")
    except Exception as e:
        # fallback to cached rate (even if stale)
        if key in cache:
            try:
                item = cache[key]
                rate = float(item.get("rate"))
                return rate, "cache-stale"
            except Exception:
                pass
        raise ValueError(f"Failed to get rate: {e}")


@app.route("/")
def index():
    # Serve the static index.html
    return send_from_directory("static", "index.html")


@app.route("/api/convert", methods=["POST"])
def convert_api():
    """
    Expect JSON: {"amount": 12.5, "from": "USD", "to": "INR"}
    Returns JSON: {"success": True, "converted": 1043.21, "rate": 83.456, "source":"live"}
    """
    data = request.get_json(force=True, silent=True)
    print("Incoming data:", data) 
    if not data:
        return jsonify({"success": False, "error": "Invalid JSON body"}), 400

    try:
        amount = float(str(data.get("amount", "")).replace(",", ""))
    except Exception:
        return jsonify({"success": False, "error": "Invalid amount"}), 400

    from_cc = str(data.get("from", "")).strip().upper()
    to_cc = str(data.get("to", "")).strip().upper()

    if not from_cc or not to_cc:
        return jsonify({"success": False, "error": "Missing currency codes"}), 400

    cache = load_cache()
    try:
        rate, source = fetch_rate(from_cc, to_cc, cache)
        print("Rate fetched:", rate, "source:", source)

        converted = amount * rate
        return jsonify({
            "success": True,
            "amount": amount,
            "from": from_cc,
            "to": to_cc,
            "rate": rate,
            "converted": converted,
            "source": source
        })
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    # Run dev server
    app.run(host="127.0.0.1", port=5000, debug=True)

