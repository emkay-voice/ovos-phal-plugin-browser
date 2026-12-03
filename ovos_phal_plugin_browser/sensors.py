"""The sensors that need the user's permission, each off until turned on.

What a browser tells without asking (battery, network, screen, storage,
memory, CPU, and motion where the browser doesn't ask) is always reported
(device.py). The sensors here ask the user on the device, so they are off
unless turned on in ``PHAL.ovos-phal-plugin-browser.sensors``:

- ``position``: where the device is, followed over time (Geolocation)
- ``presence``: someone at the screen, and whether it is locked (Idle Detection, Chrome)
- ``mic_level``: how loud the room is, in dBFS (the microphone)
- ``motion``: acceleration, rotation and the magnetic field (Generic Sensors;
  on iOS also the permission the moving/still and position sensors need)
- ``camera_presence``: someone there, seen by the camera (#8). The screen
  dozes when no face has been seen for a while or the room is dark, wakes
  when a face shows up, and someone who comes and looks straight at the
  assistant gets it listening, no wake word needed (once a visit). Reported
  as ``camera_person``, ``camera_looking`` and ``camera_light``. How it
  behaves is ``PHAL.ovos-phal-plugin-browser.camera_presence``:
  ``sleep_after`` (minutes without a face, 0 never), ``sleep_in_dark`` and
  ``look_to_talk``. Nothing leaves the device.
- ``midi``: MIDI keyboards plugged into the device (Web MIDI), on the bus as
  ``ovos.midi.input`` (midi.py)

Off means off: the page never touches a sensor that is off, so the browser
never asks for it. Turned on, the page opens it, and the browser asks on the
device. A browser only asks after a tap there, so a sensor turned on from
somewhere else (the house's control panel, Home Assistant) waits, with
"Tap to allow" on the screen, until someone taps it.

The page reports each sensor's state (``sensor_state``): on, waiting (for a
tap), denied, absent (this browser has no such sensor) or off. The control
panel's page asks for them with ``ovos.browser-device.status``.
"""
from ovos_config import Configuration

SENSORS = ("position", "presence", "mic_level", "motion", "camera_presence", "midi")
#: how the camera presence behaves, unless the settings say otherwise
CAMERA_PRESENCE = {"sleep_after": 2, "sleep_in_dark": True, "look_to_talk": True}
STATES = ("on", "waiting", "denied", "absent", "off")
BUS = "ovos.browser-device."


class SensorsMixin:
    """Turning the sensors that ask on and off, for BrowserPHAL."""

    def _sensors_handlers(self):
        return {
            BUS + "reload": self.send_sensors,
            BUS + "status": self.handle_sensors_status,
            # the readings as they are now, for a skill that just started
            # (ovos.phal.sensor itself is only sent when a reading changes)
            "ovos.phal.sensor.get": self.handle_sensor_get,
            # a change to the settings, whichever way it comes: a file
            # change (updated) or a change on the bus (patch, as the control
            # panel and Home Assistant send it; ovos-config applies it first)
            "configuration.updated": self._on_config_changed,
            "configuration.patch": self._on_config_changed,
        }

    def _sensors_start(self):
        self.sensor_states = {name: "off" for name in SENSORS}
        self._sent_sensors = None
        self.send_sensors()

    @staticmethod
    def wanted_sensors() -> dict:
        """{sensor: on?} from mycroft.conf, as it is now (the panel saves there)."""
        section = (Configuration().get("PHAL", {}).get("ovos-phal-plugin-browser") or {})
        raw = section.get("sensors") or {}
        return {name: bool(raw.get(name, False)) for name in SENSORS}

    @staticmethod
    def camera_presence_options() -> dict:
        """How the camera presence behaves, from mycroft.conf over the defaults."""
        section = (Configuration().get("PHAL", {}).get("ovos-phal-plugin-browser") or {})
        raw = section.get("camera_presence") or {}
        opts = dict(CAMERA_PRESENCE)
        try:
            opts["sleep_after"] = max(0, float(raw.get("sleep_after", opts["sleep_after"])))
        except (TypeError, ValueError):
            pass
        for key in ("sleep_in_dark", "look_to_talk"):
            if key in raw:
                opts[key] = bool(raw[key])
        return opts

    def send_sensors(self, message=None):
        """Tell the page which sensors to have on, and how the camera presence behaves."""
        wanted = self.wanted_sensors()
        options = self.camera_presence_options()
        self._sent_sensors = (wanted, options)
        self._post({"request": "sensors", "on": wanted, "camera_presence": options})

    def _on_config_changed(self, message=None):
        if (self.wanted_sensors(), self.camera_presence_options()) != self._sent_sensors:
            self.send_sensors()

    def on_sensor_state(self, name: str, state: str):
        if name in SENSORS and state in STATES:
            self.sensor_states[name] = state

    def sensors_status(self) -> dict:
        """For the panel's status rows: "<sensor>_<state>": true, and the
        states by name."""
        out = {f"{name}_{state}": True for name, state in self.sensor_states.items()}
        out["states"] = dict(self.sensor_states)
        out["any_waiting"] = "waiting" in self.sensor_states.values()
        return out

    def handle_sensor_get(self, message):
        """Every reading as it is now: {"sensors": {sensor_id: {"state", "attributes"}}},
        or just the ones asked for ({"sensor_ids": [...]})."""
        wanted = set(message.data.get("sensor_ids") or [])
        readings = {sid: {"state": state, "attributes": attributes}
                    for sid, (state, attributes) in getattr(self, "sensors", {}).items()
                    if not wanted or sid in wanted}
        self.bus.emit(message.response({"sensors": readings}))

    def handle_sensors_status(self, message):
        self.bus.emit(message.response(self.sensors_status()))
