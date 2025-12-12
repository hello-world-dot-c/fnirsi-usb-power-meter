#!/usr/bin/env python3
"""
FNB48 live logger (1 Hz) for Windows/Linux
Uses libusb-package to avoid "NoBackendError" on Windows.

Prints voltage (V), current (A) and power (W) once per second
from an FNIRSI FNB48 connected via the "PC connection" micro-USB port.
"""

import time
import sys

import usb.core
import usb.util

# IMPORTANT: explicit backend for Windows
import libusb_package

FNIRSI_VID = 0x2E3C  # FNIRSI vendor ID (common for FNB meters)


def find_fnb48(backend):
    devs = usb.core.find(find_all=True, idVendor=FNIRSI_VID, backend=backend)
    devs = list(devs)
    if not devs:
        return None

    # Prefer HID-class interface if present
    for d in devs:
        try:
            cfg = d.get_active_configuration()
            intf = cfg[(0, 0)]
            if intf.bInterfaceClass == 0x03:  # HID
                return d
        except Exception:
            continue

    return devs[0]


def claim_interface(dev):
    try:
        dev.set_configuration()
    except usb.core.USBError:
        pass

    cfg = dev.get_active_configuration()
    intf = cfg[(0, 0)]

    # On Windows this is usually false, but harmless to check.
    if dev.is_kernel_driver_active(intf.bInterfaceNumber):
        dev.detach_kernel_driver(intf.bInterfaceNumber)

    usb.util.claim_interface(dev, intf.bInterfaceNumber)

    ep_in = None
    for ep in intf.endpoints():
        if usb.util.endpoint_direction(ep.bEndpointAddress) == usb.util.ENDPOINT_IN:
            ep_in = ep
            break

    if ep_in is None:
        raise RuntimeError("No IN endpoint found on FNB48 interface")

    return intf, ep_in


def parse_report(data: bytes):
    """
    Common reverse-engineered HID layout:
      voltage mV  : bytes 4..5  (uint16 little)
      current mA  : bytes 6..7  (uint16 little)
      power mW    : bytes 8..11 (uint32 little) or compute V*I
    """
    if len(data) < 12:
        raise ValueError("Report too short")

    v_mv = int.from_bytes(data[4:6], "little")
    i_ma = int.from_bytes(data[6:8], "little")
    p_mw = int.from_bytes(data[8:12], "little")

    voltage = v_mv / 1000.0
    current = i_ma / 1000.0

    if p_mw == 0 and v_mv > 0 and i_ma > 0:
        power = voltage * current
    else:
        power = p_mw / 1000.0

    return voltage, current, power


def main():
    backend = libusb_package.get_libusb1_backend()  # <- key line

    dev = find_fnb48(backend)
    if dev is None:
        print("No FNIRSI device found. Is the FNB48 PC port connected?")
        sys.exit(1)

    try:
        intf, ep_in = claim_interface(dev)
    except Exception as e:
        print(f"Failed to claim interface: {e}")
        print("If you used Zadig, make sure the FNB48 interface uses WinUSB/libusbK.")
        sys.exit(1)

    print("Logging FNB48… Ctrl+C to stop.")
    last_print = 0.0

    try:
        while True:
            try:
                data = dev.read(
                    ep_in.bEndpointAddress,
                    ep_in.wMaxPacketSize,
                    timeout=1000
                )
                data = bytes(data)
            except usb.core.USBError as e:
                # ignore timeouts
                if getattr(e, "errno", None) is None:
                    continue
                raise

            now = time.time()
            if now - last_print >= 1.0:
                try:
                    v, i, p = parse_report(data)
                    print(f"{v:6.3f} V  {i:6.3f} A  {p:7.3f} W")
                except Exception:
                    print("Parse error. Raw report head:", data[:16].hex())
                last_print = now

    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        try:
            usb.util.release_interface(dev, intf.bInterfaceNumber)
        except Exception:
            pass
        usb.util.dispose_resources(dev)


if __name__ == "__main__":
    main()
