# FNIRSI USB Power Meter (HID, Cross-Platform)

This repository provides a **pure-Python, cross-platform interface** for reading live voltage, current, and power data from several FNIRSI USB power meters via their **PC USB port**.

The implementation is based on **USB HID**, not vendor software, and works on:

- **Windows**
- **Linux**
- **WSL2** (with correct udev rules)
- (macOS should work in principle, but is currently untested)

The primary goal is **automation-friendly power monitoring** that can be embedded into test rigs, CI systems, or long-running measurement setups using Python.

---

## Supported Devices

Currently supported (tested or partially tested):

- **FNIRSI FNB48**
- **FNIRSI FNB48S**
- **FNIRSI FNB58**
- **FNIRSI FNAC-28**
- **FNIRSI C1**

---

## Credit Where It’s Due

### 🔥 This project would not exist without:

👉 **https://github.com/baryluk/fnirsi-usb-power-data-logger**

That project was the **key reference** for:

- Understanding the FNIRSI USB protocol structure
- Identifying the meaning of the `AA 82 / AA 83 → AA 04` message flow
- Reverse-engineering the fixed-point voltage/current encoding
- Confirming sample layout and scaling factors

Without that groundwork, this repository would not have been possible.

---

## Key Difference to baryluk’s Project

| Aspect          | baryluk/fnirsi-usb-power-data-logger | This Project           |
| --------------- | ------------------------------------ | ---------------------- |
| Platform        | Linux only                           | **Cross-platform**     |
| USB access      | usbmon / libusb / kernel tracing     | **USB HID (hidapi)**   |
| Intended use    | Offline logging, reverse engineering | Automation & test rigs |
| Dependencies    | Linux-specific tooling               | Python + hidapi        |
| Windows support | ❌                                    | ✅                      |

### Why HID?

FNIRSI meters expose a **standard HID interface** on their PC port.

Using HID means:

- No kernel tracing
- No USB sniffing
- No platform-specific hacks
- No vendor software
- Works on Windows out of the box

This makes the solution **portable, robust, and easy to integrate** into automated environments.

---

## Repository Contents

- `fnirsiusb.py`  
  Core Python module providing a clean API to enumerate devices, connect, and poll samples.

- `test_print_fnirsiusb.py`  
  Example script that lists connected meters and prints live measurements.

- `test_linux_setup.sh`  
  Linux / WSL2 helper script that:
  
  - Creates & activates a local venv
  - Installs dependencies
  - Explains required udev rules (without touching your system)

- `test_windows_setup.cmd`  
  Windows CMD helper script that:
  
  - Creates & activates a local venv
  - Installs dependencies
  - Verifies Python/HID setup

---

## Installation (Quick Start)

### Windows

```cmd
call test_windows_setup.cmd
python test_print_fnirsiusb.py
```

Ensure the device uses the **default HID driver** (undo any Zadig WinUSB/libusbK installs).

---

### Linux / WSL2

```bash
source test_linux_setup.sh
python test_print_fnirsiusb.py
```

You **must** set udev rules for **both**:

- `/dev/hidrawX`
- `/dev/bus/usb/BBB/DDD`

Example:

```udev
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="2e3c", MODE="0666"
SUBSYSTEM=="usb", ATTR{idVendor}=="2e3c", MODE="0666"
```

---

## Python API (Minimal)

```python
from fnirsiusb import FNIRSIUSBMeter

meter = FNIRSIUSBMeter()

if meter.connect():
    sample = meter.poll_sample()
    print(sample["voltage_v"], sample["current_a"], sample["power_w"])
```

---

## Design Goals

- Cross-platform
- No vendor software
- No reverse-engineering at runtime
- Simple polling model
- Easy automation & scripting
- No GUI (by design)

---

## License

This project is provided as-is.

Please respect the original work and research done by others, especially:
https://github.com/baryluk/fnirsi-usb-power-data-logger

---

## Final Notes

If you own additional FNIRSI devices or discover protocol differences, contributions are welcome.
