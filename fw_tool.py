#!/usr/bin/env python3
"""
Unpack & repack Stream 1 (Web UI) and verify DIR600M header/checksum
for D-Link DIR-600M C1 firmware (DIR-600M C1.img).

Usage:
  python3 fw_tool.py unpack "DIR-600M C1.img" webui
  python3 fw_tool.py repack "DIR-600M C1.img" webui out_test.img
  python3 fw_tool.py verify "DIR-600M C1.img"
"""
import hashlib
import lzma
import os
import re
import struct
import sys

HDR_SIZE = 0x47
MAGIC = b"DIR600M"
# Exact LZMA1 props used by stock Stream 1 chunks (0x5D 00 00 80 00)
# Max compression preset with 8 MB dict matches stock props cleanly and saves flash space
LZMA_PROPS = {"id": lzma.FILTER_LZMA1, "preset": 9 | lzma.PRESET_EXTREME, "lc": 3, "lp": 0, "pb": 2, "dict_size": 0x800000}
MAX_CHUNK_UNCOMPRESSED = 32749  # Stock max was 32758; stay safely under 32 KB buffer


def inet16_checksum(buf: bytes) -> int:
    """RFC 1071 ones'-complement 16-bit big-endian checksum (matches hdr[0x17:0x19])."""
    if len(buf) % 2:
        buf += b"\x00"
    s = sum(struct.unpack(f">{len(buf)//2}H", buf))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF


def parse_header(hdr: bytes) -> dict:
    assert len(hdr) == HDR_SIZE
    assert hdr[0:7] == MAGIC, f"Bad magic: {hdr[0:7]!r}"
    return {
        "magic": hdr[0:7],
        "key": struct.unpack(">I", hdr[0x07:0x0B])[0],
        "load_addr": struct.unpack(">I", hdr[0x0B:0x0F])[0],
        "payload_len": struct.unpack(">I", hdr[0x0F:0x13])[0],
        "entry_addr": struct.unpack(">I", hdr[0x13:0x17])[0],
        "checksum16": struct.unpack(">H", hdr[0x17:0x19])[0],
        "flags_19": hdr[0x19],
        "date_str": hdr[0x1A:0x33],
        "name_str": hdr[0x33:0x3E],
        "pad_3e": hdr[0x3E],
        "web_len": struct.unpack(">I", hdr[0x3F:0x43])[0],
        "flash_addr": struct.unpack(">I", hdr[0x43:0x47])[0],
    }


def decompress_stream1(data: bytes, web_len: int):
    end = HDR_SIZE + web_len
    pos = HDR_SIZE
    out = bytearray()
    chunks = []
    while pos < end:
        d = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
        part = d.decompress(data[pos:end])
        consumed = (end - pos) - len(d.unused_data)
        chunks.append((consumed, len(part), data[pos : pos + 5]))
        out += part
        pos += consumed
    if pos != end:
        raise ValueError(f"Stream 1 ended at 0x{pos:x}, expected 0x{end:x}")
    return bytes(out), chunks


def frame_line(line: bytes) -> bytes:
    return f"{len(line)}<@>".encode("ascii") + line


def frame_webui_lines(order_names: list[str], webui_dir: str) -> list[bytes]:
    """Return framed lines (without language markers) for CONFIG_LZMA_MULTI_LANGUAGE_HTML."""
    lines = [frame_line(b"\n")]
    for name in order_names:
        content = open(os.path.join(webui_dir, name), "rb").read()
        body_lines = content.splitlines(keepends=True)
        framed_body = [frame_line(ln) for ln in body_lines]
        framed_len = sum(len(x) for x in framed_body)
        hdr_line = f"&*#@{name}@#*&{framed_len}\n".encode("ascii")
        lines.append(frame_line(hdr_line))
        lines.extend(framed_body)
    return lines


def parse_framed_stream(raw: bytes):
    i = 0
    n = len(raw)
    lang = "en"
    order = []
    files = {}
    cur_name = None
    cur_buf = bytearray()
    while i < n:
        sep = raw.find(b"<@>", i)
        if sep < 0:
            break
        llen = int(raw[i:sep].decode("ascii"))
        line = raw[sep + 3 : sep + 3 + llen]
        i = sep + 3 + llen
        if line.startswith(b"&&*&&") and line.rstrip(b"\r\n").endswith(b"**&**"):
            lang = line[5 : line.find(b"**&**")].decode("ascii")
            continue
        m = re.match(rb"^&\*#@([^@]+)@#\*&(\d+)\r?\n?$", line)
        if m:
            if cur_name is not None:
                files[cur_name] = bytes(cur_buf)
            cur_name = m.group(1).decode("ascii")
            order.append(cur_name)
            cur_buf = bytearray()
            continue
        if cur_name is not None:
            cur_buf += line
    if cur_name is not None:
        files[cur_name] = bytes(cur_buf)
    return lang, order, files


def compress_stream1_chunks(framed_lines: list[bytes], lang: str = "en", max_chunk: int = 32758):
    """Pack framed lines into <=32 KB chunks, EACH starting with the language tag line
    (required by CONFIG_LZMA_MULTI_LANGUAGE_HTML loader), then compress each with LZMA1."""
    lang_hdr = frame_line(f"&&*&&{lang}**&**\n".encode("ascii"))
    prop_byte = 0x5D  # lc=3, lp=0, pb=2
    dict_bytes = struct.pack("<I", 0x800000)

    chunks_raw = []
    cur = bytearray(lang_hdr)
    for ln in framed_lines:
        if len(cur) + len(ln) > max_chunk and len(cur) > len(lang_hdr):
            chunks_raw.append(bytes(cur))
            cur = bytearray(lang_hdr)
        cur += ln
    if len(cur) > len(lang_hdr):
        chunks_raw.append(bytes(cur))

    comp = bytearray()
    for chunk in chunks_raw:
        c = lzma.LZMACompressor(format=lzma.FORMAT_RAW, filters=[LZMA_PROPS])
        body = c.compress(chunk) + c.flush()
        comp += bytes([prop_byte]) + dict_bytes + struct.pack("<Q", len(chunk)) + body
    return bytes(comp), b"".join(chunks_raw), len(chunks_raw)


def verify_image(img_path: str):
    data = open(img_path, "rb").read()
    info = parse_header(data[:HDR_SIZE])
    payload = data[HDR_SIZE:]
    calc_csum = inet16_checksum(payload)
    raw_s1, chunks = decompress_stream1(data, info["web_len"])
    lang, order, files = parse_framed_stream(raw_s1)
    print(f"File:        {img_path} ({len(data)} bytes)")
    print(f"Magic/Key:   {info['magic'].decode()} / 0x{info['key']:08x}")
    print(f"Load/Entry:  0x{info['load_addr']:08x} / 0x{info['entry_addr']:08x}")
    print(f"Flash Addr:  0x{info['flash_addr']:08x} (bootloader 64 KB offset)")
    print(f"Date/Name:   {info['date_str'].rstrip(b'\\x00').decode()} / {info['name_str'].rstrip(b'\\x00').decode()}")
    print(f"Payload Len: {info['payload_len']} (actual {len(payload)}, match={info['payload_len']==len(payload)})")
    print(f"Checksum16:  0x{info['checksum16']:04x} (calc 0x{calc_csum:04x}, match={info['checksum16']==calc_csum})")
    print(f"Stream 1:    {info['web_len']} compressed -> {len(raw_s1)} raw ({len(chunks)} chunks, max_chunk={max(u for _,u,_ in chunks)}, lang={lang}, files={len(files)})")
    print(f"Stream 2:    {len(data) - HDR_SIZE - info['web_len']} bytes (starts at 0x{HDR_SIZE + info['web_len']:x})")
    print(f"Raw S1 SHA256: {hashlib.sha256(raw_s1).hexdigest()}")
    return info, raw_s1, lang, order, files


def cmd_unpack(img_path: str, out_dir: str):
    info, raw_s1, lang, order, files = verify_image(img_path)
    os.makedirs(out_dir, exist_ok=True)
    for name in order:
        with open(os.path.join(out_dir, name), "wb") as fp:
            fp.write(files[name])
    manifest_path = os.path.join(out_dir, "_manifest.txt")
    with open(manifest_path, "w", encoding="ascii", newline="\n") as fp:
        fp.write(f"lang={lang}\n")
        for name in order:
            fp.write(f"{name}\n")
    print(f"Extracted {len(order)} files + _manifest.txt -> {out_dir}")


def cmd_repack(orig_img: str, webui_dir: str, out_img: str):
    orig = open(orig_img, "rb").read()
    info = parse_header(orig[:HDR_SIZE])
    stream2 = orig[HDR_SIZE + info["web_len"] :]

    manifest_path = os.path.join(webui_dir, "_manifest.txt")
    lines = [ln.strip() for ln in open(manifest_path, "r", encoding="ascii") if ln.strip()]
    lang = "en"
    order = []
    for ln in lines:
        if ln.startswith("lang="):
            lang = ln.split("=", 1)[1]
        else:
            order.append(ln)

    framed_lines = frame_webui_lines(order, webui_dir)
    comp_s1, framed, num_chunks = compress_stream1_chunks(framed_lines, lang=lang)
    print(f"Repacked Stream 1: {len(framed)} raw ({num_chunks} chunks) -> {len(comp_s1)} compressed (stock budget: {info['web_len']}, diff: {len(comp_s1) - info['web_len']:+d} bytes)")
    if len(comp_s1) > info["web_len"]:
        print("WARNING: Repacked Stream 1 exceeds stock compressed size! Trim/minify assets before flashing.")

    # Build payload (keep even length for clean 16-bit checksum)
    payload = comp_s1 + stream2
    if len(payload) % 2:
        payload += b"\x00"
    csum = inet16_checksum(payload)

    hdr = bytearray(orig[:HDR_SIZE])
    struct.pack_into(">I", hdr, 0x0F, len(payload))
    struct.pack_into(">H", hdr, 0x17, csum)
    struct.pack_into(">I", hdr, 0x3F, len(comp_s1))

    out_bytes = bytes(hdr) + payload
    with open(out_img, "wb") as fp:
        fp.write(out_bytes)
    print(f"Wrote {out_img} ({len(out_bytes)} bytes, csum=0x{csum:04x})")
    print(f"Framed SHA256: {hashlib.sha256(framed).hexdigest()}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__.strip())
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "verify":
        verify_image(sys.argv[2])
    elif cmd == "unpack":
        cmd_unpack(sys.argv[2], sys.argv[3])
    elif cmd == "repack":
        cmd_repack(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
