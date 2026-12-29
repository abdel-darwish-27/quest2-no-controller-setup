import asyncio
import hashlib
import hmac
import os
import secrets
import sys
import time

from bleak import BleakClient, BleakScanner
from nacl import bindings as nb
from nacl.secret import SecretBox

SERVICE = "0000feb8-0000-1000-8000-00805f9b34fb"
CHAR = "7a442881-509c-47fa-ac02-b06a37d9eb76"
HOMEDIR = os.path.expanduser("~")
KEYFILE = os.path.join(HOMEDIR, "quest2_device_key.txt")
CERTFILE = os.path.join(HOMEDIR, "quest2_device_cert_hash.txt")

T_HANDSHAKE = 1
T_AUTH = 2
T_SETKEY = 2003
T_DEV_MODE = 6001
T_ADB = 6005
T_STATUS = 8001
T_SET_TIME = 9002
T_SAFETY = 9101
T_NUX_DONE = 9201
T_SKIP_APPS = 14001


def varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def tag(num, wt):
    return varint((num << 3) | wt)


def f_varint(num, val):
    return tag(num, 0) + varint(val)


def f_bytes(num, data):
    return tag(num, 2) + varint(len(data)) + data


def read_varint(buf, pos):
    shift = 0
    val = 0
    while True:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not b & 0x80:
            return val, pos
        shift += 7


def parse(buf):
    out = []
    pos = 0
    while pos < len(buf):
        key, pos = read_varint(buf, pos)
        num, wt = key >> 3, key & 7
        if wt == 0:
            val, pos = read_varint(buf, pos)
        elif wt == 2:
            length, pos = read_varint(buf, pos)
            val = buf[pos:pos + length]
            pos += length
        elif wt == 1:
            val = buf[pos:pos + 8]
            pos += 8
        elif wt == 5:
            val = buf[pos:pos + 4]
            pos += 4
        else:
            raise ValueError(f"wire type {wt}")
        out.append((num, wt, val))
    return out


def fields(buf):
    return {num: val for num, wt, val in parse(buf)}


def load_key():
    if os.path.exists(KEYFILE):
        with open(KEYFILE) as fh:
            return bytes.fromhex(fh.read().strip())
    return None


def save_key(key):
    with open(KEYFILE, "w") as fh:
        fh.write(key.hex())
    os.chmod(KEYFILE, 0o600)


def load_cert_hash():
    if os.path.exists(CERTFILE):
        with open(CERTFILE) as fh:
            return bytes.fromhex(fh.read().strip())
    return bytes(32)


async def find_headset(timeout=15):
    hit = {}

    def cb(device, ad):
        if SERVICE in ad.service_data:
            hit[0] = device

    async with BleakScanner(cb, service_uuids=[SERVICE]):
        end = time.time() + timeout
        while time.time() < end and 0 not in hit:
            await asyncio.sleep(0.25)
    return hit.get(0)


class Link:
    def __init__(self, client, address):
        self.client = client
        self.address = address
        self.seq = 0
        self.key = None
        self.session = None
        self.challenge = None
        self.pin_required = False
        self.cert = None

    async def send(self, mtype, payload=b""):
        env = f_varint(1, 1) + f_varint(2, mtype) + f_varint(3, self.seq)
        if payload:
            env += f_bytes(4, payload)
        env += f_bytes(5, self.address.encode())
        body = SecretBox(self.session).encrypt(env) if self.session else env
        chunks = [body[i:i + 18] for i in range(0, len(body), 18)] or [b""]
        for i, chunk in enumerate(chunks):
            hi = ((i >> 8) & 0x7F) | (0x80 if i == len(chunks) - 1 else 0)
            await self.client.write_gatt_char(CHAR, bytes([hi, i & 0xFF]) + chunk, response=True)

    async def receive(self, timeout=25):
        buf = bytearray()
        expect = 0
        end = time.time() + timeout
        while time.time() < end:
            value = bytes(await self.client.read_gatt_char(CHAR))
            if value == b"\xff" or (expect == 0 and len(value) == 4 and value[:2] == b"--"):
                await asyncio.sleep(0.03)
                continue
            if len(value) < 3 or (((value[0] & 0x7F) << 8) | value[1]) != expect:
                raise RuntimeError(f"unexpected fragment {value.hex()} (expected {expect})")
            buf += value[2:]
            expect += 1
            if value[0] & 0x80:
                return bytes(buf)
            await asyncio.sleep(0.02)
        raise TimeoutError("no response from headset")

    async def request(self, mtype, payload=b""):
        await self.send(mtype, payload)
        raw = await self.receive()
        plain = SecretBox(self.session).decrypt(raw) if self.session else raw
        resp = fields(plain)
        seq = resp.get(1)
        if seq != self.seq:
            raise RuntimeError(f"sequence mismatch: sent {self.seq}, got {seq}")
        self.seq += 1
        return resp.get(2, 0), resp.get(3, b"")

    async def handshake(self):
        sk = secrets.token_bytes(32)
        pk = nb.crypto_scalarmult_base(sk)
        payload = f_bytes(1, pk) + f_bytes(2, secrets.token_bytes(16)) + f_bytes(3, load_cert_hash())
        status, data = await self.request(T_HANDSHAKE, payload)
        if status != 0:
            raise RuntimeError(f"handshake status {status}")
        j1 = fields(data)
        l1 = fields(j1.get(1, b""))
        self.session = nb.crypto_box_beforenm(l1[1], sk)
        self.challenge = l1.get(2)
        self.pin_required = bool(l1.get(3, 0))
        self.cert = j1.get(3)
        if self.cert:
            with open(CERTFILE, "w") as fh:
                fh.write(hashlib.sha256(self.cert).hexdigest())

    async def connect(self):
        await self.client.connect()
        self.seq = 0
        self.session = None
        await self.handshake()

    def authenticated(self):
        return self.session is not None and self.challenge is None and not self.pin_required


async def open_link():
    device = await find_headset()
    if device is None:
        raise SystemExit("headset not found by Bluetooth")
    client = BleakClient(device)
    link = Link(client, device.address)
    await link.connect()
    return link


async def authenticate(link):
    key = load_key()
    if link.challenge is None:
        return None
    if key is None:
        raise SystemExit("headset asks for a device key but none is saved")
    status, data = await link.request(T_AUTH, f_bytes(1, hmac.new(key, link.challenge, hashlib.sha256).digest()))
    if status != 0:
        raise SystemExit(f"device key rejected (status {status}, {data.hex()})")
    link.challenge = None
    return True


def describe_status(data):
    names = {
        1: "battery", 2: "charger", 3: "fast charger", 4: "charging", 11: "wifi enabled", 12: "wifi configured",
        13: "wifi connected", 14: "oculus reachable", 15: "wifi ip", 16: "wifi name", 31: "ota available",
        32: "ota ready", 33: "ota percent", 41: "pin configured", 42: "pin locked", 51: "logged in (horizon)",
        52: "logged in (meta)", 61: "developer mode", 62: "adb enabled", 63: "system software locked",
        71: "safety warning done", 72: "setup (NUX) completed", 73: "NUX status", 81: "headset state",
        91: "provision type", 92: "serial", 93: "device id",
    }
    nux = {0: "NEW_DEVICE", 1: "APP_NUX_COMPLETE", 2: "SAFEMODE", 3: "DAY0_OTA_READY", 4: "DAY0_NO_OTA",
           5: "WAITING_FOR_REBOOT", 6: "REBOOTING", 7: "NOTIFY_ENDPOINT", 8: "NUX_COMPLETE",
           9: "WAITING_FOR_HIGH_PRI_APPS_DOWNLOAD"}
    for num, wt, val in sorted(parse(data), key=lambda item: item[0]):
        name = names.get(num, f"field {num}")
        if num == 73:
            print(f"  {name}: {val} ({nux.get(val, '?')})")
        elif wt == 0:
            print(f"  {name}: {val}")
        elif num in (15, 16, 92, 93):
            print(f"  {name}: {val.decode(errors='replace')!r}")
        else:
            print(f"  {name}: {val.hex()}")


def show_error(data):
    try:
        f = fields(data)
        print("  error:", f.get(3, b"").decode(errors="replace"), "|", f.get(2, b"").decode(errors="replace"))
    except Exception:
        print("  error payload:", data.hex())


async def cmd_request(link, mtype, payload=b"", label=""):
    status, data = await link.request(mtype, payload)
    print(f"{label or mtype}: status {status}")
    if status == 1:
        show_error(data)
    return status, data


async def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "status"
    if what == "scan":
        device = await find_headset()
        print(device.address if device else "not found")
        return 0
    link = await open_link()
    try:
        print(f"connected to {link.address}")
        print(f"  headset asks for device key: {link.challenge is not None}")
        print(f"  headset asks for PIN: {link.pin_required}")
        if link.pin_required:
            return 2
        if what == "handshake":
            return 0
        await authenticate(link)
        if what == "setkey":
            if link.challenge is not None:
                return 2
            key = load_key() or secrets.token_bytes(32)
            status, data = await link.request(T_SETKEY, f_bytes(1, key))
            print(f"set device key: status {status}")
            if status == 1:
                show_error(data)
            if status == 0:
                save_key(key)
                print(f"  key saved to {KEYFILE}")
            return 0 if status == 0 else 1
        if what == "status":
            status, data = await link.request(T_STATUS)
            print(f"status: {status}")
            if status == 0:
                describe_status(data)
            else:
                show_error(data)
            return 0
        if what == "cmd":
            mtype = int(sys.argv[2])
            payload = bytes.fromhex(sys.argv[3]) if len(sys.argv) > 3 else b""
            status, data = await cmd_request(link, mtype, payload)
            if status == 0 and data:
                print("  payload:", data.hex())
            return 0 if status == 0 else 1
        print("unknown command")
        return 1
    finally:
        await link.client.disconnect()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
