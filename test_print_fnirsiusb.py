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

def print_device_summary(device_info, index):
    """Print a brief summary of a device."""
    device_type = device_info.get("device_type", "Unknown")
    product = device_info.get("product_string", "Unknown")
    serial = device_info.get("serial_number", "N/A")
    vid = device_info.get("vendor_id", 0)
    pid = device_info.get("product_id", 0)
    print(f"  [{index}] {device_type}: {product}")
    print(f"       VID: 0x{vid:04X}, PID: 0x{pid:04X}, Serial: {serial}")

def main():
    # List all available devices
    print("Scanning for FNIRSI USB testers...")
    all_devices = FNIRSIUSBMeter.list_all_devices()
    
    if not all_devices:
        print("No FNIRSI USB testers found. Plug in a device and re-run.")
        return
    
    print(f"\nFound {len(all_devices)} device(s):")
    for i, dev_info in enumerate(all_devices):
        print_device_summary(dev_info, i)
    
    print("\n" + "=" * 60)
    print("Detailed information for all devices:")
    print("=" * 60)
    
    # Print detailed info for all devices
    for i, dev_info in enumerate(all_devices):
        print(f"\nDevice {i + 1}:")
        print("-" * 60)
        if dev_info.get("device_type"):
            print(f"Device Type:      {dev_info['device_type']}")
        if dev_info.get("manufacturer_string"):
            print(f"Manufacturer:     {dev_info['manufacturer_string']}")
        if dev_info.get("product_string"):
            print(f"Product Name:     {dev_info['product_string']}")
        if dev_info.get("serial_number"):
            print(f"Serial Number:    {dev_info['serial_number']}")
        if dev_info.get("vendor_id") is not None:
            print(f"Vendor ID:        0x{dev_info['vendor_id']:04X} ({dev_info['vendor_id']})")
        if dev_info.get("product_id") is not None:
            print(f"Product ID:       0x{dev_info['product_id']:04X} ({dev_info['product_id']})")
        if dev_info.get("release_number") is not None:
            rel = dev_info['release_number']
            major = (rel >> 8) & 0xFF
            minor = (rel >> 4) & 0x0F
            patch = rel & 0x0F
            print(f"Release Number:   0x{rel:04X} (v{major}.{minor}{patch})")
    
    print("\n" + "=" * 60)
    print(f"Connecting to first device (index 0)...")
    print("=" * 60)
    
    # Connect to the first device
    meter = FNIRSIUSBMeter()
    first_device_path = all_devices[0]["path"]
    
    if not meter.connect(device_path=first_device_path):
        print("Failed to connect to first device.")
        return
    
    # Display connected device information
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

