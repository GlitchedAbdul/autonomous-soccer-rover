# motors.py
import time
from machine import Pin
import encoder

FAULT_LEFT   = Pin(28, Pin.IN, Pin.PULL_UP)
FAULT_RIGHT  = Pin(27, Pin.IN, Pin.PULL_UP)
FAULT_ACTIVE = 1

class MotorDriver:
    def __init__(self, l_in1, l_in2, r_in1, r_in2):
        self.L_IN1 = Pin(l_in1, Pin.OUT)
        self.L_IN2 = Pin(l_in2, Pin.OUT)
        self.R_IN1 = Pin(r_in1, Pin.OUT)
        self.R_IN2 = Pin(r_in2, Pin.OUT)
        self.loop_delay = 20
        self.stop_buffer = 0.0
        self.turn_time_90 = 300
        self.fault_latched = False
    def fault_detected(self):
        count = 0
        for _ in range(5):
            if FAULT_LEFT.value() == FAULT_ACTIVE or FAULT_RIGHT.value() == FAULT_ACTIVE:
                count += 1
            time.sleep(0.005)
        return count >= 3
    def stop(self):
        self.L_IN1.value(0); self.L_IN2.value(0)
        self.R_IN1.value(0); self.R_IN2.value(0)
    def forward(self):
        self.L_IN1.value(1); self.L_IN2.value(0)
        self.R_IN1.value(1); self.R_IN2.value(0)
    def backward(self):
        self.L_IN1.value(0); self.L_IN2.value(1)
        self.R_IN1.value(0); self.R_IN2.value(1)
    def turn_left_raw(self):
        self.L_IN1.value(0); self.L_IN2.value(1)
        self.R_IN1.value(1); self.R_IN2.value(0)
    def turn_right_raw(self):
        self.L_IN1.value(1); self.L_IN2.value(0)
        self.R_IN1.value(0); self.R_IN2.value(1)
    def drive_cm(self, target_cm):
        print('[MOTOR] Driving', target_cm, 'cm')
        encoder.reset()
        self.forward()
        target = target_cm - self.stop_buffer
        while encoder.avg_cm() < target:
            time.sleep_ms(self.loop_delay)
        self.stop()
        print('[MOTOR] Done')
    def turn_left(self, degrees=90):
        print('[TURN] Left', degrees)
        duration = int(self.turn_time_90 * (degrees / 90))
        self.turn_left_raw()
        time.sleep_ms(duration)
        self.stop()
    def turn_right(self, degrees=90):
        print('[TURN] Right', degrees)
        duration = int(self.turn_time_90 * (degrees / 90))
        self.turn_right_raw()
        time.sleep_ms(duration)
        self.stop()
