#!/usr/bin/env python3
"""Minimal read-only RFC 1350 TFTP server (RRQ on 69, DATA/ACK on 50069)."""
import os
import socket
import struct
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FILE = os.path.join(BASE, "DIR-600M-C1-DarkUI.img")
BIND_IP = "192.168.0.2"
DATA_PORT = 50069
BLOCK_SIZE = 512


def serve(path: str):
    data_full = open(path, "rb").read()
    data_raw = data_full[7:]
    stock_path = os.path.join(BASE, "DIR-600M C1.img")
    stock_full = open(stock_path, "rb").read()
    stock_raw = stock_full[7:]
    print(f"TFTP serving dark/darkraw/stock/stockraw RRQ={BIND_IP}:69 DATA={BIND_IP}:{DATA_PORT}", flush=True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((BIND_IP, 69))

    while True:
        pkt, addr = sock.recvfrom(2048)
        if len(pkt) < 4:
            continue
        opcode = struct.unpack("!H", pkt[:2])[0]
        if opcode != 1:
            continue
        parts = pkt[2:].split(b"\x00")
        req_name = parts[0].decode("ascii", "ignore").lower()
        if req_name.startswith("stockraw"):
            data = stock_raw
        elif req_name.startswith("stock"):
            data = stock_full
        elif req_name.startswith("darkraw"):
            data = data_raw
        else:
            data = data_full
        print(f"[RRQ] {addr[0]}:{addr[1]} '{req_name}' opts={parts[1:4]} -> {len(data)} B (head={data[:8].hex()})", flush=True)

        tsock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        tsock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        tsock.bind((BIND_IP, DATA_PORT))
        tsock.settimeout(3.0)
        block = 1
        offset = 0
        try:
            while True:
                chunk = data[offset : offset + BLOCK_SIZE]
                frame = struct.pack("!HH", 3, block & 0xFFFF) + chunk
                acked = False
                for _ in range(8):
                    tsock.sendto(frame, addr)
                    try:
                        while True:
                            ack, aaddr = tsock.recvfrom(512)
                            if len(ack) < 4:
                                continue
                            aop, ablk = struct.unpack("!HH", ack[:4])
                            if aop == 4 and ablk == (block & 0xFFFF):
                                acked = True
                                break
                            if aop == 5:
                                print(f"[ERR] Client ERROR code={ablk} msg={ack[4:]!r}", flush=True)
                                raise StopIteration
                            print(f"[INFO] Unexpected op={aop} val={ablk} from {aaddr}", flush=True)
                        if acked:
                            break
                    except socket.timeout:
                        continue
                if not acked:
                    print(f"[ERR] Timeout waiting for ACK block {block}", flush=True)
                    break
                offset += len(chunk)
                if block % 256 == 0 or len(chunk) < BLOCK_SIZE:
                    pct = offset * 100 // max(1, len(data))
                    print(f"  sent {offset}/{len(data)} B ({pct}%)", flush=True)
                if len(chunk) < BLOCK_SIZE:
                    print("[DONE] Transfer complete!", flush=True)
                    break
                block += 1
        except StopIteration:
            pass
        finally:
            tsock.close()


if __name__ == "__main__":
    serve(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FILE)
