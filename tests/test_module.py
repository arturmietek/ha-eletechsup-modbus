"""Tests for the protocol layer, without Home Assistant."""

from __future__ import annotations

from modbus_connection.mock import MockModbusConnection
import pytest

from custom_components.eletechsup.module import MODELS, AcquisitionModule


@pytest.fixture
def module_unit():
    unit = MockModbusConnection().for_unit(1)
    unit.input[0] = [1234, 0]
    unit.holding[0xC0] = [1000, 990]
    unit.holding[0xFE] = [4, 1]
    return unit


async def test_reads_both_channels_in_one_request(module_unit) -> None:
    module = AcquisitionModule(module_unit, MODELS["r4ivb02"])
    assert await module.async_read_inputs() == (12.34, 0.0)
    assert [(e.register_type, e.address, e.count) for e in module_unit.read_events] == [
        ("input", 0, 2)
    ]


async def test_reads_settings(module_unit) -> None:
    settings = await AcquisitionModule(
        module_unit, MODELS["r4cva02"]
    ).async_read_settings()
    assert settings.corrections == (1000, 990)
    assert settings.baud_rate == 19200
    assert settings.parity == "even"


async def test_unknown_codes_read_as_none(module_unit) -> None:
    module_unit.holding[0xFE] = [9, 7]
    settings = await AcquisitionModule(
        module_unit, MODELS["r4ivb02"]
    ).async_read_settings()
    assert settings.baud_rate is None
    assert settings.parity is None


async def test_writes_correction(module_unit) -> None:
    writes = []
    module_unit.on_write(writes.append)
    await AcquisitionModule(module_unit, MODELS["r4ivb02"]).async_set_correction(
        2, 1250
    )
    assert [(w.address, w.values) for w in writes] == [(0xC1, [1250])]


@pytest.mark.parametrize(
    ("channel", "ratio"), [(0, 1000), (3, 1000), (1, 499), (1, 2001)]
)
async def test_rejects_bad_correction(module_unit, channel: int, ratio: int) -> None:
    module = AcquisitionModule(module_unit, MODELS["r4ivb02"])
    with pytest.raises(ValueError):
        await module.async_set_correction(channel, ratio)
