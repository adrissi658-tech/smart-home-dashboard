
class MotionSensor:
    def __init__(self, device_id, name):
        self.device_id = device_id
        self.name = name
        self.motion_detected = False

    def detect_motion(self):
        self.motion_detected = True
        return self.motion_detected

    def stop_motion(self):
        self.motion_detected = False
        return self.motion_detected

    def get_state(self):
        return self.motion_detected
