# OpenBox 600M — Modern Dark-Mode UI Firmware for D-Link DIR-600M Rev. C1

A drop-in, zero-dependency, **dark-mode Web UI overhaul** and **reverse-engineered firmware toolkit** for the **D-Link DIR-600M Rev. C1** (`AP699E9N.BW6-4`, V3.08 base).

> **Note:** This repo includes the prebuilt custom image ([`DIR-600M-C1-DarkUI.img`](DIR-600M-C1-DarkUI.img)), custom UI assets, tooling, and documentation. It intentionally does **not** include personal flash backups (`backup/`) or the unmodified vendor stock image (`DIR-600M C1.img`).

---

## Screenshots

*(Captured from `preview.py` using placeholder mock data — zero personal device info.)*

### Login
![OpenBox 600M dark login card](docs/screenshots/login.png)

### System Status
![OpenBox 600M status dashboard with KPI cards](docs/screenshots/status.png)

### LAN Setup & 1-Click DNS Presets
![LAN DHCP settings with Cloudflare, AdGuard, Quad9, and Google DNS presets](docs/screenshots/lan-dns.png)

### Interface Statistics (Inline SVG Chart)
![Inline SVG RX/TX traffic chart and interface statistics table](docs/screenshots/stats.png)

### Active DHCP Clients
![DHCP clients page with KPIs and live search filter](docs/screenshots/dhcp-clients.png)

---

## Features
* **Modern dark-mode shell** (no external CDNs — works fully offline) across all core and legacy stock pages.
* **Faster on single-client HTTP (`CONFIG_HTTP_MAINTAIN_ONLY_ONE_CLIENT=y`):** Removed the random-query `*help.htm?rnd=...` extra script load and the `300 ms` blank-page hide delay.
* **1-Click DNS Presets** injected on both **`lan.htm`** and **`wan.htm`**:
  * **Cloudflare** (`1.1.1.1` / `1.0.0.1`)
  * **AdGuard** (`94.140.14.14` / `94.140.15.15` — DNS ad/tracker blocking)
  * **Quad9** (`9.9.9.9` / `149.112.112.112` — malware blocking)
  * **Google** (`8.8.8.8` / `8.8.4.4`)
* **Upgraded core pages:**
  * `login.htm` — Dark card, `Show`/`Hide` password toggle, fixed double-MD5 hashing bug on retry.
  * `status.htm` — KPI cards, unhidden DNS Status, WAN status badges.
  * `dhcptbl.htm` — Client count KPIs + live hostname/IP/MAC search filter.
  * `stats.htm` — Inline zero-dependency SVG RX/TX traffic bar chart (handles `LAN1` `rowspan="4"` as `LAN1-4`).
  * `version.htm` — Rebuilt in full dark mode (no legacy `#757575` grey styling or GIFs).
  * `routetbl.htm` — Wrapped in the main app shell (no legacy popup).
  * `ddns.htm` — Fixed stock `<title>` typo and added CGNAT note.
* **Cleaner navigation & rebranding:** Rebranded main UI to **OpenBox 600M**, fixed `MAC Filter` sidebar highlighting (`GetSidepos()` URL-first match), removed dead `Guest Wi-Fi` (`form2WlanGuestSetup.cgi` absent in core) and empty `System Log` (`xsyslogtable` unpopulated on stock).
* **Legacy table compatibility:** `!important` dark overrides prevent inline `bgcolor="#b7b7b7"` / `#C0C0C0` row leaks.

---

## Verified Hardware (`DIR-600M Rev. C1`)
Confirmed physically **and** via embedded `config.func` in Stream 2 (`rsdk-1.5.7` proprietary RTOS — **not** Linux/eCos, **not** 4 MB / 32 MB):

| Component | Part | Spec |
| :--- | :--- | :--- |
| **SoC** | `RTL8196E` | Realtek Lexra/MIPS BE (~380 MHz), 5-port 10/100 switch |
| **Wi-Fi** | `RTL8188ER` | PCIe (`10ec:8179`), 2.4 GHz 1×1 802.11b/g/n |
| **RAM** | `EM638165TS-6G` | EtronTech 64 Mbit (**8 MB**) SDRAM, TSOP-54, 3.3V |
| **Flash** | `GD25Q16B` (`25Q16BSIG`) | GigaDevice 16 Mbit (**2 MB**) SPI NOR, SOIC-8, 3.3V |

### 2 MB Flash Partition Map (`0xBFC00000–0xBFFFFF`)
| Flash Address | Offset | Size | Contents |
| :--- | :--- | :--- | :--- |
| `0xBFC00000` | `0x000000` | `40 KB` | Realtek `bootcode` (2013.03.21 v0.3) |
| `0xBFC0A000` | `0x00A000` | `8 KB` | HW config (RF calibration, MACs — LZSS XML) |
| `0xBFC0C000` | `0x00C000` | `8 KB` | SW default config (LZSS XML) |
| `0xBFC10000` | `0x010000` | `~1.24 MB` | Firmware payload (`imgHdr` + Stream 1 + Stream 2) |
| `0xBFD40000` | `0x140000` | `~736 KB` | Unused flash region |
| `0xBFDF8000` | `0x1F8000` | `32 KB` | SW runtime config (LZSS XML) |

---

## Firmware Format & Key Discoveries
* **`DIR600M` Upload Header (`0x00–0x46`, 71 bytes):**
  * `0x00–0x06`: `"DIR600M"` (7-byte upload magic, stripped when flashed to `0xBFC10000`)
  * `0x07–0x0A`: `0xA0000003` (`imgHdr.key`)
  * `0x0B–0x0E`: `0x80000000` (SDRAM load address)
  * `0x0F–0x12`: `payload_len` (`file_size - 0x47`)
  * `0x13–0x16`: `0x802B81A8` (MIPS entry stub)
  * `0x17–0x18`: **RFC 1071 16-bit BE ones'-complement checksum** of `img[0x47:]` (`~fold16`)
  * `0x3F–0x42`: `0x0002B40C` (`177,164` B Stream 1 length)
  * `0x43–0x46`: `0xBFC10000` (flash base address)
* **Stream 1 (Web UI):** 28 concatenated LZMA1 chunks (`5D 00 00 80 00`, ≤ 32 KB uncompressed each), **each starting with `13<@>&&*&&en**&**\n`**.
* **Critical packing rule:** Stream 2 hardcodes all **28** Stream 1 chunk flash addresses (`0x9FC10040–0x9FC3AA79`) in `all_htm[0..27]` (`0x23DB1C`) and in the page table (`0x1880C4`). [`slot_pack.py`](slot_pack.py) surgically repacks modified chunks into their **exact stock compressed slots**, leaving Stream 2 untouched at `0xBD03B44C` and keeping total image size strictly equal to stock (`1,240,979` B).
* **Stream 2 (Core):** Single LZMA1 stream with non-standard `prop=0x6F` (`lc=3, lp=2, pb=2`, `2,871,384` B uncompressed).

---

## Flashing (DIR-600M Rev. C1 Only!)
> **Warning:** Only flash on **`DIR-600M` Rev. `C1`** (`AP699E9N.BW6-4_HW_V1.00`). Do **not** flash on `A1`, `B1`, `DIR-600M+`, `DIR-612`, or `DIR-615`. This device is EOL with no HTTPS/SSH/OpenWrt support — use behind a firewall or as an isolated AP/lab router.

* **Current release image:** [`DIR-600M-C1-DarkUI.img`](DIR-600M-C1-DarkUI.img) (`1,240,979` B, checksum `0xCBB3`)
  * **SHA-256:** `A59388409910335E1FF2714FCC184CD2036988EF53A5CBC53F6FEBCE00435CE1`
* **Normal upgrade (no soldering):** Connect via Ethernet → open `http://192.168.0.1/` → **Maintenance → Firmware Upgrade (`upload.htm`)** → upload `DIR-600M-C1-DarkUI.img` → hard refresh (`Ctrl+Shift+R`) after reboot.
* **No personal data included:** MAC addresses, RF calibration, WPS PIN, and settings live outside the `.img`.

---

## Toolkit & Recovery
* [`fw_tool.py`](fw_tool.py) — `verify` / `unpack` / `repack` Stream 1 and validate `DIR600M` header & RFC 1071 checksum.
* [`slot_pack.py`](slot_pack.py) — Exact 28-slot surgical packer preserving all `0x9FC1xxxx` addresses and untouched Stream 2 (`0xBD03B44C`).
* [`preview.py`](preview.py) — Local mock-VWS preview server (`http://127.0.0.1:8765/`).
* [`enter_realtek.py`](enter_realtek.py) — Catches the `<RealTek>` bootloader prompt over UART (`COM4` @ `115200`) by sending `ESC` every 10 ms on power-cycle, then closes the port so you can take over.
* [`uart_backup.ps1`](uart_backup.ps1) — Zero-desolder UART backup of the 4 unique flash regions (`bootcode`, `hwcfg`, `swdef`, `swcfg` — 88 KB total) via `AP#memory show`, verified against `AP#chksum`.
* [`esp32_spi_flasher/`](esp32_spi_flasher/esp32_spi_flasher.ino) + [`esp32_flash_tool.py`](esp32_flash_tool.py) — 3.3V **ESP32** SPI NOR flasher (`100 kHz`, `GPIO_DRIVE_CAP_0`, `WEL`/3×`WIP==0`, per-page readback verify, `id` / `dump-hdr` / `verify-fw` / `fix-fw` / `flash-fw` / `restore-full`). Any standard 3.3V ESP32 works — this repo uses an **AI-Thinker ESP32-CAM** simply because it's what I had on hand (with `MISO` moved off `IO4` to avoid its onboard flash LED; adjust the SPI pin defines for other boards).
* [`uno_spi_flasher/`](uno_spi_flasher/uno_spi_flasher.ino) — Alternative **Arduino Uno** sketch (requires 5V→3.3V Logic shifter or resistor dividers on `D10`/`D11`/`D13`).

### Rebuilding From Stock
1. Place your stock `DIR-600M C1.img` (V3.08) in the repo root.
2. Back up the original extracted UI to `webui_stock/`:
   ```bash
   python3 fw_tool.py unpack "DIR-600M C1.img" webui_stock
   ```
3. Run the slot-preserving packer:
   ```bash
   python3 slot_pack.py
   ```
   Verify all 28 slots fit (`free >= 0`), all 90 files stay in their exact stock chunk, and the image is `1,240,979` B.

---

## Limitations (Hardware Reality)
* **No OpenWrt / WireGuard / HTTPS / AdGuard Home locally:** 2 MB Flash / 8 MB RAM running a closed-source `rsdk-1.5.7` RTOS with Lexra CPU quirks and proprietary `RTL8188ER` drivers.
* For WireGuard or full modern DDNS behind CGNAT, run WireGuard/Tailscale or a DDNS updater on an upstream LAN device and use OpenBox 600M as your Wi-Fi AP/switch.
