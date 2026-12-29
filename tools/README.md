# Tools

Python scripts that talk to a Meta Quest headset from a computer. They implement the headset's Bluetooth setup protocol and the USB commands used in the [main guide](../README.md#step-by-step).

## Install

Python 3.10 or newer is required.

```
pip install -r tools/requirements.txt
```

Android's `adb` tool is needed for the USB steps. On Ubuntu it comes from the package `android-sdk-platform-tools`.

On Linux, the user also needs permission to talk to the headset over USB. Save this line as `/etc/udev/rules.d/51-quest.rules`, then replug the headset:

```
SUBSYSTEM=="usb", ATTR{idVendor}=="2833", MODE="0666", GROUP="plugdev"
```

## Wi-Fi details

The script that connects the headset to Wi-Fi reads two environment variables. It does not store them.

```
export QUEST_WIFI_SSID="your network name"
export QUEST_WIFI_PASSWORD="your password"
```

## Scripts

| Script | Purpose |
| --- | --- |
| `quest_info.py` | Reads the headset's bootloader information while the headset shows "USB Update Mode". Changes nothing on the headset. |
| `quest_scan.py` | Lists nearby Quest headsets from their Bluetooth advertisement, and shows whether each one has a device key stored. |
| `pq.py` | The Bluetooth client. `scan`, `handshake` and `status` only read information. `cmd` sends one command. |
| `flow.py` | The setup steps from the guide, grouped into three stages. |

## Commands for each step

Run these from the `tools` folder.

### Step 2: send the setup commands over Bluetooth

```
python flow.py phase1
```

This sends the early setup commands, switches automatic updates off and connects the headset to Wi-Fi. It then waits for the headset's online check (step 3). When that finishes, it switches on developer mode, takes the headset offline and switches on USB debugging (step 4).

If the wait is interrupted, this continues from where it stopped:

```
python flow.py phase1b
```

To send one command by hand:

```
python pq.py cmd <type> [payload as hex]
```

| Command | Type | Payload |
| --- | --- | --- |
| Set the clock | `9002` | see below |
| Skip the safety warning | `9101` | `0801` |
| Skip the app download | `14001` | none |
| Mark setup complete | `9201` | none |
| Automatic updates off | `6007` | `0800` |
| Wi-Fi on | `1005` | none |
| Wi-Fi off | `1006` | none |
| Developer mode on | `6001` | `0801` |
| USB debugging on | `6005` | `0801` |

The payload is a Protocol Buffers message. `08 01` means field 1 with the value true, and `08 00` means field 1 with the value false. The clock command takes field 1 as the time in milliseconds, encoded as a variable-length integer.

### Step 5: clear the setup app's saved progress

```
adb shell pm clear com.oculus.firsttimenux
adb shell am force-stop com.oculus.firsttimenux
```

Then take the headset off for about ten seconds and put it back on.

### Step 6: pairing

Put the headset back on Wi-Fi from the computer:

```
python flow.py phase2
```

If the phone keeps pairing without finishing:

```
adb shell svc bluetooth disable
adb shell svc bluetooth enable
```

### Step 7: turn on hand tracking

```
adb shell am force-stop com.oculus.firsttimenux
adb shell am start -a android.settings.SETTINGS
```

Turn on Hand Tracking in the headset, then take it off for about ten seconds and put it back on.

## Do not set a device key

`pq.py` has a `setkey` command. **Do not use it.** It stores a device key of your own on the headset. From then on the Meta Horizon phone app cannot pair with the headset, and nothing short of a factory reset removes the key. The command is only there because it was tried first.

## Other useful commands

Keep the headset awake while it is plugged in:

```
adb shell svc power stayon true
```

Read the headset's current boundary:

```
adb shell dumpsys activity service com.oculus.vrguardianservice
```

A boundary that was never drawn shows `isPainted = false`.
