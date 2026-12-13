#!/usr/bin/env python3
"""Standalone MIPS16e disassembler for Realtek RX3081 scalar firmware (XIP base 0x86000000)."""
import struct
import sys

REGS16 = ["s0", "s1", "v0", "v1", "a0", "a1", "a2", "a3"]
REGS32 = [
    "zero", "at", "v0", "v1", "a0", "a1", "a2", "a3",
    "t0", "t1", "t2", "t3", "t4", "t5", "t6", "t7",
    "s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7",
    "t8", "t9", "k0", "k1", "gp", "sp", "fp", "ra",
]


def sext(val, bits):
    if val & (1 << (bits - 1)):
        return val - (1 << bits)
    return val


def ext_imm16(hw0, low5, signed=True):
    v = ((hw0 & 0x1F) << 11) | (((hw0 >> 5) & 0x3F) << 5) | (low5 & 0x1F)
    return sext(v, 16) if signed else v


def disasm_one(fw, off, base=0x86000000):
    pc = base + off
    hw0 = struct.unpack_from("<H", fw, off)[0]
    op = (hw0 >> 11) & 0x1F

    # JAL / JALX (32-bit)
    if op == 0x03:
        hw1 = struct.unpack_from("<H", fw, off + 2)[0]
        x = (hw0 >> 10) & 1
        t20_16 = (hw0 >> 5) & 0x1F
        t25_21 = hw0 & 0x1F
        target = ((pc + 2) & 0xF0000000) | (((t25_21 << 21) | (t20_16 << 16) | hw1) << 2)
        mnem = "jalx" if x else "jal"
        return 4, f"{mnem} 0x{target:08x} (off 0x{target - base:06x})"

    # EXTEND prefix (32-bit)
    if op == 0x1E:
        hw1 = struct.unpack_from("<H", fw, off + 2)[0]
        op1 = (hw1 >> 11) & 0x1F
        rx = REGS16[(hw1 >> 8) & 7]
        ry = REGS16[(hw1 >> 5) & 7]
        low5 = hw1 & 0x1F
        simm = ext_imm16(hw0, low5, signed=True)
        uimm = ext_imm16(hw0, low5, signed=False)

        if op1 == 0x00:
            return 4, f"addiu {rx}, sp, {simm}"
        elif op1 == 0x01:
            return 4, f"addiu {rx}, pc, {simm} ; 0x{(pc & ~3) + simm:08x}"
        elif op1 == 0x02:
            target = pc + 4 + (simm << 1)
            return 4, f"b 0x{target:08x}"
        elif op1 == 0x04:
            target = pc + 4 + (simm << 1)
            return 4, f"beqz {rx}, 0x{target:08x}"
        elif op1 == 0x05:
            target = pc + 4 + (simm << 1)
            return 4, f"bnez {rx}, 0x{target:08x}"
        elif op1 == 0x06:
            sa = (hw0 >> 6) & 0x1F
            f2 = hw1 & 3
            sh_m = {0: "sll", 2: "srl", 3: "sra"}.get(f2, f"shift{f2}")
            return 4, f"{sh_m} {rx}, {ry}, {sa}"
        elif op1 == 0x08:
            if (hw1 >> 4) & 1 == 0:
                simm15 = sext(((hw0 & 0x0F) << 11) | (((hw0 >> 5) & 0x3F) << 5) | (hw1 & 0x0F), 15)
                return 4, f"addiu {ry}, {rx}, {simm15}"
            return 4, f"ext_rria {rx}, {ry}, 0x{uimm:04x}"
        elif op1 == 0x09:
            return 4, f"addiu {rx}, {simm} (0x{uimm:04x})"
        elif op1 == 0x0A:
            return 4, f"slti {rx}, {simm}"
        elif op1 == 0x0B:
            return 4, f"sltiu {rx}, {uimm} (0x{uimm:04x})"
        elif op1 == 0x0C:
            f3 = (hw1 >> 8) & 7
            if f3 == 0:
                return 4, f"bteqz 0x{pc + 4 + (simm << 1):08x}"
            elif f3 == 1:
                return 4, f"btnez 0x{pc + 4 + (simm << 1):08x}"
            elif f3 == 2:
                return 4, f"sw ra, {simm}(sp)"
            elif f3 == 3:
                return 4, f"addiu sp, {simm}"
            elif f3 == 4:
                sv = "save" if (hw1 & 0x80) else "restore"
                framesz = (((hw0 >> 0) & 0x0F) << 4 | (hw1 & 0x0F)) * 8
                return 4, f"{sv} frame={framesz} (hw0=0x{hw0:04x}, hw1=0x{hw1:04x})"
            return 4, f"ext_i8_{f3} 0x{uimm:04x}"
        elif op1 == 0x0D:
            sub = (hw1 >> 5) & 7
            if sub == 0:
                return 4, f"li {rx}, 0x{uimm:04x} ({uimm})"
            elif sub == 1:
                return 4, f"lui {rx}, 0x{uimm:04x}"
            elif sub == 2:
                return 4, f"andi {rx}, 0x{uimm:04x}"
            elif sub == 3:
                return 4, f"ori {rx}, 0x{uimm:04x}"
            elif sub == 4:
                return 4, f"xori {rx}, 0x{uimm:04x}"
            return 4, f"ext_li_{sub} {rx}, 0x{uimm:04x}"
        elif op1 == 0x0E:
            return 4, f"cmpi {rx}, 0x{uimm:04x} ({uimm})"
        elif op1 == 0x10:
            return 4, f"lb {ry}, {simm}({rx})"
        elif op1 == 0x11:
            return 4, f"lh {ry}, {simm}({rx})"
        elif op1 == 0x12:
            return 4, f"lw {rx}, {simm}(sp)"
        elif op1 == 0x13:
            return 4, f"lw {ry}, {simm}({rx})"
        elif op1 == 0x14:
            return 4, f"lbu {ry}, {simm}({rx})"
        elif op1 == 0x15:
            return 4, f"lhu {ry}, {simm}({rx})"
        elif op1 == 0x16:
            return 4, f"lw {rx}, {simm}(pc)"
        elif op1 == 0x18:
            return 4, f"sb {ry}, {simm}({rx})"
        elif op1 == 0x19:
            return 4, f"sh {ry}, {simm}({rx})"
        elif op1 == 0x1A:
            return 4, f"sw {rx}, {simm}(sp)"
        elif op1 == 0x1B:
            return 4, f"sw {ry}, {simm}({rx})"
        else:
            return 4, f"EXT(op1=0x{op1:02x}) hw0=0x{hw0:04x} hw1=0x{hw1:04x}"

    # 16-bit instructions
    rx = REGS16[(hw0 >> 8) & 7]
    ry = REGS16[(hw0 >> 5) & 7]
    rz = REGS16[(hw0 >> 2) & 7]
    imm8 = hw0 & 0xFF
    imm5 = hw0 & 0x1F

    if op == 0x00:
        return 2, f"addiu {rx}, sp, {imm8 * 4}"
    elif op == 0x01:
        addr = (pc & ~3) + imm8 * 4
        return 2, f"addiu {rx}, pc, {imm8 * 4} ; 0x{addr:08x}"
    elif op == 0x02:
        simm11 = sext(hw0 & 0x7FF, 11)
        return 2, f"b 0x{pc + 2 + (simm11 << 1):08x}"
    elif op == 0x04:
        return 2, f"beqz {rx}, 0x{pc + 2 + (sext(imm8, 8) << 1):08x}"
    elif op == 0x05:
        return 2, f"bnez {rx}, 0x{pc + 2 + (sext(imm8, 8) << 1):08x}"
    elif op == 0x06:
        sa = (hw0 >> 2) & 7
        if sa == 0:
            sa = 8
        f2 = hw0 & 3
        sh_m = {0: "sll", 2: "srl", 3: "sra"}.get(f2, f"sh{f2}")
        return 2, f"{sh_m} {rx}, {ry}, {sa}"
    elif op == 0x08:
        if (hw0 >> 4) & 1 == 0:
            return 2, f"addiu {ry}, {rx}, {sext(hw0 & 0x0F, 4)}"
        return 2, f"rria_1 {rx}, {ry}, 0x{hw0 & 0x1F:02x}"
    elif op == 0x09:
        return 2, f"addiu {rx}, {sext(imm8, 8)}"
    elif op == 0x0A:
        return 2, f"slti {rx}, {imm8}"
    elif op == 0x0B:
        return 2, f"sltiu {rx}, {imm8}"
    elif op == 0x0C:
        f3 = (hw0 >> 8) & 7
        if f3 == 0:
            return 2, f"bteqz 0x{pc + 2 + (sext(imm8, 8) << 1):08x}"
        elif f3 == 1:
            return 2, f"btnez 0x{pc + 2 + (sext(imm8, 8) << 1):08x}"
        elif f3 == 2:
            return 2, f"sw ra, {imm8 * 4}(sp)"
        elif f3 == 3:
            return 2, f"addiu sp, {sext(imm8, 8) * 8}"
        elif f3 == 4:
            sv = "save" if (hw0 & 0x80) else "restore"
            fsz = (hw0 & 0x0F) * 8 or 128
            ra_s = ", ra" if (hw0 & 0x40) else ""
            s0_s = ", s0" if (hw0 & 0x20) else ""
            s1_s = ", s1" if (hw0 & 0x10) else ""
            return 2, f"{sv} {fsz}{ra_s}{s0_s}{s1_s}"
        elif f3 == 5:
            r32_idx = (((hw0 >> 3) & 3) << 3) | ((hw0 >> 5) & 7)
            rz16 = REGS16[hw0 & 7]
            if r32_idx == 0:
                return 2, "nop"
            return 2, f"move {REGS32[r32_idx]}, {rz16}"
        elif f3 == 7:
            r32_idx = hw0 & 0x1F
            ry16 = REGS16[(hw0 >> 5) & 7]
            return 2, f"move {ry16}, {REGS32[r32_idx]}"
        return 2, f"i8_{f3} 0x{imm8:02x}"
    elif op == 0x0D:
        return 2, f"li {rx}, {imm8} (0x{imm8:02x})"
    elif op == 0x0E:
        return 2, f"cmpi {rx}, {imm8} (0x{imm8:02x})"
    elif op == 0x10:
        return 2, f"lb {ry}, {imm5}({rx})"
    elif op == 0x11:
        return 2, f"lh {ry}, {imm5 * 2}({rx})"
    elif op == 0x12:
        return 2, f"lw {rx}, {imm8 * 4}(sp)"
    elif op == 0x13:
        return 2, f"lw {ry}, {imm5 * 4}({rx})"
    elif op == 0x14:
        return 2, f"lbu {ry}, {imm5}({rx})"
    elif op == 0x15:
        return 2, f"lhu {ry}, {imm5 * 2}({rx})"
    elif op == 0x16:
        addr = (pc & ~3) + imm8 * 4
        val = struct.unpack_from("<I", fw, addr - base)[0] if 0 <= addr - base <= len(fw) - 4 else 0
        return 2, f"lw {rx}, {imm8 * 4}(pc) ; [0x{addr:08x}] = 0x{val:08x}"
    elif op == 0x18:
        return 2, f"sb {ry}, {imm5}({rx})"
    elif op == 0x19:
        return 2, f"sh {ry}, {imm5 * 2}({rx})"
    elif op == 0x1A:
        return 2, f"sw {rx}, {imm8 * 4}(sp)"
    elif op == 0x1B:
        return 2, f"sw {ry}, {imm5 * 4}({rx})"
    elif op == 0x1C:
        f2 = hw0 & 3
        rrr_m = {1: "addu", 3: "subu"}.get(f2, f"rrr_{f2}")
        return 2, f"{rrr_m} {rz}, {rx}, {ry}"
    elif op == 0x1D:
        f5 = hw0 & 0x1F
        if f5 == 0x00:
            sub = (hw0 >> 5) & 7
            if sub == 0:
                return 2, f"jr {rx}"
            elif sub == 1:
                return 2, "jr ra"
            elif sub == 2:
                return 2, f"jalr ra, {rx}"
            elif sub == 4:
                return 2, f"jrc {rx}"
            elif sub == 5:
                return 2, "jrc ra"
            elif sub == 6:
                return 2, f"jalrc ra, {rx}"
            return 2, f"jr_sub{sub} {rx}"
        rr_map = {
            0x02: "slt", 0x03: "sltu", 0x04: "sllv", 0x06: "srlv", 0x07: "srav",
            0x0A: "cmp", 0x0B: "neg", 0x0C: "and", 0x0D: "or", 0x0E: "xor", 0x0F: "not",
            0x10: "mfhi", 0x11: "CNVT", 0x12: "mflo", 0x18: "mult", 0x19: "multu",
            0x1A: "div", 0x1B: "divu",
        }
        if f5 == 0x11:
            csub = (hw0 >> 5) & 7
            cmap = {0: "zeb", 1: "zeh", 4: "seb", 5: "seh"}
            return 2, f"{cmap.get(csub, f'cnvt{csub}')} {rx}"
        if f5 in rr_map:
            if f5 in (0x10, 0x12):
                return 2, f"{rr_map[f5]} {rx}"
            return 2, f"{rr_map[f5]} {rx}, {ry}"
        return 2, f"rr_0x{f5:02x} {rx}, {ry}"
    else:
        return 2, f".half 0x{hw0:04x}"


def disasm_range(fw, start_off, end_off, base=0x86000000, symbols=None):
    off = start_off
    lines = []
    symbols = symbols or {}
    while off < end_off and off < len(fw):
        vaddr = base + off
        if vaddr in symbols:
            lines.append(f"\n<{symbols[vaddr]}>:")
        # Collapse runs of erased 0xFF flash padding cleanly
        if fw[off:off + 2] == b"\xff\xff":
            run_start = off
            while off < end_off and fw[off:off + 2] == b"\xff\xff":
                off += 2
            lines.append(
                f"0x{base + run_start:08x} (+0x{run_start:06x}) .. 0x{base + off - 1:08x}: "
                f"[erased 0xFF flash padding: {off - run_start} bytes]"
            )
            continue
        sz, txt = disasm_one(fw, off, base)
        raw_hex = fw[off:off + sz].hex()
        lines.append(f"0x{vaddr:08x} (+0x{off:06x}): {raw_hex:<8}  {txt}")
        off += sz
    return "\n".join(lines)


if __name__ == "__main__":
    fw_path = sys.argv[1]
    s = int(sys.argv[2], 16)
    e = int(sys.argv[3], 16)
    with open(fw_path, "rb") as f:
        fw = f.read()
    print(disasm_range(fw, s, e))
