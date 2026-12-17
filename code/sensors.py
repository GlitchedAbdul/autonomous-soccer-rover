"""
sensors.py: UV sensors, sweep servo, solenoid, color sensor

Pins:
  GP8  - Solenoid
  GP9  - Sweep servo
  GP12 - UV1 echo  (sweeping)
  GP13 - UV1 trig
  GP14 - TCS34725 SDA (I2C1)
  GP15 - TCS34725 SCL (I2C1)
"""

from machine import Pin, PWM, time_pulse_us, I2C
import time
import tcs34725

# ── UV1: Sweeping sensor ──────────────────────────────────────
trig  = Pin(13, Pin.OUT)
echo  = Pin(12, Pin.IN)
#Pin 7 is free for button
#left
trigabs  = Pin(11, Pin.OUT)
echo_left  = Pin(6, Pin.IN)
#right
echo_right  = Pin(10, Pin.IN)

# ── Sweep servo ────────────────────────────────────────────────
servo = PWM(Pin(9))
servo.freq(50)
min_duty = 1638
max_duty = 8192

# ── Solenoid ───────────────────────────────────────────────────
solenoid = Pin(8, Pin.OUT)
solenoid.value(0)

# ── Color sensor ───────────────────────────────────────────────
i2c    = I2C(1, scl=Pin(15), sda=Pin(14))
sensor = tcs34725.TCS34725(i2c)
sensor.active(True)

# ── Sweep state ────────────────────────────────────────────────
_sweep_angle = 90
_sweep_dir   = 1

# ══════════════════════════════════════════════════════════════
# COLOR SENSOR
# ══════════════════════════════════════════════════════════════

def detect_color(r, g, b):
    if r > g * 1.4 and r > b * 1.4:
        return "RED"
    elif g > r * 1.3 and g > b * 1.3:
        return "GREEN"
    elif b > r * 1.2 and b > g * 1.2:
        return "BLUE"
    else:
        return "UNKNOWN"

def get_color():
    """Read color sensor. Returns 'RED','GREEN','BLUE','UNKNOWN'."""
    r, g, b, c = sensor.read(True)
    if c == 0:
        return "UNKNOWN"
    r_n = (r / c) * 0.7
    g_n = (g / c)
    b_n = (b / c) * 1.3
    color = detect_color(r_n, g_n, b_n)
    print(f"Color → R:{r_n:.2f} G:{g_n:.2f} B:{b_n:.2f} = {color}")
    return color

def get_color_silent():
    """
    Read color sensor silently: no print, no UNKNOWN return.
    Returns 'RED','GREEN','BLUE' or None if nothing detected.
    """
    try:
        r, g, b, c = sensor.read(True)
    except Exception:
        return None
    if c == 0:
        return None
    r_n = (r / c) * 0.7
    g_n = (g / c)
    b_n = (b / c) * 1.3
    result = detect_color(r_n, g_n, b_n)
    if result == "UNKNOWN":
        return None
    return result

# ══════════════════════════════════════════════════════════════
# DISTANCE
# ══════════════════════════════════════════════════════════════
def obstacle_distance(t, e):
    t.low()
    time.sleep_us(2)
    t.high()
    time.sleep_us(10)
    t.low()
    try:
        pulse_duration = time_pulse_us(e, 1, 30000)
    except OSError:
        return 999
    return (pulse_duration * 0.0343) / 2
def get_obstacle_distances():
    left = obstacle_distance(trigabs, echo_left)
    time.sleep(0.05)   # let echo clear

    right = obstacle_distance(trigabs, echo_right)
    time.sleep(0.05)

    return left, right


def get_distance(t, e):
    t.low()
    time.sleep_us(2)
    t.high()
    time.sleep_us(10)
    t.low()
    try:
        pulse_duration = time_pulse_us(e, 1, 30000)
    except OSError:
        return 999
    return (pulse_duration * 0.0343) / 2

def get_distance_avg(t, e, samples=3):
    total = 0
    count = 0
    for _ in range(samples):
        d = get_distance(t, e)
        if d < 500:
            total += d
            count += 1
        time.sleep(0.005)
    if count == 0:
        return 999
    return total / count

def uv1_distance():
    """Distance from sweeping sensor (UV1)."""
    return get_distance(trig, echo)

# ══════════════════════════════════════════════════════════════
# SWEEP SERVO
# ══════════════════════════════════════════════════════════════

def set_angle(angle):
    """Set sweep servo to angle (0–180°). 90° = center."""
    duty = int(min_duty + (angle / 180) * (max_duty - min_duty))
    servo.duty_u16(duty)

def sweep_step():
    """
    Advance sweep servo one step (2° per call).
    Call repeatedly in a loop to keep sweeping.
    Returns current angle.
    """
    global _sweep_angle, _sweep_dir
    set_angle(_sweep_angle)
    time.sleep(0.02)
    _sweep_angle += 2 * _sweep_dir
    if _sweep_angle >= 135:
        _sweep_dir = -1
    elif _sweep_angle <= 45:
        _sweep_dir = 1
    return _sweep_angle

def lock_sweep():
    """Lock sweep servo at current angle."""
    set_angle(_sweep_angle)

def get_sweep_angle():
    return _sweep_angle

def reset_sweep():
    """Return servo to center."""
    global _sweep_angle, _sweep_dir
    _sweep_angle = 90
    _sweep_dir   = 1
    set_angle(90)

# ══════════════════════════════════════════════════════════════
# SOLENOID
# ══════════════════════════════════════════════════════════════

def fire_solenoid():
    print("KICK!")
    solenoid.value(1)
    time.sleep(0.2)
    solenoid.value(0)
