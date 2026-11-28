"""Media player for volume and input of a Fosi Audio device."""

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .entity import FosiIrEmitterEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the media player."""
    async_add_entities([FosiIrMediaPlayer(entry)])


class FosiIrMediaPlayer(FosiIrEmitterEntity, MediaPlayerEntity, RestoreEntity):
    """Volume steps and input selection.

    Power and mute are left to the buttons: the remote only has toggles for them,
    and the device's real state is unknown (it also loses power with the TV plug).
    So the state is always "on", and the input is the last one chosen here.
    """

    _attr_name = None
    _attr_assumed_state = True
    _attr_device_class = MediaPlayerDeviceClass.RECEIVER
    _attr_translation_key = "fosi"
    _attr_state = MediaPlayerState.ON

    def __init__(self, entry: ConfigEntry) -> None:
        """Offer the model's inputs."""
        super().__init__(entry, unique_id_suffix="media_player")
        self._attr_source_list = list(self._model.sources)
        self._attr_supported_features = MediaPlayerEntityFeature.VOLUME_STEP
        if self._model.sources:
            self._attr_supported_features |= MediaPlayerEntityFeature.SELECT_SOURCE

    async def async_added_to_hass(self) -> None:
        """Restore the last chosen input."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state and last_state.attributes.get("source") in self._model.sources:
            self._attr_source = last_state.attributes["source"]

    async def async_volume_up(self) -> None:
        """One step up."""
        await self._send_fosi_command("volume_up")

    async def async_volume_down(self) -> None:
        """One step down."""
        await self._send_fosi_command("volume_down")

    async def async_select_source(self, source: str) -> None:
        """Switch to an input."""
        await self._send_fosi_command(source)
        self._attr_source = source
        self.async_write_ha_state()
