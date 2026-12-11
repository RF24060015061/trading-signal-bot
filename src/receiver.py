
import json
import uuid
from pathlib import Path

from flask import Flask, request, jsonify
from datetime import datetime, timezone, timedelta

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SIGNALS_FILE = DATA_DIR / "signals.json"

DATA_DIR.mkdir(exist_ok=True)

VALID_TIMEFRAMES = ["5m", "15m", "1h", "4h"]
VALID_DIRECTIONS = ["BUY", "SELL"]

REQUIRED_FIELDS = [
    "market",
    "timeframe",
    "direction",
    "strategy",
    "entry",
    "stop_loss",
    "take_profit"
]

def expire_signals(signals):
    now = datetime.now(timezone.utc)

    for signal in signals:
        if signal.get("status") == "ACTIVE" and "expires_at" in signal:
            expiry_time = datetime.fromisoformat(signal["expires_at"])

            if expiry_time <= now:
                signal["status"] = "EXPIRED"

    return signals
def save_signal(signal):
    DATA_DIR.mkdir(exist_ok=True)

    if SIGNALS_FILE.exists():
        with open(SIGNALS_FILE, "r") as file:
            signals = json.load(file)
    else:
        signals = []

    signal["id"] = str(uuid.uuid4())
    signal["status"] = "ACTIVE"
    signal["expires_at"] = (
        datetime.now(timezone.utc) + timedelta(hours=24)
    ).isoformat()

    signals.append(signal)

    with open(SIGNALS_FILE, "w") as file:
        json.dump(signals, file, indent=4)

    return signal


def validate_signal(signal):
    if not isinstance(signal, dict):
        return False, "Signal must be a JSON object"

    missing_fields = [
        field for field in REQUIRED_FIELDS
        if field not in signal
    ]

    if missing_fields:
        return False, f"Missing fields: {missing_fields}"

    if not isinstance(signal["market"], str) or not signal["market"].strip():
        return False, "Invalid market name"

    if signal["timeframe"] not in VALID_TIMEFRAMES:
        return False, "Invalid timeframe"

    if signal["direction"] not in VALID_DIRECTIONS:
        return False, "Invalid direction"

    if not isinstance(signal["strategy"], str) or not signal["strategy"].strip():
        return False, "Invalid strategy"

    try:
        entry = float(signal["entry"])
        stop_loss = float(signal["stop_loss"])
        take_profit = float(signal["take_profit"])
    except (ValueError, TypeError):
        return False, "Prices must be numeric"

    if not all(value > 0 for value in [entry, stop_loss, take_profit]):
        return False, "Prices must be greater than zero"

    if signal["direction"] == "BUY":
        if not stop_loss < entry < take_profit:
            return False, "Invalid BUY price arrangement"

    if signal["direction"] == "SELL":
        if not take_profit < entry < stop_loss:
            return False, "Invalid SELL price arrangement"

    return True, "Signal validated successfully"


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Trading Signal Bot is running!",
        "status": "online"
    })


@app.route("/webhook", methods=["POST"])
def receive_signal():
    signal = request.get_json(silent=True)

    valid, message = validate_signal(signal)

    if not valid:
        return jsonify({"error": message}), 400

    signal["received_at"] = datetime.now(timezone.utc).isoformat()

    signal = save_signal(signal)

    print("\nNew validated trading signal:")
    print(signal)

    return jsonify({
        "message": message,
        "signal": signal
    }), 200


@app.route("/signals", methods=["GET"])
def get_signals():

    if not SIGNALS_FILE.exists():
        return jsonify({"signals": [], "count": 0}), 200

    with open(SIGNALS_FILE, "r") as file:
        signals = json.load(file)
        signals = expire_signals(signals)

    with open(SIGNALS_FILE, "w") as file:
        json.dump(signals, file, indent=4)

    market = request.args.get("market")

    if market:
        signals = [
            signal for signal in signals
            if signal["market"].lower() == market.lower()
        ]

    timeframe = request.args.get("timeframe")

    if timeframe:
        signals = [
            signal for signal in signals
            if signal["timeframe"].lower() == timeframe.lower()
        ]

    direction = request.args.get("direction")

    if direction:
        signals = [
            signal for signal in signals
            if signal["direction"].lower() == direction.lower()
        ]

    strategy = request.args.get("strategy")

    if strategy:
        signals = [
            signal for signal in signals
            if signal["strategy"].lower() == strategy.lower()
        ]

    status = request.args.get("status")

    if status:
        signals = [
            signal for signal in signals
            if signal.get("status", "").lower() == status.lower()
        ]

    sort_order = request.args.get("sort", "newest").lower()

    if sort_order == "newest":
        signals.sort(
            key=lambda signal: signal.get("received_at", ""),
            reverse=True
        )

    elif sort_order == "oldest":
        signals.sort(
            key=lambda signal: signal.get("received_at", "")
        )

    else:
        return jsonify({"error": "Invalid sort order"}), 400

    return jsonify({
        "count": len(signals),
        "signals": signals
    }), 200



@app.route("/signals/<signal_id>/status", methods=["PUT"])
def update_signal_status(signal_id):
    if not SIGNALS_FILE.exists():
        return jsonify({"error": "No signals found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or "status" not in data:
        return jsonify({"error": "Status is required"}), 400

    allowed_statuses = ["ACTIVE", "TP HIT", "SL HIT", "CANCELLED"]
    new_status = data["status"]

    if new_status not in allowed_statuses:
        return jsonify({"error": "Invalid status"}), 400

    with open(SIGNALS_FILE, "r") as file:
        signals = json.load(file)

    for signal in signals:
        if signal["id"] == signal_id:
            signal["status"] = new_status

            with open(SIGNALS_FILE, "w") as file:
                json.dump(signals, file, indent=4)

            return jsonify({
                "message": "Signal status updated successfully",
                "signal": signal
            }), 200

        return jsonify({"error": "Signal not found"}), 404
   
@app.route("/signals/<signal_id>", methods=["PUT"])
def update_signal(signal_id):

    if not SIGNALS_FILE.exists():
        return jsonify({"error": "No signals found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Update data is required"}), 400

    allowed_fields = set(REQUIRED_FIELDS)

    if not set(data.keys()).issubset(allowed_fields):
        return jsonify({"error": "Invalid update fields"}), 400

    with open(SIGNALS_FILE, "r") as file:
        signals = json.load(file)

    for signal in signals:
        if signal["id"] == signal_id:

            updated_signal = signal.copy()
            updated_signal.update(data)

            is_valid, message = validate_signal(updated_signal)

            if not is_valid:
                return jsonify({"error": message}), 400

            signal.update(data)

            with open(SIGNALS_FILE, "w") as file:
                json.dump(signals, file, indent=4)

            return jsonify({
                "message": "Signal updated successfully",
                "signal": signal
            }), 200

    return jsonify({"error": "Signal not found"}), 404
     
@app.route("/signals/<signal_id>", methods=["GET"])
def get_signal_by_id(signal_id):

    if not SIGNALS_FILE.exists():
        return jsonify({"error": "No signals found"}), 404

    with open(SIGNALS_FILE, "r") as file:
        signals = json.load(file)

    signals = expire_signals(signals)

    with open(SIGNALS_FILE, "w") as file:
        json.dump(signals, file, indent=4)

    for signal in signals:
        if signal["id"] == signal_id:
            return jsonify({"signal": signal}), 200

    return jsonify({"error": "Signal not found"}), 404
@app.route("/signals/<signal_id>", methods=["DELETE"])
def delete_signal(signal_id):
    if not SIGNALS_FILE.exists():
        return jsonify({"error": "No signals found"}), 404

    with open(SIGNALS_FILE, "r") as file:
        signals = json.load(file)

    updated_signals = [
        signal for signal in signals
        if signal["id"] != signal_id
    ]

    if len(updated_signals) == len(signals):
        return jsonify({"error": "Signal not found"}), 404

    with open(SIGNALS_FILE, "w") as file:
        json.dump(updated_signals, file, indent=4)

    return jsonify({
        "message": "Signal deleted successfully",
        "remaining_count": len(updated_signals)
    }), 200
@app.route("/statistics", methods=["GET"])
def get_statistics():

    if not SIGNALS_FILE.exists():
        return jsonify({
            "total": 0,
            "active": 0,
            "expired": 0,
            "tp_hit": 0,
            "sl_hit": 0,
            "cancelled": 0
        }), 200

    with open(SIGNALS_FILE, "r") as file:
        signals = json.load(file)

    signals = expire_signals(signals)

    with open(SIGNALS_FILE, "w") as file:
        json.dump(signals, file, indent=4)

    statistics = {
        "total": len(signals),
        "active": sum(1 for s in signals if s.get("status") == "ACTIVE"),
        "expired": sum(1 for s in signals if s.get("status") == "EXPIRED"),
        "tp_hit": sum(1 for s in signals if s.get("status") == "TP HIT"),
        "sl_hit": sum(1 for s in signals if s.get("status") == "SL HIT"),
        "cancelled": sum(1 for s in signals if s.get("status") == "CANCELLED")
    }

    return jsonify(statistics), 200

if __name__ == "__main__":
    app.run(debug=True, port=5000)
