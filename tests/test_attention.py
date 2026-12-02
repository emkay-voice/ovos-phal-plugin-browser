from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_phal_plugin_browser.attention import ATTENTION_TOPICS, AttentionMixin


class Plugin(AttentionMixin):
    def __init__(self):
        self.bus = FakeBus()
        self.posted = []
        self._post = self.posted.append
        for topic, handler in self._attention_handlers().items():
            self.bus.on(topic, handler)


def test_every_attention_message_goes_to_the_page():
    p = Plugin()
    data = {"id": "break", "text": "Time for a break", "actions": [{"id": "start", "label": "Start"}]}
    p.bus.emit(Message("ovos.attention", data))
    p.bus.emit(Message("ovos.attention.clear", {"id": "break"}))
    p.bus.emit(Message("ovos.attention.status"))
    assert p.posted == [
        {"request": "attention", "message": {"type": "ovos.attention", "data": data}},
        {"request": "attention", "message": {"type": "ovos.attention.clear", "data": {"id": "break"}}},
        {"request": "attention", "message": {"type": "ovos.attention.status", "data": {}}},
    ]


def test_the_page_answers_the_actions_itself():
    # ovos.attention.action is emitted by the page, not handled here
    assert "ovos.attention.action" not in ATTENTION_TOPICS
