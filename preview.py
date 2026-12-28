#!/usr/bin/env python3
"""Local browser preview server for modernized DIR-600M C1 webui/ (mocks VWS tags)."""
import http.server
import os
import re
import socketserver

UI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "webui")
PORT = 8765

MOCK_VWS = {
    "SendWebMetaStr": '<meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="pragma" content="no-cache">',
    "SendWebCssStr": (
        '<link rel="stylesheet" type="text/css" href="stylemain.css">\n'
        '<script type="text/javascript" src="util.js"></script>\n'
        '<script type="text/javascript" src="share.js"></script>\n'
        '<script type="text/javascript" src="menu.js"></script>\n'
    ),
    "WebShowModemName": 'var ModemVer="DIR-600M";',
    "WebShowHardwareVer": 'var HardwareVer="C1";',
    "WebShowFirmwareVer": 'var FirmwareVer="V3.08";',
    "WebGetCopyright": 'var copyrightInfo="Copyright &copy; 2008-2019 D-Link Systems, Inc.";',
    "WebShowCopyright": "Copyright &copy; 2008-2019 D-Link Systems, Inc.",
    "WebShowDefaultUsername": '"admin"',
    "otherUserLogState": "var otherUserLog=0;",
    "SendKeyCSRF": '"preview_csrf_token"',
    "WebShowWireless": "var wlan=1;",
    "WebShowSetupMenu": "var hiddenSetup=0;",
    "WebShowWirelessMenu": "var hiddenWireless=0;",
    "WebShowAdvMenu": "var hiddenAdvMenu=0;",
    "WebShowMaintainMenu": "var hiddenMaintain=0;",
    "WebShowStatMenu": "var hiddenStat=0;",
    "WebShowHelpMenu": "var hiddenHelp=1;",
    "WebShowPortmap": "var buildPortmap='1';",
    "WebShowCups": "var PrintServer=0;",
    "showWanStateTable": (
        "<tr><td class='mono'>eth1</td><td>DHCP</td><td class='mono'>192.168.1.42</td>"
        "<td class='mono'>192.168.1.1</td><td class='mono'>1.1.1.1</td>"
        "<td class='mono'>AA:BB:CC:11:22:33</td><td>Connected</td></tr>"
    ),
    "showWiredDhcpBindingX": (
        "<tr><td>desktop-lab</td><td class='mono'>192.168.0.101</td><td class='mono'>10:20:30:40:50:01</td></tr>"
        "<tr><td>rpi-wireguard</td><td class='mono'>192.168.0.102</td><td class='mono'>B8:27:EB:AA:BB:02</td></tr>"
    ),
    "showWirelessDhcpBindingX": (
        "<tr><td>pixel-9</td><td class='mono'>192.168.0.110</td><td class='mono'>DE:AD:BE:EF:00:11</td></tr>"
        "<tr><td>esp32-sensor</td><td class='mono'>192.168.0.115</td><td class='mono'>24:6F:28:12:34:56</td></tr>"
        "<tr><td>thinkpad-x1</td><td class='mono'>192.168.0.121</td><td class='mono'>54:EE:75:AB:CD:EF</td></tr>"
    ),
    "showItfLAN3LAN4": (
        "<tr class='form_label_row'><td class='mono'>LAN3</td><td>14280</td><td>0</td><td>0</td><td>28910</td><td>0</td><td>0</td></tr>"
        "<tr class='form_label_row'><td class='mono'>LAN4</td><td>9120</td><td>0</td><td>0</td><td>12040</td><td>0</td><td>0</td></tr>"
    ),
    "showItfStatsTable": (
        "<tr class='form_label_row'><td class='mono'>WAN</td><td>184210</td><td>2</td><td>0</td><td>98340</td><td>0</td><td>1</td></tr>"
        "<tr class='form_label_row'><td class='mono'>WLAN0</td><td>74320</td><td>5</td><td>3</td><td>112500</td><td>0</td><td>0</td></tr>"
    ),
    "xscrnModel0": "DIR-600M",
    "xscrnSysUpTime": "3d 14h 22m 08s",
    "showNtpLocalTimeHttp": "2026-12-26 22:15:00",
    "xscrnLanIPAddr": "192.168.0.1",
    "xscrnLanSubnetMask": "255.255.255.0",
    "xscrnDhcpdMode": "<option value='0'>None</option><option value='2' selected>DHCP Server</option>",
    "xscrnDhcpdHostStartIp": "192.168.0.100",
    "xscrnDhcpdHostEndIp": "192.168.0.200",
    "xscrnDhcpdLease": "1440",
    "xscrnDhcpdDomain": "home.lab",
    "xscrnDhcpddns1": "1.1.1.1",
    "xscrnDhcpddns2": "1.0.0.1",
    "xscrnShowDhcpSServer": "Enabled",
    "xscrnMacAddress": "AA:BB:CC:11:22:30",
    "xscrnShowDnsMode": "Manual",
    "xscrnShowDnsServers": "1.1.1.1, 9.9.9.9",
    "xscrnShowWlanState": "Enabled",
    "xscrnShowWlanMode": "802.11b/g/n",
    "xscrnShowWlanSSID": "DIR600M-DarkLab",
    "xscrnShowWlanEnc": "WPA2-PSK (AES)",
    "xscrnShowWlanChan": "6",
    "xscrnShowWlanBSSID": "Enabled",
    "xscrnShowWlanWPS": "Disabled",
    "xscrnShowWlanRepeaterStatus": "Disabled",
    "xscrnShowLanItfStatsRxPkt": "<td>42150</td>",
    "xscrnShowLanItfStatsRxErr": "<td>0</td>",
    "xscrnShowLanItfStatsRxDrop": "<td>0</td>",
    "xscrnShowLanItfStatsTxPkt": "<td>61080</td>",
    "xscrnShowLanItfStatsTxErr": "<td>0</td>",
    "xscrnShowLanItfStatsTxDrop": "<td>0</td>",
    "xsyslogtable": (
        "[00:00:01] [Notice] System booted (DIR-600M C1 V3.08)\n"
        "[00:00:04] [Wireless] RTL8188E radio up on channel 6\n"
        "[00:00:06] [DHCP] Assigned 192.168.0.102 to rpi-wireguard (B8:27:EB:AA:BB:02)\n"
        "[00:00:09] [PPPoE] WAN link up via eth1\n"
        "[00:01:12] [Firewall] Dropped unsolicited inbound TCP/23\n"
        "[00:02:44] [Error] NTP sync retry 1 timeout\n"
        "[00:02:47] [Notice] NTP synchronized\n"
    ),
    "scrnTracerouteInterf": "<select name='interface'><option value='br0'>br0 (LAN)</option><option value='eth1'>eth1 (WAN)</option></select>",
    "scrnTracerouteButtons": "<input type='submit' value='Start Traceroute'>",
}

VWS_FUNC_RE = re.compile(r"<VWS_FUNCTION\s+\([^)]*\)\s*([A-Za-z_]\w*)\s*\([^)]*\)\s*;?>")
VWS_SCRN_RE = re.compile(r"<VWS_SCREEN\s+\([^)]*\)\s*([A-Za-z_]\w*)\s*\[[^\]]*\]\s*;?>")


def render_vws(raw: bytes) -> bytes:
    txt = raw.decode("utf-8", errors="replace")
    txt = VWS_FUNC_RE.sub(lambda m: MOCK_VWS.get(m.group(1), ""), txt)
    txt = VWS_SCRN_RE.sub(lambda m: MOCK_VWS.get(m.group(1), ""), txt)
    return txt.encode("utf-8")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=UI_DIR, **kwargs)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/":
            self.send_response(302)
            self.send_header("Location", "/status.htm")
            self.end_headers()
            return
        fp = os.path.join(UI_DIR, path.lstrip("/"))
        if os.path.isfile(fp) and fp.endswith((".htm", ".html", ".js")):
            raw = open(fp, "rb").read()
            out = render_vws(raw)
            ctype = "application/javascript; charset=utf-8" if fp.endswith(".js") else "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
            return
        return super().do_GET()

    def do_POST(self):
        self.send_response(302)
        self.send_header("Location", "/status.htm")
        self.end_headers()

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
        print(f"Preview ready at http://127.0.0.1:{PORT}/ (login: /login.htm)")
        httpd.serve_forever()
