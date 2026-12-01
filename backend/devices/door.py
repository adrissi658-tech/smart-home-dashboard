
class Door:
    def __init__(self, device_id, name):
        self.device_id = device_id
        self.name = name
        self.state = "CLOSED"

    def open_door(self):
        self.state = "OPEN"
        return self.state

    def close_door(self):
        self.state = "CLOSED"
        return self.state

    def get_state(self):
        return self.state
