# Meta Quest 2 without controllers

How a Meta Quest 2 that has no controllers was taken from the "pair your controllers" screen through to a working headset on Horizon OS v60, without updating the firmware and without a jailbreak.

The full write-up, including what worked and what did not, is in [quest2-no-controller-setup-notes.md](quest2-no-controller-setup-notes.md).

## Status

- Completed on one headset: Meta Quest 2, firmware v60 (build `50686620069900150`), no controllers.
- Not tested on other firmware versions.
- Open: the floor level and room boundary still need to be corrected, because their setup screens normally need a controller.

## The short version

1. Factory reset the headset.
2. From a PC with Bluetooth, send the headset's own setup commands. Do this without setting a device key, so the phone app can pair later.
3. Switch automatic updates off, let the headset do its one online check, then switch on developer mode and USB debugging while it is offline.
4. Clear the setup app's saved progress over USB so it skips the controller-pairing screen.
5. Pair and sign in with the Meta Horizon phone app. If pairing stalls, restart the headset's Bluetooth over USB.
6. Turn on hand tracking, then open the headset's menu with the hands gesture to pass the "press the Meta button" screen.

## Tools in `tools/`

Run these with Python 3.10 or newer. Install the libraries first with `pip install -r tools/requirements.txt`. On Linux, the user also needs permission to talk to the headset over USB, for example with this udev rule:

```
SUBSYSTEM=="usb", ATTR{idVendor}=="2833", MODE="0666", GROUP="plugdev"
```

| Script | Purpose |
| --- | --- |
| `quest_info.py` | Reads the headset's bootloader information, including the firmware build date, while the headset shows "USB Update Mode". Changes nothing on the headset. |
| `quest_scan.py` | Lists nearby Quest headsets by their Bluetooth advertisement and shows whether a device key is stored. |
| `pq.py` | The Bluetooth client for the headset's setup protocol. `scan`, `handshake` and `status` are read-only. `cmd <type> [hex payload]` sends one command. |
| `flow.py` | The setup steps from the write-up: `phase1` (early steps, updates off, online check, developer mode, USB debugging), `phase1b` (resume the waiting) and `phase2` (Wi-Fi back on). |

`flow.py` reads the Wi-Fi name and password from the environment variables `QUEST_WIFI_SSID` and `QUEST_WIFI_PASSWORD`.

Do not use `pq.py setkey`. It stores a device key of your own, and from then on the Meta Horizon phone app cannot pair with the headset until it is factory reset again. It exists only because it was tried first.

## Cautions

- The headset's author community warns that leaving USB debugging switched on while the headset is online, without a Meta developer account, can make the headset disable USB debugging permanently. A factory reset does not undo that. Switch USB debugging off when finished, or create a free developer organisation.
- Do not publish your Wi-Fi password or device key.
