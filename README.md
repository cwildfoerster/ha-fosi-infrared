<p align="center">
  <img src="images/logo-card.png" alt="Fosi Audio" height="90">
</p>

# Fosi Audio Infrared for Home Assistant

Controls Fosi Audio devices through Home Assistant's infrared entities. Any infrared
transmitter that Home Assistant knows, for example an ESPHome infrared proxy such as the
Seeed XIAO Smart IR Mate, sends the codes of the device's remote. An optional infrared
receiver reports which codes arrive.

It is built like Home Assistant's own infrared brand integrations (LG, Marantz). This is
an unofficial project, not affiliated with Fosi Audio.

## Supported devices

| Model | Codes |
|---|---|
| ZD3 (DAC) | Extended NEC, address `0x01FA`, from the [Flipper IRDB](https://github.com/Lucaslhm/Flipper-IRDB/blob/main/Audio_and_Video_Receivers/Fosi_Audio/Fosi_Audio_ZD3.ir), plus "Next input" learned from Fosi's remote |
| ZP3 (preamplifier) | Extended NEC, address `0x44FA`, learned from its remote: power, mute, volume and next input |

The remote that comes with the ZP3 also controls the ZD3, P4 and BT20A Max: its product
buttons switch the address. The P4 and BT20A Max are not included, since nobody could
test their codes on the devices yet. More models can be learned with the receiver, see
[Adding a model](#adding-a-model).

## Requirements

- Home Assistant 2026.11 or newer. The infrared platform arrived in 2026.4 and is still
  changing, so this integration is tested against 2026.11 and the current release.
- An infrared transmitter entity, and optionally a receiver entity.
- A clear line to the device. Small IR blasters often have a short, narrow beam: the
  XIAO Smart IR Mate needed to be within about a meter and pointed at the device.

## Installation

With [HACS](https://hacs.xyz/): HACS > ⋮ > Custom repositories, add
`https://github.com/cwildfoerster/ha-fosi-infrared` as an integration, download
"Fosi Audio Infrared", and restart Home Assistant.

By hand: copy `custom_components/fosi_infrared` into the `custom_components` folder of
your Home Assistant configuration and restart.

## Setup

Settings > Devices & services > Add integration > Fosi Audio Infrared. Choose the model,
the infrared transmitter and, optionally, the infrared receiver.

## Entities

- **Media player**: volume steps, and the input where the remote has a button per input
  (ZD3). Fosi remotes toggle power and mute, and the real state of the device is unknown,
  so those are buttons only and the player always shows "on".
- **One button per remote code**: power, mute, volume and next input, and on the ZD3
  also playback, the direct inputs and display.
- With a receiver:
  - **Received command** fires for codes of this model's remote. The receiver also hears
    the transmitter's own codes, so it fires for codes Home Assistant sends too.
  - **Received IR code** (diagnostic) fires for every code received: NEC codes with their
    `address` and `command`, anything else with its raw `timings`.

## Adding a model

1. Set up an existing model with a receiver.
2. Point the new remote at the receiver and press each button once. On a remote for
   several Fosi devices, press the device's product button first.
3. Read `address` and `command` of each press from the history of "Received IR code".
4. Add a `FosiModel` to [`const.py`](custom_components/fosi_infrared/const.py) and names
   for new code keys to the files in `translations/`, then open a pull request.

## Development

The tests run the integration in a real Home Assistant against a fake infrared
transmitter and receiver, inside the Home Assistant image:

```sh
docker run --rm -v "$PWD:/repo:ro" --entrypoint python3 \
  ghcr.io/home-assistant/home-assistant:2026.11 \
  -I /repo/tests/test_integration.py /repo/custom_components/fosi_infrared
```

GitHub Actions runs them against 2026.11 and the current release, together with
Home Assistant's hassfest and the HACS validation, on every push and weekly.

## License

The code is under the [MIT License](LICENSE).

The Fosi Audio name and logo are trademarks of Fosi Audio. The logo files in
`custom_components/fosi_infrared/brand/` and `images/` are taken from
[fosiaudio.com](https://fosiaudio.com/) and are only used to show which brand this
integration works with. All rights to them remain with Fosi Audio, and they are not
covered by the MIT License. This project is not affiliated with, endorsed or sponsored by
Fosi Audio.

The ZD3 remote codes come from the [Flipper IRDB](https://github.com/Lucaslhm/Flipper-IRDB)
(CC0 1.0). The ZP3 codes and the ZD3's next input were learned from Fosi's remote.
