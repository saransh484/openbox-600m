#!/usr/bin/env python3
"""
Exact slot-preserving packer for D-Link DIR-600M C1.

Stream 2 hardcodes all 28 LZMA chunk flash addresses (0x9FC10040..0x9FC3AA79)
in `all_htm[0..27]` (0x23DB1C) and in the web page table (0x1880C4..).

This packer:
  1. Keeps ALL 28 chunks at their exact stock flash addresses & slot sizes.
  2. Keeps ALL 90 files inside their exact stock chunk index.
  3. Keeps every unmodified chunk byte-for-byte identical to stock.
  4. Recompresses only modified chunks with LZMA1 (5D 00 00 80 00), verifies
     len <= stock_slot_size, and zero-pads any spare bytes in that slot.
  5. Keeps Stream 2 completely untouched at its exact stock offset (0xBD03B44C).
  6. Recomputes the exact RFC 1071 header checksum at 0x17..0x18.
"""
import lzma
import os
import re
import struct
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
STOCK_IMG = os.path.join(BASE, "DIR-600M C1.img")
WEBUI_DIR = os.path.join(BASE, "webui")
STOCK_UI_DIR = os.path.join(BASE, "webui_stock")
OUT_IMG = os.path.join(BASE, "DIR-600M-C1-DarkUI.img")

sys.path.insert(0, BASE)
import fw_tool

LZMA_PROPS_MAX = {
    "id": lzma.FILTER_LZMA1,
    "preset": 9 | lzma.PRESET_EXTREME,
    "lc": 3,
    "lp": 0,
    "pb": 2,
    "dict_size": 0x800000,
}


def compress_lzma_chunk(raw_chunk: bytes) -> bytes:
    assert len(raw_chunk) <= 32758, f"Chunk uncompressed size {len(raw_chunk)} > 32758!"
    c = lzma.LZMACompressor(format=lzma.FORMAT_RAW, filters=[LZMA_PROPS_MAX])
    body = c.compress(raw_chunk) + c.flush()
    return b"\x5d" + struct.pack("<I", 0x800000) + struct.pack("<Q", len(raw_chunk)) + body


def minify_css(data: bytes) -> bytes:
    """Light, safe CSS minifier for flash slot budget (keeps exact visual rendering)."""
    txt = data.decode("utf-8")
    txt = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
    txt = re.sub(r"\s+", " ", txt)
    txt = re.sub(r"\s*([{}:;,>])\s*", r"\1", txt)
    txt = txt.replace(";}", "}")
    txt = txt.replace("}", "}\n")
    return txt.strip().encode("utf-8") + b"\n"


def minify_html_js(data: bytes) -> bytes:
    """Safe line-oriented trimmer for our modernized HTML/JS files (preserves VWS tags verbatim)."""
    lines = []
    for raw_ln in data.decode("utf-8").splitlines():
        s = raw_ln.strip()
        if not s:
            continue
        if s.startswith("//"):
            continue
        lines.append(s)
    return ("\n".join(lines) + "\n").encode("utf-8")


def frame_file_bytes(content: bytes) -> bytes:
    return b"".join(fw_tool.frame_line(ln) for ln in content.splitlines(keepends=True))


def main():
    stock = open(STOCK_IMG, "rb").read()
    si = fw_tool.parse_header(stock[:0x47])
    stream2 = stock[0x47 + si["web_len"] :]
    lang_hdr = fw_tool.frame_line(b"&&*&&en**&**\n")

    # 1. Extract all 28 stock chunks with exact slot offsets, sizes, raw bytes
    pos = 0x47
    end = 0x47 + si["web_len"]
    slots = []
    while pos < end:
        d = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
        raw_c = d.decompress(stock[pos:end])
        consumed = (end - pos) - len(d.unused_data)
        slots.append((pos - 0x47, consumed, stock[pos : pos + consumed], raw_c))
        pos += consumed
    assert len(slots) == 28

    # 2. Identify modified files
    modified = {}
    for fn in sorted(os.listdir(WEBUI_DIR)):
        if fn.startswith("_"):
            continue
        p_new = os.path.join(WEBUI_DIR, fn)
        p_old = os.path.join(STOCK_UI_DIR, fn)
        if os.path.isfile(p_new) and os.path.isfile(p_old):
            nb = open(p_new, "rb").read()
            ob = open(p_old, "rb").read()
            if nb != ob:
                modified[fn] = nb
    print(f"Modified files ({len(modified)}): {', '.join(sorted(modified))}\n")

    # 3. Map every file header in stock raw chunks to confirm exact chunk locations
    hdr_re = re.compile(rb"(\d+)<@>&\*#@([^@]+)@#\*&(\d+)\n")
    # Build continuous stock stream without per-chunk lang_hdrs? Actually we keep chunk boundaries
    # exact per file: map each chunk k -> raw bytes, strip internal lang_hdr only when scanning a span!
    chunk_starts = []
    acc = 0
    for _, _, _, rc in slots:
        chunk_starts.append(acc)
        acc += len(rc)
    chunk_starts.append(acc)
    full_stock_raw = b"".join(x[3] for x in slots)

    # Locate each file's exact span in full_stock_raw
    spans = []
    for m in hdr_re.finditer(full_stock_raw):
        spans.append((m.group(2).decode("ascii"), m.start(), m.end(), int(m.group(3))))

    file_chunk_info = {}
    for i, (fn, hs, he, decl) in enumerate(spans):
        be = spans[i + 1][1] if i + 1 < len(spans) else len(full_stock_raw)
        k_start = max(k for k in range(28) if chunk_starts[k] <= hs)
        k_end = max(k for k in range(28) if chunk_starts[k] < be)
        file_chunk_info[fn] = (k_start, k_end, hs, he, be)

    # Print chunk span for every modified file
    # Process in REVERSE hs order so earlier edits in the same chunk never shift offsets!
    for fn in sorted(modified, key=lambda f: file_chunk_info[f][2], reverse=True):
        ks, ke, hs, he, be = file_chunk_info[fn]
        print(f"  {fn:22s}: stock chunk {ks:2d}..{ke:2d}")

    # 4. Perform surgical replacement strictly inside each chunk k!
    #    For files wholly inside chunk k: replace directly inside chunk k.
    #    For any file spanning chunks k..k2 (e.g. share.js, menu.js, login.htm):
    #    Keep k's bytes BEFORE the file untouched, replace file content fitting in k (and overflow into k2 ONLY if needed),
    #    leaving k2's subsequent files untouched in k2!
    chunk_raws = [bytearray(x[3]) for x in slots]
    dirty = set()

    # Process in REVERSE hs order so earlier edits in the same chunk never shift offsets!
    for fn in sorted(modified, key=lambda f: file_chunk_info[f][2], reverse=True):
        ks, ke, hs, he, be = file_chunk_info[fn]
        content = modified[fn]
        if fn == "stylemain.css":
            content = minify_css(content)
        elif fn in ("menu.js", "status.htm", "dhcptbl.htm", "stats.htm", "login.htm", "systemsitemap.htm", "version.htm", "routetbl.htm"):
            content = minify_html_js(content)
        new_body = frame_file_bytes(content)
        new_hdr = fw_tool.frame_line(f"&*#@{fn}@#*&{len(new_body)}\n".encode("ascii"))
        new_full = new_hdr + new_body

        if ks == ke:
            # Wholly inside single chunk ks
            rel_s = hs - chunk_starts[ks]
            rel_e = be - chunk_starts[ks]
            chunk_raws[ks][rel_s:rel_e] = new_full
            dirty.add(ks)
        else:
            # File spans chunks ks..ke (e.g. menu.js 3..4, systemsitemap.htm 6..7, login.htm 17..18)
            # Notice all of our modified spanning files are MUCH SMALLER than stock!
            # So the entire new file fits wholly inside chunk ks, and we remove the leftover tail from ks+1..ke!
            rel_s = hs - chunk_starts[ks]
            old_head_end = len(chunk_raws[ks])
            # Check we can fit new_full inside chunk ks after keeping prefix [:rel_s]
            # Note: other modified files in ks might also shrink ks! Track by matching exact header in chunk_raws[ks]!
            m_hdr = re.search(rf"\d+<@>&\*#@{re.escape(fn)}@#\*&\d+\n".encode("ascii"), chunk_raws[ks])
            assert m_hdr, f"Header for {fn} not found in chunk {ks}"
            # Special case: menu.js lives at the tail of chunk 3 and continues into chunk 4 (which has +7 KB free!).
            # Keep the tail of menu.js in chunk 4 so chunk 3 fits comfortably inside its 7,451 B slot!
            if fn == "menu.js" and ks == 3 and ke == 4:
                split_at = new_full.find(b"function mainTableStart")
                # Back up to line boundary
                ln_start = new_full.rfind(b"<@>", 0, split_at)
                if ln_start > 0:
                    ln_start = new_full.rfind(b"\n", 0, ln_start) + 1
                head_part = new_full[:ln_start]
                tail_part = new_full[ln_start:]
                chunk_raws[ks][m_hdr.start():] = head_part
                next_m = re.search(rb"\d+<@>&\*#@", chunk_raws[ke])
                chunk_raws[ke] = bytearray(lang_hdr + tail_part + bytes(chunk_raws[ke][next_m.start():]))
                dirty.add(ks)
                dirty.add(ke)
                continue
            if fn == "login.htm" and ks == 17 and ke == 18:
                split_at = new_full.find(b"function hex_md5")
                ln_start = new_full.rfind(b"\n", 0, split_at) + 1
                head_part = new_full[:ln_start]
                tail_part = new_full[ln_start:]
                chunk_raws[ks][m_hdr.start():] = head_part
                next_m = re.search(rb"\d+<@>&\*#@", chunk_raws[ke])
                chunk_raws[ke] = bytearray(lang_hdr + tail_part + bytes(chunk_raws[ke][next_m.start():]))
                dirty.add(ks)
                dirty.add(ke)
                continue
            # Put full new file at m_hdr.start()..end of chunk ks
            chunk_raws[ks][m_hdr.start():] = new_full
            dirty.add(ks)
            # Remove leftover tail from middle chunks (if any) and start of chunk ke
            for mid in range(ks + 1, ke):
                chunk_raws[mid] = bytearray(lang_hdr)
                dirty.add(mid)
            # In chunk ke, remove bytes right after lang_hdr up to the next file header (&*#@...)!
            next_m = re.search(rb"\d+<@>&\*#@", chunk_raws[ke])
            assert next_m, f"Next file header not found in chunk {ke} after {fn}"
            assert chunk_raws[ke].startswith(lang_hdr)
            chunk_raws[ke] = bytearray(lang_hdr + bytes(chunk_raws[ke][next_m.start():]))
            dirty.add(ke)

    # 5. Compress each dirty chunk & verify exact slot fit + keep unmodified chunks untouched!
    print("\n=== Slot-by-slot repack ===")
    out_stream1 = bytearray()
    overflows = []
    for k in range(28):
        off, slot_sz, stock_comp, stock_raw = slots[k]
        flash_addr = 0x9FC10040 + off
        if k not in dirty:
            out_stream1 += stock_comp
            continue
        raw_c = bytes(chunk_raws[k])
        comp_c = compress_lzma_chunk(raw_c)
        free_b = slot_sz - len(comp_c)
        print(f"  Chunk {k:2d} @ 0x{flash_addr:08x}: raw={len(raw_c):5d} B (max 32758) -> comp={len(comp_c):5d} / {slot_sz:5d} B (free={free_b:+d} B)")
        if free_b < 0:
            overflows.append((k, -free_b))
            out_stream1 += comp_c[:slot_sz]
        else:
            out_stream1 += comp_c + (b"\x00" * free_b)

    if overflows:
        raise RuntimeError(f"Overflowed chunks: {overflows}")

    assert len(out_stream1) == si["web_len"]

    # 6. Verify EVERY file in our new image stays in its EXACT stock chunk index!
    print("\n=== Verifying all 90 files stay in their exact stock chunk ===")
    mismatches = 0
    for k in range(28):
        raw_k = bytes(chunk_raws[k])
        for m in hdr_re.finditer(raw_k):
            fn = m.group(2).decode("ascii")
            exp_k = file_chunk_info[fn][0]
            if k != exp_k:
                print(f"  MISMATCH: {fn} is in chunk {k}, expected {exp_k}")
                mismatches += 1
    # Verify count of all headers
    found_fns = set()
    for k in range(28):
        for m in hdr_re.finditer(bytes(chunk_raws[k])):
            found_fns.add(m.group(2).decode("ascii"))
    missing = set(file_chunk_info.keys()) - found_fns
    assert not missing, f"Missing files: {missing}"
    assert mismatches == 0, f"{mismatches} chunk index mismatches!"
    print(f"  [OK] ALL {len(found_fns)} / 90 files verified in their EXACT stock chunk!")

    # 7. Rebuild image with exact stock size & updated RFC 1071 checksum
    payload = bytes(out_stream1) + stream2
    assert len(payload) == si["payload_len"] and len(payload) % 2 == 0
    csum = fw_tool.inet16_checksum(payload)

    hdr = bytearray(stock[:0x47])
    struct.pack_into(">I", hdr, 0x0F, len(payload))
    struct.pack_into(">H", hdr, 0x17, csum)
    struct.pack_into(">I", hdr, 0x3F, len(out_stream1))

    out_bytes = bytes(hdr) + payload
    assert len(out_bytes) == len(stock)
    open(OUT_IMG, "wb").write(out_bytes)

    # 8. Final sanity check: decompress EVERY chunk via standard FORMAT_ALONE
    for k in range(28):
        off, slot_sz, _, _ = slots[k]
        d = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
        out_r = d.decompress(out_bytes[0x47 + off : 0x47 + off + slot_sz])
        assert out_r.startswith(lang_hdr), f"Chunk {k} missing lang header!"
        assert out_r == bytes(chunk_raws[k]), f"Chunk {k} round-trip mismatch!"
    print(f"\n[OK] Wrote {OUT_IMG} ({len(out_bytes)} B == EXACT stock size {len(stock)} B!)")
    print(f"[OK] Stream 2 untouched at EXACT stock offset 0x{0xBD010040 + len(out_stream1):08x}")
    print(f"[OK] Checksum16: 0x{csum:04x} (RFC 1071 verified)")
    print(f"[OK] All 28 chunks independently decompressed & verified!")


if __name__ == "__main__":
    main()
