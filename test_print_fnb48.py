import time
from fnb48 import FNB48Meter

def main():
    meter = FNB48Meter()

    if not meter.connect(wait_s=0):
        print("No FNB48 connected. Plug it in and re-run.")
        return

    print("Logging FNB48S (polling)… Ctrl+C to stop.")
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
