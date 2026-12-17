"""
encoder.py: distance traveled, from two LM393 slotted optical encoders

NOTE: The original encoder.py was not saved with the final report. This
version was rebuilt from the encoder example in the report (Figure 24) and
the two functions motors.py calls: reset() and avg_cm(). It has not been
run on the rover.

Check LEFT_PIN and RIGHT_PIN against the wiring before using it. The
report does not list the encoder pins. GP4 and GP5 are placeholders,
picked because no other file uses them.
"""

import math
from machine import Pin

LEFT_PIN       = 4      # placeholder, check wiring
RIGHT_PIN      = 5      # placeholder, check wiring

WHEEL_RADIUS   = 2.75   # cm
PULSES_PER_REV = 20

CM_PER_PULSE = (2 * math.pi * WHEEL_RADIUS) / PULSES_PER_REV

_left_pulses  = 0
_right_pulses = 0

def _count_left(pin):
    global _left_pulses
    _left_pulses += 1

def _count_right(pin):
    global _right_pulses
    _right_pulses += 1

_left  = Pin(LEFT_PIN, Pin.IN, Pin.PULL_UP)
_right = Pin(RIGHT_PIN, Pin.IN, Pin.PULL_UP)
_left.irq(trigger=Pin.IRQ_FALLING, handler=_count_left)
_right.irq(trigger=Pin.IRQ_FALLING, handler=_count_right)

def reset():
    """Zero both pulse counts."""
    global _left_pulses, _right_pulses
    _left_pulses = 0
    _right_pulses = 0

def avg_cm():
    """Average distance of the two tracks since the last reset, in cm."""
    return (_left_pulses + _right_pulses) / 2 * CM_PER_PULSE
