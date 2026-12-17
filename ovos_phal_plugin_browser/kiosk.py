"""Kiosk: the screen as a dedicated device, for the browser PHAL plugin.

The bus contract is hardware-neutral (ovos-skill-kiosk sends it; another
PHAL plugin can answer it for its own screen, e.g. a Pi with a kiosk
browser):

    ovos.kiosk.fullscreen   {"enabled": bool}
    ovos.kiosk.keep_awake   {"enabled": bool}
    ovos.kiosk.install      {}
    ovos.kiosk.status       {}
    -> <type>.response      {"fullscreen", "keep_awake", "installed", ...,
                             "needs_tap"?: true, "supported"?: false}
    -> <type>.done          the same, once a tap has finished the job

No answer means the device has no screen to manage.

The control panel's page ("The screen", controlpanel.json) asks the same
under ovos.browser-device.kiosk.*; the page gets it as ovos.kiosk.* with
`reply`, the type to answer as. Its buttons show by what the answer says:
can_fullscreen, fullscreen, can_keep_awake, keep_awake, can_install.

A browser only allows full screen and "install as an app" right after a
tap, so the page shows a button for it and answers `needs_tap`; the page
answers on the bus itself (Emkay's web/app.js onKiosk). This plugin hands
it the request: `{"request": "kiosk", "message": {type, data}}`.
"""

KIOSK_TOPICS = ("ovos.kiosk.fullscreen", "ovos.kiosk.keep_awake",
                "ovos.kiosk.install", "ovos.kiosk.status")
#: the control panel's page asks the same under its own prefix (controlpanel.json, "The screen")
PANEL_PREFIX = "ovos.browser-device.kiosk."


class KioskMixin:
    """`ovos.kiosk.*` handlers, for BrowserPHAL."""

    def _kiosk_handlers(self):
        topics = KIOSK_TOPICS + tuple(PANEL_PREFIX + t.rsplit(".", 1)[1] for t in KIOSK_TOPICS)
        return {topic: self.handle_kiosk for topic in topics}

    def handle_kiosk(self, message):
        """The page gets the request as ovos.kiosk.*; `reply` is the type it answers as (<reply>.response)."""
        kind = message.msg_type
        if kind.startswith(PANEL_PREFIX):
            kind = "ovos.kiosk." + kind[len(PANEL_PREFIX):]
        self._post({"request": "kiosk",
                    "message": {"type": kind, "reply": message.msg_type, "data": message.data or {}}})
