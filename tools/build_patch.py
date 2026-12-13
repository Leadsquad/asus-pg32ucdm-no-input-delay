#!/usr/bin/env python3
"""
ASUS ROG Swift OLED PG32UCDM (Firmware MCM112) — 0ms No-Signal / Source-Banner Input Patch

Eliminates the ~5-second button/joystick lockout during:
  - "DisplayPort NO SIGNAL" / "HDMI NO SIGNAL" popups (usOsdState == 0xFFF1)
  - Input source info banners ("DisplayPort" / "HDMI", usOsdState == 0xFFF0)
  - Background port scanning / source switching without active video (ModeState 2 & 3)

No proprietary firmware bytes are distributed in this script. Download the official
ASUS PG32UCDM MCM112 firmware package from ASUS Support and pass PG32UCDM.bin as input.

Usage:
  python3 tools/build_patch.py <input_stock_PG32UCDM.bin> <output_patched_PG32UCDM.bin>
  python3 tools/build_patch.py --verify <PG32UCDM.bin>
"""
import argparse
import hashlib
import os
import struct
import sys

FIRMWARE_SIZE = 0x1F0000  # 2,031,616 bytes (31 x 64 KB User Code Bank)

# Official ASUS PG32UCDM MCM112 stock SHA-256 digests:
STOCK_USB_SHA256 = "b947c99c13f884091b63d6270f9f9f356494f7d7723fe04c732a2f8a6078227d"  # USBFlashDriveUpdate/PG32UCDM.bin (CRC-8 = 0x3E)
STOCK_ISP_SHA256 = "230146a50785c86aef0aaf64584518a06f499a4f0c9f61760e694c1b5c7d1f8c"  # OneKeyUpdate ASUS_PG32UCDM_Project.bin (last byte = 0xFF)
PATCHED_USB_SHA256 = "6f0836809f9b5ca6ad71482295d60babc9c236a7b7d6386cb9fb92a15fd00d24"

EXPECTED_VERSION_HEADER = b"MCM112\xffPG32UCDM\xff"

# MIPS16e 3-bit register indices:
# 0=s0($16), 1=s1($17), 2=v0($2), 3=v1($3), 4=a0($4), 5=a1($5), 6=a2($6), 7=a3($7)
S0, S1, V0, V1, A0, A1, A2, A3 = 0, 1, 2, 3, 4, 5, 6, 7
R_RA = 31
R_S1 = 17
R_V1 = 3


def hw(val):
    return struct.pack("<H", val & 0xFFFF)


def encode_jal(target_vaddr):
    assert (target_vaddr & 0xF0000003) == 0x80000000, hex(target_vaddr)
    imm26 = (target_vaddr >> 2) & 0x03FFFFFF
    imm25_21 = (imm26 >> 21) & 0x1F
    imm20_16 = (imm26 >> 16) & 0x1F
    imm15_0 = imm26 & 0xFFFF
    hw1 = 0x1800 | (imm20_16 << 5) | imm25_21
    return hw(hw1) + hw(imm15_0)


def encode_ext(imm16):
    imm16 &= 0xFFFF
    imm15_11 = (imm16 >> 11) & 0x1F
    imm10_5 = (imm16 >> 5) & 0x3F
    return hw(0xF000 | (imm10_5 << 5) | imm15_11)


def encode_nop():
    return hw(0x6500)


def encode_li(rx, imm):
    assert 0 <= imm <= 0xFFFF
    if imm <= 0xFF:
        return hw(0x6800 | (rx << 8) | imm)
    return encode_ext(imm) + hw(0x6800 | (rx << 8) | (imm & 0x1F))


def encode_lui(rx, imm16):
    imm16 &= 0xFFFF
    return encode_ext(imm16) + hw(0x6820 | (rx << 8) | (imm16 & 0x1F))


def encode_addiu8(rx, imm):
    if -128 <= imm <= 127:
        return hw(0x4800 | (rx << 8) | (imm & 0xFF))
    assert -32768 <= imm <= 32767
    imm16 = imm & 0xFFFF
    return encode_ext(imm16) + hw(0x4800 | (rx << 8) | (imm16 & 0x1F))


def encode_la_mips16(rx, vaddr, set_isa_bit=True):
    """Load 32-bit address into rx using LUI + signed-16 ADDIU, compensating for sign extension."""
    target = (vaddr | 1) if set_isa_bit else vaddr
    lo = target & 0xFFFF
    if lo >= 0x8000:
        lo -= 0x10000
    hi = ((target - lo) >> 16) & 0xFFFF
    reconstructed = ((hi << 16) + lo) & 0xFFFFFFFF
    assert reconstructed == target, f"LA mismatch: got 0x{reconstructed:08x}, expected 0x{target:08x}"
    return encode_lui(rx, hi) + encode_addiu8(rx, lo)


def encode_addiu_sp(imm):
    assert imm % 8 == 0 and -128 <= (imm // 8) <= 127
    return hw(0x6300 | ((imm // 8) & 0xFF))


def encode_sw_ra_sp(offset):
    assert offset % 4 == 0 and 0 <= (offset // 4) <= 0xFF
    return hw(0x6200 | (offset // 4))


def encode_sw_sp(rx, offset):
    assert offset % 4 == 0 and 0 <= (offset // 4) <= 0xFF
    return hw(0xD000 | (rx << 8) | (offset // 4))


def encode_lw_sp(rx, offset):
    assert offset % 4 == 0 and 0 <= (offset // 4) <= 0xFF
    return hw(0x9000 | (rx << 8) | (offset // 4))


def encode_lbu(ry, offset, rx):
    if 0 <= offset <= 0x1F:
        return hw(0xA000 | (rx << 8) | (ry << 5) | offset)
    assert -32768 <= offset <= 32767
    return encode_ext(offset) + hw(0xA000 | (rx << 8) | (ry << 5) | (offset & 0x1F))


def encode_lhu(ry, offset, rx):
    if offset % 2 == 0 and 0 <= (offset // 2) <= 0x1F:
        return hw(0xA800 | (rx << 8) | (ry << 5) | (offset // 2))
    assert -32768 <= offset <= 32767
    return encode_ext(offset) + hw(0xA800 | (rx << 8) | (ry << 5) | (offset & 0x1F))


def encode_sb(ry, offset, rx):
    if 0 <= offset <= 0x1F:
        return hw(0xC000 | (rx << 8) | (ry << 5) | offset)
    assert -32768 <= offset <= 32767
    return encode_ext(offset) + hw(0xC000 | (rx << 8) | (ry << 5) | (offset & 0x1F))


def encode_subu(rz, rx, ry):
    return hw(0xE003 | (rx << 8) | (ry << 5) | (rz << 2))


def encode_and(rx, ry):
    return hw(0xE80C | (rx << 8) | (ry << 5))


def encode_or(rx, ry):
    return hw(0xE80D | (rx << 8) | (ry << 5))


def encode_neg(rx, ry):
    return hw(0xE80B | (rx << 8) | (ry << 5))


def encode_sltiu(rx, imm):
    if 0 <= imm <= 0xFF:
        return hw(0x5800 | (rx << 8) | imm)
    return encode_ext(imm) + hw(0x5800 | (rx << 8) | (imm & 0x1F))


def encode_cmpi(rx, imm):
    if 0 <= imm <= 0xFF:
        return hw(0x7000 | (rx << 8) | imm)
    return encode_ext(imm) + hw(0x7000 | (rx << 8) | (imm & 0x1F))


def encode_move_32_r(r32, ry):
    return hw(0x6500 | ((r32 & 7) << 5) | (((r32 >> 3) & 3) << 3) | ry)


def encode_move_r_32(ry, r32):
    return hw(0x6700 | (ry << 5) | (r32 & 0x1F))


def encode_jr_ra():
    return hw(0xE820)


def encode_jr(rx):
    return hw(0xE800 | (rx << 8))


def encode_b(offset_bytes):
    assert offset_bytes % 2 == 0
    imm = offset_bytes // 2
    assert -1024 <= imm <= 1023
    return hw(0x1000 | (imm & 0x7FF))


def encode_beqz(rx, offset_bytes):
    assert offset_bytes % 2 == 0
    imm = offset_bytes // 2
    assert -128 <= imm <= 127
    return hw(0x2000 | (rx << 8) | (imm & 0xFF))


def encode_bnez(rx, offset_bytes):
    assert offset_bytes % 2 == 0
    imm = offset_bytes // 2
    assert -128 <= imm <= 127
    return hw(0x2800 | (rx << 8) | (imm & 0xFF))


def encode_bteqz(offset_bytes):
    assert offset_bytes % 2 == 0
    imm = offset_bytes // 2
    assert -128 <= imm <= 127
    return hw(0x6000 | (imm & 0xFF))


def encode_btnez(offset_bytes):
    assert offset_bytes % 2 == 0
    imm = offset_bytes // 2
    assert -128 <= imm <= 127
    return hw(0x6100 | (imm & 0xFF))


class Assembler:
    def __init__(self, base_vaddr):
        self.base = base_vaddr
        self.buf = bytearray()
        self.labels = {}
        self.fixups = []

    @property
    def pc(self):
        return self.base + len(self.buf)

    def align4(self):
        if len(self.buf) % 4 != 0:
            self.emit(encode_nop())

    def label(self, name):
        self.labels[name] = self.pc

    def emit(self, b):
        self.buf.extend(b)

    def branch(self, kind, label, rx=None):
        pos = len(self.buf)
        self.fixups.append((pos, kind, rx, label))
        self.buf.extend(b"\x00\x00")

    def finalize(self):
        for pos, kind, rx, label in self.fixups:
            target = self.labels[label]
            pc_next = self.base + pos + 2
            off = target - pc_next
            if kind == "b":
                ins = encode_b(off)
            elif kind == "beqz":
                ins = encode_beqz(rx, off)
            elif kind == "bnez":
                ins = encode_bnez(rx, off)
            elif kind == "bteqz":
                ins = encode_bteqz(off)
            elif kind == "btnez":
                ins = encode_btnez(off)
            else:
                raise ValueError(kind)
            self.buf[pos:pos + 2] = ins
        return bytes(self.buf)


def build_helpers():
    a = Assembler(0x86000700)

    # 1. Helper_PopupKeyHook (0x86000700)
    a.label("Helper_PopupKeyHook")
    a.emit(encode_lhu(V0, 4, S0))
    a.emit(encode_li(A0, 0xFFF0))
    a.emit(encode_subu(A0, V0, A0))
    a.emit(encode_sltiu(A0, 3))
    a.branch("bteqz", "popup_done")

    a.emit(encode_addiu_sp(-24))
    a.emit(encode_sw_ra_sp(20))
    a.emit(encode_sw_sp(S1, 16))
    a.emit(encode_move_r_32(S1, R_V1))
    a.emit(encode_jal(0x86020F6C))  # OsdDisableOsd()
    a.emit(encode_li(A0, 11))
    a.emit(encode_jal(0x8611D370))  # CancelTimerEvent(11)
    a.emit(encode_li(A0, 12))
    a.emit(encode_jal(0x8611D370))  # CancelTimerEvent(12)
    a.emit(encode_move_r_32(V1, R_S1))
    a.emit(encode_lw_sp(S1, 16))
    a.emit(encode_lw_sp(A3, 20))
    a.emit(encode_move_32_r(R_RA, A3))
    a.emit(encode_addiu_sp(24))
    a.emit(encode_lhu(V0, 4, S0))
    a.emit(encode_li(A1, 0xFF))

    a.label("popup_done")
    a.branch("bnez", "popup_key_nonzero", V1)
    a.emit(encode_jr_ra())

    a.label("popup_key_nonzero")
    a.emit(encode_la_mips16(A0, 0x86044D06))
    a.emit(encode_jr(A0))

    # 2. Helper_InstantInputSelect (0x86000740)
    a.align4()
    a.label("Helper_InstantInputSelect")
    a.emit(encode_addiu_sp(-24))
    a.emit(encode_sw_ra_sp(20))
    a.emit(encode_sw_sp(S0, 16))

    a.emit(encode_li(A0, 4))
    a.emit(encode_jal(0x86106D9C))  # SysRegionGetDisplayStateCount(4 = ACTIVE)
    a.branch("bnez", "iis_done", V0)

    a.emit(encode_lui(S0, 0xA010))
    a.emit(encode_lbu(V0, 0x2CA8, S0))
    a.emit(encode_li(V1, 1))
    a.emit(encode_and(V0, V1))
    a.branch("bnez", "iis_done", V0)

    a.emit(encode_lhu(V0, 0x30C4, S0))
    a.emit(encode_addiu8(V0, -128))
    a.emit(encode_addiu8(V0, -87))
    a.emit(encode_sltiu(V0, 27))
    a.branch("btnez", "iis_done")

    a.emit(encode_li(A0, 0))
    a.emit(encode_jal(0x86043094))  # Power LED ON

    a.emit(encode_jal(0x86106318))  # SysPowerGetPowerStatus()
    a.emit(encode_cmpi(V0, 3))
    a.branch("btnez", "iis_awake")

    a.emit(encode_lbu(V0, 0x30C0, S0))
    a.emit(encode_li(V1, 2))
    a.emit(encode_or(V0, V1))
    a.emit(encode_sb(V0, 0x30C0, S0))
    a.emit(encode_li(A0, 2))
    a.emit(encode_jal(0x86106734))  # SysPowerSetTargetPowerStatus(2)
    a.branch("b", "iis_done")

    a.label("iis_awake")
    a.emit(encode_lbu(V0, 0x30C0, S0))
    a.emit(encode_li(V1, 3))
    a.emit(encode_neg(V1, V1))
    a.emit(encode_and(V0, V1))
    a.emit(encode_sb(V0, 0x30C0, S0))

    for tid in (11, 12, 13, 14):
        a.emit(encode_li(A0, tid))
        a.emit(encode_jal(0x8611D370))

    a.emit(encode_li(V0, 12))  # ucOsdEventMsg = 12 -> Input Select menu
    a.emit(encode_sb(V0, 0x30C6, S0))

    a.label("iis_done")
    a.emit(encode_lw_sp(A3, 20))
    a.emit(encode_lw_sp(S0, 16))
    a.emit(encode_addiu_sp(24))
    a.emit(encode_jr(A3))

    # 3. Helper_KeyPreProcessHook (0x860007C0)
    a.align4()
    a.label("Helper_KeyPreProcessHook")
    a.emit(encode_lhu(V0, 4, S0))
    a.branch("bnez", "kpp_stock", V0)

    a.emit(encode_addiu_sp(-24))
    a.emit(encode_sw_ra_sp(20))
    a.emit(encode_li(A0, 4))
    a.emit(encode_jal(0x86106D9C))
    a.branch("beqz", "kpp_no_active", V0)

    a.emit(encode_lw_sp(A3, 20))
    a.emit(encode_move_32_r(R_RA, A3))
    a.emit(encode_addiu_sp(24))

    a.label("kpp_stock")
    a.emit(encode_la_mips16(A0, 0x8600BCE4))
    a.emit(encode_jr(A0))

    a.label("kpp_no_active")
    a.emit(encode_lbu(V0, 7, S0))
    a.emit(encode_cmpi(V0, 6))
    a.branch("bteqz", "kpp_consumed")
    a.emit(encode_cmpi(V0, 8))
    a.branch("bteqz", "kpp_consumed")
    a.emit(encode_cmpi(V0, 9))
    a.branch("bteqz", "kpp_consumed")

    a.emit(encode_jal(a.labels["Helper_InstantInputSelect"]))

    a.label("kpp_consumed")
    a.emit(encode_li(V0, 1))
    a.emit(encode_lw_sp(A3, 20))
    a.emit(encode_addiu_sp(24))
    a.emit(encode_jr(A3))

    # 4. Helper_SafeNoSigTimer5 (0x860007FC)
    a.align4()
    a.label("Helper_SafeNoSigTimer5")
    a.emit(encode_lui(V0, 0xA010))
    a.emit(encode_lhu(V0, 0x30C4, V0))
    a.emit(encode_addiu8(V0, -128))
    a.emit(encode_addiu8(V0, -88))
    a.emit(encode_sltiu(V0, 26))
    a.branch("bteqz", "snst_call")
    a.emit(encode_jr_ra())

    a.label("snst_call")
    a.emit(encode_la_mips16(V0, 0x8611D360))
    a.emit(encode_jr(V0))

    # 5. Helper_OsdEventFilter (0x86000818)
    a.align4()
    a.label("Helper_OsdEventFilter")
    a.emit(encode_addiu8(S0, 0x30C0))
    a.emit(encode_lhu(V1, 4, S0))
    a.emit(encode_addiu8(V1, -128))
    a.emit(encode_addiu8(V1, -88))
    a.emit(encode_sltiu(V1, 26))
    a.branch("bteqz", "oef_ret")

    a.emit(encode_lbu(V0, 6, S0))
    for ev in (2, 3, 6, 7, 8, 10, 11):
        a.emit(encode_cmpi(V0, ev))
        a.branch("bteqz", "oef_drop")
    a.emit(encode_jr_ra())

    a.label("oef_drop")
    a.emit(encode_li(V0, 0))
    a.emit(encode_sb(V0, 6, S0))

    a.label("oef_ret")
    a.emit(encode_jr_ra())

    # 6. Helper_RefreshMenuTimeout (0x8600084C)
    a.align4()
    a.label("Helper_RefreshMenuTimeout")
    a.emit(encode_lhu(V0, 4, S0))
    a.emit(encode_addiu8(V0, -128))
    a.emit(encode_addiu8(V0, -88))
    a.emit(encode_sltiu(V0, 26))
    a.branch("bteqz", "rmt_normal")
    a.emit(encode_la_mips16(V0, 0x86033BE8))
    a.emit(encode_jr(V0))

    a.label("rmt_normal")
    a.emit(encode_la_mips16(V0, 0x86033CF0))
    a.emit(encode_jr(V0))

    return a.finalize(), a.labels


def crc8_realtek(buf_with_ff_last):
    """Hardware CRC-8 (poly=0x07, init=0x00) over 0x1F0000 bytes with [0x1EFFFF] masked to 0xFF (0x8611B050)."""
    assert len(buf_with_ff_last) == FIRMWARE_SIZE
    assert buf_with_ff_last[-1] == 0xFF
    tbl = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = ((c << 1) ^ 0x07) & 0xFF if (c & 0x80) else ((c << 1) & 0xFF)
        tbl.append(c)
    crc = 0
    for b in buf_with_ff_last:
        crc = tbl[crc ^ b]
    return crc


def validate_stock_image(orig_bytes):
    if len(orig_bytes) != FIRMWARE_SIZE:
        raise SystemExit(
            f"ERROR: Wrong file size ({len(orig_bytes)} bytes, expected {FIRMWARE_SIZE} bytes / 0x1F0000).\n"
            "Make sure you extracted PG32UCDM.bin from the official ASUS PG32UCDM MCM112 archive."
        )

    hdr = orig_bytes[0x00F800:0x00F810]
    if hdr != EXPECTED_VERSION_HEADER:
        raise SystemExit(
            f"ERROR: Firmware version/model header mismatch at 0x00F800: got {hdr!r}, "
            f"expected {EXPECTED_VERSION_HEADER!r}.\n"
            "This patch ONLY supports ASUS ROG Swift OLED PG32UCDM firmware version MCM112!"
        )

    sha = hashlib.sha256(orig_bytes).hexdigest()
    if sha == PATCHED_USB_SHA256:
        raise SystemExit("ERROR: Input file is ALREADY patched (SHA-256 matches patched MCM112).")
    if sha not in (STOCK_USB_SHA256, STOCK_ISP_SHA256):
        raise SystemExit(
            f"ERROR: Unknown input SHA-256: {sha}\n"
            f"Expected official stock ASUS PG32UCDM MCM112 SHA-256:\n"
            f"  USB PG32UCDM.bin            : {STOCK_USB_SHA256}\n"
            f"  ISP ASUS_PG32UCDM_Project.bin: {STOCK_ISP_SHA256}\n"
            "Refusing to patch unrecognized binary."
        )


def apply_patch(orig_bytes):
    validate_stock_image(orig_bytes)
    raw = bytearray(orig_bytes)

    orig_check = bytearray(raw)
    orig_check[-1] = 0xFF
    assert crc8_realtek(orig_check) == 0x3E, "Stock CRC-8 verification failed!"

    code, labels = build_helpers()
    assert all(b == 0xFF for b in raw[0x000700:0x000700 + len(code)])
    raw[0x000700:0x000700 + len(code)] = code

    # Hook 1: RTDKeyMessageProc popup instant-dismiss (0x04473A)
    assert raw[0x04473A:0x044740] == bytes.fromhex("42a8e0f2032b")
    raw[0x04473A:0x044740] = encode_jal(labels["Helper_PopupKeyHook"]) + encode_nop()

    # Hook 2: KeyPreProcess idle no-signal shortcut (0x044D5E)
    assert raw[0x044D5E:0x044D62] == bytes.fromhex("0c18392f")
    raw[0x044D5E:0x044D62] = encode_jal(labels["Helper_KeyPreProcessHook"])

    # Hook 3: UserInterfaceInstantKeyCheck trampoline (0x033DD0)
    assert raw[0x033DD0:0x033DDA] == bytes.fromhex("fd630562016c8c18c81a")
    stub = encode_la_mips16(A0, labels["Helper_InstantInputSelect"]) + encode_jr(A0)
    assert len(stub) == 10
    raw[0x033DD0:0x033DDA] = stub

    # Hook 4a: Suppress NO SIGNAL Timer 5 re-arm while Input Select is open (0x0447EA & 0x044A9E)
    assert raw[0x0447EA:0x0447EE] == bytes.fromhex("8c18d874")
    raw[0x0447EA:0x0447EE] = encode_jal(labels["Helper_SafeNoSigTimer5"])
    assert raw[0x044A9E:0x044AA2] == bytes.fromhex("8c18d874")
    raw[0x044A9E:0x044AA2] = encode_jal(labels["Helper_SafeNoSigTimer5"])

    # Hook 4b: Filter background port-scan OSD events while Input Select is open (0x043D64)
    assert raw[0x043D64:0x043D68] == bytes.fromhex("c6f00048")
    raw[0x043D64:0x043D68] = encode_jal(labels["Helper_OsdEventFilter"])

    # Hook 4c: Keep Input Select (usOsdState == 216) alive in ModeState 3 (0x044A78)
    assert raw[0x044A78:0x044A7A] == bytes.fromhex("d95b")
    raw[0x044A78:0x044A7A] = encode_sltiu(V1, 214)

    # Hook 4d: Refresh Input Select timeout & allow navigation across ModeState 2/3/4 (0x044DFA..0x044E19)
    assert raw[0x044DFA:0x044DFE] == bytes.fromhex("0c183ccf")
    raw[0x044DFA:0x044DFE] = encode_jal(labels["Helper_RefreshMenuTimeout"])
    assert raw[0x044E0A:0x044E0C] == bytes.fromhex("a64a")
    raw[0x044E0A:0x044E0C] = encode_addiu8(V0, -88)
    assert raw[0x044E0E:0x044E10] == bytes.fromhex("175a")
    raw[0x044E0E:0x044E10] = encode_sltiu(V0, 26)
    assert raw[0x044E18:0x044E1A] == bytes.fromhex("c661")
    raw[0x044E18:0x044E1A] = encode_nop()

    # Recompute Realtek hardware CRC-8 at 0x1EFFFF
    raw[0x1EFFFF] = 0xFF
    new_crc = crc8_realtek(raw)
    raw[0x1EFFFF] = new_crc

    out_bytes = bytes(raw)
    out_sha = hashlib.sha256(out_bytes).hexdigest()
    assert out_sha == PATCHED_USB_SHA256, f"Output SHA-256 mismatch: {out_sha}"
    return out_bytes, code, labels, new_crc


def verify_file(path):
    data = open(path, "rb").read()
    if len(data) != FIRMWARE_SIZE:
        raise SystemExit(f"FAIL: {path} size is {len(data)} (expected {FIRMWARE_SIZE})")
    stored = data[0x1EFFFF]
    chk = bytearray(data)
    chk[-1] = 0xFF
    calc = crc8_realtek(chk)
    sha = hashlib.sha256(data).hexdigest()
    hdr = data[0x00F800:0x00F810]
    if stored != calc:
        raise SystemExit(f"FAIL: CRC-8 mismatch in {path}: stored=0x{stored:02X}, expected=0x{calc:02X}")
    kind = (
        "PATCHED MCM112 (0ms input)" if sha == PATCHED_USB_SHA256
        else "STOCK MCM112 (USB)" if sha == STOCK_USB_SHA256
        else "UNKNOWN"
    )
    print(f"OK [{kind}]: {path}")
    print(f"  Header : {hdr!r}")
    print(f"  CRC-8  : 0x{stored:02X} (verified)")
    print(f"  SHA-256: {sha}")


def main():
    parser = argparse.ArgumentParser(
        description="Patch ASUS ROG Swift OLED PG32UCDM MCM112 firmware to eliminate 5s NO SIGNAL button lockout."
    )
    parser.add_argument("input", nargs="?", help="Path to official stock PG32UCDM.bin (MCM112)")
    parser.add_argument("output", nargs="?", help="Path to write patched PG32UCDM.bin")
    parser.add_argument("--verify", metavar="BIN", help="Verify hardware CRC-8 and SHA-256 of a firmware image")
    args = parser.parse_args()

    if args.verify:
        verify_file(args.verify)
        return

    if not args.input or not args.output:
        parser.print_help()
        raise SystemExit(1)

    if os.path.abspath(args.input) == os.path.abspath(args.output):
        raise SystemExit("ERROR: Please specify a different output path so your stock backup stays untouched.")

    orig = open(args.input, "rb").read()
    patched, code, _labels, new_crc = apply_patch(orig)
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "wb") as f:
        f.write(patched)

    changed = sum(1 for a, b in zip(orig, patched) if a != b)
    print(f"Successfully created patched firmware: {args.output}")
    print(f"  Modified bytes : {changed} / {len(patched)} ({len(code)} bytes in .text code cave)")
    print(f"  Hardware CRC-8 : 0x{new_crc:02X} @ 0x1EFFFF")
    print(f"  Output SHA-256 : {PATCHED_USB_SHA256}")


if __name__ == "__main__":
    main()
