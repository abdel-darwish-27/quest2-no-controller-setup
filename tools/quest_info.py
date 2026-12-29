import sys
import time

import usb.core
import usb.util

VID = 0x2833
QUERY = "oem device-info"


def find_bootloader():
    for dev in usb.core.find(idVendor=VID, find_all=True):
        for itf in dev.get_active_configuration():
            eps = [e.bEndpointAddress for e in itf]
            if itf.bInterfaceClass == 0xFF and len(eps) >= 2:
                return dev, itf, eps
    return None, None, None


def query(dev, itf, eps, text, timeout=5.0):
    out = [e for e in eps if not e & 0x80][0]
    inp = [e for e in eps if e & 0x80][0]
    num = itf.bInterfaceNumber
    if dev.is_kernel_driver_active(num):
        dev.detach_kernel_driver(num)
    usb.util.claim_interface(dev, num)
    try:
        lines = []

        def read_until(deadline):
            while time.time() < deadline:
                try:
                    chunk = bytes(dev.read(inp, 4096, 250))
                except usb.core.USBTimeoutError:
                    continue
                if chunk:
                    lines.append(chunk.decode(errors="replace").strip())
                    if lines[-1].startswith(("OKAY", "FAIL")):
                        return True
            return False

        if read_until(time.time() + 2):
            return ["pending reply:"] + lines
        try:
            dev.write(out, text.encode(), int(timeout * 1000))
        except usb.core.USBTimeoutError:
            return ["write timed out"] + lines
        read_until(time.time() + timeout)
        return lines
    finally:
        usb.util.release_interface(dev, num)
        usb.util.dispose_resources(dev)


def main():
    dev, itf, eps = find_bootloader()
    if dev is None:
        seen = [
            f"{d.idVendor:04x}:{d.idProduct:04x}"
            for d in usb.core.find(idVendor=VID, find_all=True)
        ]
        print("bootloader interface not found; quest devices seen:", seen or "none")
        return 1
    print(f"device {dev.idVendor:04x}:{dev.idProduct:04x} endpoints:", [hex(e) for e in eps])
    for line in query(dev, itf, eps, QUERY):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
