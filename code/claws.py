"""
claws.py: Claw servo control

Pins:
  GP22 - Servo 1 (left claw)
  GP26 - Servo 2 (right claw)
"""

from machine import Pin, PWM
import time

SERVO1_PIN    = 22
SERVO2_PIN    = 26

S1_OPEN_DEG   = 0
S1_CLOSED_DEG = 45
S2_CLOSED_DEG = 37
S2_OPEN_DEG   = 90

def deg_to_duty(deg):
    min_us = 500
    max_us = 2500
    us = min_us + (max_us - min_us) * deg / 180
    return int(us / 20000 * 65535)

servo1 = PWM(Pin(SERVO1_PIN)); servo1.freq(50)
servo2 = PWM(Pin(SERVO2_PIN)); servo2.freq(50)

def open_claws():
    servo1.duty_u16(deg_to_duty(S1_OPEN_DEG))
    servo2.duty_u16(deg_to_duty(S2_OPEN_DEG))
    time.sleep_ms(300)

def close_claws():
    servo1.duty_u16(deg_to_duty(S1_CLOSED_DEG))
    servo2.duty_u16(deg_to_duty(S2_CLOSED_DEG))
    time.sleep_ms(300)
