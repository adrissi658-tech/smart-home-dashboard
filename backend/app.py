
import json
import sqlite3

from flask import Flask, jsonify, request
from flask_cors import CORS

from backend.mqtt_client import (
    connect_mqtt,
    publish_message,
    set_message_handler
)

from backend.database import (
    DATABASE_PATH,
    init_db,
    save_state,
    save_command,
    save_event
)


app = Flask(__name__)
CORS(app)


# -----------------------------
# DEVICES
# -----------------------------

devices = {
    "lamp": {
        "name": "Living Room Lamp",
        "state": "OFF"
    },
    "heating": {
        "name": "Living Room Heating",
        "state": "OFF"
    },
    "temperature": {
        "name": "Temperature Sensor",
        "value": 22.0
    },
    "motion": {
        "name": "Motion Sensor",
        "state": "NO MOTION"
    },
    "door": {
        "name": "Main Door",
        "state": "CLOSED"
    }
}

home_mode = "HOME"
events = []
security_alert_active = False


# -----------------------------
# DATABASE RESTORE
# -----------------------------

def load_persistent_data():

    global home_mode
    global events
    global security_alert_active

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute(
        "SELECT device_id, state FROM device_states"
    )

    saved_states = cursor.fetchall()

    for device_id, saved_state in saved_states:

        try:
            state_data = json.loads(saved_state)

            if device_id in devices:
                devices[device_id].update(state_data)

            elif device_id == "home_mode":
                home_mode = state_data.get("mode", "HOME")

        except (json.JSONDecodeError, TypeError):
            print("Invalid saved state:", device_id)

    cursor.execute(
        "SELECT message FROM events ORDER BY id DESC"
    )

    events = [row[0] for row in cursor.fetchall()]

    connection.close()

    # Save initial states if they do not exist yet
    for device_id, device_data in devices.items():

        if not any(item[0] == device_id for item in saved_states):
            save_state(device_id, device_data)

    if not any(item[0] == "home_mode" for item in saved_states):
        save_state("home_mode", {"mode": home_mode})

    # Avoid repeating an alert after a restart
    if home_mode == "AWAY" and devices["door"]["state"] == "OPEN":
        security_alert_active = True

    print("Persistent data restored successfully!")


# -----------------------------
# SAVE DEVICE STATE
# -----------------------------

def persist_device_state(device_id):

    save_state(device_id, devices[device_id])


# -----------------------------
# EVENTS
# -----------------------------

def add_event(message):

    events.insert(0, message)

    save_event(message)

    print("EVENT:", message)


# -----------------------------
# MQTT MESSAGE HANDLER
# -----------------------------

def handle_mqtt_message(topic, payload):

    print("MQTT received:", topic, payload)

    if topic == "home/lamp/command":

        if payload in ["ON", "OFF"]:

            devices["lamp"]["state"] = payload

            persist_device_state("lamp")

            add_event(f"Lamp updated via MQTT: {payload}")


# -----------------------------
# SECURITY AUTOMATION
# -----------------------------

def apply_automations():

    global security_alert_active

    if home_mode == "AWAY" and devices["door"]["state"] == "OPEN":

        if not security_alert_active:

            add_event(
                "SECURITY ALERT: Door opened while AWAY"
            )

            security_alert_active = True

    else:
        security_alert_active = False


# -----------------------------
# GET ALL DEVICES
# -----------------------------

@app.route("/api/devices", methods=["GET"])
def get_devices():

    return jsonify(devices)


# -----------------------------
# CONTROL DEVICES
# -----------------------------

@app.route("/api/devices/<device>", methods=["POST"])
def control_device(device):

    data = request.get_json(silent=True) or {}
    command = data.get("command")

    if device not in devices:
        return jsonify({"error": "Unknown device"}), 404

    # LAMP
    if device == "lamp":

        if command not in ["ON", "OFF"]:
            return jsonify({"error": "Invalid command"}), 400

        publish_message("home/lamp/command", command)

        devices["lamp"]["state"] = command

        persist_device_state("lamp")

        save_command("lamp", command)

        add_event(f"Lamp changed to {command}")

    # HEATING
    elif device == "heating":

        if command not in ["ON", "OFF"]:
            return jsonify({"error": "Invalid command"}), 400

        devices["heating"]["state"] = command

        persist_device_state("heating")

        save_command("heating", command)

        add_event(f"Heating changed to {command}")

    # MOTION SENSOR
    elif device == "motion":

        if command not in ["DETECTED", "CLEAR"]:
            return jsonify({"error": "Invalid command"}), 400

        if command == "DETECTED":
            devices["motion"]["state"] = "MOTION DETECTED"
        else:
            devices["motion"]["state"] = "NO MOTION"

        persist_device_state("motion")

        save_command("motion", command)

        if command == "CLEAR" or home_mode == "HOME":

            publish_message(
                "home/motion/state",
                devices["motion"]["state"]
            )

        add_event("Motion sensor: " + devices["motion"]["state"])

    # DOOR
    elif device == "door":

        if command not in ["OPEN", "CLOSED"]:
            return jsonify({"error": "Invalid command"}), 400

        devices["door"]["state"] = command

        persist_device_state("door")

        save_command("door", command)

        add_event("Door state: " + command)

        apply_automations()

    return jsonify({
        "device": device,
        "state": devices[device].get("state"),
        "message": "Command executed successfully"
    })


# -----------------------------
# GET HOME MODE
# -----------------------------

@app.route("/api/mode", methods=["GET"])
def get_mode():

    return jsonify({
        "mode": home_mode
    })


# -----------------------------
# CHANGE HOME MODE
# -----------------------------

@app.route("/api/mode", methods=["POST"])
def change_mode():

    global home_mode

    data = request.get_json(silent=True) or {}
    mode = data.get("mode")

    if mode not in ["HOME", "AWAY"]:
        return jsonify({"error": "Invalid mode"}), 400

    home_mode = mode

    save_state("home_mode", {"mode": home_mode})

    save_command("home_mode", mode)

    add_event("Home mode changed to " + mode)

    # AWAY AUTOMATION: TURN OFF LAMP
    if mode == "AWAY":

        publish_message("home/lamp/command", "OFF")

        devices["lamp"]["state"] = "OFF"

        persist_device_state("lamp")

        save_command("lamp", "OFF")

        add_event(
            "Automation: Lamp turned OFF because mode is AWAY"
        )

    apply_automations()

    return jsonify({
        "mode": home_mode,
        "lamp": devices["lamp"]["state"]
    })


# -----------------------------
# GET EVENT JOURNAL
# -----------------------------

@app.route("/api/events", methods=["GET"])
def get_events():

    return jsonify(events)


# -----------------------------
# START APPLICATION
# -----------------------------

if __name__ == "__main__":

    init_db()

    load_persistent_data()

    set_message_handler(handle_mqtt_message)

    connect_mqtt()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )
