"""Run the fosi_infrared custom integration in a real HA core against a fake IR blaster.

Runs inside the Home Assistant image, from the repository root:

    docker run --rm -v "$PWD:/repo:ro" --entrypoint python3 \\
        ghcr.io/home-assistant/home-assistant:2026.11 \\
        -I /repo/tests/test_integration.py /repo/custom_components/fosi_infrared

A small "fake_ir" integration provides an infrared transmitter that records what it is
asked to send and a receiver that the test feeds with raw timings.
"""
import asyncio
import json
import os
import shutil
import sys
import tempfile
import textwrap

from infrared_protocols.commands.nec import NECCommand
from infrared_protocols.commands.rc5 import RC5Command

from homeassistant import bootstrap, loader
from homeassistant.components.infrared import InfraredReceivedSignal
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

FAKE_IR = {
    "manifest.json": json.dumps({"domain": "fake_ir", "name": "Fake IR", "version": "0.0.1",
                                 "config_flow": True, "dependencies": ["infrared"], "codeowners": [],
                                 "iot_class": "local_push"}),
    "__init__.py": """
        from homeassistant.const import Platform
        async def async_setup_entry(hass, entry):
            await hass.config_entries.async_forward_entry_setups(entry, [Platform.INFRARED])
            return True
        async def async_unload_entry(hass, entry):
            return await hass.config_entries.async_unload_platforms(entry, [Platform.INFRARED])
    """,
    "config_flow.py": """
        from homeassistant.config_entries import ConfigFlow
        class FakeFlow(ConfigFlow, domain="fake_ir"):
            async def async_step_user(self, user_input=None):
                return self.async_create_entry(title="Fake IR", data={})
    """,
    "infrared.py": """
        from homeassistant.components.infrared import InfraredEmitterEntity, InfraredReceiverEntity
        class Emitter(InfraredEmitterEntity):
            _attr_name = "Fake transmitter"
            def __init__(self, entry_id):
                self._attr_unique_id = f"{entry_id}_tx"
            async def async_send_command(self, command):
                self.hass.data.setdefault("fake_ir_sent", []).append(command)
        class Receiver(InfraredReceiverEntity):
            _attr_name = "Fake receiver"
            def __init__(self, entry_id):
                self._attr_unique_id = f"{entry_id}_rx"
        async def async_setup_entry(hass, entry, async_add_entities):
            receiver = Receiver(entry.entry_id)
            hass.data.setdefault("fake_ir_receiver", receiver)
            async_add_entities([Emitter(entry.entry_id), receiver])
    """,
}


async def main():
    cfg = tempfile.mkdtemp()
    shutil.copytree(sys.argv[1], f"{cfg}/custom_components/fosi_infrared")
    os.makedirs(f"{cfg}/custom_components/fake_ir")
    for name, body in FAKE_IR.items():
        open(f"{cfg}/custom_components/fake_ir/{name}", "w").write(textwrap.dedent(body))
    open(f"{cfg}/configuration.yaml", "w").write("homeassistant:\n")
    hass = HomeAssistant(cfg)
    loader.async_setup(hass)
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.config.skip_pip = True
    assert await bootstrap.async_from_config_dict({"homeassistant": {"time_zone": "Europe/Berlin", "language": "de"}}, hass)
    await hass.async_start()
    await hass.async_block_till_done()

    failed = 0

    def check(name, ok, detail=""):
        nonlocal failed
        failed += not ok
        print("  %-4s %s%s" % ("ok" if ok else "FAIL", name, "" if ok else "   got: %s" % (detail,)))

    flow = hass.config_entries.flow
    print("Config flow")
    result = await flow.async_init("fosi_infrared", context={"source": "user"})
    check("no infrared transmitter yet: aborts with no_emitters", result.get("reason") == "no_emitters", result)

    fake = (await flow.async_init("fake_ir", context={"source": "user"}))["result"]
    await hass.async_block_till_done()
    reg = er.async_get(hass)
    tx = reg.async_get_entity_id("infrared", "fake_ir", f"{fake.entry_id}_tx")
    rx = reg.async_get_entity_id("infrared", "fake_ir", f"{fake.entry_id}_rx")

    result = await flow.async_init("fosi_infrared", context={"source": "user"})
    fields = [str(k) for k in result["data_schema"].schema]
    check("form asks for model, transmitter and optional receiver",
          result["type"] == "form" and fields == ["model", "infrared_emitter_entity_id", "infrared_receiver_entity_id"], fields)
    result = await flow.async_configure(result["flow_id"], {"model": "zd3", "infrared_emitter_entity_id": tx, "infrared_receiver_entity_id": rx})
    await hass.async_block_till_done()
    check("creates the entry 'Fosi Audio ZD3'", result["type"] == "create_entry" and result["title"] == "Fosi Audio ZD3", result)
    entry = result["result"]

    result = await flow.async_init("fosi_infrared", context={"source": "user"})
    result = await flow.async_configure(result["flow_id"], {"model": "zd3", "infrared_emitter_entity_id": tx})
    check("same model and transmitter again: aborts with already_configured", result.get("reason") == "already_configured", result)

    ent = lambda platform, suffix: reg.async_get_entity_id(platform, "fosi_infrared", f"{entry.entry_id}_{suffix}")
    sent = hass.data.setdefault("fake_ir_sent", [])

    def last_sent():
        c = sent[-1]
        back = NECCommand.from_raw_timings(c.get_raw_timings())
        return (c.address, c.command, back.address if back else None, back.command if back else None)

    print("Sending")
    buttons = sorted(e.unique_id.split("_", 1)[1] for e in reg.entities.values() if e.platform == "fosi_infrared" and e.domain == "button")
    check("13 buttons, one per ZD3 code", len(buttons) == 13, buttons)

    await hass.services.async_call("button", "press", {"entity_id": ent("button", "power")}, blocking=True)
    check("Power sends NEC address 0x01FA command 0x05 (and decodes back to it)", last_sent() == (0x01FA, 0x05, 0x01FA, 0x05), last_sent())
    c = sent[-1].get_raw_timings()
    data = sum((1 << i) for i in range(32) if -c[3 + 2 * i] > 1000)
    check("on the wire: bytes FA 01 05 FA, as in the Flipper file", data.to_bytes(4, "little") == bytes([0xFA, 0x01, 0x05, 0xFA]), data.to_bytes(4, "little").hex())

    mp = ent("media_player", "media_player")
    await hass.services.async_call("media_player", "volume_up", {"entity_id": mp}, blocking=True)
    check("media player volume up sends 0x03", last_sent()[1] == 0x03, last_sent())
    await hass.services.async_call("media_player", "volume_down", {"entity_id": mp}, blocking=True)
    check("media player volume down sends 0x07", last_sent()[1] == 0x07, last_sent())
    await hass.services.async_call("media_player", "select_source", {"entity_id": mp, "source": "optical"}, blocking=True)
    s = hass.states.get(mp)
    check("select source optical sends 0x08 and shows optical", last_sent()[1] == 0x08 and s.attributes.get("source") == "optical", (last_sent(), s.attributes.get("source")))
    check("media player: on, assumed state, inputs coax/optical/usb/hdmi/bluetooth",
          s.state == "on" and s.attributes.get("assumed_state") and s.attributes.get("source_list") == ["coax", "optical", "usb", "hdmi", "bluetooth"], s)

    names = [hass.states.get(e).attributes.get("friendly_name") for e in (mp, ent("button", "power"), ent("button", "volume_up"), ent("event", "received_command"), ent("event", "received_code"))]
    check("German names", names == ["Fosi Audio ZD3", "Fosi Audio ZD3 Ein/Aus", "Fosi Audio ZD3 Lauter", "Fosi Audio ZD3 Empfangener Befehl", "Fosi Audio ZD3 Empfangener IR-Code"], names)

    print("Receiving")
    receiver = hass.data["fake_ir_receiver"]
    cmd_ev, code_ev = ent("event", "received_command"), ent("event", "received_code")

    def receive(timings):
        receiver._handle_received_signal(InfraredReceivedSignal(timings=timings))

    receive(NECCommand(address=0x01FA, command=0x07).get_raw_timings()); await hass.async_block_till_done()
    a = hass.states.get(cmd_ev).attributes
    b = hass.states.get(code_ev).attributes
    check("ZD3 volume down received: 'Empfangener Befehl' fires volume_down", a.get("event_type") == "volume_down", a)
    check("...and the learning entity shows address 0x01FA command 0x07", (b.get("event_type"), b.get("address"), b.get("command")) == ("nec", "0x01FA", "0x07"), b)

    before = hass.states.get(cmd_ev).state
    receive(NECCommand(address=0x04, command=0x08).get_raw_timings()); await hass.async_block_till_done()
    b = hass.states.get(code_ev).attributes
    check("LG power code: ZD3 command entity stays quiet", hass.states.get(cmd_ev).state == before, hass.states.get(cmd_ev))
    check("...learning entity shows it as 0xFB04 / 0x08", (b.get("address"), b.get("command")) == ("0xFB04", "0x08"), b)
    again = NECCommand(address=int(b["address"], 16), command=int(b["command"], 16)).get_raw_timings()
    check("...and that address and command send exactly the received frame", again == NECCommand(address=0x04, command=0x08).get_raw_timings())

    receive(NECCommand(address=0x01FA, command=0x55).get_raw_timings()); await hass.async_block_till_done()
    check("ZD3 address with an unlisted command: event 'unknown'", hass.states.get(cmd_ev).attributes.get("event_type") == "unknown", hass.states.get(cmd_ev))

    rc5 = RC5Command(address=0x10, command=0x0C).get_raw_timings()
    receive(rc5); await hass.async_block_till_done()
    b = hass.states.get(code_ev).attributes
    check("non-NEC code (RC5): learning entity fires 'other' with the raw timings", b.get("event_type") == "other" and b.get("timings") == list(rc5), b.get("event_type"))

    state_before = hass.states.get(code_ev).state
    receive([9000, -2250, 562]); await hass.async_block_till_done()
    check("NEC repeat frame of a held button: ignored", hass.states.get(code_ev).state == state_before)

    print("Availability")
    hass.states.async_set(tx, "unavailable"); await hass.async_block_till_done()
    check("transmitter unavailable: buttons and media player unavailable",
          hass.states.get(ent("button", "mute")).state == "unavailable" and hass.states.get(mp).state == "unavailable")
    hass.states.async_set(rx, "unavailable"); await hass.async_block_till_done()
    check("receiver unavailable: event entities unavailable", hass.states.get(cmd_ev).state == "unavailable")

    print("Without a receiver")
    fake2 = (await flow.async_init("fake_ir", context={"source": "user"}))["result"]  # a second blaster
    await hass.async_block_till_done()
    tx2 = reg.async_get_entity_id("infrared", "fake_ir", f"{fake2.entry_id}_tx")
    result = await flow.async_init("fosi_infrared", context={"source": "user"})
    result = await flow.async_configure(result["flow_id"], {"model": "zd3", "infrared_emitter_entity_id": tx2})
    await hass.async_block_till_done()
    entry2 = result.get("result")
    events2 = [e for e in reg.entities.values() if entry2 and e.config_entry_id == entry2.entry_id and e.domain == "event"]
    check("no receiver chosen: no event entities", result["type"] == "create_entry" and events2 == [], (result.get("reason"), events2))

    print("Brand images (HA's sizes for brand/)")
    from PIL import Image
    for prefix in ("", "dark_"):
        for name, check_size in (("icon.png", lambda s: s == (256, 256)), ("icon@2x.png", lambda s: s == (512, 512)),
                                 ("logo.png", lambda s: 128 <= min(s) <= 256), ("logo@2x.png", lambda s: 256 <= min(s) <= 512)):
            with Image.open(f"{sys.argv[1]}/brand/{prefix}{name}") as im:
                check(f"{prefix}{name}: PNG with transparency, {im.size[0]}x{im.size[1]}",
                      im.format == "PNG" and im.mode == "RGBA" and check_size(im.size), (im.format, im.mode, im.size))

    print("Unload")
    ok = await hass.config_entries.async_unload(entry.entry_id); await hass.async_block_till_done()
    check("entry unloads", ok and hass.states.get(mp).state == "unavailable", hass.states.get(mp))

    await hass.async_stop(force=True)
    print("FAILED: %d" % failed if failed else "all checks passed")
    sys.exit(1 if failed else 0)


asyncio.run(main())
