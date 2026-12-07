
from flask import Flask, request, jsonify
from datetime import datetime, timezone

app = Flask(__name__)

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

    if not all(map(lambda value: value > 0, [entry, stop_loss, take_profit])):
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

    print("\nNew validated trading signal:")
    print(signal)

    return jsonify({
        "message": message,
        "signal": signal
    }), 200


if __name__ == "__main__":
    app.run(debug=True, port=5000)
