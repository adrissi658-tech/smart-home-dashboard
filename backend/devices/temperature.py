
class TemperatureSensor:
    def __init__(self, device_id, name, temperature=22.0):
        self.device_id = device_id
        self.name = name
        self.temperature = temperature

    def read_temperature(self):
        return self.temperature

    def set_temperature(self, value):
        self.temperature = value
        return self.temperature
