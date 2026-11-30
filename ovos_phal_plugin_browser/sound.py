"""Microphone and speaker: which ones the device uses, for the browser PHAL plugin.

On a PC or a Raspberry Pi there is often more than one of each (a USB
microphone, a speaker over HDMI), and the default is not always the right
one. The bus contract is hardware-neutral, so another PHAL plugin can
answer it for its own sound system (ALSA, PipeWire) and the control panel
page works the same on any OVOS:

    ovos.sound.devices       {}
    -> .response             {"mics": [{"value", "label"}], "speakers": [...],
                              "mic": <value>, "speaker": <value>,
                              "can_choose_speaker": bool}
    ovos.sound.devices.set   {"mic"?: <value>, "speaker"?: <value>}
    -> .response             the same as above, after the change

"" is the device's default, and the lists start with it. The control
panel's page (controlpanel.json) asks the same under its own prefix
(ovos.browser-device.sound, .sound.set).

In a browser only the page sees the devices (enumerateDevices) and can open
them (getUserMedia, setSinkId), and the choice is kept in the browser, so
the page answers on the bus itself (Emkay's web/sound.js). This plugin hands
it the request: `{"request": "sound", "message": {type, data}}`.
"""

SOUND_TOPICS = ("ovos.sound.devices", "ovos.sound.devices.set",
                "ovos.browser-device.sound", "ovos.browser-device.sound.set")


class SoundMixin:
    """`ovos.sound.devices*` handlers, for BrowserPHAL."""

    def _sound_handlers(self):
        return {topic: self.handle_sound for topic in SOUND_TOPICS}

    def handle_sound(self, message):
        self._post({"request": "sound",
                    "message": {"type": message.msg_type, "data": message.data or {}}})
