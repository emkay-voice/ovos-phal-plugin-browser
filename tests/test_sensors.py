from unittest import mock

from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_phal_plugin_browser import sensors
from ovos_phal_plugin_browser.sensors import CAMERA_PRESENCE, SENSORS, SensorsMixin


class Plugin(SensorsMixin):
    def __init__(self, conf):
        self.bus = FakeBus()
        self.posted = []
        self._post = self.posted.append
        self.conf = conf
        for topic, handler in self._sensors_handlers().items():
            self.bus.on(topic, handler)
        with self.patched():
            self._sensors_start()

    def patched(self):
        return mock.patch.object(sensors, "Configuration",
                                 lambda: {"PHAL": {"ovos-phal-plugin-browser": self.conf}})


def test_off_until_turned_on():
    p = Plugin({})
    assert p.posted == [{"request": "sensors", "on": {name: False for name in SENSORS},
                         "camera_presence": CAMERA_PRESENCE}]


def test_turned_on_in_the_config_reaches_the_page():
    p = Plugin({})
    p.conf = {"sensors": {"position": True}}
    with p.patched():
        p.bus.emit(Message("configuration.updated"))
        p.bus.emit(Message("configuration.updated"))    # unchanged: not sent again
    assert len(p.posted) == 2
    assert p.posted[-1]["on"]["position"] is True and p.posted[-1]["on"]["presence"] is False


def test_status_for_the_panel():
    p = Plugin({"sensors": {"position": True}})
    p.on_sensor_state("position", "waiting")
    p.on_sensor_state("nonsense", "on")                 # ignored
    answers = []
    p.bus.on("ovos.browser-device.status.response", lambda m: answers.append(m.data))
    p.bus.emit(Message("ovos.browser-device.status"))
    st = answers[0]
    assert st["position_waiting"] and st["any_waiting"] and st["presence_off"]
    assert st["states"]["position"] == "waiting"


def test_a_patch_on_the_bus_reaches_the_page():
    p = Plugin({})
    p.conf = {"sensors": {"motion": True}}
    with p.patched():
        p.bus.emit(Message("configuration.patch", {"config": {}}))
    assert p.posted[-1]["on"]["motion"] is True


def test_the_readings_as_they_are_now():
    p = Plugin({})
    p.sensors = {"battery_percent": (80, {"unit_of_measurement": "%"}), "screen_on": (True, {})}
    got = []
    p.bus.on("ovos.phal.sensor.get.response", lambda m: got.append(m.data))
    p.bus.emit(Message("ovos.phal.sensor.get"))
    p.bus.emit(Message("ovos.phal.sensor.get", {"sensor_ids": ["screen_on"]}))
    assert got[0]["sensors"]["battery_percent"]["state"] == 80
    assert list(got[1]["sensors"]) == ["screen_on"]


def test_camera_presence_settings_reach_the_page():
    p = Plugin({"sensors": {"camera_presence": True}})
    assert p.posted[-1]["on"]["camera_presence"] is True
    p.conf = {"sensors": {"camera_presence": True},
              "camera_presence": {"sleep_after": "5", "look_to_talk": False}}
    with p.patched():
        p.bus.emit(Message("configuration.updated"))
    assert p.posted[-1]["camera_presence"] == {"sleep_after": 5.0, "sleep_in_dark": True,
                                               "look_to_talk": False}
    with p.patched():
        p.bus.emit(Message("configuration.updated"))    # unchanged: not sent again
    assert len(p.posted) == 2


def test_camera_presence_nonsense_falls_back():
    p = Plugin({"camera_presence": {"sleep_after": "soon"}})
    assert p.posted[-1]["camera_presence"]["sleep_after"] == CAMERA_PRESENCE["sleep_after"]
