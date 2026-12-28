"""Catch the RTL8196E <RealTek> bootloader prompt over UART.

Usage:
    python enter_realtek.py [PORT] [BAUD] [--timeout SECONDS]

Defaults: COM4, 115200 baud, 90s timeout.
Run this script, then power-cycle the router. Once <RealTek> is caught,
this script stops sending ESC, verifies the prompt, closes the serial port,
and exits so you can immediately open your serial monitor and take over.
"""

import argparse
import sys
import time

import serial


def main() -> int:
    parser = argparse.ArgumentParser(description="Drop DIR-600M into <RealTek> bootloader prompt")
    parser.add_argument("port", nargs="?", default="COM4", help="Serial port (default: COM4)")
    parser.add_argument("baud", nargs="?", type=int, default=115200, help="Baud rate (default: 115200)")
    parser.add_argument("--timeout", type=float, default=90.0, help="Wait timeout in seconds (default: 90)")
    parser.add_argument("--interval", type=float, default=0.010, help="ESC send interval in seconds (default: 0.010)")
    args = parser.parse_args()

    try:
        ser = serial.Serial(args.port, args.baud, timeout=0.02, write_timeout=0.5)
    except serial.SerialException as e:
        print(f"[ERROR] Could not open {args.port}: {e}")
        print("        Make sure your serial monitor is closed first.")
        return 2

    print(f"[*] Listening on {args.port} @ {args.baud} (sending ESC every {int(args.interval * 1000)} ms)...")
    print("[*] Power-cycle the router now. Press Ctrl+C to cancel.\n")

    raw_tail = bytearray()
    line_buf = bytearray()
    caught = False
    missed = False
    start = time.monotonic()
    last_esc = 0.0

    try:
        while time.monotonic() - start < args.timeout:
            now = time.monotonic()
            if now - last_esc >= args.interval:
                try:
                    ser.write(b"\x1b")
                    last_esc = now
                except serial.SerialException as e:
                    print(f"\n[ERROR] Write failed: {e}")
                    return 3

            chunk = ser.read(512)
            if not chunk:
                continue

            raw_tail.extend(chunk)
            if len(raw_tail) > 4096:
                del raw_tail[:-4096]
            line_buf.extend(chunk)

            while b"\n" in line_buf:
                line, _, rest = line_buf.partition(b"\n")
                line_buf = bytearray(rest)
                print(line.decode("ascii", "replace").rstrip("\r"), flush=True)

            low = raw_tail.lower()
            if b"<realtek>" in low or b"escape booting" in low:
                caught = True
                break

            # On DIR-600M C1, ESC is checked *after* "OSK image found" / "mapping IMEM/DMEM".
            # Only treat the boot as missed once decompression actually begins.
            if b"startbuf=" in low or b"create memory pool:" in low:
                missed = True
                break

        if line_buf:
            print(line_buf.decode("ascii", "replace").rstrip("\r"), flush=True)

        if caught:
            time.sleep(0.2)
            ser.reset_input_buffer()
            ser.write(b"\r\n")
            time.sleep(0.25)
            reply = ser.read(1024).decode("ascii", "replace")
            if "<RealTek>" in reply:
                print("\n[OK] Caught <RealTek> bootloader prompt!")
            else:
                print("\n[OK] Boot escaped — sending Enter may show <RealTek>.")
            print(f"[OK] {args.port} is now CLOSED. Open your serial monitor ({args.baud} 8N1) to take over.")
            return 0

        if missed:
            print("\n[MISS] Firmware started decompressing before ESC was caught. Run again and power-cycle.")
            return 1

        print(f"\n[TIMEOUT] No bootloader prompt seen within {args.timeout:.0f}s.")
        return 1

    except KeyboardInterrupt:
        print("\n[CANCELLED] Stopped by user.")
        return 130
    finally:
        ser.close()


if __name__ == "__main__":
    sys.exit(main())
