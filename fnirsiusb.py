"""
fnirsiusb.py - Minimal FNIRSI_FNB (FNIRSIUSB/FNB48S/FNB58) and FNIRSI_FNAC28 HID polling module for Windows.

Requires:
    pip install hidapi
Import name:
    import hid

Assumes:
- Device speaks FNIRSI HID protocol via PC micro-USB port.
- Polling OUT reports AA82 and AA83 produce AA04 IN measurement reports.
- Each AA04 report contains 4 samples, 15 bytes each.
- Voltage/current are u32 LE fixed-point with 1e-5 units.

Supported devices:
- FNIRSI_FNB (FNIRSIUSB/FNB48S/FNB58): VID 0x2E3C
- FNIRSI_FNAC28: VID 0x0483, PID 0x003B

Public API:
    meter = FNIRSIUSBMeter()
    meter.connect() -> bool
    meter.disconnect() -> None
    meter.poll_sample(timeout_s=0.2) -> dict | None
    meter.get_device_info() -> dict
    
Device Properties (read-only, available when connected):
    meter.device_type -> str | None      # "FNIRSI_FNB" or "FNIRSI_FNAC28"
    meter.vendor_id -> int | None        # USB vendor ID
    meter.product_id -> int | None       # USB product ID
    meter.manufacturer -> str | None     # Manufacturer name
    meter.product_name -> str | None     # Product name
    meter.serial_number -> str | None    # Serial number
    meter.release_number -> int | None   # Device release number
    meter.device_path -> bytes | None    # Device path
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional, Dict, Any, List

import hid


@dataclass
class FNIRSIUSBSample:
    voltage_v: float
    current_a: float
    power_w: float
    dp_v: float
    dn_v: float
    temp_c: float
    raw_voltage: int
    raw_current: int


class FNIRSIUSBMeter:
    # Device VID/PID combinations
    VID_FNIRSI_FNB = 0x2E3C  # FNIRSI_FNB (FNIRSIUSB/FNB48S/FNB58)
    VID_FNIRSI_FNAC28 = 0x0483  # FNIRSI_FNAC28 (ST VID)
    PID_FNIRSI_FNAC28 = 0x003B  # FNIRSI_FNAC28

    READ_LEN = 64
    REPORT_ID = 0x00

    SAMPLE_SIZE = 15
    NUM_SAMPLES = 4

    def __init__(self):
        self._dev: Optional[hid.device] = None
        self._path: Optional[bytes] = None
        self._device_info: Optional[Dict[str, Any]] = None

        # Proven poll packets from your trace
        payload_aa82 = bytes([0xAA, 0x82] + [0x00] * 61 + [0x96])
        payload_aa83 = bytes([0xAA, 0x83] + [0x00] * 61 + [0x9E])
        self._poll_aa82 = self._mk_out(payload_aa82)
        self._poll_aa83 = self._mk_out(payload_aa83)

    @property
    def is_connected(self) -> bool:
        return self._dev is not None

    @property
    def device_type(self) -> Optional[str]:
        """Return device type string: 'FNIRSI_FNB' or 'FNIRSI_FNAC28'."""
        if self._device_info is None:
            return None
        vid = self._device_info.get("vendor_id", 0)
        pid = self._device_info.get("product_id", 0)
        if vid == self.VID_FNIRSI_FNB:
            return "FNIRSI_FNB"
        elif vid == self.VID_FNIRSI_FNAC28 and pid == self.PID_FNIRSI_FNAC28:
            return "FNIRSI_FNAC28"
        return "Unknown"

    @property
    def vendor_id(self) -> Optional[int]:
        """Return device vendor ID (VID)."""
        return self._device_info.get("vendor_id") if self._device_info else None

    @property
    def product_id(self) -> Optional[int]:
        """Return device product ID (PID)."""
        return self._device_info.get("product_id") if self._device_info else None

    @property
    def manufacturer(self) -> Optional[str]:
        """Return device manufacturer string."""
        return self._device_info.get("manufacturer_string") if self._device_info else None

    @property
    def product_name(self) -> Optional[str]:
        """Return device product name string."""
        return self._device_info.get("product_string") if self._device_info else None

    @property
    def serial_number(self) -> Optional[str]:
        """Return device serial number string."""
        return self._device_info.get("serial_number") if self._device_info else None

    @property
    def release_number(self) -> Optional[int]:
        """Return device release number (bcdDevice)."""
        return self._device_info.get("release_number") if self._device_info else None

    @property
    def device_path(self) -> Optional[bytes]:
        """Return device path (internal HID identifier)."""
        return self._path

    def get_device_info(self) -> Dict[str, Any]:
        """
        Return a dictionary with all available device information.
        
        Returns:
            Dictionary with device properties, or empty dict if not connected.
        """
        if not self.is_connected or self._device_info is None:
            return {}
        
        info = {
            "device_type": self.device_type,
            "vendor_id": self.vendor_id,
            "product_id": self.product_id,
            "manufacturer": self.manufacturer,
            "product_name": self.product_name,
            "serial_number": self.serial_number,
            "release_number": self.release_number,
        }
        
        # Add path if available (as string representation)
        if self._path:
            try:
                info["device_path"] = self._path.decode("utf-8", errors="replace")
            except (AttributeError, UnicodeDecodeError):
                info["device_path"] = str(self._path)
        
        return info

    def connect(self, wait_s: float = 0.0) -> bool:
        """
        Connect to the first supported FNIRSI device found (FNIRSI_FNB or FNIRSI_FNAC28).
        If wait_s > 0, keep retrying until timeout.

        Returns True if connected, False otherwise.
        """
        deadline = time.time() + max(0.0, wait_s)

        info = self._find_device()
        while info is None and time.time() < deadline:
            time.sleep(0.5)
            info = self._find_device()

        if info is None:
            return False

        try:
            dev = hid.device()
            dev.open_path(info["path"])
            dev.set_nonblocking(True)
        except Exception:
            return False

        self._dev = dev
        self._path = info["path"]
        self._device_info = info
        return True

    def disconnect(self) -> None:
        """Close HID handle if open."""
        if self._dev is not None:
            try:
                self._dev.close()
            except Exception:
                pass
        self._dev = None
        self._path = None
        self._device_info = None

    def poll_sample(self, timeout_s: float = 0.2) -> Optional[Dict[str, Any]]:
        """
        Send one poll cycle and return the newest decoded sample.

        timeout_s:
            How long to wait for an AA04 response before giving up.

        Returns:
            dict with voltage_v, current_a, power_w, dp_v, dn_v, temp_c, raw fields
            or None if no sample available / not connected.
        """
        if self._dev is None:
            return None

        # Write polls
        try:
            self._dev.write(self._poll_aa82)
            self._dev.write(self._poll_aa83)
        except Exception:
            # likely unplugged
            self.disconnect()
            return None

        # Read until timeout
        deadline = time.time() + max(0.0, timeout_s)
        while time.time() < deadline:
            try:
                r = self._dev.read(self.READ_LEN)
            except Exception:
                self.disconnect()
                return None

            if r:
                pkt = bytes(r)
                if len(pkt) >= 2 and pkt[0] == 0xAA and pkt[1] == 0x04:
                    samples = self._decode_aa04(pkt)
                    if samples:
                        s = samples[0]  # newest first on your unit
                        return {
                            "voltage_v": s.voltage_v,
                            "current_a": s.current_a,
                            "power_w": s.power_w,
                            "dp_v": s.dp_v,
                            "dn_v": s.dn_v,
                            "temp_c": s.temp_c,
                            "raw_voltage": s.raw_voltage,
                            "raw_current": s.raw_current,
                        }

            time.sleep(0.005)

        return None

    # ----------------- internal helpers -----------------

    def _mk_out(self, payload64: bytes) -> List[int]:
        """HID OUT wants ReportID + 64 payload bytes as list[int]."""
        if len(payload64) != 64:
            raise ValueError("payload must be 64 bytes")
        return [self.REPORT_ID] + list(payload64)

    def _find_device(self) -> Optional[Dict[str, Any]]:
        """
        Enumerate supported devices by VID/PID.
        Checks for FNIRSI_FNB (FNIRSIUSB/FNB48S/FNB58, VID 0x2E3C) and FNIRSI_FNAC28 (VID 0x0483, PID 0x003B).
        Prefer strings suggesting this is the tester PC port.
        """
        # Try FNIRSI_FNB (VID only, PID can vary)
        devs = hid.enumerate(self.VID_FNIRSI_FNB, 0)
        if devs:
            for d in devs:
                m = (d.get("manufacturer_string") or "").lower()
                p = (d.get("product_string") or "").lower()
                if "fnirsi" in m or "fnb" in p or "usb tester" in p:
                    return d
            return devs[0]

        # Try FNIRSI_FNAC28 (specific VID/PID)
        devs = hid.enumerate(self.VID_FNIRSI_FNAC28, self.PID_FNIRSI_FNAC28)
        if devs:
            for d in devs:
                m = (d.get("manufacturer_string") or "").lower()
                p = (d.get("product_string") or "").lower()
                if "fnirsi" in m or "fnac" in p or "usb tester" in p:
                    return d
            return devs[0]

        return None

    def _decode_aa04(self, pkt: bytes) -> List[FNIRSIUSBSample]:
        """
        Decode AA04 packet into 4 samples.
        """
        out: List[FNIRSIUSBSample] = []
        for i in range(self.NUM_SAMPLES):
            off = 2 + i * self.SAMPLE_SIZE
            if off + self.SAMPLE_SIZE > len(pkt):
                break

            v_raw = int.from_bytes(pkt[off+0:off+4], "little")
            i_raw = int.from_bytes(pkt[off+4:off+8], "little")
            dp_raw = int.from_bytes(pkt[off+8:off+10], "little")
            dn_raw = int.from_bytes(pkt[off+10:off+12], "little")
            t_raw  = int.from_bytes(pkt[off+12:off+14], "little")

            v = v_raw * 1e-5
            a = i_raw * 1e-5
            pwr = v * a
            dp = dp_raw * 1e-3
            dn = dn_raw * 1e-3
            temp_c = t_raw * 0.1

            out.append(FNIRSIUSBSample(
                voltage_v=v,
                current_a=a,
                power_w=pwr,
                dp_v=dp,
                dn_v=dn,
                temp_c=temp_c,
                raw_voltage=v_raw,
                raw_current=i_raw,
            ))
        return out

