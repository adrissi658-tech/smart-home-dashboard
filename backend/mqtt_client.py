
import json
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


BROKER = "localhost"
PORT = 1883

message_handler = None


def set_message_handler(handler):
    global message_handler
    message_handler = handler


client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id="smart_home_backend"
)


# -----------------------------
# MQTT CONNECTION
# -----------------------------

def on_connect(client, userdata, flags, reason_code, properties):

    if reason_code == 0:
        print("Connected to MQTT Broker successfully!")
        client.subscribe("home/#")
    else:
        print("MQTT connection failed:", reason_code)


# -----------------------------
# RECEIVE MQTT MESSAGE
# -----------------------------

def on_message(client, userdata, message):

    try:
        raw_payload = message.payload.decode()

        data = json.loads(raw_payload)

        # Validate JSON structure
        if not isinstance(data, dict):
            raise ValueError("Message must be a JSON object")

        device_id = data.get("device_id")
        timestamp = data.get("timestamp")
        values = data.get("values")

        if not device_id or not timestamp or not isinstance(values, dict):
            print("Invalid MQTT JSON message:", raw_payload)
            return

        # Extract device state
        payload = values.get("state", values.get("value"))

        if payload is None:
            print("Missing state/value in MQTT message")
            return

        print(
            f"Message received: {message.topic} "
            f"-> {device_id}: {payload}"
        )

    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:

        print("Invalid MQTT message:", error)
        return

    if message_handler is not None:
        message_handler(message.topic, str(payload))


client.on_connect = on_connect
client.on_message = on_message


# -----------------------------
# CONNECT
# -----------------------------

def connect_mqtt():

    try:
        client.connect(BROKER, PORT, 60)
        client.loop_start()

    except OSError as error:
        print("MQTT connection error:", error)


# -----------------------------
# PUBLISH JSON MESSAGE
# -----------------------------

def publish_message(topic, message):

    if not client.is_connected():
        print("MQTT Error: Client is not connected!")
        return False

    device_id = topic.split("/")[1]

    payload = {
        "device_id": device_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "values": {
            "state": message
        }
    }

    json_message = json.dumps(payload)

    result = client.publish(topic, json_message)

    if result.rc == mqtt.MQTT_ERR_SUCCESS:

        print(f"Published JSON: {topic} -> {json_message}")
        return True

    else:
        print("MQTT Publish failed:", result.rc)
        return False


# -----------------------------
# DISCONNECT
# -----------------------------

def disconnect_mqtt():

    client.loop_stop()
    client.disconnect()
