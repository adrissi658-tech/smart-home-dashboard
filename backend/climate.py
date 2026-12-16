import requests
import time


# Oujda coordinates
LATITUDE = 34.6814
LONGITUDE = -1.9086

# Indoor comfort settings
TARGET_TEMPERATURE = 22.0
MIN_TEMPERATURE = 21.0
MAX_TEMPERATURE = 23.0

# Outdoor weather thresholds
COLD_OUTDOOR_LIMIT = 10.0
HOT_OUTDOOR_LIMIT = 35.0

WEATHER_CACHE_SECONDS = 300
last_weather_update = 0

weather = {
    "outdoor_temperature": None,
    "description": "Weather not loaded"
}


def get_outdoor_temperature():

    global last_weather_update

    if (
        weather["outdoor_temperature"] is not None
        and time.time() - last_weather_update < WEATHER_CACHE_SECONDS
    ):
        return weather["outdoor_temperature"]
    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "current": "temperature_2m"
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=10
        )

        response.raise_for_status()

        data = response.json()
        temperature = float(data["current"]["temperature_2m"])

        weather["outdoor_temperature"] = temperature
        weather["description"] = "Weather updated successfully"
        last_weather_update = time.time()

        return temperature

    except (requests.RequestException, KeyError, TypeError, ValueError) as error:

        weather["description"] = str(error)

        return None


def calculate_climate_action(indoor_temperature, outdoor_temperature=None):

    if indoor_temperature < MIN_TEMPERATURE:
        return "HEATING"

    if indoor_temperature > MAX_TEMPERATURE:
        return "COOLING"

    return "OFF"
