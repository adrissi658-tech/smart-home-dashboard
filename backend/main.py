
from devices.lamp import Lamp
from devices.heating import Heating
from devices.temperature import TemperatureSensor
from devices.door import Door

# Create devices
lamp = Lamp("L001", "Living Room Lamp")
heating = Heating("H001", "Living Room Heating")
temperature = TemperatureSensor("T001", "Temperature Sensor")
door = Door("D001", "Main Door")

# Test lamp
print("Lamp:", lamp.turn_on())

# Test heating
print("Heating:", heating.turn_on())

# Read temperature
print("Temperature:", temperature.read_temperature())


# Open door
print("Door:", door.open_door())
