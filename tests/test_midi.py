"""MIDI keyboards through the browser: the page's bytes onto the bus as
ovos.midi.input, as ovos-phal-plugin-midi sends them on a device."""
from unittest import mock

from ovos_utils.fakebus import FakeBus

from ovos_phal_plugin_browser import midi
from ovos_phal_plugin_browser.midi import MidiMixin, parse
from ovos_phal_plugin_browser.sensors import SENSORS


def test_parse_like_mido():
    assert parse("Keys", [0x90, 60, 100]) == {"port": "Keys", "type": "note_on", "channel": 0, "note": 60, "velocity": 100}
    assert parse("Keys", [0x91, 60, 0])["type"] == "note_on"          # (a note_on of 0 is how many keyboards let go)
    assert parse("Keys", [0x80, 60, 64]) == {"port": "Keys", "type": "note_off", "channel": 0, "note": 60, "velocity": 64}
    assert parse("K", [0xB0, 64, 127]) == {"port": "K", "type": "control_change", "channel": 0, "control": 64, "value": 127}
    assert parse("K", [0xC3, 5]) == {"port": "K", "type": "program_change", "channel": 3, "program": 5}
    assert parse("K", [0xE0, 0, 64])["pitch"] == 0 and parse("K", [0xE0, 127, 127])["pitch"] == 8191
    assert parse("K", [0xF8]) is None and parse("K", []) is None and parse("K", [0xF0, 1, 2, 0xF7]) is None


class Plugin(MidiMixin):
    def __init__(self, thru=False):
        self.bus = FakeBus()
        self.sent, self.readings = [], []
        self.bus.on("message", lambda m: self.sent.append(m))
        self.thru = thru

    def sensor_reading(self, *a, **k):
        self.readings.append((a, k))


def _msgs(p, topic):
    import json
    return [json.loads(m)["data"] for m in p.sent if json.loads(m)["type"] == topic]


def test_keys_go_on_the_bus():
    p = Plugin()
    with mock.patch.object(midi, "Configuration", lambda: {}):
        p.on_midi("USB Keyboard", [0x90, 64, 90])
        p.on_midi("USB Keyboard", [0xFE])
    assert _msgs(p, "ovos.midi.input") == [{"port": "USB Keyboard", "type": "note_on", "channel": 0, "note": 64,
                                           "velocity": 90}]
    assert _msgs(p, "ovos.midi.events") == []


def test_thru_plays_it_on_the_device():
    p = Plugin()
    conf = {"PHAL": {"ovos-phal-plugin-browser": {"midi_thru": True}}}
    with mock.patch.object(midi, "Configuration", lambda: conf):
        p.on_midi("K", [0x90, 64, 90])
        p.on_midi("K", [0x80, 64, 0])
    assert [e["events"] for e in _msgs(p, "ovos.midi.events")] == [[["on", 0, 0, 64, 90]], [["off", 0, 0, 64]]]


def test_the_keyboards_there():
    p = Plugin()
    p.on_midi_ports(["USB Keyboard", "VMPK Output"])
    assert p.readings[-1][0] == ("midi", "inputs", 2)
    assert p.readings[-1][1]["attributes"]["ports"] == ["USB Keyboard", "VMPK Output"]


def test_midi_is_a_sensor_that_asks():
    assert "midi" in SENSORS
