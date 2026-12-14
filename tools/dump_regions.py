#!/usr/bin/env python3
"""Generate human-readable MIPS16e assembly & hexdump excerpts of all 9 patched hook sites."""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mips16_disasm as dis  # noqa: E402

BASE = 0x86000000

SYMBOLS = {
    0x86000700: "Helper_PopupKeyHook",
    0x86000740: "Helper_InstantInputSelect",
    0x860007C4: "Helper_KeyPreProcessHook",
    0x86000800: "Helper_SafeNoSigTimer5",
    0x86000824: "Helper_OsdEventFilter",
    0x86000860: "Helper_RefreshMenuTimeout",
    0x86000880: "Helper_InstantPowerOffCheck",
    0x86033DD0: "UserInterfaceInstantKeyCheck",
    0x86043398: "RTDKeyPowerKeyAllowCheck",
    0x86043D58: "OsdDispEventProc",
}

REGIONS = [
    (
        0x000700,
        0x000900,
        "Region 1: Executable .text Code Cave (0x86000700..0x86000900)\n"
        "Stock: 512 bytes of unused 0xFF padding between boot vectors and main .text.\n"
        "Patched: 7 MIPS16e O32-compliant helper routines (506 bytes).",
    ),
    (
        0x033DD0,
        0x033DE0,
        "Region 2: UserInterfaceInstantKeyCheck (0x86033DD0..0x86033DE0)\n"
        "Stock: Only wakes monitor when PowerStatus == 3 (_POWER_STATUS_SAVING).\n"
        "Patched: Trampoline to Helper_InstantInputSelect — opens standalone Input Select\n"
        "(ucOsdEventMsg = 12, usOsdState = 216) immediately whenever ActiveRegionCount == 0.",
    ),
    (
        0x043318,
        0x043326,
        "Region 2b: RTDKeyPowerKeyProc Power-Off Allow Check (0x86043318..0x86043326)\n"
        "Stock: Calls RTDKeyPowerKeyAllowCheck (0x86043398), which blocks the Power button\n"
        "for ~5s during NO SIGNAL (0xFFF1) / banners (0xFFF0) and forces a 2-press\n"
        "'Power: Turn Off' confirmation dialog (usOsdState == 245, 10s Timer 54).\n"
        "Patched: Calls Helper_InstantPowerOffCheck — 1st press immediately disables OSD,\n"
        "blanks OLED D-Domain to (0,0,0), and enters standby/OLED Pixel Cleaning (0ms).",
    ),
    (
        0x043D58,
        0x043D70,
        "Region 3: OsdDispEventProc Entry (0x86043D58..0x86043D70)\n"
        "Stock: Processes background NO SIGNAL / power-saving OSD events unconditionally.\n"
        "Patched: Calls Helper_OsdEventFilter at 0x86043D64 to drop background events\n"
        "while OLED power-off ([0xA01031E0] != 0) or Input Select (216..241) is active.",
    ),
    (
        0x04466C,
        0x0446A8,
        "Region 3b: ModeState 0 Power-On ROG Boot Logo Gate (0x8604466C..0x860446A8)\n"
        "Stock: Calls OsdDispShowLogo (0x86031074), sets [0xA01030C0] |= 1, and arms Timer 3\n"
        "(3000/5000 ms), stalling ModeState 1 -> 2 video search for 3-5 seconds on power-on.\n"
        "Patched: Unconditional branch at 0x86044678 (b 0x860446a6) skips boot logo hold (0ms).",
    ),
    (
        0x044736,
        0x044744,
        "Region 4a: RTDKeyMessageProc Popup Check (0x86044736..0x86044744)\n"
        "Stock: Reads usOsdState; during 0xFFF0 ('DisplayPort' banner) or 0xFFF1\n"
        "('DisplayPort NO SIGNAL' 5s popup), button presses fail all menu checks and get dropped.\n"
        "Patched: Calls Helper_PopupKeyHook at 0x8604473A — on any button press, immediately\n"
        "calls OsdDisableOsd(), cancels popup timers 11 & 12, and dispatches the key in the same tick.",
    ),
    (
        0x0447E6,
        0x0447F0,
        "Region 4b: RTDKeyMessageProc ModeState 2 Timer 5 Re-arm (0x860447E6..0x860447F0)\n"
        "Stock: Unconditionally re-arms Timer 5 (NO SIGNAL banner trigger) during port scan.\n"
        "Patched: Calls Helper_SafeNoSigTimer5 at 0x860447EA to skip Timer 5 while Input Select is open.",
    ),
    (
        0x044A72,
        0x044AA4,
        "Region 5: RTDKeyMessageProc ModeState 3 ('NO SIGNAL') Handler (0x86044A72..0x86044AA4)\n"
        "Stock: sltiu v1, 217 treats usOsdState == 216 (Input Select root) as < 217 and resets OSD.\n"
        "Patched: Lowered threshold at 0x86044A78 from 217 -> 214 so Input Select stays open,\n"
        "and hooked Timer 5 re-arm at 0x86044A9E via Helper_SafeNoSigTimer5.",
    ),
    (
        0x044D5C,
        0x044D66,
        "Region 6a: KeyPreProcess Hook Site (0x86044D5C..0x86044D66)\n"
        "Stock: Calls KeyPreProcess (0x8600BCE4), which only opens Main OSD when video is active.\n"
        "Patched: Calls Helper_KeyPreProcessHook (routes idle key press with 0 active video\n"
        "straight to Helper_InstantInputSelect).",
    ),
    (
        0x044DF6,
        0x044E24,
        "Region 6b: OSD Menu Timeout Refresh & ModeState Guard (0x86044DF6..0x86044E24)\n"
        "Stock: Blocks directional/enter keys for Input Select when ModeState != 4.\n"
        "Patched: Calls Helper_RefreshMenuTimeout at 0x86044DFA, widens state range to 216..241,\n"
        "and removes the ModeState == 4 restriction at 0x86044E18.",
    ),
]


def crc8_realtek(fw_bytes):
    buf = bytearray(fw_bytes)
    buf[-1] = 0xFF
    tbl = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = ((c << 1) ^ 0x07) & 0xFF if (c & 0x80) else ((c << 1) & 0xFF)
        tbl.append(c)
    crc = 0
    for b in buf:
        crc = tbl[crc ^ b]
    return crc


def hexdump_slice(fw, start, end):
    lines = []
    for off in range(start, end, 16):
        chunk = fw[off:min(off + 16, end)]
        hex_part = " ".join(f"{b:02x}" for b in chunk)
        ascii_part = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)
        lines.append(f"0x{BASE + off:08x} (+0x{off:06x}): {hex_part:<47}  |{ascii_part}|")
    return "\n".join(lines)


def main():
    fw_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "firmware", "PG32UCDM.bin")
    disasm_dir = os.path.join(ROOT, "disasm")
    os.makedirs(disasm_dir, exist_ok=True)

    with open(fw_path, "rb") as f:
        fw = f.read()

    sha256 = hashlib.sha256(fw).hexdigest()
    stored_crc = fw[0x1EFFFF]
    calc_crc = crc8_realtek(fw)
    ver_hdr = fw[0x00F800:0x00F810]

    asm_out = [
        "; =============================================================================",
        "; ASUS ROG Swift OLED PG32UCDM — Firmware MCM112 Hook-Site Excerpts (MIPS16e)",
        f"; Image size: {len(fw)} bytes (0x{len(fw):06X})",
        f"; SHA-256   : {sha256}",
        f"; Header    : {ver_hdr!r} @ 0x00F800",
        f"; CRC-8     : stored=0x{stored_crc:02X}, hardware_computed=0x{calc_crc:02X} @ 0x1EFFFF",
        "; =============================================================================",
        "",
    ]

    hex_out = [
        "# =============================================================================",
        "# ASUS ROG Swift OLED PG32UCDM — MCM112 Hexdump Excerpts of Hook Sites & CRC-8",
        f"# SHA-256 : {sha256}",
        f"# CRC-8   : stored=0x{stored_crc:02X}, hardware_computed=0x{calc_crc:02X} @ 0x1EFFFF",
        "# =============================================================================",
        "",
    ]

    for start, end, title in REGIONS:
        hdr = "\n".join(f"; {line}" for line in title.splitlines())
        asm_out.append("; -----------------------------------------------------------------------------")
        asm_out.append(hdr)
        asm_out.append("; -----------------------------------------------------------------------------")
        active_syms = {
            k: v for k, v in SYMBOLS.items()
            if not (0x86000700 <= k < 0x86000900 and fw[k - BASE:k - BASE + 2] == b"\xff\xff")
        }
        asm_out.append(dis.disasm_range(fw, start, end, BASE, symbols=active_syms))
        asm_out.append("")

        hex_out.append("# -----------------------------------------------------------------------------")
        hex_out.append("\n".join(f"# {line}" for line in title.splitlines()))
        hex_out.append("# -----------------------------------------------------------------------------")
        hex_out.append(hexdump_slice(fw, start, end))
        hex_out.append("")

    hex_out.append("# -----------------------------------------------------------------------------")
    hex_out.append("# Firmware Version Header (0x00F800) & Hardware CRC-8 Byte (0x1EFFFF)")
    hex_out.append("# -----------------------------------------------------------------------------")
    hex_out.append(hexdump_slice(fw, 0x00F800, 0x00F810))
    hex_out.append(hexdump_slice(fw, 0x1EFFF0, 0x1F0000))
    hex_out.append("")

    asm_path = os.path.join(disasm_dir, "patched_regions.asm")
    hex_path = os.path.join(disasm_dir, "hexdump_regions.txt")
    with open(asm_path, "w", encoding="utf-8") as f:
        f.write("\n".join(asm_out))
    with open(hex_path, "w", encoding="utf-8") as f:
        f.write("\n".join(hex_out))
    print(f"Generated {asm_path} and {hex_path} (CRC-8=0x{stored_crc:02X})")


if __name__ == "__main__":
    main()
