#!/usr/bin/env python3
"""
PC driver for esp32_spi_flasher.ino (uses pyserial; install with: pip install pyserial).

Usage:
  python esp32_flash_tool.py COM4 id
  python esp32_flash_tool.py COM4 flash-fw       # writes DIR-600M-C1-DarkUI.img[0x07:] at 0x010000
  python esp32_flash_tool.py COM4 restore-full   # restores backup/GD25Q16_full_2MB_stock.bin at 0x000000
"""
import os
import sys
import time
import zlib

try:
    import serial
except ImportError:
    print("Install pyserial first: pip install pyserial")
    sys.exit(1)

BASE = os.path.dirname(os.path.abspath(__file__))
DARK_IMG = os.path.join(BASE, "DIR-600M-C1-DarkUI.img")
FULL_STOCK = os.path.join(BASE, "backup", "GD25Q16_full_2MB_stock.bin")


def cmd_line(ser, text, timeout=15.0):
    ser.write((text + "\n").encode("ascii"))
    ser.flush()
    t0 = time.time()
    while time.time() - t0 < timeout:
        ln = ser.readline().decode("ascii", errors="ignore").strip()
        if ln:
            return ln
    raise TimeoutError(f"No reply to '{text}'")


def verify_id(ser):
    rep = cmd_line(ser, "ID")
    print(f"JEDEC ID: {rep}")
    if rep != "ID C8 40 15":
        raise RuntimeError(f"Expected GD25Q16 (ID C8 40 15), got '{rep}'! Check wiring/power.")


def flash_region(ser, base_addr: int, data: bytes, page_chunk: int = 256):
    total = len(data)
    end_addr = base_addr + total
    # Erase 64 KB blocks covering [base_addr, end_addr)
    b_start = base_addr & ~0xFFFF
    b_end = (end_addr + 0xFFFF) & ~0xFFFF
    # Safety: for flash-fw (0x010000), never touch bootcode/hwcfg/swdef (< 0x010000) or swcfg (>= 0x1F8000)!
    print(f"Erasing 64 KB blocks 0x{b_start:06X}..0x{b_end:06X} ({(b_end-b_start)//65536} blocks)...")
    for a in range(b_start, b_end, 0x10000):
        r = cmd_line(ser, f"ERASE64 {a:X}", timeout=20.0)
        if r != "OK":
            raise RuntimeError(f"Erase failed at 0x{a:06X}: {r}")
    print(f"Erase complete. Programming {page_chunk}-byte chunks...")

    t0 = time.time()
    for off in range(0, total, page_chunk):
        chunk = data[off : off + page_chunk]
        addr = base_addr + off
        s16 = sum(chunk) & 0xFFFF
        r = cmd_line(ser, f"WRITE {addr:X} {len(chunk):X} {s16:X}")
        if r != "GO":
            raise RuntimeError(f"WRITE header error at 0x{addr:06X}: {r}")
        ser.write(chunk)
        ser.flush()
        done = ser.readline().decode("ascii", errors="ignore").strip()
        if done != "OK":
            raise RuntimeError(f"WRITE data error at 0x{addr:06X}: {done}")
        if off % 0x4000 == 0 or off + len(chunk) >= total:
            pct = (off + len(chunk)) * 100 // total
            print(f"\r  {off + len(chunk):7d} / {total} B ({pct:3d}%)  elapsed={time.time()-t0:.1f}s", end="", flush=True)
    print("\nVerifying full readback CRC32...")
    exp_crc = zlib.crc32(data) & 0xFFFFFFFF
    rep = cmd_line(ser, f"CRC {base_addr:X} {total:X}", timeout=240.0)
    print(f"  Expected CRC32: {exp_crc:08X}")
    print(f"  Flash    CRC32: {rep}")
    if rep != f"CRC {exp_crc:08X}":
        raise RuntimeError("CRC32 VERIFICATION FAILED! Do NOT boot until fixed.")
    print("[SUCCESS] Flash written & CRC32-verified!")


def check_blocks(ser, base_addr: int, data: bytes, repair: bool = False, page_chunk: int = 256):
    total = len(data)
    bad = []
    # Check each 64 KB block covering [base_addr, base_addr + total)
    for off in range(0, total, 0x10000):
        chunk = data[off : off + 0x10000]
        addr = base_addr + off
        exp = zlib.crc32(chunk) & 0xFFFFFFFF
        rep = cmd_line(ser, f"CRC {addr:X} {len(chunk):X}", timeout=30.0)
        ok = (rep == f"CRC {exp:08X}")
        tag = "OK " if ok else "BAD"
        print(f"  [{tag}] 0x{addr:06X} ({len(chunk):5d} B)  exp={exp:08X}  got={rep}")
        if not ok:
            bad.append((addr, chunk, exp))
    if not bad:
        print("[SUCCESS] ALL blocks match CRC32!")
        return
    print(f"\nFound {len(bad)} mismatched block(s).")
    if not repair:
        print("Re-run with 'fix-fw' to re-write ONLY the bad block(s) (or lower SPI_HZ to 250 kHz first).")
        return
    for addr, chunk, exp in bad:
        print(f"Repairing 0x{addr:06X} ({len(chunk)} B)...")
        r = cmd_line(ser, f"ERASE64 {addr:X}", timeout=20.0)
        if r != "OK":
            raise RuntimeError(f"Erase failed at 0x{addr:06X}: {r}")
        for poff in range(0, len(chunk), page_chunk):
            p = chunk[poff : poff + page_chunk]
            s16 = sum(p) & 0xFFFF
            r = cmd_line(ser, f"WRITE {addr + poff:X} {len(p):X} {s16:X}")
            if r != "GO":
                raise RuntimeError(f"WRITE hdr failed at 0x{addr+poff:06X}: {r}")
            ser.write(p)
            ser.flush()
            done = ser.readline().decode("ascii", errors="ignore").strip()
            if done != "OK":
                raise RuntimeError(f"WRITE data failed at 0x{addr+poff:06X}: {done}")
        rep2 = cmd_line(ser, f"CRC {addr:X} {len(chunk):X}", timeout=30.0)
        print(f"  After repair: exp={exp:08X}  got={rep2}")
        if rep2 != f"CRC {exp:08X}":
            raise RuntimeError(f"Block 0x{addr:06X} STILL mismatched! Lower SPI_HZ to 250 kHz and check wiring.")
    # Final whole-image CRC check
    exp_all = zlib.crc32(data) & 0xFFFFFFFF
    rep_all = cmd_line(ser, f"CRC {base_addr:X} {total:X}", timeout=240.0)
    print(f"\nFinal full CRC32: exp={exp_all:08X}  got={rep_all}")
    if rep_all != f"CRC {exp_all:08X}":
        raise RuntimeError("Final full CRC32 FAILED!")
    print("[SUCCESS] Repaired & full CRC32-verified!")


def main():
    if len(sys.argv) < 3:
        print(__doc__.strip())
        sys.exit(1)
    port, action = sys.argv[1], sys.argv[2]
    with serial.Serial(port, 115200, timeout=5.0) as ser:
        # Wait for Arduino Uno / ESP32 boot banner so we auto-pick safe chunk size
        page_chunk = 256
        t0 = time.time()
        while time.time() - t0 < 3.5:
            ln = ser.readline().decode("ascii", errors="ignore").strip()
            if "READY UNO" in ln:
                page_chunk = 64
                print("Detected Arduino Uno flasher (using 64-byte chunks)")
                break
            if "READY" in ln:
                print("Detected ESP32 flasher (using 256-byte chunks)")
                break
        ser.reset_input_buffer()
        verify_id(ser)
        if action == "id":
            return
        elif action == "dump-hdr":
            raw = open(DARK_IMG, "rb").read()
            exp = raw[7 : 7 + 64]
            got_hex = cmd_line(ser, "DUMP 10000 40", timeout=10.0)
            got = bytes.fromhex(got_hex)
            print("EXP:", exp.hex(" "))
            print("GOT:", got.hex(" "))
            diffs = [i for i in range(len(exp)) if exp[i] != got[i]]
            print(f"Diffs ({len(diffs)}/64):", [(hex(i), f"{exp[i]:02x}", f"{got[i]:02x}") for i in diffs])
        elif action in ("flash-fw", "verify-fw", "fix-fw"):
            raw = open(DARK_IMG, "rb").read()
            assert raw[:7] == b"DIR600M", "Bad DIR-600M-C1-DarkUI.img magic!"
            fw = raw[7:]  # strip 7-byte upload signature -> exact flash image at 0x010000
            assert 0x010000 + len(fw) <= 0x1F8000, "Image too large — would overlap swcfg!"
            if action == "flash-fw":
                flash_region(ser, 0x010000, fw, page_chunk=page_chunk)
            else:
                check_blocks(ser, 0x010000, fw, repair=(action == "fix-fw"), page_chunk=page_chunk)
        elif action == "restore-full":
            full = open(FULL_STOCK, "rb").read()
            assert len(full) == 0x200000, "Expected 2 MB full backup!"
            flash_region(ser, 0x000000, full, page_chunk=page_chunk)
        else:
            print(f"Unknown action: {action}")
            sys.exit(1)


if __name__ == "__main__":
    main()
