from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_phal_plugin_browser.document import DOCUMENT_TOPICS, DocumentMixin


class Plugin(DocumentMixin):
    def __init__(self):
        self.bus = FakeBus()
        self.posted = []
        self._post = self.posted.append
        for topic, handler in self._document_handlers().items():
            self.bus.on(topic, handler)


def test_a_document_goes_to_the_page():
    p = Plugin()
    data = {"id": "slip", "title": "My bricks", "html": "<h1>My bricks</h1>"}
    p.bus.emit(Message("ovos.document.print", data))
    assert p.posted == [{"request": "document", "message": {"type": "ovos.document.print", "data": data}}]


def test_topics():
    assert DOCUMENT_TOPICS == ("ovos.document.print",)
