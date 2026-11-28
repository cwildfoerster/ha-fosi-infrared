"""One button per remote code of a Fosi Audio device."""

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_MODEL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import MODELS
from .entity import FosiIrEmitterEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a button for every code of the model."""
    async_add_entities(
        FosiIrButton(entry, key) for key in MODELS[entry.data[CONF_MODEL]].commands
    )


class FosiIrButton(FosiIrEmitterEntity, ButtonEntity):
    """Sends one remote code. Power and mute are toggles on Fosi remotes."""

    def __init__(self, entry: ConfigEntry, key: str) -> None:
        """Name the button after its remote code."""
        super().__init__(entry, unique_id_suffix=key)
        self._key = key
        self._attr_translation_key = key

    async def async_press(self) -> None:
        """Send the code."""
        await self._send_fosi_command(self._key)
