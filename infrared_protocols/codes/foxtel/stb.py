"""Foxtel iQ set-top box IR codes (Nokia32 protocol).

Foxtel iQ boxes (Pace hardware) are driven with the Nokia32 protocol at
device 33, subdevice 160, system code 38. Function numbers are from irdb
(``Foxtel/Unknown_foxtel/33,160``). Verified against a real Foxtel iQ remote.
"""

from enum import IntEnum

from ...commands import Command
from ...commands.nokia32 import Nokia32Command

DEVICE = 33
SUBDEVICE = 160
SYSTEM = 38  # Nokia32 X (system / OEM code) for the Foxtel family


class FoxtelStbCode(IntEnum):
    """Foxtel iQ button codes (Nokia32 function numbers)."""

    NUM_0 = 0
    NUM_1 = 1
    NUM_2 = 2
    NUM_3 = 3
    NUM_4 = 4
    NUM_5 = 5
    NUM_6 = 6
    NUM_7 = 7
    NUM_8 = 8
    NUM_9 = 9
    POWER = 12
    MUTE = 13
    INFO = 15
    VOLUME_UP = 16
    VOLUME_DOWN = 17
    CHANNEL_UP = 32
    CHANNEL_DOWN = 33
    AV = 56
    SETUP = 84
    UP = 88
    DOWN = 89
    LEFT = 90
    RIGHT = 91
    SELECT = 92
    RED = 109
    GREEN = 110
    YELLOW = 111
    BLUE = 112
    HELP = 129
    BACK = 131
    FOXTEL = 142
    TV_GUIDE = 204
    BOX_OFFICE = 213
    PLANNER = 244
    ACTIVE = 253

    def to_command(self, *, toggle: int = 0) -> Command:
        """Build a Nokia32 command for this Foxtel iQ code.

        Nokia32 has no distinct repeat frame, so unlike codebooks built on
        protocols that do, this takes no ``repeat_count``.
        """
        return make_foxtel_stb_command(self, toggle=toggle)


def make_foxtel_stb_command(
    code: FoxtelStbCode | int, *, toggle: int = 0
) -> Nokia32Command:
    """Build a Foxtel iQ IR command for the given button code."""
    return Nokia32Command(
        device=DEVICE,
        subdevice=SUBDEVICE,
        function=int(code),
        extension=SYSTEM,
        toggle=toggle,
    )
