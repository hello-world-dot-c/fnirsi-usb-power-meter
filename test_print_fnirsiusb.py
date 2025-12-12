import time
from fnirsiusb import FNIRSIUSBMeter

def print_device_info(meter):
    """Print formatted device information."""
    if not meter.is_connected:
        print("Device not connected.")
        return
    
    info = meter.get_device_info()
    
    print("=" * 60)
    print("Device Information")
    print("=" * 60)
    
    if info.get("device_type"):
        print(f"Device Type:      {info['device_type']}")
    
    if info.get("manufacturer"):
        print(f"Manufacturer:     {info['manufacturer']}")
    
    if info.get("product_name"):
        print(f"Product Name:     {info['product_name']}")
    
    if info.get("serial_number"):
        print(f"Serial Number:    {info['serial_number']}")
    
    if info.get("vendor_id") is not None:
        print(f"Vendor ID:        0x{info['vendor_id']:04X} ({info['vendor_id']})")
    
    if info.get("product_id") is not None:
        print(f"Product ID:       0x{info['product_id']:04X} ({info['product_id']})")
    
    if info.get("release_number") is not None:
        # Release number is BCD format: 0x0100 = version 1.00
        rel = info['release_number']
        major = (rel >> 8) & 0xFF
        minor = (rel >> 4) & 0x0F
        patch = rel & 0x0F
        print(f"Release Number:   0x{rel:04X} (v{major}.{minor}{patch})")

    if info.get("device_path"):
        path_str = info['device_path']
        # Truncate very long paths for readability
        if len(path_str) > 70:
            path_str = path_str[:67] + "..."
        print(f"Device Path:      {path_str}")
    
    print("=" * 60)

def main():
    meter = FNIRSIUSBMeter()

    if not meter.connect(wait_s=0):
        print("No FNIRSI USB tester connected. Plug it in and re-run.")
        return

    # Display device information
    print_device_info(meter)
    print()

    print("Logging FNIRSI USB tester (polling)… Ctrl+C to stop.")
    last_print = 0.0

    try:
        while True:
            sample = meter.poll_sample(timeout_s=0.2)

            now = time.time()
            if now - last_print >= 1.0:
                if sample:
                    v = sample["voltage_v"]
                    a = sample["current_a"]
                    w = sample["power_w"]
                    print(f"{v:6.3f} V  {a:6.3f} A  {w:7.3f} W")
                else:
                    if meter.is_connected:
                        print("No data yet…")
                    else:
                        print("Device disconnected.")
                        break
                last_print = now

            time.sleep(0.02)

    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        meter.disconnect()

if __name__ == "__main__":
    main()

