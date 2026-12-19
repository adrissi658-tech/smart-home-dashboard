#!/bin/sh
PASSWORD_FILE="/mosquitto/auth/passwordfile"
mkdir -p /mosquitto/auth
if [ ! -f "$PASSWORD_FILE" ]; then
    mosquitto_passwd -b -c "$PASSWORD_FILE" novara_demo Novara2026
    echo "Novara MQTT credentials created."
else
    echo "Novara MQTT credentials already exist."
fi
