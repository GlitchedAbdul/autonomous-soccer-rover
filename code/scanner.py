from machine import Pin, PWM, time_pulse_us
import time

class Scanner:
    def __init__(self, trig_pin=11, echo_pin=10, servo_pin=9):
        self.trig = Pin(trig_pin, Pin.OUT)
        self.echo = Pin(echo_pin, Pin.IN)
        self.servo = PWM(Pin(servo_pin))
        self.servo.freq(50)

    def _set_angle(self, deg):
        # 0-180 degrees to duty
        min_duty = 1638
        max_duty = 8192
        duty = int(min_duty + (deg / 180) * (max_duty - min_duty))
        self.servo.duty_u16(duty)
        time.sleep_ms(300)  # wait for servo to reach position

    def _get_distance(self):
        self.trig.low()
        time.sleep_us(2)
        self.trig.high()
        time.sleep_us(10)
        self.trig.low()
        try:
            duration = time_pulse_us(self.echo, 1, 30000)
        except OSError:
            return 999
        return (duration * 0.0343) / 2

    def find_object(self, threshold=50):
        """
        Sweeps 0-180 degrees, returns (distance, angle) of closest
        object under threshold. Returns (None, None) if nothing found.
        """
        best_distance = threshold
        best_angle = None

        for angle in range(0, 181, 15):  # sweep in 15 degree steps
            self._set_angle(angle)
            dist = self._get_distance()

            print(f"[SCAN] angle={angle} dist={dist:.1f}cm")

            if dist < best_distance:
                best_distance = dist
                best_angle = angle

        # Return servo to center
        self._set_angle(90)

        if best_angle is None:
            return None, None

        return best_distance, best_angle
