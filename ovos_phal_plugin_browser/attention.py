"""Attention: a skill needs the user now, for the browser PHAL plugin.

A reminder (the exercise coach's break, a timer) is easy to miss when the
assistant is behind other windows, or the sound is off. The skill only says
it needs the user; the device does what it can to get their attention. The
bus contract is hardware-neutral, so another PHAL plugin can answer it in
its own way (turn a screen on, notify-send on a desktop):

    ovos.attention          {"id", "title"?, "text", "actions"?: [{"id", "label"}],
                             "sticky"?: bool}
    -> .response            {"shown": "screen" | "notification" | "badge" | "none",
                             "needs_tap"?: true, "supported"?: false}
    ovos.attention.action   {"id", "action"}   emitted when the user taps a button
                                               ("open" for the notification itself)
    ovos.attention.clear    {"id"}             the skill got its answer another way
    ovos.attention.status   {}
    -> .response            {"notifications": "granted" | "denied" | "ask" |
                             "unsupported", "badge": bool, "visible": bool}

No answer means the device has nothing to get attention with.

In a browser only the page can show a notification, set the app's badge and
come to the front when the notification is tapped (its service worker), and
the browser only lets it ask for notifications after a tap, so the page
answers on the bus itself (Emkay's web/attention.js). This plugin hands it
the request: `{"request": "attention", "message": {type, data}}`.
"""

ATTENTION_TOPICS = ("ovos.attention", "ovos.attention.clear", "ovos.attention.status")


class AttentionMixin:
    """`ovos.attention*` handlers, for BrowserPHAL."""

    def _attention_handlers(self):
        return {topic: self.handle_attention for topic in ATTENTION_TOPICS}

    def handle_attention(self, message):
        self._post({"request": "attention",
                    "message": {"type": message.msg_type, "data": message.data or {}}})
