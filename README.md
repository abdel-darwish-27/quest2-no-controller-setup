<p align="center">
  <img src="docs/images/overview.svg" alt="Diagram: a phone, a Meta Quest 2 and a computer. The computer sends setup commands over Bluetooth and fixes pairing over USB. The phone pairs and signs in. No firmware update is used." width="100%">
</p>

<h1 align="center">Meta Quest 2 without controllers</h1>

<p align="center">
  <a href="#what-this-is">What this is</a> ·
  <a href="#what-you-need">What you need</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#step-by-step">Step by step</a> ·
  <a href="#troubleshooting">Troubleshooting</a> ·
  <a href="#before-you-start">Before you start</a>
</p>

---

## What this is

A Meta Quest 2 with no controllers normally cannot be set up. Its setup screen stops at "pair your controllers", and the usual way past that is to install new firmware, which this headset cannot undo.

This guide shows another way. A controller-less Quest 2 was taken from a factory reset to a fully working headset, with hand tracking and a drawn room-scale boundary, while keeping its original firmware.

| | |
| --- | --- |
| Headset tested | Meta Quest 2, no controllers |
| Firmware kept unchanged | Horizon OS v60, build `50686620069900150` |
| Firmware update | Not used |
| Bootloader unlock (jailbreak) | Not used, and not possible on this firmware |
| End result | Signed in, hand tracking on, room-scale boundary drawn |

It was tested on one headset. Other firmware versions may behave differently.

## What you need

- A **Meta Quest 2** that has been factory reset, with no controllers.
- A **computer** with Bluetooth and a USB port. This was done on Linux. The headset needs permission to use USB on Linux; see [Tools](tools/README.md).
- A **USB-C cable** that carries data, to connect the headset to the computer.
- A **phone** with the Meta Horizon app, signed in to your Meta account.
- About **45 minutes**, most of it waiting for the headset.

You do not need a Meta developer account, a jailbroken headset or an Android phone for the commands. The computer sends those.

## How it works

The headset has its own setup protocol, which the phone app normally uses over Bluetooth. The commands in it can also be sent from a computer.

<details>
<summary><strong>More about the protocol</strong></summary>

<img src="docs/images/protocol.svg" alt="Diagram of the headset's Bluetooth setup protocol: a key exchange in the clear, then encrypted setup commands, one per fresh connection. With no device key stored, the headset accepts the commands straight after the key exchange." width="100%">

</details>

The method gets past three screens that expect controllers:

| Screen or refusal | Why it blocks a controller-less headset | How this guide gets past it |
| --- | --- | --- |
| "Pair your controllers" | The setup app offers no way forward on firmware v60. | The setup app's saved progress is cleared over USB, so it starts again from the headset's current state and skips ahead. |
| "Do NUX OTA first" | Developer mode and USB debugging stay locked until the headset has checked in online once. That check normally installs new firmware. | Automatic updates are switched off first, so the check finds nothing to install. |
| "Press the Meta button" | This screen waits for a real controller button. | Hand tracking is switched on, and the menu is opened with a hands gesture. |

## Step by step

<img src="docs/images/steps.svg" alt="Diagram of the eight steps, with the three blocking screens and how each is passed." width="100%">

The exact commands for each step are in [Tools](tools/README.md). The technical background is in the [technical notes](docs/technical-notes.md).

### 1. Factory reset the headset

Hold the Power button until the headset shuts off. Then hold **Volume Down + Power** until "USB Update Mode" appears. Choose **Factory Reset** and confirm.

Leave the headset at its first setup screen with the USB cable plugged in.

### 2. Send the setup commands over Bluetooth

From the computer, send the headset's own setup commands. They mark the early setup steps as done and connect the headset to Wi-Fi.

**Do not set a device key of your own.** Once any key is stored, the headset refuses the phone app's key, so the phone can never pair. Only a factory reset undoes that. The commands work without a key.

### 3. Let the headset do its one online check

With automatic updates switched off, the headset checks in online. The screen may show "downloading update" while it does. On the tested headset it reported nothing to install, and the firmware stayed on v60.

### 4. Switch on developer mode and USB debugging

Do this while the headset is offline. Then put the headset on and accept its "allow USB debugging" prompt. Aim with your head and press **Volume Up** to click.

### 5. Clear the setup app's saved progress

Over USB, clear the setup app's saved progress. Take the headset off for about ten seconds, then put it back on. The setup screen returns at the Wi-Fi or sign-in step instead of the controller-pairing step.

### 6. Pair the phone and sign in

Start pairing in the Meta Horizon app and enter the code shown in the headset.

If pairing stalls, restart the headset's Bluetooth over USB. The phone then reconnects, signs in and the account is added to the headset.

### 7. Open the menu with the hands gesture

The "press the Meta button" screen needs a real button, so hand tracking is used instead.

1. Over USB, open the headset's Settings and turn on **Hand Tracking**. Aim with your head and press **Volume Up** to click.
2. Take the headset off for about ten seconds, then put it back on. The setup screen returns.
3. Open the menu with your hands: hold up your left hand, look at your palm, and tap the palm with your right index finger.

The setup then finishes.

### 8. Draw the boundary and set the floor

The headset starts with an automatic boundary that was never drawn, so its floor height is wrong.

The first boundary screen you reach asks for controllers, but another screen in Settings supports hands:

1. Open **Settings → Physical Space**. Put the headset on and keep your hands where it can see them.
2. Choose **Set floor level** and follow the on-screen instructions.
3. Choose **Create new boundary** and draw it by hand.

## What does not work

These were tried and failed on the tested headset:

- **Setting a device key of your own.** It blocks the phone app until the headset is factory reset.
- **Sending commands straight to the boundary service over USB.** The headset only accepts those from its own system apps.
- **Simulated presses of the Meta button.** Key presses sent over USB, and opening the menu by other means, do not count.
- **Restarting the headset part-way through.** USB debugging does not survive a restart.
- **Erasing the headset's pairing data over USB.** The headset protects it.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| The headset answers "message not expected" | Send each command on a fresh Bluetooth connection. |
| Developer mode is refused with "do NUX OTA first" | Finish step 3 first. The headset must have checked in online once. |
| USB debugging is off after a restart | Send the USB debugging command again over Bluetooth. |
| The phone keeps pairing without finishing | Restart the headset's Bluetooth over USB. |
| Settings will not open over the setup screen | Close the setup app over USB first, then open Settings. |
| Nothing shows on the headset | The headset shows nothing while it is not being worn. Put it on and try again. |
| The screen is black in a screenshot | The headset draws only to its lenses. Screenshots over USB come out black. |

## Before you start

- **USB debugging.** The author of the Private Quest app warns that leaving USB debugging switched on while the headset is online, without a Meta developer account, can make the headset disable USB debugging permanently. A factory reset does not undo that. Switch USB debugging off when you have finished, or create a free developer organisation.
- **Wi-Fi details.** The tools read your Wi-Fi name and password from environment variables. Do not put them in anything you share.
- **Other headsets.** This was tested on one headset on firmware v60. Newer firmware has a built-in way to skip controller pairing, so this method is not needed there.
- **Support.** This is unofficial. It is not provided or endorsed by Meta.

## Credits

- **Private Quest** by Cheburator2k, an alternative phone app for Quest headsets. Its code showed how the headset's Bluetooth setup protocol works. It was the starting point for the tools here.
- **"Quest 1, 2, Pro, 3, 3S: No Controller Setup, Full Guide"** by NinjaKiwiXD on Reddit, which brought several of these pieces together.
- **quest-bootloader-unlocker** by darknight1050, which documents which firmware versions can be unlocked.

Meta Quest is a trademark of Meta Platforms, Inc. This project is not affiliated with Meta.

## Licence

Released under the [MIT Licence](LICENSE).
