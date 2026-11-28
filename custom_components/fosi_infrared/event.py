"""Event entities for IR codes the receiver picks up."""

import logging

from infrared_protocols.commands.nec import NECCommand

from homeassistant.components.event import EventEntity
from homeassistant.components.infrared import (
    InfraredReceivedSignal,
    InfraredReceiverConsumerEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_INFRARED_RECEIVER_ENTITY_ID
from .entity import FosiIrEntity

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0

EVENT_UNKNOWN = "unknown"
EVENT_NEC = "nec"
EVENT_OTHER = "other"
# A held button repeats as short NEC repeat frames (leader, gap, end pulse). They carry
# no code, so anything this short is ignored.
MIN_SIGNAL_TIMINGS = 10


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the event entities if a receiver was chosen."""
    if receiver := entry.data.get(CONF_INFRARED_RECEIVER_ENTITY_ID):
        async_add_entities(
            [FosiIrReceivedCommand(entry, receiver), FosiIrReceivedCode(entry, receiver)]
        )


class _FosiIrReceiverEntity(FosiIrEntity, InfraredReceiverConsumerEntity, EventEntity):
    """Listens to the receiver. It also hears the transmitter's own codes."""

    def __init__(self, entry: ConfigEntry, receiver: str, unique_id_suffix: str) -> None:
        """Remember the receiver, whose availability this entity follows."""
        super().__init__(entry, unique_id_suffix)
        self._infrared_receiver_entity_id = receiver


class FosiIrReceivedCommand(_FosiIrReceiverEntity):
    """Fires when a code of this device's remote is received."""

    _attr_translation_key = "received_command"

    def __init__(self, entry: ConfigEntry, receiver: str) -> None:
        """Offer one event type per remote code."""
        super().__init__(entry, receiver, unique_id_suffix="received_command")
        self._attr_event_types = [*self._model.commands, EVENT_UNKNOWN]
        self._command_keys = {code: key for key, code in self._model.commands.items()}

    @callback
    def _handle_signal(self, signal: InfraredReceivedSignal) -> None:
        """Fire for codes with this device's address."""
        nec = NECCommand.from_raw_timings(signal.timings)
        if nec is None or nec.address != self._model.address:
            return
        self._trigger_event(self._command_keys.get(nec.command, EVENT_UNKNOWN))
        self.async_write_ha_state()


class FosiIrReceivedCode(_FosiIrReceiverEntity):
    """Fires for every code received, to learn the codes of another remote.

    NEC codes come with their address and command, ready to be added as a model.
    Anything else comes with its raw timings, to be decoded by hand.
    """

    _attr_translation_key = "received_code"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_event_types = [EVENT_NEC, EVENT_OTHER]

    def __init__(self, entry: ConfigEntry, receiver: str) -> None:
        """Set up the learning entity."""
        super().__init__(entry, receiver, unique_id_suffix="received_code")

    @callback
    def _handle_signal(self, signal: InfraredReceivedSignal) -> None:
        """Fire with the decoded code, or with the raw timings."""
        if len(signal.timings) < MIN_SIGNAL_TIMINGS:
            return
        if (nec := NECCommand.from_raw_timings(signal.timings)) is not None:
            attributes = {
                "address": f"0x{nec.address:04X}",
                "command": f"0x{nec.command:02X}",
            }
            self._trigger_event(EVENT_NEC, attributes)
        else:
            self._trigger_event(EVENT_OTHER, {"timings": list(signal.timings)})
        _LOGGER.debug("Received IR code: %s", self.state_attributes)
        self.async_write_ha_state()
