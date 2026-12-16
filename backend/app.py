
import json
import sqlite3
import time

from flask import Flask, jsonify, request
from flask_cors import CORS

from backend.climate import (
    get_outdoor_temperature,
    calculate_climate_action,
    weather
)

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
    },    "cooling": {
        "name": "Living Room Cooling",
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
climate_mode = "AUTO"
last_temperature_update = time.time()
temperature_fraction = 0.0


# -----------------------------
# DATABASE RESTORE
# -----------------------------

def load_persistent_data():

    global home_mode
    global events
    global security_alert_active
    global climate_mode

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
            elif device_id == "climate_mode":
                climate_mode = state_data.get("mode", "AUTO")

        except (json.JSONDecodeError, TypeError):
            print("Invalid saved state:", device_id)

    cursor.execute(
        "SELECT message FROM events ORDER BY id DESC"
    )

    events = [row[0] for row in cursor.fetchall()]

    connection.close()

    for device_id, device_data in devices.items():

        if not any(item[0] == device_id for item in saved_states):
            save_state(device_id, device_data)

    if not any(item[0] == "home_mode" for item in saved_states):
        save_state("home_mode", {"mode": home_mode})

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
# AUTOMATIONS
# -----------------------------

def apply_automations():

    global security_alert_active
    global climate_mode

    # HOME: Motion detected -> Turn ON the lamp
    if (
        home_mode == "HOME"
        and devices["motion"]["state"] == "MOTION DETECTED"
    ):
        if devices["lamp"]["state"] != "ON":
            publish_message("home/lamp/command", "ON")
            devices["lamp"]["state"] = "ON"
            persist_device_state("lamp")
            save_command("lamp", "ON")
            add_event("Automation: Motion detected, lamp turned ON")

    # HOME: No motion -> Turn OFF the lamp
    elif (
        home_mode == "HOME"
        and devices["motion"]["state"] == "NO MOTION"
    ):
        if devices["lamp"]["state"] != "OFF":
            publish_message("home/lamp/command", "OFF")
            devices["lamp"]["state"] = "OFF"
            persist_device_state("lamp")
            save_command("lamp", "OFF")
            add_event("Automation: No motion, lamp turned OFF")

    # AWAY: Door opened -> Security alert
    if home_mode == "AWAY" and devices["door"]["state"] == "OPEN":
        if not security_alert_active:
            add_event("SECURITY ALERT: Door opened while AWAY")
            security_alert_active = True
    else:
        security_alert_active = False
climate_mode = "AUTO"
last_temperature_update = time.time()
temperature_fraction = 0.0


# -----------------------------
# GET ALL DEVICES
# -----------------------------

def update_simulated_temperature():

    global last_temperature_update, temperature_fraction

    current_time = time.time()
    elapsed = min(current_time - last_temperature_update, 30)
    last_temperature_update = current_time

    temperature = devices["temperature"]["value"]

    if devices["heating"]["state"] == "ON":
        temperature_fraction += (0.5 / 60) * elapsed

    elif devices["cooling"]["state"] == "ON":
        temperature_fraction -= (0.5 / 60) * elapsed

    temperature += temperature_fraction
    temperature = max(16.0, min(30.0, temperature))

    rounded_temperature = round(temperature, 1)
    temperature_fraction = temperature - rounded_temperature

    if rounded_temperature != devices["temperature"]["value"]:
        devices["temperature"]["value"] = rounded_temperature
        persist_device_state("temperature")

def apply_climate_automation():

    if climate_mode != "AUTO":
        return

    update_simulated_temperature()
    indoor_temperature = devices["temperature"]["value"]
    outdoor_temperature = get_outdoor_temperature()
    action = calculate_climate_action(indoor_temperature, outdoor_temperature)

    heating_state = "ON" if action == "HEATING" else "OFF"
    cooling_state = "ON" if action == "COOLING" else "OFF"

    for device_id, new_state in [
        ("heating", heating_state),
        ("cooling", cooling_state)
    ]:
        if devices[device_id]["state"] != new_state:
            devices[device_id]["state"] = new_state
            persist_device_state(device_id)
            save_command(device_id, new_state)
            add_event(
                f"Climate automation: {device_id} changed to {new_state}"
            )

@app.route("/api/devices", methods=["GET"])
def get_devices():

    if climate_mode == "AUTO":
        apply_climate_automation()
    else:
        update_simulated_temperature()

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

        if command == "ON" and climate_mode == "AUTO":
            return jsonify({"error": "Switch climate mode to MANUAL first"}), 400

        if command == "ON" and devices["cooling"]["state"] == "ON":
            return jsonify({"error": "Turn cooling OFF before heating"}), 400
        devices["heating"]["state"] = command

        persist_device_state("heating")

        save_command("heating", command)

        add_event(f"Heating changed to {command}")

    # COOLING
    elif device == "cooling":

        if command not in ["ON", "OFF"]:
            return jsonify({"error": "Invalid command"}), 400

        if command == "ON" and climate_mode == "AUTO":
            return jsonify({"error": "Switch climate mode to MANUAL first"}), 400

        if command == "ON" and devices["heating"]["state"] == "ON":
            return jsonify({"error": "Turn heating OFF before cooling"}), 400

        devices["cooling"]["state"] = command
        persist_device_state("cooling")
        save_command("cooling", command)
        add_event(f"Cooling changed to {command}")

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

        # Apply motion automation
        apply_automations()

    # DOOR
    elif device == "door":

        if command not in ["OPEN", "CLOSED"]:
            return jsonify({"error": "Invalid command"}), 400

        devices["door"]["state"] = command

        persist_device_state("door")

        save_command("door", command)

        add_event("Door state: " + command)

        apply_automations()

    # TEMPERATURE SENSOR
    elif device == "temperature":

        return jsonify({
            "error": "Temperature sensor is read-only"
        }), 400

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
        "mode": home_mode,
        "security_alert_active": security_alert_active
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

    # AWAY: Turn OFF the lamp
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


# -----------------------------
# SMART CLIMATE API
# -----------------------------

@app.route("/api/climate", methods=["GET"])
def get_climate():

    outdoor_temperature = get_outdoor_temperature()

    return jsonify({
        "mode": climate_mode,
        "indoor_temperature": devices["temperature"]["value"],
        "outdoor_temperature": outdoor_temperature,
        "weather_status": weather["description"],
        "heating": devices["heating"]["state"],
        "cooling": devices["cooling"]["state"]
    })


@app.route("/api/climate/mode", methods=["POST"])
def change_climate_mode():

    global climate_mode

    data = request.get_json(silent=True) or {}
    mode = data.get("mode")

    if mode not in ["AUTO", "MANUAL"]:
        return jsonify({"error": "Invalid climate mode"}), 400

    climate_mode = mode

    save_state("climate_mode", {"mode": climate_mode})
    save_command("climate_mode", mode)
    add_event("Climate mode changed to " + mode)

    if mode == "AUTO":
        apply_climate_automation()

    return jsonify({"mode": climate_mode})

if __name__ == "__main__":

    init_db()

    load_persistent_data()

    set_message_handler(handle_mqtt_message)

    connect_mqtt()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False
    )
