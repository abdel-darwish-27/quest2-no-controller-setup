# Meta Quest 2 without controllers: completing setup on firmware v60 without updating

Final status: completed on one headset (Meta Quest 2, Horizon OS v60, no controllers). Hand tracking is on and a room-scale boundary was drawn by hand. Results may differ on other firmware versions.

## Summary

A Quest 2 stuck on the "pair your controllers" screen during setup can be completed without controllers and without updating the firmware. The method uses a Linux PC with Bluetooth to send the headset's own setup commands, then USB debugging for the remaining steps. Hand tracking replaces the controllers at the end, for the last setup screen and for the boundary.

## The headset

- Meta Quest 2 bought second-hand with no controllers and factory reset.
- Firmware: Horizon OS v60, build `50686620069900150` (Android 12). The bootloader reports a build date of 2024-01-07.
- On v60 the setup screen has no "skip controllers" option. Newer firmware has one built in.

## Jailbreak status for this headset

- The only public Quest 2 bootloader unlock works on firmware v59 or older (tool: `quest-bootloader-unlocker`, web version at `https://quest1-unlock.skystate.ch/`).
- From v60 on, the headset permanently refuses older firmware, so the unlock is impossible on this headset whether or not it is updated.
- The firmware can be identified without changing anything: hold Volume Down + Power to reach "USB Update Mode", then send the `oem device-info` command over USB. The reply includes the bootloader build date.

## What is needed

- A PC with Bluetooth Low Energy and a USB port. This was done on Ubuntu 24.04.
- Python with `bleak` and `pynacl`, and Android `adb`.
- A phone with the Meta Horizon app, signed in to a Meta account.
- No Android phone is needed for the headset commands; the PC does that job.

## How the headset's Bluetooth setup protocol works

Worked out from the Android app "Private Quest" (v1.3) and from the headset's own pairing service (`com.oculus.companion.server`), copied off the headset with `adb pull` and decompiled.

- The headset advertises a Bluetooth Low Energy service `0000feb8-0000-1000-8000-00805f9b34fb`. Its advertisement carries two bytes: model (`0x20` = Quest 2) and flags (bit 0 = a device key is stored, bit 1 = safe mode, bit 2 = managed).
- One characteristic is used for everything: `7a442881-509c-47fa-ac02-b06a37d9eb76`. Messages are written to it in fragments (2 header bytes, then up to 18 bytes; the top bit of the first byte marks the last fragment). Answers are read back from the same characteristic.
- Messages are Protocol Buffers inside a small envelope: field 1 = 1, field 2 = message type, field 3 = a sequence number starting at 0, field 4 = the payload, field 5 = the headset's Bluetooth address. Each answer carries the matching sequence number and a status (0 = accepted).
- The first message (type 1, "hello") is a key exchange in the clear: the client sends its X25519 public key, 16 random bytes and a 32-byte certificate hash (zeros the first time). The headset answers with its public key. The session key is NaCl `crypto_box_beforenm(headset key, client key)`.
- Every later message is encrypted with XSalsa20-Poly1305 (NaCl secretbox, nonce first).
- While the headset has no device key, it accepts setup commands after the key exchange without any further sign-in. Only account commands need a key.

Commands used, by message number:

| Number | Meaning | Result on v60 |
| --- | --- | --- |
| 9002 | Set the clock | Works |
| 9101 | Skip the safety warning | Works |
| 14001 | Skip downloading the default apps | Accepted |
| 9201 | Mark setup complete | Moves the setup state forward |
| 6007 | Automatic updates off | Works. Stored as system property `persist.ovr.ota.enabled=false` |
| 1005 / 1002 / 1006 | Wi-Fi on / connect / off | Works |
| 6001 | Developer mode on | Refused with "do NUX OTA first" until the headset has done its first online check |
| 6005 | USB debugging on | Same rule as developer mode |
| 8001 | Headset status | Used to watch progress |
| 14002 | Skip setup ("retail" variant) | Refused: "only available for retail users" |
| 6020 | Restart | "Not implemented" |

## Step-by-step procedure

### 1. Factory reset the headset

Hold Power until it shuts off, hold Volume Down + Power, choose Factory Reset, and confirm. Leave it at its first setup screen with the USB cable plugged in.

### 2. Send the setup commands over Bluetooth, without setting a device key

Do not set a device key. Once any key is stored the headset is "claimed" and refuses the phone app's key, so the phone can never pair. No command removes a key; only a factory reset does.

Send, each on a fresh connection: set clock (9002), skip safety warning (9101), skip app download (14001), mark setup complete (9201), automatic updates off (6007), Wi-Fi on (1005), Wi-Fi connect (1002).

Use a fresh connection for each command. Several commands on one connection can be refused with "message not expected".

### 3. Let the headset do its first online check

- The headset refuses developer mode and USB debugging until it has done its first online check, which normally installs the newest firmware.
- With automatic updates switched off first, the headset did the check and reported no update available and none ready. The firmware stayed on v60.
- The setup state moved through "waiting for high-priority apps" (9) to "notify endpoint" (7) in a few minutes. The screen may show "downloading update" during this; nothing was downloaded.
- Then send again: mark setup complete (9201), skip safety warning (9101), skip app download (14001).

### 4. Switch on developer mode and USB debugging while offline

- Developer mode on (6001), Wi-Fi off (1006), USB debugging on (6005).
- Put on the headset and accept the "allow USB debugging" prompt, aiming with your head and pressing Volume Up.

USB debugging does not survive a restart of the headset. Do not restart the headset after this point. If it does restart, send 6005 again over Bluetooth.

### 5. Skip the controller-pairing screen

- Over USB: `adb shell pm clear com.oculus.firsttimenux` then `adb shell am force-stop com.oculus.firsttimenux`.
- Take the headset off for about ten seconds and put it back on. The headset's shell restarts the setup app, which now starts from the headset's current state and goes to the Wi-Fi or sign-in step.
- Send Wi-Fi on (1005) and Wi-Fi connect (1002) over Bluetooth again.

### 6. Pair the phone and sign in

- Start pairing in the Meta Horizon app and enter the code shown in the headset.
- On v60 the first attempt stalls: the headset stores the phone's key but keeps refusing the phone's next requests.
- Fix it over USB: `adb shell svc bluetooth disable`, wait a few seconds, `adb shell svc bluetooth enable`. The phone reconnects, signs in with its key, and the account is added to the headset.

### 7. Pass the "press the Meta button" screen

This screen waits for a real controller button. Simulated key presses and opening the menu by other means do not count. Hand tracking does.

- Over USB: `adb shell am force-stop com.oculus.firsttimenux`, then `adb shell am start -a android.settings.SETTINGS`. Settings opens over the empty environment.
- In the headset, turn on Hand Tracking under Settings → Hands and Controllers, clicking by aiming with your head and pressing Volume Up. The headset then starts hand tracking; the menu closing is normal.
- Take the headset off for about ten seconds and put it back on. The setup screen returns.
- Open the menu with your hands: hold up your left hand, look at your palm, and tap the palm with your right index finger. The setup continues.

### 8. Draw the boundary and set the floor

- The headset starts with an automatic boundary that was never drawn, so the floor height is wrong.
- The first boundary screen reached from Settings asks for controllers. The screen that supports hands is Settings → Physical Space.
- Choose **Set floor level** and follow the on-screen instructions. Then choose **Create new boundary** and draw it by hand. On the tested headset this produced a room-scale boundary. Keep hand tracking on and your hands visible.

## Things that did not work

- Setting a device key of our own: it blocked the phone app permanently until a factory reset.
- Erasing the pairing service's data over USB (`pm clear com.oculus.companion.server`): refused, the package is protected.
- Simulated presses of the Meta button's key codes, the menu key, the home key and others.
- Opening and closing the main menu with the menu key (`input keyevent KEYCODE_MENU` does open it).
- Sending the headset's own "menu opened" broadcast.
- Running the community key-extraction tool (`DeviceSecretExtractor.exe`) through Wine: it could not establish its secure connection to Meta.

## Cautions

- The author of Private Quest warns that having USB debugging switched on while the headset is online, without a Meta developer account, can make the headset disable USB debugging permanently. A factory reset does not undo that. Switch USB debugging off when finished, or create a free developer organisation.
- Do not publish your Wi-Fi password or device key.
- Stay off the headset's Bluetooth while the phone app is pairing.

## Boundary and floor

- After setup the headset had an automatic "stationary" boundary that was never drawn. Its position was captured wherever the headset happened to be at the time, which made the floor height wrong. Read with `adb shell dumpsys activity service com.oculus.vrguardianservice`, it showed `type = stationary` and `isPainted = false`.
- The first boundary screen reached from Settings asks for controllers. Settings → Physical Space supports hands, with **Set floor level** and **Create new boundary**, and the boundary was drawn by hand from there.
- Afterwards the headset reported a boundary of type `roomscale` with `isPainted = true`.
- Findings from reading the headset's boundary app (`com.oculus.guardian`, copied off with `adb pull`):
  - The boundary setup screens have a hands version. The "draw boundary" screen shows a hands instruction video instead of the controller one when hands are the active input, so hand tracking has to be on and your hands visible before the screen is opened.
  - The "draw boundary" screen has two buttons: one starts the drawing, the other creates a stationary boundary where you are. With hand tracking, either should be usable by pinching.
  - There are separate screens for confirming the floor level, creating a "desk" boundary, and adjusting its height by hand.
  - Sending text commands straight to the boundary service is not possible over USB. It only accepts them from Meta's own system apps.
- Sending the boundary command over USB does reach the headset's boundary setup flow, though this was only tried while the headset was asleep:
  `adb shell am broadcast --receiver-foreground -n com.oculus.vrshell/.ShellControlBroadcastReceiver -a com.oculus.vrshell.intent.action.GUARDIAN`
- Do not send the boundary service's `com.oculus.vrguardianservice.DUMP_TABLE` broadcast. It only prints an internal table, not the settings.
