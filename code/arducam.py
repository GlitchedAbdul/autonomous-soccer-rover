from machine import SPI, I2C, Pin
import time

SPI_ID   = 0
SCK_PIN  = 18
MISO_PIN = 16
MOSI_PIN = 19
CS_PIN   = 17
I2C_ID   = 0
SDA_PIN  = 20
SCL_PIN  = 21

ARDUCHIP_TEST1   = 0x00
ARDUCHIP_MODE    = 0x02
ARDUCHIP_FIFO    = 0x04
FIFO_CLEAR_MASK  = 0x01
FIFO_START_MASK  = 0x02
BURST_FIFO_READ  = 0x3C
ARDUCHIP_TRIG    = 0x41
CAP_DONE_MASK    = 0x08
FIFO_SIZE1       = 0x42
FIFO_SIZE2       = 0x43
FIFO_SIZE3       = 0x44

OV2640_ADDR = 0x30


_INIT_SEQ = [
    (0xFF, 0x01), (0x12, 0x80),
]

_RGB565_SEQ = [
    (0xFF, 0x00), (0x2C, 0xFF), (0x2E, 0xDF),
    (0xFF, 0x01), (0x3C, 0x32), (0x11, 0x01),
    (0x09, 0x02), (0x04, 0x28), (0x13, 0xE5),
    (0x14, 0x48), (0x2C, 0x0C), (0x33, 0x78),
    (0x3A, 0x33), (0x3B, 0xFB), (0x3E, 0x00),
    (0x43, 0x11), (0x16, 0x10), (0x39, 0x92),
    (0x35, 0xDA), (0x22, 0x1A), (0x37, 0xC3),
    (0x34, 0xC0), (0x06, 0x88), (0x0D, 0x87),
    (0x0E, 0x41), (0x4C, 0x00),

    (0xFF, 0x00),
    (0xE0, 0x04),
    (0xC0, 0xC8), (0xC1, 0x96),
    (0x8C, 0x00),
    (0x86, 0x3D),
    (0x50, 0x89),
    (0x51, 0xC8), (0x52, 0x96),
    (0x53, 0x00), (0x54, 0x00), (0x55, 0x00),
    (0x57, 0x00),
    (0x5A, 0x50),   # out width  = 0x50*4 = 320
    (0x5B, 0x3C),   # out height = 0x3C*4 = 240
    (0x5C, 0x00),
    (0xD3, 0x04),
    (0xDA, 0x09),   # RGB565, byte-swap
    (0xE1, 0x67),
    (0xE0, 0x00),
    (0xFF, 0x00),
    (0x05, 0x00),
]


class ArduCAM:
    def __init__(self):
        self._spi = SPI(SPI_ID, baudrate=16_000_000, polarity=0, phase=0,
                        sck=Pin(SCK_PIN), mosi=Pin(MOSI_PIN), miso=Pin(MISO_PIN))
        self._cs  = Pin(CS_PIN, Pin.OUT, value=1)
        self._i2c = I2C(I2C_ID, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=100_000)
        self._init()

    def _wr(self, addr, data):
        self._cs(0)
        self._spi.write(bytes([addr | 0x80, data]))
        self._cs(1)

    def _rd(self, addr):
        self._cs(0)
        self._spi.write(bytes([addr & 0x7F]))
        b = bytearray(1)
        self._spi.readinto(b)
        self._cs(1)
        return b[0]

    def _sw(self, reg, val):
        self._i2c.writeto(OV2640_ADDR, bytes([reg, val]))
        time.sleep_us(500)

    def _init(self):
        self._wr(ARDUCHIP_TEST1, 0x55)
        if self._rd(ARDUCHIP_TEST1) != 0x55:
            raise RuntimeError("SPI test failed ")

        for reg, val in _INIT_SEQ:
            self._sw(reg, val)
        time.sleep_ms(200)

        for reg, val in _RGB565_SEQ:
            self._sw(reg, val)
        time.sleep_ms(100)

        self._wr(ARDUCHIP_MODE, 0x00)

    def capture_frame(self, chunk_cb, chunk_size=4096):

        self._wr(ARDUCHIP_FIFO, FIFO_CLEAR_MASK)
        self._wr(ARDUCHIP_FIFO, FIFO_START_MASK)

        deadline = time.ticks_add(time.ticks_ms(), 3000)
        while not (self._rd(ARDUCHIP_TRIG) & CAP_DONE_MASK):
            if time.ticks_diff(deadline, time.ticks_ms()) <= 0:
                raise RuntimeError("Capture timeout")
            time.sleep_ms(5)

        s1 = self._rd(FIFO_SIZE1)
        s2 = self._rd(FIFO_SIZE2)
        s3 = self._rd(FIFO_SIZE3) & 0x7F
        length = (s3 << 16) | (s2 << 8) | s1

        if length == 0 or length > 0x7FFFFF:
            raise RuntimeError("Bad FIFO length: {}".format(length))

        buf = bytearray(chunk_size)
        self._cs(0)
        self._spi.write(bytes([BURST_FIFO_READ]))
        remaining = length
        while remaining > 0:
            read_now = min(chunk_size, remaining)
            view = memoryview(buf)[:read_now]
            self._spi.readinto(view)
            chunk_cb(view, read_now)
            remaining -= read_now
        self._cs(1)
