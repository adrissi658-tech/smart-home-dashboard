
class Heating:
    def __init__(self, device_id, name):
        self.device_id = device_id
        self.name = name
        self.state = "OFF"

    def turn_on(self):
        self.state = "ON"
        return self.state

    def turn_off(self):
        self.state = "OFF"
        return self.state

    def get_state(self):
        return self.state
