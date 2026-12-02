import re
import time
import serial

PORT = "COM4"     # Bluetooth Outgoing COM port
BAUDRATE = 9600

ACCEL_REGEX = re.compile(r"A:([-\d.]+),([-\d.]+),([-\d.]+)")


def parse_mpu6050(port, baudrate, stop_event=None):
    ser = None
    try:
        ser = serial.Serial(port, baudrate, timeout=1)
        time.sleep(2)  # Allow Bluetooth link to stabilize
        ser.reset_input_buffer()  # Clear any partial/stale bytes
        print(f"Connected to Bluetooth on {port} at {baudrate} baud.\n")

        while not (stop_event and stop_event.is_set()):
            # Drop stale queued bytes to prevent progressive lag
            if ser.in_waiting > 300:
                ser.reset_input_buffer()

            raw_line = ser.readline()
            if not raw_line:
                continue  # Timeout hit, no data yet

            line = raw_line.decode("utf-8", errors="ignore").strip()
            print("RAW:", line)  # <-- Add this line here
            match = ACCEL_REGEX.search(line)
            if match:
                yield {
                    "accel": {
                        "x": float(match.group(1)),
                        "y": float(match.group(2)),
                        "z": float(match.group(3)),
                    }
                }

    except serial.SerialException as e:
        print(f"Bluetooth serial error: {e}")
    except KeyboardInterrupt:
        print("\nStopping reader.")
    finally:
        if ser and ser.is_open:
            ser.close()