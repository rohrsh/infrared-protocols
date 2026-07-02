"""Tests for Foxtel iQ set-top box codes."""

import base64

import pytest

from infrared_protocols.codes.foxtel.stb import (
    DEVICE,
    SUBDEVICE,
    SYSTEM,
    FoxtelStbCode,
    make_foxtel_stb_command,
)
from infrared_protocols.commands.nokia32 import Nokia32Command

# Real captures from a Foxtel iQ remote (Broadlink RM base64): code -> capture.
FOXTEL_CAPTURES: dict[FoxtelStbCode, str] = {
    FoxtelStbCode.POWER: "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFCQUZBQkFAA0F",
    FoxtelStbCode.VOLUME_UP: "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFDwUJBQkFAA0F",
    FoxtelStbCode.CHANNEL_UP: "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFFAUJBQkFAA0F",
    FoxtelStbCode.AV: "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFGQUUBQkFAA0F",
    FoxtelStbCode.SELECT: "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQ8FDwUZBQkFAA0F",
    FoxtelStbCode.FOXTEL: "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBRQFCQUZBRQFAA0F",
    FoxtelStbCode.TV_GUIDE: "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBRkFCQUZBQkFAA0F",
    FoxtelStbCode.ACTIVE: "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBRkFGQUZBQ8FAA0F",
    FoxtelStbCode.NUM_9: "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFCQUUBQ8FAA0F",
}


def _broadlink_to_us(b64: str) -> list[int]:
    """Convert a Broadlink RM base64 IR payload to signed microsecond timings."""
    raw = base64.b64decode(b64 + "=" * (-len(b64) % 4))
    length = raw[2] | (raw[3] << 8)
    ticks = list(raw[4 : 4 + length])
    while ticks and ticks[-1] == 0:
        ticks = ticks[:-1]
    tick_us = 1_000_000 / 32768
    return [
        round(v * tick_us) if i % 2 == 0 else -round(v * tick_us)
        for i, v in enumerate(ticks)
    ]


@pytest.mark.parametrize("code", list(FoxtelStbCode))
def test_command_addresses_the_foxtel_box(code: FoxtelStbCode) -> None:
    command = make_foxtel_stb_command(code)
    assert command.device == DEVICE
    assert command.subdevice == SUBDEVICE
    assert command.extension == SYSTEM
    assert command.function == int(code)
    assert command.modulation == 36000


@pytest.mark.parametrize("code", list(FoxtelStbCode))
def test_command_round_trips(code: FoxtelStbCode) -> None:
    decoded = Nokia32Command.from_raw_timings(
        make_foxtel_stb_command(code).get_raw_timings()
    )
    assert decoded is not None
    assert decoded.device == DEVICE
    assert decoded.subdevice == SUBDEVICE
    assert decoded.extension == SYSTEM
    assert decoded.function == int(code)


@pytest.mark.parametrize("code", list(FOXTEL_CAPTURES))
def test_decodes_real_capture(code: FoxtelStbCode) -> None:
    decoded = Nokia32Command.from_raw_timings(
        _broadlink_to_us(FOXTEL_CAPTURES[code])
    )
    assert decoded is not None
    assert decoded.device == DEVICE
    assert decoded.subdevice == SUBDEVICE
    assert decoded.extension == SYSTEM
    assert decoded.function == int(code)
