"""Nokia32 IR command (Philips RC-MM / NRC17 family, 32-bit)."""

from typing import Self, override

from . import Command

# Nokia32 timing (microseconds), 36 kHz carrier, MSB-first.
# IRP: {36k,msb}<164,-276|164,-445|164,-614|164,-783>
#      (412,-276,D:8,S:8,T:1,X:7,F:8,164,^100m)+
LEADER_HIGH = 412
LEADER_LOW = 276
BIT_HIGH = 164
# 2-bit symbol value (0..3) -> trailing space duration in microseconds.
SYMBOL_LOW = (276, 445, 614, 783)
TOLERANCE = 0.3

_DATA_SYMBOLS = 16  # 32 payload bits, 2 bits per symbol
# leader pair (2) + 16 symbol pairs (32) + closing pulse (1)
_MIN_TIMINGS = 2 + _DATA_SYMBOLS * 2 + 1


class Nokia32Command(Command):
    """Nokia32 IR command.

    Used by RC-MM based set-top boxes (Foxtel, Sky/Digibox, Nokia
    Mediamaster/d-box, many Pace receivers). The 32-bit payload is
    ``D:8 S:8 T:1 X:7 F:8`` sent most-significant-bit first, where:

    * ``device`` (D) and ``subdevice`` (S) address the box,
    * ``toggle`` (T) flips between successive distinct key presses,
    * ``extension`` (X) is the 7-bit system/OEM code,
    * ``function`` (F) is the button code.

    Nokia32 has no distinct repeat frame; a held key simply resends the whole
    frame on a ~100 ms period, so this encoder does not implement repeats.
    """

    device: int
    subdevice: int
    toggle: int
    extension: int
    function: int

    def __init__(
        self,
        *,
        device: int,
        subdevice: int,
        function: int,
        extension: int = 0,
        toggle: int = 0,
        modulation: int = 36000,
    ) -> None:
        """Initialize the Nokia32 IR command."""
        super().__init__(modulation=modulation)
        self.device = device & 0xFF
        self.subdevice = subdevice & 0xFF
        self.toggle = toggle & 0x1
        self.extension = extension & 0x7F
        self.function = function & 0xFF

    @override
    def get_raw_timings(self) -> list[int]:
        """Get raw timings for the Nokia32 command.

        Positive values are pulse (high) durations in microseconds; negative
        values are space (low) durations in microseconds.
        """
        third = (self.toggle << 7) | self.extension
        value = (
            (self.device << 24)
            | (self.subdevice << 16)
            | (third << 8)
            | self.function
        )
        timings: list[int] = [LEADER_HIGH, -LEADER_LOW]
        for shift in range(2 * (_DATA_SYMBOLS - 1), -1, -2):  # MSB-first
            symbol = (value >> shift) & 0b11
            timings.append(BIT_HIGH)
            timings.append(-SYMBOL_LOW[symbol])
        timings.append(BIT_HIGH)  # closing pulse
        return timings

    @classmethod
    def from_raw_timings(cls, timings: list[int]) -> Self | None:
        """Decode raw IR timings into a Nokia32Command, or None if no match."""
        if len(timings) < _MIN_TIMINGS:
            return None

        if not cls._is_close(timings[0], LEADER_HIGH) or not cls._is_close(
            -timings[1], LEADER_LOW
        ):
            return None

        value = 0
        for i in range(_DATA_SYMBOLS):
            if not cls._is_close(timings[2 + 2 * i], BIT_HIGH):
                return None
            symbol = cls._decode_symbol(-timings[3 + 2 * i])
            if symbol is None:
                return None
            value = (value << 2) | symbol

        if not cls._is_close(timings[2 + 2 * _DATA_SYMBOLS], BIT_HIGH):
            return None

        third = (value >> 8) & 0xFF
        return cls(
            device=(value >> 24) & 0xFF,
            subdevice=(value >> 16) & 0xFF,
            function=value & 0xFF,
            extension=third & 0x7F,
            toggle=(third >> 7) & 0x1,
        )

    @staticmethod
    def _is_close(actual: int, expected: int) -> bool:
        """Check if an actual timing is within tolerance of the expected value."""
        margin = expected * TOLERANCE
        return expected - margin <= actual <= expected + margin

    @staticmethod
    def _decode_symbol(low_us: int) -> int | None:
        """Decode a 2-bit symbol from its trailing space duration."""
        best = min(range(4), key=lambda i: abs(low_us - SYMBOL_LOW[i]))
        if Nokia32Command._is_close(low_us, SYMBOL_LOW[best]):
            return best
        return None
