"""MIDI keyboards plugged into the device, through the browser (Web MIDI).

On a device, ovos-phal-plugin-midi reads keyboards with python-rtmidi and
puts what is played on the bus as ``ovos.midi.input``; skills follow that
(the music teacher hears exactly which keys you pressed, the jam band can
play along). In a browser python-rtmidi can't run, so the page reads the
keyboards with Web MIDI (Chrome, Edge, Opera, desktop Firefox - not Safari)
and this plugin puts them on the bus with the same message and the same
data, so the skills can't tell the difference.

It is one of the sensors that ask (``sensors.midi``, off until turned on):
the browser asks the user before a page may use MIDI.

With ``midi_thru`` (``PHAL.ovos-phal-plugin-browser.midi_thru``, off by
default) what is played also sounds through the device's own synth
(ovos-phal-plugin-midi, ``ovos.midi.events``) - for a keyboard with no
sound of its own.

Which keyboards are there is reported as the sensor ``midi_inputs`` (how
many, their names in the attributes).
"""
from ovos_bus_client.message import Message
from ovos_config import Configuration

#: the status byte's high nibble -> the message, in mido's names (as ovos-phal-plugin-midi sends them)
KINDS = {0x80: "note_off", 0x90: "note_on", 0xA0: "polytouch", 0xB0: "control_change",
         0xC0: "program_change", 0xD0: "aftertouch", 0xE0: "pitchwheel"}


def parse(port: str, data: list) -> dict | None:
    """Raw MIDI bytes -> ovos.midi.input's data; None for what isn't a channel message."""
    if not data:
        return None
    status = int(data[0]) & 0xFF
    kind = KINDS.get(status & 0xF0)
    if kind is None:                       # system messages: clock, sysex, ...
        return None
    d = [int(x) & 0x7F for x in data[1:3]] + [0, 0]
    out = {"port": port, "type": kind, "channel": status & 0x0F}
    if kind in ("note_on", "note_off"):
        out.update(note=d[0], velocity=d[1])
    elif kind == "polytouch":
        out.update(note=d[0], value=d[1])
    elif kind == "control_change":
        out.update(control=d[0], value=d[1])
    elif kind == "program_change":
        out.update(program=d[0])
    elif kind == "aftertouch":
        out.update(value=d[0])
    elif kind == "pitchwheel":
        out.update(pitch=(d[1] << 7 | d[0]) - 8192)
    return out


class MidiMixin:
    """MIDI from the page onto the bus, for BrowserPHAL."""

    midi_ports: list = []

    @staticmethod
    def midi_thru() -> bool:
        section = (Configuration().get("PHAL", {}).get("ovos-phal-plugin-browser") or {})
        return bool(section.get("midi_thru", False))

    def on_midi(self, port: str, data: list):
        msg = parse(port, data)
        if msg is None:
            return
        self.bus.emit(Message("ovos.midi.input", msg))
        if self.midi_thru():
            self._midi_thru(msg)

    def _midi_thru(self, m: dict):
        kind, ch = m["type"], m["channel"]
        if kind == "note_on" and m["velocity"] > 0:
            ev = ["on", 0, ch, m["note"], m["velocity"]]
        elif kind in ("note_on", "note_off"):
            ev = ["off", 0, ch, m["note"]]
        elif kind == "program_change":
            ev = ["program", 0, ch, m["program"]]
        elif kind == "control_change":
            ev = ["cc", 0, ch, m["control"], m["value"]]
        else:
            return
        self.bus.emit(Message("ovos.midi.events", {"source": f"thru:{m['port']}", "events": [ev]}))

    def on_midi_ports(self, inputs: list):
        self.midi_ports = [str(i) for i in inputs or []]
        self.sensor_reading("midi", "inputs", len(self.midi_ports),
                            attributes={"ports": self.midi_ports, "icon": "mdi:piano"})
