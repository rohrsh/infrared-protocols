"""Tests for the Nokia32 IR command."""

import base64

import pytest

from infrared_protocols.commands.nokia32 import (
    BIT_HIGH,
    LEADER_HIGH,
    LEADER_LOW,
    SYMBOL_LOW,
    Nokia32Command,
)

# Real captures from a Foxtel iQ remote (device 33, subdevice 160, ext 38),
# in Broadlink RM base64. They exercise the DECODER against genuine, slightly
# quantized hardware timings, and the ENCODER against every function code.
# function name -> (function number, captured base64)
FOXTEL_CAPTURES: dict[str, tuple[int, str]] = {
    "power": (12, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFCQUZBQkFAA0F"),
    "mute": (13, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFCQUZBQ8FAA0F"),
    "vol_up": (16, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFDwUJBQkFAA0F"),
    "vol_down": (17, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFDwUJBQ8FAA0F"),
    "ch_up": (32, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFFAUJBQkFAA0F"),
    "ch_down": (33, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFFAUJBQ8FAA0F"),
    "av": (56, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFGQUUBQkFAA0F"),
    "select": (92, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQ8FDwUZBQkFAA0F"),
    "foxtel": (142, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBRQFCQUZBRQFAA0F"),
    "tv_guide": (204, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBRkFCQUZBQkFAA0F"),
    "active": (253, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBRkFGQUZBQ8FAA0F"),
    "0": (0, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFCQUJBQkFAA0F"),
    "9": (9, "JgAkAA4JBQkFFAUJBQ8FFAUUBQkFCQUJBRQFDwUUBQkFCQUUBQ8FAA0F"),
}

FOXTEL = {"device": 33, "subdevice": 160, "extension": 38, "toggle": 0}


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


def test_encode_leader_and_length() -> None:
    timings = Nokia32Command(device=33, subdevice=160, function=56).get_raw_timings()
    assert timings[0] == LEADER_HIGH
    assert timings[1] == -LEADER_LOW
    # leader pair + 16 symbol pairs + closing pulse
    assert len(timings) == 2 + 16 * 2 + 1
    assert timings[-1] == BIT_HIGH
    assert all(-t in SYMBOL_LOW for t in timings[3:-1:2])


def test_modulation_default() -> None:
    assert Nokia32Command(device=1, subdevice=2, function=3).modulation == 36000


@pytest.mark.parametrize("device", [0, 1, 33, 255])
@pytest.mark.parametrize("subdevice", [0, 160, 255])
@pytest.mark.parametrize("toggle", [0, 1])
@pytest.mark.parametrize("extension", [0, 38, 127])
@pytest.mark.parametrize("function", [0, 1, 12, 56, 200, 253])
def test_round_trip(
    device: int, subdevice: int, toggle: int, extension: int, function: int
) -> None:
    command = Nokia32Command(
        device=device,
        subdevice=subdevice,
        function=function,
        extension=extension,
        toggle=toggle,
    )
    decoded = Nokia32Command.from_raw_timings(command.get_raw_timings())
    assert decoded is not None
    assert decoded.device == device
    assert decoded.subdevice == subdevice
    assert decoded.toggle == toggle
    assert decoded.extension == extension
    assert decoded.function == function


def test_from_raw_timings_rejects_short() -> None:
    assert Nokia32Command.from_raw_timings([LEADER_HIGH, -LEADER_LOW]) is None


def test_from_raw_timings_rejects_bad_leader() -> None:
    timings = Nokia32Command(device=1, subdevice=2, function=3).get_raw_timings()
    timings[0] = 9000  # NEC-style leader, not Nokia32
    assert Nokia32Command.from_raw_timings(timings) is None


@pytest.mark.parametrize("name", list(FOXTEL_CAPTURES))
def test_decodes_real_foxtel_capture(name: str) -> None:
    """The decoder recovers the right fields from genuine remote signals."""
    function, b64 = FOXTEL_CAPTURES[name]
    decoded = Nokia32Command.from_raw_timings(_broadlink_to_us(b64))
    assert decoded is not None
    assert decoded.device == FOXTEL["device"]
    assert decoded.subdevice == FOXTEL["subdevice"]
    assert decoded.extension == FOXTEL["extension"]
    assert decoded.toggle == FOXTEL["toggle"]
    assert decoded.function == function


@pytest.mark.parametrize("name", list(FOXTEL_CAPTURES))
def test_encoder_matches_real_foxtel_capture(name: str) -> None:
    """The encoder emits the same symbol sequence as the genuine remote."""
    function, b64 = FOXTEL_CAPTURES[name]

    def symbols(timings: list[int]) -> list[int]:
        best = []
        for low in timings[3:-1:2]:
            best.append(min(range(4), key=lambda i: abs(-low - SYMBOL_LOW[i])))
        return best

    encoded = Nokia32Command(function=function, **FOXTEL).get_raw_timings()
    assert symbols(encoded) == symbols(_broadlink_to_us(b64))
