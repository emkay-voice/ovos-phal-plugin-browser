"""Printing a document a skill made, for the browser PHAL plugin.

Some answers are worth having on paper: Bricks' order slip with the bricks
to buy, a shopping list, a recipe. The skill makes the page (plain HTML);
the device does what it can to print it. The bus contract is
hardware-neutral, so another PHAL plugin can answer it in its own way (send
it to a printer with CUPS, save it as a file):

    ovos.document.print   {"id"?, "title", "html"}
    -> .response          {"id"?, "shown": "tap" | "none"}

No answer means the device has no way to print; the skill should say where
else to find it.

In a browser only the page can open the print dialog – which also saves as
PDF – and only after a tap, so the page shows a "Tap to print …" button and
answers on the bus itself (Emkay's web/document.js). This plugin hands it
the request: `{"request": "document", "message": {type, data}}`.
"""

DOCUMENT_TOPICS = ("ovos.document.print",)


class DocumentMixin:
    """`ovos.document.*` handlers, for BrowserPHAL."""

    def _document_handlers(self):
        return {topic: self.handle_document for topic in DOCUMENT_TOPICS}

    def handle_document(self, message):
        self._post({"request": "document",
                    "message": {"type": message.msg_type, "data": message.data or {}}})
