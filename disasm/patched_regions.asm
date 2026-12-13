; =============================================================================
; ASUS ROG Swift OLED PG32UCDM — Firmware MCM112 Hook-Site Excerpts (MIPS16e)
; Image size: 2031616 bytes (0x1F0000)
; SHA-256   : b947c99c13f884091b63d6270f9f9f356494f7d7723fe04c732a2f8a6078227d
; Header    : b'MCM112\xffPG32UCDM\xff' @ 0x00F800
; CRC-8     : stored=0x3E, hardware_computed=0x3E @ 0x1EFFFF
; =============================================================================

; -----------------------------------------------------------------------------
; Region 1: Executable .text Code Cave (0x86000700..0x86000870)
; Stock: 368 bytes of unused 0xFF padding between boot vectors and main .text.
; Patched: 6 MIPS16e O32-compliant helper routines (362 bytes).
; -----------------------------------------------------------------------------
0x86000700 (+0x000700) .. 0x8600086f: [erased 0xFF flash padding: 368 bytes]

; -----------------------------------------------------------------------------
; Region 2: UserInterfaceInstantKeyCheck (0x86033DD0..0x86033DE0)
; Stock: Only wakes monitor when PowerStatus == 3 (_POWER_STATUS_SAVING).
; Patched: Trampoline to Helper_InstantInputSelect — opens standalone Input Select
; (ucOsdEventMsg = 12, usOsdState = 216) immediately whenever ActiveRegionCount == 0.
; -----------------------------------------------------------------------------

<UserInterfaceInstantKeyCheck>:
0x86033dd0 (+0x033dd0): fd63      addiu sp, -24
0x86033dd2 (+0x033dd2): 0562      sw ra, 20(sp)
0x86033dd4 (+0x033dd4): 016c      li a0, 1 (0x01)
0x86033dd6 (+0x033dd6): 8c18c81a  jal 0x86106b20 (off 0x106b20)
0x86033dda (+0x033dda): 0065      nop
0x86033ddc (+0x033ddc): 2622      beqz v0, 0x86033e2a
0x86033dde (+0x033dde): 14f0306a  lui v0, 0xa010

; -----------------------------------------------------------------------------
; Region 3: OsdDispEventProc Entry (0x86043D58..0x86043D70)
; Stock: Processes background NO SIGNAL / power-saving OSD events unconditionally.
; Patched: Calls Helper_OsdEventFilter at 0x86043D64 to drop background events
; {2, 3, 6, 7, 8, 10, 11} while Input Select (usOsdState 216..241) is open.
; -----------------------------------------------------------------------------

<OsdDispEventProc>:
0x86043d58 (+0x043d58): fa63      addiu sp, -48
0x86043d5a (+0x043d5a): 0b62      sw ra, 44(sp)
0x86043d5c (+0x043d5c): 0ad1      sw s1, 40(sp)
0x86043d5e (+0x043d5e): 09d0      sw s0, 36(sp)
0x86043d60 (+0x043d60): 14f03068  lui s0, 0xa010
0x86043d64 (+0x043d64): c6f00048  addiu s0, 12480 (0x30c0)
0x86043d68 (+0x043d68): 46a0      lbu v0, 6(s0)
0x86043d6a (+0x043d6a): 1672      cmpi v0, 22 (0x16)
0x86043d6c (+0x043d6c): a0f31760  bteqz 0x860444de

; -----------------------------------------------------------------------------
; Region 4a: RTDKeyMessageProc Popup Check (0x86044736..0x86044744)
; Stock: Reads usOsdState; during 0xFFF0 ('DisplayPort' banner) or 0xFFF1
; ('DisplayPort NO SIGNAL' 5s popup), button presses fail all menu checks and get dropped.
; Patched: Calls Helper_PopupKeyHook at 0x8604473A — on any button press, immediately
; calls OsdDisableOsd(), cancels popup timers 11 & 12, and dispatches the key in the same tick.
; -----------------------------------------------------------------------------
0x86044736 (+0x044736): e0f2022a  bnez v0, 0x86044cfe
0x8604473a (+0x04473a): 42a8      lhu v0, 4(s0)
0x8604473c (+0x04473c): e0f2032b  bnez v1, 0x86044d06
0x86044740 (+0x044740): 14f0306c  lui a0, 0xa010

; -----------------------------------------------------------------------------
; Region 4b: RTDKeyMessageProc ModeState 2 Timer 5 Re-arm (0x860447E6..0x860447F0)
; Stock: Unconditionally re-arms Timer 5 (NO SIGNAL banner trigger) during port scan.
; Patched: Calls Helper_SafeNoSigTimer5 at 0x860447EA to skip Timer 5 while Input Select is open.
; -----------------------------------------------------------------------------
0x860447e6 (+0x0447e6): 056d      li a1, 5 (0x05)
0x860447e8 (+0x0447e8): 646c      li a0, 100 (0x64)
0x860447ea (+0x0447ea): 8c18d874  jal 0x8611d360 (off 0x11d360)
0x860447ee (+0x0447ee): 0065      nop

; -----------------------------------------------------------------------------
; Region 5: RTDKeyMessageProc ModeState 3 ('NO SIGNAL') Handler (0x86044A72..0x86044AA4)
; Stock: sltiu v1, 217 treats usOsdState == 216 (Input Select root) as < 217 and resets OSD.
; Patched: Lowered threshold at 0x86044A78 from 217 -> 214 so Input Select stays open,
; and hooked Timer 5 re-arm at 0x86044A9E via Helper_SafeNoSigTimer5.
; -----------------------------------------------------------------------------
0x86044a72 (+0x044a72): c6f044aa  lhu v0, 12484(v0)
0x86044a76 (+0x044a76): 6f42      addiu v1, v0, -1
0x86044a78 (+0x044a78): d95b      sltiu v1, 217
0x86044a7a (+0x044a7a): 0860      bteqz 0x86044a8c
0x86044a7c (+0x044a7c): 3172      cmpi v0, 49 (0x31)
0x86044a7e (+0x044a7e): 0660      bteqz 0x86044a8c
0x86044a80 (+0x044a80): 5672      cmpi v0, 86 (0x56)
0x86044a82 (+0x044a82): 0460      bteqz 0x86044a8c
0x86044a84 (+0x044a84): 5f72      cmpi v0, 95 (0x5f)
0x86044a86 (+0x044a86): 0260      bteqz 0x86044a8c
0x86044a88 (+0x044a88): 0c18db83  jal 0x86020f6c (off 0x020f6c)
0x86044a8c (+0x044a8c): 016c      li a0, 1 (0x01)
0x86044a8e (+0x044a8e): 8c18c81a  jal 0x86106b20 (off 0x106b20)
0x86044a92 (+0x044a92): 0065      nop
0x86044a94 (+0x044a94): dff60f22  beqz v0, 0x86044836
0x86044a98 (+0x044a98): 056d      li a1, 5 (0x05)
0x86044a9a (+0x044a9a): e0f1146c  li a0, 0x01f4 (500)
0x86044a9e (+0x044a9e): 8c18d874  jal 0x8611d360 (off 0x11d360)
0x86044aa2 (+0x044aa2): 0065      nop

; -----------------------------------------------------------------------------
; Region 6a: KeyPreProcess Hook Site (0x86044D5C..0x86044D66)
; Stock: Calls KeyPreProcess (0x8600BCE4), which only opens Main OSD when video is active.
; Patched: Calls Helper_KeyPreProcessHook (routes idle key press with 0 active video
; straight to Helper_InstantInputSelect).
; -----------------------------------------------------------------------------
0x86044d5c (+0x044d5c): 41c8      sh v0, 2(s0)
0x86044d5e (+0x044d5e): 0c18392f  jal 0x8600bce4 (off 0x00bce4)
0x86044d62 (+0x044d62): 0065      nop
0x86044d64 (+0x044d64): 0b2a      bnez v0, 0x86044d7c

; -----------------------------------------------------------------------------
; Region 6b: OSD Menu Timeout Refresh & ModeState Guard (0x86044DF6..0x86044E24)
; Stock: Blocks directional/enter keys for Input Select when ModeState != 4.
; Patched: Calls Helper_RefreshMenuTimeout at 0x86044DFA, widens state range to 216..241,
; and removes the ModeState == 4 restriction at 0x86044E18.
; -----------------------------------------------------------------------------
0x86044df6 (+0x044df6): 46f180a2  lbu a0, 12608(v0)
0x86044dfa (+0x044dfa): 0c183ccf  jal 0x86033cf0 (off 0x033cf0)
0x86044dfe (+0x044dfe): 0065      nop
0x86044e00 (+0x044e00): d217      b 0x86044da6
0x86044e02 (+0x044e02): 42a8      lhu v0, 4(s0)
0x86044e04 (+0x044e04): fff71f6b  li v1, 0xffff (65535)
0x86044e08 (+0x044e08): 804a      addiu v0, -128
0x86044e0a (+0x044e0a): a64a      addiu v0, -90
0x86044e0c (+0x044e0c): 6cea      and v0, v1
0x86044e0e (+0x044e0e): 175a      sltiu v0, 23
0x86044e10 (+0x044e10): ca60      bteqz 0x86044da6
0x86044e12 (+0x044e12): 8c184714  jal 0x8610511c (off 0x10511c)
0x86044e16 (+0x044e16): 0472      cmpi v0, 4 (0x04)
0x86044e18 (+0x044e18): c661      btnez 0x86044da6
0x86044e1a (+0x044e1a): 0792      lw v0, 28(sp)
0x86044e1c (+0x044e1c): 46f180a2  lbu a0, 12608(v0)
0x86044e20 (+0x044e20): 0c18face  jal 0x86033be8 (off 0x033be8)
