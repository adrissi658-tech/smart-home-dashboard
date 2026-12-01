
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

devices = {
    "lamp": {"name": "Living Room Lamp", "state": "OFF"},
    "heating": {"name": "Living Room Heating", "state": "OFF"},
    "temperature": {"name": "Temperature Sensor", "value": 22.0},
    "motion": {"name": "Motion Sensor", "state": "NO MOTION"},
    "door": {"name": "Main Door", "state": "CLOSED"}
}

home_mode = "HOME"
events = []


def add_event(message):
    events.insert(0, message)
    print("EVENT:", message)


def apply_automations():

    if home_mode == "HOME":
        if devices["motion"]["state"] == "MOTION DETECTED":
            if devices["lamp"]["state"] != "ON":
                devices["lamp"]["state"] = "ON"
                add_event("Motion detected: Lamp turned ON")

    if home_mode == "AWAY":
        if devices["door"]["state"] == "OPEN":
            add_event("SECURITY ALERT: Door opened while AWAY")


@app.route("/api/devices", methods=["GET"])
def get_devices():
    return jsonify(devices)


@app.route("/api/devices/<device>", methods=["POST"])
def control_device(device):

    data = request.get_json(silent=True) or {}
    command = data.get("command")

    if device in ["lamp", "heating"]:

        if command not in ["ON", "OFF"]:
            return jsonify({"error": "Invalid command"}), 400

        devices[device]["state"] = command
        add_event(f"{device} changed to {command}")

    elif device == "motion":

        if command not in ["DETECTED", "CLEAR"]:
            return jsonify({"error": "Invalid command"}), 400

        devices["motion"]["state"] = (
            "MOTION DETECTED" if command == "DETECTED"
            else "NO MOTION"
        )

        add_event("Motion sensor: " + devices["motion"]["state"])
        apply_automations()

    elif device == "door":

        if command not in ["OPEN", "CLOSED"]:
            return jsonify({"error": "Invalid command"}), 400

        devices["door"]["state"] = command
        add_event("Door state: " + command)
        apply_automations()

    else:
        return jsonify({"error": "Unknown device"}), 404

    return jsonify({
        "device": device,
        "state": devices[device]["state"],
        "message": "Command executed successfully"
    })


@app.route("/api/mode", methods=["GET"])
def get_mode():
    return jsonify({"mode": home_mode})


@app.route("/api/mode", methods=["POST"])
def change_mode():
    global home_mode

    data = request.get_json(silent=True) or {}
    mode = data.get("mode")

    if mode not in ["HOME", "AWAY"]:
        return jsonify({"error": "Invalid mode"}), 400

    home_mode = mode
    add_event("Home mode changed to " + mode)
    apply_automations()

    return jsonify({"mode": home_mode})


@app.route("/api/events", methods=["GET"])
def get_events():
    return jsonify(events)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)

