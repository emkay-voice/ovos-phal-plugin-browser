# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-phal-plugin-browser/main/icon.png' card_color='#000000' width='50' height='50' style='vertical-align:bottom'/> ovos-phal-plugin-browser

An [OpenVoiceOS](https://openvoiceos.org) PHAL plugin whose hardware is a
**browser tab**: volume, location, power, connectivity, sensors and the
camera, answered on the bus exactly as the device plugins answer them, with
the actual work done by the web page OVOS runs in.

It was made for [Emkay](https://github.com/emkay-voice/emkay), OpenVoiceOS in
the browser (Pyodide), and is what Emkay uses. Any host that runs OVOS in a
page can use it the same way.

## What it answers

| Bus messages | Behaves like | The page does |
|---|---|---|
| `mycroft.volume.get/set/increase/decrease/mute/unmute/mute.toggle` | ovos-PHAL-plugin-alsa: `percent` 0..1, `{percent, muted}` answers and change reports, level kept in the plugin's settings | sets the gain of the one audio node everything plays through |
| `ovos.ipgeo.update` | ovos-phal-plugin-ipgeo: fills the *assistant* config layer (below the user layer, so a location the user set always wins) | asks the browser's geolocation (the user is asked first); OVOS' `get_reverse_geolocation` turns it into city, country and time zone. Until then, the browser's time zone |
| `system.reboot`, `system.shutdown`, `system.mycroft.service.restart`, `system.factory.reset`, `system.configure.language`, `system.ssh.*` | ovos-PHAL-plugin-system | reloads the page, blanks the screen until tapped, wipes the saved data; ssh is reported as not available |
| `ovos.PHAL.internet_check` | ovos-PHAL-plugin-connectivity-events | reports `navigator.onLine` and its changes |
| `ovos.phal.camera.ping/open/close/get` | ovos-PHAL-plugin-camera: `b64_frame` JPEG answers | opens the browser camera (the user is asked first) and takes a picture |
| `ovos.kiosk.fullscreen/keep_awake/install/status` (and the control panel's `ovos.browser-device.kiosk.*`) | ovos-skill-kiosk's contract: answered on `<type>.response` (and `<type>.done` after a tap) | full screen, keeps the screen on (wake lock), offers "install as an app"; the first and last need a tap, so it shows a button and answers `needs_tap`. The control panel's *Browser device* page has them as buttons under *Screen*, shown by what the answer says (`can_fullscreen`, `fullscreen`, `can_keep_awake`, `keep_awake`, `can_install`) |
| `ovos.local_only`, `ovos.local_only.status` | ovos-skill-guardian's contract: `{enabled, stt, tts}` on `<type>.response`, `ovos.local_only.changed` when it switches | STT and TTS move into the page (whisper-browser, piper-browser), the network is refused but for the app's own site and model downloads, a shield shows on the screen. Kept in the user mycroft.conf (`local_only`) |
| `ovos.phal.sensor`, `ovos.phal.binary_sensor` (emitted) | ovos-PHAL-sensors | sends what the browser knows: battery, network, screen on and orientation, moving or still, how the phone lies, compass, storage, memory and CPU cores |
| `ovos.sound.devices`, `ovos.sound.devices.set` (and the control panel's `ovos.browser-device.sound`, `.sound.set`) | a hardware-neutral contract: `{mics, speakers}` as `{value, label}` with `""` the device's default first, `{mic, speaker, can_choose_speaker}` on `<type>.response` | lists what the browser sees (`enumerateDevices`) and uses the choice for the listener and the wake word (`getUserMedia`) and for sound (`setSinkId`); kept in the browser on the device. The control panel's *Browser device* page shows and sets it, also from another device |
| `ovos.attention`, `ovos.attention.clear`, `ovos.attention.status` (and `ovos.attention.action` emitted) | a hardware-neutral contract: a skill needs the user now (`{id, title?, text, actions?: [{id, label}], sticky?}`), answered `{shown: "screen" \| "notification" \| "badge" \| "none", needs_tap?}` on `<type>.response` | nothing extra when the page is in front; when it is hidden, a system notification with the actions as buttons (from the service worker, which brings the window to the front when it is tapped), the app's badge and a blinking title. The browser asks for notifications only after a tap, so the first time it shows a button for it and answers `needs_tap` |
| `ovos.phal.sensor.get` | | answers `.response` with every reading as it is now (`sensors`: `{sensor_id: {state, attributes}}`; `sensor_ids` asks for some) – the readings themselves are only sent when they change |

## How a host uses it

The plugin talks to the page through one callable, given when it is made:

```python
from ovos_phal_plugin_browser import BrowserPHAL

plugin = BrowserPHAL(bus=bus, config=config, post=send_to_page,
                     reload_speech=reload_stt_and_tts)
```

`post(change: dict)` gets what the page should do: `{"volume": 0.6, "muted":
false}`, or `{"request": "location" | "camera_check" | "camera_open" |
"camera_close" | "picture" | "reload" | "off" | "forget_welcome"}`,
`{"request": "kiosk", "message": {type, reply, data}}` (the page answers on the bus, as `<reply>.response`)
`{"request": "local_only", "enabled": bool}` (show or hide the shield),
or `{"request": "sound" | "attention", "message": {type, data}}` (the page answers on the bus).
`reload_speech()` is called after local only changed the STT/TTS modules. The page
answers through the plugin's methods: `on_position(lat, lon, error)`,
`on_picture(id, jpeg_b64, error)` and `on_page_event(event, data)` for
`"online"`, `"sensor"`, `"sensor_state"`, `"camera"` and `"picture"`.

Emkay's page side is [`web/device.js`](https://github.com/emkay-voice/emkay/blob/main/web/device.js),
and the wiring is in [`worker_main.py`](https://github.com/emkay-voice/emkay/blob/main/py/emkay_mobile/worker_main.py).

On an ordinary device, with real hardware, use the device plugins instead.
The kiosk and local only messages are hardware-neutral: a PHAL plugin for
other hardware can answer the same ones, and the skills work there too.

## Config

Nothing needs setting. The
volume is kept in `~/.config/OpenVoiceOS/ovos-phal-plugin-browser.json`.

In the [control panel](https://github.com/OpenVoiceOS/ovos-control-panel) the plugin has a page under Device for `camera` and
`default_volume`, saved in `PHAL.ovos-phal-plugin-browser` (`controlpanel.json`).

### Sensors that ask

The sensors whose readings the browser only gives after asking the user are
off until turned on in `PHAL.ovos-phal-plugin-browser.sensors` (the same page
has a switch for each):

| Sensor | Readings | Asks |
| --- | --- | --- |
| `position` | `position_location` ("lat,lon", with latitude, longitude, gps_accuracy) | yes |
| `presence` | `presence_user_active`, `presence_screen_locked` (Idle Detection, Chrome) | yes |
| `mic_level` | `microphone_level` (dBFS, every 5 s) | yes, for the microphone |
| `motion` | `acceleration_magnitude`, `rotation_magnitude`, `magnetic_field_magnitude` | on iOS (and there also for moving/still, position and compass) |
| `camera_presence` | `camera_person`, `camera_looking`, `camera_light` (binary sensors) | yes, for the camera |
| `midi` | `midi_inputs` (how many keyboards; their names in `ports`), and every key as `ovos.midi.input` (below) | yes, for MIDI |

Off means off: the page never touches a sensor that is off, so the browser never asks.
Turned on, the browser asks on the device. A browser only asks after a tap, so a sensor
turned on from somewhere else (another control panel, Home Assistant) waits, with a
"Tap to allow" on the screen. Each sensor's state (`on`, `waiting`, `denied`, `absent`
in this browser, `off`) is answered on `ovos.browser-device.status`. The page is asked
with `{"request": "sensors", "on": {sensor: bool}}` at the start and whenever the setting
changes, and reports `sensor_state` events back.

### Someone there: the camera

`camera_presence` watches, at a very low resolution, whether someone is there
(#8). The page looks at a tiny grey copy of the picture for movement and
darkness, and only after movement at a small frame for faces (on Emkay with
OpenCV's YuNet, 227 KB, in a worker of its own), so older phones and tablets
manage it. Nothing leaves the device and no picture is kept. With it:

- the screen dozes when no face has been seen for `sleep_after` minutes
  (0 never), or after half a minute of darkness when `sleep_in_dark`; a face,
  a tap, the wake word or the assistant speaking wakes it;
- with `look_to_talk`, someone who comes and looks straight at the screen gets
  it listening, no wake word needed – once a visit, so reading a skill's page
  doesn't keep starting it.

Set in `PHAL.ovos-phal-plugin-browser.camera_presence` (the control panel's
page has a section for it) and sent to the page with the sensors:
`{"request": "sensors", "on": {...}, "camera_presence": {"sleep_after": 2,
"sleep_in_dark": true, "look_to_talk": true}}`. Movement alone (a TV, a
curtain, the cat) keeps nothing awake; it only makes the page look for a face.

### MIDI keyboards

On a device, ovos-phal-plugin-midi reads keyboards plugged into it with
python-rtmidi and puts what is played on the bus as `ovos.midi.input`
(`port`, `type`, `channel`, `note`, `velocity`, `control`, `value`, `program`,
`pitch` - mido's names). In a browser python-rtmidi can't run, so with the
`midi` sensor on, the page reads the keyboards with Web MIDI and this plugin
sends the very same messages - a skill that follows a keyboard (the music
teacher, the jam band) works the same in both. Web MIDI is in Chrome, Edge,
Opera and desktop Firefox, not in Safari; the browser asks before a page may
use it.

`midi_thru` (`PHAL.ovos-phal-plugin-browser.midi_thru`, off by default) also
plays what you play on the device's own synth (`ovos.midi.events` to
ovos-phal-plugin-midi), for a keyboard with no sound of its own.

To try it without a keyboard: a virtual one on the computer, e.g. VMPK
(Virtual MIDI Piano Keyboard), shows up as a MIDI port that the browser sees
like a real keyboard.

## Without the control panel

The settings are in `~/.config/mycroft/mycroft.conf`, under `PHAL` → `ovos-phal-plugin-browser`:

| Setting | Default | What it does |
|---|---|---|
| `camera` | `true` | Let skills use the camera. The browser still asks first |
| `default_volume` | `75` | The volume to start with, 0–100, the first time only |
| `midi_thru` | `false` | What you play on a keyboard also sounds from the device |
| `sensors` | `{}` | The sensors that ask, each on with `true`: `position`, `presence`, `mic_level`, `motion`, `camera_presence` and `midi`, [above](#sensors-that-ask) |
| `camera_presence` | `{"sleep_after": 2, "sleep_in_dark": true, "look_to_talk": true}` | With that sensor on: minutes without a face before the screen dozes (`0` never), whether it dozes in the dark, and whether looking at it gets it listening |
| `enabled` | `true` | The plugin itself. `false` turns it off |

For example, a screen that wakes when someone comes, but only listens for the wake word:

```json
{
  "PHAL": {
    "ovos-phal-plugin-browser": {
      "sensors": {
        "camera_presence": true
      },
      "camera_presence": {
        "look_to_talk": false
      }
    }
  }
}
```

If `mycroft.conf` already has a `PHAL` part, put the plugin's part inside it. Restart OpenVoiceOS
afterwards.

## Questions and ideas

Ask, share an idea or show what you made in [Emkay's discussions](https://github.com/orgs/emkay-voice/discussions) – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-phal-plugin-browser/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
