"""Constants and remote codes for the Fosi Audio infrared integration."""

from dataclasses import dataclass

DOMAIN = "fosi_infrared"
CONF_INFRARED_EMITTER_ENTITY_ID = "infrared_emitter_entity_id"
CONF_INFRARED_RECEIVER_ENTITY_ID = "infrared_receiver_entity_id"


@dataclass(frozen=True, kw_only=True)
class FosiModel:
    """A Fosi Audio device and the NEC codes of its remote."""

    name: str
    address: int
    commands: dict[str, int]
    sources: tuple[str, ...]


# Fosi remotes send extended NEC: a 16-bit address and an 8-bit command.
# The remote that comes with the ZP3 also controls the ZD3, P4 and BT20A Max: its product
# buttons switch the address. Its buttons a device does not support still send codes.
#
# ZD3 codes from the Flipper IRDB (Audio_and_Video_Receivers/Fosi_Audio/Fosi_Audio_ZD3.ir),
# where the address reads "FA 01" (low byte first). The ZP3's remote in ZD3 mode sends the
# same codes, plus next_input from its mode button, which steps through the inputs.
ZD3 = FosiModel(
    name="ZD3",
    address=0x01FA,
    commands={
        "power": 0x05,
        "mute": 0x02,
        "volume_up": 0x03,
        "volume_down": 0x07,
        "play_pause": 0x0A,
        "next": 0x06,
        "previous": 0x04,
        "coax": 0x09,
        "optical": 0x08,
        "usb": 0x11,
        "hdmi": 0x13,
        "bluetooth": 0x15,
        "next_input": 0x18,
        "display": 0x01,
    },
    sources=("coax", "optical", "usb", "hdmi", "bluetooth"),
)

# ZP3 codes learned from its remote. Per the manual and a test, the ZP3 only reacts to
# power, mute, volume and the mode button. Its remote has no direct input buttons.
ZP3 = FosiModel(
    name="ZP3",
    address=0x44FA,
    commands={
        "power": 0x0A,
        "mute": 0x4C,
        "volume_up": 0x5E,
        "volume_down": 0x14,
        "next_input": 0x23,
    },
    sources=(),
)

MODELS: dict[str, FosiModel] = {"zd3": ZD3, "zp3": ZP3}
