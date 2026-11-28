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
# ZD3 codes from the Flipper IRDB (Audio_and_Video_Receivers/Fosi_Audio/Fosi_Audio_ZD3.ir),
# where the address reads "FA 01" (low byte first).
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
        "display": 0x01,
    },
    sources=("coax", "optical", "usb", "hdmi", "bluetooth"),
)

MODELS: dict[str, FosiModel] = {"zd3": ZD3}
