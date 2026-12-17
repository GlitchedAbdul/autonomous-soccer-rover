# tcs34725.py: TCS34725 color sensor driver (third-party, not written by the team)
# Source: https://github.com/adafruit/micropython-adafruit-tcs34725
# Lightly modified for this project.
#
# The MIT License (MIT)
#
# Copyright (c) 2016 Radomir Dopieralski, written for Adafruit Industries
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import time
import ustruct
from micropython import const

_COMMAND_BIT = const(0x80)

_REGISTER_ENABLE = const(0x00)
_REGISTER_ATIME = const(0x01)

_REGISTER_AILT = const(0x04)
_REGISTER_AIHT = const(0x06)

_REGISTER_ID = const(0x12)

_REGISTER_APERS = const(0x0c)

_REGISTER_CONTROL = const(0x0f)

_REGISTER_SENSORID = const(0x12)

_REGISTER_STATUS = const(0x13)
_REGISTER_CDATA = const(0x14)
_REGISTER_RDATA = const(0x16)
_REGISTER_GDATA = const(0x18)
_REGISTER_BDATA = const(0x1a)

_ENABLE_AIEN = const(0x10)
_ENABLE_WEN = const(0x08)
_ENABLE_AEN = const(0x02)
_ENABLE_PON = const(0x01)

_GAINS = (1, 4, 16, 60)
_CYCLES = (0, 1, 2, 3, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60)


class TCS34725:
    def __init__(self, i2c, address=0x29):
        self.i2c = i2c
        self.address = address
        self._active = False
        self.integration_time(2.4)

        sensor_id = self.sensor_id()
        print("Sensor ID:", hex(sensor_id))

        if sensor_id not in (0x44, 0x10, 0x4D):
            raise RuntimeError("wrong sensor id 0x{:x}".format(sensor_id))

    def _register8(self, register, value=None):
        register |= _COMMAND_BIT
        if value is None:
            return self.i2c.readfrom_mem(self.address, register, 1)[0]
        data = ustruct.pack('<B', value)
        self.i2c.writeto_mem(self.address, register, data)

    def _register16(self, register, value=None):
        register |= _COMMAND_BIT
        if value is None:
            data = self.i2c.readfrom_mem(self.address, register, 2)
            return ustruct.unpack('<H', data)[0]
        data = ustruct.pack('<H', value)
        self.i2c.writeto_mem(self.address, register, data)

    def active(self, value=None):
        if value is None:
            return self._active

        value = bool(value)
        if self._active == value:
            return

        self._active = value
        enable = self._register8(_REGISTER_ENABLE)

        if value:
            self._register8(_REGISTER_ENABLE, enable | _ENABLE_PON)
            time.sleep_ms(3)
            self._register8(_REGISTER_ENABLE, enable | _ENABLE_PON | _ENABLE_AEN)
        else:
            self._register8(_REGISTER_ENABLE, enable & ~(_ENABLE_PON | _ENABLE_AEN))

    def sensor_id(self):
        return self._register8(_REGISTER_SENSORID)

    def integration_time(self, value=None):
        if value is None:
            return self._integration_time

        value = min(614.4, max(2.4, value))
        cycles = int(value / 2.4)
        self._integration_time = cycles * 2.4

        self._register8(_REGISTER_ATIME, 256 - cycles)

    def gain(self, value=None):
        if value is None:
            return _GAINS[self._register8(_REGISTER_CONTROL)]

        if value not in _GAINS:
            raise ValueError("gain must be 1, 4, 16 or 60")

        self._register8(_REGISTER_CONTROL, _GAINS.index(value))

    def _valid(self):
        return bool(self._register8(_REGISTER_STATUS) & 0x01)

    def read(self, raw=False):
        was_active = self.active()
        self.active(True)

        while not self._valid():
            time.sleep_ms(int(self._integration_time + 1))

        data = (
            self._register16(_REGISTER_RDATA),
            self._register16(_REGISTER_GDATA),
            self._register16(_REGISTER_BDATA),
            self._register16(_REGISTER_CDATA),
        )

        self.active(was_active)

        if raw:
            return data

        return self._temperature_and_lux(data)

    def _temperature_and_lux(self, data):
        r, g, b, c = data

        if c == 0:
            return 0, 0

        x = -0.14282 * r + 1.54924 * g - 0.95641 * b
        y = -0.32466 * r + 1.57837 * g - 0.73191 * b
        z = -0.68202 * r + 0.77073 * g + 0.56332 * b

        d = x + y + z
        if d == 0:
            return 0, 0

        n = (x / d - 0.3320) / (0.1858 - y / d)
        cct = 449.0 * n**3 + 3525.0 * n**2 + 6823.3 * n + 5520.33

        return cct, y

    def threshold(self, cycles=None, min_value=None, max_value=None):
        if cycles is None and min_value is None and max_value is None:
            min_value = self._register16(_REGISTER_AILT)
            max_value = self._register16(_REGISTER_AIHT)

            if self._register8(_REGISTER_ENABLE) & _ENABLE_AIEN:
                cycles = _CYCLES[self._register8(_REGISTER_APERS) & 0x0F]
            else:
                cycles = -1

            return cycles, min_value, max_value

        if min_value is not None:
            self._register16(_REGISTER_AILT, min_value)

        if max_value is not None:
            self._register16(_REGISTER_AIHT, max_value)

        if cycles is not None:
            enable = self._register8(_REGISTER_ENABLE)

            if cycles == -1:
                self._register8(_REGISTER_ENABLE, enable & ~_ENABLE_AIEN)
            else:
                self._register8(_REGISTER_ENABLE, enable | _ENABLE_AIEN)

                if cycles not in _CYCLES:
                    raise ValueError("invalid persistence cycles")

                self._register8(_REGISTER_APERS, _CYCLES.index(cycles))

    def interrupt(self, value=None):
        if value is None:
            return bool(self._register8(_REGISTER_STATUS) & _ENABLE_AIEN)

        if value:
            raise ValueError("interrupt can only be cleared")

        self.i2c.writeto(self.address, b'\xe6')


def html_rgb(data):
    r, g, b, c = data
    if c == 0:
        return 0, 0, 0

    red = pow((int((r / c) * 256) / 255), 2.5) * 255
    green = pow((int((g / c) * 256) / 255), 2.5) * 255
    blue = pow((int((b / c) * 256) / 255), 2.5) * 255

    return red, green, blue


def html_hex(data):
    r, g, b = html_rgb(data)
    return "{:02x}{:02x}{:02x}".format(int(r), int(g), int(b))
