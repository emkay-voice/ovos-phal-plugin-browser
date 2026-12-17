from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_phal_plugin_browser.kiosk import KioskMixin


class Plugin(KioskMixin):
    def __init__(self):
        self.bus = FakeBus()
        self.posted = []
        self._post = self.posted.append
        for topic, handler in self._kiosk_handlers().items():
            self.bus.on(topic, handler)


def test_the_skill_and_the_panel_page_ask_the_page_the_same():
    p = Plugin()
    p.bus.emit(Message("ovos.kiosk.fullscreen", {"enabled": True}))
    p.bus.emit(Message("ovos.browser-device.kiosk.keep_awake", {"enabled": False}))
    p.bus.emit(Message("ovos.browser-device.kiosk.status"))
    assert p.posted == [
        {"request": "kiosk", "message": {"type": "ovos.kiosk.fullscreen", "reply": "ovos.kiosk.fullscreen", "data": {"enabled": True}}},
        {"request": "kiosk", "message": {"type": "ovos.kiosk.keep_awake", "reply": "ovos.browser-device.kiosk.keep_awake", "data": {"enabled": False}}},
        {"request": "kiosk", "message": {"type": "ovos.kiosk.status", "reply": "ovos.browser-device.kiosk.status", "data": {}}},
    ]
