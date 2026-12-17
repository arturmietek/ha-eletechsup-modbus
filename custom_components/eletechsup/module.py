"""Protocol for Eletechsup Modbus RTU analog acquisition modules.

Pure Python on top of a `modbus_connection.ModbusUnit`; no Home Assistant
imports, so it can be tested and reused on its own.

The R4IVB02 (0-20 mA) and R4CVA02 (0-10 V) share one register map and differ
only in the input stage:

- input registers 0x0000.. (FC04): one reading per channel, 0.01 mA or 0.01 V.
  The manual also maps them to holding 0x00A0..; the input registers are the
  ones verified on a real R4IVB02.
- holding 0x00C0.. : per-channel correction ratio, 1000 = 1:1.
- holding 0x00FE / 0x00FF : baud rate and parity codes.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from modbus_connection import ModbusUnit


class Quantity(StrEnum):
    """What a module's inputs measure."""

    CURRENT = "current"
    VOLTAGE = "voltage"


@dataclass(frozen=True, slots=True)
class Model:
    """One module the integration knows."""

    key: str
    name: str
    channels: int
    quantity: Quantity
    unit: str
    """Unit of the readings, matching Home Assistant's constants."""


MODELS: dict[str, Model] = {
    model.key: model
    for model in (
        Model("r4ivb02", "R4IVB02", 2, Quantity.CURRENT, "mA"),
        Model("r4cva02", "R4CVA02", 2, Quantity.VOLTAGE, "V"),
    )
}

INPUT_START = 0x0000
INPUT_SCALE = 0.01
"""0.01 mA or 0.01 V per count."""

CORRECTION_START = 0x00C0
CORRECTION_NEUTRAL = 1000
"""Ratio 1:1; 1010 reads 1 % higher, 990 1 % lower."""
CORRECTION_MIN = 500
CORRECTION_MAX = 2000
"""The manual's own examples use 800 and 1250; this leaves room around them."""

LINK_START = 0x00FE
"""Baud rate code, then parity code."""

BAUD_RATES: dict[int, int] = {
    0: 1200,
    1: 2400,
    2: 4800,
    3: 9600,
    4: 19200,
    5: 38400,
    6: 57600,
    7: 115200,
}
"""Baud rate code to bits per second."""

PARITIES: dict[int, str] = {0: "none", 1: "even", 2: "odd"}
"""Parity code to the option name the integration uses."""


@dataclass(frozen=True, slots=True)
class Settings:
    """Registers that only change when someone reprograms the module."""

    corrections: tuple[int, ...]
    baud_rate: int | None
    parity: str | None


class AcquisitionModule:
    """One acquisition module, addressed through a Modbus unit."""

    def __init__(self, unit: ModbusUnit, model: Model) -> None:
        """Wrap the unit the module answers on."""
        self._unit = unit
        self.model = model

    async def async_read_inputs(self) -> tuple[float, ...]:
        """Read every channel in one request."""
        counts = await self._unit.read_input_registers(INPUT_START, self.model.channels)
        return tuple(
            round(count * INPUT_SCALE, 2) for count in counts[: self.model.channels]
        )

    async def async_read_settings(self) -> Settings:
        """Read the correction ratios and the link settings (two requests)."""
        corrections = await self._unit.read_holding_registers(
            CORRECTION_START, self.model.channels
        )
        baud_code, parity_code = await self._unit.read_holding_registers(LINK_START, 2)
        return Settings(
            corrections=tuple(corrections[: self.model.channels]),
            baud_rate=BAUD_RATES.get(baud_code),
            parity=PARITIES.get(parity_code),
        )

    async def async_set_correction(self, channel: int, ratio: int) -> None:
        """Write one channel's correction ratio (1-based channel)."""
        if not 1 <= channel <= self.model.channels:
            raise ValueError(f"channel must be 1..{self.model.channels}, got {channel}")
        if not CORRECTION_MIN <= ratio <= CORRECTION_MAX:
            raise ValueError(
                f"ratio must be {CORRECTION_MIN}..{CORRECTION_MAX}, got {ratio}"
            )
        await self._unit.write_register(CORRECTION_START + channel - 1, ratio)
