import asyncio
import os
import secrets
import sys
import time

import pq

SSID = os.environ.get("QUEST_WIFI_SSID", "").encode()
PASSWORD = os.environ.get("QUEST_WIFI_PASSWORD", "").encode()


def wifi_payload():
    if not SSID or not PASSWORD:
        raise SystemExit("set QUEST_WIFI_SSID and QUEST_WIFI_PASSWORD before connecting Wi-Fi")
    return pq.f_bytes(1, SSID) + pq.f_bytes(2, PASSWORD) + pq.f_varint(3, 3) + pq.f_bytes(5, b"")


def nux_summary(data):
    f = pq.fields(data)
    return {k: f.get(k, 0) for k in (13, 14, 31, 32, 61, 62, 71, 72, 73)}


async def one(mtype, payload=b""):
    await asyncio.sleep(4)
    link = await pq.open_link()
    try:
        if link.challenge is not None:
            await pq.authenticate(link)
        return await link.request(mtype, payload)
    finally:
        await link.client.disconnect()


async def step(label, mtype, payload=b""):
    status, data = await one(mtype, payload)
    text = ""
    if status == 1:
        try:
            f = pq.fields(data)
            text = " " + f.get(3, b"").decode(errors="replace")[:90]
        except Exception:
            text = " " + data[:80].hex()
    print(f"{label}: status {status}{text}")
    return status


async def phase1():
    link = await pq.open_link()
    try:
        asks = link.challenge is not None
        print(f"connected to {link.address}; headset asks for key: {asks}")
    finally:
        await link.client.disconnect()
    if asks:
        await pq.authenticate((await pq.open_link()))
    print("no key will be set, so the headset stays free for the phone app")
    await step("set clock", pq.T_SET_TIME, pq.f_varint(1, int(time.time() * 1000)))
    await step("skip safety warning", pq.T_SAFETY, b"\x08\x01")
    await step("skip app download", pq.T_SKIP_APPS)
    await step("mark setup complete (first pass)", pq.T_NUX_DONE)
    await step("automatic updates off", 6007, b"\x08\x00")
    await step("Wi-Fi on", 1005)
    await step("connect Wi-Fi", 1002, wifi_payload())
    nux = None
    for i in range(45):
        await asyncio.sleep(10)
        status, data = await one(pq.T_STATUS)
        s = nux_summary(data)
        nux = s[73]
        print(f"[{i}] nux={nux} wifi_connected={s[13]} oculus_reachable={s[14]} ota_available={s[31]} ota_ready={s[32]}")
        if nux in (4, 7, 8):
            break
    if nux not in (4, 7, 8):
        print("first online check did not finish; stopping before touching developer mode")
        return 2
    await step("mark setup complete (second pass)", pq.T_NUX_DONE)
    await step("skip safety warning (again)", pq.T_SAFETY, b"\x08\x01")
    await step("skip app download (again)", pq.T_SKIP_APPS)
    await step("developer mode on", pq.T_DEV_MODE, b"\x08\x01")
    status, data = await one(6002)
    print("developer mode reads:", data.hex())
    await step("Wi-Fi off", 1006)
    await step("USB debugging on", pq.T_ADB, b"\x08\x01")
    status, data = await one(pq.T_STATUS)
    print("final:", nux_summary(data))
    return 0


async def phase2_wifi():
    await step("Wi-Fi on", 1005)
    await step("connect Wi-Fi", 1002, wifi_payload())
    await asyncio.sleep(8)
    status, data = await one(1003)
    print("Wi-Fi status:", data.hex()[:80])
    status, data = await one(pq.T_STATUS)
    print("state:", nux_summary(data))
    return 0


async def phase1b():
    nux = None
    for i in range(45):
        status, data = await one(pq.T_STATUS)
        s = nux_summary(data)
        nux = s[73]
        print(f"[{i}] nux={nux} wifi_connected={s[13]} oculus_reachable={s[14]} ota_available={s[31]} ota_ready={s[32]}")
        if nux in (7, 8):
            break
        await asyncio.sleep(10)
    if nux not in (7, 8):
        print("online check did not finish; stopping before touching developer mode")
        return 2
    await step("mark setup complete (second pass)", pq.T_NUX_DONE)
    await step("skip safety warning (again)", pq.T_SAFETY, b"\x08\x01")
    await step("skip app download (again)", pq.T_SKIP_APPS)
    await step("developer mode on", pq.T_DEV_MODE, b"\x08\x01")
    status, data = await one(6002)
    print("developer mode reads:", data.hex())
    await step("Wi-Fi off", 1006)
    await step("USB debugging on", pq.T_ADB, b"\x08\x01")
    status, data = await one(pq.T_STATUS)
    print("final:", nux_summary(data))
    return 0


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "phase1"
    sys.exit(asyncio.run(phase1() if what == "phase1" else phase2_wifi() if what == "phase2" else phase1b()))
