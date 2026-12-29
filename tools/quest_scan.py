import asyncio
import sys

from bleak import BleakScanner

SERVICE = "0000feb8-0000-1000-8000-00805f9b34fb"


def decode(data: bytes):
    if len(data) < 2:
        return "too short"
    model = {0x10: "Quest 1", 0x20: "Quest 2", 0x21: "Quest Pro", 0x22: "Quest 3", 0x23: "Quest 3S"}
    flags = data[1]
    return f"model=0x{data[0]:02x}({model.get(data[0], '?')}) flags=0x{flags:02x} claimed={bool(flags & 1)} safemode={bool(flags & 2)} managed={bool(flags & 4)} rest={data[2:].hex()}"


async def main():
    seen = {}

    def cb(d, ad):
        sd = ad.service_data.get(SERVICE)
        if sd is not None:
            seen[d.address] = (d, ad, sd)

    scanner = BleakScanner(cb, service_uuids=[SERVICE])
    await scanner.start()
    await asyncio.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 10)
    await scanner.stop()
    if not seen:
        print("no headset advertisement seen")
        return 1
    for address, (d, ad, sd) in seen.items():
        print(f"{address} name={d.name!r}")
        print("  service data:", decode(sd))
        mfg = {k: v.hex() for k, v in (ad.manufacturer_data or {}).items()}
        if mfg:
            print("  manufacturer:", mfg)
    return 0


sys.exit(asyncio.run(main()))
