"""Base entities for the Fosi Audio infrared integration."""

from infrared_protocols.commands.nec import NECCommand

from homeassistant.components.infrared import InfraredEmitterConsumerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_MODEL
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import CONF_INFRARED_EMITTER_ENTITY_ID, DOMAIN, MODELS


class FosiIrEntity(Entity):
    """Entity that belongs to one Fosi Audio device."""

    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry, unique_id_suffix: str) -> None:
        """Attach the entity to the device of its config entry."""
        self._model = MODELS[entry.data[CONF_MODEL]]
        self._attr_unique_id = f"{entry.entry_id}_{unique_id_suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Fosi Audio {self._model.name}",
            manufacturer="Fosi Audio",
            model=self._model.name,
        )


class FosiIrEmitterEntity(FosiIrEntity, InfraredEmitterConsumerEntity):
    """Entity that sends the device's remote codes through an infrared transmitter."""

    def __init__(self, entry: ConfigEntry, unique_id_suffix: str) -> None:
        """Remember the transmitter, whose availability this entity follows."""
        super().__init__(entry, unique_id_suffix)
        self._infrared_emitter_entity_id = entry.data[CONF_INFRARED_EMITTER_ENTITY_ID]

    async def _send_fosi_command(self, key: str) -> None:
        """Send one remote code, as a single press of that button."""
        await self._send_command(
            NECCommand(address=self._model.address, command=self._model.commands[key])
        )
