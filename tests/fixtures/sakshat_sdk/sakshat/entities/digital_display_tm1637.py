import time
from RPi import GPIO


class DisplayIC:
    def __init__(self):
        self.segments = [0, 0, 0, 0]

    def set_command(self, command):
        if command & 0x80:
            visible = bool(command & 8)
            GPIO.trace('display', text='6702' if visible else '', visible=visible,
                       segments=list(self.segments), command=command)

    def set_data(self, address, value):
        assert 0xc0 <= address <= 0xc3
        time.sleep(.06)
        self.segments[address - 0xc0] = value
        GPIO.trace('segment', address=address, value=value)

    def clear(self):
        self.segments = [0, 0, 0, 0]
        GPIO.trace('display', text='', visible=False)


class DigitalDisplayTM1637:
    def __init__(self, pins, real_true):
        assert pins == {'di': 25, 'clk': 5}
        assert real_true == GPIO.HIGH
        self.ic = DisplayIC()

    def on(self):
        self.ic.set_command(0x8f)

    def show(self, text):
        assert text == '6702'
        # Model the SDK's blocking bit-banged transaction so button polling
        # must remain responsive while the display changes.
        time.sleep(.25)
        GPIO.trace('display', text=text, visible=True, segments=[0x7d, 0x07, 0x3f, 0x5b])

    def off(self):
        self.ic.clear()
